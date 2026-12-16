# ASLab-UPM - A3Sys v3 - the A-1 application: configuration items, observation, evaluation, services
# (A3Sys 10; S3, S7, S8, S12, S15, S16; AU-02; the generic core is tested in the a3sys package)
import json
import os
import shutil

import pytest

from a3sys.core.authority import SOURCE_CONSOLE
from a3sys.core.catalogue import Catalogue
from a3sys.core.config import ConfigurationError, load_configuration
from a3sys.core.levels import Level
from a3sys.core.owl import check_consistency, owlready_available
from a3sys.core.selfmodel import ApplicationModel
from a3sys_airship.application import AirShipApplication

from conftest import CONFIG_ROOT, a1_config

EXPECTED = {'a3sys_m': ('DEPLOY_M', Level.L5, None), 'a3sys_s': ('DEPLOY_SIL', Level.L5, None),
            'a3sys_c_hil': ('DEPLOY_HIL', Level.L5, Level.L2), 'a3sys_c_a1': ('DEPLOY_SOI', Level.L2, Level.L1)}

needs_reasoner = pytest.mark.skipif(not owlready_available() or shutil.which('java') is None,
                                    reason='owlready2 or Java not installed')


# ------------------------------------------------------------------ configuration items
@pytest.mark.parametrize('name', sorted(EXPECTED))
def test_released_configurations_load(name):
    cfg = load_configuration(f'deployments/{name}.yaml', CONFIG_ROOT)
    deployment, ceiling, loss = EXPECTED[name]
    assert (cfg.deployment, cfg.ceiling, cfg.console_loss_level) == (deployment, ceiling, loss)
    assert cfg.release == '3.0.0'
    assert cfg.application == 'a3sys_airship.application:AirShipApplication'
    assert cfg.ros_adapter == 'a3sys_airship.ros_adapter:AirShipRosAdapter'
    assert cfg.effectors['switch_load'] == '/aig/switch_load'
    assert cfg.effectors['command_path'] == '/fms/command_path'


# Table 9 of OpsCon v3.0: highest adaptation mode and fault injection per deployment
TABLE9 = {'a3sys_m': ('DYNAMIC', True), 'a3sys_s': ('DYNAMIC', True), 'a3sys_c_hil': ('DYNAMIC', True),
          'a3sys_c_a1': ('STATIC', False)}


@pytest.mark.parametrize('name', sorted(TABLE9))
def test_table9_modes_and_fault_injection(name):
    cfg = load_configuration(f'deployments/{name}.yaml', CONFIG_ROOT)
    assert (cfg.max_mode, cfg.allow_fault_injection) == TABLE9[name]
    assert cfg.generator.method == 'SELF_MODEL_REASONING'
    assert cfg.effectors['migrate_active'] == '/stack/active/a3sys_migrate'


def test_fault_injection_on_a1_refused(tmp_path):
    root = tmp_path / 'config'
    shutil.copytree(CONFIG_ROOT, root)
    path = root / 'deployments' / 'a3sys_c_a1.yaml'
    path.write_text(path.read_text().replace('allow_fault_injection: false', 'allow_fault_injection: true'))
    from a3sys.core.config import write_manifest
    write_manifest(str(root), '3.0.0')
    with pytest.raises(ConfigurationError, match='CO-12'):
        load_configuration('deployments/a3sys_c_a1.yaml', str(root))


def test_failover_only_where_a_secondary_computer_exists():
    from a3sys.core.catalogue import Catalogue
    from a3sys.core.selfmodel import ApplicationModel
    for name, present in (('a3sys_m', True), ('a3sys_s', True), ('a3sys_c_hil', False), ('a3sys_c_a1', False)):
        cfg = load_configuration(f'deployments/{name}.yaml', CONFIG_ROOT)
        model = ApplicationModel.load(cfg.application_model_path, cfg.deployment)
        cat = Catalogue.load(cfg.catalogue_path, model)
        assert ('fms_failover' in cat) == present, name
        assert 'power_cycle_primary' in cat


def test_manifest_covers_every_configuration_item():
    with open(os.path.join(CONFIG_ROOT, 'release_manifest.json')) as handle:
        manifest = json.load(handle)
    for sub in ('deployments', 'models'):
        for name in os.listdir(os.path.join(CONFIG_ROOT, sub)):
            assert f'{sub}/{name}' in manifest['files']


def test_tampered_a1_ceiling_refused(tmp_path):
    root = tmp_path / 'config'
    shutil.copytree(CONFIG_ROOT, root)
    path = root / 'deployments' / 'a3sys_c_a1.yaml'
    path.write_text(path.read_text().replace('ceiling: L2', 'ceiling: L5'))
    with pytest.raises(ConfigurationError):
        load_configuration('deployments/a3sys_c_a1.yaml', str(root))


def test_a1_model_declares_its_phase_synonyms():
    cfg = a1_config()
    model = ApplicationModel.load(cfg.application_model_path, cfg.deployment)
    assert model.phase_roles == {'GROUND': 'IDLE', 'LANDED': 'COMPLETED'}
    assert model.default_objective() == 'reach_destination'


def test_fcs_sensor_fallback_only_in_m_and_sil():
    for name, present in (('a3sys_m', True), ('a3sys_s', True), ('a3sys_c_hil', False), ('a3sys_c_a1', False)):
        cfg = a1_config(name)
        model = ApplicationModel.load(cfg.application_model_path, cfg.deployment)
        designs = model.functions['height_above_surface_estimation']['designs']
        assert ('height_from_fcs_sensors' in designs) is present, name


@needs_reasoner
@pytest.mark.parametrize('reasoner', ['pellet', 'hermit'])
def test_released_a1_model_consistent(reasoner, tmp_path):
    cfg = a1_config()
    model = ApplicationModel.load(cfg.application_model_path, cfg.deployment)
    ok, message = check_consistency(model, Catalogue.load(cfg.catalogue_path, model), reasoner,
                                    save_to=str(tmp_path / 'a1.owl'))
    assert ok and 'consistent' in message


# ------------------------------------------------------------------------- application
def test_core_loads_the_a1_application(a1_core):
    core = a1_core()
    assert isinstance(core.application, AirShipApplication)
    assert core.application.key_metrics() == ('energy_margin_wh', 'state_of_charge')


def test_command_path_disconnected_on_a1(a1_core):
    core = a1_core('a3sys_c_a1')
    assert not core.objective.command_path_connected
    assert core.config.ceiling == Level.L2
    assert not core.inject_fault('stale_bus')[0]       # no fault injection outside A3Sys-M


@pytest.mark.parametrize('level,expected', [(1, 'WOULD_HAVE'), (2, 'ADVISED'), (3, 'EXECUTE_SHADOW'),
                                            (4, 'PENDING_CONFIRMATION'), (5, 'EXECUTE_ACTIVE')])
def test_height_estimator_outcome_per_level(level, expected):
    cfg = a1_config()
    model = ApplicationModel.load(cfg.application_model_path, cfg.deployment)
    cat = Catalogue.load(cfg.catalogue_path, model)
    outcome, _, _ = cat['switch_height_estimator'].classify(Level(level), False, True)
    assert expected in outcome.upper()


def test_pre_approval_of_a1_adaptations(a1_core):
    core = a1_core()
    core.request_level(4, SOURCE_CONSOLE, True)
    assert core.pre_approve(['power_cycle_altimeter', 'reduce_cruise_speed']) == ['power_cycle_altimeter']


def test_fcs_telemetry_observation_link_loss_timer(a1_core, clock):
    core = a1_core()
    app, obs = core.application, core.selfmodel.observations
    app.fcs_telemetry('AUTO', True, 80.0, 50.0, 0.9, '', clock.t)
    assert obs.metrics['rtt_ms'] == 50.0 and obs.metrics['time_without_link_s'] == 0.0
    assert obs.components['radio_link']['ok'] and obs.components['fcs']['ok']
    clock.t = 3.0
    app.fcs_telemetry('AUTO', False, 0.0, 0.0, 0.9, '', clock.t)
    clock.t = 15.0
    app.fcs_telemetry('AUTO', False, 0.0, 0.0, 0.9, '', clock.t)
    assert obs.metrics['time_without_link_s'] == 12.0 and obs.metrics['rssi_percent'] == 0.0
    assert obs.app['fcs']['rc_connected'] is False


def test_power_monitor_observation_unpowers_components(a1_core, clock):
    core = a1_core()
    core.selfmodel.observers.component_seen('laser_altimeter', True, clock.t)
    core.application.power_monitor(['aig_node_altimeter'], [False], [True], 0.8, 6000.0, clock.t)
    assert core.selfmodel.component_status('laser_altimeter', clock.t) == 'UNAVAILABLE'
    assert core.selfmodel.observations.metrics['battery_capacity_wh'] == 6000.0
    assert core.selfmodel.observations.app['power']['nodes'] == {'aig_node_altimeter': False}


def test_craft_state_merges_with_generic_mission(a1_core):
    core = a1_core()
    core.selfmodel.observers.mission({'objective': 'reach_destination', 'phase': 'CRUISE'})
    core.application.craft_state({'distance_to_destination_m': 1000.0, 'mass_kg': 120.0})
    core.selfmodel.observers.mission({'objective': 'reach_destination', 'phase': 'LANDING'})
    mission = core.selfmodel.observations.mission
    assert mission['phase'] == 'LANDING' and mission['mass_kg'] == 120.0


def test_readiness_power_and_trajectory_services(a1_core):
    core = a1_core()
    report = core.readiness()
    assert report['deployment'] == 'DEPLOY_M' and 'energy_margin_wh' in report
    est = core.application.estimate_power('CRUISE', 30.0, 15.0, 5.0)
    assert est.power_w > 0 and est.energy_wh > 0
    with pytest.raises(ValueError):
        core.application.estimate_power('HOVER', 30.0, 15.0, 5.0)
    valid, binding, reasons, level = core.validate_trajectory([0.0, 100.0, 200.0], [0.0, 0.0, 0.0], 10.0)
    assert isinstance(valid, bool) and binding != 'not_provided' and level == int(Level.L1)
