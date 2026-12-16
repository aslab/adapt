# ASLab-UPM - SAS v3 - test fixtures (BSD-3-Clause)
import pytest

from sas_testutil import Clock, config


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def make_core(clock):
    from sas.core.core import SASCore

    def _make(name='demo_m', transports=None, **overrides):
        core = SASCore(config(name, **overrides), clock, transports=transports)
        ok, message = core.start()
        assert ok, message
        return core
    return _make
