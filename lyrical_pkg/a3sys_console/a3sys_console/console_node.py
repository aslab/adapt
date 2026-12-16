# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - A3Sys Control Console (ROS 2 node + Tk GUI)
# Baseline: A3Sys OpsCon v3.0 (5.3.2; CO-11, CO-12; P-9, P-10, P-11; C-09, C-23; CN-01..CN-08;
#           S13, S14, S17, S18)
#           SysML A3SysArchitecture::Console::A3SysControlConsole
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The independent graphical console of A3Sys (Python + Tk, open source; CO-08, CO-09).

A permanent banner shows the current level (number and name), the adaptation mode, the
ceiling, the highest mode and the deployment, colour-coded by level, with distinct Fault and
stale-link indications and a conspicuous "fault injection enabled" indicator; every level or
mode change is announced and must be acknowledged. Tabs: Situation, Subsystems (companion
computers and their nodes, FCS failsafes; CN-06), Configurations (design in use per function
with its VERIFIED / NOT-VERIFIED label, alternatives with value, hard constraints and verifier
verdict; CN-07), Decisions (confirm / reject L4 adaptations), Controls (raise with confirmation
within the ceiling, lower in one action, adaptation mode within the highest mode, pre-approve,
L0 replay, readiness), Advisories and, where fault injection is enabled (A3Sys-M, A3Sys-S),
Scenarios (CN-08).
A3Sys does not need the console; closing it lowers A3Sys to the console-loss level.
Run with --headless to print the banner and events to the terminal (no display needed).
"""
import argparse
import json
import os
import sys
import threading
import time

import rclpy
from a3sys_interfaces.msg import Advisory, AuthorityState, DecisionRecord, SituationUpdate
from a3sys_interfaces.srv import (ConfirmAdaptation, GetReadiness, InjectFault, PreApprove,
                                  SelectScenario, SetLevel, SetMode, StartReplay)
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import Empty

from .model import DYNAMIC, LEVEL_NAMES, NOT_VERIFIED, STATIC, ConsoleModel

SOURCE_CONSOLE = 0


class ConsoleRos(Node):
    def __init__(self, model: ConsoleModel):
        super().__init__('a3sys_console')
        # Application hints for the input fields (the console itself is generic); the
        # application's launch file sets them (e.g. a3sys_myrobot_mockups myrobot_m.launch.py).
        self.hints = {}
        for name in ('pre_approve_hint', 'scenario_hint', 'fault_hint', 'fault_help'):
            self.declare_parameter(name, '')
            self.hints[name] = str(self.get_parameter(name).value)
        self.model = model
        self.lock = threading.RLock()
        self.events = []
        self.create_subscription(AuthorityState, '/a3sys/authority', self._on_authority, 10)
        self.create_subscription(SituationUpdate, '/a3sys/console/situation', self._on_situation, 10)
        self.create_subscription(DecisionRecord, '/a3sys/console/decisions', self._on_decision, 50)
        self.create_subscription(Advisory, '/a3sys/advisory', self._on_advisory, 50)
        self.heartbeat = self.create_publisher(Empty, '/a3sys/console/heartbeat', 10)
        self.create_timer(0.5, lambda: self.heartbeat.publish(Empty()))
        self.cli_level = self.create_client(SetLevel, '/a3sys/set_level')
        self.cli_mode = self.create_client(SetMode, '/a3sys/set_mode')
        self.cli_confirm = self.create_client(ConfirmAdaptation, '/a3sys/confirm')
        self.cli_pre = self.create_client(PreApprove, '/a3sys/pre_approve')
        self.cli_replay = self.create_client(StartReplay, '/a3sys/start_replay')
        self.cli_ready = self.create_client(GetReadiness, '/a3sys/readiness')
        self.cli_scenario = self.create_client(SelectScenario, '/a3sys_m/select_scenario')
        self.cli_fault = self.create_client(InjectFault, '/a3sys_m/inject_fault')

    def now(self) -> float:
        return time.monotonic()

    def _event(self, text: str) -> None:
        with self.lock:
            self.events.append(f'{time.strftime("%H:%M:%S")} {text}')
            del self.events[:-300]

    def _on_authority(self, m: AuthorityState) -> None:
        with self.lock:
            before, mode_before = self.model.level, self.model.mode
            self.model.on_authority(m.level, m.ceiling, m.deployment, m.fault, m.replay, m.last_change_reason, self.now(),
                                    application=m.application, mode=m.mode, max_mode=m.max_mode,
                                    fault_injection=m.fault_injection)
            if before is not None and before != m.level:
                self._event(f'LEVEL L{before} -> L{m.level}: {m.last_change_reason}')
            if before is not None and mode_before != self.model.mode:
                self._event(f'MODE {mode_before} -> {self.model.mode}: {m.last_change_reason}')

    def _on_situation(self, m: SituationUpdate) -> None:
        groups, pending, labels, hosts, alternatives = {}, [], {}, {}, {}
        for e in m.entities:
            if e.kind == 'pending':
                pending.append(e.name)
            elif e.kind == 'mode':
                continue                                   # the mode is shown from the authority state
            elif e.kind == 'label':
                labels[e.name] = e.status
            elif e.kind == 'host':
                hosts[e.name] = {'status': e.status, 'nodes': json.loads(e.detail or '[]')}
            elif e.kind == 'alternatives':
                alternatives[e.name] = json.loads(e.detail or '[]')
            else:
                groups.setdefault(e.kind, {})[e.name] = e.status
        with self.lock:
            self.model.on_situation({'system': m.system_status, 'groups': groups, 'pending_ids': pending,
                                     'labels': labels, 'hosts': hosts, 'alternatives': alternatives,
                                     'anticipations': [(a.name, a.threat, a.detail) for a in m.anticipations],
                                     'key_metrics': dict(zip(m.key_metric_names, m.key_metric_values)),
                                     'objective': m.active_objective, 'phase': m.phase})

    def _on_decision(self, m: DecisionRecord) -> None:
        with self.lock:
            self.model.on_decision({'decision_id': m.decision_id, 'adaptation_id': m.adaptation_id or m.trigger,
                                    'state': m.state, 'level': m.level_stamp, 'required': m.required_level,
                                    'reasons': list(m.reasons),
                                    'values': {v.value: v.change for v in m.value_changes},
                                    'label': m.label, 'mode': m.mode, 'host': m.host, 'nodes': list(m.nodes)})
            tag = ' [NOT-VERIFIED]' if m.label == NOT_VERIFIED else ''
            self._event(f'decision {m.decision_id} {m.adaptation_id or m.trigger}{tag}: {m.state}')

    def _on_advisory(self, m: Advisory) -> None:
        with self.lock:
            self.model.on_advisory({'text': m.text, 'severity': m.severity, 'level': m.level_stamp})

    # ------------------------------------------------------------------- service calls
    def call(self, client, request, describe: str) -> None:
        if not client.service_is_ready():
            self._event(f'{describe}: service {client.srv_name} not available')
            return
        future = client.call_async(request)

        def done(fut):
            try:
                res = fut.result()
                text = getattr(res, 'message', '') or json.dumps(
                    {k: getattr(res, k) for k in res.get_fields_and_field_types()})
                self._event(f'{describe}: {text}')
            except Exception as exc:  # pragma: no cover
                self._event(f'{describe}: error {exc}')
        future.add_done_callback(done)

    def set_level(self, target: int, confirmed: bool, reason: str) -> None:
        self.call(self.cli_level, SetLevel.Request(target_level=target, source=SOURCE_CONSOLE, confirmed=confirmed,
                                                   reason=reason), f'set level L{target}')

    def set_mode(self, target: str, confirmed: bool, reason: str) -> None:
        self.call(self.cli_mode, SetMode.Request(target_mode=target, source=SOURCE_CONSOLE, confirmed=confirmed,
                                                 reason=reason), f'set mode {target}')

    def confirm(self, decision_id: str, approved: bool) -> None:
        self.call(self.cli_confirm, ConfirmAdaptation.Request(decision_id=decision_id, approved=approved),
                  f'{"confirm" if approved else "reject"} {decision_id}')


# ===================================================================================== GUI
def run_gui(node: ConsoleRos) -> None:
    import tkinter as tk
    from tkinter import messagebox, ttk

    model = node.model
    root = tk.Tk()
    root.title('A3Sys Control Console')
    root.geometry('1150x760')

    banner = tk.Frame(root, height=96)
    banner.pack(fill='x')
    banner_text = tk.Label(banner, font=('Helvetica', 30, 'bold'), fg='white')
    banner_text.pack(side='left', padx=16, pady=8)
    banner_detail = tk.Label(banner, font=('Helvetica', 14), fg='white')
    banner_detail.pack(side='left', padx=16)
    ack_frame = tk.Frame(root, bg='#fff3cd')
    ack_label = tk.Label(ack_frame, font=('Helvetica', 14, 'bold'), bg='#fff3cd')
    ack_label.pack(side='left', padx=12, pady=6)
    tk.Button(ack_frame, text='Acknowledge', command=lambda: (model.acknowledge())).pack(side='right', padx=12)

    notebook = ttk.Notebook(root)
    notebook.pack(fill='both', expand=True)

    # Situation ----------------------------------------------------------------------
    sit = ttk.Frame(notebook)
    notebook.add(sit, text='Situation')
    sit_header = tk.Label(sit, anchor='w', font=('Helvetica', 12))
    sit_header.pack(fill='x', padx=8, pady=4)
    sit_tree = ttk.Treeview(sit, columns=('status',), height=24)
    sit_tree.heading('#0', text='Element')
    sit_tree.heading('status', text='Status')
    sit_tree.pack(fill='both', expand=True, padx=8, pady=4)

    # Subsystems (CN-06) -----------------------------------------------------------------
    sub = ttk.Frame(notebook)
    notebook.add(sub, text='Subsystems')
    sub_tree = ttk.Treeview(sub, columns=('status',), height=24)
    sub_tree.heading('#0', text='Subsystem')
    sub_tree.heading('status', text='Status')
    sub_tree.column('status', width=700)
    sub_tree.pack(fill='both', expand=True, padx=8, pady=4)

    # Configurations (CN-07) ---------------------------------------------------------------
    cfg = ttk.Frame(notebook)
    notebook.add(cfg, text='Configurations')
    cfg_header = tk.Label(cfg, anchor='w', font=('Helvetica', 12))
    cfg_header.pack(fill='x', padx=8, pady=4)
    cfg_tree = ttk.Treeview(cfg, columns=('label', 'quality', 'state', 'constraints', 'verdict'), height=24)
    for col, width in (('#0', 300), ('label', 120), ('quality', 70), ('state', 110), ('constraints', 360),
                       ('verdict', 110)):
        cfg_tree.heading(col, text=col if col != '#0' else 'function / design')
        cfg_tree.column(col, width=width)
    cfg_tree.pack(fill='both', expand=True, padx=8, pady=4)

    # Decisions ----------------------------------------------------------------------
    dec = ttk.Frame(notebook)
    notebook.add(dec, text='Decisions')
    dec_tree = ttk.Treeview(dec, columns=('adaptation', 'label', 'state', 'level', 'values', 'reasons'), height=20)
    for col, width in (('#0', 80), ('adaptation', 220), ('label', 110), ('state', 170), ('level', 50),
                       ('values', 200), ('reasons', 360)):
        dec_tree.heading(col, text=col if col != '#0' else 'id')
        dec_tree.column(col, width=width)
    dec_tree.pack(fill='both', expand=True, padx=8, pady=4)
    buttons = tk.Frame(dec)
    buttons.pack(fill='x')

    def selected_pending():
        sel = dec_tree.selection()
        return sel[0] if sel else None

    tk.Button(buttons, text='Confirm selected (L4)', command=lambda: selected_pending() and node.confirm(selected_pending(), True)).pack(side='left', padx=8, pady=4)
    tk.Button(buttons, text='Reject selected', command=lambda: selected_pending() and node.confirm(selected_pending(), False)).pack(side='left', padx=8)

    # Controls -----------------------------------------------------------------------
    ctl = ttk.Frame(notebook)
    notebook.add(ctl, text='Controls')
    raise_frame = tk.LabelFrame(ctl, text='Raise the level (within the ceiling, confirmed)')
    raise_frame.pack(fill='x', padx=8, pady=8)
    raise_buttons = {}
    for lvl in range(2, 6):
        def do_raise(target=lvl):
            if messagebox.askyesno('Confirm raise', f'Raise A3Sys to L{target} {LEVEL_NAMES[target]}?\n'
                                   f'Ceiling: L{model.ceiling} ({model.deployment})'):
                node.set_level(target, True, 'operator raise at the console')
        b = tk.Button(raise_frame, text=f'L{lvl} {LEVEL_NAMES[lvl]}', command=do_raise)
        b.pack(side='left', padx=6, pady=6)
        raise_buttons[lvl] = b
    lower_frame = tk.LabelFrame(ctl, text='Lower (one action)')
    lower_frame.pack(fill='x', padx=8, pady=8)
    tk.Button(lower_frame, text='LOWER TO L1 / DISABLE ADAPTATION', bg='#c62828', fg='white',
              font=('Helvetica', 14, 'bold'),
              command=lambda: node.set_level(1, False, 'operator lower at the console')).pack(side='left', padx=6, pady=6)
    for lvl in range(2, 5):
        tk.Button(lower_frame, text=f'to L{lvl}', command=lambda t=lvl: node.set_level(t, False, 'operator lower')).pack(side='left', padx=4)
    mode_frame = tk.LabelFrame(ctl, text='Adaptation mode (P-11): DYNAMIC within the highest mode, confirmed; '
                                         'STATIC at any time')
    mode_frame.pack(fill='x', padx=8, pady=8)

    def do_dynamic():
        if messagebox.askyesno('Confirm DYNAMIC mode',
                               'Allow NOT-VERIFIED dynamic assemblies (Table 10)?\n'
                               'L0-L2 advice only, L3 shadow only, L4 case-by-case confirmation, '
                               'L5 on A3Sys-M and A3Sys-S only.\n'
                               f'Highest mode of {model.deployment}: {model.max_mode}'):
            node.set_mode(DYNAMIC, True, 'operator selects DYNAMIC at the console')
    dynamic_button = tk.Button(mode_frame, text='DYNAMIC', command=do_dynamic)
    dynamic_button.pack(side='left', padx=6, pady=6)
    tk.Button(mode_frame, text='STATIC (VERIFIED configurations only)',
              command=lambda: node.set_mode(STATIC, False, 'operator selects STATIC at the console')).pack(
        side='left', padx=6)
    pre_frame = tk.LabelFrame(ctl, text='Pre-approve catalogue adaptations for this run (AU-11; VERIFIED only)')
    pre_frame.pack(fill='x', padx=8, pady=8)
    pre_entry = tk.Entry(pre_frame, width=80)
    pre_entry.insert(0, node.hints.get('pre_approve_hint', ''))
    pre_entry.pack(side='left', padx=6, pady=6)
    tk.Button(pre_frame, text='Pre-approve', command=lambda: node.call(
        node.cli_pre, PreApprove.Request(adaptation_ids=pre_entry.get().split()), 'pre-approve')).pack(side='left')
    replay_frame = tk.LabelFrame(ctl, text='L0 replay and readiness')
    replay_frame.pack(fill='x', padx=8, pady=8)
    replay_entry = tk.Entry(replay_frame, width=80)
    replay_entry.insert(0, os.path.expanduser('~/.ros/a3sys/'))
    replay_entry.pack(side='left', padx=6, pady=6)
    tk.Button(replay_frame, text='Start replay', command=lambda: node.call(
        node.cli_replay, StartReplay.Request(log_path=replay_entry.get()), 'replay')).pack(side='left')
    tk.Button(replay_frame, text='Readiness report', command=lambda: node.call(
        node.cli_ready, GetReadiness.Request(), 'readiness')).pack(side='left', padx=6)

    # Advisories and events ------------------------------------------------------------
    adv = ttk.Frame(notebook)
    notebook.add(adv, text='Advisories / events')
    adv_text = tk.Text(adv, height=30)
    adv_text.pack(fill='both', expand=True, padx=8, pady=4)

    # Scenarios (where fault injection is enabled: A3Sys-M, A3Sys-S; CN-08) ---------------
    scen = ttk.Frame(notebook)
    scen_added = [False]
    scen_id = tk.Entry(scen, width=10)
    scen_id.insert(0, node.hints.get('scenario_hint', ''))
    seed = tk.Entry(scen, width=6)
    seed.insert(0, '0')
    fault = tk.Entry(scen, width=30)
    fault.insert(0, node.hints.get('fault_hint', ''))
    for w, label in ((scen_id, 'Scenario'), (seed, 'Seed'), (fault, 'Fault id')):
        tk.Label(scen, text=label).pack(anchor='w', padx=8)
        w.pack(anchor='w', padx=8)
    tk.Button(scen, text='Select scenario', command=lambda: node.call(
        node.cli_scenario, SelectScenario.Request(scenario_id=scen_id.get(), seed=int(seed.get() or 0)),
        'scenario')).pack(anchor='w', padx=8, pady=6)
    tk.Button(scen, text='Inject fault', command=lambda: node.call(
        node.cli_fault, InjectFault.Request(fault_id=fault.get()), 'inject fault')).pack(anchor='w', padx=8)
    tk.Label(scen, justify='left', text=(node.hints.get('fault_help', '') + '\n' if node.hints.get('fault_help') else '') +
             'A3Sys faults: a3sys:a3sys_internal, a3sys:defective_decision, a3sys:stale_bus.').pack(
        anchor='w', padx=8, pady=8)

    flash = [False]

    def refresh():
        now = node.now()
        with node.lock:
            b = model.banner(now)
            flash[0] = not flash[0]
            announcement = model.pending_announcement()
            colour = b.colour if not (announcement and flash[0]) else '#ffd54f'
            banner.configure(bg=colour)
            banner_text.configure(text=b.text, bg=colour)
            banner_detail.configure(text=b.detail, bg=colour)
            if announcement:
                mode_change = announcement.get('mode_from') != announcement.get('mode_to')
                ack_label.configure(text=f'Level change: L{announcement["from"]} -> L{announcement["to"]}'
                                         f'{" FAULT" if announcement["fault"] else ""}'
                                         f'{"  Mode " + announcement["mode_from"] + " -> " + announcement["mode_to"] if mode_change else ""}'
                                         f' ({announcement["reason"]})')
                ack_frame.pack(fill='x', after=banner)
            else:
                ack_frame.pack_forget()
            allowed = set(model.raise_targets())
            for lvl, btn in raise_buttons.items():
                btn.configure(state='normal' if lvl in allowed else 'disabled')
            dynamic_button.configure(state='normal' if DYNAMIC in model.mode_targets() else 'disabled')
            if model.scenario_panel() and not scen_added[0]:
                notebook.add(scen, text='Scenarios (fault injection)')
                scen_added[0] = True
            elif not model.scenario_panel() and scen_added[0]:
                notebook.forget(scen)
                scen_added[0] = False
            subsystems = model.subsystems()
            sub_tree.delete(*sub_tree.get_children())
            hosts = sub_tree.insert('', 'end', text='companion computers', open=True)
            for host, info in sorted(subsystems['hosts'].items()):
                sub_tree.insert(hosts, 'end', text=host,
                                values=(f'{info["status"]}  nodes: {", ".join(info["nodes"]) or "-"}',))
            fss = sub_tree.insert('', 'end', text='FCS failsafes', open=True)
            for f in subsystems['failsafes']:
                sub_tree.insert(fss, 'end', text=f['name'], values=(('THREAT  ' if f['threat'] else 'ok  ') + f['detail'],))
            for kind in ('component', 'function'):
                parent = sub_tree.insert('', 'end', text=kind, open=False)
                for name, status in sorted(model.situation.get('groups', {}).get(kind, {}).items()):
                    sub_tree.insert(parent, 'end', text=name, values=(status,))
            nv = model.not_verified_in_use()
            cfg_header.configure(text=f'Mode {model.mode}   NOT-VERIFIED in use: {", ".join(nv) if nv else "none"}')
            cfg_tree.delete(*cfg_tree.get_children())
            for c in model.configurations():
                parent = cfg_tree.insert('', 'end', text=f'{c["function"]}: {c["in_use"]}', open=True,
                                         values=(c['label'], '', 'in use', '', ''))
                for a in c['alternatives']:
                    hard = a.get('hard_constraints', {})
                    failed = [k for k, v in hard.items() if not v]
                    constraints = ('all satisfied' if hard and not failed else
                                   ('violated: ' + ', '.join(failed) if failed else ''))
                    cfg_tree.insert(parent, 'end', text=a['design'],
                                    values=(a.get('label', ''), f'{a.get("quality", 0.0):.2f}',
                                            a.get('state', 'feasible' if a.get('feasible') else 'infeasible'),
                                            constraints, a.get('verdict', '')))
            s = model.situation
            metrics = '   '.join(f'{k} {v:.4g}' for k, v in s.get('key_metrics', {}).items())
            sit_header.configure(text=f'System {s.get("system", "?")}   objective {s.get("objective", "")}   '
                                      f'phase {s.get("phase", "")}   {metrics}')
            sit_tree.delete(*sit_tree.get_children())
            for kind, items in sorted(s.get('groups', {}).items()):
                parent = sit_tree.insert('', 'end', text=kind, open=kind in ('function', 'objective', 'value'))
                for name, status in sorted(items.items()):
                    sit_tree.insert(parent, 'end', text=name, values=(status,))
            ant = sit_tree.insert('', 'end', text='anticipations', open=True)
            for name, threat, detail in s.get('anticipations', []):
                sit_tree.insert(ant, 'end', text=name, values=(('THREAT  ' if threat else 'ok  ') + detail,))
            dec_tree.delete(*dec_tree.get_children())
            for did, d in sorted(model.decisions.items(), reverse=True)[:200]:
                values = ', '.join(f'{k} {v.lower()}' for k, v in d['values'].items())
                dec_tree.insert('', 'end', iid=did, text=did, values=(d['adaptation_id'], d.get('label', ''), d['state'],
                                                                       f'L{d["level"]}', values,
                                                                       ' | '.join(d['reasons'][:3])))
            adv_text.delete('1.0', 'end')
            for a in model.advisories[-60:]:
                adv_text.insert('end', f'[L{a["level"]} {a["severity"]}] {a["text"]}\n')
            adv_text.insert('end', '\n--- events ---\n' + '\n'.join(node.events[-80:]))
        root.after(300, refresh)

    refresh()
    root.protocol('WM_DELETE_WINDOW', root.destroy)
    root.mainloop()


def run_headless(node: ConsoleRos, duration: float) -> None:
    end = time.monotonic() + duration if duration > 0 else float('inf')
    shown = 0
    while rclpy.ok() and time.monotonic() < end:
        with node.lock:
            b = node.model.banner(node.now())
            print(f'[A3SYS CONSOLE] {b.text} | {b.detail}', flush=True)
            for e in node.events[shown:]:
                print(f'   {e}', flush=True)
            shown = len(node.events)
            node.model.announcements.clear()
        time.sleep(2.0)


def main(args=None) -> int:
    parser = argparse.ArgumentParser(description='A3Sys Control Console')
    parser.add_argument('--headless', action='store_true', help='print the banner and events, no GUI')
    parser.add_argument('--duration', type=float, default=0.0, help='headless run time in s (0 = forever)')
    argv = list(args) if args is not None else sys.argv
    known, ros_args = parser.parse_known_args(argv[1:])
    rclpy.init(args=argv[:1] + ros_args)
    node = ConsoleRos(ConsoleModel())
    executor = MultiThreadedExecutor(num_threads=2)
    executor.add_node(node)
    spinner = threading.Thread(target=executor.spin, daemon=True)
    spinner.start()
    try:
        if known.headless or not os.environ.get('DISPLAY'):
            if not known.headless:
                print('no DISPLAY: running the console headless', flush=True)
            run_headless(node, known.duration)
        else:
            run_gui(node)
    except KeyboardInterrupt:
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
