/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : SASTankViews.sysml - package SASTankViews
 * Role    : Tank example: the main structural and behavioural views (TK01-TK13). Each view
 *           usage is typed by a view definition of SASViews, so it satisfies the same
 *           viewpoint as the corresponding view of the generic SAS model, exposes model
 *           content of SASTank, SASTankApplication and SASTankSystem, and selects a
 *           rendering. Renderings drawn after these views: model/tank/views/.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package SASTankViews {
    doc
    /*
     * Views of the tank example. Structure: TK01-TK06. Behaviour: TK07-TK13.
     */

    private import Views::*;
    private import StandardViewDefinitions::*;
    private import SASViews::*;

    package Diagrams {

        /* Structure ------------------------------------------------------------------- */
        view <TK01> 'TK01 Tank Supervision Context' : OperationalContextView {
            doc /* SAS (generic core with the tank application), the tank system and the operation console, connected through the generic ports: component states as diagnostics, the controller switch as the active-stack reconfiguration, the process coordinator as the objective command path and mission input. */
            expose SASTankSystem::Structure::TankSupervisionContext;
            expose SASTankSystem::Structure::TankSupervisionContext::*;
            render asInterconnectionDiagram;
        }
        view <TK02> 'TK02 Tank System Decomposition' : PartDecompositionView {
            doc /* Part decomposition of the tank system and its supervision context, with the controller specialisations. */
            expose SASTankSystem::Structure::**;
            render asTreeDiagram;
        }
        view <TK03> 'TK03 Control Loop Interconnection' : PartInterconnectionView {
            doc /* The control loop: sensor, three controllers in hot standby, switch, heater with its cutout, tank and cold inflow; set point from the process coordinator. */
            expose SASTankSystem::Structure::TankSystem::**;
            render asInterconnectionDiagram;
        }
        view <TK04> 'TK04 Items and Ports' : InterfaceDefinitionView {
            doc /* Items, enumerations and ports of the tank system; the generic ports reused from SASArchitecture. */
            expose SASTankSystem::Items::*;
            expose SASTankSystem::Ports::*;
            render asTreeDiagram;
        }
        view <TK05> 'TK05 Self-Model' : MetamodelView {
            doc /* The tank's self-model: values, components, functions and designs, requirements, objectives, parameters and the catalogue (source of the YAML configuration items). */
            expose SASTank::TankPhaseKind;
            expose SASTank::TankApplicationModel::**;
            render asTreeDiagram;
        }
        view <TK06> 'TK06 Application Interface' : PartDecompositionView {
            doc /* The tank application plugged into the generic SAS core: observer, evaluator, effector binding. */
            expose SASTankApplication::**;
            render asTreeDiagram;
        }

        /* Behaviour ------------------------------------------------------------------- */
        view <TK07> 'TK07 Control Period' : BehaviorActionFlowView {
            doc /* One control period: sample, the three controllers in parallel (hot standby), switch, heater, plant, phase. */
            expose SASTankSystem::Behavior::ControlPeriod::**;
        }
        view <TK08> 'TK08 Controller Computation and Faults' : BehaviorActionFlowView {
            doc /* One period of a controller task and the effect of each injected fault. */
            expose SASTankSystem::Behavior::ControllerComputation::**;
        }
        view <TK09> 'TK09 observe_state' : BehaviorStateView {
            doc /* The polymorphic observer (generic, controller, sensor, heater) and the states it reports for a controller. */
            expose SASTankSystem::Behavior::ObserveState;
            expose SASTankSystem::Behavior::ObserveGeneric;
            expose SASTankSystem::Behavior::ObserveController;
            expose SASTankSystem::Behavior::ObserveSensor;
            expose SASTankSystem::Behavior::ObserveHeater;
            expose SASTankSystem::Behavior::ComponentStateMachine::**;
        }
        view <TK10> 'TK10 Controller Availability and Demotion' : BehaviorStateView {
            doc /* A controller as SAS sees it: available, unavailable, demoted (suspect output) until repaired. */
            expose SASTankSystem::Behavior::ControllerAvailabilityMachine::**;
        }
        view <TK11> 'TK11 Temperature Control Configuration' : BehaviorStateView {
            doc /* The design of temperature_control in use: MPC, LQR, PID, changed by SAS decisions or by the operator. */
            expose SASTankSystem::Behavior::TemperatureControlMachine::**;
        }
        view <TK12> 'TK12 Process Phases and Heater Cutout' : BehaviorStateView {
            doc /* SETTLING, REGULATING and SAFE_HOLD; the latched hardware cutout. */
            expose SASTankSystem::Behavior::ProcessPhaseMachine::**;
            expose SASTankSystem::Behavior::HeaterCutoutMachine::**;
        }
        view <TK13> 'TK13 Tank Adaptation Cycle' : BehaviorActionFlowView {
            doc /* One SAS reasoning period over the tank: observe, demote, evaluate, infer, plan, classify by level, effect, log. */
            expose SASTankSystem::Behavior::TankAdaptationCycle::**;
        }
    }
}
