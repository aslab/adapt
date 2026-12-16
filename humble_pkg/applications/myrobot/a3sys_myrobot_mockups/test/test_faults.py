# ASLab-UPM - A3Sys v3 - MyRobot example: injecting and removing mockup faults (BSD-3-Clause)
from a3sys_myrobot_mockups import harness
from a3sys_myrobot_mockups.scenarios import Scenario
from a3sys_myrobot_mockups.sim import DRAIN_PER_M, RobotWorld


def test_lidar_fault_removed_gives_valid_scans_again():
    w = RobotWorld()
    assert w.inject('lidar_zeros') and w.active_faults == ['lidar_zeros']
    assert not any(w.lidar_scan()['ranges'])
    assert w.inject('clear:lidar_zeros')
    assert w.lidar_fault is None and w.active_faults == []
    assert all(r > 0.0 for r in w.lidar_scan()['ranges'])


def test_removing_a_fault_that_is_not_active_fails():
    w = RobotWorld()
    assert not w.clear('camera_loss')
    assert not w.inject('clear:camera_loss')
    assert not w.inject('clear:no_such_fault')


def test_one_lidar_fault_at_a_time():
    w = RobotWorld()
    w.inject('lidar_zeros')
    w.inject('lidar_transient')
    assert w.active_faults == ['lidar_transient'] and w.lidar_fault == 'transient'


def test_camera_link_and_battery_faults_removed():
    w = RobotWorld()
    for fault in ('camera_loss', 'link_loss', 'battery_drain'):
        assert w.inject(fault)
    assert w.active_faults == ['camera_loss', 'link_loss', 'battery_drain']
    soc = w.soc
    assert w.clear('camera_loss') and w.healthy['camera']
    assert w.clear('battery_drain') and w.drain_per_m == DRAIN_PER_M
    assert w.soc == soc                                  # the charge already lost stays lost
    assert w.inject('link_restore') and w.healthy['operator_link']
    assert w.active_faults == []


def test_power_cycle_ends_a_transient_lidar_fault():
    w = RobotWorld()
    w.inject('lidar_transient')
    assert w.switch('pdu_port_3', True, True, level_stamp=4)
    assert w.lidar_fault is None and w.active_faults == []


def test_scripted_removal_is_ground_truth_and_a3sys_sees_the_lidar_again():
    scenario = Scenario('Rx', 'LiDAR zeros, then repaired', (1,), 30.0,
                        events=[(5.0, 'lidar_zeros'), (15.0, 'clear:lidar_zeros')])
    run = harness.run(scenario, 1)
    faults = [rec['payload']['fault_id'] for rec in run.records('ground_truth')]
    assert faults == ['lidar_zeros', 'clear:lidar_zeros']
    assert run.core.metacontroller.last.situation.components['lidar'] == 'AVAILABLE'
    assert any(d.adaptation_id == 'use_camera_scan' and d.state == 'WOULD_HAVE' for d in run.core.history)
