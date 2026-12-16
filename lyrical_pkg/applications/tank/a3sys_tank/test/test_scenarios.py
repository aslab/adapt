# ASLab-UPM - A3Sys v3 - Tank example: headless scenario regression and replay (BSD-3-Clause)
import pytest

from a3sys.core.core import replay_log
from a3sys_tank import harness
from a3sys_tank.scenarios import SCENARIOS, matrix


@pytest.mark.parametrize('sid,level', matrix())
def test_scenario(sid, level):
    scenario = SCENARIOS[sid]
    failures = scenario.check(harness.run(scenario, level, seed=0))
    assert not failures, failures


@pytest.mark.parametrize('seed', [1, 2])
@pytest.mark.parametrize('sid', ['T2', 'T3', 'T4', 'T5', 'T6'])
def test_other_seeds(sid, seed):
    scenario = SCENARIOS[sid]
    for level in scenario.levels:
        assert not scenario.check(harness.run(scenario, level, seed=seed)), (sid, seed, level)


@pytest.mark.parametrize('sid,level', [('T2', 5), ('T4', 5), ('T5', 5), ('T6', 5)])
def test_replay_reproduces_the_decisions(tmp_path, sid, level):
    log = tmp_path / f'{sid}.jsonl'
    run = harness.run(SCENARIOS[sid], level, log_path=str(log))
    run.recorder.close()
    report = replay_log(harness.load('tank_m'), str(log))
    assert report['differing'] == 0 and report['reproduced'] > 0, report
