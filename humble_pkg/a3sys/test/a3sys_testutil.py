# ASLab-UPM - A3Sys v3 - shared test helpers of the a3sys package (BSD-3-Clause)
# (a uniquely named module: 'conftest' collides when several packages are tested in one run)
import dataclasses
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(HERE))

from a3sys.core.config import load_configuration  # noqa: E402

# Generic fixture (a neutral demo system): the generic package is tested without any application.
CONFIG_ROOT = os.path.join(HERE, 'fixtures', 'config')


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def config(name='demo_m', **overrides):
    cfg = load_configuration(f'deployments/{name}.yaml', CONFIG_ROOT)
    overrides.setdefault('reasoner', 'python')
    return dataclasses.replace(cfg, **overrides)
