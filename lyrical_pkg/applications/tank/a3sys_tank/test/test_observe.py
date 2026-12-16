# ASLab-UPM - A3Sys v3 - Tank example: the polymorphic observe_state (BSD-3-Clause)
import math
import random

import pytest

from a3sys_tank.controllers import ControllerSwitch, LqrController, MpcController, PidController
from a3sys_tank.observe import ComponentState, StateReport, observe_state
from a3sys_tank.plant import NOMINAL_MODEL, Heater, TemperatureSensor

W, D, E, S, OFF, U = (ComponentState.WORKING, ComponentState.DEGRADED, ComponentState.ERROR,
                      ComponentState.STALE, ComponentState.OFF, ComponentState.UNKNOWN)


def run(controller, periods=3, start=0.0):
    t = start
    for _ in range(periods):
        t += 1.0
        controller.run(t, 59.0, 60.0, 1300.0)
    return t


@pytest.mark.parametrize('cls', [MpcController, LqrController, PidController])
@pytest.mark.parametrize('fault,expected', [(None, W), ('exception', E), ('nan', E), ('overrun', D),
                                            ('stuck', W), ('hang', S)])
def test_controller_states(cls, fault, expected):
    c = cls('c', NOMINAL_MODEL)
    t = run(c)
    if fault:
        c.inject(fault)
    t = run(c, 4, t)
    report = observe_state(c, t)
    assert isinstance(report, StateReport)
    assert report.state == expected, report.detail


def test_stuck_output_looks_working_but_is_full_power():
    c = PidController('c', NOMINAL_MODEL)
    c.inject('stuck')
    t = run(c)
    assert observe_state(c, t).state == W and c.output == NOMINAL_MODEL.heater_max_w


def test_repair_clears_the_fault_and_starts_a_new_generation():
    c = LqrController('c', NOMINAL_MODEL)
    c.inject('exception')
    t = run(c)
    assert observe_state(c, t).state == E
    c.repair()
    t = run(c, 1, t)
    assert observe_state(c, t).state == W and c.generation == 1


def test_sensor_and_heater_have_their_own_observers():
    sensor = TemperatureSensor(random.Random(0), 60.0)
    sensor.sample(60.0, 0.1, 10.0)
    assert observe_state(sensor, 10.0).state == W
    assert observe_state(sensor, 12.0).state == S
    sensor.value_c = math.nan
    assert observe_state(sensor, 10.0).state == E
    heater = Heater(3000.0)
    heater.command(1500.0)
    heater.update(60.0, 1.0)
    assert observe_state(heater, 1.0).state == W
    heater.update(96.0, 2.0)
    assert observe_state(heater, 2.0).state == OFF


def test_generic_observer_for_the_switch_and_for_anything():
    c = {'control_pid': PidController('c', NOMINAL_MODEL)}
    switch = ControllerSwitch(c, 'control_pid', 3000.0)
    switch.apply(5.0)
    assert observe_state(switch, 5.0).state == W
    assert observe_state(switch, 9.0).state == S
    assert observe_state(object(), 0.0).state == U


def test_usable_states():
    assert W.usable and D.usable
    assert not any(s.usable for s in (E, S, OFF, U))
