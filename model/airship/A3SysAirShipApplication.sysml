/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysAirShipApplication.sysml - package A3SysAirShipApplication
 * Role    : A3Sys applied to AIRSHIP A-1: the application interface (observation, evaluation,
 *           effector binding) of the ROS 2 packages lyrical_pkg/applications/airship.
 *           Kept apart from A3SysAirShip.sysml, whose layout belongs to lyrical_pkg/tools/yaml2sysml.py.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysAirShipApplication {
    doc /* Application interface of A-1: how A3Sys observes, evaluates and reconfigures the craft (A3SysArchitecture::Core::Application). */

    public import A3SysAirShip;
    private import ScalarValues::*;

    /* Application interface: observation, evaluation and reconfiguration of A-1 ---------------- */
    part def AirShipApplication :> A3SysArchitecture::Core::Application {
        doc
        /*
         * The A-1 application (ROS 2 packages lyrical_pkg/applications/airship): observes FCS
         * telemetry, the AiG power monitor, the environment and the craft state; evaluates
         * energy and range margins, the A-1 predicates, the anticipations, trajectory validity,
         * readiness and power demand (S16); binds the effect points to the stack lifecycle
         * services, the AiG load switch and the FMS command path.
         */
        attribute :>> name = "airship";
        attribute :>> pluginSpec = "a3sys_airship.application:AirShipApplication";
        part fcsTelemetry : A3SysArchitecture::Core::FcsTelemetryObserver :> observers;
        part powerMonitor : A3SysArchitecture::Core::PowerObserver :> observers;
        part environment : A3SysArchitecture::Core::EnvironmentObserver :> observers;
        part :>> evaluator {
            part powerDemand : A3SysArchitecture::Core::PowerDemandEstimator;
        }
        part :>> effectors {
            attribute :>> reconfigureActive = "/stack/active/a3sys_reconfigure";
            attribute :>> reconfigureShadow = "/stack/shadow/a3sys_reconfigure";
            attribute :>> switchLoad = "/aig/switch_load";
            attribute :>> commandPath = "/fms/command_path";
        }
        part :>> rosAdapter {
            attribute :>> adapterSpec = "a3sys_airship.ros_adapter:AirShipRosAdapter";
        }
    }
}
