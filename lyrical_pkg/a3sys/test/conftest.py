# ASLab-UPM - A3Sys v3 - test fixtures (BSD-3-Clause)
import pytest

from a3sys_testutil import Clock, config


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def make_core(clock):
    from a3sys.core.core import A3SysCore

    def _make(name='demo_m', transports=None, **overrides):
        core = A3SysCore(config(name, **overrides), clock, transports=transports)
        ok, message = core.start()
        assert ok, message
        return core
    return _make
