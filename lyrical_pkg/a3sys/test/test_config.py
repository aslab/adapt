# ASLab-UPM - A3Sys v3 - configuration integrity (AU-02, P-6)
import json
import os
import shutil

import pytest

from a3sys.core.config import ConfigurationError, load_configuration
from a3sys.core.levels import Level

from a3sys_testutil import CONFIG_ROOT

EXPECTED = {'demo_m': ('DEPLOY_M', Level.L5, None), 'demo_hil': ('DEPLOY_HIL', Level.L5, Level.L2),
            'demo_soi': ('DEPLOY_SOI', Level.L2, Level.L1)}


@pytest.mark.parametrize('name', sorted(EXPECTED))
def test_released_configurations_load(name):
    cfg = load_configuration(f'deployments/{name}.yaml', CONFIG_ROOT)
    deployment, ceiling, loss = EXPECTED[name]
    assert (cfg.deployment, cfg.ceiling, cfg.console_loss_level) == (deployment, ceiling, loss)
    assert cfg.release == '1.0.0'


def test_tampered_configuration_refused(tmp_path):
    root = tmp_path / 'config'
    shutil.copytree(CONFIG_ROOT, root)
    path = root / 'deployments' / 'demo_soi.yaml'
    path.write_text(path.read_text().replace('ceiling: L2', 'ceiling: L5'))
    with pytest.raises(ConfigurationError):
        load_configuration('deployments/demo_soi.yaml', str(root))


def test_renamed_rest_rule_key_refused_not_ignored(tmp_path):
    """The old key raise_only_on_ground must stop the start-up: ignoring it would switch P-6 off."""
    from a3sys import release_tool
    root = tmp_path / 'config'
    shutil.copytree(CONFIG_ROOT, root)
    path = root / 'deployments' / 'demo_soi.yaml'
    path.write_text(path.read_text().replace('raise_only_when_at_rest:', 'raise_only_on_ground:'))
    # a fresh manifest, so that integrity is not the issue; the release tool already flags the file
    assert release_tool.main([str(root), '--write', '--release', '1.0.0']) == 1
    with pytest.raises(ConfigurationError, match='renamed raise_only_when_at_rest'):
        load_configuration('deployments/demo_soi.yaml', str(root))
    load_configuration('deployments/demo_m.yaml', str(root))     # the other deployments still load


def test_tampered_model_refused(tmp_path):
    root = tmp_path / 'config'
    shutil.copytree(CONFIG_ROOT, root)
    with open(root / 'models' / 'demo_catalogue.yaml', 'a') as handle:
        handle.write('\n# altered\n')
    with pytest.raises(ConfigurationError):
        load_configuration('deployments/demo_m.yaml', str(root))


def test_missing_manifest_refused(tmp_path):
    root = tmp_path / 'config'
    shutil.copytree(CONFIG_ROOT, root)
    os.remove(root / 'release_manifest.json')
    with pytest.raises(ConfigurationError):
        load_configuration('deployments/demo_m.yaml', str(root))


def test_manifest_covers_every_configuration_item():
    with open(os.path.join(CONFIG_ROOT, 'release_manifest.json')) as handle:
        manifest = json.load(handle)
    for sub in ('deployments', 'models'):
        for name in os.listdir(os.path.join(CONFIG_ROOT, sub)):
            assert f'{sub}/{name}' in manifest['files']
