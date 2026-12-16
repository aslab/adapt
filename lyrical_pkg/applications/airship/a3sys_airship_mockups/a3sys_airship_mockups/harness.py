# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - A3Sys-M headless harness for the A-1 application
# Baseline: A3Sys OpsCon v3.0 (S14; DP-04 headless CI; VV-01; PF-05 repeatable from a seed)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The A-1 mockup world in the generic headless harness (a3sys_mockups.harness).

AirShipWorld adds to the mockup world what the generic harness needs: feed() writes the A-1
signals through the generic observers and the A-1 application's observation methods, and
transports() connects the effect points to the mockups. This module is also the scenario
suite used by the generic runner (a3sys_mockups.ci): SCENARIOS, matrix, load, run.
"""
import os
from typing import Callable, Dict, List, Optional

from a3sys.core.config import DeploymentConfiguration
from a3sys.core.core import A3SysCore
from a3sys_mockups import harness as generic
from a3sys_mockups.harness import MemoryRecorder, RunResult, SimClock, apply_event  # noqa: F401

from .scenarios import SCENARIOS, matrix  # noqa: F401
from .sim import MockupWorld

CONFIG_PACKAGE = 'a3sys_airship'


def config_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.normpath(os.path.join(here, '..', '..', 'a3sys_airship', 'config'))
    return generic.package_config_root(CONFIG_PACKAGE, source)


def load(config_name: str = 'a3sys_m', reasoner: Optional[str] = 'python', **overrides) -> DeploymentConfiguration:
    return generic.load(config_root(), config_name, reasoner, **overrides)


class AirShipWorld(MockupWorld):
    """The A-1 mockup world as a generic harness World."""

    def feed(self, core: A3SysCore, now: float) -> None:
        ob = core.selfmodel.observers
        app = core.application                       # AirShipApplication
        for diag in self.diagnostics():
            ob.diagnostic(diag['name'], diag['level'], diag['values'], now)
        f = self.fcs_telemetry()
        app.fcs_telemetry(f['mode'], f['rc_connected'], f['rssi_percent'], f['rtt_ms'], f['battery_soc'],
                          f['failsafe'], now)
        p = self.power_monitor()
        app.power_monitor(p['nodes'], p['powered'], p['fuse_ok'], p['state_of_charge'],
                          p['battery_capacity_wh'], now)
        for host in self.host_status():                 # HostObserver (SA-12)
            app.host_status(host['host'], host['ok'], host['nodes'], host['cpu_load'], now)
        ob.environment(self.environment())
        mission = self.mission()
        ob.mission({'objective': mission['objective'], 'phase': mission['phase']})
        app.craft_state({k: v for k, v in mission.items() if k not in ('objective', 'phase')})
        for stack in ('active', 'shadow'):
            cfg = self.stack_configuration(stack)
            core.update_stack_configuration(stack, cfg['designs'], cfg['params'])

    def transports(self, console_inbox: List[dict]) -> Dict[str, Dict[str, Callable]]:
        return {
            'logger': {},
            'console': {'situation': lambda u: None, 'decision': console_inbox.append},
            'advisory': {'advisory': console_inbox.append, 'summary': lambda s: None},
            'gcs': {'advisory': self.receive_advisory, 'summary': self.receive_summary},
            'reconfig': {
                'reconfigure_shadow': lambda f, d, p, lvl, did: self.reconfigure('shadow', f, d, p, lvl, did),
                'reconfigure_active': lambda f, d, p, lvl, did: self.reconfigure('active', f, d, p, lvl, did),
                'migrate_shadow': lambda n, h, lvl, did: self.migrate('shadow', n, h, lvl, did),
                'migrate_active': lambda n, h, lvl, did: self.migrate('active', n, h, lvl, did),
            },
            'hardware': {'switch': self.switch},
            'objective': {'command': self.command},
        }


def run(scenario, level: int, seed: int = 0, config: Optional[DeploymentConfiguration] = None,
        log_path: Optional[str] = None, dt: float = 0.2) -> RunResult:
    """Run one A-1 scenario at one level (same signature as before the split)."""
    return generic.run(scenario, level, AirShipWorld, config or load(scenario.config, **scenario.overrides),
                       seed=seed, log_path=log_path, dt=dt)
