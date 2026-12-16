/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 1 (single-file export, frozen reference)
 * File    : export/AirShip_A3Sys_v1.sysml - root package AirShip_A3Sys
 * Baseline: as-implemented ros_pkg/ (autonomic_handler, mission_manager, ArduPilot SITL bench),
 *           D7.2 draft, DoA T7.2/T7.3. Kept unchanged as the reference of the current status
 *           of the ROS package; superseded for design by model v2 (A3Sys.sysml, OpsCon v2.0).
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package AirShip_A3Sys {
    doc
    /*
     * Root package of the SysML v2 model of the AIRSHIP Awareness, Anticipation and
     * Adaptation System (A3Sys). A3Sys is the metacontroller-based self-awareness system
     * of the AIRSHIP-1 Unmanned Wing-In-Ground Vehicle (UWV), developed in Tasks T7.2
     * (System self-awareness) and T7.3 (Anticipation and adaptation) of the AIRSHIP
     * project (Horizon Europe 101096487).
     *
     * The model is organised in the following packages (one per file):
     *   - A3SysConcerns       : stakeholders and their concerns (A3SysConcerns.sysml)
     *   - A3SysRequirements   : stakeholder needs and system requirements (A3SysRequirements.sysml)
     *   - SysSelfMetamodel    : SysSelf / Airship ontology metamodel (SysSelfMetamodel.sysml)
     *   - A3SysArchitecture   : messages, ports, interfaces, parts and operational context (A3SysArchitecture.sysml)
     *   - A3SysBehavior       : autonomic (MAPE-K) loop, mission manager actions, state machines (A3SysBehavior.sysml)
     *   - A3SysScenarios      : use cases, D7.2 case scenarios and interaction sequences (A3SysScenarios.sysml)
     *   - A3SysVerification   : SITL verification cases (A3SysVerification.sysml)
     *   - A3SysTraceability   : satisfy / allocation relationships (A3SysTraceability.sysml)
     *   - A3SysViews          : viewpoints, views and diagrams (A3SysViews.sysml)
     *
     * Sources: ros_pkg/ (a3sys ROS 2 package), ros_pkg/config/airship.rdf (metamodel),
     * doc/D7.2/AIRSHIP_D7.2.typ (deliverable D7.2) and work.md (DoA tasks T7.2/T7.3).
     */

    /* ===== A3SysConcerns (from A3SysConcerns.sysml) ===== */
    package A3SysConcerns {
        doc
        /*
         * Stakeholders of A3Sys and their concerns, following the ISO/IEC/IEEE 42010
         * architecture-description conventions supported by SysML v2 (stakeholder,
         * concern, viewpoint, view). Concerns are framed by the requirements in
         * A3SysRequirements and by the viewpoints in A3SysViews.
         */

        package Stakeholders {
            doc /* Stakeholders with interests in, or concerns relative to, A3Sys. */

            abstract part def Stakeholder {
                doc /* An entity with interests in, or concerns relative to, a system. */
            }

            part def Operator :> Stakeholder {
                doc
                /*
                 * UWV operator who plans and supervises missions from the Ground Control Station
                 * (Mission Planner) and receives adaptation notifications. Corresponds to the
                 * metamodel individual airship:operator_stakeholder (OperatorStakeholder).
                 */
            }

            part def CargoClient :> Stakeholder {
                doc /* User of the inter-island cargo transport service in European archipelagos. */
            }

            part def AviationAuthority :> Stakeholder {
                doc /* Authority responsible for the certification and safe operation of the UWV (e.g. EASA, national CAA). */
            }

            part def SystemsEngineer :> Stakeholder {
                doc /* A3Sys designers and developers (UPM, WP7 tasks T7.2 and T7.3). */
            }

            part def IntegrationPartner :> Stakeholder {
                doc
                /*
                 * AIRSHIP consortium partners whose subsystems interface with A3Sys: guidance and
                 * navigation (T7.1), localization (T6.1), situational awareness (T6.4), supervisory
                 * operator interfaces (T5.4), SITL/HITL (T5.3) and integration (T8.1).
                 */
            }

            part def TestEngineer :> Stakeholder {
                doc /* Engineers running SITL/HITL tests, laboratory tests (T8.3) and the field demo (T8.4). */
            }

            part def FundingAgency :> Stakeholder {
                doc /* European Commission (Horizon Europe CINEA), project officer and reviewers. */
            }
        }

        private import Stakeholders::*;

        /* ---------------------------------------------------------------------- */
        /* Concern definitions                                                     */
        /* ---------------------------------------------------------------------- */

        concern def OperationalSafety {
            doc
            /*
             * The UWV shall remain safe for people, cargo, other vessels and itself when components
             * degrade, communication is lost or the environment becomes adverse. Safety is the
             * stakeholder value (airship:SafetyValue) that the metacontroller tries to preserve.
             */
            subject system;
            stakeholder operator : Operator;
            stakeholder authority : AviationAuthority;
            stakeholder client : CargoClient;
        }

        concern def MissionAchievement {
            doc /* The mission goals (cargo delivery, supervision) should be achieved whenever safely possible. */
            subject system;
            stakeholder operator : Operator;
            stakeholder client : CargoClient;
        }

        concern def SelfAwareness {
            doc
            /*
             * The system shall know the state of its hardware and software components and how well
             * they fulfil their functions, and be able to reason about them (DoA T7.2).
             */
            subject system;
            stakeholder engineer : SystemsEngineer;
            stakeholder operator : Operator;
        }

        concern def Anticipation {
            doc
            /*
             * The system should project the future states of the vehicle and the environment
             * (e.g. energy to reach the target) to adapt before failures happen (DoA T7.3).
             */
            subject system;
            stakeholder engineer : SystemsEngineer;
            stakeholder operator : Operator;
        }

        concern def Adaptation {
            doc
            /*
             * When a disturbance or malfunction prevents meeting the requirements, the system shall
             * reconfigure components or change goals (failure avoidance, T7.3.3) to close the
             * autonomy loop.
             */
            subject system;
            stakeholder engineer : SystemsEngineer;
            stakeholder operator : Operator;
            stakeholder authority : AviationAuthority;
        }

        concern def Transparency {
            doc /* Adaptation decisions and status changes must be reported to the operator and supervisory system. */
            subject system;
            stakeholder operator : Operator;
            stakeholder authority : AviationAuthority;
        }

        concern def Interoperability {
            doc
            /*
             * A3Sys must integrate with the Flight Management System stack (ROS 2 Humble, ArduPilot,
             * MAVROS, Ground Control Station) and the other AIRSHIP subsystems.
             */
            subject system;
            stakeholder partner : IntegrationPartner;
            stakeholder engineer : SystemsEngineer;
        }

        concern def ComputationalFeasibility {
            doc
            /*
             * Reasoning must run on the Companion Computer within the reasoning period
             * (DoA risk 5: simulations/computation too expensive).
             */
            subject system;
            stakeholder engineer : SystemsEngineer;
            stakeholder partner : IntegrationPartner;
        }

        concern def ModelTraceability {
            doc
            /*
             * Runtime self-representations shall be derived from the engineering models used in
             * system design (MBSE), keeping traceability from stakeholders and values to components.
             */
            subject system;
            stakeholder engineer : SystemsEngineer;
            stakeholder agency : FundingAgency;
        }

        concern def Testability {
            doc /* The system must be verifiable in SITL, HITL, laboratory tests and the field demo. */
            subject system;
            stakeholder tester : TestEngineer;
            stakeholder engineer : SystemsEngineer;
            stakeholder agency : FundingAgency;
        }

        concern def SystemBreakdown {
            doc /* Which parts make up the UWV and A3Sys, and how they are interconnected. */
            subject system;
            stakeholder engineer : SystemsEngineer;
            stakeholder partner : IntegrationPartner;
        }

        /* ---------------------------------------------------------------------- */
        /* Concern usages (framed by viewpoints and requirements)                  */
        /* ---------------------------------------------------------------------- */

        concern safety : OperationalSafety;
        concern missionAchievement : MissionAchievement;
        concern selfAwareness : SelfAwareness;
        concern anticipation : Anticipation;
        concern adaptation : Adaptation;
        concern transparency : Transparency;
        concern interoperability : Interoperability;
        concern computationalFeasibility : ComputationalFeasibility;
        concern modelTraceability : ModelTraceability;
        concern testability : Testability;
        concern systemBreakdown : SystemBreakdown;
    }

    /* ===== A3SysRequirements (from A3SysRequirements.sysml) ===== */
    package A3SysRequirements {
        doc
        /*
         * Requirements of A3Sys, derived from the AIRSHIP DoA (tasks T7.2, T7.3, T7.3.1-T7.3.3),
         * deliverable D7.2 (case scenarios) and the current implementation (ros_pkg/).
         * Each requirement frames the stakeholder concerns it addresses.
         *
         * Identifier prefixes:
         *   SN  stakeholder needs          SA  self-awareness
         *   AN  anticipation               AD  adaptation
         *   MS  mission management         IF  interfaces
         *   PF  performance                DC  design constraints
         *   VV  verification & validation
         */

        private import ScalarValues::*;
        private import ISQ::DurationValue;
        private import A3SysConcerns::*;

        /* ---------------------------------------------------------------------- */
        /* Requirement definitions                                                 */
        /* ---------------------------------------------------------------------- */

        requirement def A3SysRequirement {
            doc /* Base definition of all A3Sys requirements. */
            subject system;
        }
        requirement def StakeholderNeed :> A3SysRequirement;
        requirement def FunctionalRequirement :> A3SysRequirement;
        requirement def InterfaceRequirement :> A3SysRequirement;
        requirement def PerformanceRequirement :> A3SysRequirement;
        requirement def DesignConstraint :> A3SysRequirement;
        requirement def VerificationRequirement :> A3SysRequirement;

        /* ---------------------------------------------------------------------- */
        package StakeholderNeeds {
            requirement <'SN-01'> safeAutonomousOperation : StakeholderNeed {
                doc /* The UWV shall operate autonomously over archipelago waters while preserving the stakeholders' safety value. */
                frame safety;
                frame missionAchievement;
            }
            requirement <'SN-02'> knowOwnState : StakeholderNeed {
                doc /* The UWV shall know the state of all its hardware and software components and how well they fulfil their functions. */
                frame selfAwareness;
            }
            requirement <'SN-03'> anticipateFutureStates : StakeholderNeed {
                doc /* The UWV shall project future states of itself and of the environment to anticipate problems. */
                frame anticipation;
            }
            requirement <'SN-04'> adaptToDisturbances : StakeholderNeed {
                doc /* When a disturbance or malfunction prevents meeting its requirements, the UWV shall reconfigure itself or redefine its goals. */
                frame adaptation;
            }
            requirement <'SN-05'> keepOperatorInformed : StakeholderNeed {
                doc /* The operator and the supervisory system shall be informed of status changes and adaptations. */
                frame transparency;
            }
        }

        /* ---------------------------------------------------------------------- */
        package SelfAwareness {
            requirement <'SA-01'> runtimeSelfModel : FunctionalRequirement {
                doc
                /*
                 * A3Sys shall maintain a runtime self-model (SysSelf metamodel) representing the
                 * system's stakeholders, values, goals, capabilities, components, metrics and
                 * statuses, loaded at start-up from the ontology file given by the ontology_file
                 * parameter.
                 */
                frame selfAwareness;
                frame modelTraceability;
            }
            requirement <'SA-02'> engineeringModelDerivation : FunctionalRequirement {
                doc /* The self-model shall be derived from the engineering (MBSE) models used in system design (DoA T7.2 item 1). */
                frame modelTraceability;
            }
            requirement <'SA-03'> monitorRadioStatus : FunctionalRequirement {
                doc /* A3Sys shall set radio_component_status to AVAILABLE when /ap/rc reports is_connected and to UNAVAILABLE otherwise. */
                frame selfAwareness;
            }
            requirement <'SA-04'> monitorRssi : FunctionalRequirement {
                doc /* A3Sys shall update rssi_technical_performance_measure with the receiver RSSI reported on /ap/rc. */
                frame selfAwareness;
            }
            requirement <'SA-05'> monitorLatency : FunctionalRequirement {
                doc /* A3Sys shall update latency_measure_of_performance with the MAVLink round-trip time reported on /mavros/timesync_status. */
                frame selfAwareness;
            }
            requirement <'SA-06'> periodicReasoning : FunctionalRequirement {
                doc /* A3Sys shall periodically run a reasoning engine over the self-model to infer component, goal and system statuses (DoA T7.2 item 3). */
                frame selfAwareness;
            }
            requirement <'SA-07'> inconsistencyDetection : FunctionalRequirement {
                doc /* A3Sys shall detect an inconsistent self-model and report the inconsistent classes. */
                frame selfAwareness;
                frame transparency;
            }
            requirement <'SA-08'> selfModelPersistence : FunctionalRequirement {
                doc /* A3Sys shall save the self-model state (airship_run.rdf) on shutdown for post-flight analysis. */
                frame testability;
                frame transparency;
            }
            requirement <'SA-09'> statusVocabulary : FunctionalRequirement {
                doc
                /*
                 * Status values shall be restricted to: components {AVAILABLE, UNAVAILABLE};
                 * goals {COMPLETED, FAILED, INACTIVE, IN_PROGRESS}; system {DEGRADED, OFFLINE, ONLINE}.
                 */
                frame selfAwareness;
            }
            requirement <'SA-10'> environmentAwareness : FunctionalRequirement {
                doc /* A3Sys shall use the situational awareness model (T6.4) and localization estimate (T6.1) as inputs to its reasoning. */
                frame selfAwareness;
                frame anticipation;
            }
        }

        /* ---------------------------------------------------------------------- */
        package Anticipation {
            requirement <'AN-01'> stateProjection : FunctionalRequirement {
                doc /* A3Sys shall project future states of the UWV and the environment based on situational and self-awareness (DoA T7.3). */
                frame anticipation;
            }
            requirement <'AN-02'> energyToTarget : FunctionalRequirement {
                doc /* A3Sys shall estimate whether the remaining battery energy is sufficient to reach the mission target (D7.2 scenario 2, T7.3.2). */
                frame anticipation;
                frame safety;
            }
            requirement <'AN-03'> reconnectionTimeout : FunctionalRequirement {
                doc /* A3Sys shall detect when GCS reconnection time exceeds the safety limit (D7.2 scenario 1). */
                frame anticipation;
                frame safety;
            }
        }

        /* ---------------------------------------------------------------------- */
        package Adaptation {
            requirement <'AD-01'> alternativeSearch : FunctionalRequirement {
                doc /* When a value (e.g. safety) degrades, A3Sys shall evaluate alternative capabilities and component categories before changing goals. */
                frame adaptation;
            }
            requirement <'AD-02'> commLossReturn : FunctionalRequirement {
                doc
                /*
                 * On communication loss beyond the safety limit, A3Sys shall reconfigure the mission
                 * goal to return to the last waypoint with an established connection and, once
                 * reconnected, land or loiter awaiting operator instructions (D7.2 scenario 1).
                 */
                frame adaptation;
                frame safety;
            }
            requirement <'AD-03'> lowEnergyReturn : FunctionalRequirement {
                doc /* On insufficient energy, A3Sys shall set the goal to Return To Launch if viable, otherwise to land at a nearby safe location (D7.2 scenario 2). */
                frame adaptation;
                frame safety;
            }
            requirement <'AD-04'> localizationFallback : FunctionalRequirement {
                doc /* If the main localization system becomes unavailable, A3Sys shall reconfigure localization to the redundant FCS sensors and continue the mission (D7.2 scenario 3). */
                frame adaptation;
                frame missionAchievement;
            }
            requirement <'AD-05'> failureAvoidance : FunctionalRequirement {
                doc /* A3Sys shall implement failure-avoidance strategies based on system and environment awareness and model-based reasoning (T7.3.3). */
                frame adaptation;
                frame safety;
            }
            requirement <'AD-06'> constraintsNotTraded : FunctionalRequirement {
                doc /* Adaptations shall never violate a metamodel Constraint (restrictions that cannot be traded off). */
                frame safety;
            }
            requirement <'AD-07'> notifyAdaptation : FunctionalRequirement {
                doc /* A3Sys shall notify the operator (GCS) and the supervisory system of every reconfiguration or goal change. */
                frame transparency;
            }
        }

        /* ---------------------------------------------------------------------- */
        package MissionManagement {
            requirement <'MS-01'> missionUpload : FunctionalRequirement {
                doc /* The mission manager shall set home to the current position, clear the autopilot mission and upload a waypoint mission. */
                frame missionAchievement;
            }
            requirement <'MS-02'> flightModes : FunctionalRequirement {
                doc /* The mission manager shall command the flight modes AUTO, LOITER and RTL and reject any other mode. */
                frame missionAchievement;
                frame adaptation;
            }
            requirement <'MS-03'> arming : FunctionalRequirement {
                doc /* The mission manager shall arm the vehicle after the mission has been uploaded and AUTO mode is set. */
                frame missionAchievement;
            }
        }

        /* ---------------------------------------------------------------------- */
        package Interfaces {
            requirement <'IF-01'> ros2Node : InterfaceRequirement {
                doc /* A3Sys shall be implemented as ROS 2 (Humble) nodes in the a3sys ament_python package. */
                frame interoperability;
            }
            requirement <'IF-02'> rcTopic : InterfaceRequirement {
                doc /* A3Sys shall subscribe to /ap/rc (ardupilot_msgs/Rc) with BEST_EFFORT, KEEP_LAST(3) QoS. */
                frame interoperability;
            }
            requirement <'IF-03'> timesyncTopic : InterfaceRequirement {
                doc /* A3Sys shall subscribe to /mavros/timesync_status (mavros_msgs/TimesyncStatus) with BEST_EFFORT, KEEP_LAST(3) QoS. */
                frame interoperability;
            }
            requirement <'IF-04'> mavrosServices : InterfaceRequirement {
                doc /* A3Sys shall command the autopilot only through MAVROS services (set_home, set_mode, mission/clear, mission/push, cmd/arming). */
                frame interoperability;
                frame safety;
            }
            requirement <'IF-05'> gcsLink : InterfaceRequirement {
                doc /* The system shall be reachable from a Mission Planner GCS through MAVLink (UDP 127.0.0.1:14550 in SITL). */
                frame interoperability;
                frame transparency;
            }
            requirement <'IF-06'> ontologyFormat : InterfaceRequirement {
                doc /* The metamodel shall be exchanged as an OWL ontology serialised in RDF/XML and loadable by Owlready2. */
                frame interoperability;
                frame modelTraceability;
            }
        }

        /* ---------------------------------------------------------------------- */
        package Performance {
            requirement <'PF-01'> reasoningWithinPeriod : PerformanceRequirement {
                doc /* Each Analyze-Plan-Execute cycle shall complete within the reasoning period. */
                frame computationalFeasibility;
                attribute reasoningPeriod : DurationValue;
                attribute cycleDuration : DurationValue;
                require constraint { cycleDuration <= reasoningPeriod }
            }
            requirement <'PF-02'> configurableReasoningPeriod : PerformanceRequirement {
                doc /* The reasoning period shall be configurable through the reasoning_rate ROS parameter (default 2.0). */
                frame computationalFeasibility;
                attribute defaultReasoningRate : Real = 2.0;
            }
            requirement <'PF-03'> communicationLatency : PerformanceRequirement {
                doc /* The communication capability shall be considered degraded when the MAVLink round-trip time exceeds the configured RTT threshold (value TBD). */
                frame safety;
                attribute rttThreshold : DurationValue;
                attribute measuredRtt : DurationValue;
                require constraint { measuredRtt <= rttThreshold }
            }
            requirement <'PF-04'> companionComputerExecution : PerformanceRequirement {
                doc /* The metacontroller shall run on the UWV Companion Computer as a module of the FMS. */
                frame computationalFeasibility;
            }
        }

        /* ---------------------------------------------------------------------- */
        package DesignConstraints {
            requirement <'DC-01'> sysSelfBased : DesignConstraint {
                doc /* The metacontroller shall be based on the SysSelf metacontroller (github.com/aslab/sys_self_mc). */
                frame modelTraceability;
            }
            requirement <'DC-02'> containerEnvironment : DesignConstraint {
                doc /* Development and simulation shall run in an OCI container (Podman) based on ros:humble-ros-core (Ubuntu 22.04) with ArduPilot and MAVROS. */
                frame testability;
                frame interoperability;
            }
            requirement <'DC-03'> license : DesignConstraint {
                doc /* The a3sys package shall be released under the BSD-3-Clause license. */
            }
            requirement <'DC-04'> redundantFcs : DesignConstraint {
                doc /* The UWV shall carry two Pixhawk 6A flight control systems running ArduPilot as mutual fallback. */
                frame safety;
                frame systemBreakdown;
            }
        }

        /* ---------------------------------------------------------------------- */
        package VerificationAndValidation {
            requirement <'VV-01'> sitlScenarios : VerificationRequirement {
                doc /* The metacontroller capabilities shall be validated in SITL against the D7.2 case scenarios (communication loss, battery drainage, localization failure). */
                frame testability;
            }
            requirement <'VV-02'> hitlAndField : VerificationRequirement {
                doc /* A3Sys shall be validated in HITL (T5.3), laboratory testing (T8.3) and the field demo (T8.4). */
                frame testability;
            }
        }

        /* ---------------------------------------------------------------------- */
        /* Derivation of system requirements from stakeholder needs                */
        /* ---------------------------------------------------------------------- */

        package Derivations {
            private import RequirementDerivation::*;
            private import DerivationConnections::*;
            private import StakeholderNeeds::*;

            #derivation connection {
                end #original ::> 'SN-02';
                end #derive ::> SelfAwareness::'SA-01';
                end #derive ::> SelfAwareness::'SA-03';
                end #derive ::> SelfAwareness::'SA-04';
                end #derive ::> SelfAwareness::'SA-05';
                end #derive ::> SelfAwareness::'SA-06';
            }
            #derivation connection {
                end #original ::> 'SN-03';
                end #derive ::> Anticipation::'AN-01';
                end #derive ::> Anticipation::'AN-02';
                end #derive ::> Anticipation::'AN-03';
            }
            #derivation connection {
                end #original ::> 'SN-04';
                end #derive ::> Adaptation::'AD-01';
                end #derive ::> Adaptation::'AD-02';
                end #derive ::> Adaptation::'AD-03';
                end #derive ::> Adaptation::'AD-04';
                end #derive ::> Adaptation::'AD-05';
            }
            #derivation connection {
                end #original ::> 'SN-05';
                end #derive ::> Adaptation::'AD-07';
                end #derive ::> SelfAwareness::'SA-07';
            }
            #derivation connection {
                end #original ::> 'SN-01';
                end #derive ::> Adaptation::'AD-06';
                end #derive ::> Performance::'PF-03';
                end #derive ::> DesignConstraints::'DC-04';
            }
        }
    }

    /* ===== SysSelfMetamodel (from SysSelfMetamodel.sysml) ===== */
    package SysSelfMetamodel {
        doc
        /*
         * SysML v2 rendering of the Airship SysSelf metamodel (ontology
         * http://airshipproject.eu/ontologies/airship.owl, file ros_pkg/config/airship.rdf).
         *
         * "Airship is the SysSelf metamodel for adaptive and self-awareness Unmanned
         * Wing-In-Ground Vehicles."
         *
         * OWL classes are mapped to item definitions (knowledge elements held by the
         * metacontroller), OWL object properties to reference features, OWL datatype
         * properties to attributes, and OWL individuals to item usages in AirshipSelfModel.
         * Inverse object properties (isAlignedWith, isContributedBy, isEnabledBy,
         * isRealizedBy) are modelled as reference features on the range class.
         */

        private import ScalarValues::*;

        /* ---------------------------------------------------------------------- */
        /* Enumerated status values (owl:oneOf data ranges)                        */
        /* ---------------------------------------------------------------------- */

        enum def ComponentStatusKind {
            AVAILABLE;
            UNAVAILABLE;
        }

        enum def GoalStatusKind {
            COMPLETED;
            FAILED;
            INACTIVE;
            IN_PROGRESS;
        }

        enum def SystemStatusKind {
            DEGRADED;
            OFFLINE;
            ONLINE;
        }

        /* ---------------------------------------------------------------------- */
        /* Core SysSelf concepts (TBox)                                            */
        /* ---------------------------------------------------------------------- */

        abstract item def Value {
            doc /* Amount of benefit the thing provides to the stakeholders. */
            ref item aligns : Goal[0..*];
            ref item isContributedBy : Component[0..*];
        }

        abstract item def Goal {
            doc /* Specific task achievable. */
            ref item isAlignedWith : Value[0..*];
            ref item isEnabledBy : Capability[0..*];
        }

        abstract item def Capability {
            doc
            /*
             * Expected operational outcome (function) of the system that satisfies a need under
             * specified conditions with some (performance) standards.
             */
            ref item enables : Goal[0..*];
            ref item isRealizedBy : Component[0..*];
        }

        abstract item def Component {
            doc /* One of the parts with discrete structure that make up a system, considered at a particular level of analysis. */
            ref item realizes : Capability[0..*];
            ref item contributes : Value[0..*];
        }

        item def Interface {
            doc /* A shared boundary to connect components for the purpose of passing information amongst them. */
        }

        item def Constraint {
            doc /* A restriction or requirement imposed that cannot be traded off. */
        }

        abstract item def Stakeholder {
            doc /* An entity with interests in, or concerns relative to a system. */
            ref item isInterestedIn : Value[0..*];
        }

        abstract item def Metric {
            doc /* Quantitative measure of an attribute. */
            attribute metricValue : Real[1];
        }

        abstract item def MeasureOfEffectiveness :> Metric {
            doc /* Attributes metrics to determine the level of satisfaction with specific requirements. */
            ref item measuresValue : Value[1];
        }

        abstract item def MeasureOfPerformance :> Metric {
            doc /* Metric of its ability to perform the functions necessary. */
            ref item measuresCapability : Capability[1];
        }

        abstract item def TechnicalPerformanceMeasure :> Metric {
            doc /* Metric that provides design requirements that are necessary to satisfy MOE. */
            ref item measuresComponent : Component[1];
        }

        abstract item def Status {
            doc /* Condition at which the entity is currently standing. */
        }

        abstract item def ComponentStatus :> Status {
            doc /* Current condition with respect to the system component. */
            ref item reportsComponentStatus : Component[1];
            attribute componentStatusValue : ComponentStatusKind[1];
        }

        abstract item def GoalStatus :> Status {
            doc /* Current condition with respect to goal. */
            ref item reportsGoalStatus : Goal[1];
            attribute goalStatusValue : GoalStatusKind[1];
        }

        abstract item def SystemStatus :> Status {
            doc /* General condition that the whole system is standing. */
            ref item compiles : Status[0..*];
            attribute systemStatusValue : SystemStatusKind[1];
        }

        /* ---------------------------------------------------------------------- */
        /* Airship (UWV) specialisations                                           */
        /* ---------------------------------------------------------------------- */

        item def SafetyValue :> Value;
        item def SupervisionGoal :> Goal;
        item def CommunicationCapability :> Capability;
        item def RadioComponent :> Component;
        item def OperatorStakeholder :> Stakeholder;
        item def RiskMeasureOfEffectiveness :> MeasureOfEffectiveness;
        item def LatencyMeasureOfPerformance :> MeasureOfPerformance;
        item def RSSITechnicalPerformanceMeasure :> TechnicalPerformanceMeasure;
        item def RadioComponentStatus :> ComponentStatus;
        item def SupervisionGoalStatus :> GoalStatus;
        item def AirshipStatus :> SystemStatus;

        /* ---------------------------------------------------------------------- */
        /* Runtime self-model (ABox individuals of airship.rdf)                    */
        /* ---------------------------------------------------------------------- */

        item def AirshipSelfModel {
            doc
            /*
             * The runtime knowledge base held by the SysSelf metacontroller: the individuals of
             * airship.rdf with their initial values. The autonomic handler updates the metric and
             * status values at run time and the reasoner infers the remaining property values.
             */

            item operator_stakeholder : OperatorStakeholder {
                ref item :>> isInterestedIn = safety_value;
            }

            item safety_value : SafetyValue {
                ref item :>> aligns = supervision_goal;
            }

            item supervision_goal : SupervisionGoal;

            item communication_capability : CommunicationCapability {
                ref item :>> enables = supervision_goal;
            }

            item radio_component : RadioComponent {
                ref item :>> realizes = communication_capability;
                ref item :>> contributes = safety_value;
            }

            item risk_measure_of_effectiveness : RiskMeasureOfEffectiveness {
                ref item :>> measuresValue = safety_value;
                attribute :>> metricValue default = 0.0;
            }

            item latency_measure_of_performance : LatencyMeasureOfPerformance {
                doc /* Updated from /mavros/timesync_status round_trip_time_ms. */
                ref item :>> measuresCapability = communication_capability;
                attribute :>> metricValue default = 0.0;
            }

            item rssi_technical_performance_measure : RSSITechnicalPerformanceMeasure {
                doc /* Updated from /ap/rc receiver_rssi. */
                ref item :>> measuresComponent = radio_component;
                attribute :>> metricValue default = 0.0;
            }

            item radio_component_status : RadioComponentStatus {
                doc /* Updated from /ap/rc is_connected. */
                ref item :>> reportsComponentStatus = radio_component;
                attribute :>> componentStatusValue default = ComponentStatusKind::UNAVAILABLE;
            }

            item supervision_goal_status : SupervisionGoalStatus {
                ref item :>> reportsGoalStatus = supervision_goal;
                attribute :>> goalStatusValue default = GoalStatusKind::INACTIVE;
            }

            item airship_status : AirshipStatus {
                ref item :>> compiles = (radio_component_status, supervision_goal_status);
                attribute :>> systemStatusValue default = SystemStatusKind::OFFLINE;
            }
        }
    }

    /* ===== A3SysArchitecture (from A3SysArchitecture.sysml) ===== */
    package A3SysArchitecture {
        doc
        /*
         * Structural architecture of A3Sys and of the AIRSHIP-1 Unmanned WIG Vehicle (UWV)
         * it is deployed in: exchanged items (ROS 2 / MAVLink messages), ports, interfaces,
         * software parts of the Flight Management System (FMS), hardware parts of the UWV,
         * the operational context and the SITL simulation test bench.
         */

        private import ScalarValues::*;
        private import SysSelfMetamodel::ComponentStatusKind;
        private import SysSelfMetamodel::AirshipSelfModel;

        /* ====================================================================== */
        package Messages {
            doc /* Items exchanged through ports: ROS 2 messages, service requests and physical flows. */

            enum def FlightMode {
                doc /* Flight modes commanded through /mavros/set_mode by A3Sys (mission.py). */
                AUTO;
                LOITER;
                RTL;
            }

            item def RcMsg {
                doc /* ardupilot_msgs/msg/Rc, published by the ArduPilot DDS interface on topic /ap/rc. */
                attribute is_connected : Boolean;
                attribute receiver_rssi : Real;
                attribute channels : Integer[0..*] ordered;
            }

            item def TimesyncStatusMsg {
                doc /* mavros_msgs/msg/TimesyncStatus, published by MAVROS on /mavros/timesync_status. */
                attribute remote_timestamp_ns : Natural;
                attribute observed_offset_ns : Integer;
                attribute estimated_offset_ns : Integer;
                attribute round_trip_time_ms : Real;
            }

            item def Waypoint {
                doc /* mavros_msgs/msg/Waypoint (MAVLink mission item). */
                attribute 'frame' : Natural;
                attribute command : Natural;
                attribute is_current : Boolean;
                attribute autocontinue : Boolean;
                attribute param1 : Real;
                attribute x_lat : Real;
                attribute y_long : Real;
                attribute z_alt : Real;
            }

            item def CommandHomeRequest {
                doc /* mavros_msgs/srv/CommandHome on /mavros/cmd/set_home. */
                attribute current_gps : Boolean;
            }
            item def SetModeRequest {
                doc /* mavros_msgs/srv/SetMode on /mavros/set_mode. */
                attribute custom_mode : FlightMode;
            }
            item def WaypointClearRequest {
                doc /* mavros_msgs/srv/WaypointClear on /mavros/mission/clear. */
            }
            item def WaypointPushRequest {
                doc /* mavros_msgs/srv/WaypointPush on /mavros/mission/push. */
                attribute start_index : Natural;
                item waypoints : Waypoint[0..*] ordered;
            }
            item def CommandBoolRequest {
                doc /* mavros_msgs/srv/CommandBool on /mavros/cmd/arming. */
                attribute value : Boolean;
            }
            item def ServiceResponse {
                attribute success : Boolean;
            }

            item def MavlinkMessage { doc /* MAVLink v2 message (UDP / serial / radio). */ }
            item def SensorData { doc /* Raw measurements from a sensor. */ }
            item def LocalizationEstimate { doc /* Pose, velocity and altitude estimate (T6.1). */ }
            item def SituationalModel { doc /* WIG-centred situational awareness model: obstacles, traffic (AIS), weather (T6.4). */ }
            item def GuidanceCommand { doc /* Trajectory / waypoint setpoints from guidance and navigation (T7.1). */ }
            item def ActuatorCommand { doc /* PWM / servo / ESC commands. */ }
            item def ElectricPower { doc /* Electrical power from the DC microgrid. */ }
            item def OntologyDocument {
                doc /* RDF/XML serialisation of the SysSelf metamodel (airship.rdf) or its run-time snapshot (airship_run.rdf). */
                attribute filePath : String;
            }
            item def AdaptationNotice { doc /* Notification of a reconfiguration or goal change sent to operator / supervisory system. */ }
            item def OperatorCommand { doc /* Mission plans and commands issued by the operator. */ }
        }

        /* ====================================================================== */
        package Ports {
            doc /* Port definitions. A port's items are given from the provider (publisher / server) side; users connect through conjugated ports (~). */
            private import Messages::*;

            port def RcTopicPort {
                doc /* ROS 2 topic /ap/rc (QoS: BEST_EFFORT, KEEP_LAST, depth 3). */
                out item rc : RcMsg;
            }

            port def TimesyncTopicPort {
                doc /* ROS 2 topic /mavros/timesync_status (QoS: BEST_EFFORT, KEEP_LAST, depth 3). */
                out item timesync : TimesyncStatusMsg;
            }

            port def MavrosServicePort {
                doc /* MAVROS ROS 2 services used by the mission manager. */
                in item setHome : CommandHomeRequest;
                in item setMode : SetModeRequest;
                in item clearMission : WaypointClearRequest;
                in item pushMission : WaypointPushRequest;
                in item arming : CommandBoolRequest;
                out item response : ServiceResponse;
            }

            port def MavlinkPort {
                doc /* MAVLink endpoint (e.g. udp://0.0.0.0:14550). */
                inout item msg : MavlinkMessage;
            }

            port def SensorDataPort { out item data : SensorData; }
            port def LocalizationPort { out item estimate : LocalizationEstimate; }
            port def SituationPort { out item situation : SituationalModel; }
            port def GuidancePort { out item command : GuidanceCommand; }
            port def ActuatorPort { out item command : ActuatorCommand; }
            port def PowerPort { out item power : ElectricPower; }
            port def OntologyFilePort { out item document : OntologyDocument; }
            port def NotificationPort { out item notice : AdaptationNotice; }
            port def OperatorHmiPort { out item command : OperatorCommand; }
        }

        /* ====================================================================== */
        package Interfaces {
            doc /* Interface definitions between ports. */
            private import Messages::*;
            private import Ports::*;

            interface def RcTopic {
                doc /* ROS 2 topic /ap/rc from the ArduPilot DDS (Micro-XRCE-DDS) bridge to A3Sys. */
                attribute topicName : String = "/ap/rc";
                end publisher : RcTopicPort;
                end subscriber : ~RcTopicPort;
                flow of RcMsg from publisher.rc to subscriber.rc;
            }

            interface def TimesyncTopic {
                doc /* ROS 2 topic /mavros/timesync_status from MAVROS to A3Sys. */
                attribute topicName : String = "/mavros/timesync_status";
                end publisher : TimesyncTopicPort;
                end subscriber : ~TimesyncTopicPort;
                flow of TimesyncStatusMsg from publisher.timesync to subscriber.timesync;
            }

            interface def MavrosServices {
                doc /* Client/server ROS 2 services exposed by MAVROS (set_home, set_mode, mission/clear, mission/push, cmd/arming). */
                end client : ~MavrosServicePort;
                end server : MavrosServicePort;
                flow of SetModeRequest from client.setMode to server.setMode;
                flow of WaypointPushRequest from client.pushMission to server.pushMission;
                flow of CommandBoolRequest from client.arming to server.arming;
                flow of ServiceResponse from server.response to client.response;
            }

            interface def MavlinkLink {
                doc /* MAVLink link (UDP in SITL, serial on the vehicle, telemetry radio to the GCS). */
                end a : MavlinkPort;
                end b : MavlinkPort;
            }

            interface def SensorLink {
                end sensor : SensorDataPort;
                end consumer : ~SensorDataPort;
                flow of SensorData from sensor.data to consumer.data;
            }

            interface def ActuationLink {
                end controller : ActuatorPort;
                end actuator : ~ActuatorPort;
                flow of ActuatorCommand from controller.command to actuator.command;
            }

            interface def PowerLink {
                end source : PowerPort;
                end sink : ~PowerPort;
                flow of ElectricPower from source.power to sink.power;
            }

            interface def OntologyLoad {
                doc /* Loading of the metamodel file (ontology_file parameter) by the SysSelf metacontroller via Owlready2. */
                end file : OntologyFilePort;
                end loader : ~OntologyFilePort;
                flow of OntologyDocument from file.document to loader.document;
            }
        }

        /* ====================================================================== */
        package Software {
            doc /* Software components of the Flight Management System running on the Companion Computer. */
            private import Messages::*;
            private import Ports::*;
            private import Interfaces::*;

            part def ROS2Middleware {
                doc /* Robot Operating System 2 middleware (DDS based). */
                attribute distro : String = "humble";
            }

            part def PelletReasoner {
                doc /* OWL DL reasoner invoked through owlready2.sync_reasoner_pellet (infer_property_values, infer_data_property_values). */
                attribute inferPropertyValues : Boolean = true;
                attribute inferDataPropertyValues : Boolean = true;
            }

            part def SysSelf {
                doc
                /*
                 * SysSelf metacontroller wrapper (a3sys/sys_self.py). Loads the metamodel with
                 * Owlready2, updates metric and status individuals, runs the reasoner and saves
                 * the self-model snapshot (airship_run.rdf) on shutdown.
                 */
                attribute ontologyFile : String;
                attribute snapshotFile : String = "airship_run.rdf";
                port ontologyIn : ~OntologyFilePort;
                port snapshotOut : OntologyFilePort;
                part reasoner : PelletReasoner;
                item selfModel : AirshipSelfModel;
                perform action updateMetric : A3SysBehavior::UpdateMetric;
                perform action updateStatus : A3SysBehavior::UpdateStatus;
                perform action reason : A3SysBehavior::Reason;
                perform action saveOntology : A3SysBehavior::SaveOntology;
            }

            part def AutonomicHandler {
                doc
                /*
                 * ROS 2 node "autonomic_handler" (a3sys/autonomic_handler.py). Keeps track of
                 * component and system state and runs the Monitor-Analyze-Plan-Execute loop of the
                 * drone using the SysSelf metacontroller.
                 *
                 * Note: the "reasoning_rate" parameter is passed to create_timer() as the timer
                 * period in seconds (default 2.0 s in the launch files).
                 */
                attribute reasoning_rate : Real;
                attribute ontology_file : String;
                attribute radioComponentStatus : ComponentStatusKind default = ComponentStatusKind::UNAVAILABLE;
                attribute rssi : Real default = 0.0;
                attribute ping : Real default = 0.0;

                port rcIn : ~RcTopicPort;
                port timesyncIn : ~TimesyncTopicPort;
                port ontologyIn : ~OntologyFilePort;
                port notificationOut : NotificationPort;
                port situationIn : ~SituationPort;
                port localizationIn : ~LocalizationPort;
                port mavrosClient : ~MavrosServicePort;

                part sysSelf : SysSelf;
                bind ontologyIn = sysSelf.ontologyIn;

                perform action rcCallback : A3SysBehavior::RcCallback;
                perform action timesyncCallback : A3SysBehavior::TimesyncCallback;
                perform action autonomicCycle : A3SysBehavior::AutonomicCycle;
                exhibit state lifecycle : A3SysBehavior::AutonomicHandlerLifecycle;
            }

            part def MissionManager {
                doc
                /*
                 * ROS 2 node "mission_manager" (a3sys/mission.py). Basic fixed-wing mission manager:
                 * sets home, clears and uploads waypoints, sets the flight mode and arms the drone
                 * through MAVROS services. Also the actuation path for goal changes decided by the
                 * autonomic handler (AUTO / LOITER / RTL).
                 */
                port mavrosClient : ~MavrosServicePort;
                perform action runBasicMission : A3SysBehavior::RunBasicMission;
            }

            part def A3SysPackage {
                doc /* The a3sys ROS 2 (ament_python) package: autonomic handler, mission manager, metamodel and launch files. BSD-3-Clause. */
                attribute packageName : String = "a3sys";
                attribute license : String = "BSD-3-Clause";

                part autonomicHandler : AutonomicHandler;
                part missionManager : MissionManager;
                part metamodelFile : OntologyFileStore;

                interface : OntologyLoad connect metamodelFile.documentOut to autonomicHandler.ontologyIn;
            }

            part def OntologyFileStore {
                doc /* config/airship.rdf installed in share/a3sys/config. */
                attribute path : String = "config/airship.rdf";
                port documentOut : OntologyFilePort;
            }

            part def MAVROS {
                doc /* MAVROS node bridging ROS 2 and MAVLink (config/apm_config.yaml, apm_pluginlists.yaml). */
                attribute fcu_url : String = "udp://0.0.0.0:14550@";
                attribute gcs_url : String = "";
                attribute tgt_system : Natural = 1;
                attribute tgt_component : Natural = 1;
                attribute timesync_rate : Real = 10.0;
                attribute conn_timeout : Real = 10.0;
                port fcuLink : MavlinkPort;
                port gcsLink : MavlinkPort;
                port timesyncOut : TimesyncTopicPort;
                port services : MavrosServicePort;
            }

            part def LocalizationSystem {
                doc /* Localization system (T6.1, partner subsystem). */
                port sensorsIn : ~SensorDataPort;
                port estimateOut : LocalizationPort;
            }

            part def SituationalAwarenessSystem {
                doc /* Situational awareness system (T6.4): WIG-centred environment model from LIDAR, RADAR, cameras and AIS. */
                port sensorsIn : ~SensorDataPort;
                port situationOut : SituationPort;
            }

            part def GuidanceNavigation {
                doc /* Guidance and navigation (T7.1): waypoint / trajectory planning, path following, basic manoeuvres. */
                port localizationIn : ~LocalizationPort;
                port situationIn : ~SituationPort;
                port guidanceOut : GuidancePort;
            }

            part def FlightManagementSystem {
                doc /* Flight Management System software running on the Companion Computer. */
                part ros2 : ROS2Middleware;
                part mavros : MAVROS;
                part a3sys : A3SysPackage;
                part localization : LocalizationSystem;
                part situationalAwareness : SituationalAwarenessSystem;
                part guidance : GuidanceNavigation;

                interface timesyncTopic : TimesyncTopic connect mavros.timesyncOut to a3sys.autonomicHandler.timesyncIn;
                interface missionServices : MavrosServices connect a3sys.missionManager.mavrosClient to mavros.services;
                interface handlerServices : MavrosServices connect a3sys.autonomicHandler.mavrosClient to mavros.services;
                connect localization.estimateOut to guidance.localizationIn;
                connect localization.estimateOut to a3sys.autonomicHandler.localizationIn;
                connect situationalAwareness.situationOut to guidance.situationIn;
                connect situationalAwareness.situationOut to a3sys.autonomicHandler.situationIn;
            }

            part def ArduPilotFirmware {
                doc /* ArduPilot autopilot firmware (ArduPlane) with DDS (Micro-XRCE-DDS) ROS 2 interface. */
                attribute vehicle : String = "ArduPlane";
            }
        }

        /* ====================================================================== */
        package Hardware {
            doc /* Hardware components of the AIRSHIP-1 UWV (D7.2 section "Hardware components"). */
            private import Messages::*;
            private import Ports::*;
            private import Interfaces::*;
            private import Software::*;

            abstract part def Sensor {
                port dataOut : SensorDataPort;
            }
            part def IMU :> Sensor;
            part def GNSSReceiver :> Sensor;
            part def Altimeter :> Sensor;
            part def Magnetometer :> Sensor;
            part def Barometer :> Sensor;
            part def PitotTube :> Sensor;
            part def Lidar :> Sensor;
            part def Radar :> Sensor;
            part def IRCamera :> Sensor;
            part def EOCamera :> Sensor;

            part def LocalizationSensorSuite {
                doc /* Localization sensors: IMU, GNSS, 2 altimeters, magnetometer, pitot. */
                part imu : IMU;
                part gnss : GNSSReceiver;
                part altimeter : Altimeter[2];
                part magnetometer : Magnetometer;
                part pitot : PitotTube;
                port dataOut : SensorDataPort;
            }

            part def SituationalAwarenessSensorSuite {
                doc /* Situational awareness sensors: LIDAR, RADAR, IR camera, EO camera. */
                part lidar : Lidar;
                part radar : Radar;
                part irCamera : IRCamera;
                part eoCamera : EOCamera;
                port dataOut : SensorDataPort;
            }

            part def FlightControlSystem {
                doc
                /*
                 * Pixhawk 6A flight control system running ArduPilot. Two FCS are installed as
                 * redundant fallback; their embedded IMU, magnetometer and barometer provide an
                 * alternative (non-primary) localization source.
                 */
                attribute hardwareModel : String = "Pixhawk 6A";
                part autopilot : ArduPilotFirmware;
                part imu : IMU;
                part magnetometer : Magnetometer;
                part barometer : Barometer;
                port mavlinkPort : MavlinkPort;
                port ddsOut : RcTopicPort;
                port actuatorOut : ActuatorPort;
                port rcLink : MavlinkPort;
            }

            part def CompanionComputer {
                doc /* On-board computer hosting ROS 2, MAVROS, A3Sys and the other FMS modules. */
                part fms : FlightManagementSystem;

                port mavlinkPort : MavlinkPort;
                port ddsIn : ~RcTopicPort;
                port locSensorsIn : ~SensorDataPort;
                port saSensorsIn : ~SensorDataPort;
                port guidanceOut : GuidancePort;

                bind mavlinkPort = fms.mavros.fcuLink;
                bind ddsIn = fms.a3sys.autonomicHandler.rcIn;
                bind locSensorsIn = fms.localization.sensorsIn;
                bind saSensorsIn = fms.situationalAwareness.sensorsIn;
                bind guidanceOut = fms.guidance.guidanceOut;
            }

            part def RadioTelemetry {
                doc /* RC receiver and telemetry radio linking the UWV with the GCS (the airship:radio_component). */
                port airLink : MavlinkPort;
                port fcsLink : MavlinkPort;
            }

            part def BatterySystem {
                doc /* Energy storage of the electric propulsion DC microgrid (WP4). */
                attribute stateOfCharge : Real;
                port powerOut : PowerPort;
            }

            part def PropulsionSystem {
                doc /* Electric propulsion (motors, ESCs, power converters). */
                port powerIn : ~PowerPort;
                port commandIn : ~ActuatorPort;
            }

            part def ControlSurfaces {
                port commandIn : ~ActuatorPort;
            }

            part def UWV {
                doc /* AIRSHIP-1 Unmanned Wing-In-Ground Vehicle. */
                part companionComputer : CompanionComputer;
                part fcsPrimary : FlightControlSystem;
                part fcsSecondary : FlightControlSystem;
                part localizationSensors : LocalizationSensorSuite;
                part saSensors : SituationalAwarenessSensorSuite;
                part radio : RadioTelemetry;
                part battery : BatterySystem;
                part propulsion : PropulsionSystem;
                part controlSurfaces : ControlSurfaces;

                port gcsLink : MavlinkPort;
                bind gcsLink = radio.airLink;

                interface primaryMavlink : MavlinkLink connect fcsPrimary.mavlinkPort to companionComputer.mavlinkPort;
                interface secondaryMavlink : MavlinkLink connect fcsSecondary.mavlinkPort to companionComputer.mavlinkPort;
                interface rcTopic : RcTopic connect fcsPrimary.ddsOut to companionComputer.ddsIn;
                interface radioLink : MavlinkLink connect radio.fcsLink to fcsPrimary.rcLink;
                interface locSensing : SensorLink connect localizationSensors.dataOut to companionComputer.locSensorsIn;
                interface saSensing : SensorLink connect saSensors.dataOut to companionComputer.saSensorsIn;
                interface propulsionCmd : ActuationLink connect fcsPrimary.actuatorOut to propulsion.commandIn;
                interface surfacesCmd : ActuationLink connect fcsPrimary.actuatorOut to controlSurfaces.commandIn;
                interface propulsionPower : PowerLink connect battery.powerOut to propulsion.powerIn;
            }
        }

        /* ====================================================================== */
        package Context {
            doc /* Operational context of the UWV and A3Sys. */
            private import Ports::*;
            private import Interfaces::*;
            private import Hardware::*;
            private import A3SysConcerns::Stakeholders::Operator;

            part def GroundControlStation {
                doc /* Ground Control Station running Mission Planner (UDP 127.0.0.1:14550 in SITL). */
                attribute software : String = "Mission Planner";
                port uwvLink : MavlinkPort;
                port operatorHmi : ~OperatorHmiPort;
                port notificationIn : ~NotificationPort;
            }

            part def SupervisorySystem {
                doc /* Supervisory operator interfaces (T5.4): mission planning and monitoring, energy monitoring, emergency returns. */
                port notificationIn : ~NotificationPort;
            }

            part def MaritimeEnvironment {
                doc /* Archipelago sea environment: wind, waves, obstacles, other vessels (AIS), regulations. */
                attribute windSpeed : Real;
                attribute waveHeight : Real;
            }

            part def OperatorConsole {
                port hmi : OperatorHmiPort;
            }

            part def A3SysOperationalContext {
                doc /* The UWV with A3Sys operating a mission supervised from the GCS in the maritime environment. */
                part uwv : UWV;
                part gcs : GroundControlStation;
                part supervisory : SupervisorySystem;
                part environment : MaritimeEnvironment;
                part operator : Operator {
                    part console : OperatorConsole;
                }

                interface telemetry : MavlinkLink connect gcs.uwvLink to uwv.gcsLink;
                connect operator.console.hmi to gcs.operatorHmi;
                connect uwv.companionComputer.fms.a3sys.autonomicHandler.notificationOut to gcs.notificationIn;
                connect uwv.companionComputer.fms.a3sys.autonomicHandler.notificationOut to supervisory.notificationIn;
                connect environment to uwv;
            }

            part airshipOperation : A3SysOperationalContext;
        }

        /* ====================================================================== */
        package Simulation {
            doc /* SITL test bench defined by Containerfile, launch/sim_launch.py and launch/autonomic_handler_launch.py. */
            private import Ports::*;
            private import Interfaces::*;
            private import Software::*;
            private import Context::GroundControlStation;

            part def ArduPilotSITL {
                doc /* ArduPilot software-in-the-loop (ardupilot_sitl sitl_dds_udp.launch.py). */
                attribute command : String = "arduplane";
                attribute model : String = "plane";
                attribute synthetic_clock : Boolean = true;
                attribute speedup : Natural = 1;
                attribute sim_address : String = "127.0.0.1";
                attribute master : String = "tcp:127.0.0.1:5760";
                attribute sitl : String = "127.0.0.1:5501";
                part autopilot : ArduPilotFirmware;
                port mavlinkPort : MavlinkPort;
                port ddsOut : RcTopicPort;
            }

            part def MicroXrceDdsAgent {
                doc /* Micro-XRCE-DDS agent bridging ArduPilot DDS to ROS 2 (Micro-XRCE-DDS-Gen v4.7.0). */
            }

            part def FmsContainer {
                doc /* Podman / OCI container (image fms:latest, base ros:humble-ros-core, Ubuntu 22.04) running the simulation. */
                attribute image : String = "fms:latest";
                attribute baseImage : String = "ros:humble-ros-core";
                attribute user : String = "oper";

                part ros2 : ROS2Middleware;
                part sitl : ArduPilotSITL;
                part ddsAgent : MicroXrceDdsAgent;
                part mavros : MAVROS;
                part a3sys : A3SysPackage {
                    part :>> autonomicHandler {
                        attribute :>> reasoning_rate = 2.0;
                        attribute :>> ontology_file = "share/a3sys/config/airship.rdf";
                    }
                }

                interface simMavlink : MavlinkLink connect sitl.mavlinkPort to mavros.fcuLink;
                interface rcTopic : RcTopic connect sitl.ddsOut to a3sys.autonomicHandler.rcIn;
                interface timesyncTopic : TimesyncTopic connect mavros.timesyncOut to a3sys.autonomicHandler.timesyncIn;
                interface missionServices : MavrosServices connect a3sys.missionManager.mavrosClient to mavros.services;
            }

            part def SitlTestBench {
                doc /* Host machine running the FMS container and Mission Planner connected over UDP 127.0.0.1:14550. */
                part container : FmsContainer;
                part gcs : GroundControlStation;
                interface gcsLink : MavlinkLink connect gcs.uwvLink to container.mavros.gcsLink;
            }

            part sitlTestBench : SitlTestBench;
        }
    }

    /* ===== A3SysBehavior (from A3SysBehavior.sysml) ===== */
    package A3SysBehavior {
        doc
        /*
         * Behaviour of A3Sys: the autonomic Monitor-Analyze-Plan-Execute over Knowledge
         * (MAPE-K) loop of the autonomic handler, the SysSelf metacontroller operations,
         * the basic mission of the mission manager, and the state machines of the handler
         * lifecycle and of the metamodel status individuals.
         */

        private import ScalarValues::*;
        private import SysSelfMetamodel::ComponentStatusKind;
        private import SysSelfMetamodel::GoalStatusKind;
        private import SysSelfMetamodel::SystemStatusKind;
        private import A3SysArchitecture::Messages::*;

        /* ---------------------------------------------------------------------- */
        /* Signals                                                                 */
        /* ---------------------------------------------------------------------- */

        attribute def ReasoningTick { doc /* Timer event every reasoning period. */ }
        attribute def ShutdownRequest { doc /* Node shutdown (KeyboardInterrupt / SIGINT). */ }
        attribute def InconsistentOntology { doc /* owlready2.OwlReadyInconsistentOntologyError raised by the reasoner. */ }
        attribute def RcConnected;
        attribute def RcDisconnected;
        attribute def AllComponentsAvailable;
        attribute def ComponentUnavailable;
        attribute def SystemStarted;
        attribute def SystemStopped;
        attribute def GoalActivated;
        attribute def GoalAchieved;
        attribute def GoalAborted;

        enum def AdaptationKind {
            doc /* Adaptation decisions produced by the Plan step. */
            NONE;
            RECONFIGURE_COMPONENT;
            CHANGE_GOAL_RETURN_TO_LAST_LINK;
            CHANGE_GOAL_RETURN_TO_LAUNCH;
            CHANGE_GOAL_LAND_AT_SAFE_LOCATION;
            LOITER_AND_AWAIT_OPERATOR;
        }

        /* ---------------------------------------------------------------------- */
        /* SysSelf metacontroller operations (sys_self.py)                         */
        /* ---------------------------------------------------------------------- */

        action def LoadOntology {
            doc /* owlready2.get_ontology(ontology_file).load() */
            in item document : OntologyDocument;
        }

        action def UpdateMetric {
            doc /* Set metricValue of a Metric individual; logs an error if missing or not a Metric. */
            in attribute metricName : String;
            in attribute metricValue : Real;
        }

        action def UpdateStatus {
            doc /* Set componentStatusValue / goalStatusValue of a Status individual; logs an error if missing or not a Status. */
            in attribute statusName : String;
            in attribute statusValue : String;
        }

        action def Reason {
            doc /* owlready2.sync_reasoner_pellet(infer_property_values=True, infer_data_property_values=True). */
            out attribute consistent : Boolean;
        }

        action def ReportInconsistency {
            doc /* Log inconsistent classes (default_world.inconsistent_classes()) and re-raise. */
        }

        action def SaveOntology {
            doc /* Save the self-model in RDF/XML (airship_run.rdf). */
            out item runSnapshot : OntologyDocument;
        }

        /* ---------------------------------------------------------------------- */
        /* Autonomic handler (autonomic_handler.py)                                */
        /* ---------------------------------------------------------------------- */

        action def RcCallback {
            doc /* Monitor: on /ap/rc, radio status := AVAILABLE if is_connected else UNAVAILABLE; rssi := receiver_rssi. */
            in item msg : RcMsg;
            out attribute radioStatus : ComponentStatusKind;
            out attribute rssi : Real;
        }

        action def TimesyncCallback {
            doc /* Monitor: on /mavros/timesync_status, ping := round_trip_time_ms. */
            in item msg : TimesyncStatusMsg;
            out attribute ping : Real;
        }

        action def Plan {
            doc /* Plan: select an adaptation from the inferred self-model (TODO in the current implementation). */
            out attribute adaptation : AdaptationKind;
        }

        action def Execute {
            doc /* Execute: apply the adaptation (component reconfiguration, flight-mode / goal change, notification). TODO in the current implementation. */
            in attribute adaptation : AdaptationKind;
        }

        action def AutonomicCycle {
            doc
            /*
             * Analyze-Plan-Execute callback (_ape_callback), triggered every reasoning period.
             * Monitoring data gathered by the ROS callbacks is written into the self-model
             * (Knowledge), the reasoner infers the new state (Analyze), and an adaptation is
             * planned and executed.
             */
            in attribute rssi : Real;
            in attribute ping : Real;
            in attribute radioStatus : ComponentStatusKind;

            first start;
            then action updateRssiMetric : UpdateMetric {
                in metricName = "rssi_technical_performance_measure";
                in metricValue = rssi;
            }
            then action updateLatencyMetric : UpdateMetric {
                in metricName = "latency_measure_of_performance";
                in metricValue = ping;
            }
            then action updateRadioStatus : UpdateStatus {
                in statusName = "radio_component_status";
            }
            then action analyze : Reason;
            then decide;
                if analyze.consistent then plan;
                else reportInconsistency;

            action plan : Plan;
            then action execute : Execute {
                in adaptation = plan.adaptation;
            }
            then done;

            action reportInconsistency : ReportInconsistency;
            then done;
        }

        state def AutonomicHandlerLifecycle {
            doc /* Lifecycle of the autonomic_handler node. */
            entry; then initializing;

            state initializing {
                doc /* Declare parameters, load ontology, create subscriptions and timer. */
                entry action loadOntology : LoadOntology;
            }
            transition initializing_to_monitoring
                first initializing
                then monitoring;

            state monitoring {
                doc /* Spinning: ROS callbacks update rssi, ping and radio status. */
            }
            transition monitoring_to_cycling
                first monitoring
                accept ReasoningTick
                then cycling;
            transition monitoring_to_shuttingDown
                first monitoring
                accept ShutdownRequest
                then shuttingDown;

            state cycling {
                do action cycle : AutonomicCycle;
            }
            transition cycling_to_monitoring
                first cycling
                then monitoring;
            transition cycling_to_faulted
                first cycling
                accept InconsistentOntology
                then faulted;

            state faulted {
                doc /* Reasoner reported an inconsistent ontology; exception propagates to the node. */
            }
            transition faulted_to_shuttingDown
                first faulted
                then shuttingDown;

            state shuttingDown {
                entry action save : SaveOntology;
            }
            transition shuttingDown_to_done
                first shuttingDown
                then done;
        }

        /* ---------------------------------------------------------------------- */
        /* Metamodel status state machines                                         */
        /* ---------------------------------------------------------------------- */

        state def RadioComponentStatusMachine {
            doc /* componentStatusValue of radio_component_status. */
            entry; then unavailable;
            state available;
            state unavailable;
            transition unavailable_to_available first unavailable accept RcConnected then available;
            transition available_to_unavailable first available accept RcDisconnected then unavailable;
        }

        state def GoalStatusMachine {
            doc /* goalStatusValue of a GoalStatus individual (e.g. supervision_goal_status). */
            entry; then inactive;
            state inactive;
            state inProgress;
            state completed;
            state failed;
            transition inactive_to_inProgress first inactive accept GoalActivated then inProgress;
            transition inProgress_to_completed first inProgress accept GoalAchieved then completed;
            transition inProgress_to_failed first inProgress accept GoalAborted then failed;
        }

        state def SystemStatusMachine {
            doc /* systemStatusValue of airship_status, compiled from the component and goal statuses. */
            entry; then offline;
            state offline;
            state online;
            state degraded;
            transition offline_to_online first offline accept SystemStarted then online;
            transition online_to_degraded first online accept ComponentUnavailable then degraded;
            transition degraded_to_online first degraded accept AllComponentsAvailable then online;
            transition online_to_offline first online accept SystemStopped then offline;
            transition degraded_to_offline first degraded accept SystemStopped then offline;
        }

        /* ---------------------------------------------------------------------- */
        /* Mission manager (mission.py)                                            */
        /* ---------------------------------------------------------------------- */

        action def WaitForMavrosServices { doc /* Wait until set_home, set_mode, mission/clear, mission/push and cmd/arming are available. */ }
        action def WaitAutopilotInitialization { doc /* Wait for ArduPilot initialization (currently a fixed 20 s delay). */ }
        action def SetHomeCurrent { doc /* /mavros/cmd/set_home with current_gps = true. */ }
        action def ClearMission { doc /* /mavros/mission/clear. */ }
        action def CreateBasicMission {
            doc /* Home, takeoff (MAV_CMD_NAV_TAKEOFF, pitch 15 deg) and unlimited loiter waypoints. */
            out item waypoints : Waypoint[3] ordered;
        }
        action def PushMission {
            doc /* /mavros/mission/push from start_index 0. */
            in item waypoints : Waypoint[0..*] ordered;
        }
        action def SetFlightMode {
            doc /* /mavros/set_mode; only AUTO, LOITER and RTL are supported. */
            in attribute mode : FlightMode;
        }
        action def Arm { doc /* /mavros/cmd/arming with value = true. */ }
        action def SuperviseFlight { doc /* Spin until operator interrupt. */ }

        action def RunBasicMission {
            doc /* Basic fixed-wing mission sequence of the mission manager. */
            first start;
            then action waitServices : WaitForMavrosServices;
            then action waitInit : WaitAutopilotInitialization;
            then action setHome : SetHomeCurrent;
            then action clear : ClearMission;
            then action create : CreateBasicMission;
            then action push : PushMission {
                in waypoints = create.waypoints;
            }
            then action setAuto : SetFlightMode {
                in mode = FlightMode::AUTO;
            }
            then action arm : Arm;
            then action supervise : SuperviseFlight;
            then done;
        }
    }

    /* ===== A3SysScenarios (from A3SysScenarios.sysml) ===== */
    package A3SysScenarios {
        doc
        /*
         * Use cases of the UWV with A3Sys and the case scenarios of deliverable D7.2
         * (communication loss, battery drainage, localization system failure), plus the
         * interaction sequence of one monitoring / reasoning cycle.
         */

        private import ScalarValues::*;
        private import A3SysConcerns::Stakeholders::Operator;
        private import A3SysArchitecture::Messages::*;
        private import A3SysArchitecture::Hardware::UWV;
        private import A3SysArchitecture::Context::GroundControlStation;
        private import A3SysArchitecture::Context::SupervisorySystem;
        private import A3SysArchitecture::Context::MaritimeEnvironment;

        /* ---------------------------------------------------------------------- */
        /* Use cases                                                               */
        /* ---------------------------------------------------------------------- */

        use case def PerformCargoMission {
            doc /* Autonomous inter-island cargo delivery mission flown in ground effect. */
            subject uwv : UWV;
            actor operator : Operator;
            actor gcs : GroundControlStation;
            actor environment : MaritimeEnvironment;
            objective {
                doc /* Deliver the cargo to the mission objective while preserving the safety value. */
            }
        }

        use case def MaintainSelfAwareness {
            doc /* Continuously monitor components and capabilities and update the self-model (T7.2). */
            subject uwv : UWV;
            objective {
                doc /* The self-model reflects the actual state of components, capabilities, goals and values. */
            }
        }

        use case def AnticipateAndAdapt {
            doc /* Project future states and adapt the configuration or goals when requirements cannot be met (T7.3). */
            subject uwv : UWV;
            actor operator : Operator;
            actor supervisory : SupervisorySystem;
            objective {
                doc /* Keep stakeholder values above their thresholds by reconfiguration or goal change. */
            }
        }

        use case def CommunicationLoss {
            doc /* D7.2 Scenario 1: communication loss with the GCS. */
            subject uwv : UWV;
            actor operator : Operator;
            actor gcs : GroundControlStation;

            first start;
            then action flyToObjective { doc /* Drone is flying towards the mission objective. */ }
            then action loseGcsLink { doc /* Communication with the GCS is lost (radio_component_status = UNAVAILABLE). */ }
            then action exceedReconnectionTimeout { doc /* Reconnection timeout exceeds safety limits; the safety value decreases. */ }
            then action evaluateAlternatives { doc /* Metacontroller re-evaluates alternative capabilities / component categories; only a goal change is viable. */ }
            then action returnToLastLink { doc /* Mission goal reconfigured to return to the last waypoint with established connection. */ }
            then action reconnect { doc /* Drone reconnects with the GCS. */ }
            then action landOrLoiter { doc /* Drone lands or loiters in position, informs the operator and awaits instructions. */ }
            then done;
        }

        use case def BatteryDrainage {
            doc /* D7.2 Scenario 2: insufficient energy to reach the target. */
            subject uwv : UWV;
            actor supervisory : SupervisorySystem;

            attribute rtlViable : Boolean;

            first start;
            then action flyToObjective { doc /* Drone flies towards the mission objective. */ }
            then action estimateInsufficientEnergy { doc /* Battery monitor estimates insufficient energy to reach the target. */ }
            then action evaluateAlternatives { doc /* Metacontroller considers alternatives; only a mission goal change is viable. */ }
            then decide;
                if rtlViable then returnToLaunch;
                else landAtSafeLocation;

            action returnToLaunch { doc /* Goal set to Return To Launch (RTL). */ }
            then informSupervisory;

            action landAtSafeLocation { doc /* Goal set to land at a nearby safe location. */ }
            then informSupervisory;

            action informSupervisory { doc /* Inform the Supervisory System. */ }
            then done;
        }

        use case def LocalizationFailure {
            doc /* D7.2 Scenario 3: main localization system failure. */
            subject uwv : UWV;
            actor operator : Operator;

            first start;
            then action fly { doc /* During drone flight. */ }
            then action detectLocalizationUnavailable { doc /* Sensor monitor considers the main Localization System unavailable. */ }
            then action requestReconfiguration { doc /* A reconfiguration request is triggered; the metacontroller searches for alternative components. */ }
            then action selectFcsSensors { doc /* The redundant Flight Control System sensors are selected for localization. */ }
            then action continueMission { doc /* Mission continues with the alternative sensors, informing about the changes. */ }
            then done;
        }

        use case def OperateUwvWithA3Sys {
            doc /* Top-level use case: autonomous UWV operation with self-awareness, anticipation and adaptation. */
            subject uwv : UWV;
            actor operator : Operator;
            actor gcs : GroundControlStation;
            actor supervisory : SupervisorySystem;
            actor environment : MaritimeEnvironment;

            include use case cargoMission : PerformCargoMission;
            include use case selfAwareness : MaintainSelfAwareness;
            include use case anticipateAndAdapt : AnticipateAndAdapt;
        }

        use case operateUwv : OperateUwvWithA3Sys;
        use case scenario1 : CommunicationLoss;
        use case scenario2 : BatteryDrainage;
        use case scenario3 : LocalizationFailure;

        /* ---------------------------------------------------------------------- */
        /* Interaction sequence of one monitor / reasoning cycle                   */
        /* ---------------------------------------------------------------------- */

        attribute def UpdateMetricCall;
        attribute def UpdateStatusCall;
        attribute def ReasonCall;

        occurrence def MonitorAndReasonSequence {
            doc
            /*
             * Sequence of interactions in one autonomic cycle: ArduPilot publishes /ap/rc, MAVROS
             * publishes /mavros/timesync_status, the autonomic handler stores the values and, on
             * the next timer tick, updates the SysSelf self-model and triggers reasoning.
             */
            part ardupilot {
                event occurrence publishRc;
            }
            part mavros {
                event occurrence publishTimesync;
            }
            part autonomicHandler {
                event occurrence receiveRc;
                then event occurrence receiveTimesync;
                then event occurrence sendUpdateRssi;
                then event occurrence sendUpdateLatency;
                then event occurrence sendUpdateStatus;
                then event occurrence sendReason;
            }
            part sysSelf {
                event occurrence receiveUpdateRssi;
                then event occurrence receiveUpdateLatency;
                then event occurrence receiveUpdateStatus;
                then event occurrence receiveReason;
            }

            message rcMessage of RcMsg from ardupilot.publishRc to autonomicHandler.receiveRc;
            message timesyncMessage of TimesyncStatusMsg from mavros.publishTimesync to autonomicHandler.receiveTimesync;
            message updateRssi of UpdateMetricCall from autonomicHandler.sendUpdateRssi to sysSelf.receiveUpdateRssi;
            message updateLatency of UpdateMetricCall from autonomicHandler.sendUpdateLatency to sysSelf.receiveUpdateLatency;
            message updateStatus of UpdateStatusCall from autonomicHandler.sendUpdateStatus to sysSelf.receiveUpdateStatus;
            message reason of ReasonCall from autonomicHandler.sendReason to sysSelf.receiveReason;
        }

        occurrence monitorAndReason : MonitorAndReasonSequence;
    }

    /* ===== A3SysVerification (from A3SysVerification.sysml) ===== */
    package A3SysVerification {
        doc /* Verification cases of A3Sys executed on the SITL test bench (T5.3) for the D7.2 case scenarios. */

        private import VerificationCases::*;
        private import A3SysArchitecture::Simulation::SitlTestBench;
        private import A3SysArchitecture::Simulation::sitlTestBench;
        private import A3SysRequirements::*;

        verification def SitlScenarioTest {
            doc /* Generic SITL test: launch sim_launch.py, run the mission, inject a fault, observe the self-model and the vehicle response. */
            subject bench : SitlTestBench;

            first start;
            then action launchSimulation { doc /* ros2 launch a3sys sim_launch.py inside the fms container. */ }
            then action runMission { doc /* Upload and start the basic mission (mission_manager). */ }
            then action injectFault { doc /* Inject the scenario disturbance in SITL. */ }
            then action observe { doc /* Record /ap/rc, /mavros/timesync_status, logs (~/.ros/log) and airship_run.rdf. */ }
            then action evaluate { doc /* Compare self-model and vehicle response with the expected outcome. */ }
            then done;

            return verdict : VerdictKind;
        }

        verification def RadioMonitoringTest :> SitlScenarioTest {
            doc /* Disconnect / reconnect the RC link in SITL and check radio status, RSSI and latency in the self-model. */
            objective {
                verify SelfAwareness::'SA-03';
                verify SelfAwareness::'SA-04';
                verify SelfAwareness::'SA-05';
                verify SelfAwareness::'SA-06';
                verify SelfAwareness::'SA-08';
            }
        }

        verification def CommunicationLossTest :> SitlScenarioTest {
            doc /* D7.2 Scenario 1. */
            objective {
                verify Anticipation::'AN-03';
                verify Adaptation::'AD-02';
                verify Adaptation::'AD-07';
            }
        }

        verification def BatteryDrainageTest :> SitlScenarioTest {
            doc /* D7.2 Scenario 2. */
            objective {
                verify Anticipation::'AN-02';
                verify Adaptation::'AD-03';
            }
        }

        verification def LocalizationFailureTest :> SitlScenarioTest {
            doc /* D7.2 Scenario 3. */
            objective {
                verify Adaptation::'AD-04';
            }
        }

        verification def BasicMissionTest :> SitlScenarioTest {
            doc /* Basic mission (home, takeoff, loiter) without faults. */
            objective {
                verify MissionManagement::'MS-01';
                verify MissionManagement::'MS-02';
                verify MissionManagement::'MS-03';
                verify Interfaces::'IF-04';
                verify Interfaces::'IF-05';
            }
        }

        part sitlCampaign {
            doc /* SITL verification campaign (VV-01). */
            verification radioMonitoring : RadioMonitoringTest { subject bench = sitlTestBench; }
            verification communicationLoss : CommunicationLossTest { subject bench = sitlTestBench; }
            verification batteryDrainage : BatteryDrainageTest { subject bench = sitlTestBench; }
            verification localizationFailure : LocalizationFailureTest { subject bench = sitlTestBench; }
            verification basicMission : BasicMissionTest { subject bench = sitlTestBench; }
        }
    }

    /* ===== A3SysTraceability (from A3SysTraceability.sysml) ===== */
    package A3SysTraceability {
        doc
        /*
         * Traceability: satisfaction of requirements by architecture elements of the
         * operational context (airshipOperation) and of the SITL test bench, and the
         * allocation of D7.2 scenarios and behaviours to structure.
         */

        private import A3SysRequirements::*;
        private import A3SysArchitecture::Context::airshipOperation;
        private import A3SysArchitecture::Simulation::sitlTestBench;
        private import A3SysVerification::sitlCampaign;

        /* Requirement satisfaction ------------------------------------------- */

        satisfy StakeholderNeeds::'SN-01' by airshipOperation.uwv;
        satisfy StakeholderNeeds::'SN-02' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy StakeholderNeeds::'SN-03' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy StakeholderNeeds::'SN-04' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy StakeholderNeeds::'SN-05' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;

        satisfy SelfAwareness::'SA-01' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler.sysSelf;
        satisfy SelfAwareness::'SA-02' by airshipOperation.uwv.companionComputer.fms.a3sys.metamodelFile;
        satisfy SelfAwareness::'SA-03' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy SelfAwareness::'SA-04' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy SelfAwareness::'SA-05' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy SelfAwareness::'SA-06' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler.sysSelf.reasoner;
        satisfy SelfAwareness::'SA-07' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler.sysSelf;
        satisfy SelfAwareness::'SA-08' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler.sysSelf;
        satisfy SelfAwareness::'SA-09' by airshipOperation.uwv.companionComputer.fms.a3sys.metamodelFile;
        satisfy SelfAwareness::'SA-10' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;

        satisfy Anticipation::'AN-01' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy Anticipation::'AN-02' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy Anticipation::'AN-03' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;

        satisfy Adaptation::'AD-01' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler.sysSelf;
        satisfy Adaptation::'AD-02' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy Adaptation::'AD-03' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy Adaptation::'AD-04' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy Adaptation::'AD-05' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy Adaptation::'AD-06' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler.sysSelf;
        satisfy Adaptation::'AD-07' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;

        satisfy MissionManagement::'MS-01' by airshipOperation.uwv.companionComputer.fms.a3sys.missionManager;
        satisfy MissionManagement::'MS-02' by airshipOperation.uwv.companionComputer.fms.a3sys.missionManager;
        satisfy MissionManagement::'MS-03' by airshipOperation.uwv.companionComputer.fms.a3sys.missionManager;

        satisfy Interfaces::'IF-01' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy Interfaces::'IF-02' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy Interfaces::'IF-03' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy Interfaces::'IF-04' by airshipOperation.uwv.companionComputer.fms.mavros;
        satisfy Interfaces::'IF-05' by airshipOperation.gcs;
        satisfy Interfaces::'IF-06' by airshipOperation.uwv.companionComputer.fms.a3sys.metamodelFile;

        satisfy Performance::'PF-01' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy Performance::'PF-02' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy Performance::'PF-03' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler;
        satisfy Performance::'PF-04' by airshipOperation.uwv.companionComputer;

        satisfy DesignConstraints::'DC-01' by airshipOperation.uwv.companionComputer.fms.a3sys.autonomicHandler.sysSelf;
        satisfy DesignConstraints::'DC-02' by sitlTestBench.container;
        satisfy DesignConstraints::'DC-03' by airshipOperation.uwv.companionComputer.fms.a3sys;
        satisfy DesignConstraints::'DC-04' by airshipOperation.uwv;

        satisfy VerificationAndValidation::'VV-01' by sitlCampaign;
        // VV-02 (HITL, laboratory and field tests) is not yet satisfied in the model.
    }

    /* ===== A3SysViews (from A3SysViews.sysml) ===== */
    package A3SysViews {
        doc
        /*
         * Viewpoints, views and diagrams of the A3Sys model. Each viewpoint frames stakeholder
         * concerns from A3SysConcerns; each view definition satisfies a viewpoint and specialises
         * one of the SysML v2 standard view definitions; each view usage exposes model content
         * and selects a rendering (tree diagram, interconnection diagram, element table or
         * textual notation), i.e. it specifies a diagram or table of the model.
         */

        private import Views::*;
        private import StandardViewDefinitions::*;
        private import A3SysConcerns::*;
        private import A3SysConcerns::Stakeholders::*;

        /* ---------------------------------------------------------------------- */
        /* Viewpoints                                                              */
        /* ---------------------------------------------------------------------- */

        viewpoint stakeholderViewpoint {
            doc /* Who has an interest in A3Sys and what are their concerns? */
            frame safety;
            frame missionAchievement;
            frame transparency;
            frame modelTraceability;
        }

        viewpoint requirementsViewpoint {
            doc /* What must A3Sys do and how well, and which concern does each requirement address? */
            frame safety;
            frame selfAwareness;
            frame anticipation;
            frame adaptation;
            frame modelTraceability;
        }

        viewpoint contextViewpoint {
            doc /* How does the UWV with A3Sys interact with the operator, the GCS, the supervisory system and the environment? */
            frame transparency;
            frame interoperability;
        }

        viewpoint structureViewpoint {
            doc /* Which parts make up the UWV, its FMS and A3Sys? */
            frame systemBreakdown;
            frame safety;
        }

        viewpoint interconnectionViewpoint {
            doc /* Through which ports, topics, services and links are the parts connected? */
            frame interoperability;
            frame systemBreakdown;
        }

        viewpoint selfModelViewpoint {
            doc /* What knowledge does the metacontroller hold about the system (SysSelf metamodel)? */
            frame selfAwareness;
            frame modelTraceability;
        }

        viewpoint behaviorViewpoint {
            doc /* How does the MAPE-K loop, the mission and the status lifecycle unfold? */
            frame selfAwareness;
            frame adaptation;
            frame computationalFeasibility;
        }

        viewpoint scenarioViewpoint {
            doc /* How does the system respond in the D7.2 case scenarios? */
            frame safety;
            frame adaptation;
            frame anticipation;
        }

        viewpoint verificationViewpoint {
            doc /* How and where is each requirement satisfied and verified? */
            frame testability;
            frame modelTraceability;
        }

        /* ---------------------------------------------------------------------- */
        /* View definitions                                                        */
        /* ---------------------------------------------------------------------- */

        view def StakeholderConcernView :> GeneralView {
            satisfy stakeholderViewpoint;
            filter @SysML::PartDefinition or @SysML::ConcernDefinition or @SysML::ConcernUsage;
        }

        view def RequirementsView :> GeneralView {
            satisfy requirementsViewpoint;
            filter @SysML::RequirementDefinition or @SysML::RequirementUsage;
        }

        view def RequirementsTableView :> GridView {
            satisfy requirementsViewpoint;
            filter @SysML::RequirementUsage;
        }

        view def OperationalContextView :> InterconnectionView {
            satisfy contextViewpoint;
            filter @SysML::PartUsage or @SysML::PortUsage or @SysML::ConnectionUsage or @SysML::InterfaceUsage;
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
            filter @SysML::ItemDefinition or @SysML::ItemUsage or @SysML::EnumerationDefinition;
        }

        view def BehaviorActionFlowView :> ActionFlowView {
            satisfy behaviorViewpoint;
        }

        view def BehaviorStateView :> StateTransitionView {
            satisfy behaviorViewpoint;
        }

        view def UseCaseView :> GeneralView {
            satisfy scenarioViewpoint;
            filter @SysML::UseCaseDefinition or @SysML::UseCaseUsage or @SysML::PartUsage;
        }

        view def ScenarioFlowView :> ActionFlowView {
            satisfy scenarioViewpoint;
        }

        view def InteractionSequenceView :> SequenceView {
            satisfy scenarioViewpoint;
        }

        view def TraceabilityView :> GridView {
            satisfy verificationViewpoint;
            filter @SysML::SatisfyRequirementUsage or @SysML::VerificationCaseDefinition or @SysML::VerificationCaseUsage;
        }

        /* ---------------------------------------------------------------------- */
        /* Views (diagrams and tables)                                             */
        /* ---------------------------------------------------------------------- */

        package Diagrams {

            view 'D01 Stakeholders and Concerns' : StakeholderConcernView {
                expose A3SysConcerns::**;
                render asTreeDiagram;
            }

            view 'D02 Requirements Tree' : RequirementsView {
                expose A3SysRequirements::**;
                render asTreeDiagram;
            }

            view 'T01 Requirements Table' : RequirementsTableView {
                expose A3SysRequirements::**;
                render asElementTable;
            }

            view 'D03 Operational Context' : OperationalContextView {
                expose A3SysArchitecture::Context::airshipOperation;
                expose A3SysArchitecture::Context::airshipOperation::*;
                render asInterconnectionDiagram;
            }

            view 'D04 UWV Part Decomposition' : PartDecompositionView {
                expose A3SysArchitecture::Hardware::UWV::**;
                render asTreeDiagram;
            }

            view 'D05 Flight Management System Interconnection' : PartInterconnectionView {
                expose A3SysArchitecture::Software::FlightManagementSystem::**;
                render asInterconnectionDiagram;
            }

            view 'D06 A3Sys Package Interconnection' : PartInterconnectionView {
                expose A3SysArchitecture::Software::A3SysPackage::**;
                expose A3SysArchitecture::Software::AutonomicHandler::**;
                render asInterconnectionDiagram;
            }

            view 'D07 UWV Interconnection' : PartInterconnectionView {
                expose A3SysArchitecture::Hardware::UWV::**;
                render asInterconnectionDiagram;
            }

            view 'D08 Ports, Interfaces and Messages' : InterfaceDefinitionView {
                expose A3SysArchitecture::Messages::*;
                expose A3SysArchitecture::Ports::*;
                expose A3SysArchitecture::Interfaces::*;
                render asTreeDiagram;
            }

            view 'D09 SysSelf Metamodel' : MetamodelView {
                expose SysSelfMetamodel::**;
                render asTreeDiagram;
            }

            view 'D10 Autonomic Cycle (MAPE-K)' : BehaviorActionFlowView {
                expose A3SysBehavior::AutonomicCycle::**;
                render asInterconnectionDiagram;
            }

            view 'D11 Basic Mission' : BehaviorActionFlowView {
                expose A3SysBehavior::RunBasicMission::**;
                render asInterconnectionDiagram;
            }

            view 'D12 Autonomic Handler Lifecycle' : BehaviorStateView {
                expose A3SysBehavior::AutonomicHandlerLifecycle::**;
                render asInterconnectionDiagram;
            }

            view 'D13 Metamodel Status Machines' : BehaviorStateView {
                expose A3SysBehavior::RadioComponentStatusMachine::**;
                expose A3SysBehavior::GoalStatusMachine::**;
                expose A3SysBehavior::SystemStatusMachine::**;
                render asInterconnectionDiagram;
            }

            view 'D14 Use Cases' : UseCaseView {
                expose A3SysScenarios::OperateUwvWithA3Sys::**;
                render asTreeDiagram;
            }

            view 'D15 Scenario 1 Communication Loss' : ScenarioFlowView {
                expose A3SysScenarios::CommunicationLoss::**;
                render asInterconnectionDiagram;
            }

            view 'D16 Scenario 2 Battery Drainage' : ScenarioFlowView {
                expose A3SysScenarios::BatteryDrainage::**;
                render asInterconnectionDiagram;
            }

            view 'D17 Scenario 3 Localization Failure' : ScenarioFlowView {
                expose A3SysScenarios::LocalizationFailure::**;
                render asInterconnectionDiagram;
            }

            view 'D18 Monitor and Reason Sequence' : InteractionSequenceView {
                expose A3SysScenarios::MonitorAndReasonSequence::**;
            }

            view 'D19 SITL Test Bench' : PartInterconnectionView {
                expose A3SysArchitecture::Simulation::SitlTestBench::**;
                expose A3SysArchitecture::Simulation::FmsContainer::**;
                render asInterconnectionDiagram;
            }

            view 'D20 A3Sys Architecture' : PartInterconnectionView {
                doc
                /*
                 * Full-depth interconnection view of the operational context: the content of
                 * page "IV - A3Sys architecture (airshipOperation)" in A3Sys_architecture.drawio.
                 * Shows nested part and item usages (UWV hardware, FMS software, a3sys package,
                 * SysSelf), their ports and attributes, and the interfaces, connections and
                 * bindings between them. Behaviour (performed actions, exhibited states) is
                 * filtered out. Pages "GV - UWV part decomposition" and "GV - SysSelf metamodel"
                 * of the same file correspond to D04 and D09.
                 */
                expose A3SysArchitecture::Context::airshipOperation;
                expose A3SysArchitecture::Context::airshipOperation::**;
                filter @SysML::PartUsage or @SysML::ItemUsage or @SysML::PortUsage
                    or @SysML::ConnectionUsage or @SysML::BindingConnectorAsUsage
                    or @SysML::AttributeUsage;
                render asInterconnectionDiagram;
            }

            view 'T02 Requirement Satisfaction and Verification' : TraceabilityView {
                expose A3SysTraceability::*;
                expose A3SysVerification::**;
                render asElementTable;
            }

            view 'T03 Complete Model (textual)' {
                expose A3Sys::**;
                render asTextualNotation;
            }
        }
    }
}
