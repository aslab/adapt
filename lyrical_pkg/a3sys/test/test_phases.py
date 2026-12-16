# ASLab-UPM - A3Sys v3 - generic phase roles and application synonyms (BSD-3-Clause)
import os

import pytest

from a3sys.core.phases import COMPLETED, IDLE, OPERATING, at_rest, phase_matches, phase_role
from a3sys.core.selfmodel import ApplicationModel, ModelError

DEMO = {'PARKED': IDLE, 'ARRIVED': COMPLETED}
CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'config')


@pytest.mark.parametrize('phase, role', [
    ('PARKED', IDLE), ('ARRIVED', COMPLETED), ('MOVING', OPERATING), ('DOCKING', OPERATING),
    ('IDLE', IDLE), ('OPERATING', OPERATING), ('COMPLETED', COMPLETED), ('UNKNOWN', None), ('', None)])
def test_phase_role_with_application_synonyms(phase, role):
    assert phase_role(phase, DEMO) == role


def test_at_rest_is_idle_completed_or_unreported():
    assert at_rest('PARKED', DEMO) and at_rest('ARRIVED', DEMO) and at_rest('UNKNOWN', DEMO)
    assert not at_rest('MOVING', DEMO) and not at_rest('PARKED', {})


def test_phases_of_an_objective_may_name_roles_or_application_phases():
    assert phase_matches('ARRIVED', ['COMPLETED'], DEMO)
    assert phase_matches('MOVING', ['MOVING'], DEMO)
    assert not phase_matches('PARKED', ['OPERATING'], DEMO)


def test_model_declares_its_synonyms():
    model = ApplicationModel.load(os.path.join(CONFIG, 'models', 'demo_application_model.yaml'), 'DEPLOY_M')
    assert model.phase_roles == DEMO


@pytest.mark.parametrize('roles, message', [
    ({'PARKED': 'RESTING'}, 'not one of IDLE, OPERATING, COMPLETED'),
    ({'IDLE': 'COMPLETED'}, 'is a generic name'),
])
def test_invalid_phase_roles_are_rejected(tmp_path, roles, message):
    import yaml
    path = tmp_path / 'm.yaml'
    path.write_text(yaml.safe_dump({'model': 'm', 'version': '1', 'phase_roles': roles}))
    with pytest.raises(ModelError, match=message):
        ApplicationModel.load(str(path), 'DEPLOY_M')
