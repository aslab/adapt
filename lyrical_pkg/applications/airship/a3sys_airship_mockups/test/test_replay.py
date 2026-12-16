# ASLab-UPM - A3Sys v3 - deterministic L0 replay (S10, PF-05; dynamic assemblies replayed from the log, P-5)
import pytest

from a3sys.core.core import replay_log
from a3sys_airship_mockups import harness
from a3sys_airship_mockups.scenarios import SCENARIOS


@pytest.mark.parametrize('sid,level', [('S3', 4), ('S5', 5), ('S8', 3), ('S8', 5), ('S12', 4),
                                       ('S17d', 3), ('S17d', 4), ('S17d', 5), ('S17h', 5), ('S18', 4)])
def test_replay_reproduces_decisions(tmp_path, sid, level):
    log = str(tmp_path / f'{sid}_L{level}.jsonl')
    scenario = SCENARIOS[sid]
    run = harness.run(scenario, level, seed=0, log_path=log)
    run.recorder.close()
    summary = replay_log(harness.load(scenario.config, **scenario.overrides), log)
    assert summary['cycles'] > 0
    assert summary['differing'] == 0, summary
    assert summary['reproduced'] > 0


def test_replay_has_no_effects(tmp_path):
    log = str(tmp_path / 's8.jsonl')
    run = harness.run(SCENARIOS['S8'], 5, seed=0, log_path=log)
    run.recorder.close()
    from a3sys.core.core import A3SysCore, ReplayClock
    core = A3SysCore(harness.load('a3sys_m'), ReplayClock(), replay=True)
    core.start()
    assert core.authority.level == 0
    assert not core.request_level(2, 0, True)[0]
