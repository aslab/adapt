# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - A3Sys-M interactive closed loop (A-1 mockup world + A3Sys core)
# Baseline: A3Sys OpsCon v3.0 (S13, S14; C-23 fault injection; P-5 ground truth; P-11 mode)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The A-1 mockup world and the A3Sys core in one process, advanced on demand, with operator
commands. No ROS.

The loop is the one of the generic harness (a3sys_mockups.harness.run): step the world, let
A3Sys observe it, console heartbeat, authority heartbeat, and an A3Sys cycle every reasoning
period. A scenario (S1-S19) can be loaded: its initial world, adaptation mode and pre-approvals,
and its timed events, which then happen at their times counted from the start. The level is
left to the operator. The operator console (console.py) calls advance() from a timer and the
operator methods from key presses; a script can drive it as well.
"""
from collections import deque
from typing import List, Optional, Tuple

from a3sys.core.authority import SOURCE_CONSOLE
from a3sys.core.core import A3SysCore
from a3sys.core.levels import DYNAMIC, STATIC
from a3sys.core.recorder import Recorder

from . import harness
from .harness import AirShipWorld, apply_event
from .sim import CLEAR, FAULTS

# What the operator can inject: the mockup faults, then faults of A3Sys itself (C-23).
A3SYS_FAULTS = ('a3sys:a3sys_internal', 'a3sys:stale_bus')
INJECTABLE = FAULTS + A3SYS_FAULTS


class AirShipRuntime:
    def __init__(self, config_name: str = 'a3sys_m', seed: int = 0, reasoner: str = 'python',
                 log: bool = True, dt: float = 0.2, scenario: Optional[str] = None, history_s: float = 900.0,
                 **world):
        self.scenario = harness.SCENARIOS[scenario] if scenario else None
        if self.scenario is not None:
            config_name = self.scenario.config or config_name
            world = dict(self.scenario.world, **world)
        overrides = dict(self.scenario.overrides) if self.scenario is not None else {}
        self.config = harness.load(config_name, reasoner, **overrides)
        self.dt = dt
        self.t = 0.0
        self.world = AirShipWorld(seed=seed, **world)
        self.recorder = Recorder(self.config.log_dir, prefix='a3sys_airship') if log else None
        self.inbox: List[dict] = []
        sc = self.scenario
        self.core = A3SysCore(self.config, lambda: self.t, transports=self.world.transports(self.inbox),
                              recorder=self.recorder,
                              generator=sc.generator() if sc is not None and sc.generator else None,
                              verifier=sc.verifier() if sc is not None and sc.verifier else None)
        self.started, self.start_message = self.core.start()
        self.messages: deque = deque(maxlen=300)              # (t, text) for the console
        self.history: deque = deque(maxlen=int(history_s))   # one sample a second
        self.events: List[Tuple[float, str]] = sorted(sc.events) if sc is not None else []
        self._next_cycle = self.config.reasoning_period_s
        self._next_sample = 0.0
        self._effects_seen = {}
        self.world.feed(self.core, self.t)
        self.core.console_heartbeat()
        self.core.heartbeat()
        self._note(f'A3Sys started on {self.config.name}: {self.start_message}')
        if sc is not None:
            self._note(f'scenario {sc.id}: {sc.title} ({len(self.events)} timed events; '
                       f'levels {", ".join(f"L{lvl}" for lvl in sc.levels)})')
            if sc.mode != STATIC:
                self.set_mode(sc.mode)

    # --------------------------------------------------------------------------- the loop
    def advance(self, seconds: float) -> None:
        """Advance the simulated time by `seconds` (in steps of dt)."""
        for _ in range(max(int(round(seconds / self.dt)), 1)):
            self.t = round(self.t + self.dt, 9)
            self.world.step(self.dt)
            while self.events and self.events[0][0] <= self.t + 1e-9:
                _, action = self.events.pop(0)
                self._note(f'scenario event {action}: {apply_event(self.core, self.world, action)}')
            self.world.feed(self.core, self.t)
            self.core.console_heartbeat()
            self.core.heartbeat()
            if self.t + 1e-9 >= self._next_cycle:
                self._next_cycle += self.config.reasoning_period_s
                self.core.cycle()
            if self.t + 1e-9 >= self._next_sample:
                self._next_sample += 1.0
                w = self.world
                self.history.append((self.t, w.soc, w.speed, w.fcs_telemetry()['rssi_percent'],
                                     w.detection_range()))
        self._effects()

    def _effects(self) -> None:
        """What the world did with the requests of A3Sys, as console messages."""
        fx = self.world.effects
        describe = {
            'reconfigurations': lambda e: f'{e["stack"]} stack: {e["function"]} -> {e["design"] or e["params"]}',
            'switches': lambda e: f'AiG {e["node"]}: '
                                  f'{"power cycle" if e["power_cycle"] else "on" if e["power_on"] else "off"}',
            'commands': lambda e: f'FMS command path: kind {e["kind"]} {e["argument"]}',
            'migrations': lambda e: f'{e["stack"]} stack: {", ".join(e["nodes"])} -> {e["host"]}',
            'refused': lambda e: f'REFUSED by {e["service"]}: stamp L{e["stamp"]} too low or target not allowed',
        }
        for name, text in describe.items():
            entries = getattr(fx, name)
            for e in entries[self._effects_seen.get(name, 0):]:
                self._note(text(e), e['t'])
            self._effects_seen[name] = len(entries)

    def _note(self, text: str, t: Optional[float] = None) -> None:
        self.messages.append((round(self.t if t is None else t, 1), text))

    # ------------------------------------------------------------- authority level and mode
    @property
    def level(self) -> int:
        return int(self.core.authority.level)

    @property
    def mode(self) -> str:
        return self.core.authority.mode

    def set_level(self, target: int) -> Tuple[bool, str]:
        """Raise (from the console, confirmed) or lower the authority level."""
        target = max(1, min(int(target), 5))
        ok, message = self.core.request_level(target, SOURCE_CONSOLE, True, 'operator at the console')
        self._note(f'level L{target}: {"accepted" if ok else "refused"} ({message})')
        return ok, message

    def set_mode(self, target: str) -> Tuple[bool, str]:
        ok, message = self.core.request_mode(target, SOURCE_CONSOLE, True, 'operator at the console')
        self._note(f'mode {target}: {"accepted" if ok else "refused"} ({message})')
        return ok, message

    def toggle_mode(self) -> Tuple[bool, str]:
        return self.set_mode(DYNAMIC if self.mode == STATIC else STATIC)

    def pre_approve(self) -> List[str]:
        """Pre-approve for L4 the adaptations of the scenario, or else every pre-approvable one."""
        ids = list(self.scenario.pre_approve) if self.scenario and self.scenario.pre_approve \
            else list(self.core.metacontroller.catalogue.adaptations)
        accepted = self.core.pre_approve(ids)
        self._note(f'pre-approved for L4: {", ".join(accepted) or "none"}')
        return accepted

    def pending(self):
        return [d for d, _ in self.core.metacontroller.pending.values()]

    def confirm_oldest(self, approved: bool) -> Tuple[bool, str]:
        pending = self.pending()
        if not pending:
            return False, 'no decision waiting for confirmation'
        ok, message = self.core.confirm(pending[0].decision_id, approved)
        self._note(f'{"confirmed" if approved else "rejected"}: {message}')
        return ok, message

    # -------------------------------------------------------------------- operator actions
    def inject(self, fault_id: str) -> bool:
        """Inject a mockup fault (logged as ground truth) or a fault of A3Sys ('a3sys:...')."""
        if not self.config.allow_fault_injection:
            self._note('fault injection is not allowed in this deployment')
            return False
        result = apply_event(self.core, self.world, fault_id)
        ok = result[0] if isinstance(result, tuple) else bool(result)
        if fault_id.startswith(CLEAR):
            name = fault_id[len(CLEAR):]
            self._note(f'removed {name}' if ok else f'{name} not removed: it is not active')
        else:
            self._note(f'injected {fault_id}' if ok else f'{fault_id} not injected ({result})')
        return ok

    def remove(self, fault_id: str) -> bool:
        """Remove an injected mockup fault ('clear:<fault>', logged as ground truth)."""
        return self.inject(fault_id if fault_id.startswith(CLEAR) else CLEAR + fault_id)

    @property
    def active_faults(self) -> List[str]:
        return list(self.world.active_faults)

    def close(self) -> None:
        if self.recorder is not None:
            self.recorder.close()
