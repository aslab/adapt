# ASLab-UPM - A3Sys v3 - tests of the A-1 application (BSD-3-Clause)
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)                                         # a3sys_airship
PKG_ROOT = os.path.normpath(os.path.join(PKG, '..', '..', '..'))      # lyrical_pkg (source tree)
for p in (PKG, os.path.join(PKG_ROOT, 'a3sys'), os.path.join(PKG_ROOT, 'a3sys_mockups')):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)

CONFIG_ROOT = os.path.join(PKG, 'config')


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def a1_config(name='a3sys_m', **overrides):
    import dataclasses

    from a3sys.core.config import load_configuration
    cfg = load_configuration(f'deployments/{name}.yaml', CONFIG_ROOT)
    overrides.setdefault('reasoner', 'python')
    return dataclasses.replace(cfg, **overrides)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def a1_core(clock):
    from a3sys.core.core import A3SysCore

    def _make(name='a3sys_m', transports=None, **overrides):
        core = A3SysCore(a1_config(name, **overrides), clock, transports=transports)
        ok, message = core.start()
        assert ok, message
        return core
    return _make
