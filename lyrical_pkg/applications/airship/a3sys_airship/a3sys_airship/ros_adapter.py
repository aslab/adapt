# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3.3 interfaces; S16, T7.3.2)
# Part of : a3sys_airship, the A-1 application of A3Sys (ROS adapter)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""ROS adapter of the A-1 application, loaded by the generic core node (ros_adapter in the
deployment configuration).

Inputs     /a3sys/in/fcs_telemetry  (FcsTelemetry, from the FCS bridge or the FCS mockup)
           /a3sys/in/power          (PowerMonitor, AiG power monitor)
           /a3sys/in/environment    (EnvironmentState, WP6 environment products)
           /a3sys/in/craft_state    (CraftState: distances, speed, mass, thrust)
Services   /a3sys/estimate_power_demand (EstimatePowerDemand, T7.3.2, S16)
Generic    /a3sys/in/host_status (HostStatus: primary and secondary companion computers, SA-12,
           C-22) is an input of the generic core node.
Effectors  the generic services, with the A-1 names given in the deployment configuration
           (/stack/{active,shadow}/a3sys_reconfigure, /stack/{active,shadow}/a3sys_migrate,
           /aig/switch_load, /fms/command_path).
"""
from a3sys.ros.application import RosApplicationAdapter
from a3sys_airship_interfaces.msg import CraftState, EnvironmentState, FcsTelemetry, PowerMonitor
from a3sys_airship_interfaces.srv import EstimatePowerDemand


class AirShipRosAdapter(RosApplicationAdapter):

    def create_inputs(self) -> None:
        node = self.node
        node.create_subscription(FcsTelemetry, '/a3sys/in/fcs_telemetry', self._on_fcs, 10)
        node.create_subscription(PowerMonitor, '/a3sys/in/power', self._on_power, 10)
        node.create_subscription(EnvironmentState, '/a3sys/in/environment', self._on_environment, 10)
        node.create_subscription(CraftState, '/a3sys/in/craft_state', self._on_craft, 10)

    def create_services(self) -> None:
        self.node.create_service(EstimatePowerDemand, '/a3sys/estimate_power_demand', self._srv_power)

    # --------------------------------------------------------------------------- inputs
    def _on_fcs(self, msg: FcsTelemetry) -> None:
        with self.lock:
            self.application.fcs_telemetry(msg.mode, msg.rc_connected, msg.rssi_percent, msg.rtt_ms,
                                           msg.battery_soc, msg.failsafe, self.now())

    def _on_power(self, msg: PowerMonitor) -> None:
        with self.lock:
            self.application.power_monitor(list(msg.nodes), list(msg.powered), list(msg.fuse_ok),
                                           msg.state_of_charge, msg.battery_capacity_wh, self.now())

    def _on_environment(self, msg: EnvironmentState) -> None:
        with self.lock:
            self.core.selfmodel.observers.environment({
                'wave_height_m': msg.wave_height_m,
                'wave_height_forecast_destination_m': msg.wave_height_forecast_destination_m,
                'wind_speed_mps': msg.wind_speed_mps, 'visibility_m': msg.visibility_m,
                'gnss_hdop': msg.gnss_hdop, 'gnss_satellites': msg.gnss_satellites,
                'gnss_rtk_fixed': msg.gnss_rtk_fixed, 'tracked_targets': msg.tracked_targets})

    def _on_craft(self, msg: CraftState) -> None:
        with self.lock:
            self.application.craft_state({
                'distance_to_destination_m': msg.distance_to_destination_m,
                'distance_from_launch_m': msg.distance_from_launch_m,
                'distance_to_last_link_m': msg.distance_to_last_link_m, 'speed_mps': msg.speed_mps,
                'cruise_speed_mps': msg.cruise_speed_mps, 'mass_kg': msg.mass_kg,
                'thrust_available_n': msg.thrust_available_n})

    # ------------------------------------------------------------------------- services
    def _srv_power(self, req, res):
        with self.lock:
            try:
                est = self.application.estimate_power(req.phase, req.mass_kg, req.speed_mps, req.wind_speed_mps)
                res.power_w, res.duration_s, res.energy_wh, res.assumptions = (
                    est.power_w, est.duration_s, est.energy_wh, est.assumptions)
            except ValueError as exc:
                res.assumptions = str(exc)
        return res
