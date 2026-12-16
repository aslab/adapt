/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysTankApplication.sysml - package A3SysTankApplication
 * Role    : Tank example application: the application interface (observation, evaluation,
 *           effector binding) of the Python package lyrical_pkg/applications/tank.
 *           Kept apart from A3SysTank.sysml, whose layout belongs to lyrical_pkg/tools/yaml2sysml.py.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysTankApplication {
    doc
    /*
     * Application interface of the tank example: how A3Sys observes, evaluates and
     * reconfigures a temperature-controlled tank with redundant controllers
     * (A3SysArchitecture::Core::Application). The tank is heated by an electric heater and
     * measured by a probe:
     *
     *   temperature_sensor   temperature probe (first-order lag, noise, heartbeat)
     *   heater               electric heater with a latched hardware cutout at 95 C
     *   mpc_controller       model predictive controller (quality 1.0)
     *   lqr_controller       LQR with integral action (quality 0.8)
     *   pid_controller       PID with conditional integration (quality 0.6)
     *   controller_switch    selects which controller drives the heater
     *
     * The three controllers run in hot standby and realise the same function,
     * temperature_control, through the designs control_mpc, control_lqr and control_pid. A3Sys
     * uses the best usable one (MPC, then LQR, then PID), returns to a better one once it has
     * been healthy for restore_delay_s, and changes the objective to safe_hold (heater off)
     * when no controller is left or the temperature limit is threatened. The state of every
     * component comes from the polymorphic observe_state() of a3sys_tank.observe. The
     * self-model is in package A3SysTank (A3SysTank.sysml).
     */

    public import A3SysTank;
    private import ScalarValues::*;

    /* Application interface: observation, evaluation and reconfiguration of the tank ---------- */
    part def TankApplication :> A3SysArchitecture::Core::Application {
        doc
        /*
         * The tank application (Python package lyrical_pkg/applications/tank). Observes every
         * component with observe_state() (WORKING, DEGRADED, ERROR, STALE, OFF, UNKNOWN; only
         * WORKING and DEGRADED are usable) and demotes a controller that was replaced while it
         * failed to track the set point until it is repaired; derives the tracking error and
         * the controller quality gap; anticipates the tank temperature over
         * prediction_horizon_s with the nominal thermal model. The simulation, A3Sys and the
         * Textual console run in one process: the effect points are served in-process by the
         * tank system and there is no ROS adapter.
         */
        attribute :>> name = "tank";
        attribute :>> pluginSpec = "a3sys_tank.application:TankApplication";
        part componentStates : A3SysArchitecture::Core::ApplicationObserver :> observers;
        part processObserver : A3SysArchitecture::Core::ApplicationObserver :> observers;
        part :>> evaluator;
        part :>> effectors {
            attribute :>> reconfigureActive = "/tank/select_controller";
            attribute :>> commandPath = "/tank/command";
        }
    }
}
