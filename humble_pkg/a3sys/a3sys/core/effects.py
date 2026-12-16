# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3.1, Table 5, Table 10, Figure 6; P-8, P-11; AU-05..AU-08,
#           AU-14; C-22)
#           SysML A3SysArchitecture::Core::EffectPoint and subclasses;
#           A3SysBehavior::Enforcement::GuardedEffect
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Effect points: the only parts of A3Sys that act outside it, each behind its own guard.

Every effect point holds its own AuthorityView (fed by the authority bus) and checks
Permits(level, required) immediately before acting, and the label of the configuration it
applies against the adaptation mode, the level and the deployment (Table 10, AU-14): a
NOT-VERIFIED configuration needs DYNAMIC mode, at L4 a case-by-case confirmation and at L5 a
mock or SIL deployment. The mode is read from the effect point's own view; an unknown or stale
view counts as STATIC. A refused action is logged as an enforcement violation and reported,
which lowers the level to L1.

Transports (how an effect leaves A3Sys) are injected: ROS publishers/clients in the ROS nodes,
direct calls to the mockups in the headless harness.
"""
from typing import Callable, Dict, Optional

from .levels import VERIFIED, AuthorityView, Level, label_admissible

Transport = Callable[..., object]


class EffectRefused(Exception):
    pass


class EffectPoint:
    name = 'effect_point'
    required_level = Level.L1

    def __init__(self, view: AuthorityView, clock: Callable[[], float],
                 log: Callable[[str, dict], None],
                 violation: Callable[[str, str], None],
                 transport: Optional[Dict[str, Transport]] = None):
        self.view = view
        self._clock = clock
        self._log = log
        self._violation = violation
        self._transport = transport or {}
        self.active = False
        self.effects = 0
        self.refusals = 0

    # --- interfaces follow the level (AU-06) -----------------------------------------------
    def on_level_activate(self, level: Level) -> None:
        if level >= self.required_level and not self.active:
            self.active = True
            self._log('interface', {'effect_point': self.name, 'event': 'activated', 'level': Level(level).name})

    def on_level_deactivate(self, level: Level) -> None:
        if level < self.required_level and self.active:
            self.active = False
            self._log('interface', {'effect_point': self.name, 'event': 'deactivated', 'level': Level(level).name})

    # --- the guard (GuardedEffect) ----------------------------------------------------------
    def level_stamp(self) -> Level:
        return self.view.effective_level(self._clock())

    def label_ok(self, label: str, level: Level, now: float, case_by_case: bool) -> str:
        """'' if the label is admissible here (LabelAdmissible, Table 10), else why not."""
        if label == VERIFIED:
            return ''
        mode = self.view.mode(now)
        if not label_admissible(label, mode, level, self.view.deployment()):
            return f'label {label} not admissible in {mode} mode at {Level(level).name} on {self.view.deployment() or "?"}'
        if Level(level) == Level.L4 and not case_by_case:
            return f'label {label} at L4 needs case-by-case confirmation, never pre-approval'
        return ''

    def guard(self, required: Level, action: str, label: str = VERIFIED, case_by_case: bool = False) -> Level:
        """Return the level stamp if the action is permitted, else refuse, log and report."""
        now = self._clock()
        level = self.view.effective_level(now)
        stale = self.view.stale(now)
        label_refusal = self.label_ok(label, level, now, case_by_case)
        permitted = self.view.permits(required, now) and (self.active or required <= Level.L0) and not label_refusal
        if permitted:
            self.effects += 1
            return level
        self.refusals += 1
        detail = (f'{action} requires {Level(required).name}; level {level.name}'
                  f'{" (stale)" if stale else ""}{" (fault)" if self.view.fault() else ""}'
                  f'{"" if self.active else " (interface inactive)"}'
                  f'{"; " + label_refusal if label_refusal else ""}')
        self._log('enforcement_violation', {'effect_point': self.name, 'action': action, 'detail': detail})
        self._violation(self.name, detail)
        raise EffectRefused(detail)

    def _send(self, key: str, *args, **kwargs):
        sender = self._transport.get(key)
        if sender is None:
            return None
        return sender(*args, **kwargs)


class Logger(EffectPoint):
    """Logs and status topic: L0 (replay) and L1 (live). Every record stamped with the level."""

    name = 'logger'
    required_level = Level.L0

    def __init__(self, *args, sink: Optional[Callable[[dict], None]] = None, **kwargs):
        super().__init__(*args, **kwargs)
        self._sink = sink or (lambda record: None)
        self.active = True

    def on_level_deactivate(self, level: Level) -> None:
        pass  # logging is never deactivated (P-5)

    def record(self, category: str, payload: dict) -> dict:
        level = self.view.effective_level(self._clock())
        record = {'t': round(self._clock(), 6), 'level': level.name,
                  'fault': self.view.fault(), 'category': category, 'payload': payload}
        self._sink(record)
        self._send('status', record)
        return record


class ConsoleGateway(EffectPoint):
    """Situation and decisions to the A3Sys Control Console (L1)."""

    name = 'console_gateway'
    required_level = Level.L1

    def situation(self, update: dict) -> None:
        level = self.guard(self.required_level, 'situation to console')
        self._send('situation', dict(update, level_stamp=int(level)))

    def decision(self, record: dict) -> None:
        level = self.guard(self.required_level, 'decision to console')
        self._send('decision', dict(record, level_stamp=int(level)))


class AdvisoryReporter(EffectPoint):
    """Advisories to the console, the C2O at the GCS and the T5.4 interface (L2)."""

    name = 'advisory_reporter'
    required_level = Level.L2

    def advise(self, text: str, decision_id: str = '', severity: str = 'CAUTION') -> dict:
        level = self.guard(self.required_level, 'advisory')
        advisory = {'text': text, 'decision_id': decision_id, 'severity': severity,
                    'level_stamp': int(level)}
        self._send('advisory', advisory)
        return advisory

    def summary(self, text: str, system_status: str) -> dict:
        level = self.guard(self.required_level, 'summary')
        state = self.view.state
        summary = {'text': text, 'system_status': system_status, 'level_stamp': int(level),
                   'current_level': int(level), 'ceiling': int(state.ceiling) if state else 1,
                   'deployment': state.deployment if state else '', 'fault': self.view.fault()}
        self._send('summary', summary)
        return summary


class GcsBridge(EffectPoint):
    """Boundary adapter to the GCS / T5.4 interface: drops messages stamped above the level."""

    name = 'gcs_bridge'
    required_level = Level.L2

    def forward(self, kind: str, message: dict) -> bool:
        now = self._clock()
        level = self.view.effective_level(now)
        stamp = Level(int(message.get('level_stamp', 0)))
        if stamp > level:
            self._log('boundary_drop', {'effect_point': self.name, 'kind': kind,
                                        'stamp': stamp.name, 'level': level.name})
            self.refusals += 1
            return False
        self.guard(max(self.required_level, stamp), f'forward {kind} to GCS')
        self._send(kind, message)
        return True


class ReconfigurationExecutor(EffectPoint):
    """Catalogue reconfiguration of the shadow stack (L3), active stack confirmed (L4) or automatic (L5)."""

    name = 'reconfiguration_executor'
    required_level = Level.L3

    @staticmethod
    def required_for(stack: str, confirmed: bool) -> Level:
        if stack == 'shadow':
            return Level.L3
        return Level.L4 if confirmed else Level.L5

    def reconfigure(self, stack: str, function: str, design: str, params: dict,
                    confirmed: bool, decision_id: str = '', label: str = VERIFIED,
                    case_by_case: bool = False) -> object:
        required = self.required_for(stack, confirmed)
        level = self.guard(required, f'reconfigure {stack} stack ({function} -> {design or params}, {label})',
                           label, case_by_case)
        return self._send(f'reconfigure_{stack}', function, design, params, int(level), decision_id)

    def migrate(self, stack: str, nodes, host: str, confirmed: bool, decision_id: str = '',
                label: str = VERIFIED, case_by_case: bool = False) -> object:
        """Start the nodes of a stack on a companion computer, or move them there (C-22, S18)."""
        required = self.required_for(stack, confirmed)
        level = self.guard(required, f'migrate {stack} nodes {", ".join(nodes)} to {host} ({label})',
                           label, case_by_case)
        return self._send(f'migrate_{stack}', list(nodes), host, int(level), decision_id)


class HardwareReconfigurator(EffectPoint):
    """Non-flight-critical node power through the AiG network: L4 confirmed, L5 automatic (C-18)."""

    name = 'hardware_reconfigurator'
    required_level = Level.L4

    def __init__(self, *args, switchable_nodes=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.switchable_nodes = tuple(switchable_nodes)

    def switch(self, node: str, power_on: bool, power_cycle: bool, confirmed: bool,
               decision_id: str = '') -> object:
        if node not in self.switchable_nodes:
            # Never propulsion, actuator or FCS power (S11, AD-09, TBD-17).
            self.refusals += 1
            detail = f'node {node} is not a switchable non-flight-critical load'
            self._log('enforcement_violation', {'effect_point': self.name, 'action': 'switch', 'detail': detail})
            self._violation(self.name, detail)
            raise EffectRefused(detail)
        required = Level.L4 if confirmed else Level.L5
        level = self.guard(required, f'switch node {node}')
        return self._send('switch', node, power_on, power_cycle, int(level), decision_id)


class ObjectiveMissionClient(EffectPoint):
    """Objective, parameter, mission and mode requests through the FMS command path (L5)."""

    name = 'objective_client'
    required_level = Level.L5
    KINDS = {'SET_OBJECTIVE': 0, 'SET_PARAMETERS': 1, 'SET_MISSION': 2, 'SET_MODE': 3, 'REPLAN': 4}

    def __init__(self, *args, command_path_connected: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        self.command_path_connected = command_path_connected

    def request(self, kind: str, argument: str, decision_id: str = '') -> object:
        level = self.guard(self.required_level, f'{kind} {argument}')
        if not self.command_path_connected:
            self._log('command_path', {'event': 'not_connected', 'kind': kind, 'argument': argument})
            return None
        return self._send('command', self.KINDS[kind], argument, int(level), decision_id)
