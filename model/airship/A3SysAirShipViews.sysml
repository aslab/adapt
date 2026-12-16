/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * File    : A3SysAirShipViews.sysml - package A3SysAirShipViews
 * Role    : A3Sys applied to AIRSHIP A-1: the main structural and behavioural views of the
 *           application (AS01-AS15). Each view usage is typed by a view definition of
 *           A3SysViews, so it satisfies the same viewpoint as the corresponding view of the
 *           generic A3Sys model (D01-D24), exposes model content of A3SysAirShip,
 *           A3SysAirShipApplication, A3SysAirShipSystem and the generic A-1 parts, and selects
 *           a rendering. Renderings drawn after these views: model/airship/views/.
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysAirShipViews {
    doc
    /*
     * Views of the A-1 application. Structure: AS01-AS07. Behaviour: AS08-AS15. The generic
     * views D03 (A3Sys-C on A-1), D05 (A3Sys-M laptop) and D11 (FMS and A-1) show the same
     * craft without the application; these views add what the application brings.
     */

    private import Views::*;
    private import StandardViewDefinitions::*;
    private import A3SysViews::*;

    package Diagrams {

        /* Structure ------------------------------------------------------------------- */
        view <AS01> 'AS01 A-1 Supervision Context' : OperationalContextView {
            doc /* A-1 with A3Sys-C and the A-1 application on the FMS companion computer, the FCS bridge, the ground segment (GCS, A3Sys Control Console) and the maritime environment. */
            expose A3SysAirShipSystem::Structure::A1SupervisionContext;
            expose A3SysAirShipSystem::Structure::A1SupervisionContext::*;
            expose A3SysAirShipSystem::Structure::A1SupervisionContext::craft::*;
            render asInterconnectionDiagram;
        }
        view <AS02> 'AS02 A-1 Application Decomposition' : PartDecompositionView {
            doc /* The A-1 application plugged into the generic core: observers, evaluator (anticipator, failsafe predictor, hard constraints, trajectory validator, power demand), effector binding, ROS adapter; and the FCS bridge. */
            expose A3SysAirShipApplication::AirShipApplication;
            expose A3SysAirShipSystem::Structure::A1Application;
            expose A3SysAirShipSystem::Structure::A1Evaluator::**;
            expose A3SysAirShipSystem::Structure::A1RosAdapter;
            expose A3SysAirShipSystem::Structure::CraftStateObserver;
            expose A3SysAirShipSystem::Structure::FcsBridge;
            render asTreeDiagram;
        }
        view <AS03> 'AS03 Observation and Effect Paths' : PartInterconnectionView {
            doc /* What A3Sys reads from A-1 and through which observer, and which service each effect point calls, with the level it needs. */
            expose A3SysArchitecture::Core::A3SysCore;
            expose A3SysAirShipSystem::Structure::A1RosAdapter;
            expose A3SysAirShipSystem::Structure::FcsBridge;
            expose A3SysArchitecture::AirshipSystems::FlightManagementSystem;
            expose A3SysArchitecture::AirshipSystems::AigNetwork;
            render asInterconnectionDiagram;
        }
        view <AS04> 'AS04 A3Sys-M Operator Console' : PartInterconnectionView {
            doc /* The A3Sys Operator Console of A3Sys-M: the runtime (mockup world and A3Sys core with the A-1 application, in one process) and the Textual console, driven by the operator. */
            expose A3SysAirShipSystem::Structure::A3SysMOperatorContext::**;
            expose A3SysAirShipSystem::Structure::AirShipRuntime::**;
            expose A3SysAirShipSystem::Structure::AirShipOperatorConsole::**;
            render asInterconnectionDiagram;
        }
        view <AS05> 'AS05 A-1 Self-Model: Components, Functions and Designs' : MetamodelView {
            doc /* Components with their AiG nodes, the functions they realise, and the alternative designs of each function with their quality. */
            expose A3SysAirShip::A1ApplicationModel::*[istype A3SysMetamodel::Component or istype A3SysMetamodel::Function or istype A3SysMetamodel::FunctionDesign];
            render asTreeDiagram;
        }
        view <AS06> 'AS06 A-1 Self-Model: Requirements, Failsafes, Objectives and Values' : MetamodelView {
            doc /* Function requirements R1-R3 and the predicted ones, the two FCS failsafes, the objectives with the fallbacks of reach_destination, the values and the stakeholders who hold them. */
            expose A3SysAirShip::FlightPhaseKind;
            expose A3SysAirShip::A1ApplicationModel::*[istype A3SysMetamodel::FunctionRequirement or istype A3SysMetamodel::FcsFailsafe or istype A3SysMetamodel::Objective or istype A3SysMetamodel::Value or istype A3SysMetamodel::Stakeholder];
            render asTreeDiagram;
        }
        view <AS07> 'AS07 A-1 Catalogue of Adaptations' : MetamodelView {
            doc /* The twelve verified adaptations: kind, target, level, triggers, priority, settle time and value changes. */
            expose A3SysAirShip::A1ApplicationModel::a1_catalogue::**;
            render asTreeDiagram;
        }

        /* Behaviour ------------------------------------------------------------------- */
        view <AS08> 'AS08 Flight Phases of the WIG Craft' : BehaviorStateView {
            doc /* GROUND, HUMP, TAKEOFF, CRUISE, LANDING, LANDED, and the requirements and objectives that apply in each. */
            expose A3SysAirShipSystem::Behavior::FlightPhaseMachine::**;
        }
        view <AS09> 'AS09 Mission Objectives and Fallbacks' : BehaviorStateView {
            doc /* reach_destination and its fallbacks, each reached by an objective adaptation at L5; FCS failsafes act outside this machine. */
            expose A3SysAirShipSystem::Behavior::MissionObjectiveMachine::**;
        }
        view <AS10> 'AS10 GCS Link Supervision (S8)' : BehaviorStateView {
            doc /* R1-R3 of communication_with_gcs, the adaptations they trigger, and the FS_GCS failsafe. */
            expose A3SysAirShipSystem::Behavior::LinkSupervisionMachine::**;
        }
        view <AS11> 'AS11 Height Estimation (S3)' : BehaviorStateView {
            doc /* Power cycle of the altimeter node, then substitution by the best usable height design. */
            expose A3SysAirShipSystem::Behavior::HeightEstimationMachine::**;
        }
        view <AS12> 'AS12 FMS Hosting and Failover (S18)' : BehaviorStateView {
            doc /* The essential FMS nodes on the primary computer, their migration to the secondary, and the power cycle of the primary. */
            expose A3SysAirShipSystem::Behavior::FmsHostingMachine::**;
        }
        view <AS13> 'AS13 A-1 Observation and Anticipation' : BehaviorActionFlowView {
            doc /* The input streams of a cycle, observed in parallel, and the projections of the anticipator and the failsafe predictor, followed by the predicates. */
            expose A3SysAirShipSystem::Behavior::ObserveA1::**;
            expose A3SysAirShipSystem::Behavior::ProjectA1State::**;
        }
        view <AS14> 'AS14 A-1 Adaptation Cycle' : BehaviorActionFlowView {
            doc /* One reasoning period over A-1: observe, evaluate, infer, plan, classify by level, and the effect point chosen by the target of the adaptation. */
            expose A3SysAirShipSystem::Behavior::A1AdaptationCycle::**;
        }
        view <AS15> 'AS15 Operator Console Loop' : BehaviorActionFlowView {
            doc /* The console tick (0.1 s) and the runtime step (0.2 s simulated): world, scenario events, observation, heartbeats, A3Sys cycle, samples. */
            expose A3SysAirShipSystem::Behavior::ConsoleTick::**;
            expose A3SysAirShipSystem::Behavior::StepRuntime::**;
        }
    }
}
