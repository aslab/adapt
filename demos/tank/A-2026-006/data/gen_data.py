#!/usr/bin/env python3
# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Article : A-2026-006, the adaptive tank controller
# Role    : generates the data of the article's figures and tables by running the tank example
#           (humble_pkg/applications/tank) with the generic A3Sys core, A3Sys log off.
# Usage   : python3 doc/A-2026-006/data/gen_data.py        (writes the CSV files beside it)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Data for the figures of A-2026-006, from the tank simulation and A3Sys (seed 0)."""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'humble_pkg', 'applications', 'tank', 'a3sys_tank'))

import a3sys_tank._paths  # noqa: E402,F401  (finds the generic packages in the checkout)
from a3sys_tank.runtime import TankRuntime      # noqa: E402

DESIGN_INDEX = {'control_mpc': 1, 'control_lqr': 2, 'control_pid': 3}


def sample(rt):
    s = rt.system
    return {'t': round(rt.t, 1), 'temp': round(s.temperature_c, 3), 'meas': round(s.measured_c, 3),
            'power': round(s.heater.power_w, 1), 'active': DESIGN_INDEX[s.active_design],
            'safe': int(s.objective == 'safe_hold')}


def run(level, duration, events=(), step=1.0, controller=None, **world):
    """Run the tank under A3Sys at `level`; events are (time, action) pairs."""
    rt = TankRuntime(log=False, **world)
    if level > 1:
        rt.set_level(level)
    if controller:
        rt.select_controller(controller)
    pending = sorted(events)
    rows = [sample(rt)]
    while rt.t < duration - 1e-9:
        while pending and pending[0][0] <= rt.t + 1e-9:
            _, action = pending.pop(0)
            if action == 'disturbance':
                rt.toggle_disturbance()
            else:
                rt.inject(*action.split(':'))
        rt.advance(step)
        rows.append(sample(rt))
    decisions = [(round(d.t, 1), d.adaptation_id, d.design or d.objective or d.argument, d.state, d.trigger) for d in rt.core.history
                 if d.adaptation_id]
    rt.close()
    return rows, decisions


def write(name, columns):
    keys = list(columns)
    n = len(next(iter(columns.values())))
    with open(os.path.join(HERE, name), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(keys)
        for i in range(n):
            w.writerow([columns[k][i] for k in keys])
    print('written', name)


def summary(title, decisions):
    print(f'-- {title}')
    for d in decisions:
        print('  ', d)


def main():
    # 1. The three controllers alone (A3Sys at L1: it only logs): heat-up from 20 C, then a
    #    cold inflow of 800 W from 300 s to 400 s.
    events = [(300.0, 'disturbance'), (400.0, 'disturbance')]
    runs = {c: run(1, 500.0, events, controller=c, initial_temperature_c=20.0)[0] for c in ('mpc', 'lqr', 'pid')}
    cols = {'t': [r['t'] for r in runs['mpc']]}
    for c, rows in runs.items():
        cols[f'T_{c}'] = [r['temp'] for r in rows]
        cols[f'P_{c}'] = [r['power'] for r in rows]
    write('heatup.csv', cols)
    for c, rows in runs.items():
        reg = next((r['t'] for r in rows if r['t'] < 300 and abs(r['temp'] - 60) < 1.0 and
                    all(abs(x['temp'] - 60) < 1.0 for x in rows if r['t'] <= x['t'] < 300)), None)
        dist = max(abs(r['temp'] - 60.0) for r in rows if 300 <= r['t'] <= 500)
        over = max(r['temp'] for r in rows if r['t'] < 300) - 60.0
        print(f'   {c}: within 1 C to stay from {reg} s, overshoot {over:.2f} C, worst error under inflow {dist:.2f} C')

    # 2. Cascade (scenario T3) at L5: MPC hangs at 30 s, LQR returns NaN at 70 s.
    rows, dec = run(5, 120.0, [(30.0, 'mpc:hang'), (70.0, 'lqr:nan')], step=0.5)
    write('cascade.csv', {k: [r[k] for r in rows] for k in ('t', 'temp', 'power', 'active')})
    summary('cascade T3, L5', dec)

    # 3. Stuck output (scenarios T4 and T4l): MPC output stuck at full power at 30 s, L5 and L1.
    l5, dec5 = run(5, 420.0, [(30.0, 'mpc:stuck')])
    l1, dec1 = run(1, 420.0, [(30.0, 'mpc:stuck')])
    write('stuck.csv', {'t': [r['t'] for r in l5], 'T_l5': [r['temp'] for r in l5],
                        'P_l5': [r['power'] for r in l5], 'active_l5': [r['active'] for r in l5],
                        'T_l1': [r['temp'] for r in l1], 'P_l1': [r['power'] for r in l1]})
    summary('stuck T4, L5', dec5)
    summary('stuck T4l, L1', [d for d in dec1 if d[1] != 'recommend_controller_repair'][:6])
    print('   peak L5', max(r['temp'] for r in l5), 'peak L1', max(r['temp'] for r in l1))

    # 4. Repair and return (scenario T5) at L5: MPC fails at 30 s and is repaired at 60 s.
    rows, dec = run(5, 120.0, [(30.0, 'mpc:exception'), (60.0, 'mpc:repair')], step=0.5)
    write('repair.csv', {k: [r[k] for r in rows] for k in ('t', 'temp', 'power', 'active')})
    summary('repair T5, L5', dec)


if __name__ == '__main__':
    main()
