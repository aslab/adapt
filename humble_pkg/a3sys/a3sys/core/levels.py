# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (Table 7, Table 10; P-3, P-11) / SysML model v3
#           (A3SysMetamodel::AuthorityLevel, ConfigurationLabelKind, AdaptationModeKind,
#           LabelAdmissible, PreApprovalAllowed)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Authority levels L0-L5 (Table 7), adaptation modes and configuration labels (Table 10)."""
from dataclasses import dataclass, field
from enum import IntEnum


class Level(IntEnum):
    """A3Sys authority levels. The integer value is LevelRank of the SysML model."""

    L0 = 0  # Offline / replay: recorded logs only
    L1 = 1  # Monitoring: nothing outside A3Sys
    L2 = 2  # Advisory: people, through information
    L3 = 3  # Shadow adaptation: shadow stack (no control authority)
    L4 = 4  # Supervised adaptation: active stack and non-flight-critical hardware, confirmed
    L5 = 5  # Autonomous adaptation: also the mission, through the FMS command path

    @classmethod
    def parse(cls, value) -> 'Level':
        if isinstance(value, Level):
            return value
        if isinstance(value, int):
            return cls(value)
        text = str(value).strip().upper()
        if text.startswith('L'):
            text = text[1:]
        return cls(int(text))


LEVEL_NAMES = {
    Level.L0: 'Offline / replay',
    Level.L1: 'Monitoring',
    Level.L2: 'Advisory',
    Level.L3: 'Shadow adaptation',
    Level.L4: 'Supervised adaptation',
    Level.L5: 'Autonomous adaptation',
}

# Console banner colours (CN-02): colour-coded by level; Fault and stale have their own.
LEVEL_COLOURS = {
    Level.L0: '#6c757d',
    Level.L1: '#2e7d32',
    Level.L2: '#1565c0',
    Level.L3: '#6a1b9a',
    Level.L4: '#ef6c00',
    Level.L5: '#c62828',
}
FAULT_COLOUR = '#000000'
STALE_COLOUR = '#9e9e9e'

# Adaptation modes (P-11), orthogonal to the level, and configuration labels (P-3).
STATIC = 'STATIC'               # only VERIFIED configurations
DYNAMIC = 'DYNAMIC'             # also NOT-VERIFIED ones, within the hard constraints and Table 10
MODES = (STATIC, DYNAMIC)
VERIFIED = 'VERIFIED'           # part of the configuration-controlled catalogue of the release
NOT_VERIFIED = 'NOT_VERIFIED'   # dynamic assembly built at run time from the self-model
LABELS = (VERIFIED, NOT_VERIFIED)
NOT_VERIFIED_AT_L5 = ('DEPLOY_M', 'DEPLOY_SIL')     # Table 10, row L5


def parse_mode(value) -> str:
    text = str(value or STATIC).strip().upper()
    if text not in MODES:
        raise ValueError(f'unknown adaptation mode {value!r}; one of {", ".join(MODES)}')
    return text


def mode_within(mode: str, max_mode: str) -> bool:
    """modeWithinMax of A3SysArchitecture::Core::AuthorityManager."""
    return mode == STATIC or max_mode == DYNAMIC


def label_admissible(label: str, mode: str, level: int, deployment: str) -> bool:
    """LabelAdmissible of A3SysMetamodel (Table 10).

    VERIFIED is always admissible within the level. NOT-VERIFIED needs DYNAMIC mode, and at L5
    only on A3Sys-M and A3Sys-S. At L4 it also needs case-by-case confirmation
    (pre_approval_allowed); the hard constraints of P-3 are checked separately.
    """
    if label == VERIFIED:
        return True
    return mode == DYNAMIC and (int(level) != int(Level.L5) or deployment in NOT_VERIFIED_AT_L5)


def pre_approval_allowed(label: str) -> bool:
    """PreApprovalAllowed: only VERIFIED adaptations may be pre-approved at L4."""
    return label == VERIFIED


def level_label(level: int) -> str:
    lvl = Level(level)
    return f'{lvl.name} {LEVEL_NAMES[lvl]}'


def permits(current: int, required: int, fault: bool = False) -> bool:
    """Permits(current, required) of A3SysMetamodel: LevelRank(current) >= LevelRank(required).

    In Fault nothing beyond logging (L0) is permitted (P-4).
    """
    if fault:
        return int(required) <= int(Level.L0)
    return int(current) >= int(required)


@dataclass
class AuthorityState:
    """Content of the authority bus (AuthorityState message)."""

    level: Level = Level.L1
    ceiling: Level = Level.L1
    deployment: str = ''
    application: str = ''
    fault: bool = False
    replay: bool = False
    heartbeat: int = 0
    heartbeat_period_s: float = 0.2
    console_connected: bool = False
    last_change_reason: str = ''
    stamp: float = 0.0
    mode: str = STATIC                  # adaptation mode in force (P-11)
    max_mode: str = STATIC              # highest mode of the deployment configuration
    fault_injection: bool = False       # fault injection enabled (shown on the banner, C-23)

    def copy(self) -> 'AuthorityState':
        return AuthorityState(**{k: getattr(self, k) for k in self.__dataclass_fields__})


@dataclass
class AuthorityView:
    """What an effect point knows about the level: the last state received from the bus.

    Each effect point keeps its own view and checks it itself (OpsCon 5.3.1 item 4). An unknown
    or stale level counts as L1, the lowest live level that needs no guard (P-8, AU-08).
    """

    stale_after_s: float = 1.0
    state: AuthorityState = field(default=None)
    received_at: float = float('-inf')

    def update(self, state: AuthorityState, now: float) -> None:
        if self.state is not None and state.heartbeat < self.state.heartbeat and \
                state.deployment == self.state.deployment:
            return  # out-of-order heartbeat
        self.state = state.copy()
        self.received_at = now

    def stale(self, now: float) -> bool:
        return self.state is None or (now - self.received_at) > self.stale_after_s

    def effective_level(self, now: float) -> Level:
        if self.state is None:
            return Level.L1
        if self.state.replay:
            return Level.L0
        if self.stale(now):
            return Level(min(int(self.state.level), int(Level.L1)))
        return Level(self.state.level)

    def fault(self) -> bool:
        return bool(self.state is not None and self.state.fault)

    def permits(self, required: int, now: float) -> bool:
        return permits(self.effective_level(now), required, self.fault())

    def mode(self, now: float) -> str:
        """Adaptation mode as the effect point sees it: STATIC when unknown, stale, in Fault or
        in a replay (P-8 applied to the mode)."""
        if self.state is None or self.stale(now) or self.state.fault or self.state.replay:
            return STATIC
        return self.state.mode if self.state.mode in MODES else STATIC

    def deployment(self) -> str:
        return self.state.deployment if self.state is not None else ''
