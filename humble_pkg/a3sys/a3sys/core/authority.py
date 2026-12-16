# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (P-1, P-4, P-6, P-8, P-9, P-11, 5.3.1, Figure 5; AU-02, AU-03,
#           AU-06, AU-08..AU-10, AU-13) / SysML A3SysBehavior::AuthorityMachine::
#           AuthorityLevelMachine, A3SysBehavior::ModeMachine::AdaptationModeMachine
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Authority manager: the single authoritative current level and adaptation mode."""
from typing import Callable, Dict, List, Optional, Tuple

from .config import DeploymentConfiguration
from .levels import DYNAMIC, STATIC, AuthorityState, Level, mode_within, parse_mode
from .phases import at_rest

SOURCE_CONSOLE = 0
SOURCE_GCS = 1
SOURCE_FMS = 2
SOURCE_CREW_VIA_C2O = 3
SOURCE_AUTOMATIC = 4
SOURCE_NAMES = {0: 'CONSOLE', 1: 'GCS', 2: 'FMS', 3: 'CREW_VIA_C2O', 4: 'AUTOMATIC'}

def raise_admissible(current: Level, target: Level, ceiling: Level, source: int,
                     confirmed: bool) -> bool:
    """RaiseAdmissible of A3SysBehavior::AuthorityCalcs."""
    return source == SOURCE_CONSOLE and confirmed and current < target <= ceiling


def lower_admissible(current: Level, target: Level) -> bool:
    """LowerAdmissible: lowers, never below L1 while live."""
    return Level.L1 <= target < current


class AuthorityManager:
    """Holds the current level and the ceiling, and the adaptation mode within the highest
    mode; applies the raise and lower rules and the mode rules (AU-13).

    Interface hooks implement AU-06: on raise, interfaces up to the new level are activated
    BEFORE the level is announced; on lower, interfaces above the new level are deactivated
    BEFORE the level is announced.
    """

    def __init__(self, config: DeploymentConfiguration, clock: Callable[[], float],
                 replay: bool = False, log: Optional[Callable[[str, dict], None]] = None,
                 application: str = ''):
        self._config = config
        self._clock = clock
        self._log = log or (lambda category, payload: None)
        self._state = AuthorityState(
            level=Level.L0 if replay else config.initial_level,
            ceiling=config.ceiling,
            deployment=config.deployment,
            application=application,
            replay=replay,
            heartbeat_period_s=config.heartbeat_period_s,
            last_change_reason='start-up',
            stamp=clock(),
            mode=STATIC,                       # initial mode, and the mode after any fault
            max_mode=config.max_mode,
            fault_injection=config.allow_fault_injection,
        )
        self._activate_hooks: List[Callable[[Level], None]] = []
        self._deactivate_hooks: List[Callable[[Level], None]] = []
        self._announce_hooks: List[Callable[[AuthorityState], None]] = []
        self._console_seen: Optional[float] = None
        self._soi_phase = 'UNKNOWN'
        self._phase_roles: Dict[str, str] = {}

    # ---------------------------------------------------------------------------------- state
    @property
    def config(self) -> DeploymentConfiguration:
        return self._config

    @property
    def level(self) -> Level:
        return Level(self._state.level)

    @property
    def fault(self) -> bool:
        return self._state.fault

    @property
    def mode(self) -> str:
        return self._state.mode

    def state(self) -> AuthorityState:
        return self._state.copy()

    def set_soi_phase(self, phase: str) -> None:
        """Current mission phase of the system of interest: the supervised system, real or
        simulated, in every deployment (not only DEPLOY_SOI)."""
        self._soi_phase = phase or 'UNKNOWN'

    def set_phase_roles(self, roles: Dict[str, str]) -> None:
        """The application's synonyms of the generic phase roles (phase_roles of the model)."""
        self._phase_roles = dict(roles)

    # ---------------------------------------------------------------------------------- hooks
    def add_interface_hooks(self, activate: Callable[[Level], None],
                            deactivate: Callable[[Level], None]) -> None:
        self._activate_hooks.append(activate)
        self._deactivate_hooks.append(deactivate)

    def add_announce_hook(self, hook: Callable[[AuthorityState], None]) -> None:
        self._announce_hooks.append(hook)

    def start(self) -> None:
        """Activate the interfaces of the initial level and announce it."""
        for hook in self._activate_hooks:
            hook(self.level)
        self._announce()

    def _announce(self) -> None:
        self._state.stamp = self._clock()
        snapshot = self.state()
        for hook in self._announce_hooks:
            hook(snapshot)

    def heartbeat(self) -> AuthorityState:
        """Periodic heartbeat (AU-03)."""
        self._state.heartbeat += 1
        self._announce()
        return self.state()

    # ---------------------------------------------------------------------------------- rules
    def request_raise(self, target: int, source: int, confirmed: bool,
                      reason: str = '') -> Tuple[bool, str]:
        target = Level(target)
        current = self.level
        if self._state.fault:
            return self._refuse('raise', target, source, 'A3Sys is in Fault; restart required')
        if self._state.replay:
            return self._refuse('raise', target, source, 'replay (L0) session')
        if source != SOURCE_CONSOLE:
            return self._refuse('raise', target, source, 'raise only from the A3Sys Control Console (P-9)')
        if not confirmed:
            return self._refuse('raise', target, source, 'raise not confirmed (P-9)')
        if target > self._config.ceiling:
            return self._refuse('raise', target, source,
                                f'{target.name} above the ceiling {self._config.ceiling.name} (P-1)')
        if target <= current:
            return self._refuse('raise', target, source, f'{target.name} is not above {current.name}')
        if self._config.raise_only_when_at_rest and not at_rest(self._soi_phase, self._phase_roles):
            return self._refuse('raise', target, source,
                                f'raise only when at rest, IDLE or COMPLETED (P-6); phase {self._soi_phase}')
        assert raise_admissible(current, target, self._config.ceiling, source, confirmed)
        for hook in self._activate_hooks:      # activate first ...
            hook(target)
        self._state.level = target
        self._state.last_change_reason = f'raise by {SOURCE_NAMES.get(source, source)}: {reason}'.strip()
        self._log('authority', {'event': 'raise', 'from': current.name, 'to': target.name,
                                'source': SOURCE_NAMES.get(source, source), 'reason': reason})
        self._announce()                        # ... then announce
        return True, f'level raised to {target.name}'

    def request_lower(self, target: int, source: int, reason: str = '') -> Tuple[bool, str]:
        target = Level(max(int(target), int(Level.L1)))
        current = self.level
        if self._state.replay:
            return self._refuse('lower', target, source, 'replay (L0) session')
        if not lower_admissible(current, target):
            if target == current:
                return True, f'already at {current.name}'
            return self._refuse('lower', target, source, f'{target.name} is not below {current.name}')
        for hook in self._deactivate_hooks:    # deactivate first ...
            hook(target)
        self._state.level = target
        self._state.last_change_reason = f'lower by {SOURCE_NAMES.get(source, source)}: {reason}'.strip()
        self._log('authority', {'event': 'lower', 'from': current.name, 'to': target.name,
                                'source': SOURCE_NAMES.get(source, source), 'reason': reason})
        self._announce()                        # ... then announce
        return True, f'level lowered to {target.name}'

    def _refuse(self, kind: str, target: Level, source: int, why: str) -> Tuple[bool, str]:
        self._log('authority', {'event': f'{kind}_refused', 'target': target.name,
                                'source': SOURCE_NAMES.get(source, source), 'reason': why})
        return False, why

    # ------------------------------------------------------------------- adaptation mode
    def request_mode(self, target: str, source: int, confirmed: bool, reason: str = '') -> Tuple[bool, str]:
        """AdaptationModeMachine (P-11, AU-13): DYNAMIC only by the operator at the console,
        confirmed, within the highest mode of the deployment; STATIC requested by anyone."""
        try:
            target = parse_mode(target)
        except ValueError as exc:
            return False, str(exc)
        current = self._state.mode
        if target == current:
            return True, f'already {current}'
        if target == DYNAMIC:
            why = ''
            if self._state.fault:
                why = 'A3Sys is in Fault; restart required'
            elif self._state.replay:
                why = 'replay (L0) session'
            elif source != SOURCE_CONSOLE:
                why = 'DYNAMIC only from the A3Sys Control Console (P-11)'
            elif not confirmed:
                why = 'DYNAMIC not confirmed (P-11)'
            elif not mode_within(DYNAMIC, self._config.max_mode):
                why = f'DYNAMIC above the highest mode {self._config.max_mode} of {self._config.name} (P-11)'
            if why:
                self._log('mode', {'event': 'mode_refused', 'target': target,
                                   'source': SOURCE_NAMES.get(source, source), 'reason': why})
                return False, why
        self._set_mode(target, f'{target} by {SOURCE_NAMES.get(source, source)}: {reason}'.strip(), source)
        return True, f'mode set to {target}'

    def _set_mode(self, target: str, why: str, source: int = SOURCE_AUTOMATIC) -> None:
        current = self._state.mode
        self._state.mode = target
        self._state.last_change_reason = why
        self._log('mode', {'event': 'mode_change', 'from': current, 'to': target,
                           'source': SOURCE_NAMES.get(source, source), 'reason': why})
        self._announce()

    # ------------------------------------------------------------------ automatic lowering
    def report_violation(self, effect_point: str, detail: str) -> None:
        """Enforcement violation: lower to L1 (S13, 5.3.1 item 7)."""
        self._log('enforcement_violation', {'effect_point': effect_point, 'detail': detail,
                                            'level': self.level.name})
        if self.level > Level.L1:
            self.request_lower(Level.L1, SOURCE_AUTOMATIC, f'enforcement violation at {effect_point}')

    def enter_fault(self, cause: str) -> None:
        """Internal fault (P-4, S9): all effectors deactivated; left only by restart."""
        if self._state.fault:
            return
        for hook in self._deactivate_hooks:
            hook(Level.L0)
        self._state.fault = True
        if self._state.mode != STATIC:             # A3Sys falls to STATIC on any fault (P-4, P-11)
            self._log('mode', {'event': 'mode_change', 'from': self._state.mode, 'to': STATIC,
                               'source': SOURCE_NAMES[SOURCE_AUTOMATIC], 'reason': f'fault: {cause}'})
            self._state.mode = STATIC
        self._state.last_change_reason = f'fault: {cause}'
        self._log('fault', {'cause': cause})
        self._announce()

    def console_heartbeat(self) -> None:
        connected_before = self._state.console_connected
        self._console_seen = self._clock()
        self._state.console_connected = True
        if not connected_before:
            self._log('console', {'event': 'connected'})

    def check_console(self) -> None:
        """Console loss lowers to the console-loss level of the configuration (S13)."""
        if not self._state.console_connected or self._console_seen is None:
            return
        if self._clock() - self._console_seen <= self._config.console_timeout_s:
            return
        self._state.console_connected = False
        self._log('console', {'event': 'lost'})
        loss = self._config.console_loss_level
        if loss is not None and loss < self.level:
            self.request_lower(loss, SOURCE_AUTOMATIC, 'console link lost')
        else:
            self._announce()
