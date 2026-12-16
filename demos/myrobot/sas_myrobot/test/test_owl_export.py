# ASLab-UPM - SAS v3 - MyRobot ontology exported by tools/selfmodel2owl.py (BSD-3-Clause)
"""The exported file holds the same axioms as the ontology SAS checks at start-up, plus
annotations only, and two exports hold the same triples."""
import os
import re
import sys
from collections import Counter

import pytest

from sas.core.owl import owlready_available

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_ROOT = os.path.join(os.path.dirname(HERE), 'config')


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


TOOL = _find_up(os.path.join('sas_model_tools', 'sas_model_tools', 'selfmodel2owl.py'))

pytestmark = [pytest.mark.skipif(TOOL is None, reason='sas_model_tools/sas_model_tools/selfmodel2owl.py not found'),
              pytest.mark.skipif(not owlready_available(), reason='owlready2 not installed')]
if TOOL:
    sys.path.insert(0, os.path.dirname(TOOL))

ANNOTATIONS = ('http://www.w3.org/2000/01/rdf-schema#label', 'http://www.w3.org/2000/01/rdf-schema#comment',
               'http://www.w3.org/2002/07/owl#versionInfo')


def _triples(path, logical_only=False):
    """N-Triples lines as a multiset, blank-node ids masked (they differ between worlds)."""
    with open(path, encoding='utf-8') as handle:
        lines = [re.sub(r'_:\S+', '_:b', line.strip()) for line in handle if line.strip()]
    if logical_only:
        lines = [line for line in lines if not any(f'<{a}>' in line for a in ANNOTATIONS)]
    return Counter(lines)


def test_export_has_the_start_up_axioms_and_annotations(tmp_path):
    import owlready2 as owl
    import selfmodel2owl
    from sas.core.catalogue import Catalogue
    from sas.core.config import load_configuration
    from sas.core.owl import build_ontology
    from sas.core.selfmodel import ApplicationModel

    out = str(tmp_path / 'myrobot_m.owl')
    assert selfmodel2owl.main(['--config-root', CONFIG_ROOT, '--deployment', 'myrobot_m', '-o', out]) == 0

    exported = owl.World()
    onto = exported.get_ontology('file://' + out).load()
    assert onto.use_camera_scan.adaptsFunction == [onto.navigation]
    assert onto.use_camera_scan.label == ['use_camera_scan']
    assert 'pointcloud_to_laserscan' in onto.use_camera_scan.comment[0]
    assert onto.pose_covariance.comment == ['pose uncertainty <= 0.5 m']
    assert any('myrobot_m' in c for c in onto.metadata.comment)

    cfg = load_configuration('deployments/myrobot_m.yaml', CONFIG_ROOT)
    model = ApplicationModel.load(cfg.application_model_path, cfg.deployment)
    reference = build_ontology(model, Catalogue.load(cfg.catalogue_path, model), owl.World())
    reference.save(file=str(tmp_path / 'reference.nt'), format='ntriples')
    onto.save(file=str(tmp_path / 'exported.nt'), format='ntriples')
    assert _triples(tmp_path / 'exported.nt', True) == _triples(tmp_path / 'reference.nt', True)


def test_export_is_reproducible(tmp_path):
    import selfmodel2owl
    files = []
    for name in ('a.owl', 'b.owl'):
        files.append(tmp_path / name)
        assert selfmodel2owl.main(['--config-root', CONFIG_ROOT, '--deployment', 'myrobot_soi',
                                   '--format', 'ntriples', '-o', str(files[-1])]) == 0
    assert _triples(files[0]) == _triples(files[1])


def test_unknown_deployment_is_an_error(tmp_path, capsys):
    import selfmodel2owl
    assert selfmodel2owl.main(['--config-root', CONFIG_ROOT, '--deployment', 'nope',
                               '-o', str(tmp_path / 'x.owl')]) == 1
    assert 'deployment configuration missing' in capsys.readouterr().err
