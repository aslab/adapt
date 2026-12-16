/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysMetamodel.sysml - package A3SysMetamodel
 * Baseline: A3Sys OpsCon v3.0, section 5.3 b, Tables 7 and 10, P-3, P-11
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
 
package A3SysMetamodel {
    doc
    /*
     * Vocabulary of the A3Sys self-model (TBox): the generic concepts in which the content of a
     * system (ABox) is written. The application-specific content is in each application package
     * (e.g. A3SysMyRobot in A3SysMyRobot.sysml), the source of the YAML self-model (SA-02).
     * Mission phases are generic here (MissionPhaseKind, without values); each application
     * package specialises MissionPhaseKind with its own phases (MyRobot: RobotPhaseKind).
     * DeploymentKind (mock, SIL, HIL, system of interest) is valid for any application.
     *
     * The self-model combines (OpsCon 5.3 b, AS-06):
     *   - the SysSelf value layer: Stakeholder, Value, Goal, Capability, Component, metrics
     *     (TPM -> MOP -> MOE) and statuses (ros_pkg/config/airship.rdf);
     *   - the AIRSHIP metamodel: Mission, Objective (with fallback objectives), Function,
     *     FunctionDesign, FunctionRequirement (A3Sys/airship.omn);
     *   - the authority levels and the catalogue of VERIFIED adaptations, so that reasoning
     *     only plans with admissible adaptations (OpsCon 5.3.1 item 3);
     *   - the configuration labels (VERIFIED / NOT-VERIFIED) and adaptation modes
     *     (STATIC / DYNAMIC) of P-3 and P-11, and the dynamic assemblies of the run-time
     *     ontology (OpsCon Table 10);
     *   - the FCS failsafes as known behaviours, and the hosting of nodes on companion
     *     computers (OpsCon 5.3 b, C-22).
     * The self-model has two parts: the read-only release ontology (application model and
     * VERIFIED catalogue) and the run-time ontology, which imports it and holds the dynamic
     * assemblies built in DYNAMIC mode. A dynamic assembly is selectable only if it satisfies
     * HardConstraintsSatisfied (P-3); it records the configuration generator that built it
     * (AD-16) and may carry the evidence of a run-time configuration verifier (AD-15), which
     * never changes its label.
     * How the SysSelf and AIRSHIP layers are finally merged is A3Sys development work
     * (OpsCon 7.3); here Objective specialises Goal and Function specialises Capability.
     *
     * OWL classes map to item definitions, object properties to reference features, datatype
     * properties to attributes, individuals to item usages.
     */

    private import ScalarValues::*;
    private import SequenceFunctions::*;
    private import ControlFunctions::*;

    /* ======================================================================================== */
    /* Enumerations                                                                             */
    /* ======================================================================================== */

    enum def ComponentStatusKind {
        AVAILABLE;
        UNAVAILABLE;
    }

    enum def FunctionStatusKind {
        doc /* Status of a function (capability): performing as required, underperforming, or not provided. */
        NOMINAL;
        DEGRADED;
        UNAVAILABLE;
    }

    enum def GoalStatusKind {
        doc /* Status of an objective; AT_RISK and PREDICTED_UNACHIEVABLE come from anticipation (S4, S6, S12). */
        INACTIVE;
        IN_PROGRESS;
        COMPLETED;
        FAILED;
        AT_RISK;
        PREDICTED_UNACHIEVABLE;
    }

    enum def SystemStatusKind {
        OFFLINE;
        ONLINE;
        DEGRADED;
    }

    enum def RequirementStatusKind {
        SATISFIED;
        UNSATISFIED;
        PREDICTED_UNSATISFIED;
    }

    enum def ComparisonKind {
        doc /* How a metric value is compared with the threshold of a function requirement. */
        AT_MOST;
        AT_LEAST;
    }

    enum def ValueChangeKind {
        INCREASED;
        PRESERVED;
        DECREASED;
    }

    enum def DeploymentKind {
        doc
        /*
         * Kind of deployment, valid for any application (OpsCon 5.4, Table 6). It types the
         * deployment configuration and restricts application-model elements to deployments.
         * For A-1: A3Sys-M is DEPLOY_M, A3Sys-S DEPLOY_SIL, A3Sys-C on the HIL rig DEPLOY_HIL,
         * and A3Sys-C on the craft DEPLOY_SOI.
         */
        DEPLOY_M     { doc /* Mock: A3Sys over software mock-ups of the supervised system. */ }
        DEPLOY_SIL   { doc /* Software in the loop: over a simulation of the system's software. */ }
        DEPLOY_HIL   { doc /* Hardware in the loop: over the system's hardware on a test rig. */ }
        DEPLOY_SOI   { doc /* System of interest: over the real system in operation. */ }
    }

    enum def PhaseRoleKind {
        doc
        /*
         * Generic role of a mission phase, valid for any application (P-6). An application maps
         * its own phases to roles in its model (phaseRoles); these are its synonyms of the
         * generic terms. A phase that is not mapped is OPERATING.
         */
        IDLE        { doc /* Ready and at rest before a run; reconfiguration and level raises allowed. */ }
        OPERATING   { doc /* Executing a run, in any application-specific phase. */ }
        COMPLETED   { doc /* The run has ended; the system is at rest again. */ }
    }

    attribute def MissionPhaseKind {
        doc
        /*
         * Phase of the mission of the supervised system, in which a requirement or objective
         * applies (mission state reported to A3Sys). Generic and without values: each application
         * package specialises it with an enumeration of its own phases, e.g.
         * enum def RobotPhaseKind :> MissionPhaseKind { PARKED; ... } in A3SysMyRobot.
         */
    }

    enum def ConfigurationLabelKind {
        doc /* Label of every configuration (P-3). */
        VERIFIED     { doc /* Part of the configuration-controlled catalogue of the release. */ }
        NOT_VERIFIED { doc /* Dynamic assembly built at run time by reasoning over the self-model. */ }
    }

    enum def AdaptationModeKind {
        doc /* Adaptation mode, orthogonal to the authority level (P-11). */
        STATIC  { doc /* Only VERIFIED configurations. */ }
        DYNAMIC { doc /* VERIFIED configurations, and NOT-VERIFIED ones within the hard constraints of P-3 and Table 10. */ }
    }

    enum def TriggerKind {
        doc /* Abnormal statuses that make the metacontroller consider an adaptation (AD-01). */
        COMPONENT_UNAVAILABLE;
        FUNCTION_STATUS;
        REQUIREMENT_VIOLATED;
    }

    /* ======================================================================================== */
    /* Authority levels (OpsCon 5.4, Table 7)                                                   */
    /* ======================================================================================== */

    enum def AuthorityLevel {
        doc
        /*
         * A3Sys authority levels, ordered by reach: how close the effect of an A3Sys action can
         * get to the motion of the craft (not by how independently A3Sys decides). Each level
         * permits everything the level below permits, and more.
         */
        L0 { doc /* Offline / replay: recorded logs only; no live effect. */ }
        L1 { doc /* Monitoring: acts on nothing outside A3Sys; would-have decisions logged. */ }
        L2 { doc /* Advisory: acts on people, through information; the crew decides. */ }
        L3 { doc /* Shadow adaptation: acts on the shadow autonomy stack (outputs connected to nothing), without confirmation. */ }
        L4 { doc /* Supervised adaptation: acts on the active stack and non-flight-critical hardware, after confirmation or pre-approval. */ }
        L5 { doc /* Autonomous adaptation: L4 without confirmation, plus the mission through the FMS command path. */ }
    }

    calc def LevelRank {
        doc /* Rank of an authority level (0..5), used for ceiling and guard comparisons. */
        in level : AuthorityLevel;
        return rank : Integer = if level == AuthorityLevel::L0 ? 0
            else if level == AuthorityLevel::L1 ? 1
            else if level == AuthorityLevel::L2 ? 2
            else if level == AuthorityLevel::L3 ? 3
            else if level == AuthorityLevel::L4 ? 4
            else 5;
    }

    calc def Permits {
        doc /* True when the current level permits an action that requires the given level (guard check, OpsCon 5.3.1 item 4). */
        in current : AuthorityLevel;
        in required : AuthorityLevel;
        return permitted : Boolean = LevelRank(current) >= LevelRank(required);
    }

    calc def LabelAdmissible {
        doc
        /*
         * OpsCon Table 10: whether a configuration with the given label may be used at the
         * given level, in the given mode and deployment. VERIFIED is always admissible (within
         * the level). NOT-VERIFIED needs DYNAMIC mode; at L5 it is admissible only on mock and
         * SIL deployments. At L4 it also needs case-by-case confirmation (PreApprovalAllowed);
         * the hard constraints of P-3 are checked separately.
         */
        in label : ConfigurationLabelKind;
        in mode : AdaptationModeKind;
        in level : AuthorityLevel;
        in deployment : DeploymentKind;
        return admissible : Boolean = label == ConfigurationLabelKind::VERIFIED
            or (mode == AdaptationModeKind::DYNAMIC
                and (level != AuthorityLevel::L5
                     or deployment == DeploymentKind::DEPLOY_M
                     or deployment == DeploymentKind::DEPLOY_SIL));
    }

    calc def PreApprovalAllowed {
        doc /* Only VERIFIED adaptations may be pre-approved at L4; NOT-VERIFIED ones need case-by-case confirmation (Table 7, Table 10). */
        in label : ConfigurationLabelKind;
        return allowed : Boolean = label == ConfigurationLabelKind::VERIFIED;
    }

    constraint def HardConstraintsSatisfied {
        doc
        /*
         * The hard constraints of P-3 that a NOT-VERIFIED configuration (dynamic assembly)
         * must satisfy before it can be selected (AD-13). Four are computed from the
         * self-model. Human authority (P-2) and COLREG / crew awareness (CO-06) cannot be
         * decided from the self-model alone: they are inputs, supplied by the anticipator
         * (time to FCS failsafe, AN-10) and, where present, by the configuration verifier
         * (AD-15). What cannot be established counts as violated (the input is set true).
         * Satisfying the constraint does not make the assembly VERIFIED: LabelAdmissible
         * (Table 10) still applies.
         */
        in assembly : DynamicAssembly;
        in currentLevel : AuthorityLevel;
        in ceiling : AuthorityLevel;
        in unavailableComponents : Component[0..*];
        in unavailableFunctions : Function[0..*];
        in conflictsWithCrewOrFailsafe : Boolean;
        in degradesColregOrCrewAwareness : Boolean;

        /* 1. P-1, P-8: the level in force permits the assembly and the assembly does not need more than the ceiling. */
        attribute withinLevelAndCeiling : Boolean =
            Permits(currentLevel, assembly.requiredLevel)
            and LevelRank(assembly.requiredLevel) <= LevelRank(ceiling);
        /* 2. CO-01, CO-03: no component inside the FCS is switched or reconfigured (reading FCS sensors through MAVLink is allowed); A3Sys has no effector towards actuators, so no assembly can open such a path. */
        attribute noFcsChange : Boolean =
            isEmpty(assembly.switchesComponent) or not assembly.switchesComponent.insideFcs;
        /* 3. FCS operability (AD-09): no flight-critical component is switched, and the assembled design does not take a flight-critical resource except read-only FCS sensors. */
        attribute fcsOperable : Boolean =
            (isEmpty(assembly.switchesComponent) or not assembly.switchesComponent.flightCritical)
            and assembly.assembledDesign.requiresComponents->forAll { in c : Component; not c.flightCritical or c.insideFcs };
        /* 4. P-2: no conflict with the RPIC, an Abort call or an FCS failsafe (e.g. the fallback would take effect after the failsafe fires). */
        attribute humanAuthorityKept : Boolean = not conflictsWithCrewOrFailsafe;
        /* 5. CO-06: COLREG compliance and the crew's situational awareness are not degraded. */
        attribute colregAndAwarenessKept : Boolean = not degradesColregOrCrewAwareness;
        /* 6. Complete dependency check: every hard dependency of the assembled design is available. */
        attribute dependenciesComplete : Boolean =
            assembly.assembledDesign.requiresComponents->forAll { in c : Component; not (unavailableComponents->includes(c)) }
            and assembly.assembledDesign.requiresFunctions->forAll { in f : Function; not (unavailableFunctions->includes(f)) };

        withinLevelAndCeiling and noFcsChange and fcsOperable
            and humanAuthorityKept and colregAndAwarenessKept and dependenciesComplete
    }

    enum def GenerationMethodKind {
        doc /* How a configuration generator builds dynamic assemblies (AD-16, C-21). */
        MOCK                 { doc /* Scripted assemblies from the scenario file (A3Sys-M). */ }
        SELF_MODEL_REASONING { doc /* Capability matching over the self-model: function designs composed from available components that realise the required capabilities (built-in). */ }
        CONSTRAINT_SOLVING   { doc /* Answer-set programming, SAT or SMT encoding of the self-model, optimised by value (future work). */ }
        SEARCH_BASED         { doc /* Heuristic or evolutionary search over configurations, evaluated by a configuration verifier (future work). */ }
    }

    enum def VerificationMethodKind {
        doc /* How a run-time configuration verifier checks a dynamic assembly (AD-15; future work). */
        NONE                    { doc /* No verifier: only the hard constraints and Table 10. */ }
        MOCK                    { doc /* Scripted verdicts and the kinematic and energy model of A3Sys-M. */ }
        FORMAL_VERIFICATION     { doc /* Model checking or SMT over the assembly, its requirements and the constraints. */ }
        MODEL_EXECUTION         { doc /* Execution of the self-model behaviour of the assembly (e.g. executable SysML, ontology reasoning). */ }
        DIGITAL_TWIN_SIMULATION { doc /* Faster-than-real-time simulation of the assembly in a digital twin from the current state. */ }
    }

    enum def ConfigurationVerdictKind {
        doc /* Verdict of a run-time configuration verifier. FAILED discards the assembly; INCONCLUSIVE and PASSED keep it NOT-VERIFIED. */
        PASSED;
        FAILED;
        INCONCLUSIVE;
    }

    enum def DecisionAuthorityKind {
        doc /* Who decides an adaptation at a given level (OpsCon Table 7, column "Who decides"). */
        NONE;
        CREW;
        A3SYS;
        OPERATOR_CONFIRMATION;
        OPERATOR_PRE_APPROVAL;
    }

    enum def AdaptationTargetKind {
        doc
        /*
         * What an adaptation acts on (OpsCon Table 7, column "Acts on"), which fixes the lowest
         * level at which it has an effect: PEOPLE L2 (advice); STACK L3 on the shadow stack,
         * L4 (confirmed or pre-approved) and L5 on the active stack; HARDWARE (non-flight-critical
         * nodes only) L4 confirmed or pre-approved, L5; MISSION L5 (FMS command path).
         */
        PEOPLE;
        STACK;
        HARDWARE;
        MISSION;
    }

    enum def AdaptationKind {
        doc /* Kinds of adaptation in the catalogue; NO_ALTERNATIVE is the explicit report of P-7. */
        SUBSTITUTE_FUNCTION_DESIGN;
        REWEIGHT_FUSION;
        SET_PARAMETERS;
        POWER_CYCLE_NODE;
        SWITCH_NODE_POWER;
        CHANGE_OBJECTIVE;
        REQUEST_REPLAN;
        RECOMMEND;
        MIGRATE_NODE  { doc /* Start, stop or move a node between companion computers (C-22). */ }
        FMS_FAILOVER  { doc /* Start the essential nodes on the secondary companion computer after loss of the primary (S18). */ }
        NO_ALTERNATIVE;
    }

    /* ======================================================================================== */
    /* SysSelf value layer                                                                      */
    /* ======================================================================================== */

    abstract item def Stakeholder {
        doc /* An entity with interests in, or concerns relative to a system. */
        ref item isInterestedIn : Value[0..*];
    }

    abstract item def Value {
        doc /* Amount of benefit the thing provides to the stakeholders. */
        ref item aligns : Goal[0..*];
        ref item isContributedBy : Component[0..*];
        attribute weight : Real default = 1.0;
    }

    abstract item def Goal {
        doc /* Specific task achievable. */
        ref item isAlignedWith : Value[0..*];
        ref item isEnabledBy : Capability[0..*];
    }

    abstract item def Capability {
        doc /* Expected operational outcome (function) that satisfies a need under specified conditions with some performance standards. */
        ref item enables : Goal[0..*];
        ref item isRealizedBy : Component[0..*];
    }

    abstract item def Component {
        doc /* One of the parts with discrete structure that make up a system, at a given level of analysis. */
        ref item realizes : Capability[0..*];
        ref item contributes : Value[0..*];
        attribute flightCritical : Boolean default = false;
        /* flightCritical: never switched by A3Sys (S11, AD-09). aigNode: the AiG node feeding a switchable component (C-18). deployments: the deployments in which the component exists (all when empty). insideFcs: a sensor of the flight controller, read through MAVLink and never configured by A3Sys (CO-03). hostedOn: the companion computer a software node runs on (C-22). */
        attribute aigNode : String[0..1];
        attribute deployments : DeploymentKind[0..*];
        attribute insideFcs : Boolean default = false;
        ref item hostedOn : Component[0..1];
    }

    item def Interface {
        doc /* A shared boundary to connect components for the purpose of passing information amongst them. */
    }

    item def Constraint {
        doc /* A restriction or requirement imposed that cannot be traded off. */
    }

    abstract item def Metric {
        doc /* Quantitative measure of an attribute. */
        attribute metricValue : Real[1];
        attribute unit : String[0..1];
    }

    abstract item def MeasureOfEffectiveness :> Metric {
        doc /* How well a goal or value is achieved. */
        ref item measuresValue : Value[1];
    }

    abstract item def MeasureOfPerformance :> Metric {
        doc /* How well a capability performs. */
        ref item measuresCapability : Capability[1];
    }

    abstract item def TechnicalPerformanceMeasure :> Metric {
        doc /* Performance of a component. */
        ref item measuresComponent : Component[1];
    }

    abstract item def Status {
        doc /* Condition at which the entity is currently standing. */
    }

    abstract item def ComponentStatus :> Status {
        ref item reportsComponentStatus : Component[1];
        attribute componentStatusValue : ComponentStatusKind[1];
    }

    abstract item def FunctionStatus :> Status {
        ref item reportsFunctionStatus : Capability[1];
        attribute functionStatusValue : FunctionStatusKind[1];
    }

    abstract item def GoalStatus :> Status {
        ref item reportsGoalStatus : Goal[1];
        attribute goalStatusValue : GoalStatusKind[1];
    }

    abstract item def SystemStatus :> Status {
        ref item compiles : Status[0..*];
        attribute systemStatusValue : SystemStatusKind[1];
    }

    item def FcsFailsafe {
        doc
        /*
         * A failsafe of the FCS modelled as a known behaviour (OpsCon 5.3 b, [AP-FS]): what
         * triggers it, after which timeout, and what it does. A3Sys anticipates it (AN-10) and
         * never conflicts with it (P-2, SN-31).
         */
        attribute failsafeName : String;
        attribute trigger : String;
        attribute timeoutS : Real;
        attribute failsafeAction : String;
        ref item watches : FunctionRequirement[0..*];
    }

    /* ======================================================================================== */
    /* AIRSHIP metamodel                                                                        */
    /* ======================================================================================== */

    item def Mission {
        doc /* A mission of the craft: an ordered set of objectives. */
        ref item objectives : Objective[1..*] ordered;
    }

    item def Objective :> Goal {
        doc /* An objective of a mission, possibly with fallback objectives (land in place, return, RTL). */
        ref item fallbacks : Objective[0..*] ordered;
        attribute isFallback : Boolean default = false;
        ref item requirements : FunctionRequirement[0..*];
        attribute phases : MissionPhaseKind[0..*];
    }

    item def Function :> Capability {
        doc /* A function of the craft, provided by one of its function designs. */
        ref item designs : FunctionDesign[1..*];
        ref item defaultDesign : FunctionDesign[1];
        ref item activeDesign : FunctionDesign[0..1];
        ref item requirements : FunctionRequirement[0..*];
    }

    item def FunctionDesign {
        doc
        /*
         * A way of providing a function, with its dependencies on components, other functions
         * and requirements (TOMASYS/MROS term). A design is usable when all its hard
         * dependencies are available; soft dependencies only lower its expected performance.
         */
        ref item solves : Function[1];
        ref item requiresComponents : Component[0..*];
        ref item requiresFunctions : Function[0..*];
        ref item softDependencies : Component[0..*];
        ref item requirements : FunctionRequirement[0..*];
        attribute expectedPerformance : Real;
        attribute deployments : DeploymentKind[0..*];
    }

    item def FunctionRequirement {
        doc
        /*
         * Requirement on a function (or, through Objective::requirements, on an objective),
         * bound to a metric with a threshold. metricName is the key published in diagnostics or
         * derived by the anticipator; predicted requirements are evaluated on anticipated values.
         */
        ref item constrains : Function[0..1];
        ref item boundMetric : Metric[0..1];
        attribute metricName : String;
        attribute threshold : Real;
        attribute comparison : ComparisonKind;
        attribute phases : MissionPhaseKind[0..*];
        attribute predicted : Boolean default = false;
        attribute requirementStatus : RequirementStatusKind default = RequirementStatusKind::SATISFIED;
    }

    /* ======================================================================================== */
    /* Catalogue, adaptations and decisions                                                     */
    /* ======================================================================================== */

    item def Adaptation {
        doc
        /*
         * An adaptation, with the lowest authority level that permits it and its label (P-3).
         * Catalogue adaptations are VERIFIED; dynamic assemblies are NOT-VERIFIED. Above the
         * level in force, or where its label is not admissible (Table 10), the adaptation is
         * reported as a would-have decision. Only VERIFIED adaptations may be pre-approved.
         */
        attribute adaptationId : String;
        attribute kind : AdaptationKind;
        attribute target : AdaptationTargetKind;
        attribute requiredLevel : AuthorityLevel;
        attribute preApprovable : Boolean default = false;
        attribute label : ConfigurationLabelKind default = ConfigurationLabelKind::VERIFIED;
        assert constraint preApprovalOnlyIfVerified { not preApprovable or PreApprovalAllowed(label) }
        ref item appliesTo : FunctionDesign[0..*];
        ref item setsObjective : Objective[0..1];
        ref item switchesComponent : Component[0..1];
        ref item adaptsFunction : Function[0..1];
        attribute aigNode : String[0..1];
        attribute argument : String[0..1];
        attribute parametersJson : String[0..1];
        ref item onComponentUnavailable : Component[0..*];
        ref item onFunctionStatus : Function[0..*];
        ref item onRequirementViolated : FunctionRequirement[0..*];
        attribute requiresPredicates : String[0..*];
        attribute preferIfPredicates : String[0..*];
        attribute priority : Integer default = 0;
        attribute maxAttempts : Integer default = 1;
        attribute settleTime : Real default = 3.0;
        attribute reason : String[0..1];
        item valueChanges : ValueChange[0..*];
    }

    item def Catalogue {
        doc /* Configuration-controlled set of VERIFIED adaptations, part of the release ontology of the A3Sys release (P-3). */
        attribute releaseTag : String;
        item adaptations : Adaptation[1..*];
    }

    item def VerificationEvidence {
        doc /* Result of a run-time check of a dynamic assembly by a configuration verifier (AD-15): logged with the decision and shown at the console. Never a substitute for release verification. */
        attribute method : VerificationMethodKind;
        attribute verdict : ConfigurationVerdictKind;
        attribute confidence : Real;
        attribute horizonS : Real;
        attribute durationS : Real;
        attribute summary : String;
    }

    item def DynamicAssembly :> Adaptation {
        doc
        /*
         * A configuration built by A3Sys at run time, in DYNAMIC mode, by reasoning over the
         * self-model: e.g. a new function design composed from available components whose
         * capabilities and relations satisfy the function requirements (P-3, C-21). Always
         * NOT-VERIFIED; it must satisfy HardConstraintsSatisfied (P-3) before it can be
         * selected. hardConstraintsChecked records the result; evidence holds the verdicts of
         * the run-time configuration verifier, if any (AD-15).
         */
        attribute :>> label = ConfigurationLabelKind::NOT_VERIFIED;
        attribute :>> preApprovable = false;
        item assembledDesign : FunctionDesign[0..1];
        attribute inferredFrom : String[0..*];
        attribute generatedBy : GenerationMethodKind;
        attribute hardConstraintsChecked : Boolean;
        item evidence : VerificationEvidence[0..*];
    }

    item def RuntimeOntology {
        doc
        /*
         * Run-time part of the self-model: imports the read-only release ontology and holds the
         * dynamic assemblies of a run (P-11). It is a product of the run, not a configuration
         * change (P-6); it is logged and saved with the run (P-5) and its assemblies may be
         * promoted to VERIFIED in a later release (TBD-20).
         */
        attribute runId : String;
        attribute releaseTag : String;
        item assemblies : DynamicAssembly[0..*];
    }

    item def ValueChange {
        ref item affectedValue : Value[1];
        attribute change : ValueChangeKind;
    }

    item def Decision {
        doc /* A decision of the metacontroller: executed, or logged/advised as would-have (P-5). */
        ref item adaptation : Adaptation[1];
        attribute executed : Boolean;
        attribute levelInForce : AuthorityLevel;
        attribute modeInForce : AdaptationModeKind;
        attribute label : ConfigurationLabelKind;
        attribute reasons : String[0..*];
        item valueChanges : ValueChange[0..*];
    }

    item def ApplicationModel {
        doc
        /*
         * The self-model content of one supervised system: its components, functions and
         * designs, requirements, objectives, values, parameters, phase roles, FCS failsafes and
         * catalogue of VERIFIED adaptations, written with the concepts of this package. With
         * the catalogue it forms the release ontology. Each application
         * package specialises it (MyRobot: A3SysMyRobot::MyRobotApplicationModel); the A3Sys
         * self-model manager holds one (A3SysArchitecture::Core::SelfModelManager).
         */
    }
}
