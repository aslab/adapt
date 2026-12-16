# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application MyRobot: the mockup world in the generic harness
# Baseline: A3Sys OpsCon v3.0 (S14; DP-04; VV-01) / A3Sys 09 (worked example)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""MyRobotWorld implements the World protocol of the generic harness (a3sys_mockups.harness):
feed() writes the robot's signals through the generic observers and the MyRobot application,
transports() connects the effect points to the mockups. The module is also the scenario
suite used by the generic runner (a3sys_mockups.ci): SCENARIOS, matrix, load, run."""
import os
from typing import Callable, Dict, List, Optional

from a3sys.core.config import DeploymentConfiguration
from a3sys.core.core import A3SysCore
from a3sys_mockups import harness as generic
from a3sys_mockups.harness import RunResult  # noqa: F401

from .scenarios import SCENARIOS, matrix  # noqa: F401
from .sim import RobotWorld

CONFIG_PACKAGE = 'a3sys_myrobot'


def config_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.normpath(os.path.join(here, '..', '..', 'a3sys_myrobot', 'config'))
    return generic.package_config_root(CONFIG_PACKAGE, source)


def load(config_name: str = 'myrobot_m', reasoner: Optional[str] = 'python', **overrides) -> DeploymentConfiguration:
    return generic.load(config_root(), config_name, reasoner, **overrides)


class MyRobotWorld(RobotWorld):
    """The MyRobot mockup world as a generic harness World."""

    def feed(self, core: A3SysCore, now: float) -> None:
        ob = core.selfmodel.observers
        app = core.application                       # MyRobotApplication
        for diag in self.diagnostics():
            ob.diagnostic(diag['name'], diag['level'], diag['values'], now)
        scan = self.lidar_scan()
        app.lidar_scan(scan['ranges'], scan['range_min'], scan['range_max'], now)
        app.battery(self.battery(), now)
        ob.mission(self.mission())
        for stack in ('active', 'shadow'):
            cfg = self.stack_configuration(stack)
            core.update_stack_configuration(stack, cfg['designs'], cfg['params'])

    def transports(self, console_inbox: List[dict]) -> Dict[str, Dict[str, Callable]]:
        return {
            'logger': {},
            'console': {'situation': lambda u: None, 'decision': console_inbox.append},
            'advisory': {'advisory': self.receive_advisory, 'summary': lambda s: None},
            'gcs': {'advisory': lambda a: None, 'summary': lambda s: None},
            'reconfig': {
                'reconfigure_shadow': lambda f, d, p, lvl, did: self.reconfigure('shadow', f, d, p, lvl, did),
                'reconfigure_active': lambda f, d, p, lvl, did: self.reconfigure('active', f, d, p, lvl, did),
            },
            'hardware': {'switch': self.switch},
            'objective': {'command': self.command},
        }


def run(scenario, level: int, seed: int = 0, config: Optional[DeploymentConfiguration] = None,
        log_path: Optional[str] = None, dt: float = 0.2) -> RunResult:
    """Run one MyRobot scenario at one level."""
    return generic.run(scenario, level, MyRobotWorld, config or load(scenario.config),
                       seed=seed, log_path=log_path, dt=dt)
