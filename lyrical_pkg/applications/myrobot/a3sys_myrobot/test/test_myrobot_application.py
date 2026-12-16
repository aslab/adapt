# ASLab-UPM - A3Sys v3 - MyRobot example: observation, evaluation, configuration (BSD-3-Clause)
"""The MyRobot application on the generic core, without ROS and without mockups."""
import dataclasses
import os

import pytest

from a3sys.core.config import ConfigurationError, load_configuration
from a3sys.core.core import A3SysCore

CONFIG_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config')
SCAN_OK = [4.0] * 36
SCAN_ZEROS = [0.0] * 36


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def config(name='myrobot_m', **overrides):
    cfg = load_configuration(f'deployments/{name}.yaml', CONFIG_ROOT)
    overrides.setdefault('reasoner', 'python')
    return dataclasses.replace(cfg, **overrides)


@pytest.fixture
def robot():
    clock = Clock()
    core = A3SysCore(config(), clock)
    ok, message = core.start()
    assert ok, message
    return core, clock


def feed(core, clock, scan=SCAN_OK, soc=0.9, to_goal=1000.0, to_safe=100.0, link=True):
    ob = core.selfmodel.observers
    for comp in ('camera', 'pointcloud_to_laserscan', 'nav2', 'base') + (('operator_link',) if link else ()):
        ob.diagnostic(comp, 0, {}, clock.t)
    ob.diagnostic('amcl', 0, {'pose_cov_m': '0.1'}, clock.t)
    ob.diagnostic('nav2', 0, {'distance_to_goal_m': str(to_goal), 'distance_to_safe_waypoint_m': str(to_safe)},
                  clock.t)
    core.application.lidar_scan(scan, 0.05, 30.0, clock.t)
    core.application.battery(soc, clock.t)
    ob.mission({'objective': 'waypoints_goal', 'phase': 'NAVIGATING'})


def test_configurations_load_with_their_ceilings():
    assert config('myrobot_m').ceiling.name == 'L5'
    soi = config('myrobot_soi')
    assert soi.ceiling.name == 'L2' and soi.raise_only_when_at_rest and not soi.switchable_nodes
    assert soi.application == 'a3sys_myrobot.application:MyRobotApplication'
    assert soi.effectors['switch_load'] == '/pdu/switch_load'


def test_tampered_configuration_is_refused(tmp_path):
    import shutil
    root = tmp_path / 'config'
    shutil.copytree(CONFIG_ROOT, root)
    path = root / 'deployments' / 'myrobot_soi.yaml'
    path.write_text(path.read_text().replace('ceiling: L2', 'ceiling: L5'))
    with pytest.raises(ConfigurationError):
        load_configuration('deployments/myrobot_soi.yaml', str(root))


def test_application_is_loaded_from_the_configuration(robot):
    core, _ = robot
    assert type(core.application).__name__ == 'MyRobotApplication'
    assert core.application.key_metrics() == ('goal_range_margin_m', 'battery_soc')


def test_nominal_navigation(robot):
    core, clock = robot
    feed(core, clock)
    core.cycle()
    sit = core.selfmodel.situation
    assert sit.components['lidar'] == 'AVAILABLE'
    assert sit.functions['navigation'] == 'NOMINAL'
    assert sit.metrics['goal_range_margin_m'] == pytest.approx(0.9 * 3000 - 300 - 1000)


def test_scan_of_zeros_makes_the_lidar_unavailable(robot):
    """SysSelf Sc1: the driver is alive but publishes zeros; the observer judges the data."""
    core, clock = robot
    feed(core, clock, scan=SCAN_ZEROS)
    core.cycle()
    sit = core.selfmodel.situation
    assert sit.components['lidar'] == 'UNAVAILABLE'
    assert sit.functions['navigation'] == 'UNAVAILABLE'
    assert core.selfmodel.best_alternative('navigation', sit.components) == 'nav_camera'


def test_battery_range_predicate_and_requirement(robot):
    core, clock = robot
    feed(core, clock, soc=0.3, to_goal=1200.0, to_safe=100.0)
    core.cycle()
    result = core.metacontroller.last
    assert result.predicates['safe_waypoint_reachable']
    assert core.selfmodel.situation.requirements['goal_reachable'] == 'VIOLATED'
    assert any(a['threat'] for a in result.anticipations)


def test_trajectory_validation_against_battery_range(robot):
    core, clock = robot
    feed(core, clock, soc=0.5)
    core.cycle()
    ok, _, _, _ = core.validate_trajectory([0, 500], [0, 0], 0.8)
    too_long, binding, _, _ = core.validate_trajectory([0, 5000], [0, 0], 0.8)
    assert ok and not too_long and binding == 'battery_range'
