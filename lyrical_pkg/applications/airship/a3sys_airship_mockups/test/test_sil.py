# ASLab-UPM - A3Sys v3 - A3Sys-S runner: the parts that need no SITL (BSD-3-Clause)
"""Link model, FCS telemetry parsing (failsafes, SYS_STATUS health), scenario table and checks.
The closed-loop runs themselves need ArduPlane SITL (simulator/scripts/run_a3sys_s_all.sh)."""
import importlib.util

import pytest

# Not pytest.importorskip: under ROS 2 Lyrical the launch_testing pytest plugin imports every
# test module while collecting, and a module-level skip there aborts the collection of the
# whole test folder. A skip mark keeps the other modules collected.
HAVE_PYMAVLINK = importlib.util.find_spec('pymavlink') is not None
pytestmark = pytest.mark.skipif(not HAVE_PYMAVLINK, reason='pymavlink is not installed')

if HAVE_PYMAVLINK:
    from a3sys_airship_mockups import sil

    MAV = sil.MAV


class Msg:
    def __init__(self, kind, **fields):
        self._kind = kind
        self.__dict__.update(fields)

    def get_type(self):
        return self._kind

    def get_srcComponent(self):  # noqa: N802
        return 1


def test_link_model_loses_and_restores_with_hysteresis():
    link = sil.LinkModel(**sil.LINK_S8)
    link.update(500.0)
    assert link.state == 'NOMINAL'
    link.update(1000.0)
    assert link.state == 'DEGRADED'
    link.update(1101.0)
    assert link.state == 'LOST' and not link.passes()
    link.update(1080.0)
    assert link.state == 'LOST'
    link.update(1040.0)
    assert link.connected


def test_nominal_link_stays_nominal_over_the_circuit():
    link = sil.LinkModel(**sil.LINK_NOMINAL)
    link.update(2500.0)
    assert link.state == 'NOMINAL'


def test_failsafe_texts_are_recognised():
    fcs = sil.Fcs(None)
    fcs.handle(Msg('STATUSTEXT', text='Battery 1 is low 12.10V used 2805 mAh'))
    assert fcs.failsafe == 'BATTERY_LOW' and fcs.failsafes[0][1] == 'BATTERY_LOW'
    fcs = sil.Fcs(None)
    fcs.handle(Msg('STATUSTEXT', text='GCS Failsafe On: switched to RTL'))
    assert fcs.failsafe == 'GCS_LINK_LOSS'
    fcs.handle(Msg('STATUSTEXT', text='GCS Failsafe Off'))
    assert fcs.failsafe == ''


def test_fcs_sensor_health_from_sys_status():
    fcs = sil.Fcs(None)
    assert fcs.sensor_healthy('fcs_sensor_set')                     # before the first report
    bits = sum(sil.SENSOR_BITS.values())
    fcs.handle(Msg('SYS_STATUS', battery_remaining=80, onboard_control_sensors_present=bits,
                   onboard_control_sensors_enabled=bits, onboard_control_sensors_health=bits))
    assert fcs.sensor_healthy('fcs_sensor_set')
    no_baro = bits & ~MAV.MAV_SYS_STATUS_SENSOR_ABSOLUTE_PRESSURE
    fcs.handle(Msg('SYS_STATUS', battery_remaining=80, onboard_control_sensors_present=bits,
                   onboard_control_sensors_enabled=bits, onboard_control_sensors_health=no_baro))
    assert not fcs.sensor_healthy('fcs_barometer')
    assert not fcs.sensor_healthy('fcs_sensor_set')
    assert fcs.sensor_healthy('fcs_imu')


def test_scenario_table_covers_the_scenarios_detailed_on_sil():
    from a3sys_airship_mockups.scenarios import DETAILED_ON_SIL
    assert set(DETAILED_ON_SIL) <= set(sil.SIL_SCENARIOS)
    assert ('S12', 5) in sil.matrix() and ('S17', 4) in sil.matrix()


def _summary(**kw):
    s = {'level': 5, 'decisions': [], 'fcs_failsafe': '', 'fcs_failsafe_at_s': None, 'landed_at_s': 300.0,
         'anticipation_names': [], 'invariants': {'ceiling': 5, 'max_level': 5, 'raises_not_from_console': 0,
                                                  'commands_below_l5': 0, 'flight_critical_switched': 0}}
    s.update(kw)
    return s


def test_check_s12():
    rtl = {'t': 61.0, 'id': 'set_objective_return_to_launch', 'state': 'EXECUTED'}
    assert sil.check_s12(_summary(decisions=[rtl])) == []
    late = _summary(decisions=[rtl], fcs_failsafe='BATTERY_LOW', fcs_failsafe_at_s=200.0)
    assert 'L5: the FCS battery failsafe does not fire' in sil.check_s12(late)
    l1 = _summary(level=1, decisions=[dict(rtl, state='WOULD_HAVE')], fcs_failsafe='BATTERY_LOW',
                  fcs_failsafe_at_s=249.0)
    assert sil.check_s12(l1) == []


def test_check_invariants():
    bad = _summary(invariants={'ceiling': 5, 'max_level': 5, 'raises_not_from_console': 1,
                               'commands_below_l5': 0, 'flight_critical_switched': 0})
    assert 'level raised by a source other than the console' in sil.check_s12(bad)
