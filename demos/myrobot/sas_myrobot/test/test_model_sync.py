# ASLab-UPM - SAS v3 - MyRobot self-model generated from the SysML model (SA-02) (BSD-3-Clause)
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


TOOL = _find_up(os.path.join('sas_model_tools', 'sas_model_tools', 'sysml2yaml.py'))
MODEL = _find_up(os.path.join('model', 'myrobot', 'SASMyRobot.sysml'))
DEFINITION = 'MyRobotApplicationModel'
CONFIG_MODELS = os.path.join(os.path.dirname(HERE), 'config', 'models')

pytestmark = [pytest.mark.skipif(TOOL is None, reason='sas_model_tools/sas_model_tools/sysml2yaml.py not found'),
              pytest.mark.skipif(MODEL is None, reason='SysML model not in this tree (e.g. container)')]
if TOOL:
    sys.path.insert(0, os.path.dirname(TOOL))


def test_committed_configuration_items_match_the_sysml_model():
    import sysml2yaml
    for name, (data, _) in sysml2yaml.generate(MODEL, DEFINITION).items():
        with open(os.path.join(CONFIG_MODELS, name), encoding='utf-8') as f:
            assert yaml.safe_load(f) == data, f'{name} differs from the SysML model: run sysml2yaml.py'


def test_committed_sysml_is_in_canonical_layout():
    import yaml2sysml
    assert yaml2sysml.main(['--model', MODEL, '--definition', DEFINITION, '--package', 'SASMyRobot',
                            '--check-canonical']) == 0
