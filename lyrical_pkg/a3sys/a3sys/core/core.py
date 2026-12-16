# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3 b major elements, Figure 3, Figure 6; P-4, P-5, P-11; C-23) /
#           SysML A3SysArchitecture::Core::A3SysCore, A3SysBehavior::Lifecycle::A3SysLifecycle
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The A3Sys core, independent of ROS and of the supervised system (DP-01).

The ROS 2 nodes (a3sys.ros) and the headless harness (a3sys_mockups.harness) both use this
class; they differ only in the clock, the transports of the effect points and the bus. What is
specific to the supervised system (observation, evaluation, reconfiguration transports) comes
from the application named in the deployment configuration (a3sys.core.application).
"""
import json
from typing import Callable, Dict, List, Optional, Tuple

from .application import load_application
from .authority import SOURCE_AUTOMATIC, SOURCE_CONSOLE, AuthorityManager
from .catalogue import ADVISED, EXECUTE_ACTIVE, EXECUTE_SHADOW, NODE_KINDS, PENDING, WOULD_HAVE, Catalogue
from .config import DeploymentConfiguration
from .dynamic import (ConfigurationGenerator, ConfigurationVerifier, RecordedGenerator, RecordedVerifier,
                      load_generator, load_verifier)
from .effects import (AdvisoryReporter, ConsoleGateway, EffectRefused, GcsBridge,
                      HardwareReconfigurator, Logger, ObjectiveMissionClient,
                      ReconfigurationExecutor)
from .levels import NOT_VERIFIED, STATIC, AuthorityState, AuthorityView, Level, level_label
from .metacontroller import (EXECUTED, EXPIRED, NO_ALTERNATIVE, REFUSED, SHADOW_EXECUTED,
                             Decision, Metacontroller)
from .owl import check_consistency
from .recorder import Recorder, read_log
from .selfmodel import ApplicationModel, ModelError, Observations, SelfModel

FAILED = 'FAILED'
MISSION_KINDS = {'CHANGE_OBJECTIVE': 'SET_OBJECTIVE', 'SET_PARAMETERS': 'SET_PARAMETERS',
                 'REQUEST_REPLAN': 'REPLAN'}


class A3SysCore:
    def __init__(self, config: DeploymentConfiguration, clock: Callable[[], float],
                 transports: Optional[Dict[str, Dict[str, Callable]]] = None,
                 recorder: Optional[Recorder] = None, replay: bool = False,
                 local_bus: bool = True, generator: Optional[ConfigurationGenerator] = None,
                 verifier: Optional[ConfigurationVerifier] = None):
        self.config = config
        self.clock = clock
        self.replay_mode = replay
        self.recorder = recorder
        self.model = ApplicationModel.load(config.application_model_path, config.deployment)
        self.catalogue = Catalogue.load(config.catalogue_path, self.model)
        self.selfmodel = SelfModel(self.model)
        self.application = load_application(config.application, self.model, config)
        self.application.bind(self.selfmodel.observers)
        self.application.log = self._log
        # Configuration generator and verifier (AD-15, AD-16): those of the deployment
        # configuration, or mockups injected by A3Sys-M (method MOCK).
        self.metacontroller = Metacontroller(
            self.selfmodel, self.catalogue, self.application,
            config.shadow_stack_available, config.confirmation_timeout_s,
            deployment=config.deployment, ceiling=config.ceiling,
            generator=generator or load_generator(config.generator),
            verifier=verifier or load_verifier(config.verifier),
            max_candidates=config.generator.max_candidates,
            generation_budget_s=config.generator.time_budget_s,
            verification_budget_s=config.verifier.time_budget_s,
            verification_horizon_s=config.verifier.horizon_s)
        self.metacontroller.log = self._log
        self.authority = AuthorityManager(config, clock, replay=replay, log=self._log,
                                          application=self.application.name)
        self.authority.set_phase_roles(self.model.phase_roles)
        t = dict(transports or {})
        t.update(self.application.transports())

        def view() -> AuthorityView:
            return AuthorityView(stale_after_s=config.stale_after_s)

        common = dict(clock=clock, log=self._log, violation=self._violation)
        self.logger = Logger(view(), transport=t.get('logger'),
                             sink=recorder.write if recorder else None, **common)
        self.console = ConsoleGateway(view(), transport=t.get('console'), **common)
        self.advisory = AdvisoryReporter(view(), transport=t.get('advisory'), **common)
        self.gcs = GcsBridge(view(), transport=t.get('gcs'), **common)
        self.reconfig = ReconfigurationExecutor(view(), transport=t.get('reconfig'), **common)
        self.hardware = HardwareReconfigurator(view(), transport=t.get('hardware'),
                                               switchable_nodes=config.switchable_nodes, **common)
        self.objective = ObjectiveMissionClient(view(), transport=t.get('objective'),
                                                command_path_connected=config.fms_command_path_connected,
                                                **common)
        self.effect_points = [self.logger, self.console, self.advisory, self.gcs, self.reconfig,
                              self.hardware, self.objective]
        for ep in self.effect_points:
            self.authority.add_interface_hooks(ep.on_level_activate, ep.on_level_deactivate)
        self.local_bus = local_bus
        self.bus_suspended_until = float('-inf')
        if local_bus:
            self.authority.add_announce_hook(self.deliver_authority)
        self.authority.add_announce_hook(self._on_announced)
        self._internal_fault_pending = False
        self._fault_reported = False
        self._last_summary = float('-inf')
        self.summary_period_s = float(config.extra.get('summary_period_s', 5.0))
        self.history: List[Decision] = []
        self.advisories: List[dict] = []
        self.started = False

    # ------------------------------------------------------------------------- start-up
    def start(self) -> Tuple[bool, str]:
        """Start-up checks (SA-03) then activate the initial level (A3SysLifecycle)."""
        self.authority.start()
        self._log('lifecycle', {'event': 'configuring', 'configuration': self.config.summary(),
                                'model': self.model.name, 'catalogue': self.catalogue.name})
        try:
            ok, message = check_consistency(self.model, self.catalogue, self.config.reasoner,
                                            required=not self.replay_mode)
        except ModelError as exc:
            self.authority.enter_fault(f'inconsistent self-model: {exc}')
            return False, str(exc)
        self._log('lifecycle', {'event': 'running', 'consistency': message,
                                'level': self.authority.level.name, 'ceiling': self.config.ceiling.name})
        self.started = True
        return True, message

    # ------------------------------------------------------------------------------- bus
    def deliver_authority(self, state: AuthorityState) -> None:
        """Local authority bus (headless harness); ROS nodes deliver from the topic instead."""
        if self.clock() < self.bus_suspended_until:
            return
        for ep in self.effect_points:
            ep.view.update(state, self.clock())

    def receive_authority(self, state: AuthorityState) -> None:
        for ep in self.effect_points:
            ep.view.update(state, self.clock())

    def heartbeat(self) -> AuthorityState:
        self.authority.check_console()
        return self.authority.heartbeat()

    def _on_announced(self, state: AuthorityState) -> None:
        if state.fault and not self._fault_reported:
            # P-4: the stack is left in the configuration in use; report whether it is VERIFIED
            self._fault_reported = True
            for stack in ('active', 'shadow'):
                labels = self.selfmodel.configuration_labels(stack)
                self._log('configuration_in_use', {
                    'stack': stack, 'configuration': dict(self.selfmodel.configuration[stack]),
                    'labels': labels,
                    'not_verified': sorted(f for f, label in labels.items() if label == NOT_VERIFIED)})
        if state.mode == STATIC and self.metacontroller.pending:
            # a NOT-VERIFIED proposal cannot survive a fall to STATIC (P-11, Table 10)
            for did, (d, _) in list(self.metacontroller.pending.items()):
                if d.label == NOT_VERIFIED:
                    self.metacontroller.pending.pop(did)
                    d.state = EXPIRED
                    d.reasons.append('adaptation mode STATIC: NOT-VERIFIED proposals withdrawn')
                    self._log('console_event', {'event': 'cancel_pending', 'decision_id': did})
                    self._report_decision(d)
        if (state.level < Level.L4 or state.fault) and self.metacontroller.pending:
            for d in self.metacontroller.cancel_pending('level lowered below L4' if not state.fault else 'fault',
                                                       self.clock()):
                self._log('console_event', {'event': 'cancel_pending', 'decision_id': d.decision_id})
                self._report_decision(d)

    # ----------------------------------------------------------------------------- logging
    def _log(self, category: str, payload: dict) -> None:
        logger = getattr(self, 'logger', None)
        if logger is not None:
            logger.record(category, payload)

    def _violation(self, effect_point: str, detail: str) -> None:
        self.authority.report_violation(effect_point, detail)

    # ------------------------------------------------------------------------------- cycle
    def cycle(self) -> Optional[object]:
        """One reasoning period (AutonomicCycle)."""
        now = self.clock()
        obs = self.selfmodel.observations
        self.authority.set_soi_phase(str(obs.mission.get('phase', 'UNKNOWN')))
        level = self.authority.level
        fault = self.authority.fault
        mode = self.authority.mode
        snapshot = obs.snapshot()
        configuration = json.loads(json.dumps(self.selfmodel.configuration))
        parameters = json.loads(json.dumps(self.selfmodel.parameters))
        try:
            if self._internal_fault_pending:
                self._internal_fault_pending = False
                raise RuntimeError('injected reasoner exception (S9)')
            result = self.metacontroller.cycle(now, level, fault, mode)
        except Exception as exc:  # P-4: fail silent
            self.authority.enter_fault(f'{type(exc).__name__}: {exc}')
            self._log('cycle_error', {'error': str(exc)})
            return None
        proposals = [{'decision_id': d.decision_id, 'adaptation_id': d.adaptation_id,
                      'state': d.state, 'trigger': d.trigger} for d in result.decisions]
        for d in result.decisions:
            self._handle(d)
        self._log('cycle', {'snapshot': snapshot, 'configuration': configuration,
                            'parameters': parameters, 'cycle_level': int(level), 'fault': fault,
                            'mode': mode,
                            'runtime_designs': json.loads(json.dumps(self.selfmodel.runtime_designs)),
                            'pre_approved': sorted(self.metacontroller.pre_approved),
                            'proposals': proposals,
                            'outcomes': {d.decision_id: d.state for d in result.decisions}})
        self._report(result)
        return result

    def _handle(self, d: Decision) -> None:
        if d.state in (EXECUTE_ACTIVE, EXECUTE_SHADOW):
            self._execute(d)
        self.history.append(d)
        self._report_decision(d)

    def _execute(self, d: Decision) -> None:
        ad = self.metacontroller.adaptation(d.adaptation_id) if d.adaptation_id else None
        case_by_case = d.confirmed and not d.pre_approved
        try:
            if ad is not None and ad.target == 'STACK' and ad.kind in NODE_KINDS:
                result = self.reconfig.migrate(d.stack or 'active', ad.nodes, ad.host, d.confirmed,
                                               d.decision_id, d.label, case_by_case)
            elif ad is not None and ad.target == 'STACK':
                result = self.reconfig.reconfigure(d.stack or 'active', ad.function, d.design, d.params,
                                                   d.confirmed, d.decision_id, d.label, case_by_case)
            elif ad is not None and ad.target == 'HARDWARE':
                result = self.hardware.switch(d.node or ad.node, True, ad.kind == 'POWER_CYCLE_NODE',
                                              d.confirmed, d.decision_id)
            else:
                kind = MISSION_KINDS.get(d.kind, 'SET_OBJECTIVE')
                argument = d.objective or (json.dumps(d.params, sort_keys=True) if d.params else d.argument)
                result = self.objective.request(kind, argument, d.decision_id)
            if result is False:
                d.state = FAILED
                d.reasons.append('the receiving system reported failure')
            else:
                d.state = SHADOW_EXECUTED if d.stack == 'shadow' else EXECUTED
                self.metacontroller.on_executed(d)
        except EffectRefused as exc:
            d.state = REFUSED
            d.reasons.append(f'refused by the effect point guard: {exc}')

    def _report_decision(self, d: Decision) -> None:
        record = d.to_dict()
        self._log('decision', record)
        level = self.authority.level
        if self.authority.fault or self.replay_mode:
            return
        if level >= Level.L1:
            self.console.decision(record)
        if level >= Level.L2 and d.state in (ADVISED, PENDING, EXECUTED, SHADOW_EXECUTED,
                                              NO_ALTERNATIVE, REFUSED):
            verb = {ADVISED: 'recommends', PENDING: 'requests confirmation for',
                    EXECUTED: 'executed', SHADOW_EXECUTED: 'applied in the shadow stack',
                    NO_ALTERNATIVE: 'found no adaptation for', REFUSED: 'was refused'}[d.state]
            what = d.adaptation_id or d.trigger
            if d.label == NOT_VERIFIED:
                what = f'{what} [NOT-VERIFIED]'
            changes = ', '.join(f'{v} {c.lower()}' for v, c in d.value_changes.items())
            text = f'A3Sys {verb} {what}' + (f' ({changes})' if changes else '') + \
                   (f': {d.reasons[0]}' if d.reasons else '')
            severity = 'WARNING' if d.state in (NO_ALTERNATIVE, REFUSED) else 'CAUTION'
            try:
                advisory = self.advisory.advise(text, d.decision_id, severity)
                self.advisories.append(advisory)
                self.gcs.forward('advisory', advisory)
            except EffectRefused:
                pass    # the guard has logged the violation and lowered the level (AU-07)

    def _report(self, result) -> None:
        if self.authority.fault or self.replay_mode:
            return
        level = self.authority.level
        sit = result.situation
        metrics = sit.metrics
        update = {
            'system_status': sit.system,
            'components': sit.components, 'functions': sit.functions,
            'requirements': sit.requirements, 'objectives': sit.objectives, 'values': sit.values,
            'anticipations': result.anticipations,
            'key_metrics': {name: float(metrics[name]) for name in self.application.key_metrics()
                            if isinstance(metrics.get(name), (int, float))},
            'active_objective': str(self.selfmodel.observations.mission.get('objective', '')),
            'phase': str(self.selfmodel.observations.mission.get('phase', '')),
            'configuration': self.selfmodel.configuration,
            'pending': [d.to_dict() for d, _ in self.metacontroller.pending.values()],
            # v3: mode, labels, hosts, failsafes and alternatives (CN-06, CN-07)
            'mode': self.authority.mode,
            'configuration_labels': {s: self.selfmodel.configuration_labels(s) for s in ('active', 'shadow')},
            'hosts': {h: {'status': sit.components.get(h, 'UNKNOWN'),
                          'nodes': sorted(n for n in self.model.components if self.selfmodel.host_of(n) == h)}
                      for h in self.model.hosts()},
            'alternatives': self.alternatives(sit),
        }
        if level >= Level.L1:
            self.console.situation(update)
        now = self.clock()
        if level >= Level.L2 and now - self._last_summary >= self.summary_period_s:
            self._last_summary = now
            affected = sit.affected()
            text = (f'{level_label(level)}; system {sit.system}; '
                    f'affected functions: {", ".join(affected["functions"]) or "none"}; '
                    f'objectives: {", ".join(affected["objectives"]) or "nominal"}')
            try:
                summary = self.advisory.summary(text, sit.system)
                self.gcs.forward('summary', summary)
            except EffectRefused:
                pass    # e.g. a stale authority bus: the guard has logged it and lowered the level (AU-07)

    # ---------------------------------------------------------------------- console commands
    def request_level(self, target: int, source: int, confirmed: bool, reason: str = '') -> Tuple[bool, str]:
        target = Level(target)
        if target > self.authority.level:
            return self.authority.request_raise(target, source, confirmed, reason)
        return self.authority.request_lower(target, source, reason)

    def lower(self, target: int, source: int, reason: str = '') -> Tuple[bool, str]:
        return self.authority.request_lower(target, source, reason)

    def console_heartbeat(self) -> None:
        self.authority.console_heartbeat()

    def confirm(self, decision_id: str, approved: bool) -> Tuple[bool, str]:
        now = self.clock()
        self._log('console_event', {'event': 'confirm', 'decision_id': decision_id, 'approved': approved})
        decision = self.metacontroller.confirm(decision_id, approved, now)
        if decision is None:
            return False, f'no pending decision {decision_id}'
        if approved:
            self._execute(decision)
        self._report_decision(decision)
        return True, f'{decision_id} {decision.state}'

    def request_mode(self, target: str, source: int, confirmed: bool, reason: str = '') -> Tuple[bool, str]:
        """Adaptation mode (P-11, AU-13): DYNAMIC only from the console, confirmed, within the
        highest mode of the deployment; STATIC by anyone."""
        return self.authority.request_mode(target, source, confirmed, reason)

    def alternatives(self, sit) -> Dict[str, List[dict]]:
        """Feasible alternatives per function with label, value and checks (CN-07)."""
        out: Dict[str, List[dict]] = {}
        for fname, spec in self.model.functions.items():
            current = self.selfmodel.configuration['active'].get(fname)
            rows = []
            for dname, dspec in spec['designs'].items():
                rows.append({'design': dname, 'label': 'VERIFIED', 'quality': float(dspec.get('quality', 0.0)),
                             'in_use': dname == current,
                             'feasible': not self.selfmodel.design_missing(fname, dname, sit.components)})
            for record in self.metacontroller.runtime.records.values():
                a = record.assembly
                if a.function != fname:
                    continue
                rows.append({'design': a.design, 'label': NOT_VERIFIED, 'quality': a.quality,
                             'in_use': a.design == current, 'assembly': a.id, 'state': record.state,
                             'feasible': record.state in ('CANDIDATE', 'SELECTED', 'EXECUTED'),
                             'hard_constraints': dict(record.hard_constraints),
                             'verdict': record.evidence[-1].verdict if record.evidence else ''})
            out[fname] = rows
        return out

    def runtime_ontology(self) -> dict:
        """The run-time ontology of the run (P-5, P-11): saved with the run."""
        return self.metacontroller.runtime.to_dict()

    def save_runtime_ontology(self, path: str) -> str:
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(self.runtime_ontology(), handle, indent=2, sort_keys=True)
        self._log('runtime_ontology', {'event': 'saved', 'path': path,
                                       'assemblies': len(self.metacontroller.runtime.records)})
        return path

    def ground_truth(self, fault_id: str, source: str = 'world', detail: str = '') -> None:
        """Log an injected fault as ground truth (P-5, C-23, PF-06), whatever it is injected into."""
        self._log('ground_truth', {'fault_id': fault_id, 'source': source, 'detail': detail,
                                   'deployment': self.config.deployment})

    def pre_approve(self, ids: List[str]) -> List[str]:
        accepted = self.metacontroller.pre_approve(ids)
        self._log('console_event', {'event': 'pre_approve', 'requested': ids, 'accepted': accepted})
        return accepted

    def update_stack_configuration(self, stack: str, configuration: Dict[str, str], params: Dict) -> None:
        if stack in self.selfmodel.configuration:
            self.selfmodel.configuration[stack].update(configuration)
            self.selfmodel.parameters[stack] = dict(params)

    # -------------------------------------------------------------------------- services
    def readiness(self) -> dict:
        result = self.metacontroller.last
        if result is None:
            result = self.metacontroller.cycle(self.clock(), Level.L1)
        report = self.selfmodel.readiness(self.config.ceiling.name, self.clock())
        report.update(self.application.readiness(result.situation, result.situation.metrics))
        report['deployment'] = self.config.deployment
        report['level'] = self.authority.level.name
        self._log('readiness', report)
        return report

    def validate_trajectory(self, xs, ys, speed_mps: float) -> Tuple[bool, str, List[str], int]:
        result = self.metacontroller.last
        if result is None:
            result = self.metacontroller.cycle(self.clock(), Level.L1)
        answer = self.application.validate_trajectory(xs, ys, speed_mps, result.situation,
                                                      self.selfmodel.observations)
        if answer is None:
            answer = (False, 'not_provided',
                      [f'trajectory validation is not provided by application {self.application.name}'])
        valid, binding, reasons = answer
        level = self.logger.level_stamp()
        self._log('trajectory_validation', {'valid': valid, 'binding': binding, 'reasons': reasons})
        return valid, binding, reasons, int(level)

    # ---------------------------------------------------------------- fault injection (M)
    def inject_fault(self, fault_id: str) -> Tuple[bool, str]:
        if not self.config.allow_fault_injection:
            return False, 'fault injection not allowed in this deployment'
        self._log('fault_injection', {'fault_id': fault_id})
        self.ground_truth(fault_id, 'a3sys')
        if fault_id == 'a3sys_internal':
            self._internal_fault_pending = True
            return True, 'reasoner exception at the next cycle'
        if fault_id == 'inconsistent_model':
            self.authority.enter_fault('injected inconsistent self-model')
            return True, 'fault'
        if fault_id == 'stale_bus':
            self.bus_suspended_until = self.clock() + 3 * self.config.stale_after_s
            return True, 'authority bus suspended'
        if fault_id == 'defective_decision':
            # A defective decision bypasses the admissibility check of the metacontroller: the
            # objective client's own guard must refuse it unless the level is L5 (S13).
            self.metacontroller.counter += 1
            d = Decision(decision_id=f'D{self.metacontroller.counter:05d}', adaptation_id='',
                         kind='CHANGE_OBJECTIVE', target='MISSION', required_level=int(Level.L5),
                         state=EXECUTE_ACTIVE, trigger='fault_injection:defective_decision',
                         level=int(self.authority.level), t=self.clock(),
                         objective=self.application.default_fallback_objective(),
                         reasons=['injected defective decision (S13)'])
            self._execute(d)
            self.history.append(d)
            self._report_decision(d)
            return True, d.state
        return False, f'unknown A3Sys fault {fault_id}'


# ------------------------------------------------------------------------------------ replay
class ReplayClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def replay_log(config: DeploymentConfiguration, log_path: str,
               recorder: Optional[Recorder] = None) -> Dict[str, int]:
    """L0 replay (S10, PF-05): reproduce the decisions of a recorded run with the same release."""
    clock = ReplayClock()
    # Dynamic assemblies and verdicts are replayed from the log, not generated again (P-5):
    # a mock generator or verifier of the run need not exist at replay time.
    assemblies, verdicts = [], []
    for record in read_log(log_path):
        payload = record.get('payload', {})
        if record.get('category') == 'assembly' and payload.get('event') == 'generated':
            assemblies.append(payload)
        elif record.get('category') == 'verification':
            verdicts.append(payload)
    core = A3SysCore(config, clock, recorder=recorder, replay=True,
                     generator=RecordedGenerator(assemblies), verifier=RecordedVerifier(verdicts))
    core.start()
    mc = core.metacontroller
    cycles = reproduced = differing = 0
    differences: List[str] = []
    for record in read_log(log_path):
        clock.t = float(record.get('t', clock.t))
        category = record.get('category')
        payload = record.get('payload', {})
        if category == 'console_event':
            event = payload.get('event')
            if event == 'pre_approve':
                mc.pre_approve(payload.get('requested', []))
            elif event == 'confirm':
                d = mc.confirm(payload['decision_id'], bool(payload['approved']), clock.t)
                if d is not None and payload.get('approved'):
                    mc.on_executed(d)
            elif event == 'cancel_pending':
                mc.cancel_pending('replayed cancellation', clock.t)
            continue
        if category != 'cycle':
            continue
        cycles += 1
        core.selfmodel.observations.__dict__.update(Observations.from_snapshot(payload['snapshot']).__dict__)
        core.selfmodel.configuration = payload['configuration']
        core.selfmodel.parameters = payload['parameters']
        core.selfmodel.runtime_designs = payload.get('runtime_designs', {}) or {}
        result = mc.cycle(clock.t, Level(payload['cycle_level']), bool(payload.get('fault')),
                          payload.get('mode', STATIC))
        mine = [{'decision_id': d.decision_id, 'adaptation_id': d.adaptation_id, 'state': d.state,
                 'trigger': d.trigger} for d in result.decisions]
        if mine == payload['proposals']:
            reproduced += len(mine)
        else:
            differing += max(len(mine), len(payload['proposals']))
            differences.append(f't={clock.t}: replay {mine} vs log {payload["proposals"]}')
        outcomes = payload.get('outcomes', {})
        for d in result.decisions:
            if outcomes.get(d.decision_id) in (EXECUTED, SHADOW_EXECUTED):
                mc.on_executed(d)
        core.logger.record('replay_cycle', {'t': clock.t, 'decisions': mine})
    summary = {'cycles': cycles, 'reproduced': reproduced, 'differing': differing}
    core.logger.record('replay_summary', dict(summary, differences=differences[:20]))
    return summary
