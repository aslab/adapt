# ASLab-UPM - A3Sys v3 - MyRobot example: headless scenario regression (BSD-3-Clause)
import pytest

from a3sys_myrobot_mockups import harness
from a3sys_myrobot_mockups.scenarios import SCENARIOS, matrix


@pytest.mark.parametrize('sid,level', matrix())
def test_scenario(sid, level):
    scenario = SCENARIOS[sid]
    run = harness.run(scenario, level, seed=0)
    failures = scenario.check(run)
    assert not failures, failures


@pytest.mark.parametrize('seed', [1, 2])
def test_lidar_loss_other_seeds(seed):
    scenario = SCENARIOS['R2']
    for level in scenario.levels:
        assert not scenario.check(harness.run(scenario, level, seed=seed)), (seed, level)


def test_lidar_loss_explained_with_value_changes():
    """As in the SysSelf log: the substitution states the values it changes."""
    run = harness.run(SCENARIOS['R2'], 5)
    executed = run.decisions('use_camera_scan', 'EXECUTED')
    assert executed and executed[0].value_changes['robot_integrity'] == 'DECREASED'
    assert any('lidar' in reason for reason in executed[0].reasons)


def test_soi_deployment_never_acts():
    """On the robot in operation (ceiling L2) the same fault is only advised."""
    config = harness.load('myrobot_soi')
    run = harness.run(SCENARIOS['R2'], 2, config=config)
    assert not run.world.effects.reconfigurations and not run.world.effects.switches
    assert 'ADVISED' in run.states('use_camera_scan')


def test_replay_reproduces_the_decisions(tmp_path):
    from a3sys.core.core import replay_log
    log = tmp_path / 'r2.jsonl'
    harness.run(SCENARIOS['R2'], 5, log_path=str(log))
    report = replay_log(harness.load('myrobot_m'), str(log))
    assert report['differing'] == 0 and report['reproduced'] > 0, report
