# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (P-3, P-5, P-6, P-11, Table 10, 5.3 b; C-21; AD-13, AD-15,
#           AD-16; IF-17, IF-18) / SysML A3SysMetamodel::DynamicAssembly, RuntimeOntology,
#           HardConstraintsSatisfied, VerificationEvidence; A3SysArchitecture::
#           ConfigurationGeneration, ConfigurationVerification; A3SysBehavior::AutonomicLoop::
#           AssembleDynamic, CheckHardConstraints, VerifyConfiguration
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Dynamic assemblies: NOT-VERIFIED configurations built at run time (DYNAMIC mode only).

When the VERIFIED catalogue offers no alternative for an unavailable function and the
adaptation mode is DYNAMIC, the metacontroller asks the configuration generator for candidate
assemblies (AD-16), checks every candidate against HardConstraintsSatisfied (P-3, AD-13),
submits the ones that pass to the configuration verifier if the deployment has one (AD-15) and
classifies the survivors like any other adaptation, with Table 10 on top (catalogue.py).

Every assembly is labelled NOT-VERIFIED and stays so: neither the hard constraints nor a
PASSED verdict make it VERIFIED. Assemblies are kept in the run-time ontology, which is a
product of the run and not a configuration change (P-6); it is logged (P-5) and can be saved
with the run for off-line review and promotion to VERIFIED in a later release (TBD-20).

Generators and verifiers share one small interface (IF-17, IF-18), so that the built-in
generator, the mockups of A3Sys-M (a3sys_mockups.dynamic) and future plugins
(package.module:Class in the deployment configuration) are interchangeable.
"""
import itertools
import json
import time
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .catalogue import Adaptation
from .levels import NOT_VERIFIED, permits
from .selfmodel import AVAILABLE

PASSED = 'PASSED'
FAILED = 'FAILED'
INCONCLUSIVE = 'INCONCLUSIVE'
VERDICTS = (PASSED, FAILED, INCONCLUSIVE)

# HardConstraintsSatisfied, in the order of the model
HARD_CONSTRAINTS = ('within_level_and_ceiling', 'no_fcs_change', 'fcs_operable',
                    'human_authority_kept', 'colreg_and_awareness_kept', 'dependencies_complete')
SUBSTITUTION_PENALTY = 0.8      # expected performance of an assembly: base design x 0.8 per substitution


@dataclass(frozen=True)
class DynamicAssembly(Adaptation):
    """A configuration assembled at run time: an Adaptation labelled NOT-VERIFIED.

    For SUBSTITUTE_FUNCTION_DESIGN, `design` names the assembled function design and
    `design_requires` its components; `base_design` is the VERIFIED design it was derived from.
    """

    design_requires: Tuple[str, ...] = ()
    base_design: str = ''
    quality: float = 0.0
    inferred_from: Tuple[str, ...] = ()
    generated_by: str = 'SELF_MODEL_REASONING'

    def to_dict(self) -> dict:
        data = asdict(self)
        data['trigger'] = {k: list(v) for k, v in self.trigger.items()}
        return json.loads(json.dumps(data, default=list))

    @classmethod
    def from_dict(cls, data: dict) -> 'DynamicAssembly':
        data = dict(data)
        data['trigger'] = {k: tuple(v) for k, v in (data.get('trigger') or {}).items()}
        for key in ('requires', 'prefer_if', 'design_requires', 'inferred_from'):
            data[key] = tuple(data.get(key) or ())
        data['label'] = NOT_VERIFIED
        data['pre_approvable'] = False
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class VerificationEvidence:
    """VerificationEvidence of the model: the result of a run-time check by a verifier (AD-15)."""

    method: str
    verdict: str
    confidence: float = 0.0
    horizon_s: float = 0.0
    duration_s: float = 0.0
    summary: str = ''

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class HardConstraintResult:
    """Outcome of HardConstraintsSatisfied for one assembly: one boolean per constraint."""

    results: Dict[str, bool]

    @property
    def satisfied(self) -> bool:
        return all(self.results.values())

    @property
    def violations(self) -> List[str]:
        return [name for name in HARD_CONSTRAINTS if not self.results.get(name, False)]


@dataclass
class AssemblyRecord:
    """An assembly in the run-time ontology, with what happened to it."""

    assembly: DynamicAssembly
    t: float
    state: str = 'GENERATED'          # GENERATED | REJECTED | DISCARDED | CANDIDATE | SELECTED | EXECUTED
    hard_constraints: Dict[str, bool] = field(default_factory=dict)
    evidence: List[VerificationEvidence] = field(default_factory=list)

    @property
    def hard_constraints_checked(self) -> bool:
        return bool(self.hard_constraints)

    def to_dict(self) -> dict:
        return {'assembly': self.assembly.to_dict(), 't': self.t, 'state': self.state,
                'hard_constraints': dict(self.hard_constraints),
                'evidence': [e.to_dict() for e in self.evidence]}


class RuntimeOntology:
    """RuntimeOntology of the model: imports the read-only release ontology (by its release tag)
    and holds the dynamic assemblies of a run (P-11)."""

    def __init__(self, run_id: str = '', release: str = ''):
        self.run_id = run_id
        self.release = release
        self.records: Dict[str, AssemblyRecord] = {}

    def add(self, assembly: DynamicAssembly, t: float) -> AssemblyRecord:
        record = AssemblyRecord(assembly, t)
        self.records[assembly.id] = record
        return record

    def get(self, assembly_id: str) -> Optional[DynamicAssembly]:
        record = self.records.get(assembly_id)
        return record.assembly if record else None

    def __contains__(self, assembly_id: str) -> bool:
        return assembly_id in self.records

    def to_dict(self) -> dict:
        return {'run_id': self.run_id, 'imports_release': self.release,
                'assemblies': [r.to_dict() for r in self.records.values()]}


# ----------------------------------------------------------------------------- generators
@dataclass
class GenerationRequest:
    """IF-18: what a generator receives (function, self-model, maximum candidates, time budget)."""

    function: str
    trigger: str
    selfmodel: object                  # a3sys.core.selfmodel.SelfModel
    situation: object                  # a3sys.core.selfmodel.Situation
    max_candidates: int
    time_budget_s: float
    now: float
    first_id: int                      # numbering of the assemblies (deterministic, for replay)


class ConfigurationGenerator:
    """ConfigurationGenerator of the model: builds candidate assemblies, never acts (AD-16)."""

    method = 'NONE'

    def generate(self, request: GenerationRequest) -> List[DynamicAssembly]:
        raise NotImplementedError


def assembly_id(number: int, function: str) -> str:
    return f'dyn{number:04d}_{function}'


class SelfModelConfigurationGenerator(ConfigurationGenerator):
    """Built-in generator: capability matching over the self-model.

    For a function with no usable design, every design of the function is taken in turn; each of
    its unavailable components is replaced by an available component that realises the same
    function (Component::realizes; e.g. a LiDAR for a lost RADAR in obstacle detection, the FCS
    barometers for a lost air-data sensor in height estimation). A flight-critical component is
    never used unless it is an FCS sensor, which is only read (insideFcs). Candidates are ranked
    by expected performance (base design x 0.8 per substitution) and limited in number and time.
    """

    method = 'SELF_MODEL_REASONING'

    def generate(self, request: GenerationRequest) -> List[DynamicAssembly]:
        sm, sit = request.selfmodel, request.situation
        model = sm.model
        function = request.function
        spec = model.functions.get(function)
        if spec is None:
            return []
        started = time.monotonic()
        components = sit.components
        realizers = {name: set(c.get('realizes', []) or []) for name, c in model.components.items()}
        verified = {frozenset(d.get('requires', [])) for d in spec['designs'].values()}

        def usable(name: str) -> bool:
            comp = model.components.get(name, {})
            return components.get(name) == AVAILABLE and (not comp.get('flight_critical') or comp.get('inside_fcs'))

        found: Dict[frozenset, Tuple[float, str, Tuple[str, ...], List[str], str]] = {}
        designs = sorted(spec['designs'].items(), key=lambda kv: (-float(kv[1].get('quality', 0.0)), kv[0]))
        for dname, design in designs:
            requires = list(design.get('requires', []))
            missing = [c for c in requires if components.get(c) != AVAILABLE]
            if not missing:
                continue
            options = []
            for comp in missing:
                if function not in realizers.get(comp, set()):
                    options = []
                    break
                subs = sorted(s for s, fs in realizers.items()
                              if s != comp and function in fs and usable(s))
                if not subs:
                    options = []
                    break
                options.append([(comp, s) for s in subs])
            if not options:
                continue
            for combo in itertools.product(*options):
                if time.monotonic() - started > request.time_budget_s:
                    break
                replace = dict(combo)
                new_requires = []
                for c in requires:
                    r = replace.get(c, c)
                    if r not in new_requires:
                        new_requires.append(r)
                key = frozenset(new_requires)
                if key in verified or key in found:
                    continue
                quality = float(design.get('quality', 0.0)) * SUBSTITUTION_PENALTY ** len(combo)
                name = dname + '__' + '__'.join(f'{s}_for_{c}' for c, s in combo)
                why = [f'derived from VERIFIED design {dname} of {function}'] + \
                      [f'{s} realizes {function}, in place of unavailable {c}' for c, s in combo]
                found[key] = (quality, name, tuple(new_requires), why, dname)
        ranked = sorted(found.values(), key=lambda item: (-item[0], item[1]))[:request.max_candidates]
        out = []
        for offset, (quality, name, requires, why, base) in enumerate(ranked):
            out.append(make_assembly(request, assembly_id(request.first_id + offset, function), name,
                                     requires, base, quality, why, self.method))
        return out


def make_assembly(request: GenerationRequest, aid: str, design: str, requires: Sequence[str], base: str,
                  quality: float, inferred_from: Sequence[str], method: str,
                  component: str = '', params: Optional[dict] = None) -> DynamicAssembly:
    """A SUBSTITUTE_FUNCTION_DESIGN assembly for request.function, with its value changes: the
    values served by the objectives the function enables are preserved when the assembly is as
    good as the default design, decreased otherwise."""
    model = request.selfmodel.model
    function = request.function
    default_quality = float(model.functions[function]['designs'].get(
        model.functions[function]['default'], {}).get('quality', 1.0))
    change = 'PRESERVED' if quality >= default_quality else 'DECREASED'
    values = sorted({v for o in model.objectives.values() if function in o.get('functions', [])
                     for v in o.get('values', [])})
    return DynamicAssembly(
        id=aid, kind='SUBSTITUTE_FUNCTION_DESIGN', target='STACK',
        trigger={'function_status': (function,)}, function=function, design=design,
        params=dict(params) if params is not None else {
            'assembly': {'function': function, 'design': design, 'requires': list(requires),
                         'label': NOT_VERIFIED}},     # what the stack needs to wire the assembly
        component=component,
        value_changes={v: change for v in values},
        reason=f'NOT-VERIFIED assembly {design} for {function} ({method})',
        label=NOT_VERIFIED, pre_approvable=False,
        design_requires=tuple(requires), base_design=base, quality=round(quality, 4),
        inferred_from=tuple(inferred_from), generated_by=method)


class RecordedGenerator(ConfigurationGenerator):
    """L0 replay: returns the assemblies a run logged, by function and time (P-5, S10)."""

    method = 'RECORDED'

    def __init__(self, records: Sequence[dict]):
        self.by_key: Dict[Tuple[float, str], List[DynamicAssembly]] = {}
        for rec in records:
            a = DynamicAssembly.from_dict(rec['assembly'])
            self.by_key.setdefault((round(float(rec['t']), 6), a.function), []).append(a)

    def generate(self, request: GenerationRequest) -> List[DynamicAssembly]:
        return list(self.by_key.get((round(request.now, 6), request.function), []))


# ------------------------------------------------------------------------ hard constraints
def check_hard_constraints(assembly: DynamicAssembly, level: int, ceiling: int, model, situation,
                           conflicts_with_crew_or_failsafe: Optional[bool],
                           degrades_colreg_or_crew_awareness: Optional[bool]) -> HardConstraintResult:
    """HardConstraintsSatisfied (P-3) of A3SysMetamodel. An input that cannot be established
    (None) counts as violated."""
    components = model.components
    required = assembly.minimum_level()
    switched = components.get(assembly.component, {}) if assembly.component else {}
    results = {
        # 1. P-1, P-8: permitted by the level in force, and not above the ceiling
        'within_level_and_ceiling': permits(level, required) and int(required) <= int(ceiling),
        # 2. CO-01, CO-03: nothing inside the FCS is switched or reconfigured
        'no_fcs_change': not switched.get('inside_fcs', False),
        # 3. AD-09: no flight-critical resource is switched or taken, except read-only FCS sensors
        'fcs_operable': not switched.get('flight_critical', False) and all(
            not components.get(c, {}).get('flight_critical') or components.get(c, {}).get('inside_fcs')
            for c in assembly.design_requires),
        # 4. P-2: no conflict with the RPIC, an Abort call or an FCS failsafe
        'human_authority_kept': conflicts_with_crew_or_failsafe is False,
        # 5. CO-06: COLREG compliance and crew situational awareness not degraded
        'colreg_and_awareness_kept': degrades_colreg_or_crew_awareness is False,
        # 6. every hard dependency of the assembled design is available
        'dependencies_complete': all(situation.components.get(c) == AVAILABLE for c in assembly.design_requires),
    }
    return HardConstraintResult(results)


def only_below_level(result: HardConstraintResult, assembly: DynamicAssembly, level: int, ceiling: int) -> bool:
    """True when the assembly fails HardConstraintsSatisfied only because the level in force is
    below the level it needs (within the ceiling): Table 10 lets such an assembly be assessed,
    logged and advised at L0-L2, never executed."""
    required = assembly.minimum_level()
    return result.violations == ['within_level_and_ceiling'] and int(required) <= int(ceiling) \
        and int(level) < int(required)


# ------------------------------------------------------------------------------- verifiers
@dataclass
class VerificationRequest:
    """IF-17: what a verifier receives (assembly, self-model snapshot, time budget, horizon)."""

    assembly: DynamicAssembly
    selfmodel: object
    situation: object
    time_budget_s: float
    horizon_s: float
    now: float


class ConfigurationVerifier:
    """ConfigurationVerifier of the model. Must not act on the craft. Returns evidence with a
    verdict PASSED, FAILED or INCONCLUSIVE; a time-out counts as INCONCLUSIVE."""

    method = 'NONE'

    def verify(self, request: VerificationRequest) -> Optional[VerificationEvidence]:
        return None          # NONE: no verifier, assemblies pass through unchanged


class RecordedVerifier(ConfigurationVerifier):
    """L0 replay: returns the verdicts a run logged, by assembly id."""

    method = 'RECORDED'

    def __init__(self, records: Sequence[dict]):
        """records: the payloads of the 'verification' log records ({id, t, evidence})."""
        self.by_id = {rec['id']: rec['evidence'] for rec in records if rec.get('evidence')}

    def verify(self, request: VerificationRequest) -> Optional[VerificationEvidence]:
        data = self.by_id.get(request.assembly.id)
        return VerificationEvidence(**data) if data else None


def bounded(evidence: Optional[VerificationEvidence], budget_s: float) -> Optional[VerificationEvidence]:
    """A verdict that took longer than the time budget is INCONCLUSIVE (AD-15)."""
    if evidence is None:
        return None
    if evidence.verdict not in VERDICTS:
        evidence.verdict = INCONCLUSIVE
        evidence.summary = f'unknown verdict; {evidence.summary}'
    if evidence.duration_s > budget_s and evidence.verdict != INCONCLUSIVE:
        evidence.summary = f'time-out after {evidence.duration_s:.2f} s (budget {budget_s:.2f} s); ' \
                           f'verdict {evidence.verdict} ignored; {evidence.summary}'
        evidence.verdict = INCONCLUSIVE
    return evidence


def load_generator(settings) -> Optional[ConfigurationGenerator]:
    """The generator named by the deployment configuration; None for MOCK (injected by A3Sys-M)."""
    from .application import load_class
    if settings.plugin:
        return load_class(settings.plugin, 'configuration generator')()
    if settings.method == 'SELF_MODEL_REASONING':
        return SelfModelConfigurationGenerator()
    return None


def load_verifier(settings) -> ConfigurationVerifier:
    from .application import load_class
    if settings.plugin:
        return load_class(settings.plugin, 'configuration verifier')()
    return ConfigurationVerifier()

