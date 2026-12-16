/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysViews.sysml - package A3SysViews
 * Baseline: A3Sys OpsCon v3.0 (all sections; figures 1-7 and tables 5-13)
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysViews {
    doc
    /*
     * Viewpoints, views and diagrams of the A3Sys model v3.0. Each viewpoint frames concerns of
     * A3SysConcerns; each view definition satisfies a viewpoint and specialises a SysML v2
     * standard view definition; each view usage exposes model content and selects a
     * rendering. D-views are diagrams, T-views are tables or text.
     */

    private import Views::*;
    private import StandardViewDefinitions::*;
    private import A3SysConcerns::*;

    /* ======================================================================================== */
    /* Viewpoints                                                                               */
    /* ======================================================================================== */

    viewpoint stakeholderViewpoint {
        doc /* Who has an interest in A3Sys and what are their concerns? */
        frame safety;
        frame humanAuthority;
        frame missionAchievement;
        frame explainability;
        frame operatorWorkload;
    }
    viewpoint requirementsViewpoint {
        doc /* What must A3Sys do, from which grant provision and need does each requirement derive? */
        frame grantCoverage;
        frame modelTraceability;
        frame selfAwareness;
        frame anticipation;
        frame adaptation;
    }
    viewpoint authorityViewpoint {
        doc /* Which levels exist, who changes them, where are they enforced? (OpsCon 5.2, 5.3.1) */
        frame humanAuthority;
        frame authorityControl;
        frame safety;
    }
    viewpoint contextViewpoint {
        doc /* How does A3Sys interact with the crew, FMS, FCS, GCS, T5.4 and the environment? */
        frame interoperability;
        frame explainability;
    }
    viewpoint deploymentViewpoint {
        doc /* Which deployments exist, what does each run on, with which ceiling, highest adaptation mode and fault injection? (OpsCon 5.4, Table 9) */
        frame deployability;
        frame testability;
        frame openness;
        frame independentDevelopment;
    }
    viewpoint structureViewpoint {
        doc /* Which parts make up the A3Sys core, console and package? */
        frame systemBreakdown;
        frame computationalFeasibility;
    }
    viewpoint interconnectionViewpoint {
        doc /* Through which ports, topics, services and links are the parts connected? */
        frame interoperability;
        frame systemBreakdown;
    }
    viewpoint selfModelViewpoint {
        doc /* What knowledge does the metacontroller hold (AIRSHIP metamodel and SysSelf value layer)? */
        frame selfAwareness;
        frame modelTraceability;
    }
    viewpoint behaviorViewpoint {
        doc /* How do the autonomic cycle, the enforcement guard and the state machines behave? */
        frame selfAwareness;
        frame adaptation;
        frame authorityControl;
        frame computationalFeasibility;
    }
    viewpoint scenarioViewpoint {
        doc /* How does A3Sys behave in scenarios S1-S19 at each level and deployment? */
        frame safety;
        frame anticipation;
        frame adaptation;
        frame powerDemand;
    }
    viewpoint verificationViewpoint {
        doc /* How and where is each requirement satisfied and verified, and is every GA provision covered? */
        frame testability;
        frame modelTraceability;
        frame grantCoverage;
    }

    /* ======================================================================================== */
    /* View definitions                                                                         */
    /* ======================================================================================== */

    view def StakeholderConcernView :> GeneralView {
        satisfy stakeholderViewpoint;
        filter @SysML::PartDefinition or @SysML::ConcernDefinition or @SysML::ConcernUsage;
    }
    view def RequirementsView :> GeneralView {
        satisfy requirementsViewpoint;
        filter @SysML::RequirementDefinition or @SysML::RequirementUsage or @SysML::ConnectionUsage;
    }
    view def RequirementsTableView :> GridView {
        satisfy requirementsViewpoint;
        filter @SysML::RequirementUsage;
    }
    view def AuthorityView :> GeneralView {
        satisfy authorityViewpoint;
    }
    view def AuthorityStateView :> StateTransitionView {
        satisfy authorityViewpoint;
    }
    view def OperationalContextView :> InterconnectionView {
        satisfy contextViewpoint;
        filter @SysML::PartUsage or @SysML::PortUsage or @SysML::ConnectionUsage or @SysML::InterfaceUsage;
    }
    view def DeploymentView :> InterconnectionView {
        satisfy deploymentViewpoint;
        filter @SysML::PartUsage or @SysML::ItemUsage or @SysML::AttributeUsage or @SysML::InterfaceUsage or @SysML::ConnectionUsage;
    }
    view def DeploymentTableView :> GridView {
        satisfy deploymentViewpoint;
    }
    view def PartDecompositionView :> GeneralView {
        satisfy structureViewpoint;
        filter @SysML::PartDefinition or @SysML::PartUsage;
    }
    view def PartInterconnectionView :> InterconnectionView {
        satisfy interconnectionViewpoint;
        filter @SysML::PartUsage or @SysML::PortUsage or @SysML::InterfaceUsage or @SysML::ConnectionUsage or @SysML::BindingConnectorAsUsage;
    }
    view def InterfaceDefinitionView :> GeneralView {
        satisfy interconnectionViewpoint;
        filter @SysML::PortDefinition or @SysML::InterfaceDefinition or @SysML::ItemDefinition or @SysML::EnumerationDefinition;
    }
    view def MetamodelView :> GeneralView {
        satisfy selfModelViewpoint;
        filter @SysML::ItemDefinition or @SysML::ItemUsage or @SysML::EnumerationDefinition or @SysML::CalculationDefinition;
    }
    view def BehaviorActionFlowView :> ActionFlowView { satisfy behaviorViewpoint; }
    view def BehaviorStateView :> StateTransitionView { satisfy behaviorViewpoint; }
    view def UseCaseView :> GeneralView {
        satisfy scenarioViewpoint;
        filter @SysML::UseCaseDefinition or @SysML::UseCaseUsage or @SysML::PartUsage;
    }
    view def ScenarioFlowView :> ActionFlowView { satisfy scenarioViewpoint; }
    view def InteractionSequenceView :> SequenceView { satisfy scenarioViewpoint; }
    view def TraceabilityView :> GridView {
        satisfy verificationViewpoint;
        filter @SysML::SatisfyRequirementUsage or @SysML::VerificationCaseDefinition or @SysML::VerificationCaseUsage;
    }
    view def GrantCoverageView :> GridView {
        satisfy verificationViewpoint;
        filter @SysML::RequirementUsage or @SysML::ConnectionUsage;
    }

    /* ======================================================================================== */
    /* Views (diagrams and tables)                                                              */
    /* ======================================================================================== */

    package Diagrams {

        view <D01> 'D01 Stakeholders and Concerns' : StakeholderConcernView {
            expose A3SysConcerns::**;
            render asTreeDiagram;
        }
        view <D02> 'D02 Requirements Tree' : RequirementsView {
            expose A3SysRequirements::**;
            render asTreeDiagram;
        }
        view <D03> 'D03 Operational Context' : OperationalContextView {
            doc /* A3Sys-C on A-1, OpsCon Figure 1 */
            expose A3SysArchitecture::Deployments::a3sysC;
            expose A3SysArchitecture::Deployments::a3sysC::*;
            render asInterconnectionDiagram;
        }
        view <D04> 'D04 Deployments' : DeploymentView {
            doc /* OpsCon Figure 4 */
            expose A3SysArchitecture::Deployments::a3sysM;
            expose A3SysArchitecture::Deployments::a3sysS;
            expose A3SysArchitecture::Deployments::a3sysCHil;
            expose A3SysArchitecture::Deployments::a3sysC;
            render asInterconnectionDiagram;
        }
        view <D05> 'D05 A3Sys-M Laptop' : DeploymentView {
            expose A3SysArchitecture::Deployments::A3SysMLaptop::**;
            expose A3SysArchitecture::Mockups::MockupSuite::**;
            render asInterconnectionDiagram;
        }
        view <D06> 'D06 A3Sys-S SIL Bench' : DeploymentView {
            expose A3SysArchitecture::Deployments::A3SysSilBench::**;
            render asInterconnectionDiagram;
        }
        view <D25> 'D25 A3Sys-S Hybrid SIL Bench (ArduPlane SITL and mockups)' : DeploymentView {
            doc /* The hybrid form of A3Sys-S that ran S8, S12 and S17 (D7.2 Appendix B). */
            expose A3SysArchitecture::Deployments::A3SysSilHybridBench::**;
            expose A3SysArchitecture::Deployments::MavlinkFcsAdapter;
            expose A3SysArchitecture::Deployments::FmsCommandPathMockup;
            expose A3SysArchitecture::Interfaces::MavlinkCompanionLink;
            expose A3SysArchitecture::Interfaces::EmulatedGcsLink;
            render asInterconnectionDiagram;
        }
        view <D07> 'D07 A3Sys-C HIL / Ironbird Bench' : DeploymentView {
            expose A3SysArchitecture::Deployments::HilIronbirdBench::**;
            render asInterconnectionDiagram;
        }
        view <D08> 'D08 A3Sys Core Decomposition' : PartDecompositionView {
            expose A3SysArchitecture::Core::**;
            expose A3SysArchitecture::Release::A3SysPackage::**;
            render asTreeDiagram;
        }
        view <D09> 'D09 A3Sys Core Interconnection and Authority Bus' : PartInterconnectionView {
            doc /* OpsCon Figure 6 */
            expose A3SysArchitecture::Core::A3SysCore::**;
            render asInterconnectionDiagram;
        }
        view <D10> 'D10 Control Console' : PartDecompositionView {
            expose A3SysArchitecture::Console::**;
            render asTreeDiagram;
        }
        view <D11> 'D11 FMS and A-1 Interconnection' : PartInterconnectionView {
            expose A3SysArchitecture::AirshipSystems::FlightManagementSystem::**;
            expose A3SysArchitecture::AirshipSystems::A1Craft::**;
            render asInterconnectionDiagram;
        }
        view <D12> 'D12 Ports, Interfaces and Messages' : InterfaceDefinitionView {
            expose A3SysArchitecture::Messages::*;
            expose A3SysArchitecture::Ports::*;
            expose A3SysArchitecture::Interfaces::*;
            render asTreeDiagram;
        }
        view <D13> 'D13 Metamodel and Authority Levels' : MetamodelView {
            expose A3SysMetamodel::**;
            render asTreeDiagram;
        }
        view <D14> 'D14 Authority Enforcement (effect points and levels)' : AuthorityView {
            expose A3SysMetamodel::AuthorityLevel;
            expose A3SysMetamodel::Permits;
            expose A3SysArchitecture::Core::EffectPoint;
            expose A3SysArchitecture::Core::Logger;
            expose A3SysArchitecture::Core::ConsoleGateway;
            expose A3SysArchitecture::Core::AdvisoryReporter;
            expose A3SysArchitecture::Core::ReconfigurationExecutor;
            expose A3SysArchitecture::Core::HardwareReconfigurator;
            expose A3SysArchitecture::Core::ObjectiveMissionClient;
            expose A3SysArchitecture::Core::GcsBridge;
            expose A3SysArchitecture::Core::AuthorityManager;
            render asTreeDiagram;
        }
        view <D15> 'D15 Authority Level State Machine' : AuthorityStateView {
            doc /* OpsCon Figure 5 */
            expose A3SysBehavior::AuthorityMachine::AuthorityLevelMachine::**;
        }
        view <D16> 'D16 Guarded Autonomic Cycle' : BehaviorActionFlowView {

            expose A3SysBehavior::AutonomicLoop::AutonomicCycle::**;
        }
        view <D17> 'D17 Enforcement Guard' : BehaviorActionFlowView {
            expose A3SysBehavior::Enforcement::GuardedEffect::**;
        }
        view <D18> 'D18 A3Sys Lifecycle and Status Machines' : BehaviorStateView {
            expose A3SysBehavior::Lifecycle::A3SysLifecycle::**;
            expose A3SysBehavior::StatusMachines::**;
        }
        view <D19> 'D19 Use Cases' : UseCaseView {
            expose A3SysScenarios::UseCases::**;
            render asTreeDiagram;
        }
        view <D20> 'D20 Scenarios S1-S19' : ScenarioFlowView {
            expose A3SysScenarios::Scenarios::**;
        }
        view <D21> 'D21 Sequences S3 and S13' : InteractionSequenceView {
            doc /* OpsCon Figure 7 */
            expose A3SysScenarios::Sequences::**;
        }
        view <D22> 'D22 Adaptation Modes and Configuration Labels' : AuthorityView {
            doc /* OpsCon Table 10 */
            expose A3SysMetamodel::ConfigurationLabelKind;
            expose A3SysMetamodel::AdaptationModeKind;
            expose A3SysMetamodel::LabelAdmissible;
            expose A3SysMetamodel::PreApprovalAllowed;
            expose A3SysMetamodel::HardConstraintsSatisfied;
            expose A3SysMetamodel::DynamicAssembly;
            expose A3SysMetamodel::RuntimeOntology;
            expose A3SysBehavior::ModeMachine::AdaptationModeMachine::**;
            render asTreeDiagram;
        }
        view <D24> 'D24 Configuration Generator and Verifier (built-in, mockups and future work)' : PartDecompositionView {
            expose A3SysArchitecture::ConfigurationGeneration::**;
            expose A3SysArchitecture::Mockups::MockConfigurationGenerator;
            expose A3SysMetamodel::GenerationMethodKind;
            expose A3SysArchitecture::ConfigurationVerification::**;
            expose A3SysArchitecture::Mockups::MockConfigurationVerifier;
            expose A3SysMetamodel::VerificationEvidence;
            expose A3SysMetamodel::VerificationMethodKind;
            expose A3SysMetamodel::ConfigurationVerdictKind;
            render asTreeDiagram;
        }
        view <D23> 'D23 Fault Injection (A3Sys-M and A3Sys-S)' : PartDecompositionView {
            expose A3SysArchitecture::Testing::**;
            expose A3SysArchitecture::Console::ScenarioPanel;
            render asTreeDiagram;
        }

        view <T01> 'T01 Requirements Table' : RequirementsTableView {
            expose A3SysRequirements::**;
            render asElementTable;
        }
        view <T02> 'T02 Requirement Satisfaction and Verification' : TraceabilityView {
            expose A3SysTraceability::*;
            expose A3SysVerification::**;
            render asElementTable;
        }
        view <T03> 'T03 Grant Agreement Coverage (OpsCon Appendix D)' : GrantCoverageView {
            expose A3SysRequirements::GrantAgreement::**;
            expose A3SysRequirements::Derivations::**;
            render asElementTable;
        }
        view <T04> 'T04 Deployment Ceilings, Modes and Fault Injection' : DeploymentTableView {
            doc /* OpsCon Table 9 */
            expose A3SysArchitecture::Deployments::A3SysMLaptop::config;
            expose A3SysArchitecture::Deployments::A3SysSilBench::config;
            expose A3SysArchitecture::Deployments::A3SysSilHybridBench::config;
            expose A3SysArchitecture::Deployments::HilIronbirdBench::config;
            expose A3SysArchitecture::Deployments::A1Operation::config;
            render asElementTable;
        }
        view <T05> 'T05 Complete Model (textual)' {
            expose A3Sys::**;
            render asTextualNotation;
        }
    }
}
