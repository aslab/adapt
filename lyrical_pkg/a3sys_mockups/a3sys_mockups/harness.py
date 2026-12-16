# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - generic headless harness (any application)
# Baseline: A3Sys OpsCon v3.0 (S14; DP-04 headless CI; VV-01; PF-05 repeatable from a seed;
#           P-5 ground truth, P-11 adaptation mode, C-23 fault injection)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Closed loop of the real A3Sys core with a mockup world, in simulated time, without ROS.

The core is the same class the ROS nodes run (DP-01); only the clock, the transports and the
authority bus differ. Runs are deterministic for a given scenario, level and seed.

Generic: the mockup world of a system is application-specific and lives in the application's
mockup package (A-1: a3sys_airship_mockups). A world offers

    step(dt)                     advance the simulated system
    feed(core, now)              write its signals into the core (generic observers and the
                                 application's own observation methods, core.application)
    transports(console_inbox)    the effect-point transports (see A3SysCore)
    inject(fault_id)             a fault of the world

and scenarios are Scenario objects whose check(run) returns a list of failures.
"""
import dataclasses
import os
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Protocol, Tuple

from a3sys.core.authority import SOURCE_CONSOLE, SOURCE_GCS
from a3sys.core.config import DeploymentConfiguration, load_configuration
from a3sys.core.core import A3SysCore
from a3sys.core.levels import Level
from a3sys.core.recorder import Recorder


class World(Protocol):
    def step(self, dt: float) -> None: ...
    def feed(self, core: A3SysCore, now: float) -> None: ...
    def transports(self, console_inbox: List[dict]) -> Dict[str, Dict[str, Callable]]: ...
    def inject(self, fault_id: str) -> object: ...


@dataclass
class Scenario:
    id: str
    title: str
    levels: Tuple[int, ...]
    duration_s: float
    events: List[Tuple[float, str]] = field(default_factory=list)
    world: Dict[str, object] = field(default_factory=dict)      # keyword arguments of the world
    pre_approve: Tuple[str, ...] = ()
    auto_confirm: Optional[bool] = True
    confirm_delay_s: float = 2.0
    config: str = ''                                             # deployment configuration name
    check: Callable = None
    mode: str = 'STATIC'                                         # adaptation mode selected (P-11)
    generator: Optional[Callable[[], object]] = None             # mock generator factory (AD-16)
    verifier: Optional[Callable[[], object]] = None              # mock verifier factory (AD-15)
    overrides: Dict[str, object] = field(default_factory=dict)   # deployment-configuration fields


def package_config_root(package: str, source_dir: str) -> str:
    """Config directory of an application package: A3SYS_CONFIG_ROOT, the installed share
    directory, or the source tree (source_dir)."""
    env = os.environ.get('A3SYS_CONFIG_ROOT')
    if env:
        return env
    try:
        from ament_index_python.packages import get_package_share_directory
        return os.path.join(get_package_share_directory(package), 'config')
    except Exception:  # source tree
        return source_dir


def load(config_root: str, config_name: str, reasoner: Optional[str] = 'python',
         **overrides) -> DeploymentConfiguration:
    cfg = load_configuration(f'deployments/{config_name}.yaml', config_root)
    changes = dict(overrides)
    if reasoner is not None:
        changes['reasoner'] = reasoner
    return dataclasses.replace(cfg, **changes)


class SimClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


class MemoryRecorder(Recorder):
    def __init__(self, path: Optional[str] = None):
        super().__init__(None, path=path)
        self.lines: List[dict] = []

    def write(self, record: dict) -> None:
        self.lines.append(record)
        super().write(record)


@dataclass
class RunResult:
    scenario: str
    level: int
    core: A3SysCore
    world: World
    recorder: MemoryRecorder
    level_trace: List[tuple] = field(default_factory=list)
    notes: Dict[str, object] = field(default_factory=dict)

    def decisions(self, adaptation_id: Optional[str] = None, state: Optional[str] = None):
        return [d for d in self.core.history
                if (adaptation_id is None or d.adaptation_id == adaptation_id)
                and (state is None or d.state == state)]

    def states(self, adaptation_id: str) -> List[str]:
        return [d.state for d in self.decisions(adaptation_id)]

    def records(self, category: str) -> List[dict]:
        return [r for r in self.recorder.lines if r['category'] == category]


def run(scenario: Scenario, level: int, make_world: Callable[..., World], config: DeploymentConfiguration,
        seed: int = 0, log_path: Optional[str] = None, dt: float = 0.2) -> RunResult:
    """Run one scenario at one level; make_world(seed=..., **scenario.world) builds the world."""
    clock = SimClock()
    world = make_world(seed=seed, **scenario.world)
    recorder = MemoryRecorder(log_path)
    inbox: List[dict] = []
    core = A3SysCore(config, clock, transports=world.transports(inbox), recorder=recorder,
                     generator=scenario.generator() if scenario.generator else None,
                     verifier=scenario.verifier() if scenario.verifier else None)
    ok, message = core.start()
    result = RunResult(scenario.id, level, core, world, recorder)
    result.notes['start'] = (ok, message)
    console_alive = True
    core.console_heartbeat()
    world.feed(core, clock.t)
    core.heartbeat()
    if Level(level) > core.authority.level:
        result.notes['raise'] = core.request_level(level, SOURCE_CONSOLE, True, f'{scenario.id} at L{level}')
    if scenario.mode != 'STATIC':
        result.notes['mode'] = core.request_mode(scenario.mode, SOURCE_CONSOLE, True, f'{scenario.id} in {scenario.mode}')
    if scenario.pre_approve:
        result.notes['pre_approved'] = core.pre_approve(list(scenario.pre_approve))
    events = sorted(scenario.events, key=lambda e: e[0])
    steps = int(round(scenario.duration_s / dt))
    cycle_every = max(int(round(config.reasoning_period_s / dt)), 1)
    for step in range(1, steps + 1):
        clock.t = round(step * dt, 6)
        world.step(dt)
        while events and events[0][0] <= clock.t + 1e-9:
            _, action = events.pop(0)
            result.notes.setdefault('events', []).append((clock.t, action, apply_event(core, world, action)))
            if action == 'console_loss':
                console_alive = False
        world.feed(core, clock.t)
        if console_alive:
            core.console_heartbeat()
        core.heartbeat()
        if step % cycle_every == 0:
            core.cycle()
        if scenario.auto_confirm is not None:
            for did, (decision, _) in list(core.metacontroller.pending.items()):
                if clock.t - decision.t >= scenario.confirm_delay_s:
                    core.confirm(did, scenario.auto_confirm)
        result.level_trace.append((clock.t, int(core.authority.level), core.authority.fault))
    return result


def apply_event(core: A3SysCore, world: World, action: str):
    """Events: faults of the world (world.inject) or A3Sys-side actions 'a3sys:<fault>', 'raise:<n>',
    'lower:<source>:<n>', 'console_loss'."""
    if action.startswith('a3sys:'):
        return core.inject_fault(action.split(':', 1)[1])
    if action.startswith('raise:'):
        return core.request_level(int(action.split(':')[1]), SOURCE_CONSOLE, True, 'scripted raise')
    if action.startswith('raise_from:'):
        _, source, target = action.split(':')
        return core.authority.request_raise(int(target), int(source), True, 'scripted raise from non-console')
    if action.startswith('lower:'):
        _, source, target = action.split(':')
        src = SOURCE_GCS if source == 'GCS' else int(source) if source.isdigit() else SOURCE_CONSOLE
        return core.lower(int(target), src, f'scripted lower from {source}')
    if action == 'console_loss':
        return 'console closed'
    if action.startswith('mode:'):
        return core.request_mode(action.split(':', 1)[1], SOURCE_CONSOLE, True, 'scripted mode change')
    injected = world.inject(action)
    if injected:
        core.ground_truth(action, 'world')            # every injected fault is ground truth (P-5, PF-06)
    return injected
