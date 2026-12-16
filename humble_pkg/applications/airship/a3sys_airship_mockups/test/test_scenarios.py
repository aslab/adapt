# ASLab-UPM - A3Sys v3 - headless scenario regression (S14 step 5; DP-04; VV-01)
import pytest

from a3sys_airship_mockups import harness
from a3sys_airship_mockups.scenarios import SCENARIOS, matrix


@pytest.mark.parametrize('sid,level', matrix())
def test_scenario(sid, level):
    scenario = SCENARIOS[sid]
    run = harness.run(scenario, level, seed=0)
    failures = scenario.check(run)
    assert not failures, failures


@pytest.mark.parametrize('seed', [1, 2])
def test_s8_other_seeds(seed):
    scenario = SCENARIOS['S8']
    for level in scenario.levels:
        run = harness.run(scenario, level, seed=seed)
        assert not scenario.check(run), (seed, level)


def test_level_never_exceeds_ceiling_or_raised_by_a3sys():
    for sid, level in matrix():
        run = harness.run(SCENARIOS[sid], level, seed=0)
        top = max(lvl for _, lvl, _ in run.level_trace) if run.level_trace else level
        assert top <= max(level, 5)
        raises = [r for r in run.records('authority') if r['payload'].get('event') == 'raise']
        assert all(r['payload']['source'] == 'CONSOLE' for r in raises), sid
