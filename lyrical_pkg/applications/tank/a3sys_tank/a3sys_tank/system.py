# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: the supervised system
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The tank temperature-control system that A3Sys supervises.

Components (names as in the self-model):

    temperature_sensor   TemperatureSensor
    heater               Heater, with its hardware safety cutout
    controller_switch    ControllerSwitch: which controller drives the heater
    mpc_controller       MpcController  (design control_mpc)
    lqr_controller       LqrController  (design control_lqr)
    pid_controller       PidController  (design control_pid)

The system also offers what an operator does (set point, disturbance, manual controller
selection, fault injection and repair, resume after a safe hold) and the two effect sinks of
A3Sys: reconfigure (select a controller design) and command (change the objective). Like any
real effect sink, they check the authority level stamped on each request.
"""
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .controllers import FAULTS, Controller, ControllerSwitch, LqrController, MpcController, PidController
from .plant import NOMINAL_MODEL, TRUE_PLANT, Heater, TankPlant, TemperatureSensor, ThermalModel

CONTROL_PERIOD_S = 1.0
SETTLE_BAND_C = 1.0          # |error| below this for SETTLE_TIME_S: from SETTLING to REGULATING
SETTLE_TIME_S = 15.0
DISTURBANCE_W = 800.0        # cold inflow

# design of the function temperature_control -> controller component
DESIGNS = {'control_mpc': 'mpc_controller', 'control_lqr': 'lqr_controller', 'control_pid': 'pid_controller'}
SHORT = {'mpc': 'control_mpc', 'lqr': 'control_lqr', 'pid': 'control_pid'}
MAINTAIN = 'maintain_temperature'
SAFE_HOLD = 'safe_hold'


@dataclass
class EffectLog:
    reconfigurations: List[dict] = field(default_factory=list)
    commands: List[dict] = field(default_factory=list)
    refused: List[dict] = field(default_factory=list)
    events: List[tuple] = field(default_factory=list)          # (t, text): shown by the console
    max_temperature_c: float = -1e9


class TankSystem:
    def __init__(self, seed: int = 0, setpoint_c: float = 60.0, initial_temperature_c: Optional[float] = None,
                 active_design: str = 'control_mpc', plant: ThermalModel = TRUE_PLANT,
                 model: ThermalModel = NOMINAL_MODEL):
        self.rng = random.Random(seed)
        self.t = 0.0
        self.model = model
        self.setpoint_c = float(setpoint_c)
        start = self.setpoint_c if initial_temperature_c is None else float(initial_temperature_c)
        self.plant = TankPlant(plant, start)
        self.sensor = TemperatureSensor(self.rng, start)
        self.heater = Heater(model.heater_max_w)
        self.controllers: Dict[str, Controller] = {
            'control_mpc': MpcController('mpc_controller', model, CONTROL_PERIOD_S),
            'control_lqr': LqrController('lqr_controller', model, CONTROL_PERIOD_S),
            'control_pid': PidController('pid_controller', model, CONTROL_PERIOD_S),
        }
        self.switch = ControllerSwitch(self.controllers, active_design, model.heater_max_w)
        self.heater.command(min(max(model.steady_power(start), 0.0), model.heater_max_w))
        self.disturbance_w = 0.0
        self.objective = MAINTAIN
        self.phase = 'SETTLING'
        self._in_band_s = 0.0
        self._since_control_s = CONTROL_PERIOD_S          # run the controllers at the first step
        self.effects = EffectLog()

    # ------------------------------------------------------------------------- components
    def components(self) -> Dict[str, object]:
        out = {'temperature_sensor': self.sensor, 'heater': self.heater, 'controller_switch': self.switch}
        out.update({c.name: c for c in self.controllers.values()})
        return out

    def controller(self, key: str) -> Controller:
        """By design (control_mpc), component (mpc_controller) or short name (mpc)."""
        design = SHORT.get(key, key)
        if design in self.controllers:
            return self.controllers[design]
        return next(c for c in self.controllers.values() if c.name == key)

    @property
    def active_design(self) -> str:
        return self.switch.active_design

    @property
    def temperature_c(self) -> float:
        return self.plant.temperature_c

    @property
    def measured_c(self) -> float:
        return self.sensor.value_c

    # ------------------------------------------------------------------------------- step
    def step(self, dt: float) -> None:
        self.t = round(self.t + dt, 9)
        measured = self.sensor.sample(self.plant.temperature_c, dt, self.t)
        self._since_control_s += dt
        if self._since_control_s >= CONTROL_PERIOD_S - 1e-9:
            self._since_control_s = 0.0
            applied = self.heater.command_w
            for controller in self.controllers.values():
                controller.run(self.t, measured, self.setpoint_c, applied)
            output = self.switch.apply(self.t)
            self.heater.command(0.0 if self.objective == SAFE_HOLD else output)
        tripped = self.heater.cutout
        self.heater.update(self.plant.temperature_c, self.t)
        if self.heater.cutout and not tripped:
            self._event(f'SAFETY CUTOUT tripped at {self.plant.temperature_c:.1f} C: heater off')
        self.plant.step(dt, self.heater.power_w, self.disturbance_w)
        self.effects.max_temperature_c = max(self.effects.max_temperature_c, self.plant.temperature_c)
        self._update_phase(measured, dt)

    def _update_phase(self, measured: float, dt: float) -> None:
        if self.objective == SAFE_HOLD:
            self.phase = 'SAFE_HOLD'
            return
        self._in_band_s = self._in_band_s + dt if abs(measured - self.setpoint_c) < SETTLE_BAND_C else 0.0
        if self.phase == 'SETTLING' and self._in_band_s >= SETTLE_TIME_S:
            self.phase = 'REGULATING'

    def _event(self, text: str) -> None:
        self.effects.events.append((round(self.t, 1), text))

    # ----------------------------------------------------------------- operator actions
    def set_setpoint(self, value_c: float) -> None:
        self.setpoint_c = min(max(float(value_c), 25.0), 85.0)
        if self.objective == MAINTAIN:
            self.phase = 'SETTLING'
            self._in_band_s = 0.0
        self._event(f'set point {self.setpoint_c:.1f} C')

    def set_disturbance(self, on: bool) -> None:
        self.disturbance_w = DISTURBANCE_W if on else 0.0
        self._event(f'cold inflow {"on" if on else "off"} ({DISTURBANCE_W:.0f} W)')

    def select_controller(self, design: str, by: str = 'operator') -> bool:
        design = SHORT.get(design, design)
        if not self.switch.select(design):
            return False
        self._event(f'{by}: {self.controllers[design].kind} controller selected')
        return True

    def inject(self, fault_id: str) -> bool:
        """'<mpc|lqr|pid|all>:<fault|repair>', 'disturbance_on', 'disturbance_off', 'setpoint:<C>'."""
        if fault_id in ('disturbance_on', 'disturbance_off'):
            self.set_disturbance(fault_id == 'disturbance_on')
            return True
        if fault_id.startswith('setpoint:'):
            self.set_setpoint(float(fault_id.split(':', 1)[1]))
            return True
        target, _, fault = fault_id.partition(':')
        keys = list(SHORT) if target == 'all' else [target]
        if any(k not in SHORT for k in keys) or (fault not in FAULTS and fault != 'repair'):
            return False
        for key in keys:
            controller = self.controller(key)
            if fault == 'repair':
                controller.repair()
                self._event(f'{controller.kind} controller repaired (generation {controller.generation})')
            else:
                controller.inject(fault)
                self._event(f'fault injected: {controller.kind} {fault}')
        return True

    def resume(self) -> bool:
        """Operator: back to maintain_temperature after a safe hold or a cutout."""
        if not self.heater.reset_cutout(self.plant.temperature_c):
            self._event('cutout reset refused: the tank is still too hot')
            return False
        self.objective = MAINTAIN
        self.phase = 'SETTLING'
        self._in_band_s = 0.0
        self._event('operator resumed temperature control')
        return True

    # --------------------------------------------------------- effect sinks (for A3Sys)
    def reconfigure(self, function: str, design: str, params: dict, level_stamp: int, decision_id: str = '') -> bool:
        """Switch the active controller. Refused below L4, like any active-stack request."""
        if level_stamp < 4 or function != 'temperature_control' or design not in self.controllers:
            self.effects.refused.append({'t': self.t, 'service': 'reconfigure', 'design': design, 'stamp': level_stamp})
            return False
        self.switch.select(design)
        self.effects.reconfigurations.append({'t': self.t, 'design': design, 'stamp': level_stamp,
                                              'decision_id': decision_id})
        self._event(f'A3Sys ({decision_id}): {self.controllers[design].kind} controller selected')
        return True

    def command(self, kind: int, argument: str, level_stamp: int, decision_id: str = '') -> bool:
        """Change the objective. Refused below L5."""
        if level_stamp < 5 or kind != 0 or argument not in (MAINTAIN, SAFE_HOLD):
            self.effects.refused.append({'t': self.t, 'service': 'command', 'argument': argument, 'stamp': level_stamp})
            return False
        self.objective = argument
        self.phase = 'SAFE_HOLD' if argument == SAFE_HOLD else 'SETTLING'
        if argument == SAFE_HOLD:
            self.heater.command(0.0)
        self.effects.commands.append({'t': self.t, 'argument': argument, 'stamp': level_stamp,
                                      'decision_id': decision_id})
        self._event(f'A3Sys ({decision_id}): objective {argument}')
        return True
