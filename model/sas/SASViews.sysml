/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : SAS - Self-Adapting System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : SASViews.sysml - package SASViews
 * Baseline: A3Sys OpsCon v3.0 (all sections; figures 1-7 and tables 5-13)
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package SASViews {
    doc
    /*
     * Viewpoints, views and diagrams of the SAS model v3.0. Each viewpoint frames concerns of
     * SASConcerns; each view definition satisfies a viewpoint and specialises a SysML v2
     * standard view definition; each view usage exposes model content and selects a
     * rendering. D-views are diagrams, T-views are tables or text.
     */

    private import Views::*;
    private import StandardViewDefinitions::*;
    private import SASConcerns::*;

    /* ======================================================================================== */
    /* Viewpoints                                                                               */
    /* ======================================================================================== */

    viewpoint stakeholderViewpoint {
        doc /* Who has an interest in SAS and what are their concerns? */
        frame safety;
        frame humanAuthority;
        frame missionAchievement;
        frame explainability;
        frame operatorWorkload;
    }
    viewpoint requirementsViewpoint {
        doc /* What must SAS do, from which grant provision and need does each requirement derive? */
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
        doc /* How does SAS interact with the crew, FMS, FCS, GCS, T5.4 and the environment? */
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
        doc /* Which parts make up the SAS core, console and package? */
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
        doc /* How does SAS behave in scenarios S1-S19 at each level and deployment? */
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
            expose SASConcerns::**;
            render asTreeDiagram;
        }
        view <D02> 'D02 Requirements Tree' : RequirementsView {
            expose SASRequirements::**;
            render asTreeDiagram;
        }
        view <D03> 'D03 Operational Context' : OperationalContextView {
            doc /* SAS-C on A-1, OpsCon Figure 1 */
            expose SASArchitecture::Deployments::sasC;
            expose SASArchitecture::Deployments::sasC::*;
            render asInterconnectionDiagram;
        }
        view <D04> 'D04 Deployments' : DeploymentView {
            doc /* OpsCon Figure 4 */
            expose SASArchitecture::Deployments::sasM;
            expose SASArchitecture::Deployments::sasS;
            expose SASArchitecture::Deployments::sasCHil;
            expose SASArchitecture::Deployments::sasC;
            render asInterconnectionDiagram;
        }
        view <D05> 'D05 SAS-M Laptop' : DeploymentView {
            expose SASArchitecture::Deployments::SASMLaptop::**;
            expose SASArchitecture::Mockups::MockupSuite::**;
            render asInterconnectionDiagram;
        }
        view <D06> 'D06 SAS-S SIL Bench' : DeploymentView {
            expose SASArchitecture::Deployments::SASSilBench::**;
            render asInterconnectionDiagram;
        }
        view <D25> 'D25 SAS-S Hybrid SIL Bench (ArduPlane SITL and mockups)' : DeploymentView {
            doc /* The hybrid form of SAS-S that ran S8, S12 and S17 (D7.2 Appendix B). */
            expose SASArchitecture::Deployments::SASSilHybridBench::**;
            expose SASArchitecture::Deployments::MavlinkFcsAdapter;
            expose SASArchitecture::Deployments::FmsCommandPathMockup;
            expose SASArchitecture::Interfaces::MavlinkCompanionLink;
            expose SASArchitecture::Interfaces::EmulatedGcsLink;
            render asInterconnectionDiagram;
        }
        view <D07> 'D07 SAS-C HIL / Ironbird Bench' : DeploymentView {
            expose SASArchitecture::Deployments::HilIronbirdBench::**;
            render asInterconnectionDiagram;
        }
        view <D08> 'D08 SAS Core Decomposition' : PartDecompositionView {
            expose SASArchitecture::Core::**;
            expose SASArchitecture::Release::SASPackage::**;
            render asTreeDiagram;
        }
        view <D09> 'D09 SAS Core Interconnection and Authority Bus' : PartInterconnectionView {
            doc /* OpsCon Figure 6 */
            expose SASArchitecture::Core::SASCore::**;
            render asInterconnectionDiagram;
        }
        view <D10> 'D10 Control Console' : PartDecompositionView {
            expose SASArchitecture::Console::**;
            render asTreeDiagram;
        }
        view <D11> 'D11 FMS and A-1 Interconnection' : PartInterconnectionView {
            expose SASArchitecture::AirshipSystems::FlightManagementSystem::**;
            expose SASArchitecture::AirshipSystems::A1Craft::**;
            render asInterconnectionDiagram;
        }
        view <D12> 'D12 Ports, Interfaces and Messages' : InterfaceDefinitionView {
            expose SASArchitecture::Messages::*;
            expose SASArchitecture::Ports::*;
            expose SASArchitecture::Interfaces::*;
            render asTreeDiagram;
        }
        view <D13> 'D13 Metamodel and Authority Levels' : MetamodelView {
            expose SASMetamodel::**;
            render asTreeDiagram;
        }
        view <D14> 'D14 Authority Enforcement (effect points and levels)' : AuthorityView {
            expose SASMetamodel::AuthorityLevel;
            expose SASMetamodel::Permits;
            expose SASArchitecture::Core::EffectPoint;
            expose SASArchitecture::Core::Logger;
            expose SASArchitecture::Core::ConsoleGateway;
            expose SASArchitecture::Core::AdvisoryReporter;
            expose SASArchitecture::Core::ReconfigurationExecutor;
            expose SASArchitecture::Core::HardwareReconfigurator;
            expose SASArchitecture::Core::ObjectiveMissionClient;
            expose SASArchitecture::Core::GcsBridge;
            expose SASArchitecture::Core::AuthorityManager;
            render asTreeDiagram;
        }
        view <D15> 'D15 Authority Level State Machine' : AuthorityStateView {
            doc /* OpsCon Figure 5 */
            expose SASBehavior::AuthorityMachine::AuthorityLevelMachine::**;
        }
        view <D16> 'D16 Guarded Autonomic Cycle' : BehaviorActionFlowView {

            expose SASBehavior::AutonomicLoop::AutonomicCycle::**;
        }
        view <D17> 'D17 Enforcement Guard' : BehaviorActionFlowView {
            expose SASBehavior::Enforcement::GuardedEffect::**;
        }
        view <D18> 'D18 SAS Lifecycle and Status Machines' : BehaviorStateView {
            expose SASBehavior::Lifecycle::SASLifecycle::**;
            expose SASBehavior::StatusMachines::**;
        }
        view <D19> 'D19 Use Cases' : UseCaseView {
            expose SASScenarios::UseCases::**;
            render asTreeDiagram;
        }
        view <D20> 'D20 Scenarios S1-S19' : ScenarioFlowView {
            expose SASScenarios::Scenarios::**;
        }
        view <D21> 'D21 Sequences S3 and S13' : InteractionSequenceView {
            doc /* OpsCon Figure 7 */
            expose SASScenarios::Sequences::**;
        }
        view <D22> 'D22 Adaptation Modes and Configuration Labels' : AuthorityView {
            doc /* OpsCon Table 10 */
            expose SASMetamodel::ConfigurationLabelKind;
            expose SASMetamodel::AdaptationModeKind;
            expose SASMetamodel::LabelAdmissible;
            expose SASMetamodel::PreApprovalAllowed;
            expose SASMetamodel::HardConstraintsSatisfied;
            expose SASMetamodel::DynamicAssembly;
            expose SASMetamodel::RuntimeOntology;
            expose SASBehavior::ModeMachine::AdaptationModeMachine::**;
            render asTreeDiagram;
        }
        view <D24> 'D24 Configuration Generator and Verifier (built-in, mockups and future work)' : PartDecompositionView {
            expose SASArchitecture::ConfigurationGeneration::**;
            expose SASArchitecture::Mockups::MockConfigurationGenerator;
            expose SASMetamodel::GenerationMethodKind;
            expose SASArchitecture::ConfigurationVerification::**;
            expose SASArchitecture::Mockups::MockConfigurationVerifier;
            expose SASMetamodel::VerificationEvidence;
            expose SASMetamodel::VerificationMethodKind;
            expose SASMetamodel::ConfigurationVerdictKind;
            render asTreeDiagram;
        }
        view <D23> 'D23 Fault Injection (SAS-M and SAS-S)' : PartDecompositionView {
            expose SASArchitecture::Testing::**;
            expose SASArchitecture::Console::ScenarioPanel;
            render asTreeDiagram;
        }

        view <T01> 'T01 Requirements Table' : RequirementsTableView {
            expose SASRequirements::**;
            render asElementTable;
        }
        view <T02> 'T02 Requirement Satisfaction and Verification' : TraceabilityView {
            expose SASTraceability::*;
            expose SASVerification::**;
            render asElementTable;
        }
        view <T03> 'T03 Grant Agreement Coverage (OpsCon Appendix D)' : GrantCoverageView {
            expose SASRequirements::GrantAgreement::**;
            expose SASRequirements::Derivations::**;
            render asElementTable;
        }
        view <T04> 'T04 Deployment Ceilings, Modes and Fault Injection' : DeploymentTableView {
            doc /* OpsCon Table 9 */
            expose SASArchitecture::Deployments::SASMLaptop::config;
            expose SASArchitecture::Deployments::SASSilBench::config;
            expose SASArchitecture::Deployments::SASSilHybridBench::config;
            expose SASArchitecture::Deployments::HilIronbirdBench::config;
            expose SASArchitecture::Deployments::A1Operation::config;
            render asElementTable;
        }
        view <T05> 'T05 Complete Model (textual)' {
            expose SAS::**;
            render asTextualNotation;
        }
    }
}
