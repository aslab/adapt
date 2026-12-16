# ASLab-UPM - A3Sys v3 - self-model generated from the SysML engineering model (SA-02) (BSD-3-Clause)
import os
import sys

import pytest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_up(relative):
    folder = HERE
    while True:
        candidate = os.path.join(folder, relative)
        if os.path.exists(candidate):
            return candidate
        parent = os.path.dirname(folder)
        if parent == folder:
            return None
        folder = parent


TOOL = _find_up(os.path.join('tools', 'sysml2yaml.py'))
MODEL = _find_up(os.path.join('model', 'airship', 'A3SysAirShip.sysml'))
CONFIG_MODELS = os.path.join(os.path.dirname(HERE), 'config', 'models')

pytestmark = pytest.mark.skipif(TOOL is None, reason='lyrical_pkg/tools/sysml2yaml.py not found')
if TOOL:
    sys.path.insert(0, os.path.dirname(TOOL))
    import sysml2yaml  # noqa: E402

needs_model = pytest.mark.skipif(MODEL is None, reason='SysML model not in this tree (e.g. container)')


@needs_model
def test_committed_configuration_items_match_the_sysml_model():
    """The YAML loaded at run time is exactly what the SysML A1ApplicationModel generates."""
    for name, (data, _) in sysml2yaml.generate(MODEL).items():
        with open(os.path.join(CONFIG_MODELS, name), encoding='utf-8') as f:
            committed = yaml.safe_load(f)
        assert committed == data, f'{name} differs from the SysML model: run lyrical_pkg/tools/sysml2yaml.py'


@needs_model
def test_generated_files_are_marked_generated():
    for name in sysml2yaml.generate(MODEL):
        with open(os.path.join(CONFIG_MODELS, name), encoding='utf-8') as f:
            assert 'GENERATED - DO NOT EDIT' in f.read(1000)



@needs_model
def test_committed_sysml_is_in_canonical_layout():
    """Keeps yaml2sysml --apply usable; hand-written text belongs in comments of the metamodel."""
    import yaml2sysml
    assert yaml2sysml.main(['--model', MODEL, '--check-canonical']) == 0

MINIMAL = '''
package P {
    item def M {
        attribute modelName : String = "m";
        attribute modelVersion : String = "1";
        item safety : Value { attribute :>> weight = 1.0; }
        item op : Stakeholder { ref item :>> isInterestedIn = safety; }
        item sensor : Component;
        item f : Function { ref item :>> designs = d; ref item :>> defaultDesign = d; }
        item d : FunctionDesign { ref item :>> solves = f; ref item :>> requiresComponents = sensor; attribute :>> expectedPerformance = 1.0; }
        item go : Objective { ref item :>> isEnabledBy = f; ref item :>> isAlignedWith = safety; }
        item parameters { attribute t : Real = 2.0; }
        item cat : Catalogue {
            attribute :>> releaseTag = "1";
            item a : Adaptation {
                attribute :>> adaptationId = "a";
                attribute :>> kind = AdaptationKind::SUBSTITUTE_FUNCTION_DESIGN;
                attribute :>> target = AdaptationTargetKind::STACK;
                attribute :>> requiredLevel = AuthorityLevel::%s;
                ref item :>> onFunctionStatus = f;
            }
        }
        %s
    }
}
'''


def _write(tmp_path, level='L3', extra=''):
    path = tmp_path / 'm.sysml'
    path.write_text(MINIMAL % (level, extra))
    return str(path)


def test_minimal_model(tmp_path):
    files = sysml2yaml.generate(_write(tmp_path), 'M')
    app, cat = files['m.yaml'][0], files['cat.yaml'][0]
    assert app['functions']['f'] == {'default': 'd', 'designs': {'d': {'requires': ['sensor'], 'quality': 1.0}}}
    assert app['parameters'] == {'t': 2.0}
    assert cat['adaptations']['a']['trigger'] == {'function_status': ['f']}


def test_unsupported_construct_is_rejected(tmp_path):
    with pytest.raises(sysml2yaml.SysmlSubsetError, match='unsupported construct'):
        sysml2yaml.generate(_write(tmp_path, extra='part p : Thing;'), 'M')


def test_level_inconsistent_with_target_is_rejected(tmp_path):
    with pytest.raises(sysml2yaml.SysmlSubsetError, match='needs requiredLevel L3'):
        sysml2yaml.generate(_write(tmp_path, level='L4'), 'M')


def test_unknown_reference_is_rejected(tmp_path):
    with pytest.raises(sysml2yaml.SysmlSubsetError, match='nowhere is not a Function'):
        sysml2yaml.generate(_write(tmp_path, extra='item go2 : Objective { ref item :>> isEnabledBy = nowhere; '
                                                   'ref item :>> isAlignedWith = safety; }'), 'M')


SEA_PHASES = 'enum def SeaPhaseKind :> MissionPhaseKind { doc /* Phases of a vessel. */ MOORED; TRANSIT; }\n'
PHASED_OBJECTIVE = ('item go2 : Objective { ref item :>> isEnabledBy = f; ref item :>> isAlignedWith = safety; '
                    'attribute :>> phases = %s; }')


def _write_phased(tmp_path, phases, enum=SEA_PHASES):
    path = tmp_path / 'm.sysml'
    path.write_text((MINIMAL % ('L3', PHASED_OBJECTIVE % phases)).replace('package P {\n', 'package P {\n' + enum, 1))
    return str(path)


def test_phases_use_the_application_phase_enumeration(tmp_path):
    """MissionPhaseKind is generic; each application package specialises it with its own phases."""
    root = sysml2yaml.parse_application_model(_write_phased(tmp_path, '(SeaPhaseKind::TRANSIT, SeaPhaseKind::MOORED)'), 'M')
    assert root.phase_enum.name == 'SeaPhaseKind' and root.phase_enum.literals == ['MOORED', 'TRANSIT']
    app = sysml2yaml.Generator(root).application_model()
    assert app['objectives']['go2']['phases'] == ['TRANSIT', 'MOORED']


def test_phase_not_in_the_enumeration_is_rejected(tmp_path):
    with pytest.raises(sysml2yaml.SysmlSubsetError, match='SeaPhaseKind has no literal DOCKING'):
        sysml2yaml.generate(_write_phased(tmp_path, 'SeaPhaseKind::DOCKING'), 'M')


def test_phase_of_another_enumeration_is_rejected(tmp_path):
    with pytest.raises(sysml2yaml.SysmlSubsetError, match='expected a SeaPhaseKind literal'):
        sysml2yaml.generate(_write_phased(tmp_path, 'FlightPhaseKind::CRUISE'), 'M')


def test_phases_without_an_enumeration_are_rejected(tmp_path):
    with pytest.raises(sysml2yaml.SysmlSubsetError, match='enum def NAME :> MissionPhaseKind'):
        sysml2yaml.generate(_write_phased(tmp_path, 'SeaPhaseKind::MOORED', enum=''), 'M')


def _write_roles(tmp_path, roles):
    path = tmp_path / 'm.sysml'
    extra = 'item phaseRoles { ' + ' '.join(f'attribute {p} : PhaseRoleKind = PhaseRoleKind::{r};'
                                            for p, r in roles.items()) + ' }'
    path.write_text((MINIMAL % ('L3', extra)).replace('package P {\n', 'package P {\n' + SEA_PHASES, 1))
    return str(path)


def test_phase_roles_are_the_application_synonyms(tmp_path):
    app = sysml2yaml.generate(_write_roles(tmp_path, {'MOORED': 'IDLE'}), 'M')['m.yaml'][0]
    assert app['phase_roles'] == {'MOORED': 'IDLE'}


def test_phase_role_of_an_undeclared_phase_is_rejected(tmp_path):
    with pytest.raises(sysml2yaml.SysmlSubsetError, match='GROUND is not a literal of SeaPhaseKind'):
        sysml2yaml.generate(_write_roles(tmp_path, {'GROUND': 'IDLE'}), 'M')
