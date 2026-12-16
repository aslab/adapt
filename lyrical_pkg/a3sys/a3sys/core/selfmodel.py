# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3 b self-model, observers; Appendix B; SA-01..SA-12; C-22)
#           SysML A3SysMetamodel (AIRSHIP metamodel + SysSelf value layer; FcsFailsafe;
#           Component::insideFcs, hostedOn, realizes; RuntimeOntology)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Run-time self-model: the application model (ABox) plus the observed and inferred state.

The structure follows the AIRSHIP metamodel: Objective <- Function <- FunctionDesign ->
Component, with FunctionRequirements bound to metrics, plus the SysSelf value layer. The
status inference implemented here is the closed-world rule set of the OWL model (status of
components -> requirements -> functions -> objectives -> values -> system); the OWL export and
consistency check with a Java reasoner (Pellet/HermiT) is in owl.py (SA-03).

Model v3 adds to the components the companion computer that hosts a software node
(`hosted_on`, C-22) and whether a sensor is inside the FCS (`inside_fcs`, read through MAVLink
and never configured, CO-03), the functions each component can realise (`realizes`, used by the
configuration generator), and the FCS failsafes as known behaviours (`failsafes`, SA-11). The
allocation of nodes to computers is observed (SA-12): a node is unavailable when the computer
that hosts it is. Run-time designs, built by dynamic assemblies, live beside the model's
designs and never change the release ontology (P-6, P-11).
"""
import copy
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import yaml

from .phases import COMPLETED as PHASE_COMPLETED, PHASE_ROLES, UNKNOWN_PHASES, phase_matches, phase_role

AVAILABLE = 'AVAILABLE'
UNAVAILABLE = 'UNAVAILABLE'
NOMINAL = 'NOMINAL'
DEGRADED = 'DEGRADED'
SATISFIED = 'SATISFIED'
VIOLATED = 'VIOLATED'
UNKNOWN = 'UNKNOWN'
INACTIVE = 'INACTIVE'
IN_PROGRESS = 'IN_PROGRESS'
AT_RISK = 'AT_RISK'
PREDICTED_UNACHIEVABLE = 'PREDICTED_UNACHIEVABLE'
FAILED = 'FAILED'
COMPLETED = 'COMPLETED'
DECREASED = 'DECREASED'
ONLINE = 'ONLINE'


class ModelError(Exception):
    """The application model is inconsistent (SA-03): A3Sys enters Fault."""


@dataclass
class ApplicationModel:
    name: str
    version: str
    values: Dict[str, dict]
    stakeholders: Dict[str, List[str]]
    components: Dict[str, dict]
    functions: Dict[str, dict]
    requirements: Dict[str, dict]
    objectives: Dict[str, dict]
    parameters: Dict[str, float]
    phase_roles: Dict[str, str] = field(default_factory=dict)   # application phase -> generic role
    failsafes: Dict[str, dict] = field(default_factory=dict)    # FCS failsafes (SA-11)
    excluded: Dict[str, str] = field(default_factory=dict)      # components not in this deployment

    @classmethod
    def load(cls, path: str, deployment: str) -> 'ApplicationModel':
        with open(path, 'r', encoding='utf-8') as handle:
            data = yaml.safe_load(handle)
        model = cls(
            name=data.get('model', 'application_model'),
            version=str(data.get('version', '')),
            values=data.get('values', {}),
            stakeholders=data.get('stakeholders', {}),
            components={k: (v or {}) for k, v in data.get('components', {}).items()},
            functions=data.get('functions', {}),
            requirements=data.get('requirements', {}),
            objectives=data.get('objectives', {}),
            parameters=data.get('parameters', {}),
            phase_roles=dict(data.get('phase_roles') or {}),
            failsafes={k: (v or {}) for k, v in (data.get('failsafes') or {}).items()},
        )
        model.restrict_to(deployment)
        model.check()
        return model

    def restrict_to(self, deployment: str) -> None:
        """Keep only the elements provided in this deployment (one application model per deployment)."""
        self.excluded = {k: 'not in ' + deployment for k, v in self.components.items()
                         if deployment not in v.get('deployments', [deployment])}
        self.components = {k: v for k, v in self.components.items() if k not in self.excluded}
        for function in self.functions.values():
            function['designs'] = {k: v for k, v in function.get('designs', {}).items()
                                   if deployment in (v or {}).get('deployments', [deployment])}

    def check(self) -> None:
        """Structural consistency (the part of SA-03 that needs no DL reasoner)."""
        errors = []
        for fname, function in self.functions.items():
            designs = function.get('designs', {})
            if not designs:
                errors.append(f'function {fname} has no design')
            if function.get('default') not in designs:
                errors.append(f'function {fname}: default design {function.get("default")} not defined')
            for dname, design in designs.items():
                for comp in design.get('requires', []):
                    if comp not in self.components:
                        errors.append(f'design {dname} requires unknown component {comp}')
            for req in function.get('requirements', []):
                if req not in self.requirements:
                    errors.append(f'function {fname}: unknown requirement {req}')
        for oname, objective in self.objectives.items():
            for fname in objective.get('functions', []):
                if fname not in self.functions:
                    errors.append(f'objective {oname}: unknown function {fname}')
            for req in objective.get('requirements', []):
                if req not in self.requirements:
                    errors.append(f'objective {oname}: unknown requirement {req}')
            for value in objective.get('values', []):
                if value not in self.values:
                    errors.append(f'objective {oname}: unknown value {value}')
            for fb in objective.get('fallbacks', []):
                if fb not in self.objectives:
                    errors.append(f'objective {oname}: unknown fallback {fb}')
        for rname, req in self.requirements.items():
            if req.get('op') not in ('LE', 'GE'):
                errors.append(f'requirement {rname}: op must be LE or GE')
        for sname, values in self.stakeholders.items():
            for value in values:
                if value not in self.values:
                    errors.append(f'stakeholder {sname}: unknown value {value}')
        for cname, comp in self.components.items():
            host = comp.get('hosted_on')
            if host is not None and host not in self.components:
                errors.append(f'component {cname}: hosted on unknown component {host}')
            if host == cname:
                errors.append(f'component {cname}: hosted on itself')
            for fname in comp.get('realizes', []) or []:
                if fname not in self.functions:
                    errors.append(f'component {cname}: realizes unknown function {fname}')
        for fsname, failsafe in self.failsafes.items():
            for req in failsafe.get('watches', []) or []:
                if req not in self.requirements:
                    errors.append(f'failsafe {fsname}: watches unknown requirement {req}')
            if float(failsafe.get('timeout_s', 0.0)) < 0:
                errors.append(f'failsafe {fsname}: negative timeout')
        for pname, role in self.phase_roles.items():
            if role not in PHASE_ROLES:
                errors.append(f'phase_roles: {pname} maps to {role}, not one of {", ".join(PHASE_ROLES)}')
            if pname in PHASE_ROLES or pname in UNKNOWN_PHASES:
                errors.append(f'phase_roles: {pname!r} is a generic name, not an application phase')
        if errors:
            raise ModelError('; '.join(errors))

    def param(self, name: str, default: float = 0.0):
        return self.parameters.get(name, default)

    def hosts(self) -> List[str]:
        """Companion computers: the components that host at least one node (C-22)."""
        return sorted({c.get('hosted_on') for c in self.components.values() if c.get('hosted_on')})

    def hosted_nodes(self, host: str) -> List[str]:
        return sorted(n for n, c in self.components.items() if c.get('hosted_on') == host)

    def mission_objectives(self) -> List[str]:
        """Objectives that fallbacks can replace (those with fallbacks), in model order."""
        return [o for o, spec in self.objectives.items() if spec.get('fallbacks')]

    def default_objective(self) -> str:
        """Objective in force when the system reports none: the first mission objective, else the
        first objective that is not a fallback."""
        missions = self.mission_objectives()
        if missions:
            return missions[0]
        return next((o for o, spec in self.objectives.items() if not spec.get('fallback')), '')


@dataclass
class Observations:
    """Everything the observers have written into the self-model (the input of one cycle).

    components, metrics, mission and environment are read by the generic core; power_nodes is
    the power state of the nodes that feed components (Component.aigNode, C-18); app holds any
    application-specific state an application wants recorded with the cycle (for replay and
    debriefing), keyed by the application.
    """

    components: Dict[str, dict] = field(default_factory=dict)   # name -> {ok, last_seen, metrics}
    metrics: Dict[str, float] = field(default_factory=dict)
    mission: Dict[str, object] = field(default_factory=dict)
    environment: Dict[str, float] = field(default_factory=dict)
    power_nodes: Dict[str, bool] = field(default_factory=dict)
    app: Dict[str, object] = field(default_factory=dict)
    allocation: Dict[str, str] = field(default_factory=dict)    # node -> companion computer (SA-12)

    def snapshot(self) -> dict:
        return copy.deepcopy({'components': self.components, 'metrics': self.metrics,
                              'mission': self.mission, 'environment': self.environment,
                              'power_nodes': self.power_nodes, 'app': self.app,
                              'allocation': self.allocation})

    @classmethod
    def from_snapshot(cls, data: dict) -> 'Observations':
        data = copy.deepcopy(data)
        if 'power' in data and 'power_nodes' not in data:      # logs of release 2.0.0
            data['power_nodes'] = dict((data.get('power') or {}).get('nodes', {}))
        known = {'components', 'metrics', 'mission', 'environment', 'power_nodes', 'app', 'allocation'}
        return cls(**{k: v for k, v in data.items() if k in known})


class Observers:
    """Generic observers (T7.2 item 2): turn health and performance signals into statuses and metrics.

    The core feeds diagnostics, mission and stack configuration; an application adds its own
    signals through component_seen, set_metrics, power_nodes, environment and app_state
    (a3sys.core.application).
    """

    DIAG_OK = (0, 1)        # diagnostic_msgs OK, WARN
    DIAG_BAD = (2, 3)       # ERROR, STALE

    def __init__(self, model: ApplicationModel, observations: Observations):
        self.model = model
        self.obs = observations

    def diagnostic(self, name: str, level: int, values: Dict[str, str], now: float) -> None:
        """A diagnostic_msgs status: component health, and its numeric values as metrics."""
        component = name.split('/')[-1].strip()
        if component not in self.model.components:
            return
        entry = self.obs.components.setdefault(component, {'ok': True, 'last_seen': now, 'metrics': {}})
        entry['ok'] = level in self.DIAG_OK
        entry['last_seen'] = now
        for key, raw in (values or {}).items():
            try:
                number = float(raw)
            except (TypeError, ValueError):
                continue
            entry['metrics'][key] = number
            self.obs.metrics[key] = number

    def component_seen(self, name: str, ok: bool, now: float, metrics: Optional[Dict[str, float]] = None) -> None:
        """Health of a component observed through another channel than its own diagnostics."""
        if name not in self.model.components:
            return
        entry = self.obs.components.setdefault(name, {'ok': True, 'last_seen': now, 'metrics': {}})
        entry['ok'] = bool(ok)
        entry['last_seen'] = now
        for key, value in (metrics or {}).items():
            entry['metrics'][key] = float(value)
            self.obs.metrics[key] = float(value)

    def set_metrics(self, metrics: Dict[str, float]) -> None:
        """Metrics observed or computed by the application (names as in the requirements)."""
        for key, value in metrics.items():
            self.obs.metrics[key] = float(value)

    def power_nodes(self, nodes: Dict[str, bool]) -> None:
        """Power state of the nodes that feed components; an unpowered node makes them unavailable."""
        self.obs.power_nodes = {str(k): bool(v) for k, v in nodes.items()}

    def environment(self, env: Dict[str, object]) -> None:
        """Environment products; numeric values are also available as metrics."""
        self.obs.environment = dict(env)
        for key, value in env.items():
            if isinstance(value, (int, float)):
                self.obs.metrics[key] = float(value)

    def mission(self, mission: Dict[str, object]) -> None:
        """Mission state: objective and phase, plus any keys an application adds (merged, so that
        generic and application-specific mission inputs can arrive separately)."""
        self.obs.mission.update(mission)

    def app_state(self, key: str, state: object) -> None:
        """Application-specific state recorded with each cycle (not read by the core)."""
        self.obs.app[key] = copy.deepcopy(state)

    def host_status(self, host: str, ok: bool, nodes, now: float, metrics: Optional[Dict[str, float]] = None) -> None:
        """HostObserver (SA-12, IF-16): status of a companion computer and the nodes it runs.

        A node reported by a live host is allocated to it; the allocation of the model
        (hosted_on) holds for the nodes no host has reported."""
        self.component_seen(host, ok, now, metrics)
        if ok:
            for node in nodes or ():
                if node in self.model.components:
                    self.obs.allocation[str(node)] = host


@dataclass
class Situation:
    """Inferred statuses (output of Analyse)."""

    components: Dict[str, str] = field(default_factory=dict)
    requirements: Dict[str, str] = field(default_factory=dict)
    functions: Dict[str, str] = field(default_factory=dict)
    function_missing: Dict[str, List[str]] = field(default_factory=dict)
    objectives: Dict[str, str] = field(default_factory=dict)
    values: Dict[str, str] = field(default_factory=dict)
    system: str = ONLINE
    metrics: Dict[str, float] = field(default_factory=dict)

    def affected(self) -> dict:
        return {
            'components': sorted(k for k, v in self.components.items() if v != AVAILABLE),
            'requirements': sorted(k for k, v in self.requirements.items() if v == VIOLATED),
            'functions': sorted(k for k, v in self.functions.items() if v != NOMINAL),
            'objectives': sorted(k for k, v in self.objectives.items() if v not in (IN_PROGRESS, INACTIVE, COMPLETED)),
            'values': sorted(k for k, v in self.values.items() if v == DECREASED),
        }


class SelfModel:
    """The self-model: application model + configuration of the stacks + observations."""

    def __init__(self, model: ApplicationModel):
        self.model = model
        self.observations = Observations()
        self.observers = Observers(model, self.observations)
        # A3Sys's knowledge of the configuration of the active and shadow stacks.
        self.configuration = {
            'active': {f: spec['default'] for f, spec in model.functions.items()},
            'shadow': {f: spec['default'] for f, spec in model.functions.items()},
        }
        self.parameters = {'active': {}, 'shadow': {}}
        self.situation = Situation()
        # Designs built by dynamic assemblies during the run (run-time ontology, P-11):
        # function -> design -> {'requires': [...], 'quality': q, 'label': 'NOT_VERIFIED'}.
        self.runtime_designs: Dict[str, Dict[str, dict]] = {}

    def design_spec(self, function: str, design: str) -> dict:
        """A design of the release ontology or, failing that, of the run-time ontology."""
        spec = self.model.functions.get(function, {}).get('designs', {}).get(design)
        if spec is None:
            spec = self.runtime_designs.get(function, {}).get(design)
        return spec or {}

    def design_label(self, function: str, design: str) -> str:
        if design in self.model.functions.get(function, {}).get('designs', {}):
            return 'VERIFIED'
        return 'NOT_VERIFIED' if design in self.runtime_designs.get(function, {}) else 'VERIFIED'

    def configuration_labels(self, stack: str = 'active') -> Dict[str, str]:
        """Label of the design in use per function (P-4: reported on fault)."""
        return {f: self.design_label(f, d) for f, d in self.configuration[stack].items()}

    # --------------------------------------------------------------------------- inference
    def component_status(self, name: str, now: float, _depth: int = 0) -> str:
        entry = self.observations.components.get(name)
        if entry is None:
            return UNAVAILABLE
        if not entry.get('ok', False):
            return UNAVAILABLE
        timeout = float(self.model.param('component_timeout_s', 2.0))
        if now - float(entry.get('last_seen', -1e9)) > timeout:
            return UNAVAILABLE
        node = self.model.components.get(name, {}).get('aig_node')
        nodes = self.observations.power_nodes
        if node and node in nodes and not nodes[node]:
            return UNAVAILABLE
        host = self.host_of(name)
        if host and _depth < 3 and self.component_status(host, now, _depth + 1) != AVAILABLE:
            return UNAVAILABLE      # the companion computer that runs the node is lost (S18)
        return AVAILABLE

    def host_of(self, name: str) -> str:
        """Companion computer running a node: observed allocation, else the model's hosted_on."""
        return self.observations.allocation.get(name) or self.model.components.get(name, {}).get('hosted_on') or ''

    @staticmethod
    def evaluate(op: str, value: float, threshold: float) -> bool:
        return value <= threshold if op == 'LE' else value >= threshold

    def requirement_status(self, name: str, metrics: Dict[str, float], phase: str) -> str:
        spec = self.model.requirements[name]
        phases = spec.get('phases')
        if phases and phase not in phases:
            return SATISFIED
        value = metrics.get(spec['metric'])
        if value is None:
            return UNKNOWN
        return SATISFIED if self.evaluate(spec['op'], float(value), float(spec['threshold'])) else VIOLATED

    def design_missing(self, function: str, design: str, components: Dict[str, str]) -> List[str]:
        spec = self.design_spec(function, design)
        return [c for c in spec.get('requires', []) if components.get(c) != AVAILABLE]

    def infer(self, now: float, derived: Dict[str, float]) -> Situation:
        """Analyse: closed-world status inference (SA-08) and impact propagation (SA-09)."""
        sit = Situation()
        metrics = dict(self.observations.metrics)
        metrics.update(derived)
        sit.metrics = metrics
        phase = str(self.observations.mission.get('phase', 'UNKNOWN'))
        for comp in self.model.components:
            sit.components[comp] = self.component_status(comp, now)
        for req in self.model.requirements:
            sit.requirements[req] = self.requirement_status(req, metrics, phase)
        for fname, spec in self.model.functions.items():
            design = self.configuration['active'].get(fname, spec['default'])
            missing = self.design_missing(fname, design, sit.components)
            sit.function_missing[fname] = missing
            if missing:
                sit.functions[fname] = UNAVAILABLE
            elif any(sit.requirements.get(r) == VIOLATED for r in spec.get('requirements', [])):
                sit.functions[fname] = DEGRADED
            else:
                sit.functions[fname] = NOMINAL
        active_objective = str(self.observations.mission.get('objective') or self.model.default_objective())
        for oname, spec in self.model.objectives.items():
            phases = spec.get('phases')
            if spec.get('fallback') and oname != active_objective:
                sit.objectives[oname] = INACTIVE
                continue
            if spec.get('fallbacks') and active_objective != oname and \
                    active_objective in self.model.objectives:
                sit.objectives[oname] = INACTIVE
                continue
            if phases and not phase_matches(phase, phases, self.model.phase_roles):
                sit.objectives[oname] = INACTIVE
                continue
            if phase_role(phase, self.model.phase_roles) == PHASE_COMPLETED and oname == active_objective:
                sit.objectives[oname] = COMPLETED
                continue
            statuses = [sit.functions.get(f, NOMINAL) for f in spec.get('functions', [])]
            predicted = [sit.requirements.get(r) for r in spec.get('requirements', [])]
            if UNAVAILABLE in statuses:
                sit.objectives[oname] = FAILED
            elif VIOLATED in predicted:
                sit.objectives[oname] = PREDICTED_UNACHIEVABLE
            elif DEGRADED in statuses:
                sit.objectives[oname] = AT_RISK
            else:
                sit.objectives[oname] = IN_PROGRESS
        for value in self.model.values:
            decreased = any(
                value in spec.get('values', []) and sit.objectives.get(o) in (AT_RISK, FAILED, PREDICTED_UNACHIEVABLE)
                for o, spec in self.model.objectives.items())
            sit.values[value] = DECREASED if decreased else NOMINAL
        sit.system = DEGRADED if any(v != NOMINAL for v in sit.functions.values()) else ONLINE
        self.situation = sit
        return sit

    def best_alternative(self, function: str, components: Dict[str, str],
                         stack: str = 'active') -> Optional[str]:
        """Alternative search (AD-01): best design != current whose dependencies are all available."""
        current = self.configuration[stack].get(function)
        candidates = []
        for dname, spec in self.model.functions[function]['designs'].items():
            if dname == current:
                continue
            if not self.design_missing(function, dname, components):
                candidates.append((float(spec.get('quality', 0.0)), dname))
        if not candidates:
            return None
        candidates.sort(key=lambda item: (-item[0], item[1]))
        return candidates[0][1]

    def readiness(self, ceiling: str, now: float) -> dict:
        """Pre-mission readiness report (S1, SA-10)."""
        sit = self.situation
        missing = [c for c, s in sit.components.items() if s != AVAILABLE]
        affected_functions = {f: sit.function_missing.get(f, []) for f, s in sit.functions.items() if s != NOMINAL}
        achievable = [o for o, s in sit.objectives.items() if s in (IN_PROGRESS, INACTIVE) and
                      not self.model.objectives[o].get('fallback')]
        return {
            'components_present': sorted(c for c, s in sit.components.items() if s == AVAILABLE),
            'components_missing': sorted(missing),
            'functions_affected': affected_functions,
            'objectives_achievable': sorted(achievable),
            'objectives_not_achievable': sorted(o for o, s in sit.objectives.items()
                                                if s in (FAILED, PREDICTED_UNACHIEVABLE)),
            'values_decreased': sorted(v for v, s in sit.values.items() if s == DECREASED),
            'ceiling': ceiling,
            'all_available': not missing,
        }
