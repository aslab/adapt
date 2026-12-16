# ASLab-UPM - A3Sys v3 - OWL self-model with a Java DL reasoner (SA-03, CO-09)
import dataclasses
import shutil

import pytest

from a3sys.core.catalogue import Catalogue
from a3sys.core.owl import check_consistency, owlready_available
from a3sys.core.selfmodel import ApplicationModel, ModelError

from a3sys_testutil import config

needs_reasoner = pytest.mark.skipif(not owlready_available() or shutil.which('java') is None,
                                    reason='owlready2 or Java not installed')


def _load():
    cfg = config('demo_m')
    model = ApplicationModel.load(cfg.application_model_path, cfg.deployment)
    return model, Catalogue.load(cfg.catalogue_path, model)


@needs_reasoner
@pytest.mark.parametrize('reasoner', ['pellet', 'hermit'])
def test_released_model_consistent(reasoner, tmp_path):
    model, cat = _load()
    ok, message = check_consistency(model, cat, reasoner, save_to=str(tmp_path / 'a3sys.owl'))
    assert ok and 'consistent' in message


@needs_reasoner
def test_switching_flight_critical_component_is_inconsistent():
    model, cat = _load()
    # bypass the catalogue loader check (S11): the reasoner must catch it on its own
    cat.adaptations['power_cycle_sensor_a'] = dataclasses.replace(cat['power_cycle_sensor_a'],
                                                                  component='actuator')
    with pytest.raises(ModelError, match='inconsistent'):
        check_consistency(model, cat, 'pellet')


def test_python_reasoner_skips():
    model, cat = _load()
    ok, message = check_consistency(model, cat, 'python')
    assert ok and 'not requested' in message


# --- a requested OWL check that cannot run must not let A3Sys start unchecked (P-4, SA-03) ---

import a3sys.core.owl as owl_module  # noqa: E402
from a3sys.core.core import A3SysCore  # noqa: E402

from a3sys_testutil import Clock  # noqa: E402

needs_owlready = pytest.mark.skipif(not owlready_available(), reason='owlready2 not installed')


@pytest.mark.parametrize('reasoner', ['pellet', 'hermit'])
def test_requested_check_without_owlready_is_refused(reasoner, monkeypatch):
    model, cat = _load()
    monkeypatch.setattr(owl_module, 'owlready_available', lambda: False)
    with pytest.raises(ModelError, match='owlready2 not installed'):
        check_consistency(model, cat, reasoner)


def test_requested_check_without_java_is_refused(monkeypatch):
    model, cat = _load()
    monkeypatch.setattr(owl_module, 'owlready_available', lambda: True)
    monkeypatch.setattr(owl_module, 'java_available', lambda: False)
    with pytest.raises(ModelError, match='Java runtime not found'):
        check_consistency(model, cat, 'pellet')


@needs_owlready
def test_reasoner_that_fails_to_run_is_refused(monkeypatch):
    import owlready2

    def broken(*args, **kwargs):
        raise FileNotFoundError('java')
    model, cat = _load()
    monkeypatch.setattr(owl_module, 'java_available', lambda: True)
    monkeypatch.setattr(owlready2, 'sync_reasoner_pellet', broken)
    with pytest.raises(ModelError, match='reasoner failed to run'):
        check_consistency(model, cat, 'pellet')


def test_unknown_reasoner_is_refused():
    model, cat = _load()
    with pytest.raises(ModelError, match='unknown reasoner'):
        check_consistency(model, cat, 'pelet')


def test_check_that_cannot_run_is_skipped_when_not_required(monkeypatch):
    model, cat = _load()
    monkeypatch.setattr(owl_module, 'owlready_available', lambda: False)
    ok, message = check_consistency(model, cat, 'pellet', required=False)
    assert ok and 'skipped' in message


def test_core_enters_fault_when_requested_check_cannot_run(monkeypatch):
    monkeypatch.setattr(owl_module, 'owlready_available', lambda: False)
    core = A3SysCore(config('demo_m', reasoner='pellet'), Clock())
    ok, message = core.start()
    assert not ok and 'cannot run' in message
    assert core.authority.fault


def test_replay_starts_when_check_cannot_run(monkeypatch):
    monkeypatch.setattr(owl_module, 'owlready_available', lambda: False)
    core = A3SysCore(config('demo_m', reasoner='pellet'), Clock(), replay=True)
    ok, message = core.start()
    assert ok and 'skipped' in message
    assert not core.authority.fault
