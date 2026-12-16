# ASLab-UPM - A3Sys v3 - Tank example: the three controllers on the simulated tank (BSD-3-Clause)
import pytest

from a3sys_tank.controllers import dlqr_gain
from a3sys_tank.plant import NOMINAL_MODEL
from a3sys_tank.system import TankSystem


def simulate(design, seconds, **kwargs):
    s = TankSystem(seed=0, active_design=design, **kwargs)
    peak = 0.0
    for _ in range(int(round(seconds / 0.1))):
        s.step(0.1)
        peak = max(peak, s.temperature_c)
    return s, peak


@pytest.mark.parametrize('design,settle_s', [('control_mpc', 200), ('control_lqr', 200), ('control_pid', 260)])
def test_each_controller_heats_up_and_regulates(design, settle_s):
    s, peak = simulate(design, settle_s, initial_temperature_c=20.0)
    assert s.phase == 'REGULATING'
    assert abs(s.measured_c - 60.0) < 0.5
    assert peak < 61.5


def test_mpc_rejects_the_disturbance_best():
    worst = {}
    for design in ('control_mpc', 'control_lqr', 'control_pid'):
        s = TankSystem(seed=0, active_design=design)
        error = 0.0
        for k in range(1500):
            s.step(0.1)
            if k == 300:
                s.set_disturbance(True)
            if k > 300:
                error = max(error, abs(s.measured_c - 60.0))
        worst[design] = error
    assert worst['control_mpc'] < worst['control_lqr'] < worst['control_pid'] < 3.0


def test_mpc_respects_the_heater_limits():
    s = TankSystem(seed=0, initial_temperature_c=20.0)
    for _ in range(600):
        s.step(0.1)
        plan = s.controllers['control_mpc'].plan or []
        assert all(0.0 <= u <= NOMINAL_MODEL.heater_max_w for u in plan)


def test_lqr_gain_is_stabilising():
    a, b = NOMINAL_MODEL.discrete(1.0)
    k1, k2 = dlqr_gain(a, b, 1.0, 1.0, 4e-4, 2e-6)
    assert k1 > 0 and k2 > 0
    # closed loop of the augmented system: both eigenvalues inside the unit circle
    a11, a12, a21, a22 = a - b * k1, -b * k2, 1.0, 1.0
    tr, det = a11 + a22, a11 * a22 - a12 * a21
    disc = tr * tr - 4 * det
    radius = max(abs((tr + disc ** 0.5) / 2), abs((tr - disc ** 0.5) / 2)) if disc >= 0 else det ** 0.5
    assert radius < 1.0


def test_switch_turns_the_heater_off_without_a_valid_output():
    s = TankSystem(seed=0)
    s.inject('mpc:nan')
    for _ in range(20):
        s.step(0.1)
    assert not s.switch.output_valid and s.heater.power_w == 0.0


@pytest.mark.parametrize('to', ['control_lqr', 'control_pid'])
def test_switch_between_healthy_controllers_is_smooth(to):
    s = TankSystem(seed=0)
    for _ in range(600):
        s.step(0.1)
    s.select_controller(to)
    worst = 0.0
    for _ in range(600):
        s.step(0.1)
        worst = max(worst, abs(s.temperature_c - 60.0))
    assert worst < 0.3


def test_effect_sinks_check_the_level_stamp():
    s = TankSystem(seed=0)
    assert not s.reconfigure('temperature_control', 'control_lqr', {}, 3)
    assert s.reconfigure('temperature_control', 'control_lqr', {}, 4)
    assert not s.command(0, 'safe_hold', 4)
    assert s.command(0, 'safe_hold', 5) and s.phase == 'SAFE_HOLD'
    assert len(s.effects.refused) == 2
