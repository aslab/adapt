# ASLab-UPM - A3Sys v3 - MyRobot in Gazebo: the robot software without ROS (BSD-3-Clause)
import math

import pytest
from a3sys_myrobot_gazebo.robot_software import (FAULTS, SAFE_WAYPOINT, WAYPOINTS_GOAL, RobotSoftware,
                                                 pairs)

SQUARE = [(10.0, 0.0), (10.0, 10.0), (0.0, 10.0), (0.0, 0.0)]


def robot(**kw):
    r = RobotSoftware(SQUARE, (-2.0, 5.0), laps=2, **kw)
    r.start()
    return r


def test_pairs():
    assert pairs([1, 2, 3, 4]) == [(1.0, 2.0), (3.0, 4.0)]
    with pytest.raises(ValueError):
        pairs([1, 2, 3])


def test_faults_are_those_of_the_mockup():
    sim = pytest.importorskip('a3sys_myrobot_mockups.sim')
    assert FAULTS == sim.FAULTS


def test_lidar_zeros_and_clear():
    r = robot()
    scan = [4.0, 5.0, float('inf')]
    assert r.lidar_out(scan, 0.0) == scan
    assert r.inject('lidar_zeros')
    assert r.lidar_out(scan, 1.0) == [0.0, 0.0, 0.0]
    r.switch('pdu_port_3', True, True, 4, now=2.0)        # a power cycle does not cure it
    assert r.lidar_out(scan, 3.0) is None                 # off while it restarts
    assert r.lidar_out(scan, 4.5) == [0.0, 0.0, 0.0]
    assert r.inject('clear:lidar_zeros')
    assert r.lidar_out(scan, 5.0) == scan
    assert not r.inject('clear:lidar_zeros')


def test_power_cycle_ends_a_transient_fault():
    r = robot(power_cycle_s=2.0)
    r.inject('lidar_transient')
    assert r.lidar_out([1.0], 0.0) == [0.0]
    assert not r.switch('pdu_port_3', True, True, 3, now=1.0)     # below L4: refused
    assert r.effects.refused[-1]['service'] == 'pdu/switch_load'
    assert r.switch('pdu_port_3', True, True, 4, now=1.0)
    assert r.lidar_out([1.0], 2.0) is None
    assert r.lidar_out([1.0], 3.1) == [1.0]
    assert 'lidar_transient' not in r.active_faults
    assert not r.switch('base', False, False, 5, now=4.0)        # the wheel motors are not on the PDU


def test_switching_off_the_lidar():
    r = robot()
    assert r.switch('pdu_port_3', False, False, 4, now=0.0)
    assert r.lidar_out([1.0], 1.0) is None
    assert r.switch('pdu_port_3', True, False, 4, now=2.0)
    assert r.lidar_out([1.0], 2.0) == [1.0]


def test_reconfigure_levels_and_scan_source():
    r = robot()
    assert r.scan_source() == 'lidar'
    assert not r.reconfigure('shadow', 'navigation', 'nav_camera', 2)
    assert r.reconfigure('shadow', 'navigation', 'nav_camera', 3)
    assert r.scan_source() == 'lidar'                              # the shadow stack never drives
    assert not r.reconfigure('active', 'navigation', 'nav_camera', 3)
    assert not r.reconfigure('active', 'navigation', 'nav_sonar', 5)
    assert r.reconfigure('active', 'navigation', 'nav_camera', 4)
    assert r.scan_source() == 'camera'
    assert r.stack_configuration('active') == {'designs': {'navigation': 'nav_camera'}, 'params': {},
                                               'has_control_authority': True}
    r.inject('camera_loss')
    assert not r.camera_scan_usable()


def test_patrol_and_distance_to_goal():
    r = robot()
    assert len(r.plan) == 8
    assert r.target() == (10.0, 0.0)
    assert r.distance_to_goal(0.0, 0.0) == pytest.approx(80.0)
    assert r.next_heading() == pytest.approx(math.pi / 2)
    for _ in range(7):
        r.reached()
    assert r.target() == (0.0, 0.0)
    assert r.distance_to_goal(0.0, 10.0) == pytest.approx(10.0)
    r.reached()
    assert r.phase == 'ARRIVED' and r.target() is None
    assert r.distance_to_goal(0.0, 0.0) == 0.0


def test_mission_command_needs_l5():
    r = robot()
    assert not r.command(0, SAFE_WAYPOINT, 4)
    assert r.objective == WAYPOINTS_GOAL
    assert not r.command(0, 'somewhere', 5)
    assert r.command(0, SAFE_WAYPOINT, 5)
    assert r.target() == (-2.0, 5.0)
    r.reached()
    assert r.phase == 'ARRIVED'
    assert r.command(0, WAYPOINTS_GOAL, 5)                       # back to the patrol
    assert r.phase == 'NAVIGATING' and r.target() == (10.0, 0.0)


def test_battery_and_drain():
    r = robot(soc=0.9, drain_cap_soc=0.15, drain_factor=2.0)
    r.drive(300.0)
    assert r.soc == pytest.approx(0.8)
    r.inject('battery_drain')
    assert r.soc == pytest.approx(0.15)
    r.drive(30.0)
    assert r.soc == pytest.approx(0.13)
    r.inject('clear:battery_drain')
    r.drive(30.0)
    assert r.soc == pytest.approx(0.12)
    r.drive(1e6)
    assert r.soc == 0.0 and r.battery_empty()


def test_diagnostics():
    r = robot()
    fresh = {'camera': True, 'camera_scan': True, 'odom': True, 'nav2': True}
    names = [d['name'] for d in r.diagnostics(fresh, 0.12, 50.0, 12.0, 0.4)]
    assert names == ['camera', 'pointcloud_to_laserscan', 'amcl', 'nav2', 'base', 'operator_link']
    assert 'lidar' not in names                                  # judged from its scan by A3Sys
    diag = {d['name']: d['values'] for d in r.diagnostics(fresh, 0.12, 50.0, 12.0, 0.4)}
    assert diag['amcl'] == {'pose_cov_m': '0.12'}
    assert diag['nav2'] == {'distance_to_goal_m': '50.0', 'distance_to_safe_waypoint_m': '12.0',
                            'speed_mps': '0.40'}
    r.inject('camera_loss')
    r.inject('link_loss')
    names = [d['name'] for d in r.diagnostics(dict(fresh, odom=False), None, 0, 0, 0)]
    assert names == ['nav2']
    r.inject('link_restore')
    assert 'operator_link' in [d['name'] for d in r.diagnostics(fresh, None, 0, 0, 0)]


def test_reset():
    r = robot()
    r.inject('lidar_zeros')
    r.reconfigure('active', 'navigation', 'nav_camera', 4)
    r.reached()
    r.reset()
    assert r.phase == 'PARKED' and r.index == 0 and not r.active_faults
    assert r.scan_source() == 'lidar' and r.lidar_out([1.0], 0.0) == [1.0]
