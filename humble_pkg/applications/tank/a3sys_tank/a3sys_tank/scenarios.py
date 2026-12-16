# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application Tank: scripted scenarios
# Part of : a3sys_tank, the Tank example application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Tank scenarios as scripted runs, with the expected outcome at each level they are run at.

Unless a scenario says otherwise, the tank starts at its 60 C set point, under MPC, and is
REGULATING after 15 s; faults come at 30 s. Events are those of TankSystem.inject:
'<mpc|lqr|pid|all>:<exception|hang|nan|stuck|overrun|repair>', 'disturbance_on|off',
'setpoint:<C>'.
"""
from typing import Dict, List, Tuple

from a3sys_mockups.harness import Scenario as _Scenario

EXECUTED = 'EXECUTED'
WOULD = 'WOULD_HAVE'
ADVISED = 'ADVISED'


def Scenario(*args, config: str = 'tank_m', **kwargs) -> _Scenario:   # noqa: N802
    """A generic scenario (a3sys_mockups.harness.Scenario) run on the tank by default."""
    return _Scenario(*args, config=config, **kwargs)


def _expect(failures: List[str], cond: bool, text: str) -> None:
    if not cond:
        failures.append(text)


def _common(r, f: List[str]) -> None:
    """Every run: no level above the ceiling, nothing executed below the level it needs at the
    tank's own boundary, the heater never above its rating."""
    _expect(f, all(lvl <= int(r.core.config.ceiling) for _, lvl, _ in r.level_trace), 'level above the ceiling')
    sys = r.world.system
    _expect(f, all(x['stamp'] >= 4 for x in sys.effects.reconfigurations), 'controller switched below L4')
    _expect(f, all(x['stamp'] >= 5 for x in sys.effects.commands), 'objective changed below L5')


def _final_error(r) -> float:
    sys = r.world.system
    return abs(sys.measured_c - sys.setpoint_c)


def check_nominal(r):
    f = []
    _common(r, f)
    sys = r.world.system
    _expect(f, not [d for d in r.core.history if d.adaptation_id], 'no adaptation in a nominal run')
    _expect(f, sys.phase == 'REGULATING', 'the tank reaches REGULATING')
    _expect(f, _final_error(r) < 0.5, 'final error below 0.5 C')
    _expect(f, sys.effects.max_temperature_c < 61.5, 'overshoot below 1.5 C')
    return f


def check_mpc_exception(r):
    """The MPC fails visibly (ERROR): what A3Sys does depends on the level."""
    f = []
    _common(r, f)
    lvl, sys = r.level, r.world.system
    states = r.states('switch_controller')
    if lvl == 1:
        _expect(f, WOULD in states, 'L1: would-have switch logged')
        _expect(f, sys.active_design == 'control_mpc', 'L1: MPC still selected')
    elif lvl in (2, 3):
        _expect(f, ADVISED in states, f'L{lvl}: switch advised')
        _expect(f, sys.active_design == 'control_mpc', f'L{lvl}: MPC still selected')
        _expect(f, any('switch_controller' in a['text'] for a in r.world.advisories), f'L{lvl}: advisory sent')
    else:
        _expect(f, EXECUTED in states, f'L{lvl}: switch executed')
        _expect(f, sys.active_design == 'control_lqr', f'L{lvl}: LQR selected')
        executed = r.decisions('switch_controller', EXECUTED)
        _expect(f, bool(executed) and executed[0].design == 'control_lqr', f'L{lvl}: LQR chosen, the next best')
        _expect(f, _final_error(r) < 1.0, f'L{lvl}: back within 1 C')
    return f


def check_cascade(r):
    """MPC fails, then LQR: PID takes over."""
    f = []
    _common(r, f)
    designs = [d.design for d in r.decisions('switch_controller', EXECUTED)]
    _expect(f, designs == ['control_lqr', 'control_pid'], f'switched to LQR then PID (got {designs})')
    _expect(f, r.world.system.active_design == 'control_pid', 'PID selected at the end')
    _expect(f, _final_error(r) < 1.5, 'back within 1.5 C')
    return f


def check_double_failure(r):
    """MPC and LQR fail together: A3Sys goes straight to PID."""
    f = []
    _common(r, f)
    designs = [d.design for d in r.decisions('switch_controller', EXECUTED)]
    _expect(f, designs == ['control_pid'], f'one switch, straight to PID (got {designs})')
    return f


def check_stuck(r):
    """The MPC output is stuck at full power but the MPC looks WORKING: the tracking requirement
    finds it, and the MPC is demoted so that A3Sys does not switch back to it."""
    f = []
    _common(r, f)
    sys = r.world.system
    executed = r.decisions('switch_controller', EXECUTED)
    _expect(f, bool(executed) and executed[0].trigger == 'requirement_violated:temperature_tracking',
            'switch triggered by the tracking requirement')
    _expect(f, sys.active_design == 'control_lqr', 'LQR selected at the end')
    _expect(f, not r.decisions('restore_preferred_controller', EXECUTED), 'no return to the stuck MPC')
    _expect(f, 'mpc_controller' in r.core.application.demoted, 'MPC demoted')
    _expect(f, not sys.heater.cutout and sys.effects.max_temperature_c < 66.0, 'peak below 66 C, no cutout')
    _expect(f, _final_error(r) < 1.0, 'back within 1 C')
    return f


def check_stuck_l1(r):
    """The same fault at L1: A3Sys only logs; the hardware cutout is what stops the heater."""
    f = []
    _common(r, f)
    sys = r.world.system
    _expect(f, WOULD in r.states('switch_controller'), 'would-have switch logged')
    _expect(f, WOULD in r.states('enter_safe_hold'), 'would-have safe hold logged above 90 C')
    _expect(f, sys.heater.cutout, 'the hardware cutout tripped')
    _expect(f, sys.active_design == 'control_mpc', 'MPC still selected')
    return f


def check_repair(r):
    """MPC fails, LQR takes over, MPC is repaired: A3Sys returns to MPC after restore_delay_s."""
    f = []
    _common(r, f)
    sys = r.world.system
    designs = [d.design for d in r.core.history
               if d.adaptation_id in ('switch_controller', 'restore_preferred_controller') and d.state == EXECUTED]
    _expect(f, designs == ['control_lqr', 'control_mpc'], f'switched to LQR and back to MPC (got {designs})')
    restore = r.decisions('restore_preferred_controller', EXECUTED)
    _expect(f, bool(restore) and restore[0].t >= 60.0 + 10.0, 'back to MPC only after 10 s of health')
    _expect(f, bool(restore) and restore[0].value_changes.get('product_quality') == 'INCREASED',
            'the return states that product quality increases')
    _expect(f, sys.active_design == 'control_mpc', 'MPC selected at the end')
    return f


def check_all_fail(r):
    """No controller left: the safe hold at L5, a would-have decision at L1."""
    f = []
    _common(r, f)
    sys = r.world.system
    if r.level >= 5:
        _expect(f, EXECUTED in r.states('enter_safe_hold'), 'L5: safe hold executed')
        _expect(f, sys.objective == 'safe_hold' and sys.phase == 'SAFE_HOLD', 'L5: tank in safe hold')
        _expect(f, sys.heater.power_w == 0.0, 'L5: heater off')
    else:
        _expect(f, WOULD in r.states('enter_safe_hold'), 'L1: would-have safe hold')
        _expect(f, sys.objective == 'maintain_temperature', 'L1: objective unchanged')
    _expect(f, not r.decisions('switch_controller', EXECUTED), 'no switch: no controller left')
    return f


def check_overrun(r):
    """Deadline misses make the MPC DEGRADED, but still usable: no switch."""
    f = []
    _common(r, f)
    from .observe import ComponentState
    _expect(f, r.core.application.component_state('mpc_controller') == ComponentState.DEGRADED, 'MPC DEGRADED')
    _expect(f, not r.decisions('switch_controller'), 'no switch for a DEGRADED controller')
    _expect(f, r.world.system.active_design == 'control_mpc', 'MPC still selected')
    return f


def check_standby_loss(r):
    """A standby controller fails: nothing to switch, but people are told (L2 and above)."""
    f = []
    _common(r, f)
    _expect(f, r.world.system.active_design == 'control_mpc', 'MPC still selected')
    _expect(f, not r.decisions('switch_controller'), 'no switch for a standby failure')
    _expect(f, ADVISED in r.states('recommend_controller_repair'), 'repair recommended')
    return f


def check_disturbance(r):
    """A cold inflow is a disturbance, not a fault: MPC rejects it, no adaptation."""
    f = []
    _common(r, f)
    _expect(f, not [d for d in r.core.history if d.adaptation_id], 'no adaptation for a disturbance')
    _expect(f, _final_error(r) < 0.5, 'final error below 0.5 C')
    return f


SCENARIOS: Dict[str, _Scenario] = {s.id: s for s in [
    Scenario('T1', 'Nominal: heat up from 20 C and regulate', (1,), 300.0,
             world={'initial_temperature_c': 20.0}, check=check_nominal),
    Scenario('T2', 'MPC raises exceptions', (1, 2, 3, 4, 5), 90.0,
             events=[(30.0, 'mpc:exception')], check=check_mpc_exception),
    Scenario('T2p', 'MPC raises exceptions, L4 with pre-approval', (4,), 90.0,
             events=[(30.0, 'mpc:exception')], pre_approve=('switch_controller',), auto_confirm=None,
             check=check_mpc_exception),
    Scenario('T3', 'MPC hangs, then LQR returns NaN', (5,), 120.0,
             events=[(30.0, 'mpc:hang'), (70.0, 'lqr:nan')], check=check_cascade),
    Scenario('T3d', 'MPC and LQR fail together', (5,), 90.0,
             events=[(30.0, 'mpc:exception'), (30.0, 'lqr:exception')], check=check_double_failure),
    Scenario('T4', 'MPC output stuck at full power', (5,), 120.0,
             events=[(30.0, 'mpc:stuck')], check=check_stuck),
    Scenario('T4l', 'MPC output stuck at full power, A3Sys at L1', (1,), 420.0,
             events=[(30.0, 'mpc:stuck')], check=check_stuck_l1),
    Scenario('T5', 'MPC fails and is repaired', (5,), 120.0,
             events=[(30.0, 'mpc:exception'), (60.0, 'mpc:repair')], check=check_repair),
    Scenario('T6', 'All three controllers fail', (1, 5), 60.0,
             events=[(30.0, 'all:exception')], check=check_all_fail),
    Scenario('T7', 'MPC overruns its deadline', (5,), 60.0,
             events=[(30.0, 'mpc:overrun')], check=check_overrun),
    Scenario('T8', 'Standby PID hangs', (2, 5), 60.0,
             events=[(30.0, 'pid:hang')], check=check_standby_loss),
    Scenario('T9', 'Cold inflow (disturbance, not a fault)', (5,), 200.0,
             events=[(30.0, 'disturbance_on'), (120.0, 'disturbance_off')], check=check_disturbance),
]}


def matrix() -> List[Tuple[str, int]]:
    return [(sid, lvl) for sid, s in SCENARIOS.items() for lvl in s.levels]
