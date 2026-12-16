# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (P-3, P-11, Table 7, Table 10, Appendix B) / SysML
#           A3SysMetamodel::Adaptation, Catalogue, AdaptationKind, AdaptationTargetKind,
#           LabelAdmissible, PreApprovalAllowed
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The closed catalogue of VERIFIED adaptations, and the level and label check of each one.

Catalogue adaptations are VERIFIED. Dynamic assemblies (a3sys.core.dynamic) are adaptations
labelled NOT-VERIFIED; they are classified by the same rules plus Table 10.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import yaml

from .levels import (LABELS, STATIC, VERIFIED, Level, label_admissible, pre_approval_allowed)

KINDS = ('SUBSTITUTE_FUNCTION_DESIGN', 'REWEIGHT_FUSION', 'SET_PARAMETERS', 'POWER_CYCLE_NODE',
         'SWITCH_NODE_POWER', 'CHANGE_OBJECTIVE', 'REQUEST_REPLAN', 'RECOMMEND',
         'MIGRATE_NODE', 'FMS_FAILOVER')
NODE_KINDS = ('MIGRATE_NODE', 'FMS_FAILOVER')     # node start, stop or move between computers (C-22)
TARGETS = ('PEOPLE', 'STACK', 'HARDWARE', 'MISSION')
CHANGE_DELTA = {'INCREASED': 1.0, 'PRESERVED': 0.0, 'DECREASED': -1.0}

# Proposed outcomes of the classification by level (AU-04, AD-10)
WOULD_HAVE = 'WOULD_HAVE'
ADVISED = 'ADVISED'
EXECUTE_SHADOW = 'EXECUTE_SHADOW'
EXECUTE_ACTIVE = 'EXECUTE_ACTIVE'
PENDING = 'PENDING_CONFIRMATION'


class CatalogueError(Exception):
    pass


@dataclass(frozen=True)
class Adaptation:
    id: str
    kind: str
    target: str
    trigger: Dict[str, Tuple[str, ...]]
    function: str = ''
    design: str = ''
    params: Dict = field(default_factory=dict, hash=False, compare=False)
    objective: str = ''
    component: str = ''
    node: str = ''
    argument: str = ''
    requires: Tuple[str, ...] = ()
    prefer_if: Tuple[str, ...] = ()
    priority: int = 0
    max_attempts: int = 1
    settle_s: float = 3.0
    pre_approvable: bool = False
    value_changes: Dict[str, str] = field(default_factory=dict, hash=False, compare=False)
    reason: str = ''
    label: str = VERIFIED

    @property
    def host(self) -> str:
        """MIGRATE_NODE, FMS_FAILOVER: the companion computer the nodes go to."""
        return str(self.params.get('host', '')) if self.kind in NODE_KINDS else ''

    @property
    def nodes(self) -> Tuple[str, ...]:
        return tuple(self.params.get('nodes', ()) or ()) if self.kind in NODE_KINDS else ()

    def triggers(self) -> List[str]:
        return [f'{kind}:{subject}' for kind, subjects in self.trigger.items() for subject in subjects]

    def minimum_level(self) -> Level:
        """Lowest level at which the adaptation has any effect (Table 7)."""
        return {'PEOPLE': Level.L2, 'STACK': Level.L3, 'HARDWARE': Level.L4, 'MISSION': Level.L5}[self.target]

    def classify(self, level: Level, pre_approved: bool, shadow_available: bool,
                 mode: str = STATIC, deployment: str = '') -> Tuple[str, Level, str]:
        """Outcome at the level in force: (outcome, level the effect needs, stack).

        Table 7 by target, then Table 10 by label: a NOT-VERIFIED adaptation is never
        pre-approved, and where its label is not admissible (STATIC mode, or L5 outside A3Sys-M
        and A3Sys-S) it is only a would-have or advised decision.
        """
        level = Level(level)
        if self.label != VERIFIED:
            pre_approved = pre_approved and pre_approval_allowed(self.label)
            if not label_admissible(self.label, mode, level, deployment):
                return (ADVISED if level >= Level.L2 else WOULD_HAVE), self.minimum_level(), ''
        if self.target == 'PEOPLE':
            return (ADVISED if level >= Level.L2 else WOULD_HAVE), Level.L2, ''
        if self.target == 'STACK':
            if level >= Level.L5:
                return EXECUTE_ACTIVE, Level.L5, 'active'
            if level == Level.L4:
                return (EXECUTE_ACTIVE if pre_approved else PENDING), Level.L4, 'active'
            if level == Level.L3 and shadow_available:
                return EXECUTE_SHADOW, Level.L3, 'shadow'
            return (ADVISED if level >= Level.L2 else WOULD_HAVE), Level.L3, ''
        if self.target == 'HARDWARE':
            if level >= Level.L5:
                return EXECUTE_ACTIVE, Level.L5, ''
            if level == Level.L4:
                return (EXECUTE_ACTIVE if pre_approved else PENDING), Level.L4, ''
            return (ADVISED if level >= Level.L2 else WOULD_HAVE), Level.L4, ''
        # MISSION
        if level >= Level.L5:
            return EXECUTE_ACTIVE, Level.L5, ''
        return (ADVISED if level >= Level.L2 else WOULD_HAVE), Level.L5, ''

    def value_score(self, weights: Dict[str, float]) -> float:
        return sum(weights.get(v, 0.0) * CHANGE_DELTA.get(c, 0.0) for v, c in self.value_changes.items())


class Catalogue:
    def __init__(self, name: str, release: str, adaptations: Dict[str, Adaptation]):
        self.name = name
        self.release = release
        self.adaptations = adaptations

    def __getitem__(self, key: str) -> Adaptation:
        return self.adaptations[key]

    def __contains__(self, key: str) -> bool:
        return key in self.adaptations

    def for_trigger(self, trigger: str) -> List[Adaptation]:
        return [a for a in self.adaptations.values() if trigger in a.triggers()]

    def mentions(self, trigger: str) -> bool:
        return bool(self.for_trigger(trigger))

    @classmethod
    def load(cls, path: str, model=None) -> 'Catalogue':
        with open(path, 'r', encoding='utf-8') as handle:
            data = yaml.safe_load(handle)
        adaptations = {}
        for aid, spec in (data.get('adaptations') or {}).items():
            kind = spec.get('kind')
            target = spec.get('target')
            if kind not in KINDS:
                raise CatalogueError(f'{aid}: unknown kind {kind}')
            if target not in TARGETS:
                raise CatalogueError(f'{aid}: unknown target {target}')
            trigger = {k: tuple(v if isinstance(v, list) else [v]) for k, v in (spec.get('trigger') or {}).items()}
            ad = Adaptation(
                id=aid, kind=kind, target=target, trigger=trigger,
                function=spec.get('function', ''), design=spec.get('design', ''),
                params=dict(spec.get('params', {}) or {}), objective=spec.get('objective', ''),
                component=spec.get('component', ''), node=spec.get('node', ''),
                argument=str(spec.get('argument', '')),
                requires=tuple(spec.get('requires', []) or []),
                prefer_if=tuple(spec.get('prefer_if', []) or []),
                priority=int(spec.get('priority', 0)), max_attempts=int(spec.get('max_attempts', 1)),
                settle_s=float(spec.get('settle_s', 3.0)),
                pre_approvable=bool(spec.get('pre_approvable', False)),
                value_changes=dict(spec.get('value_changes', {}) or {}),
                reason=str(spec.get('reason', '')),
                label=str(spec.get('label', VERIFIED)),
            )
            if ad.label not in LABELS:
                raise CatalogueError(f'{aid}: unknown label {ad.label}')
            if ad.label != VERIFIED:
                raise CatalogueError(f'{aid}: the catalogue holds only VERIFIED adaptations (P-3)')
            if ad.pre_approvable and not pre_approval_allowed(ad.label):
                raise CatalogueError(f'{aid}: only VERIFIED adaptations may be pre-approvable')
            if ad.kind in NODE_KINDS and (ad.target != 'STACK' or not ad.host or not ad.nodes):
                raise CatalogueError(f'{aid}: {ad.kind} acts on the stack and needs params host and nodes')
            if model is not None:
                absent = [c for c in (ad.component, ad.host) + ad.nodes
                          if c and c in getattr(model, 'excluded', {})]
                if absent:
                    continue        # acts on a component this deployment does not have (e.g. S18 on A-1)
                cls._check(ad, model)
            adaptations[aid] = ad
        return cls(str(data.get('catalogue', 'catalogue')), str(data.get('release', '')), adaptations)

    @staticmethod
    def _check(ad: Adaptation, model) -> None:
        if ad.function and ad.function not in model.functions:
            raise CatalogueError(f'{ad.id}: unknown function {ad.function}')
        if ad.objective and ad.objective not in model.objectives:
            raise CatalogueError(f'{ad.id}: unknown objective {ad.objective}')
        for value in ad.value_changes:
            if value not in model.values:
                raise CatalogueError(f'{ad.id}: unknown value {value}')
        if ad.target == 'HARDWARE' and ad.component:
            if model.components.get(ad.component, {}).get('flight_critical'):
                raise CatalogueError(f'{ad.id}: {ad.component} is flight critical (S11)')
            if model.components.get(ad.component, {}).get('inside_fcs'):
                raise CatalogueError(f'{ad.id}: {ad.component} is inside the FCS (CO-03)')
        if ad.kind in NODE_KINDS:
            for name in (ad.host,) + ad.nodes:
                if name not in model.components:
                    raise CatalogueError(f'{ad.id}: unknown component {name}')
            for node in ad.nodes:
                spec = model.components[node]
                if spec.get('flight_critical') or spec.get('inside_fcs'):
                    raise CatalogueError(f'{ad.id}: {node} cannot be migrated (flight critical or inside the FCS)')


def find(catalogue: Catalogue, adaptation_id: str) -> Optional[Adaptation]:
    return catalogue.adaptations.get(adaptation_id)
