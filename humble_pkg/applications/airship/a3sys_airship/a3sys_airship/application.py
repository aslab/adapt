# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3.3 FCS, AiG; S3-S8, S12, S15-S18; SA-11, SA-12, AN-10; P-2,
#           P-3, CO-06) / doc/A3Sys_10_AirShip_Model.md
#           SysML A3SysAirShip::A1ApplicationModel; A3SysArchitecture::Core::Application
# Part of : a3sys_airship, the A-1 application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""AIRSHIP A-1 application of A3Sys: observation, evaluation and services specific to the craft.

Observation  FCS telemetry (link quality, battery) and the AiG power monitor become the
             components radio_link, fcs and bms, the metrics of requirements R1-R3 and the
             power state of the AiG nodes; the craft state (distances, speed, mass, thrust)
             joins the mission state.
             The companion computers report their status and the nodes they run (SA-12).
Evaluation   the A-1 anticipator (energy at destination, sea state, detection vs. stopping
             distance, GNSS drift, take-off thrust, time to each FCS failsafe, AN-10), the
             predicates of the A-1 catalogue, trajectory validation (S15), the power-demand
             estimator (T7.3.2, S16) and the two inputs of the hard constraints that the
             self-model cannot decide: conflict with an FCS failsafe (P-2) and COLREG / crew
             awareness (CO-06).
The ROS inputs and services are in ros_adapter.py; the mockups call the observation methods
directly (a3sys_airship_mockups).
"""
from typing import Dict, List, Optional, Sequence, Tuple

from a3sys.core.application import Application, Evaluation
from a3sys.core.metacontroller import FAILSAFE_ACTIVE

from .evaluation import Anticipator, PowerEstimate, TrajectoryValidator

LINK_COMPONENT = 'radio_link'
FCS_COMPONENT = 'fcs'
BMS_COMPONENT = 'bms'
# FCS failsafe reported in the telemetry -> failsafe of the application model (SA-11)
FCS_FAILSAFES = {'GCS_LINK_LOSS': 'gcs_link_loss', 'BATTERY_LOW': 'battery_low'}
COLREG_FUNCTIONS = ('obstacle_detection', 'target_tracking')
NEVER = 1e9          # time to a failsafe that is not armed (s)


class AirShipApplication(Application):
    name = 'airship'

    def __init__(self, model, config):
        super().__init__(model, config)
        self.anticipator = Anticipator(model)
        self.power = self.anticipator.power
        self.validator = TrajectoryValidator(model, self.anticipator)
        self._link_lost_since: Optional[float] = None

    # ----------------------------------------------------------------------- observation
    def fcs_telemetry(self, mode: str, rc_connected: bool, rssi_percent: float, rtt_ms: float,
                      battery_soc: float, failsafe: str, now: float) -> None:
        """FCS telemetry (read only, through the FCS bridge): link quality R1-R3 and battery."""
        ob = self.observers
        ob.app_state('fcs', {'mode': mode, 'rc_connected': rc_connected, 'failsafe': failsafe})
        if rc_connected:
            self._link_lost_since = None
            lost_for = 0.0
        else:
            if self._link_lost_since is None:
                self._link_lost_since = now
            lost_for = now - self._link_lost_since
        metrics = {'rssi_percent': float(rssi_percent) if rc_connected else 0.0,
                   'rtt_ms': float(rtt_ms) if rc_connected else 1e6,
                   'time_without_link_s': lost_for}
        if battery_soc >= 0:
            metrics['state_of_charge'] = float(battery_soc)
        ob.set_metrics(metrics)
        ob.component_seen(LINK_COMPONENT, True, now)   # the radio is present; link quality is judged by R1-R3
        ob.component_seen(FCS_COMPONENT, True, now)

    def power_monitor(self, nodes: List[str], powered: List[bool], fuse_ok: List[bool],
                      state_of_charge: float, capacity_wh: float, now: float) -> None:
        """AiG power monitor: node power (C-18), state of charge and battery capacity."""
        ob = self.observers
        node_state = {n: (p and f) for n, p, f in zip(nodes, powered, fuse_ok)}
        ob.power_nodes(node_state)
        ob.app_state('power', {'nodes': node_state, 'state_of_charge': state_of_charge,
                               'capacity_wh': capacity_wh})
        metrics = {'state_of_charge': float(state_of_charge)}
        if capacity_wh > 0:
            metrics['battery_capacity_wh'] = float(capacity_wh)
        ob.set_metrics(metrics)
        ob.component_seen(BMS_COMPONENT, True, now)

    def host_status(self, host: str, ok: bool, nodes: Sequence[str], cpu_load: float, now: float) -> None:
        """Companion computer: up or down, the nodes it runs and its load (SA-12, IF-16)."""
        self.observers.host_status(host, ok, list(nodes), now, {f'{host}_cpu_load': float(cpu_load)})

    def craft_state(self, state: Dict[str, float]) -> None:
        """Craft state used by the anticipator: distances, speeds, mass, available thrust."""
        self.observers.mission(dict(state))

    # ------------------------------------------------------------------------ evaluation
    def evaluate(self, observations) -> Evaluation:
        derived, predicates, anticipations = self.anticipator.project(
            observations.metrics, observations.mission, observations.environment)
        self._failsafes(observations, derived, predicates, anticipations)
        return Evaluation(derived, predicates, anticipations)

    def _failsafes(self, observations, derived, predicates, anticipations) -> None:
        """Time left before each FCS failsafe fires, and whether one acts (AN-10, S8, S12)."""
        fcs = observations.app.get('fcs', {}) or {}
        acting = FCS_FAILSAFES.get(str(fcs.get('failsafe', '') or ''), str(fcs.get('failsafe', '') or ''))
        metrics = observations.metrics
        for name, spec in self.model.failsafes.items():
            timeout = float(spec.get('timeout_s', 0.0))
            if name == 'gcs_link_loss':
                lost = float(metrics.get('time_without_link_s', 0.0))
                left = max(timeout - lost, 0.0) if lost > 0 else NEVER
                detail = f'link lost for {lost:.0f} s; {spec.get("fcs_name")} fires after {timeout:.0f} s'
            elif name == 'battery_low':
                soc = float(metrics.get('state_of_charge', 1.0))
                threshold = float(self.model.param('battery_failsafe_soc', 0.15))
                capacity = float(metrics.get('battery_capacity_wh', self.model.param('battery_capacity_wh', 6000.0)))
                speed = float(observations.mission.get('speed_mps', 0.0) or 0.0)
                power = self.power.cruise_power(speed, float(observations.environment.get('wind_speed_mps', 0.0)))
                to_threshold = (soc - threshold) * capacity * 3600.0 / max(power, 1.0)
                left = max(to_threshold, 0.0) + timeout if soc > threshold or speed > 0 else NEVER
                detail = f'state of charge {soc:.2f} vs {threshold:.2f}; {spec.get("fcs_name")} after {timeout:.0f} s below it'
            else:
                left, detail = NEVER, f'{spec.get("trigger", "")}: not anticipated by the A-1 application'
            active = acting == name
            derived[f'time_to_failsafe_{name}_s'] = 0.0 if active else left
            anticipations.append({'name': f'failsafe:{name}', 'subject': name, 'predicted': 0.0 if active else left,
                                  'threshold': 0.0, 'horizon_s': left, 'active': active,
                                  'threat': active or left < 60.0,
                                  'detail': ('ACTING: ' if active else '') + f'{detail}; action {spec.get("action")}'})
        predicates[FAILSAFE_ACTIVE] = bool(acting)

    def hard_constraint_inputs(self, assembly, situation, observations, evaluation):
        """P-2 from the failsafe anticipation (generic rule); CO-06: an assembly of a function the
        crew and COLREG compliance rely on (detection, tracking) must keep its expected
        performance at or above colreg_min_detection_quality."""
        conflicts, _ = super().hard_constraint_inputs(assembly, situation, observations, evaluation)
        minimum = float(self.model.param('colreg_min_detection_quality', 0.6))
        degrades = assembly.function in COLREG_FUNCTIONS and float(getattr(assembly, 'quality', 0.0)) < minimum
        return conflicts, degrades

    def validate_trajectory(self, xs: Sequence[float], ys: Sequence[float], speed_mps: float,
                            situation, observations) -> Tuple[bool, str, List[str]]:
        return self.validator.validate(xs, ys, speed_mps, situation, situation.metrics,
                                       observations.environment)

    def readiness(self, situation, metrics: Dict[str, float]) -> dict:
        return {'energy_margin_wh': round(float(metrics.get('energy_margin_wh', 0.0)), 1),
                'companion_computers': {h: situation.components.get(h, 'UNKNOWN') for h in self.model.hosts()
                                        if h in situation.components},
                'fcs_failsafes': sorted(self.model.failsafes)}

    def key_metrics(self) -> Sequence[str]:
        return ('energy_margin_wh', 'state_of_charge')

    # -------------------------------------------------------------------------- services
    def estimate_power(self, phase: str, mass_kg: float, speed_mps: float, wind_mps: float) -> PowerEstimate:
        """Power demand of a WIG mission phase (T7.3.2, AN-08, S16)."""
        estimate = self.power.estimate(phase, mass_kg, speed_mps, wind_mps)
        self.log('power_demand', estimate.__dict__)
        return estimate
