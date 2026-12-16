# ASLab-UPM - A3Sys v3 - self-model, catalogue, metacontroller and application interface
# (SA-01..SA-05, S11, S15; generic: tested on the demo fixture, without any application)
import copy
import dataclasses

import pytest
import yaml

from a3sys.core.application import Application, ApplicationError, load_application
from a3sys.core.authority import SOURCE_CONSOLE
from a3sys.core.catalogue import Catalogue, CatalogueError
from a3sys.core.levels import Level
from a3sys.core.selfmodel import ApplicationModel, ModelError, Observations

from a3sys_testutil import config

DEMO_APP = 'demo_app:DemoApplication'


def _model(name='demo_m'):
    cfg = config(name)
    return cfg, ApplicationModel.load(cfg.application_model_path, cfg.deployment)


def test_application_model_restricted_per_deployment():
    _, model = _model('demo_m')
    assert model.functions and model.objectives and model.values
    for f in model.functions.values():
        assert f['default'] in f['designs']
    assert 'mock_sensor' in model.components and 'from_mock_sensor' in model.functions['sensing']['designs']
    _, model = _model('demo_soi')
    assert 'mock_sensor' not in model.components
    assert 'from_mock_sensor' not in model.functions['sensing']['designs']


def test_inconsistent_model_rejected(tmp_path):
    cfg = config('demo_m')
    with open(cfg.application_model_path) as handle:
        data = yaml.safe_load(handle)
    bad = copy.deepcopy(data)
    first = next(iter(bad['functions']))
    bad['functions'][first]['default'] = 'no_such_design'
    path = tmp_path / 'bad.yaml'
    path.write_text(yaml.safe_dump(bad))
    with pytest.raises(ModelError):
        ApplicationModel.load(str(path), cfg.deployment)


def test_default_objective_is_the_mission_objective():
    _, model = _model()
    assert model.mission_objectives() == ['reach_goal']
    assert model.default_objective() == 'reach_goal'


def test_catalogue_refuses_flight_critical_hardware(tmp_path):
    _, model = _model()
    path = tmp_path / 'cat.yaml'
    path.write_text(yaml.safe_dump({'catalogue': 'bad', 'adaptations': {'cut_actuator': {
        'kind': 'POWER_CYCLE_NODE', 'target': 'HARDWARE', 'component': 'actuator', 'node': 'x',
        'trigger': {'component_unavailable': ['actuator']}}}}))
    with pytest.raises(CatalogueError):
        Catalogue.load(str(path), model)


@pytest.mark.parametrize('level,expected', [(1, 'WOULD_HAVE'), (2, 'ADVISED'), (3, 'EXECUTE_SHADOW'),
                                            (4, 'PENDING_CONFIRMATION'), (5, 'EXECUTE_ACTIVE')])
def test_stack_adaptation_outcome_per_level(level, expected):
    cfg, model = _model()
    cat = Catalogue.load(cfg.catalogue_path, model)
    outcome, _, _ = cat['switch_sensing_design'].classify(Level(level), False, True)
    assert expected in outcome.upper()


def test_readiness_service(make_core):
    core = make_core()
    report = core.readiness()
    assert report['deployment'] == 'DEPLOY_M' and 'level' in report
    assert 'energy_margin_wh' not in report             # no application figures in the generic core


def test_trajectory_validation_not_provided_by_generic_application(make_core):
    core = make_core()
    valid, binding, reasons, level = core.validate_trajectory([0.0, 100.0], [0.0, 0.0], 10.0)
    assert not valid and binding == 'not_provided' and level == int(Level.L1)


def test_pre_approval_executes_at_l4_without_confirmation(make_core):
    core = make_core()
    core.request_level(4, SOURCE_CONSOLE, True)
    accepted = core.pre_approve(['power_cycle_sensor_a', 'no_such_adaptation'])
    assert accepted == ['power_cycle_sensor_a']


# --------------------------------------------------------------------- application interface
def test_generic_application_by_default(make_core):
    core = make_core()
    assert type(core.application) is Application and core.application.name == 'generic'
    assert core.config.summary()['application'] == 'generic'


@pytest.mark.parametrize('spec, message', [
    ('no_module', 'expected package.module:Class'),
    ('no_such_module_xyz:App', 'cannot import'),
    ('demo_app:NoSuchClass', 'has no NoSuchClass'),
    ('a3sys_testutil:Clock', 'not a subclass'),
])
def test_bad_application_refused(spec, message):
    cfg, model = _model()
    with pytest.raises(ApplicationError, match=message):
        load_application(spec, model, cfg)


def _sensors_present(core, clock):
    for name in ('sensor_a', 'computer'):
        core.selfmodel.observers.component_seen(name, True, clock.t)


def test_application_inputs_evaluation_and_predicates(make_core, clock):
    core = make_core(application=DEMO_APP)
    app = core.application
    assert app.name == 'demo'
    core.request_level(5, SOURCE_CONSOLE, True)
    # The goal is out of range but home is reachable: the predicted requirement goal_reachable
    # is violated and set_objective_return_home (requires home_reachable) is selected at L5.
    _sensors_present(core, clock)
    app.odometry(distance_to_goal_m=5000.0, battery_range_m=3000.0, distance_home_m=1000.0, now=clock.t)
    core.selfmodel.observers.mission({'objective': 'reach_goal', 'phase': 'MOVING'})
    result = core.cycle()
    assert result.situation.metrics['goal_margin'] == -2000.0
    assert result.situation.requirements['goal_reachable'] == 'VIOLATED'
    assert result.situation.objectives['reach_goal'] == 'PREDICTED_UNACHIEVABLE'
    chosen = [d for d in result.decisions if d.trigger == 'requirement_violated:goal_reachable']
    assert chosen and chosen[0].adaptation_id == 'set_objective_return_home'
    assert core.selfmodel.observations.app['odometry'] == {'range_m': 3000.0}


def test_predicate_false_blocks_adaptation(make_core, clock):
    core = make_core(application=DEMO_APP)
    core.request_level(5, SOURCE_CONSOLE, True)
    _sensors_present(core, clock)
    core.application.odometry(5000.0, 3000.0, 4000.0, clock.t)      # home out of range too
    core.selfmodel.observers.mission({'objective': 'reach_goal', 'phase': 'MOVING'})
    result = core.cycle()
    ids = [d.adaptation_id for d in result.decisions if d.trigger == 'requirement_violated:goal_reachable']
    assert 'set_objective_return_home' not in ids


def test_application_readiness_key_metrics_and_trajectory(make_core, clock):
    core = make_core(application=DEMO_APP)
    core.application.odometry(100.0, 3000.0, 50.0, clock.t)
    core.cycle()
    assert core.readiness()['goal_margin'] == 2900.0
    assert core.application.key_metrics() == ('goal_margin',)
    valid, binding, reasons, _ = core.validate_trajectory([0.0, 1.0], [0.0, 0.0], 1.0)
    assert valid and reasons == ['demo: always valid']


def test_application_state_survives_snapshot_and_old_logs():
    obs = Observations(power_nodes={'n1': False}, app={'x': {'a': 1}})
    again = Observations.from_snapshot(obs.snapshot())
    assert again.power_nodes == {'n1': False} and again.app == {'x': {'a': 1}}
    old = Observations.from_snapshot({'components': {}, 'metrics': {}, 'mission': {}, 'environment': {},
                                      'fcs': {'mode': 'AUTO'}, 'power': {'nodes': {'n2': True}}})
    assert old.power_nodes == {'n2': True}


def test_unpowered_node_makes_component_unavailable(make_core, clock):
    core = make_core()
    ob = core.selfmodel.observers
    ob.component_seen('sensor_a', True, clock.t)
    assert core.selfmodel.component_status('sensor_a', clock.t) == 'AVAILABLE'
    ob.power_nodes({'node_sensor_a': False})
    assert core.selfmodel.component_status('sensor_a', clock.t) == 'UNAVAILABLE'


def test_effectors_configuration(tmp_path):
    cfg = config('demo_m')
    assert cfg.effectors['switch_load'] == '/a3sys/effect/switch_load'
    assert dataclasses.replace(cfg, application=DEMO_APP).application == DEMO_APP
