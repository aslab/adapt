/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysTankSystem.sysml - package A3SysTankSystem
 * Role    : Tank example: structure and behaviour of the supervised system (tank, sensor,
 *           heater, three redundant controllers, controller switch, process coordinator,
 *           operation console) and of its supervision by A3Sys. Implemented by the Python
 *           package lyrical_pkg/applications/tank (plant.py, controllers.py, system.py,
 *           observe.py, application.py, console.py). Views in A3SysTankViews.sysml.
 *           The self-model content is in A3SysTank.sysml, the application interface in
 *           A3SysTankApplication.sysml.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysTankSystem {
    doc
    /*
     * The tank example of A3Sys (article ASLab A-2026-006). A tank is heated by an electric
     * heater and measured by a probe. Three controllers (MPC, LQR, PID) run in hot standby
     * and a controller switch passes the output of the active one to the heater. A3Sys keeps
     * the best usable controller in charge (MPC, then LQR, then PID), and the objective falls
     * back to a safe hold with the heater off when none is left. The state of every
     * component is judged by the polymorphic function observe_state(). A hardware cutout at
     * 95 C acts whatever the software does.
     */

    public import Items::*;
    public import Ports::*;
    public import Structure::*;
    public import Behavior::*;

    /* ======================================================================================== */
    package Items {
        doc /* What flows between the parts of the tank system. */
        private import ScalarValues::*;

        enum def ComponentStateKind {
            doc /* Result of observe_state(): only WORKING and DEGRADED are usable. */
            WORKING;    /* doing its job */
            DEGRADED;   /* doing its job, with a problem worth reporting */
            ERROR;      /* alive, but not doing its job */
            STALE;      /* no sign of life (no heartbeat) */
            OFF;        /* switched off, e.g. by a protection */
            UNKNOWN;    /* nothing to judge from */
        }
        enum def ControllerFaultKind {
            doc /* Faults that can be injected into a controller (fault injection on tank_m only). */
            exception;  /* every computation raises */
            hang;       /* the task stops: no output, no heartbeat */
            nan;        /* the output is not a number */
            stuck;      /* the output is stuck at full power, the task looks healthy */
            overrun;    /* computation takes 1.5 control periods */
        }
        enum def ProcessObjectiveKind {
            doc /* Objectives of the self-model that the tank can be commanded to (kind 0 of the command path). */
            maintain_temperature;
            safe_hold;
        }

        item def TemperatureSample { doc /* Temperature of the tank, true or measured. */ attribute value_c : Real; attribute stamp_s : Real; }
        item def Heat { doc /* Heat flow into or out of the tank (heater, cold inflow). */ attribute power_w : Real; }
        item def PowerCommand { doc /* Heater power commanded by the controller switch. */ attribute power_w : Real; }
        item def AppliedPower { doc /* Heater power actually delivered, measured from the heater current. */ attribute power_w : Real; }
        item def ControlOutput {
            doc /* Output of a controller in one control period, with its health signals. */
            attribute power_w : Real;
            attribute heartbeat_s : Real;
            attribute consecutiveErrors : Integer;
            attribute deadlineMisses : Integer;
            attribute generation : Integer;
        }
        item def Setpoint { attribute value_c : Real; }
        item def StateReport {
            doc /* What observe_state() returns: a state, a human-readable detail and the figures it was judged from. */
            attribute componentState : ComponentStateKind;
            attribute detail : String;
            attribute metrics : String[0..*];
        }
        item def OperatorAction {
            doc /* An action at the operation console: set point, cold inflow, manual selection, fault injection, repair, resume. */
            attribute kind : String;
            attribute argument : String[0..1];
        }
    }

    /* ======================================================================================== */
    package Ports {
        doc /* Port definitions, provider side; users connect through conjugated ports (~). */
        private import Items::*;

        port def TemperaturePort { out item temperature : TemperatureSample; }
        port def HeatPort { out item heat : Heat; }
        port def PowerCommandPort { doc /* Heater side: the command is received. */ in item command : PowerCommand; }
        port def AppliedPowerPort { out item applied : AppliedPower; }
        port def ControlOutputPort { out item output : ControlOutput; }
        port def SetpointPort { out item setpoint : Setpoint; }
        port def StateReportPort { doc /* observe_state() report of a component. */ out item report : StateReport; }
        port def OperatorPort { doc /* Tank side of the operator's actions. */ in item operatorAction : OperatorAction; }
    }

    /* ======================================================================================== */
    package Structure {
        doc /* Parts of the tank system and of its supervision. */
        private import ScalarValues::*;
        private import Items::*;
        private import Ports::*;
        private import A3SysArchitecture::Ports::*;
        private import A3SysArchitecture::Core::A3SysCore;

        /* Physical plant ---------------------------------------------------------------- */
        part def Tank {
            doc
            /*
             * The tank: one thermal capacity with losses to the ambient,
             * C dT/dt = P - UA (T - Ta) - Pd. Values of the simulated (true) tank; the
             * controllers and A3Sys use the nominal model C = 8000 J/K, UA = 30 W/K.
             * Not a component of the self-model: it is what the components act on.
             */
            attribute capacity_j_per_k : Real = 8400.0;
            attribute ua_w_per_k : Real = 33.0;
            attribute ambient_c : Real = 20.0;
            port heatIn : ~HeatPort;
            port disturbanceIn : ~HeatPort;
            port temperatureOut : TemperaturePort;
        }
        part def ColdInflow {
            doc /* A disturbance, not a fault: 800 W of heat drawn when on (operator key d, scenario T9). */
            attribute power_w : Real = 800.0;
            attribute on : Boolean;
            port heatOut : HeatPort;
        }

        /* Components of the self-model -------------------------------------------------- */
        abstract part def TankComponent {
            doc /* A component of the self-model: has a heartbeat and is judged by observe_state(). */
            attribute heartbeat_s : Real;
            port stateOut : StateReportPort;
        }
        part def TemperatureSensor :> TankComponent {
            doc /* Temperature probe: first-order lag, Gaussian noise, valid range, heartbeat. */
            attribute lag_s : Real = 2.0;
            attribute noise_k : Real = 0.03;
            attribute rangeLow_c : Real = -20.0;
            attribute rangeHigh_c : Real = 150.0;
            attribute heartbeatTimeout_s : Real = 1.0;
            port temperatureIn : ~TemperaturePort;
            port measurementOut : TemperaturePort;
        }
        part def SafetyCutout {
            doc /* Bimetal thermostat, outside every controller and outside A3Sys: trips at 95 C and latches; reset by an operator below 85 C. */
            attribute trip_c : Real = 95.0;
            attribute reset_c : Real = 85.0;
            attribute tripped : Boolean;
            port temperatureIn : ~TemperaturePort;
            exhibit state cutoutStates : Behavior::HeaterCutoutMachine;
        }
        part def Heater :> TankComponent {
            doc /* Electric heater, 0-3 kW, 230 V supply; reports the current it draws. */
            attribute max_w : Real = 3000.0;
            attribute supply_v : Real = 230.0;
            attribute current_a : Real;
            port commandIn : PowerCommandPort;
            port heatOut : HeatPort;
            port appliedOut : AppliedPowerPort;
            port tankTemperatureIn : ~TemperaturePort;
            part cutout : SafetyCutout;
            bind tankTemperatureIn = cutout.temperatureIn;
        }
        abstract part def Controller :> TankComponent {
            doc
            /*
             * A temperature controller task. Runs every control period in hot standby: computes
             * its output from the measurement, the set point and the power applied over the last
             * period. Keeps its own state (initialised once from the applied power), so that a
             * faulty active controller does not wind it up. repair() clears the fault and starts
             * a new generation.
             */
            attribute period_s : Real = 1.0;
            attribute quality : Real;
            attribute fault : ControllerFaultKind[0..1];
            attribute generation : Integer;
            port measurementIn : ~TemperaturePort;
            port setpointIn : ~SetpointPort;
            port appliedIn : ~AppliedPowerPort;
            port outputOut : ControlOutputPort;
            perform action computation : Behavior::ControllerComputation;
            exhibit state health : Behavior::ComponentStateMachine;
        }
        part def MpcController :> Controller {
            doc /* Linear MPC, 30-step horizon, heater limits as constraints, disturbance observer (offset-free); FISTA with adjoint gradient, 120 iterations. */
            attribute :>> quality = 1.0;
            attribute horizon : Integer = 30;
            attribute q : Real = 1.0;
            attribute r : Real = 1.0E-7;
            attribute rMove : Real = 4.0E-6;
            attribute iterations : Integer = 120;
            attribute observerGain : Real = 0.3;
        }
        part def LqrController :> Controller {
            doc /* LQR with integral action on the 2x2 augmented system, feed-forward of the steady power; integral bounded to 30 % of full power. */
            attribute :>> quality = 0.8;
            attribute kError_w_per_k : Real = 793.6;
            attribute kIntegral_w_per_ks : Real = 13.43;
        }
        part def PidController :> Controller {
            doc /* PID, derivative on the measurement (4 s filter), conditional integration. */
            attribute :>> quality = 0.6;
            attribute kp_w_per_k : Real = 500.0;
            attribute ki_w_per_ks : Real = 5.0;
            attribute kd_ws_per_k : Real = 200.0;
            attribute derivativeFilter_s : Real = 4.0;
        }
        part def ControllerSwitch :> TankComponent {
            doc
            /*
             * Passes the output of the active controller to the heater if it is fresh (two
             * periods), error-free, finite and within 0-3 kW; otherwise commands 0 W (its own
             * fail-safe). Selection: the effect point of A3Sys reconfiguration (refuses requests
             * stamped below L4) and the operator's manual selection. No observer of its own:
             * the generic observe_state() applies (heartbeat).
             */
            attribute activeDesign : String = "control_mpc";
            attribute heartbeatTimeout_s : Real = 2.0;
            port mpcIn : ~ControlOutputPort;
            port lqrIn : ~ControlOutputPort;
            port pidIn : ~ControlOutputPort;
            port commandOut : ~PowerCommandPort;
            port selection : LifecyclePort;
            perform action apply : Behavior::ApplyActiveOutput;
            exhibit state configuration : Behavior::TemperatureControlMachine;
        }

        /* Process coordination and operation -------------------------------------------- */
        part def ProcessCoordinator {
            doc
            /*
             * The process side of the tank system (system.py): the set point (25-85 C), the
             * phase (SETTLING, REGULATING, SAFE_HOLD) and the objective. Serves the objective
             * command path of A3Sys (refuses requests stamped below L5; kind 0, argument
             * maintain_temperature or safe_hold), and the operator's actions.
             */
            attribute setpoint_c : Real = 60.0;
            attribute activeObjective : ProcessObjectiveKind = ProcessObjectiveKind::maintain_temperature;
            port setpointOut : SetpointPort;
            port measurementIn : ~TemperaturePort;
            port commandPath : CommandPathPort;
            port missionOut : MissionPort;
            port operatorIn : OperatorPort;
            exhibit state phases : Behavior::ProcessPhaseMachine;
        }
        part def TankOperationConsole {
            doc
            /*
             * The Textual console (console.py): level banner, tank panel with history and
             * anticipation, components table (observe_state next to the A3Sys view), self-model
             * statuses, decisions and events; keys for faults, repair, manual selection, level,
             * pre-approval and confirmation, set point, cold inflow, resume.
             */
            port link : ~ConsoleLinkPort;
            port operatorOut : ~OperatorPort;
            part banner;
            part tankPanel;
            part componentsTable;
            part selfModelPanel;
            part decisionLog;
            part keyBindings;
        }

        /* Process observation by the tank application ------------------------------------- */
        part def ProcessObserver :> A3SysArchitecture::Core::ApplicationObserver {
            doc /* observe_system(): the measured temperature and the applied heater power -> metrics tank_temperature_c, tracking_error_c and heater_power_w (with the set point and the controller quality gap). */
            port measurementIn : ~TemperaturePort;
            port appliedPowerIn : ~AppliedPowerPort;
        }

        /* The tank system -------------------------------------------------------------- */
        part def TankSystem {
            doc /* The supervised system: plant, components and their control loop (TankSystem in system.py). */
            part tank : Tank;
            part inflow : ColdInflow;
            part sensor : TemperatureSensor;
            part heater : Heater;
            part mpc : MpcController;
            part lqr : LqrController;
            part pid : PidController;
            part controllerSwitch : ControllerSwitch;
            part coordinator : ProcessCoordinator;

            port sensorStateOut : StateReportPort;
            port heaterStateOut : StateReportPort;
            port mpcStateOut : StateReportPort;
            port lqrStateOut : StateReportPort;
            port pidStateOut : StateReportPort;
            port controllerSwitchStateOut : StateReportPort;
            port measurementOut : TemperaturePort;
            port appliedPowerOut : AppliedPowerPort;
            port selection : LifecyclePort;
            port commandPath : CommandPathPort;
            port mission : MissionPort;
            port operator : OperatorPort;

            /* control loop */
            connect tank.temperatureOut to sensor.temperatureIn;
            connect tank.temperatureOut to heater.tankTemperatureIn;
            connect sensor.measurementOut to mpc.measurementIn;
            connect sensor.measurementOut to lqr.measurementIn;
            connect sensor.measurementOut to pid.measurementIn;
            connect sensor.measurementOut to coordinator.measurementIn;
            connect coordinator.setpointOut to mpc.setpointIn;
            connect coordinator.setpointOut to lqr.setpointIn;
            connect coordinator.setpointOut to pid.setpointIn;
            connect heater.appliedOut to mpc.appliedIn;
            connect heater.appliedOut to lqr.appliedIn;
            connect heater.appliedOut to pid.appliedIn;
            connect mpc.outputOut to controllerSwitch.mpcIn;
            connect lqr.outputOut to controllerSwitch.lqrIn;
            connect pid.outputOut to controllerSwitch.pidIn;
            connect controllerSwitch.commandOut to heater.commandIn;
            connect heater.heatOut to tank.heatIn;
            connect inflow.heatOut to tank.disturbanceIn;

            /* boundary: what A3Sys and the operator see and act on */
            bind selection = controllerSwitch.selection;
            bind commandPath = coordinator.commandPath;
            bind mission = coordinator.missionOut;
            bind operator = coordinator.operatorIn;
            bind sensorStateOut = sensor.stateOut;
            bind heaterStateOut = heater.stateOut;
            bind mpcStateOut = mpc.stateOut;
            bind lqrStateOut = lqr.stateOut;
            bind pidStateOut = pid.stateOut;
            bind controllerSwitchStateOut = controllerSwitch.stateOut;
            bind measurementOut = sensor.measurementOut;
            bind appliedPowerOut = heater.appliedOut;
        }

        /* Context: A3Sys supervising the tank ------------------------------------------ */
        part def TankSupervisionContext {
            doc
            /*
             * The tank under A3Sys (deployment tank_m; tank_soi has ceiling L2 and no
             * objective command path). The generic A3Sys core is used unchanged, with the tank
             * application plugged in. In the example all of this runs in one Python process
             * (runtime.py); the ports are those of a distributed deployment, as on the AIRSHIP
             * A-1 craft: component states as diagnostics, the switch as the active-stack
             * reconfiguration service, the coordinator as the objective command path.
             */
            part system : TankSystem;
            part a3sys : A3SysCore {
                part :>> application : A3SysTankApplication::TankApplication {
                    part :>> processObserver : ProcessObserver;
                }
                port measurementIn : ~TemperaturePort;      // tank application ports on the usage
                port appliedPowerIn : ~AppliedPowerPort;
                bind measurementIn = application.processObserver.measurementIn;
                bind appliedPowerIn = application.processObserver.appliedPowerIn;
            }
            part console : TankOperationConsole;
            part operator {
                doc /* The plant operator: sets the authority level, confirms decisions, repairs controllers. */
            }

            connect system.sensorStateOut to a3sys.diagnosticsIn;
            connect system.heaterStateOut to a3sys.diagnosticsIn;
            connect system.mpcStateOut to a3sys.diagnosticsIn;
            connect system.lqrStateOut to a3sys.diagnosticsIn;
            connect system.pidStateOut to a3sys.diagnosticsIn;
            connect system.controllerSwitchStateOut to a3sys.diagnosticsIn;
            connect system.mission to a3sys.missionIn;
            connect system.measurementOut to a3sys.measurementIn;
            connect system.appliedPowerOut to a3sys.appliedPowerIn;
            connect a3sys.activeLifecycleOut to system.selection;
            connect a3sys.commandPathOut to system.commandPath;
            connect a3sys.consoleLink to console.link;
            connect console.operatorOut to system.operator;
            connect operator to console {
                doc /* The plant operator works with the tank through the operation console. */
            }
        }

        part tankSupervision : TankSupervisionContext;
    }

    /* ======================================================================================== */
    package Behavior {
        doc /* Behaviour of the tank system and of its supervision. */
        private import ScalarValues::*;
        private import Items::*;

        /* Signals -------------------------------------------------------------------- */
        package Signals {
            attribute def ControlTick { doc /* Every control period (1 s). */ }
            attribute def ReasoningTick { doc /* Every A3Sys reasoning period (1 s). */ }
            attribute def HeartbeatLost { doc /* No heartbeat for 3 control periods (controller), 1 s (sensor), the timeout (others). */ }
            attribute def HeartbeatResumed;
            attribute def ComputationFailed { doc /* The control law raised, or the output is not a valid power. */ }
            attribute def ValidOutput;
            attribute def DeadlineMissed { doc /* A deadline miss among the last 10 periods. */ }
            attribute def DeadlinesMet { doc /* No deadline miss among the last 10 periods. */ }
            attribute def CutoutTripped;
            attribute def CutoutReset;
            attribute def Repaired { doc /* Restart: fault cleared, new generation. */ }
            attribute def StateUnusable { doc /* observe_state() is ERROR, STALE, OFF or UNKNOWN. */ }
            attribute def StateUsable { doc /* observe_state() is WORKING or DEGRADED. */ }
            attribute def ReplacedWhileTrackingViolated { doc /* The controller was replaced while temperature_tracking was violated and it looked usable: its output is suspect. */ }
            attribute def DesignSelected { attribute design : String; }
            attribute def SafeHoldCommanded;
            attribute def ResumeRequested;
            attribute def OverTemperature { attribute temperature_c : Real; }
            attribute def InBand { doc /* Within 1 K of the set point for 15 s. */ }
            attribute def SetpointChanged;
        }
        private import Signals::*;

        /* observe_state(): one function, one implementation per kind of component -------- */
        abstract calc def ObserveState {
            doc
            /*
             * observe_state(component, now): the state of any component (functools.singledispatch).
             * The generic implementation applies to anything with a heartbeat; each kind of
             * component may register its own. The caller never needs to know what it observes.
             */
            in component : Structure::TankComponent;
            in now_s : Real;
            return report : StateReport;
        }
        calc def ObserveGeneric :> ObserveState {
            doc /* Generic: STALE after the heartbeat timeout, else WORKING; UNKNOWN without a heartbeat. Applies to the controller switch. */
        }
        calc def ObserveController :> ObserveState {
            doc /* STALE: no heartbeat for 3 periods; ERROR: failed periods or invalid output; DEGRADED: deadline misses; else WORKING. A stuck output looks WORKING. */
            in component : Structure::Controller :>> ObserveState::component;
        }
        calc def ObserveSensor :> ObserveState {
            doc /* STALE: no sample for 1 s; ERROR: reading out of range; else WORKING. */
            in component : Structure::TemperatureSensor :>> ObserveState::component;
        }
        calc def ObserveHeater :> ObserveState {
            doc /* OFF: cutout tripped; ERROR: measured power differs from the command by more than 5 % of full power; else WORKING. */
            in component : Structure::Heater :>> ObserveState::component;
        }

        /* State machines -------------------------------------------------------------- */
        state def ComponentStateMachine {
            doc /* The state reported by observe_state() for a controller (the same lattice applies to every component). */
            entry; then working;
            state working;
            state degraded;
            state error;
            state stale;
            transition working_degraded first working accept DeadlineMissed then degraded;
            transition degraded_working first degraded accept DeadlinesMet then working;
            transition working_error first working accept ComputationFailed then error;
            transition degraded_error first degraded accept ComputationFailed then error;
            transition error_working first error accept ValidOutput then working;
            transition working_stale first working accept HeartbeatLost then stale;
            transition degraded_stale first degraded accept HeartbeatLost then stale;
            transition error_stale first error accept HeartbeatLost then stale;
            transition stale_working first stale accept HeartbeatResumed then working;
            transition error_repaired first error accept Repaired then working;
            transition stale_repaired first stale accept Repaired then working;
        }

        state def ControllerAvailabilityMachine {
            doc
            /*
             * A controller as A3Sys sees it (application.py): available when observe_state() is
             * usable and the controller is not demoted. Demotion catches the stuck output, which
             * observe_state() cannot see: a controller replaced while the tracking requirement
             * was violated, and which looked usable, stays unavailable until repaired. Available
             * for restore_delay_s (10 s) makes it a candidate for restore_preferred_controller.
             */
            entry; then available;
            state available;
            state unavailable;
            state demoted;
            transition available_unavailable first available accept StateUnusable then unavailable;
            transition unavailable_available first unavailable accept StateUsable then available;
            transition available_demoted first available accept ReplacedWhileTrackingViolated then demoted;
            transition demoted_available first demoted accept Repaired then available;
            transition unavailable_repaired first unavailable accept Repaired then available;
        }

        state def TemperatureControlMachine {
            doc
            /*
             * The design of temperature_control in use, as selected through the controller
             * switch. The order MPC, LQR, PID is not written here: each DesignSelected comes from
             * the generic rule of the metacontroller, the available design with the highest
             * quality other than the current one (switch_controller), or from
             * restore_preferred_controller, or from the operator.
             */
            entry; then mpcInCharge;
            state mpcInCharge { doc /* control_mpc, quality 1.0 */ }
            state lqrInCharge { doc /* control_lqr, quality 0.8 */ }
            state pidInCharge { doc /* control_pid, quality 0.6 */ }
            transition mpc_lqr first mpcInCharge accept s : DesignSelected if s.design == "control_lqr" then lqrInCharge;
            transition mpc_pid first mpcInCharge accept s : DesignSelected if s.design == "control_pid" then pidInCharge;
            transition lqr_pid first lqrInCharge accept s : DesignSelected if s.design == "control_pid" then pidInCharge;
            transition lqr_mpc first lqrInCharge accept s : DesignSelected if s.design == "control_mpc" then mpcInCharge;
            transition pid_lqr first pidInCharge accept s : DesignSelected if s.design == "control_lqr" then lqrInCharge;
            transition pid_mpc first pidInCharge accept s : DesignSelected if s.design == "control_mpc" then mpcInCharge;
        }

        state def ProcessPhaseMachine {
            doc /* Mission phases of the tank (TankPhaseKind): temperature_tracking applies only in REGULATING; SAFE_HOLD completes maintain_temperature. */
            entry; then settling;
            state settling { doc /* SETTLING: heating up or after a set-point change. */ }
            state regulating { doc /* REGULATING: within 1 K of the set point for 15 s. */ }
            state safeHold { doc /* SAFE_HOLD: objective safe_hold, heater off. */ }
            transition settling_regulating first settling accept InBand then regulating;
            transition regulating_settling first regulating accept SetpointChanged then settling;
            transition settling_safeHold first settling accept SafeHoldCommanded then safeHold;
            transition regulating_safeHold first regulating accept SafeHoldCommanded then safeHold;
            transition safeHold_settling first safeHold accept ResumeRequested then settling;
        }

        state def HeaterCutoutMachine {
            doc /* The bimetal cutout: trips at 95 C and latches; an operator resets it below 85 C. */
            entry; then armed;
            state armed;
            state tripped { doc /* heater off; observe_state(heater) = OFF */ }
            transition armed_tripped first armed accept t : OverTemperature if t.temperature_c >= 95.0 then tripped;
            transition tripped_armed first tripped accept CutoutReset then armed;
        }

        /* Actions --------------------------------------------------------------------- */
        action def SampleTemperature { out measurement : TemperatureSample; }
        action def ComputeControlLaw { in measurement : TemperatureSample; in setpoint : Setpoint; in applied : AppliedPower; out output : ControlOutput; }
        action def ApplyActiveOutput {
            doc /* The switch: the active output if fresh, error-free, finite and within 0-3 kW, else 0 W. */
            in mpcOutput : ControlOutput; in lqrOutput : ControlOutput; in pidOutput : ControlOutput;
            out command : PowerCommand;
        }
        action def UpdateHeater { doc /* Deliver the command unless the cutout has tripped; trip at 95 C. */ in command : PowerCommand; out applied : AppliedPower; }
        action def IntegratePlant { doc /* C dT/dt = P - UA (T - Ta) - Pd over the step. */ in applied : AppliedPower; }
        action def UpdatePhase { doc /* SETTLING to REGULATING after 15 s within 1 K; SAFE_HOLD under the safe_hold objective. */ in measurement : TemperatureSample; }

        action def ControlPeriod {
            doc /* One control period of the tank system (TankSystem.step, every 1 s; the plant is integrated every 0.1 s). All three controllers compute: hot standby. */
            first start;
            then action sample : SampleTemperature;
            then fork controllersFork;
                then runMpc;
                then runLqr;
                then runPid;
            action runMpc : ControllerComputation { in measurement = sample.measurement; }
            action runLqr : ControllerComputation { in measurement = sample.measurement; }
            action runPid : ControllerComputation { in measurement = sample.measurement; }
            first runMpc then controllersJoin;
            first runLqr then controllersJoin;
            first runPid then controllersJoin;
            join controllersJoin;
            first controllersJoin then switchOutput;
            action switchOutput : ApplyActiveOutput {
                in mpcOutput = runMpc.output;
                in lqrOutput = runLqr.output;
                in pidOutput = runPid.output;
            }
            then action heat : UpdateHeater { in command = switchOutput.command; }
            then action integrate : IntegratePlant { in applied = heat.applied; }
            then action phase : UpdatePhase { in measurement = sample.measurement; }
            then done;
        }

        action def ControllerComputation {
            doc /* Controller.run(): one period of a controller task, with the effect of each injected fault. */
            in measurement : TemperatureSample;
            in fault : ControllerFaultKind[0..1];
            out output : ControlOutput;
            first start;
            then decide;
                if fault == ControllerFaultKind::hang then done;
                else beat;
            action beat { doc /* heartbeat */ }
            then decide;
                if fault == ControllerFaultKind::exception then fail;
                else law;
            action fail { doc /* count a failed period: consecutive errors */ }
            then record;
            action law : ComputeControlLaw { in measurement = ControllerComputation::measurement; }
            then decide;
                if fault == ControllerFaultKind::nan then corruptNan;
                if fault == ControllerFaultKind::stuck then corruptStuck;
                else publish;
            action corruptNan { doc /* output = NaN */ }
            then record;
            action corruptStuck { doc /* output = full power: valid, but wrong */ }
            then record;
            action publish { doc /* output = control law */ }
            then record;
            action record { doc /* execution time: 1.5 periods on overrun; deadline miss recorded */ }
            then done;
        }

        action def TankAdaptationCycle {
            doc
            /*
             * One A3Sys reasoning period over the tank (generic AutonomicCycle, with the tank
             * application's observation and evaluation). Monitor: observe_state() on every
             * component, demotion, metrics. Evaluate: project the temperature 60 s ahead.
             * Analyse: closed-world inference over the self-model. Plan: catalogue triggers,
             * priority, best available design. Execute: by authority level, at a level-checked
             * effect point.
             */
            first start;
            then action observeComponents { doc /* observe_state() on sensor, heater, switch and the three controllers */ }
            then action demote { doc /* demote a controller replaced while temperature_tracking was violated; clear on repair */ }
            then action publishMetrics { doc /* tank_temperature_c, tracking_error_c, heater_power_w, controller_quality_gap; objective and phase */ }
            then action evaluate { doc /* predicted_temperature_c (60 s), time_to_temperature_limit_s; overtemperature anticipation */ }
            then action infer { doc /* designs, functions, objectives, values; requirement statuses */ }
            then action plan { doc /* triggered adaptations; highest priority; settle time and attempts; best available design for a substitution */ }
            then action classify { doc /* L1 would-have, L2-L3 advised, L4 confirmation or pre-approval, L5 executed; objective change needs L5 */ }
            then action effect { doc /* switch: select design (refused below L4); coordinator: objective (refused below L5); console: advice */ }
            then action log { doc /* decision record with trigger and declared value changes */ }
            then done;
        }
    }
}
