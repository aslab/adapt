# ASLab-UPM - SAS v3 - YAML -> SysML recommendation tool (BSD-3-Clause)
"""yaml2sysml.py proposes SysML changes from edited YAML and never silently rewrites the model.

These tests need only the committed YAML, so they also run in the container (no model/ there).
"""
import io
import os
import sys

import pytest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_up(relative):
    folder = HERE
    while True:
        if os.path.exists(os.path.join(folder, relative)):
            return os.path.join(folder, relative)
        parent = os.path.dirname(folder)
        if parent == folder:
            return None
        folder = parent


TOOL = _find_up(os.path.join('sas_model_tools', 'sas_model_tools', 'yaml2sysml.py'))
CONFIG_MODELS = os.path.join(os.path.dirname(HERE), 'config', 'models')
APP = os.path.join(CONFIG_MODELS, 'my_robot_application_model.yaml')
CAT = os.path.join(CONFIG_MODELS, 'my_robot_catalogue.yaml')

pytestmark = pytest.mark.skipif(TOOL is None, reason='sas_model_tools/sas_model_tools/yaml2sysml.py not found')
if TOOL:
    sys.path.insert(0, os.path.dirname(TOOL))
    import sysml2yaml  # noqa: E402
    import yaml2sysml  # noqa: E402


def _load(path):
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)


@pytest.fixture
def sysml(tmp_path):
    """A canonical SysML application model rendered from the committed YAML with --new."""
    path = tmp_path / 'App.sysml'
    assert yaml2sysml.main(['--new', '--output', str(path), '--app', APP, '--catalogue', CAT]) == 0
    return path


def _edited_yaml(tmp_path, threshold):
    app = _load(APP)
    app['requirements']['pose_covariance']['threshold'] = threshold
    path = tmp_path / 'app.yaml'
    path.write_text(yaml.safe_dump(app, sort_keys=False), encoding='utf-8')
    return path


def test_render_round_trips_through_the_generator(sysml):
    gen = sysml2yaml.Generator(sysml2yaml.parse_application_model(str(sysml), 'MyRobotApplicationModel'))
    assert gen.application_model() == _load(APP)
    assert gen.catalogue() == _load(CAT)


def test_new_never_overwrites(sysml):
    before = sysml.read_text(encoding='utf-8')
    assert yaml2sysml.main(['--new', '--output', str(sysml), '--app', APP, '--catalogue', CAT]) == 2
    assert sysml.read_text(encoding='utf-8') == before


def test_no_difference_means_nothing_to_recommend(sysml):
    assert yaml2sysml.main(['--model', str(sysml), '--app', APP, '--catalogue', CAT]) == 0
    assert yaml2sysml.main(['--model', str(sysml), '--check-canonical']) == 0


def test_changed_threshold_is_reported_with_the_element_to_replace(sysml, tmp_path):
    out = io.StringIO()
    differs, proposed, canonical = yaml2sysml.recommend(
        str(sysml), 'MyRobotApplicationModel', 'SASMyRobot',
        _load(_edited_yaml(tmp_path, 0.7)), _load(CAT), out=out)
    report = out.getvalue()
    assert differs and canonical
    assert 'requirements.pose_covariance' in report and '0.7' in report
    assert 'CHANGED requirements.pose_covariance (line ' in report
    assert 'threshold = 0.7' in proposed


def test_default_mode_does_not_touch_the_model(sysml, tmp_path):
    before = sysml.read_text(encoding='utf-8')
    proposal = tmp_path / 'proposal.sysml'
    rc = yaml2sysml.main(['--model', str(sysml), '--app', str(_edited_yaml(tmp_path, 0.7)),
                          '--catalogue', CAT, '--proposal', str(proposal)])
    assert rc == 1
    assert sysml.read_text(encoding='utf-8') == before
    assert 'threshold = 0.7' in proposal.read_text(encoding='utf-8')


def test_apply_on_a_canonical_file_writes_and_verifies(sysml, tmp_path):
    edited = _edited_yaml(tmp_path, 0.7)
    assert yaml2sysml.main(['--model', str(sysml), '--app', str(edited), '--catalogue', CAT, '--apply']) == 0
    gen = sysml2yaml.Generator(sysml2yaml.parse_application_model(str(sysml), 'MyRobotApplicationModel'))
    assert gen.application_model()['requirements']['pose_covariance']['threshold'] == 0.7


def test_apply_is_refused_when_hand_written_text_would_be_lost(sysml, tmp_path):
    original = sysml.read_text(encoding='utf-8')
    text = original.replace('attribute modelName', '// engineer note\n        attribute modelName', 1)
    assert text != original
    sysml.write_text(text, encoding='utf-8')
    assert yaml2sysml.main(['--model', str(sysml), '--check-canonical']) == 1
    rc = yaml2sysml.main(['--model', str(sysml), '--app', str(_edited_yaml(tmp_path, 0.7)),
                          '--catalogue', CAT, '--apply'])
    assert rc == 2
    assert sysml.read_text(encoding='utf-8') == text


def test_new_phase_is_recommended_in_the_phase_enumeration(sysml, tmp_path):
    """A phase used in YAML but missing from the enumeration is added to it, never silently."""
    app = _load(APP)
    app['requirements']['pose_covariance']['phases'] = ['NAVIGATING', 'DOCKING']
    out = io.StringIO()
    differs, proposed, _ = yaml2sysml.recommend(str(sysml), 'MyRobotApplicationModel', 'SASMyRobot',
                                                app, _load(CAT), out=out)
    assert differs
    assert 'CHANGED phase enumeration RobotPhaseKind' in out.getvalue() and 'add DOCKING' in out.getvalue()
    path = tmp_path / 'proposed.sysml'
    path.write_text(proposed, encoding='utf-8')
    gen = sysml2yaml.Generator(sysml2yaml.parse_application_model(str(path), 'MyRobotApplicationModel'))
    assert gen.application_model() == app


def test_new_takes_the_phase_enumeration_name_and_literals(tmp_path):
    out = tmp_path / 'X.sysml'
    assert yaml2sysml.main(['--new', '--output', str(out), '--app', APP, '--catalogue', CAT,
                            '--package', 'XApp', '--definition', 'XModel',
                            '--phase-enum', 'XPhaseKind', '--phases', 'PARKED,NAVIGATING']) == 0
    root = sysml2yaml.parse_application_model(str(out), 'XModel')
    assert root.phase_enum.name == 'XPhaseKind'
    assert root.phase_enum.literals[:2] == ['PARKED', 'NAVIGATING'] and 'ARRIVED' in root.phase_enum.literals


def test_changed_phase_role_is_recommended(sysml):
    app = _load(APP)
    app['phase_roles']['ARRIVED'] = 'IDLE'
    out = io.StringIO()
    differs, proposed, _ = yaml2sysml.recommend(str(sysml), 'MyRobotApplicationModel', 'SASMyRobot',
                                                app, _load(CAT), out=out)
    assert differs and 'CHANGED phase_roles.phase_roles' in out.getvalue()
    assert 'attribute ARRIVED : PhaseRoleKind = PhaseRoleKind::IDLE;' in proposed


def test_empty_reference_lists_round_trip(tmp_path):
    """A fallback objective with no functions (functions: []) renders without an empty list."""
    app, cat = _load(APP), _load(CAT)
    app['objectives']['safe_waypoint']['functions'] = []
    app_path, out = tmp_path / 'app.yaml', tmp_path / 'E.sysml'
    app_path.write_text(yaml.safe_dump(app, sort_keys=False), encoding='utf-8')
    assert yaml2sysml.main(['--new', '--output', str(out), '--app', str(app_path), '--catalogue', CAT]) == 0
    gen = sysml2yaml.Generator(sysml2yaml.parse_application_model(str(out), 'MyRobotApplicationModel'))
    assert gen.application_model()['objectives']['safe_waypoint']['functions'] == []
