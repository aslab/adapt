# ===========================================================================================
# ASLab-UPM - A3Sys v3 - conversions between core records and ROS 2 messages (BSD-3-Clause)
# Baseline: A3Sys OpsCon v3.0 5.3.3 (interfaces)
# ===========================================================================================
"""Conversions between the ROS-independent core and a3sys_interfaces messages."""
import json

from a3sys_interfaces.msg import (A3SysSummary, Advisory, Anticipation, AuthorityState,
                                  DecisionRecord, EntityStatus, LogRecord, SituationUpdate,
                                  ValueChange)
from builtin_interfaces.msg import Time

from a3sys.core.levels import AuthorityState as CoreAuthorityState
from a3sys.core.levels import STATIC, VERIFIED, Level


def to_time(t: float) -> Time:
    sec = int(t)
    return Time(sec=sec, nanosec=int(round((t - sec) * 1e9)) % 1000000000)


def from_time(stamp: Time) -> float:
    return stamp.sec + stamp.nanosec * 1e-9


def authority_to_msg(state: CoreAuthorityState) -> AuthorityState:
    return AuthorityState(stamp=to_time(state.stamp), level=int(state.level), ceiling=int(state.ceiling),
                          deployment=state.deployment, application=state.application,
                          fault=state.fault, replay=state.replay,
                          heartbeat=int(state.heartbeat), heartbeat_period_s=float(state.heartbeat_period_s),
                          console_connected=state.console_connected,
                          last_change_reason=state.last_change_reason,
                          mode=state.mode, max_mode=state.max_mode,
                          fault_injection=bool(state.fault_injection))


def authority_from_msg(msg: AuthorityState) -> CoreAuthorityState:
    return CoreAuthorityState(level=Level(msg.level), ceiling=Level(msg.ceiling), deployment=msg.deployment,
                              application=msg.application, fault=msg.fault, replay=msg.replay, heartbeat=msg.heartbeat,
                              heartbeat_period_s=msg.heartbeat_period_s,
                              console_connected=msg.console_connected,
                              last_change_reason=msg.last_change_reason, stamp=from_time(msg.stamp),
                              mode=msg.mode or STATIC, max_mode=msg.max_mode or STATIC,
                              fault_injection=msg.fault_injection)


def decision_to_msg(record: dict, now: float) -> DecisionRecord:
    return DecisionRecord(
        stamp=to_time(now), level_stamp=int(record.get('level_stamp', record.get('level', 0))),
        decision_id=record.get('decision_id', ''), adaptation_id=record.get('adaptation_id', ''),
        kind=record.get('kind', ''), target=record.get('target', ''),
        required_level=int(record.get('required_level', 0)), state=record.get('state', ''),
        trigger=record.get('trigger', ''), reasons=[str(r) for r in record.get('reasons', [])],
        value_changes=[ValueChange(value=v, change=c) for v, c in record.get('value_changes', {}).items()],
        label=record.get('label', VERIFIED), mode=record.get('mode', STATIC),
        host=record.get('host', '') or '', nodes=[str(n) for n in record.get('nodes', []) or []])


def situation_to_msg(update: dict, now: float) -> SituationUpdate:
    entities = []
    for kind, key in (('component', 'components'), ('function', 'functions'), ('requirement', 'requirements'),
                      ('objective', 'objectives'), ('value', 'values')):
        for name, status in sorted(update.get(key, {}).items()):
            entities.append(EntityStatus(name=name, kind=kind, status=str(status), value=0.0, detail=''))
    entities.append(EntityStatus(name='system', kind='system', status=update.get('system_status', ''),
                                 value=0.0, detail=json.dumps(update.get('configuration', {}))))
    for pending in update.get('pending', []):
        entities.append(EntityStatus(name=pending['decision_id'], kind='pending', status='PENDING_CONFIRMATION',
                                     value=float(pending.get('required_level', 4)),
                                     detail=pending.get('adaptation_id', '')))
    # v3 (CN-02, CN-06, CN-07): adaptation mode, labels of the designs in use, companion
    # computers with their nodes, and the alternatives per function with label and verdict.
    if 'mode' in update:
        entities.append(EntityStatus(name='adaptation', kind='mode', status=str(update['mode']),
                                     value=0.0, detail=''))
    for stack, labels in sorted(update.get('configuration_labels', {}).items()):
        for function, label in sorted(labels.items()):
            entities.append(EntityStatus(name=f'{stack}/{function}', kind='label', status=str(label),
                                         value=0.0, detail=''))
    for host, info in sorted(update.get('hosts', {}).items()):
        entities.append(EntityStatus(name=host, kind='host', status=str(info.get('status', 'UNKNOWN')),
                                     value=0.0, detail=json.dumps(info.get('nodes', []))))
    for function, rows in sorted(update.get('alternatives', {}).items()):
        entities.append(EntityStatus(name=function, kind='alternatives', status=str(len(rows)),
                                     value=0.0, detail=json.dumps(rows, sort_keys=True)))
    anticipations = [Anticipation(name=a['name'], subject=a['subject'], predicted=float(a['predicted']),
                                  threshold=float(a['threshold']), horizon_s=float(a['horizon_s']),
                                  threat=bool(a['threat']), detail=a['detail'])
                     for a in update.get('anticipations', [])]
    return SituationUpdate(stamp=to_time(now), level_stamp=int(update.get('level_stamp', 0)),
                           system_status=update.get('system_status', ''), entities=entities,
                           anticipations=anticipations,
                           key_metric_names=list(update.get('key_metrics', {})),
                           key_metric_values=[float(v) for v in update.get('key_metrics', {}).values()],
                           active_objective=update.get('active_objective', ''),
                           phase=update.get('phase', ''))


def advisory_to_msg(advisory: dict, now: float) -> Advisory:
    return Advisory(stamp=to_time(now), level_stamp=int(advisory['level_stamp']),
                    decision_id=advisory.get('decision_id', ''), severity=advisory.get('severity', 'INFO'),
                    text=advisory.get('text', ''))


def summary_to_msg(summary: dict, now: float) -> A3SysSummary:
    return A3SysSummary(stamp=to_time(now), level_stamp=int(summary['level_stamp']),
                        current_level=int(summary['current_level']), ceiling=int(summary['ceiling']),
                        deployment=summary.get('deployment', ''), fault=bool(summary.get('fault', False)),
                        system_status=summary.get('system_status', ''), text=summary.get('text', ''))


def log_to_msg(record: dict) -> LogRecord:
    level = record.get('level', 'L0')
    return LogRecord(stamp=to_time(float(record.get('t', 0.0))), level_stamp=int(Level.parse(level)),
                     category=record.get('category', ''),
                     payload_json=json.dumps(record.get('payload', {}), default=str))
