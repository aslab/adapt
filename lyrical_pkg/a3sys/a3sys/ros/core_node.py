# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3, 5.3.1, 5.3.3; Figure 6; P-11, C-22, SA-12) / SysML
#           A3SysArchitecture::Core
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""ROS 2 runtime of the A3Sys core (executable a3sys_core).

One process, several nodes:
  a3sys_core                  generic observers (subscriptions), metacontroller cycle, authority
                              manager, services (set_level, set_mode, confirm, pre_approve,
                              validate_trajectory, readiness, start_replay, inject_fault), the host
                              status of the companion computers (/a3sys/in/host_status), and the
                              application's ROS adapter (its own inputs and services)
  a3sys_<effect point>        one node per effect point. Each subscribes to /a3sys/authority itself
                              and keeps its own view of the level, which its guard checks before
                              acting. Its publishers / clients exist only while the level permits
                              them: created on raise BEFORE the level is announced, destroyed on
                              lower BEFORE the level is announced (AU-06).

Parameters: config_package (the application package that holds config/, e.g. a3sys_airship) or
config_root (a config directory), and deployment (a configuration in config/deployments/).
"""
import json
import os
import sys
import threading
from typing import Callable, Dict, List, Tuple

import rclpy
from a3sys_interfaces.msg import (A3SysSummary, Advisory, AuthorityState, DecisionRecord,
                                  HostStatus, LevelChange, LogRecord, MissionState, SituationUpdate,
                                  StackConfiguration)
from a3sys_interfaces.srv import (CommandPath, ConfirmAdaptation, GetReadiness, InjectFault,
                                  MigrateNodes, PreApprove, Reconfigure, SetLevel, SetMode,
                                  StartReplay, SwitchLoad, ValidateTrajectory)
from diagnostic_msgs.msg import DiagnosticArray
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSProfile, QoSReliabilityPolicy
from std_msgs.msg import Empty

from a3sys.core.application import ApplicationError, load_class
from a3sys.core.config import ConfigurationError, load_configuration
from a3sys.core.core import A3SysCore, replay_log
from a3sys.core.effects import EffectPoint
from a3sys.core.levels import Level
from a3sys.core.recorder import Recorder

from .application import RosApplicationAdapter
from .conversions import (advisory_to_msg, authority_from_msg, authority_to_msg, decision_to_msg,
                          log_to_msg, situation_to_msg, summary_to_msg)

AUTHORITY_QOS = QoSProfile(depth=10, reliability=QoSReliabilityPolicy.RELIABLE,
                           durability=QoSDurabilityPolicy.VOLATILE)
TOPIC_AUTHORITY = '/a3sys/authority'


def package_config_root(package: str) -> str:
    """config/ of an installed application package (e.g. a3sys_airship)."""
    from ament_index_python.packages import PackageNotFoundError, get_package_share_directory
    try:
        return os.path.join(get_package_share_directory(package), 'config')
    except PackageNotFoundError as exc:
        raise ConfigurationError(f'application package {package!r} not installed') from exc


def resolve_config_root(config_root: str, config_package: str) -> str:
    if config_root:
        return config_root
    if config_package:
        return package_config_root(config_package)
    raise ConfigurationError('no configuration: set the parameter config_package (application package, '
                             'e.g. a3sys_airship) or config_root')


def load_ros_adapter(spec: str, node: Node, core, lock) -> RosApplicationAdapter:
    if not spec:
        return RosApplicationAdapter(node, core, lock)
    cls = load_class(spec, 'ros_adapter')
    if not (isinstance(cls, type) and issubclass(cls, RosApplicationAdapter)):
        raise ApplicationError(f'ros_adapter {spec!r} is not a subclass of a3sys.ros.application.RosApplicationAdapter')
    return cls(node, core, lock)


class EffectPointNode(Node):
    """ROS shell of one effect point: own authority subscription, level-dependent entities."""

    def __init__(self, node_name: str, ep: EffectPoint,
                 make_entities: Callable[[Node], Tuple[Dict[str, Callable], List[object]]],
                 always_active: bool = False):
        super().__init__(node_name)
        self.ep = ep
        self._make = make_entities
        self._entities: List[object] = []
        self.create_subscription(AuthorityState, TOPIC_AUTHORITY, self._on_authority, AUTHORITY_QOS)
        if always_active:
            self._create()

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def _on_authority(self, msg: AuthorityState) -> None:
        self.ep.view.update(authority_from_msg(msg), self.now())

    def _create(self) -> None:
        transport, entities = self._make(self)
        self.ep._transport.update(transport)
        self._entities = entities

    def activate(self, level: Level) -> None:
        if level >= self.ep.required_level and not self._entities:
            self._create()
            self.get_logger().info(f'interfaces activated at {Level(level).name}')

    def deactivate(self, level: Level) -> None:
        if level < self.ep.required_level and self._entities:
            self.ep._transport.clear()
            for entity in self._entities:
                if hasattr(entity, 'srv_name'):
                    self.destroy_client(entity)
                else:
                    self.destroy_publisher(entity)
            self._entities = []
            self.get_logger().info(f'interfaces deactivated at {Level(level).name}')


class A3SysCoreNode(Node):
    def __init__(self):
        super().__init__('a3sys_core')
        self.declare_parameter('deployment', '')
        self.declare_parameter('config_package', '')
        self.declare_parameter('config_root', '')
        self.declare_parameter('log_dir', '')
        deployment = self.get_parameter('deployment').value
        if not deployment:
            raise ConfigurationError('no deployment: set the parameter deployment')
        root = resolve_config_root(self.get_parameter('config_root').value,
                                   self.get_parameter('config_package').value)
        self.lock = threading.RLock()
        # AU-02: refuse to start if the configuration is missing or altered.
        self.config = load_configuration(f'deployments/{deployment}.yaml', root)
        self.config_root = root
        log_dir = self.get_parameter('log_dir').value or self.config.log_dir
        self.recorder = Recorder(log_dir, prefix=f'a3sys_{self.config.name}')
        self.core = A3SysCore(self.config, self.now, transports={}, recorder=self.recorder, local_bus=False)
        self.authority_pub = self.create_publisher(AuthorityState, TOPIC_AUTHORITY, AUTHORITY_QOS)
        self.core.authority.add_announce_hook(lambda s: self.authority_pub.publish(authority_to_msg(s)))
        self.adapter = load_ros_adapter(self.config.ros_adapter, self, self.core, self.lock)
        self.effect_nodes = self._effect_nodes()
        for node in self.effect_nodes:
            self.core.authority.add_interface_hooks(node.activate, node.deactivate)

        # Generic observers (inputs); the application adapter adds its own
        self.create_subscription(DiagnosticArray, '/diagnostics', self._on_diagnostics, 50)
        self.create_subscription(MissionState, '/a3sys/in/mission', self._on_mission, 10)
        self.create_subscription(StackConfiguration, '/a3sys/in/stack_configuration', self._on_stack, 10)
        self.create_subscription(HostStatus, '/a3sys/in/host_status', self._on_host, 10)
        self.adapter.create_inputs()
        # Level control: lower by anyone (topic), raise / lower through the service (console)
        self.create_subscription(LevelChange, '/a3sys/lower_request', self._on_lower, 10)
        self.create_subscription(Empty, '/a3sys/console/heartbeat', self._on_console, 10)
        self.create_service(SetLevel, '/a3sys/set_level', self._srv_set_level)
        self.create_service(SetMode, '/a3sys/set_mode', self._srv_set_mode)
        self.create_service(ConfirmAdaptation, '/a3sys/confirm', self._srv_confirm)
        self.create_service(PreApprove, '/a3sys/pre_approve', self._srv_pre_approve)
        self.create_service(ValidateTrajectory, '/a3sys/validate_trajectory', self._srv_validate)
        self.create_service(GetReadiness, '/a3sys/readiness', self._srv_readiness)
        self.create_service(StartReplay, '/a3sys/start_replay', self._srv_replay)
        self.create_service(InjectFault, '/a3sys/inject_fault', self._srv_inject)
        self.adapter.create_services()

        ok, message = self.core.start()
        level = 'error' if not ok else 'info'
        getattr(self.get_logger(), level)(
            f'A3Sys {self.config.deployment} release {self.config.release} ceiling {self.config.ceiling.name} '
            f'highest mode {self.config.max_mode}'
            f'{" fault injection ENABLED" if self.config.allow_fault_injection else ""}: {message}')
        self.create_timer(self.config.heartbeat_period_s, self._heartbeat)
        self.create_timer(self.config.reasoning_period_s, self._cycle)

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    # ----------------------------------------------------------------- effect point nodes
    def _effect_nodes(self) -> List[EffectPointNode]:
        core = self.core

        def logger_entities(node):
            pub = node.create_publisher(LogRecord, '/a3sys/status', 50)
            return {'status': lambda record: pub.publish(log_to_msg(record))}, [pub]

        def console_entities(node):
            sit = node.create_publisher(SituationUpdate, '/a3sys/console/situation', 10)
            dec = node.create_publisher(DecisionRecord, '/a3sys/console/decisions', 50)
            return {'situation': lambda u: sit.publish(situation_to_msg(u, node.now())),
                    'decision': lambda r: dec.publish(decision_to_msg(r, node.now()))}, [sit, dec]

        def advisory_entities(node):
            adv = node.create_publisher(Advisory, '/a3sys/advisory', 50)
            return {'advisory': lambda a: adv.publish(advisory_to_msg(a, node.now())),
                    'summary': lambda s: None}, [adv]

        def gcs_entities(node):
            adv = node.create_publisher(Advisory, '/gcs/a3sys/advisory', 50)
            summ = node.create_publisher(A3SysSummary, '/gcs/a3sys/summary', 10)
            return {'advisory': lambda a: adv.publish(advisory_to_msg(a, node.now())),
                    'summary': lambda s: summ.publish(summary_to_msg(s, node.now()))}, [adv, summ]

        services = self.config.effectors

        def reconfig_entities(node):
            shadow = node.create_client(Reconfigure, services['reconfigure_shadow'])
            active = node.create_client(Reconfigure, services['reconfigure_active'])
            clients = [shadow, active]

            def call(client, function, design, params, level, decision_id):
                req = Reconfigure.Request(function=function, design=design, params_json=json.dumps(params),
                                          level_stamp=int(level), decision_id=decision_id)
                return self._call_async(node, client, req, f'reconfigure {function}')
            transport = {'reconfigure_shadow': lambda *a: call(shadow, *a),
                         'reconfigure_active': lambda *a: call(active, *a)}

            # Node migration to a companion computer (C-22, AD-14), when the deployment names it.
            def migrate(client, nodes, host, level, decision_id):
                req = MigrateNodes.Request(nodes=list(nodes), host=host, level_stamp=int(level),
                                           decision_id=decision_id)
                return self._call_async(node, client, req, f'migrate {", ".join(nodes)} to {host}')
            for stack in ('active', 'shadow'):
                service = services.get(f'migrate_{stack}')
                if service:
                    client = node.create_client(MigrateNodes, service)
                    clients.append(client)
                    transport[f'migrate_{stack}'] = (lambda c: lambda *a: migrate(c, *a))(client)
            return transport, clients

        def hardware_entities(node):
            client = node.create_client(SwitchLoad, services['switch_load'])

            def switch(name, power_on, power_cycle, level, decision_id):
                req = SwitchLoad.Request(node=name, power_on=power_on, power_cycle=power_cycle,
                                         level_stamp=int(level), decision_id=decision_id)
                return self._call_async(node, client, req, f'switch {name}')
            return {'switch': switch}, [client]

        def objective_entities(node):
            client = node.create_client(CommandPath, services['command_path'])

            def command(kind, argument, level, decision_id):
                req = CommandPath.Request(kind=int(kind), argument=argument, level_stamp=int(level),
                                          decision_id=decision_id)
                return self._call_async(node, client, req, f'command path {argument}')
            return {'command': command}, [client]

        override = self.adapter.effector_entities()
        return [
            EffectPointNode('a3sys_logger', core.logger, logger_entities, always_active=True),
            EffectPointNode('a3sys_console_gateway', core.console, console_entities),
            EffectPointNode('a3sys_advisory_reporter', core.advisory, advisory_entities),
            EffectPointNode('a3sys_gcs_bridge', core.gcs, gcs_entities),
            EffectPointNode('a3sys_reconfiguration_executor', core.reconfig,
                            override.get('reconfig', reconfig_entities)),
            EffectPointNode('a3sys_hardware_reconfigurator', core.hardware,
                            override.get('hardware', hardware_entities)),
            EffectPointNode('a3sys_objective_client', core.objective,
                            override.get('objective', objective_entities)),
        ]

    def _call_async(self, node: Node, client, request, what: str):
        if not client.service_is_ready():
            node.get_logger().warning(f'{what}: service {client.srv_name} not available')
            return False
        future = client.call_async(request)

        def done(fut):
            try:
                res = fut.result()
                with self.lock:
                    self.core.logger.record('effect_result', {'what': what, 'success': bool(res.success),
                                                              'message': res.message})
            except Exception as exc:  # pragma: no cover
                node.get_logger().error(f'{what}: {exc}')
        future.add_done_callback(done)
        return None

    # --------------------------------------------------------------------------- timers
    def _heartbeat(self) -> None:
        with self.lock:
            self.core.heartbeat()

    def _cycle(self) -> None:
        with self.lock:
            self.core.cycle()

    # ------------------------------------------------------------------------- observers
    def _on_diagnostics(self, msg: DiagnosticArray) -> None:
        with self.lock:
            now = self.now()
            for status in msg.status:
                values = {kv.key: kv.value for kv in status.values}
                name = status.hardware_id or status.name
                level = status.level if isinstance(status.level, int) else int.from_bytes(status.level, 'little')
                self.core.selfmodel.observers.diagnostic(name, level, values, now)

    def _on_mission(self, msg: MissionState) -> None:
        with self.lock:
            self.core.selfmodel.observers.mission({'objective': msg.objective, 'phase': msg.phase})

    def _on_host(self, msg: HostStatus) -> None:
        with self.lock:
            metrics = {k: float(v) for k, v in zip(msg.metric_names, msg.metric_values)}
            self.core.selfmodel.observers.host_status(msg.host, msg.ok, list(msg.nodes), self.now(), metrics)

    def _on_stack(self, msg: StackConfiguration) -> None:
        with self.lock:
            params = json.loads(msg.params_json) if msg.params_json else {}
            self.core.update_stack_configuration(msg.stack, dict(zip(msg.functions, msg.designs)), params)

    # ----------------------------------------------------------------------- level control
    def _on_lower(self, msg: LevelChange) -> None:
        with self.lock:
            ok, text = self.core.lower(msg.target_level, msg.source, msg.reason)
            self.get_logger().info(f'lower request from source {msg.source}: {text}')

    def _on_console(self, _msg: Empty) -> None:
        with self.lock:
            self.core.console_heartbeat()

    def _srv_set_level(self, req, res):
        with self.lock:
            ok, text = self.core.request_level(req.target_level, req.source, req.confirmed, req.reason)
            res.accepted, res.level, res.message = ok, int(self.core.authority.level), text
        return res

    def _srv_set_mode(self, req, res):
        with self.lock:
            ok, text = self.core.request_mode(req.target_mode, req.source, req.confirmed, req.reason)
            res.accepted, res.mode, res.message = ok, self.core.authority.mode, text
        return res

    def _srv_confirm(self, req, res):
        with self.lock:
            res.success, res.message = self.core.confirm(req.decision_id, req.approved)
        return res

    def _srv_pre_approve(self, req, res):
        with self.lock:
            accepted = self.core.pre_approve(list(req.adaptation_ids))
            res.success, res.accepted = bool(accepted), accepted
            res.message = f'{len(accepted)} of {len(req.adaptation_ids)} pre-approved'
        return res

    def _srv_validate(self, req, res):
        with self.lock:
            valid, binding, reasons, level = self.core.validate_trajectory(list(req.waypoints_x),
                                                                           list(req.waypoints_y), req.speed_mps)
            res.valid, res.binding_constraint, res.reasons, res.level_stamp = valid, binding, reasons, level
        return res

    def _srv_readiness(self, req, res):
        with self.lock:
            report = self.core.readiness()
            res.all_available, res.report_json = bool(report['all_available']), json.dumps(report)
        return res

    def _srv_replay(self, req, res):
        path = os.path.expanduser(req.log_path)
        if not os.path.isfile(path):
            res.success, res.message = False, f'no such log {path}'
            return res
        out = Recorder(os.path.join(self.config.log_dir, 'replay'), prefix='a3sys_replay')
        summary = replay_log(self.config, path, out)
        res.success = summary['differing'] == 0
        res.cycles, res.decisions_reproduced, res.decisions_differing = (
            summary['cycles'], summary['reproduced'], summary['differing'])
        res.message = f'L0 replay log {out.path}'
        return res

    def _srv_inject(self, req, res):
        with self.lock:
            res.success, res.message = self.core.inject_fault(req.fault_id)
        return res


def main(args=None) -> int:
    rclpy.init(args=args)
    try:
        node = A3SysCoreNode()
    except (ConfigurationError, ApplicationError) as exc:
        print(f'[a3sys_core] FATAL: {exc}. A3Sys refuses to start (AU-02).', file=sys.stderr)
        rclpy.shutdown()
        return 2
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    for effect_node in node.effect_nodes:
        executor.add_node(effect_node)
    try:
        executor.spin()
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        with node.lock:
            if node.recorder.path and node.core.metacontroller.runtime.records:
                # P-5: the run-time ontology of the dynamic assemblies is saved with the run.
                base = os.path.splitext(node.recorder.path)[0]
                node.core.save_runtime_ontology(f'{base}_runtime_ontology.json')
            node.core.logger.record('lifecycle', {'event': 'shutdown'})
        node.recorder.close()
        executor.shutdown()
        for effect_node in node.effect_nodes:
            effect_node.destroy_node()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
