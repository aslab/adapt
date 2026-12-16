# ASLab-UPM - A3Sys v3 - generic test fixture: an application of the demo system (BSD-3-Clause)
"""A minimal application used to test the application interface (a3sys.core.application)."""
from a3sys.core.application import Application, Evaluation


class DemoApplication(Application):
    name = 'demo'

    def odometry(self, distance_to_goal_m: float, battery_range_m: float, distance_home_m: float,
                 now: float) -> None:
        """An application-specific input: written through the generic observers."""
        self.observers.mission({'distance_to_goal_m': distance_to_goal_m,
                                'battery_range_m': battery_range_m, 'distance_home_m': distance_home_m})
        self.observers.component_seen('actuator', True, now)
        self.observers.app_state('odometry', {'range_m': battery_range_m})

    def evaluate(self, observations) -> Evaluation:
        m = observations.mission
        rng = float(m.get('battery_range_m', 1e9))
        margin = rng - float(m.get('distance_to_goal_m', 0.0))
        return Evaluation({'goal_margin': margin},
                          {'home_reachable': rng >= float(m.get('distance_home_m', 0.0))},
                          [{'name': 'goal_range', 'subject': 'reach_goal', 'predicted': rng,
                            'threshold': float(m.get('distance_to_goal_m', 0.0)), 'horizon_s': 0.0,
                            'threat': margin < 0, 'detail': f'margin {margin:.0f} m'}])

    def readiness(self, situation, metrics):
        return {'goal_margin': metrics.get('goal_margin', 0.0)}

    def key_metrics(self):
        return ('goal_margin',)

    def validate_trajectory(self, xs, ys, speed_mps, situation, observations):
        return True, '', ['demo: always valid']
