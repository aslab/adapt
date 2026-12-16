# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# System  : A3Sys v3 - example application MyRobot (a Nav2 mobile robot)
# Baseline: SysSelf article (doc/reference/SysSelf_Article), scenarios Sc1, Sc4, Sc5;
#           A3Sys 09 (worked example); SysML A3SysMyRobot::MyRobotApplication
# Part of : a3sys_myrobot, the MyRobot application of A3Sys
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""MyRobot application of A3Sys: the smallest useful application.

Observation  The raw LiDAR scan: a scan whose readings are all zero or invalid makes the
             component `lidar` unavailable, although its driver is still alive. This is the
             observer of the SysSelf example, which detected the LiDAR publishing zeros.
             The battery state of charge becomes the metric `battery_soc`. Everything else
             (amcl pose covariance, distances published by the navigation stack, health of
             the camera, the adaptor and the operator link) arrives as generic diagnostics.
Evaluation   Battery range against the remaining distances: the predicted metric
             `goal_range_margin_m` (requirement goal_reachable), the predicate
             `safe_waypoint_reachable` (catalogue precondition of go_to_safe_waypoint), one
             anticipation record, path validation against the range, and readiness figures.
Reconfiguration  The generic effect points; the service names are in the deployment
             configuration (effectors). No transports of its own.
"""
import math
from typing import Dict, List, Sequence, Tuple

from a3sys.core.application import Application, Evaluation

LIDAR = 'lidar'


class MyRobotApplication(Application):
    name = 'myrobot'

    def __init__(self, model, config):
        super().__init__(model, config)
        self.full_range_m = float(model.param('full_battery_range_m', 3000.0))
        self.reserve = float(model.param('battery_reserve_fraction', 0.1))

    # ----------------------------------------------------------------------- observation
    def lidar_scan(self, ranges: Sequence[float], range_min: float, range_max: float, now: float) -> None:
        """Raw LiDAR scan: the LiDAR is available only if some readings are valid (SysSelf Sc1)."""
        valid = [r for r in ranges
                 if math.isfinite(r) and r > 0.0 and range_min <= r <= range_max]
        fraction = len(valid) / len(ranges) if ranges else 0.0
        self.observers.component_seen(LIDAR, fraction > 0.0, now, {'scan_valid_fraction': fraction})
        self.observers.app_state('scan', {'valid_fraction': round(fraction, 3), 'readings': len(ranges)})

    def battery(self, state_of_charge: float, now: float) -> None:
        """Battery state of charge, 0..1 (sensor_msgs/BatteryState.percentage)."""
        if state_of_charge >= 0.0:
            self.observers.set_metrics({'battery_soc': float(state_of_charge)})

    # ------------------------------------------------------------------------ evaluation
    def battery_range_m(self, metrics: Dict[str, float]) -> float:
        return float(metrics.get('battery_soc', 1.0)) * self.full_range_m

    def evaluate(self, observations) -> Evaluation:
        metrics = observations.metrics
        usable = self.battery_range_m(metrics) - self.reserve * self.full_range_m
        to_goal = float(metrics.get('distance_to_goal_m', 0.0))
        to_safe = float(metrics.get('distance_to_safe_waypoint_m', 0.0))
        margin = usable - to_goal
        derived = {'battery_range_m': round(usable, 1), 'goal_range_margin_m': round(margin, 1)}
        predicates = {'safe_waypoint_reachable': usable >= to_safe}
        anticipations = [{'name': 'goal_range', 'subject': 'waypoints_goal', 'predicted': round(usable, 1),
                          'threshold': round(to_goal, 1), 'horizon_s': 0.0, 'threat': margin < 0.0,
                          'detail': f'usable battery range {usable:.0f} m for {to_goal:.0f} m to the goal'}]
        return Evaluation(derived, predicates, anticipations)

    def validate_trajectory(self, xs: Sequence[float], ys: Sequence[float], speed_mps: float,
                            situation, observations) -> Tuple[bool, str, List[str]]:
        """A path is valid if its length fits in the usable battery range."""
        length = sum(math.hypot(x1 - x0, y1 - y0) for x0, y0, x1, y1 in zip(xs, ys, xs[1:], ys[1:]))
        usable = self.battery_range_m(situation.metrics) - self.reserve * self.full_range_m
        reasons = [f'path length {length:.0f} m, usable battery range {usable:.0f} m']
        if length > usable:
            return False, 'battery_range', reasons
        return True, '', reasons

    def readiness(self, situation, metrics: Dict[str, float]) -> dict:
        return {'goal_range_margin_m': round(float(metrics.get('goal_range_margin_m', 0.0)), 1)}

    def key_metrics(self) -> Sequence[str]:
        return ('goal_range_margin_m', 'battery_soc')
