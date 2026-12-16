# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: interactive closed loop (tank + A3Sys core)
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The tank and the A3Sys core in one process, advanced on demand, with operator commands.

The loop is the one of the generic harness (a3sys_mockups.harness.run): step the tank, let
A3Sys observe it, console heartbeat, authority heartbeat, and an A3Sys cycle every reasoning
period. The console calls advance() from a timer and the operator methods from key presses.
Nothing here is specific to the console, so a script can drive it as well.
"""
from collections import deque
from typing import List, Optional, Tuple

from a3sys.core.authority import SOURCE_CONSOLE
from a3sys.core.core import A3SysCore
from a3sys.core.recorder import Recorder

from . import harness
from .system import SHORT


class TankRuntime:
    def __init__(self, config_name: str = 'tank_m', seed: int = 0, reasoner: str = 'python',
                 log: bool = True, dt: float = 0.1, history_s: float = 600.0, **world):
        self.config = harness.load(config_name, reasoner)
        self.dt = dt
        self.t = 0.0
        self.world = harness.TankWorld(seed=seed, **world)
        self.system = self.world.system
        self.recorder = Recorder(self.config.log_dir, prefix='a3sys_tank') if log else None
        self.inbox: List[dict] = []
        self.core = A3SysCore(self.config, lambda: self.t, transports=self.world.transports(self.inbox),
                              recorder=self.recorder)
        self.started, self.start_message = self.core.start()
        self.messages: deque = deque(maxlen=200)               # (t, text) for the console
        self.history: deque = deque(maxlen=int(history_s))    # one sample a second
        self._next_cycle = self.config.reasoning_period_s
        self._next_sample = 0.0
        self._events_seen = 0
        self.world.feed(self.core, self.t)
        self.core.console_heartbeat()
        self.core.heartbeat()
        self._note(f'A3Sys started: {self.start_message}')

    # --------------------------------------------------------------------------- the loop
    def advance(self, seconds: float) -> None:
        """Advance the simulated time by `seconds` (in steps of dt)."""
        for _ in range(max(int(round(seconds / self.dt)), 1)):
            self.t = round(self.t + self.dt, 9)
            self.world.step(self.dt)
            self.world.feed(self.core, self.t)
            self.core.console_heartbeat()
            self.core.heartbeat()
            if self.t + 1e-9 >= self._next_cycle:
                self._next_cycle += self.config.reasoning_period_s
                self.core.cycle()
            if self.t + 1e-9 >= self._next_sample:
                self._next_sample += 1.0
                self.history.append((self.t, self.system.measured_c, self.system.setpoint_c,
                                     self.system.heater.power_w))
        for t, text in self.system.effects.events[self._events_seen:]:
            self._note(text, t)
        self._events_seen = len(self.system.effects.events)

    def _note(self, text: str, t: Optional[float] = None) -> None:
        self.messages.append((round(self.t if t is None else t, 1), text))

    # ------------------------------------------------------------------- authority level
    @property
    def level(self) -> int:
        return int(self.core.authority.level)

    def set_level(self, target: int) -> Tuple[bool, str]:
        """Raise (from the console, confirmed) or lower the authority level."""
        target = max(1, min(int(target), 5))
        ok, message = self.core.request_level(target, SOURCE_CONSOLE, True, 'operator at the console')
        self._note(f'level L{target}: {"accepted" if ok else "refused"} ({message})')
        return ok, message

    def pre_approve(self) -> List[str]:
        accepted = self.core.pre_approve(['switch_controller', 'restore_preferred_controller'])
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
    def inject(self, controller: str, fault: str) -> bool:
        """Inject a fault into a controller, or repair it (removes its fault); both are logged
        as ground truth, as the same events of a scenario are."""
        fault_id = f'{controller}:{fault}'
        if fault != 'repair' and not self.config.allow_fault_injection:
            self._note('fault injection is not allowed in this deployment')
            return False
        self.core.ground_truth(fault_id, 'world')
        return self.system.inject(fault_id)

    def select_controller(self, controller: str) -> bool:
        return self.system.select_controller(SHORT.get(controller, controller), by='operator')

    def set_setpoint(self, value_c: float) -> None:
        self.system.set_setpoint(value_c)

    def toggle_disturbance(self) -> bool:
        on = self.system.disturbance_w == 0.0
        self.system.set_disturbance(on)
        return on

    def resume(self) -> bool:
        return self.system.resume()

    def close(self) -> None:
        if self.recorder is not None:
            self.recorder.close()
