# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: the tank in the generic harness
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""TankWorld implements the World protocol of the generic harness (a3sys_mockups.harness):
step() advances the tank, feed() lets the application observe it, transports() connects the
effect points of A3Sys to the tank's effect sinks, inject() injects a fault.

The module is also the scenario suite of the generic runner (a3sys_mockups.ci): SCENARIOS,
matrix, load and run.
"""
import os
from typing import Callable, Dict, List, Optional

from a3sys.core.config import DeploymentConfiguration
from a3sys.core.core import A3SysCore
from a3sys_mockups import harness as generic
from a3sys_mockups.harness import RunResult  # noqa: F401

from .scenarios import SCENARIOS, matrix  # noqa: F401
from .system import TankSystem

CONFIG_PACKAGE = 'a3sys_tank'


def config_root() -> str:
    source = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config'))
    return generic.package_config_root(CONFIG_PACKAGE, source)


def load(config_name: str = 'tank_m', reasoner: Optional[str] = 'python', **overrides) -> DeploymentConfiguration:
    return generic.load(config_root(), config_name, reasoner, **overrides)


class TankWorld:
    """The tank system as a generic harness World."""

    def __init__(self, seed: int = 0, **kwargs):
        self.system = TankSystem(seed=seed, **kwargs)
        self.advisories: List[dict] = []
        self.situations: List[dict] = []

    def step(self, dt: float) -> None:
        self.system.step(dt)

    def feed(self, core: A3SysCore, now: float) -> None:
        core.application.observe_system(self.system, now)
        core.update_stack_configuration('active', {'temperature_control': self.system.active_design}, {})

    def inject(self, fault_id: str) -> bool:
        return self.system.inject(fault_id)

    def transports(self, console_inbox: List[dict]) -> Dict[str, Dict[str, Callable]]:
        def keep_last(update: dict) -> None:
            self.situations[:] = [update]

        return {
            'logger': {},
            'console': {'situation': keep_last, 'decision': console_inbox.append},
            'advisory': {'advisory': self.advisories.append, 'summary': lambda s: None},
            'gcs': {'advisory': lambda a: None, 'summary': lambda s: None},
            'reconfig': {'reconfigure_active': self.system.reconfigure},
            'hardware': {},
            'objective': {'command': self.system.command},
        }


def run(scenario, level: int, seed: int = 0, config: Optional[DeploymentConfiguration] = None,
        log_path: Optional[str] = None, dt: float = 0.2) -> RunResult:
    """Run one tank scenario at one level, headless."""
    return generic.run(scenario, level, TankWorld, config or load(scenario.config, **scenario.overrides),
                       seed=seed, log_path=log_path, dt=dt)
