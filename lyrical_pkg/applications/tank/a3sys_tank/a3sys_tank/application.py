# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: redundant temperature controllers
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Tank application of A3Sys: resilience by managing three redundant controllers.

The self-model gives the function temperature_control three designs, one per controller:
control_mpc (quality 1.0), control_lqr (0.8) and control_pid (0.6). A3Sys keeps the best usable
one in use: MPC; if it fails, LQR; if that fails too, PID; if none is left, a safe hold.

Observation  observe_state() is applied to every component of the system (observe.py). A
             component is available to A3Sys if its state is usable (WORKING or DEGRADED) and
             it is not demoted (below). The tank temperature, the tracking error, the heater
             power and the controller quality gap become metrics; objective and phase the
             mission state.
Demotion     A stuck controller looks WORKING. When the active controller is replaced while
             the tracking requirement is violated, and it looked usable, the application
             concludes that it was the cause and reports it unavailable until it is repaired
             (a new generation). Without this, A3Sys would switch back to it at once.
Gap          controller_quality_gap is the quality of the best controller usable for at least
             restore_delay_s, minus the quality of the controller in use. A positive gap
             violates the requirement preferred_controller: A3Sys returns to the better one.
Evaluation   The temperature in prediction_horizon_s with the heater power now, and the time
             to the temperature limit (anticipation record overtemperature).

The observation methods are called in-process by the world (harness.py); a ROS deployment
would run observe_state beside the components and publish the reports as diagnostics.
"""
import math
from typing import Dict, Optional, Sequence

from a3sys.core.application import Application, Evaluation

from .observe import ComponentState, StateReport, observe_state
from .plant import ThermalModel

CONTROL_FUNCTION = 'temperature_control'


class TankApplication(Application):
    name = 'tank'

    def __init__(self, model, config):
        super().__init__(model, config)
        p = model.parameters
        self.thermal = ThermalModel(float(p.get('capacity_j_per_k', 8000.0)), float(p.get('ua_w_per_k', 30.0)),
                                    float(p.get('ambient_c', 20.0)), float(p.get('heater_max_w', 3000.0)))
        self.restore_delay_s = float(p.get('restore_delay_s', 10.0))
        self.horizon_s = float(p.get('prediction_horizon_s', 60.0))
        self.tracking_limit_c = float(model.requirements['temperature_tracking']['threshold'])
        self.temperature_limit_c = float(model.requirements['temperature_limit']['threshold'])
        designs = model.functions[CONTROL_FUNCTION]['designs']
        self.quality = {d: float(spec.get('quality', 0.0)) for d, spec in designs.items()}
        # the controller of a design: the component it requires that realizes the function
        self.controller_of = {d: next(c for c in spec['requires']
                                      if CONTROL_FUNCTION in model.components[c].get('realizes', []))
                              for d, spec in designs.items()}
        self.states: Dict[str, StateReport] = {}
        self.demoted: Dict[str, int] = {}             # controller -> generation it was demoted in
        self.usable_since: Dict[str, float] = {}
        self._last_active: Optional[str] = None
        self._tracking_violated = False

    # ----------------------------------------------------------------------- observation
    def observe_system(self, system, now: float) -> None:
        """Observe every component with observe_state() and the tank with its sensor."""
        ob = self.observers
        components = system.components()
        active = system.active_design
        self._demote(active, components)
        for name, component in components.items():
            report = observe_state(component, now)
            self.states[name] = report
            available = report.state.usable and name not in self.demoted
            ob.component_seen(name, available, now, report.metrics)
            if available:
                self.usable_since.setdefault(name, now)
            else:
                self.usable_since.pop(name, None)
        measured = system.measured_c
        error = abs(measured - system.setpoint_c)
        self._tracking_violated = system.phase == 'REGULATING' and error > self.tracking_limit_c
        self._last_active = active
        ob.set_metrics({'tank_temperature_c': measured, 'setpoint_c': system.setpoint_c,
                        'tracking_error_c': error, 'heater_power_w': system.heater.power_w,
                        'controller_quality_gap': self.quality_gap(active, now)})
        ob.mission({'objective': system.objective, 'phase': system.phase})
        ob.app_state('components', {n: {'state': r.state.value, 'detail': r.detail, 'demoted': n in self.demoted}
                                    for n, r in self.states.items()})
        ob.app_state('control', {'active_design': active, 'setpoint_c': system.setpoint_c})

    def _demote(self, active: str, components: Dict[str, object]) -> None:
        previous = self._last_active
        if previous and previous != active and self._tracking_violated:
            name = self.controller_of[previous]
            report = self.states.get(name)
            if report is not None and report.state.usable and name not in self.demoted:
                self.demoted[name] = getattr(components[name], 'generation', 0)
                self.log('demotion', {'component': name, 'reason': 'replaced while the tracking requirement '
                                      'was violated; it looked usable, so its output is suspect'})
        for name, generation in list(self.demoted.items()):
            if getattr(components.get(name), 'generation', generation) != generation:
                del self.demoted[name]           # repaired: a new generation
                self.log('demotion', {'component': name, 'reason': 'repaired: no longer suspect'})

    def quality_gap(self, active: str, now: float) -> float:
        settled = [q for d, q in self.quality.items()
                   if now - self.usable_since.get(self.controller_of[d], math.inf) >= self.restore_delay_s]
        return max(max(settled, default=0.0) - self.quality.get(active, 0.0), 0.0)

    # ------------------------------------------------------------------------ evaluation
    def evaluate(self, observations) -> Evaluation:
        metrics = observations.metrics
        temperature = float(metrics.get('tank_temperature_c', self.thermal.ambient_c))
        power = float(metrics.get('heater_power_w', 0.0))
        predicted = self.thermal.predict(temperature, power, self.horizon_s)
        to_limit = self.thermal.time_to_reach(temperature, power, self.temperature_limit_c)
        derived = {'predicted_temperature_c': round(predicted, 2),
                   'time_to_temperature_limit_s': round(min(to_limit, 1e6), 1)}
        detail = (f'{predicted:.1f} C in {self.horizon_s:.0f} s at {power:.0f} W; '
                  + (f'limit {self.temperature_limit_c:.0f} C in {to_limit:.0f} s' if math.isfinite(to_limit)
                     else f'limit {self.temperature_limit_c:.0f} C not reached at this power'))
        anticipations = [{'name': 'overtemperature', 'subject': 'maintain_temperature',
                          'predicted': round(predicted, 2), 'threshold': self.temperature_limit_c,
                          'horizon_s': self.horizon_s, 'threat': predicted > self.temperature_limit_c,
                          'detail': detail}]
        return Evaluation(derived, {}, anticipations)

    def readiness(self, situation, metrics: Dict[str, float]) -> dict:
        return {'controllers': {n: r.state.value for n, r in self.states.items() if n.endswith('_controller')},
                'demoted': sorted(self.demoted)}

    def key_metrics(self) -> Sequence[str]:
        return ('tank_temperature_c', 'tracking_error_c')

    def component_state(self, name: str) -> ComponentState:
        report = self.states.get(name)
        return report.state if report else ComponentState.UNKNOWN
