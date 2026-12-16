# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (Figure 3; P-2, P-3, P-7, P-11, Table 10; AU-04, AU-11;
#           AD-01..AD-16; AN-10) / SysML A3SysBehavior::AutonomicLoop::AutonomicCycle
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Metacontroller: analyse, anticipate, search alternatives, select by value, classify by level.

The metacontroller decides; it never acts. Execution goes through the effect points (core.py),
each of which checks the level again. Only adaptations admissible at the level in force are
proposed for execution (AU-04); the others are recorded as would-have or advised (AD-10).

In DYNAMIC mode, when the VERIFIED catalogue has no alternative for an unavailable function,
the configuration generator assembles NOT-VERIFIED configurations; those that satisfy the hard
constraints (and are not FAILED by the verifier, if any) compete with the rest, the VERIFIED
one preferred at equal value, and are classified with Table 10 (a3sys.core.dynamic).
"""
import dataclasses
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple

from .application import Application
from .catalogue import (ADVISED, EXECUTE_ACTIVE, EXECUTE_SHADOW, NODE_KINDS, PENDING, WOULD_HAVE,
                        Adaptation, Catalogue)
from .dynamic import (FAILED as VERDICT_FAILED, ConfigurationGenerator, ConfigurationVerifier,
                      DynamicAssembly, GenerationRequest, RuntimeOntology, VerificationRequest,
                      bounded, check_hard_constraints, only_below_level)
from .levels import DYNAMIC, NOT_VERIFIED, STATIC, VERIFIED, Level
from .selfmodel import AVAILABLE, UNAVAILABLE, VIOLATED, SelfModel, Situation

FAILSAFE_ACTIVE = 'fcs_failsafe_active'     # predicate set by the application while an FCS failsafe acts

NO_ALTERNATIVE = 'NO_ALTERNATIVE'
EXECUTED = 'EXECUTED'
SHADOW_EXECUTED = 'SHADOW_EXECUTED'
REFUSED = 'REFUSED'
REJECTED = 'REJECTED'
EXPIRED = 'EXPIRED'


@dataclass
class Decision:
    decision_id: str
    adaptation_id: str
    kind: str
    target: str
    required_level: int
    state: str
    trigger: str
    level: int
    t: float
    stack: str = ''
    design: str = ''
    params: Dict = field(default_factory=dict)
    objective: str = ''
    node: str = ''
    argument: str = ''
    reasons: List[str] = field(default_factory=list)
    value_changes: Dict[str, str] = field(default_factory=dict)
    confirmed: bool = False
    label: str = VERIFIED               # configuration label (P-3)
    mode: str = STATIC                  # adaptation mode in force (P-5)
    pre_approved: bool = False          # executed at L4 by pre-approval (VERIFIED only)
    hard_constraints: Dict[str, bool] = field(default_factory=dict)
    evidence: List[dict] = field(default_factory=list)
    host: str = ''
    nodes: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CycleResult:
    situation: Situation
    anticipations: List[dict]
    predicates: Dict[str, bool]
    decisions: List[Decision]


class Metacontroller:
    def __init__(self, selfmodel: SelfModel, catalogue: Catalogue, application: Application,
                 shadow_available: bool, confirmation_timeout_s: float,
                 deployment: str = '', ceiling: Level = Level.L5,
                 generator: Optional[ConfigurationGenerator] = None,
                 verifier: Optional[ConfigurationVerifier] = None,
                 max_candidates: int = 5, generation_budget_s: float = 0.5,
                 verification_budget_s: float = 1.0, verification_horizon_s: float = 60.0):
        self.sm = selfmodel
        self.catalogue = catalogue
        self.application = application
        self.shadow_available = shadow_available
        self.confirmation_timeout_s = confirmation_timeout_s
        self.deployment = deployment
        self.ceiling = Level(ceiling)
        self.generator = generator
        self.verifier = verifier or ConfigurationVerifier()
        self.max_candidates = max_candidates
        self.generation_budget_s = generation_budget_s
        self.verification_budget_s = verification_budget_s
        self.verification_horizon_s = verification_horizon_s
        self.runtime = RuntimeOntology(release=catalogue.release)
        self.assembled: Dict[str, List[str]] = {}       # trigger -> assemblies generated for it
        self.assembly_counter = 0
        self.failsafe_reported = False
        self.log: Callable[[str, dict], None] = lambda category, payload: None   # set by the core
        self.weights = {v: float(spec.get('weight', 0.0)) for v, spec in selfmodel.model.values.items()}
        self.pre_approved: Set[str] = set()
        self.pending: Dict[str, Tuple[Decision, float]] = {}
        self.attempts: Dict[str, int] = {}          # '<adaptation>@<stack>' -> executions
        self.reported: Dict[str, int] = {}          # adaptation -> highest level reported at
        self.no_alternative_reported: Set[str] = set()
        self.hold_until: Dict[str, float] = {}      # trigger or component -> settle/pending hold
        self.counter = 0
        self.last: Optional[CycleResult] = None

    # ------------------------------------------------------------------------------ helpers
    def _next_id(self) -> str:
        self.counter += 1
        return f'D{self.counter:05d}'

    def pre_approve(self, ids: List[str]) -> List[str]:
        """Only pre-approvable VERIFIED catalogue adaptations (Table 7, Table 10)."""
        accepted = [i for i in ids if i in self.catalogue and self.catalogue[i].pre_approvable
                    and self.catalogue[i].label == VERIFIED]
        self.pre_approved.update(accepted)
        return accepted

    def adaptation(self, adaptation_id: str) -> Optional[Adaptation]:
        """A catalogue adaptation or a dynamic assembly of the run-time ontology."""
        if adaptation_id in self.catalogue:
            return self.catalogue[adaptation_id]
        return self.runtime.get(adaptation_id)

    @staticmethod
    def triggers(sit: Situation, catalogue: Catalogue) -> List[str]:
        active = []
        for comp, status in sorted(sit.components.items()):
            key = f'component_unavailable:{comp}'
            if status == UNAVAILABLE and catalogue.mentions(key):
                active.append(key)
        for function, status in sorted(sit.functions.items()):
            if status == UNAVAILABLE:
                active.append(f'function_status:{function}')
        for req, status in sorted(sit.requirements.items()):
            if status == VIOLATED:
                active.append(f'requirement_violated:{req}')
        return active

    def _facts(self, trigger: str, sit: Situation) -> List[str]:
        kind, subject = trigger.split(':', 1)
        facts = []
        if kind == 'component_unavailable':
            facts.append(f'component {subject} is UNAVAILABLE')
        elif kind == 'function_status':
            missing = ', '.join(sit.function_missing.get(subject, []))
            facts.append(f'function {subject} is {sit.functions.get(subject)} (missing: {missing})')
        else:
            spec = self.sm.model.requirements[subject]
            value = sit.metrics.get(spec['metric'])
            op = '<=' if spec['op'] == 'LE' else '>='
            shown = f'{value:.2f}' if isinstance(value, (int, float)) else str(value)
            facts.append(f'requirement {subject} VIOLATED: {spec["metric"]} = {shown}, required {op} {spec["threshold"]}')
        affected = sit.affected()
        if affected['objectives']:
            facts.append('objectives affected: ' + ', '.join(f'{o} {sit.objectives[o]}' for o in affected['objectives']))
        if affected['values']:
            facts.append('values decreased: ' + ', '.join(affected['values']))
        return facts

    def _applicable(self, ad: Adaptation, sit: Situation, predicates: Dict[str, bool],
                    stack: str) -> Tuple[bool, str]:
        if any(not predicates.get(p, False) for p in ad.requires):
            return False, ''
        if isinstance(ad, DynamicAssembly):
            current = self.sm.configuration[stack or 'active'].get(ad.function)
            missing = [c for c in ad.design_requires if sit.components.get(c) != AVAILABLE]
            return (current != ad.design and not missing), ad.design
        if ad.kind in NODE_KINDS:
            # the receiving computer is up, and some node still runs elsewhere (C-22)
            return (sit.components.get(ad.host) == AVAILABLE
                    and any(self.sm.host_of(n) != ad.host for n in ad.nodes)), ''
        if ad.kind == 'SUBSTITUTE_FUNCTION_DESIGN':
            design = self.sm.best_alternative(ad.function, sit.components, stack or 'active')
            return (design is not None), (design or '')
        if ad.kind == 'REWEIGHT_FUSION':
            current = self.sm.configuration[stack or 'active'].get(ad.function)
            if ad.design and current == ad.design:
                return False, ''
            if ad.design and self.sm.design_missing(ad.function, ad.design, sit.components):
                return False, ''
            return True, ad.design
        if ad.target == 'HARDWARE' and ad.component:
            return sit.components.get(ad.component) != AVAILABLE, ''
        if ad.kind == 'CHANGE_OBJECTIVE':
            current = str(self.sm.observations.mission.get('objective', ''))
            spec = self.sm.model.objectives.get(current, {})
            if spec.get('fallback') and sit.objectives.get(current) != 'FAILED':
                return False, ''   # already pursuing a fallback (minimal-risk) objective
            return current != ad.objective, ''
        return True, ''

    def _score(self, ad: Adaptation, design: str, predicates: Dict[str, bool]) -> float:
        score = ad.value_score(self.weights)
        if any(predicates.get(p, False) for p in ad.prefer_if):
            score += 1.0
        if isinstance(ad, DynamicAssembly):
            score += ad.quality
        elif design:
            score += float(self.sm.model.functions[ad.function]['designs'][design].get('quality', 0.0))
        return score

    def _held(self, trigger: str, sit: Situation, now: float) -> bool:
        if self.hold_until.get(trigger, -1.0) > now:
            return True
        kind, subject = trigger.split(':', 1)
        if kind == 'function_status':
            functions = [subject]
        elif kind == 'requirement_violated':
            # a requirement on a function waits too, while a missing component of that
            # function settles after a hardware action (e.g. a power cycle)
            functions = [f for f, spec in self.sm.model.functions.items()
                         if subject in spec.get('requirements', [])]
        else:
            functions = []
        for function in functions:
            for comp in sit.function_missing.get(function, []):
                for key in (comp, self.sm.host_of(comp)):
                    if key and self.hold_until.get(f'component_unavailable:{key}', -1.0) > now:
                        return True      # settling after an action on the component or its computer
        return False

    # ------------------------------------------------------------------ dynamic assemblies
    def _dynamic(self, trigger: str, sit: Situation, now: float, level: Level, evaluation) -> List[DynamicAssembly]:
        """AssembleDynamic, CheckHardConstraints and VerifyConfiguration for one trigger."""
        function = trigger.split(':', 1)[1]
        ids = self.assembled.get(trigger)
        if ids is None:
            request = GenerationRequest(function, trigger, self.sm, sit, self.max_candidates,
                                        self.generation_budget_s, now, self.assembly_counter + 1)
            assemblies = list(self.generator.generate(request))[:self.max_candidates]
            self.assembly_counter += len(assemblies)
            ids = []
            for a in assemblies:
                if a.label != NOT_VERIFIED or a.pre_approvable:     # a generator cannot make VERIFIED
                    a = dataclasses.replace(a, label=NOT_VERIFIED, pre_approvable=False)
                record = self.runtime.add(a, now)
                ids.append(a.id)
                self.log('assembly', dict(record.to_dict(), event='generated', trigger=trigger))
            if not assemblies:
                self.log('assembly', {'event': 'none_generated', 'trigger': trigger,
                                      'method': getattr(self.generator, 'method', '')})
            self.assembled[trigger] = ids
        kept = []
        for aid in ids:
            record = self.runtime.records[aid]
            if record.state == 'DISCARDED':
                continue
            a = record.assembly
            conflicts, degrades = self.application.hard_constraint_inputs(a, sit, self.sm.observations, evaluation)
            result = check_hard_constraints(a, level, self.ceiling, self.sm.model, sit, conflicts, degrades)
            changed = record.hard_constraints != result.results
            record.hard_constraints = dict(result.results)
            if not result.satisfied and not only_below_level(result, a, level, self.ceiling):
                if record.state != 'REJECTED' or changed:
                    self.log('assembly', {'event': 'rejected', 'id': a.id, 't': now,
                                          'violations': result.violations})
                record.state = 'REJECTED'
                continue
            if result.satisfied and not record.evidence:
                evidence = bounded(self.verifier.verify(VerificationRequest(
                    a, self.sm, sit, self.verification_budget_s, self.verification_horizon_s, now)),
                    self.verification_budget_s)
                if evidence is not None:
                    record.evidence.append(evidence)
                    self.log('verification', {'id': a.id, 't': now, 'evidence': evidence.to_dict()})
                    if evidence.verdict == VERDICT_FAILED:
                        record.state = 'DISCARDED'
                        continue
            record.state = 'CANDIDATE'
            kept.append(a)
        return kept

    # ------------------------------------------------------------------------------- cycle
    def cycle(self, now: float, level: Level, fault: bool = False, mode: str = STATIC) -> CycleResult:
        """One reasoning period: Analyse, Anticipate, Plan (classification by level and label)."""
        sm = self.sm
        obs = sm.observations
        evaluation = self.application.evaluate(obs)
        derived, predicates, anticipations = evaluation
        sit = sm.infer(now, derived)
        decisions: List[Decision] = []
        self._expire(now, decisions)
        if fault or level < Level.L1:
            self.last = CycleResult(sit, anticipations, predicates, decisions)
            return self.last

        active = self.triggers(sit, self.catalogue)
        referenced = {ad.id for t in active for ad in self.catalogue.for_trigger(t)}
        for aid in list(self.reported):
            if aid not in referenced:
                del self.reported[aid]
        for key in list(self.attempts):
            if key.split('@')[0] not in referenced:
                del self.attempts[key]
        self.no_alternative_reported &= set(active)
        for key in list(self.assembled):
            if key not in active:
                del self.assembled[key]          # a new episode assembles again
        failsafe = bool(predicates.get(FAILSAFE_ACTIVE, False))
        if failsafe and not self.failsafe_reported:
            self.log('failsafe', {'event': 'active', 't': now,
                                  'detail': 'FCS failsafe in progress: A3Sys stops its own objective changes (P-2, AN-10)'})
        self.failsafe_reported = failsafe
        for key in list(self.hold_until):
            if key not in active and key.startswith('requirement_violated'):
                del self.hold_until[key]

        for trigger in active:
            if self._held(trigger, sit, now):
                continue
            if any(d.trigger == trigger for d, _ in self.pending.values()):
                continue
            candidates = []

            def consider(ad: Adaptation) -> None:
                outcome, required, stack = ad.classify(level, ad.id in self.pre_approved, self.shadow_available,
                                                       mode, self.deployment)
                if failsafe and ad.target == 'MISSION' and outcome in (EXECUTE_ACTIVE, PENDING):
                    outcome = ADVISED if level >= Level.L2 else WOULD_HAVE   # the failsafe prevails (P-2)
                exec_stack = stack or 'active'
                if outcome in (EXECUTE_ACTIVE, EXECUTE_SHADOW, PENDING) and \
                        self.attempts.get(f'{ad.id}@{exec_stack}', 0) >= ad.max_attempts:
                    return
                if outcome in (WOULD_HAVE, ADVISED) and self.attempts.get(f'{ad.id}@active', 0) >= ad.max_attempts:
                    return
                ok, design = self._applicable(ad, sit, predicates, stack)
                if not ok:
                    return
                candidates.append((ad.priority, self._score(ad, design, predicates), ad, design, outcome, required, stack))

            for ad in self.catalogue.for_trigger(trigger):
                consider(ad)
            effective = [c for c in candidates if c[2].target != 'PEOPLE']
            if not effective and mode == DYNAMIC and self.generator is not None and \
                    trigger.startswith('function_status:'):
                for assembly in self._dynamic(trigger, sit, now, level, evaluation):
                    consider(assembly)
                effective = [c for c in candidates if c[2].target != 'PEOPLE']
            if not effective:
                tried = any(k.split('@')[0] in {a.id for a in self.catalogue.for_trigger(trigger)}
                            for k in self.attempts)
                if trigger.startswith(('function_status', 'requirement_violated')) and not tried and \
                        trigger not in self.no_alternative_reported:
                    self.no_alternative_reported.add(trigger)
                    decisions.append(Decision(
                        decision_id=self._next_id(), adaptation_id='', kind='NO_ALTERNATIVE', target='PEOPLE',
                        required_level=int(Level.L1), state=NO_ALTERNATIVE, trigger=trigger, level=int(level), t=now,
                        reasons=self._facts(trigger, sit) + ['no adaptation available in the verified catalogue (P-7); waiting for human input']))
                if not candidates:
                    continue
            # SelectByValue: priority, value score, VERIFIED preferred at equal value (P-3)
            candidates.sort(key=lambda c: (-c[0], -round(c[1], 9), c[2].label != VERIFIED, c[2].id))
            _, score, ad, design, outcome, required, stack = candidates[0]
            if outcome in (WOULD_HAVE, ADVISED):
                if self.reported.get(ad.id, -1) >= int(level):
                    continue
                self.reported[ad.id] = int(level)
            reasons = self._facts(trigger, sit) + [ad.reason, f'selected by value score {score:.2f}'] + \
                ([f'alternative design {design}'] if design else [])
            record = self.runtime.records.get(ad.id)
            if record is not None:
                reasons += [f'label NOT-VERIFIED, mode {mode} (P-3, Table 10)'] + list(ad.inferred_from)
                reasons.append('hard constraints satisfied' if all(record.hard_constraints.values()) else
                               'hard constraints: only the level in force is below the level it needs')
                reasons += [f'verifier {e.method}: {e.verdict} ({e.summary})' for e in record.evidence]
                record.state = 'SELECTED'
            if failsafe and ad.target == 'MISSION':
                reasons.append('an FCS failsafe is in progress: the objective change is not made (P-2, AN-10)')
            pre_approved = outcome == EXECUTE_ACTIVE and level == Level.L4
            decision = Decision(
                decision_id=self._next_id(), adaptation_id=ad.id, kind=ad.kind, target=ad.target,
                required_level=int(required), state=outcome, trigger=trigger, level=int(level), t=now,
                stack=stack, design=design, params=dict(ad.params), objective=ad.objective,
                node=ad.node, argument=ad.argument or ad.objective,
                reasons=reasons,
                value_changes=dict(ad.value_changes),
                confirmed=pre_approved, label=ad.label, mode=mode, pre_approved=pre_approved,
                hard_constraints=dict(record.hard_constraints) if record else {},
                evidence=[e.to_dict() for e in record.evidence] if record else [],
                host=ad.host, nodes=list(ad.nodes))
            if outcome == PENDING:
                self.pending[decision.decision_id] = (decision, now + self.confirmation_timeout_s)
                self.hold_until[trigger] = now + self.confirmation_timeout_s
                if ad.component:
                    self.hold_until[f'component_unavailable:{ad.component}'] = now + self.confirmation_timeout_s
            elif outcome in (EXECUTE_ACTIVE, EXECUTE_SHADOW):
                self.attempts[f'{ad.id}@{stack or "active"}'] = self.attempts.get(f'{ad.id}@{stack or "active"}', 0) + 1
                self.hold_until[trigger] = now + ad.settle_s
                if ad.component:
                    self.hold_until[f'component_unavailable:{ad.component}'] = now + ad.settle_s
            decisions.append(decision)
        self.last = CycleResult(sit, anticipations, predicates, decisions)
        return self.last

    # ------------------------------------------------------------------------ confirmations
    def confirm(self, decision_id: str, approved: bool, now: float) -> Optional[Decision]:
        entry = self.pending.pop(decision_id, None)
        if entry is None:
            return None
        decision, _ = entry
        self.hold_until.pop(decision.trigger, None)
        ad = self.adaptation(decision.adaptation_id)
        if ad.component:
            self.hold_until.pop(f'component_unavailable:{ad.component}', None)
        if approved:
            decision.state = EXECUTE_ACTIVE
            decision.confirmed = True
            key = f'{ad.id}@active'
            self.attempts[key] = self.attempts.get(key, 0) + 1
            self.hold_until[decision.trigger] = now + ad.settle_s
            if ad.component:
                self.hold_until[f'component_unavailable:{ad.component}'] = now + ad.settle_s
        else:
            decision.state = REJECTED
            key = f'{ad.id}@active'
            self.attempts[key] = ad.max_attempts      # do not propose it again in this episode
        return decision

    def cancel_pending(self, reason: str, now: float) -> List[Decision]:
        """Lowering cancels pending confirmations (AU-10)."""
        cancelled = []
        for did in list(self.pending):
            decision, _ = self.pending.pop(did)
            self.hold_until.pop(decision.trigger, None)
            decision.state = EXPIRED
            decision.reasons.append(reason)
            cancelled.append(decision)
        return cancelled

    def _expire(self, now: float, out: List[Decision]) -> None:
        for did in list(self.pending):
            decision, deadline = self.pending[did]
            if now >= deadline:
                del self.pending[did]
                decision.state = EXPIRED
                decision.reasons.append('confirmation timed out')
                out.append(decision)

    def on_executed(self, decision: Decision) -> None:
        """Update the knowledge of the stack configuration after an executed adaptation."""
        ad = self.adaptation(decision.adaptation_id)
        if decision.target == 'STACK' and ad is not None and ad.kind not in NODE_KINDS:
            stack = decision.stack or 'active'
            if isinstance(ad, DynamicAssembly):
                # the assembled design joins the run-time ontology (never the release ontology)
                self.sm.runtime_designs.setdefault(ad.function, {})[ad.design] = {
                    'requires': list(ad.design_requires), 'quality': ad.quality, 'label': NOT_VERIFIED,
                    'assembly': ad.id}
                self.runtime.records[ad.id].state = 'EXECUTED'
            if decision.design:
                self.sm.configuration[stack][ad.function] = decision.design
            params = {k: v for k, v in decision.params.items() if k != 'assembly'}
            if params:
                self.sm.parameters[stack].update(params)
