/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysTankViews.sysml - package A3SysTankViews
 * Role    : Tank example: the main structural and behavioural views (TK01-TK13). Each view
 *           usage is typed by a view definition of A3SysViews, so it satisfies the same
 *           viewpoint as the corresponding view of the generic A3Sys model, exposes model
 *           content of A3SysTank, A3SysTankApplication and A3SysTankSystem, and selects a
 *           rendering. Renderings drawn after these views: model/tank/views/.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysTankViews {
    doc
    /*
     * Views of the tank example. Structure: TK01-TK06. Behaviour: TK07-TK13.
     */

    private import Views::*;
    private import StandardViewDefinitions::*;
    private import A3SysViews::*;

    package Diagrams {

        /* Structure ------------------------------------------------------------------- */
        view <TK01> 'TK01 Tank Supervision Context' : OperationalContextView {
            doc /* A3Sys (generic core with the tank application), the tank system and the operation console, connected through the generic ports: component states as diagnostics, the controller switch as the active-stack reconfiguration, the process coordinator as the objective command path and mission input. */
            expose A3SysTankSystem::Structure::TankSupervisionContext;
            expose A3SysTankSystem::Structure::TankSupervisionContext::*;
            render asInterconnectionDiagram;
        }
        view <TK02> 'TK02 Tank System Decomposition' : PartDecompositionView {
            doc /* Part decomposition of the tank system and its supervision context, with the controller specialisations. */
            expose A3SysTankSystem::Structure::**;
            render asTreeDiagram;
        }
        view <TK03> 'TK03 Control Loop Interconnection' : PartInterconnectionView {
            doc /* The control loop: sensor, three controllers in hot standby, switch, heater with its cutout, tank and cold inflow; set point from the process coordinator. */
            expose A3SysTankSystem::Structure::TankSystem::**;
            render asInterconnectionDiagram;
        }
        view <TK04> 'TK04 Items and Ports' : InterfaceDefinitionView {
            doc /* Items, enumerations and ports of the tank system; the generic ports reused from A3SysArchitecture. */
            expose A3SysTankSystem::Items::*;
            expose A3SysTankSystem::Ports::*;
            render asTreeDiagram;
        }
        view <TK05> 'TK05 Self-Model' : MetamodelView {
            doc /* The tank's self-model: values, components, functions and designs, requirements, objectives, parameters and the catalogue (source of the YAML configuration items). */
            expose A3SysTank::TankPhaseKind;
            expose A3SysTank::TankApplicationModel::**;
            render asTreeDiagram;
        }
        view <TK06> 'TK06 Application Interface' : PartDecompositionView {
            doc /* The tank application plugged into the generic A3Sys core: observer, evaluator, effector binding. */
            expose A3SysTankApplication::**;
            render asTreeDiagram;
        }

        /* Behaviour ------------------------------------------------------------------- */
        view <TK07> 'TK07 Control Period' : BehaviorActionFlowView {
            doc /* One control period: sample, the three controllers in parallel (hot standby), switch, heater, plant, phase. */
            expose A3SysTankSystem::Behavior::ControlPeriod::**;
        }
        view <TK08> 'TK08 Controller Computation and Faults' : BehaviorActionFlowView {
            doc /* One period of a controller task and the effect of each injected fault. */
            expose A3SysTankSystem::Behavior::ControllerComputation::**;
        }
        view <TK09> 'TK09 observe_state' : BehaviorStateView {
            doc /* The polymorphic observer (generic, controller, sensor, heater) and the states it reports for a controller. */
            expose A3SysTankSystem::Behavior::ObserveState;
            expose A3SysTankSystem::Behavior::ObserveGeneric;
            expose A3SysTankSystem::Behavior::ObserveController;
            expose A3SysTankSystem::Behavior::ObserveSensor;
            expose A3SysTankSystem::Behavior::ObserveHeater;
            expose A3SysTankSystem::Behavior::ComponentStateMachine::**;
        }
        view <TK10> 'TK10 Controller Availability and Demotion' : BehaviorStateView {
            doc /* A controller as A3Sys sees it: available, unavailable, demoted (suspect output) until repaired. */
            expose A3SysTankSystem::Behavior::ControllerAvailabilityMachine::**;
        }
        view <TK11> 'TK11 Temperature Control Configuration' : BehaviorStateView {
            doc /* The design of temperature_control in use: MPC, LQR, PID, changed by A3Sys decisions or by the operator. */
            expose A3SysTankSystem::Behavior::TemperatureControlMachine::**;
        }
        view <TK12> 'TK12 Process Phases and Heater Cutout' : BehaviorStateView {
            doc /* SETTLING, REGULATING and SAFE_HOLD; the latched hardware cutout. */
            expose A3SysTankSystem::Behavior::ProcessPhaseMachine::**;
            expose A3SysTankSystem::Behavior::HeaterCutoutMachine::**;
        }
        view <TK13> 'TK13 Tank Adaptation Cycle' : BehaviorActionFlowView {
            doc /* One A3Sys reasoning period over the tank: observe, demote, evaluate, infer, plan, classify by level, effect, log. */
            expose A3SysTankSystem::Behavior::TankAdaptationCycle::**;
        }
    }
}
