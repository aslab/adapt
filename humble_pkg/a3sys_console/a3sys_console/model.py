# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - A3Sys Control Console (logic, independent of the GUI toolkit)
# Baseline: A3Sys OpsCon v3.0 (5.3.2; CO-11, CO-12; P-9, P-10, P-11; C-09, C-23; CN-01..CN-08)
#           SysML A3SysArchitecture::Console::A3SysControlConsole
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Console state: banner, announcements to acknowledge, situation, decisions, allowed controls,
and the v3 views: adaptation mode, configurations with labels and verdicts, subsystems with
companion computers and FCS failsafes, and the scenario panel where fault injection is enabled."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

STATIC, DYNAMIC = 'STATIC', 'DYNAMIC'
VERIFIED, NOT_VERIFIED = 'VERIFIED', 'NOT-VERIFIED'

LEVEL_NAMES = ['Offline / replay', 'Monitoring', 'Advisory', 'Shadow adaptation',
               'Supervised adaptation', 'Autonomous adaptation']
LEVEL_COLOURS = ['#6c757d', '#2e7d32', '#1565c0', '#6a1b9a', '#ef6c00', '#c62828']
FAULT_COLOUR = '#000000'
STALE_COLOUR = '#9e9e9e'


@dataclass
class Banner:
    text: str
    detail: str
    colour: str
    fault: bool
    stale: bool
    mode: str = STATIC
    fault_injection: bool = False


@dataclass
class ConsoleModel:
    stale_after_s: float = 1.0
    level: Optional[int] = None
    ceiling: int = 1
    deployment: str = ''
    application: str = ''
    fault: bool = False
    replay: bool = False
    reason: str = ''
    mode: str = STATIC                 # adaptation mode in force (P-11)
    max_mode: str = STATIC             # highest mode of the deployment (Table 9)
    fault_injection: bool = False      # fault injection enabled (C-23; never on DEPLOY_SOI)
    last_authority: float = float('-inf')
    announcements: List[dict] = field(default_factory=list)   # level changes awaiting acknowledgement
    decisions: Dict[str, dict] = field(default_factory=dict)
    situation: Dict[str, object] = field(default_factory=dict)
    advisories: List[dict] = field(default_factory=list)

    # ------------------------------------------------------------------- authority (CN-02)
    def on_authority(self, level: int, ceiling: int, deployment: str, fault: bool, replay: bool,
                     reason: str, now: float, application: str = '', mode: str = STATIC,
                     max_mode: str = STATIC, fault_injection: bool = False) -> None:
        mode, max_mode = mode or STATIC, max_mode or STATIC
        changed = self.level is not None and (level != self.level or fault != self.fault or mode != self.mode)
        if changed:
            # Level and mode changes are announced and acknowledged (CN-02, P-10).
            self.announcements.append({'t': now, 'from': self.level, 'to': level, 'fault': fault,
                                       'mode_from': self.mode, 'mode_to': mode, 'reason': reason})
        self.level, self.ceiling, self.deployment = level, ceiling, deployment
        self.application = application
        self.fault, self.replay, self.reason = fault, replay, reason
        self.mode, self.max_mode, self.fault_injection = mode, max_mode, bool(fault_injection)
        self.last_authority = now

    def stale(self, now: float) -> bool:
        return self.level is None or now - self.last_authority > self.stale_after_s

    def banner(self, now: float) -> Banner:
        if self.level is None:
            return Banner('NO LINK TO A3SYS', 'waiting for the authority state', STALE_COLOUR, False, True)
        name = f'L{self.level}  {LEVEL_NAMES[self.level]}  |  {self.mode}'
        detail = f'ceiling L{self.ceiling}  |  highest mode {self.max_mode}  |  {self.deployment}'
        if self.application:
            detail = f'{self.application}  |  {detail}'
        if self.fault_injection:
            detail += '  |  FAULT INJECTION ENABLED'
        extra = {'mode': self.mode, 'fault_injection': self.fault_injection}
        if self.fault:
            return Banner(f'FAULT  (was {name})', detail + '  |  A3Sys fail-silent, effectors off', FAULT_COLOUR, True,
                          self.stale(now), **extra)
        if self.stale(now):
            return Banner(f'STALE LINK  (last {name})', detail + '  |  A3Sys acts as if at L1 and STATIC',
                          STALE_COLOUR, False, True, **extra)
        return Banner(name, detail, LEVEL_COLOURS[self.level], False, False, **extra)

    def pending_announcement(self) -> Optional[dict]:
        return self.announcements[0] if self.announcements else None

    def acknowledge(self) -> None:
        if self.announcements:
            self.announcements.pop(0)

    # ------------------------------------------------------------------- controls (CN-05)
    def raise_targets(self) -> List[int]:
        """Raise only within the ceiling and above the current level (P-1, P-9)."""
        if self.level is None or self.fault or self.replay:
            return []
        return [lvl for lvl in range(self.level + 1, self.ceiling + 1)]

    def lower_targets(self) -> List[int]:
        if self.level is None or self.level <= 1:
            return []
        return list(range(1, self.level))

    def mode_targets(self) -> List[str]:
        """Adaptation mode selection (P-11, CN-05): DYNAMIC only within the highest mode of the
        deployment, not in Fault or replay (confirmed at the console); STATIC at any time."""
        if self.level is None:
            return []
        if self.mode == DYNAMIC:
            return [STATIC]
        if self.max_mode == DYNAMIC and not self.fault and not self.replay:
            return [DYNAMIC]
        return []

    def scenario_panel(self) -> bool:
        """The scenario and fault-injection panel exists only where the deployment configuration
        enables fault injection (CN-08, C-23), and never on the system of interest (CO-12)."""
        return self.fault_injection and self.deployment != 'DEPLOY_SOI'

    # ----------------------------------------------------------------- situation, decisions
    def on_decision(self, record: dict) -> None:
        self.decisions[record['decision_id']] = record

    def pending(self) -> List[dict]:
        return [d for d in self.decisions.values() if d.get('state') == 'PENDING_CONFIRMATION']

    def on_situation(self, situation: Dict[str, object]) -> None:
        self.situation = situation
        open_ids = {p for p in situation.get('pending_ids', [])}
        for did, d in self.decisions.items():
            if d.get('state') == 'PENDING_CONFIRMATION' and 'pending_ids' in situation and did not in open_ids:
                d['state'] = 'EXPIRED'

    # ---------------------------------------------------------- configurations view (CN-07)
    def configurations(self) -> List[dict]:
        """Per function: the design in use with its label, and the feasible alternatives with
        label, value (quality), hard-constraint result and verifier verdict."""
        labels = self.situation.get('labels', {})
        out = []
        for function, rows in sorted(self.situation.get('alternatives', {}).items()):
            in_use = next((r for r in rows if r.get('in_use')), None)
            out.append({'function': function,
                        'in_use': in_use.get('design', '') if in_use else '',
                        'label': labels.get(f'active/{function}', in_use.get('label', VERIFIED) if in_use else ''),
                        'shadow_label': labels.get(f'shadow/{function}', ''),
                        'alternatives': [dict(r) for r in rows if not r.get('in_use')]})
        return out

    def not_verified_in_use(self) -> List[str]:
        """Functions whose design in use (active stack) is NOT-VERIFIED (P-3, P-4)."""
        return sorted(k.split('/', 1)[1] for k, v in self.situation.get('labels', {}).items()
                      if k.startswith('active/') and v == NOT_VERIFIED)

    # -------------------------------------------------------------- subsystems view (CN-06)
    def subsystems(self) -> Dict[str, object]:
        """Companion computers with their nodes, and the FCS failsafes with their anticipation."""
        failsafes = [{'name': name.split(':', 1)[1], 'threat': threat, 'detail': detail}
                     for name, threat, detail in self.situation.get('anticipations', [])
                     if str(name).startswith('failsafe:')]
        return {'hosts': dict(self.situation.get('hosts', {})), 'failsafes': failsafes}

    def on_advisory(self, advisory: dict) -> None:
        self.advisories.append(advisory)
        del self.advisories[:-200]
