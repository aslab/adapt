# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: observe_state, the polymorphic component observer
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""observe_state(component, now): the state of any component of the system.

One generic function, one implementation per kind of component (functools.singledispatch):
the caller never needs to know what it is observing. Every implementation returns the same
StateReport: a ComponentState, a human-readable detail and the numbers it was judged from.

    observe_state(controller, now)   heartbeat, exceptions, validity of the output, deadlines
    observe_state(sensor, now)       heartbeat and range of the reading
    observe_state(heater, now)       safety cutout, commanded against measured power
    observe_state(anything, now)     generic: a heartbeat if it has one, else UNKNOWN

A new kind of component gets its own observer with @observe_state.register; until then the
generic one applies (as it does to the controller switch).

The state is what the component shows of itself. Some faults do not show there: a controller
whose output is stuck looks WORKING. Those are found one level up, by the requirements on the
function (see application.py).
"""
import math
from dataclasses import dataclass, field
from enum import Enum
from functools import singledispatch
from typing import Dict

from .controllers import Controller
from .plant import Heater, TemperatureSensor


class ComponentState(str, Enum):
    WORKING = 'WORKING'        # doing its job
    DEGRADED = 'DEGRADED'      # doing its job, with a problem worth reporting
    ERROR = 'ERROR'            # alive, but not doing its job
    STALE = 'STALE'            # no sign of life (no heartbeat)
    OFF = 'OFF'                # switched off (e.g. by a protection)
    UNKNOWN = 'UNKNOWN'        # nothing to judge from

    @property
    def usable(self) -> bool:
        """Whether the component can be used: WORKING or DEGRADED."""
        return self in (ComponentState.WORKING, ComponentState.DEGRADED)


@dataclass(frozen=True)
class StateReport:
    state: ComponentState
    detail: str = ''
    metrics: Dict[str, float] = field(default_factory=dict)


def _heartbeat_age(component, now: float) -> float:
    return now - float(getattr(component, 'last_heartbeat', -math.inf))


@singledispatch
def observe_state(component, now: float) -> StateReport:
    """Generic observer: any component with a heartbeat (last_heartbeat, heartbeat_timeout_s)."""
    if not hasattr(component, 'last_heartbeat'):
        return StateReport(ComponentState.UNKNOWN, f'{type(component).__name__}: no health signal')
    age = _heartbeat_age(component, now)
    timeout = float(getattr(component, 'heartbeat_timeout_s', 2.0))
    if age > timeout:
        return StateReport(ComponentState.STALE, f'no heartbeat for {age:.1f} s', {'heartbeat_age_s': age})
    return StateReport(ComponentState.WORKING, 'heartbeat', {'heartbeat_age_s': age})


@observe_state.register
def _(controller: Controller, now: float) -> StateReport:
    age = _heartbeat_age(controller, now)
    metrics = {'heartbeat_age_s': age, 'exec_time_s': controller.exec_time_s,
               'deadline_misses': float(controller.recent_deadline_misses()),
               'errors_total': float(controller.errors_total)}
    if age > 3.0 * controller.period_s:
        return StateReport(ComponentState.STALE, f'no heartbeat for {age:.1f} s', metrics)
    if controller.consecutive_errors:
        return StateReport(ComponentState.ERROR, f'{controller.consecutive_errors} failed periods: '
                           f'{controller.last_error}', metrics)
    if not math.isfinite(controller.output) or not 0.0 <= controller.output <= controller.u_max:
        return StateReport(ComponentState.ERROR, f'invalid output {controller.output}', metrics)
    misses = controller.recent_deadline_misses()
    if misses:
        return StateReport(ComponentState.DEGRADED, f'{misses}/10 deadline misses '
                           f'({controller.exec_time_s:.1f} s > {controller.period_s:.1f} s)', metrics)
    return StateReport(ComponentState.WORKING, f'output {controller.output:.0f} W', metrics)


@observe_state.register
def _(sensor: TemperatureSensor, now: float) -> StateReport:
    age = _heartbeat_age(sensor, now)
    metrics = {'heartbeat_age_s': age}
    if age > sensor.heartbeat_timeout_s:
        return StateReport(ComponentState.STALE, f'no sample for {age:.1f} s', metrics)
    low, high = sensor.range_c
    if not math.isfinite(sensor.value_c) or not low <= sensor.value_c <= high:
        return StateReport(ComponentState.ERROR, f'reading {sensor.value_c} out of range', metrics)
    return StateReport(ComponentState.WORKING, f'{sensor.value_c:.2f} C', metrics)


@observe_state.register
def _(heater: Heater, now: float) -> StateReport:
    age = _heartbeat_age(heater, now)
    measured_w = heater.current_a * heater.supply_v
    metrics = {'heartbeat_age_s': age, 'heater_measured_w': measured_w}
    if age > heater.heartbeat_timeout_s:
        return StateReport(ComponentState.STALE, f'no status for {age:.1f} s', metrics)
    if heater.cutout:
        return StateReport(ComponentState.OFF, f'safety cutout tripped (>= {heater.cutout_c:.0f} C)', metrics)
    if abs(measured_w - heater.command_w) > 0.05 * heater.max_w:
        return StateReport(ComponentState.ERROR, f'commanded {heater.command_w:.0f} W, measured {measured_w:.0f} W',
                           metrics)
    return StateReport(ComponentState.WORKING, f'{measured_w:.0f} W', metrics)
