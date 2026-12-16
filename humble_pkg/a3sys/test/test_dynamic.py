# ASLab-UPM - A3Sys v3 - adaptation modes, labels, dynamic assemblies, hosts (VV-11, VV-12; BSD-3-Clause)
"""Generic tests of OpsCon v3.0 on the neutral demo system: Table 10 (LabelAdmissible), the
adaptation-mode machine (P-11, AU-13), the label check at the effect points (AU-14), the
built-in generator and HardConstraintsSatisfied (P-3, AD-13, AD-16), verdict handling (AD-15),
node hosting (SA-12, C-22) and the configuration rules of Table 9 (CO-12)."""
import shutil

import pytest

from a3sys.core.authority import SOURCE_CONSOLE, SOURCE_GCS
from a3sys.core.catalogue import Catalogue, CatalogueError
from a3sys.core.config import ConfigurationError, load_configuration, write_manifest
from a3sys.core.dynamic import (DynamicAssembly, GenerationRequest, SelfModelConfigurationGenerator,
                                VerificationEvidence, bounded, check_hard_constraints, only_below_level)
from a3sys.core.effects import EffectRefused
from a3sys.core.levels import DYNAMIC, NOT_VERIFIED, STATIC, VERIFIED, Level, label_admissible
from a3sys.core.selfmodel import AVAILABLE, UNAVAILABLE, ApplicationModel, SelfModel, Situation

from a3sys_testutil import CONFIG_ROOT, config


# ----------------------------------------------------------------------------- Table 10
@pytest.mark.parametrize('level', range(6))
@pytest.mark.parametrize('deployment', ['DEPLOY_M', 'DEPLOY_SIL', 'DEPLOY_HIL', 'DEPLOY_SOI'])
def test_table10(level, deployment):
    assert label_admissible(VERIFIED, STATIC, level, deployment)
    assert label_admissible(VERIFIED, DYNAMIC, level, deployment)
    assert not label_admissible(NOT_VERIFIED, STATIC, level, deployment)
    expected = level != 5 or deployment in ('DEPLOY_M', 'DEPLOY_SIL')
    assert label_admissible(NOT_VERIFIED, DYNAMIC, level, deployment) == expected


def stack_assembly(**kw):
    base = dict(id='dyn0001_sensing', kind='SUBSTITUTE_FUNCTION_DESIGN', target='STACK',
                trigger={'function_status': ('sensing',)}, function='sensing', design='assembled',
                label=NOT_VERIFIED, design_requires=('sensor_b', 'computer'), quality=0.6)
    base.update(kw)
    return DynamicAssembly(**base)


@pytest.mark.parametrize('level,mode,deployment,outcome', [
    (1, DYNAMIC, 'DEPLOY_M', 'WOULD_HAVE'), (2, DYNAMIC, 'DEPLOY_M', 'ADVISED'),
    (3, DYNAMIC, 'DEPLOY_M', 'EXECUTE_SHADOW'), (4, DYNAMIC, 'DEPLOY_M', 'PENDING_CONFIRMATION'),
    (5, DYNAMIC, 'DEPLOY_M', 'EXECUTE_ACTIVE'), (5, DYNAMIC, 'DEPLOY_HIL', 'ADVISED'),
    (3, STATIC, 'DEPLOY_M', 'ADVISED'), (5, STATIC, 'DEPLOY_SIL', 'ADVISED')])
def test_classification_by_label(level, mode, deployment, outcome):
    # pre-approval requested: never honoured for NOT-VERIFIED (L4 stays pending)
    assert stack_assembly().classify(level, True, True, mode, deployment)[0] == outcome


# ------------------------------------------------------------------- mode machine (AU-13)
def test_mode_machine(make_core):
    core = make_core(max_mode=DYNAMIC)
    assert core.authority.mode == STATIC                               # initial mode
    assert not core.request_mode(DYNAMIC, SOURCE_GCS, True)[0]         # only from the console
    assert not core.request_mode(DYNAMIC, SOURCE_CONSOLE, False)[0]    # confirmed
    assert core.request_mode(DYNAMIC, SOURCE_CONSOLE, True)[0]
    assert core.authority.state().mode == DYNAMIC
    assert core.request_mode(STATIC, SOURCE_GCS, False)[0]            # STATIC by anyone
    assert core.request_mode(DYNAMIC, SOURCE_CONSOLE, True)[0]
    core.authority.enter_fault('test')
    assert core.authority.mode == STATIC                               # P-4, P-11
    assert not core.request_mode(DYNAMIC, SOURCE_CONSOLE, True)[0]


def test_dynamic_refused_above_highest_mode(make_core):
    core = make_core(max_mode=STATIC)
    ok, why = core.request_mode(DYNAMIC, SOURCE_CONSOLE, True)
    assert not ok and 'highest mode' in why


# --------------------------------------------------------- label check at the effect points
def _core_at(make_core, level, mode, deployment='DEPLOY_M'):
    calls = []
    t = {'reconfig': {'reconfigure_shadow': lambda *a: calls.append('shadow') or True,
                      'reconfigure_active': lambda *a: calls.append('active') or True,
                      'migrate_active': lambda *a: calls.append('migrate') or True}}
    core = make_core(transports=t, max_mode=DYNAMIC, deployment=deployment)
    if mode == DYNAMIC:
        assert core.request_mode(DYNAMIC, SOURCE_CONSOLE, True)[0]
    if level > 1:
        assert core.request_level(level, SOURCE_CONSOLE, True)[0]
    return core, calls


@pytest.mark.parametrize('level,mode,stack,confirmed,case,deployment,allowed', [
    (3, DYNAMIC, 'shadow', False, False, 'DEPLOY_M', True),
    (3, STATIC, 'shadow', False, False, 'DEPLOY_M', False),
    (4, DYNAMIC, 'active', True, True, 'DEPLOY_M', True),
    (4, DYNAMIC, 'active', True, False, 'DEPLOY_M', False),          # pre-approved: refused
    (5, DYNAMIC, 'active', False, False, 'DEPLOY_M', True),
    (5, DYNAMIC, 'active', False, False, 'DEPLOY_HIL', False),
])
def test_effect_point_label_check(make_core, level, mode, stack, confirmed, case, deployment, allowed):
    core, calls = _core_at(make_core, level, mode, deployment)
    act = lambda: core.reconfig.reconfigure(stack, 'sensing', 'assembled', {}, confirmed, 'D1',  # noqa: E731
                                            NOT_VERIFIED, case)
    if allowed:
        act()
        assert calls == [stack]
    else:
        with pytest.raises(EffectRefused, match='label'):
            act()
        assert core.authority.level == Level.L1                      # violation lowers to L1
        assert not calls


def test_verified_unaffected_by_mode(make_core):
    core, calls = _core_at(make_core, 5, STATIC)
    core.reconfig.reconfigure('active', 'sensing', 'from_sensor_b', {}, False, 'D1')
    core.reconfig.migrate('active', ['computer'], 'host', False, 'D2')
    assert calls == ['active', 'migrate']


# --------------------------------------------------------------- generator and constraints
def demo_model(deployment='DEPLOY_M'):
    cfg = config('demo_m')
    model = ApplicationModel.load(cfg.application_model_path, deployment)
    model.components['sensor_a']['realizes'] = ['sensing']
    model.components['sensor_b']['realizes'] = ['sensing']
    model.components['sensor_c'] = {'realizes': ['sensing']}
    model.components['actuator']['realizes'] = ['sensing']           # flight critical: never used
    return model


def situation(model, down=()):
    return Situation(components={c: (UNAVAILABLE if c in down else AVAILABLE) for c in model.components})


def request(model, sit, budget=1.0, n=5):
    return GenerationRequest('sensing', 'function_status:sensing', SelfModel(model), sit, n, budget, 10.0, 1)


def test_generator_capability_matching():
    model = demo_model()
    sit = situation(model, down=('sensor_a', 'sensor_b', 'mock_sensor'))
    out = SelfModelConfigurationGenerator().generate(request(model, sit))
    assert [a.design_requires for a in out] == [('sensor_c', 'computer')]      # duplicates merged
    a = out[0]
    assert a.label == NOT_VERIFIED and not a.pre_approvable and a.generated_by == 'SELF_MODEL_REASONING'
    assert a.quality == pytest.approx(0.8) and a.base_design == 'from_sensor_a'
    assert any('sensor_c realizes sensing' in why for why in a.inferred_from)
    assert a.params['assembly']['requires'] == ['sensor_c', 'computer']
    assert a.value_changes == {'mission_completion': 'DECREASED', 'safety': 'DECREASED'}


def test_generator_needs_a_realizing_component():
    model = demo_model()
    sit = situation(model, down=('sensor_a', 'sensor_b', 'sensor_c', 'mock_sensor'))
    assert SelfModelConfigurationGenerator().generate(request(model, sit)) == []


def test_hard_constraints():
    model = demo_model()
    sit = situation(model, down=('sensor_a',))
    good = stack_assembly()
    result = check_hard_constraints(good, 5, 5, model, sit, False, False)
    assert result.satisfied
    assert check_hard_constraints(good, 5, 5, model, sit, None, False).violations == ['human_authority_kept']
    assert check_hard_constraints(good, 5, 5, model, sit, False, None).violations == ['colreg_and_awareness_kept']
    bad = stack_assembly(design_requires=('actuator',))
    assert 'fcs_operable' in check_hard_constraints(bad, 5, 5, model, sit, False, False).violations
    missing = stack_assembly(design_requires=('sensor_a',))
    assert check_hard_constraints(missing, 5, 5, model, sit, False, False).violations == ['dependencies_complete']
    low = check_hard_constraints(good, 2, 5, model, sit, False, False)
    assert low.violations == ['within_level_and_ceiling'] and only_below_level(low, good, 2, 5)
    assert not only_below_level(check_hard_constraints(good, 2, 2, model, sit, False, False), good, 2, 2)


def test_verdict_time_out_is_inconclusive():
    ev = bounded(VerificationEvidence('MOCK', 'PASSED', duration_s=3.0), 1.0)
    assert ev.verdict == 'INCONCLUSIVE' and 'time-out' in ev.summary
    assert bounded(VerificationEvidence('MOCK', 'FAILED', duration_s=0.1), 1.0).verdict == 'FAILED'


# -------------------------------------------------------------------- catalogue (P-3, C-22)
def test_catalogue_holds_only_verified(tmp_path):
    model = demo_model()
    path = tmp_path / 'cat.yaml'
    path.write_text('catalogue: c\nrelease: x\nadaptations:\n  a:\n    kind: SUBSTITUTE_FUNCTION_DESIGN\n'
                    '    target: STACK\n    function: sensing\n    label: NOT_VERIFIED\n'
                    '    trigger: {function_status: [sensing]}\n')
    with pytest.raises(CatalogueError, match='only VERIFIED'):
        Catalogue.load(str(path), model)
    path.write_text('catalogue: c\nrelease: x\nadaptations:\n  m:\n    kind: MIGRATE_NODE\n    target: STACK\n'
                    '    trigger: {component_unavailable: [computer]}\n')
    with pytest.raises(CatalogueError, match='host and nodes'):
        Catalogue.load(str(path), model)


def test_migration_never_moves_flight_critical(tmp_path):
    model = demo_model()
    path = tmp_path / 'cat.yaml'
    path.write_text('catalogue: c\nrelease: x\nadaptations:\n  m:\n    kind: MIGRATE_NODE\n    target: STACK\n'
                    '    params: {host: computer, nodes: [actuator]}\n    trigger: {component_unavailable: [sensor_a]}\n')
    with pytest.raises(CatalogueError, match='cannot be migrated'):
        Catalogue.load(str(path), model)


def test_adaptation_for_absent_component_left_out(tmp_path):
    model = demo_model('DEPLOY_SOI')                 # mock_sensor exists only on DEPLOY_M
    assert 'mock_sensor' in model.excluded
    path = tmp_path / 'cat.yaml'
    path.write_text('catalogue: c\nrelease: x\nadaptations:\n  m:\n    kind: MIGRATE_NODE\n    target: STACK\n'
                    '    params: {host: mock_sensor, nodes: [computer]}\n    trigger: {component_unavailable: [sensor_a]}\n')
    assert 'm' not in Catalogue.load(str(path), model)
    assert 'm' in Catalogue.load(str(path), demo_model('DEPLOY_M'))


# ----------------------------------------------------------------------- hosts (SA-12)
def test_node_unavailable_with_its_host():
    model = demo_model()
    model.components['computer']['hosted_on'] = 'host_a'
    model.components['host_a'] = {}
    model.components['host_b'] = {}
    sm = SelfModel(model)
    ob = sm.observers
    for c in ('computer', 'host_a', 'host_b'):
        ob.component_seen(c, True, 0.0)
    assert sm.component_status('computer', 0.5) == AVAILABLE
    ob.host_status('host_a', False, [], 1.0)
    assert sm.component_status('computer', 1.0) == UNAVAILABLE           # its computer is lost
    ob.host_status('host_b', True, ['computer'], 1.0)                    # migrated (C-22)
    assert sm.host_of('computer') == 'host_b'
    assert sm.component_status('computer', 1.0) == AVAILABLE
    assert model.hosts() == ['host_a']


# ----------------------------------------------------------- deployment configuration (Table 9)
def _tampered(tmp_path, name, old, new):
    root = tmp_path / 'config'
    shutil.copytree(CONFIG_ROOT, root)
    path = root / 'deployments' / f'{name}.yaml'
    path.write_text(path.read_text().replace(old, new))
    write_manifest(str(root), 'test')
    return str(root)


def test_no_fault_injection_on_soi(tmp_path):
    root = _tampered(tmp_path, 'demo_soi', 'allow_fault_injection: false', 'allow_fault_injection: true')
    with pytest.raises(ConfigurationError, match='CO-12'):
        load_configuration('deployments/demo_soi.yaml', root)


def test_max_mode_and_generator_settings(tmp_path):
    root = _tampered(tmp_path, 'demo_m', 'raise_only_when_at_rest: false',
                     'raise_only_when_at_rest: false\nconfiguration_generator: '
                     '{method: SELF_MODEL_REASONING, max_candidates: 3}\nconfiguration_verifier: {method: NONE}')
    cfg = load_configuration('deployments/demo_m.yaml', root)
    assert cfg.max_mode == DYNAMIC and cfg.generator.max_candidates == 3 and cfg.verifier.method == 'NONE'
    root = _tampered(tmp_path / 'b', 'demo_m', 'max_mode: DYNAMIC', 'max_mode: SOMETIMES')
    with pytest.raises(ConfigurationError, match='adaptation mode'):
        load_configuration('deployments/demo_m.yaml', root)
    root = _tampered(tmp_path / 'c', 'demo_m', 'raise_only_when_at_rest: false',
                     'raise_only_when_at_rest: false\nconfiguration_verifier: {method: FORMAL_VERIFICATION}')
    with pytest.raises(ConfigurationError, match='plugin'):
        load_configuration('deployments/demo_m.yaml', root)


# --------------------------------------------------------- the DYNAMIC path in the core
def test_dynamic_cycle_on_demo(make_core, clock):
    calls = []
    core = make_core(max_mode=DYNAMIC, transports={
        'reconfig': {'reconfigure_active': lambda *a: calls.append(a) or True},
        'hardware': {'switch': lambda *a: True}})
    model = core.model
    for c in ('sensor_a', 'sensor_b'):
        model.components[c]['realizes'] = ['sensing']
    model.components['sensor_c'] = {'realizes': ['sensing']}
    core.application.hard_constraint_inputs = lambda *a: (False, False)
    assert core.request_mode(DYNAMIC, SOURCE_CONSOLE, True)[0]
    assert core.request_level(5, SOURCE_CONSOLE, True)[0]
    decisions = []
    for t in range(1, 10):                       # sensor_a, sensor_b, mock_sensor never seen
        clock.t = float(t)
        for c in ('computer', 'actuator', 'sensor_c'):
            core.selfmodel.observers.component_seen(c, True, clock.t)
        core.heartbeat()
        decisions += core.cycle().decisions
    ids = [d.adaptation_id for d in decisions]
    assert ids[0] == 'power_cycle_sensor_a'                       # VERIFIED first
    dyn = [d for d in decisions if d.label == NOT_VERIFIED]
    assert dyn and dyn[0].state == 'EXECUTED' and dyn[0].mode == DYNAMIC
    assert calls and calls[0][1] == 'from_sensor_a__sensor_c_for_sensor_a'
    assert core.selfmodel.configuration_labels()['sensing'] == NOT_VERIFIED
    assert core.metacontroller.runtime.to_dict()['assemblies'][0]['state'] == 'EXECUTED'
    clock.t = 11.0
    for c in ('computer', 'actuator', 'sensor_c'):
        core.selfmodel.observers.component_seen(c, True, clock.t)
    core.heartbeat()
    assert core.cycle().situation.functions['sensing'] == 'NOMINAL'   # the assembled design works
