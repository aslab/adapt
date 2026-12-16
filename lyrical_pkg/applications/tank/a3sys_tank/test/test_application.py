# ASLab-UPM - A3Sys v3 - Tank example: configuration and the application on the core (BSD-3-Clause)
import shutil

import pytest

from a3sys.core.config import ConfigurationError, load_configuration
from a3sys_tank import harness
from a3sys_tank.harness import SCENARIOS


def test_configurations_load_with_their_ceilings():
    m = harness.load('tank_m')
    soi = harness.load('tank_soi')
    assert m.ceiling.name == 'L5' and m.allow_fault_injection
    assert soi.ceiling.name == 'L2' and not soi.allow_fault_injection and soi.raise_only_when_at_rest
    assert m.application == 'a3sys_tank.application:TankApplication'


def test_tampered_configuration_is_refused(tmp_path):
    root = tmp_path / 'config'
    shutil.copytree(harness.config_root(), root)
    path = root / 'deployments' / 'tank_soi.yaml'
    path.write_text(path.read_text().replace('ceiling: L2', 'ceiling: L5'))
    with pytest.raises(ConfigurationError):
        load_configuration('deployments/tank_soi.yaml', str(root))


def test_designs_ranked_and_mapped_to_their_controllers():
    run = harness.run(SCENARIOS['T7'], 1)
    app = run.core.application
    assert app.quality == {'control_mpc': 1.0, 'control_lqr': 0.8, 'control_pid': 0.6}
    assert app.controller_of == {'control_mpc': 'mpc_controller', 'control_lqr': 'lqr_controller',
                                 'control_pid': 'pid_controller'}


def test_observation_reaches_the_self_model():
    run = harness.run(SCENARIOS['T2'], 1)
    sit = run.core.selfmodel.situation
    assert sit.components['mpc_controller'] == 'UNAVAILABLE'
    assert sit.functions['temperature_control'] == 'UNAVAILABLE'
    assert run.core.application.states['mpc_controller'].state.value == 'ERROR'
    assert run.core.selfmodel.best_alternative('temperature_control', sit.components) == 'control_lqr'


def test_restore_waits_for_the_restore_delay():
    run = harness.run(SCENARIOS['T5'], 5)
    gap_violations = [d for d in run.core.history if d.trigger == 'requirement_violated:preferred_controller']
    assert gap_violations and all(d.t >= 70.0 for d in gap_violations)


def test_soi_deployment_only_advises():
    config = harness.load('tank_soi')
    run = harness.run(SCENARIOS['T2'], 2, config=config)
    assert 'ADVISED' in run.states('switch_controller')
    assert not run.world.system.effects.reconfigurations


def test_anticipation_of_overtemperature():
    run = harness.run(SCENARIOS['T4l'], 1)
    records = [r for r in run.records('cycle')]
    assert records
    threats = [a for a in run.core.metacontroller.last.anticipations if a['name'] == 'overtemperature']
    assert threats
