/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysBehavior.sysml - package A3SysBehavior
 * Baseline: A3Sys OpsCon v3.0, sections 4.5, 5.2, 5.3.1, 5.5 (Figures 3, 5, 6; Tables 5, 7)
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysBehavior {
    doc
    /*
     * Behaviour of A3Sys (model v3.0).
     *
     *   Signals                events accepted by the state machines
     *   AuthorityCalcs         raise and lower admissibility (P-1, P-9, AU-09, AU-10)
     *   SelfModelOperations    load, update, reason, check consistency (SysSelf)
     *   AutonomicLoop          the guarded MAPE-K cycle of the metacontroller (Figure 3)
     *   Enforcement            the guard run by every effect point (Figure 6, Table 5)
     *   AuthorityMachine       the authority-level state machine (Figure 5)
     *   ModeMachine            the adaptation-mode state machine (STATIC / DYNAMIC, P-11)
     *   Lifecycle              the A3Sys lifecycle (start-up checks, run, Fault, shutdown)
     *   StatusMachines         status machines of components, functions, objectives, system
     *   Services               trajectory validation, power demand, L0 replay, readiness,
     *                          fault injection, failsafe anticipation
     *
     * The level is never raised by A3Sys itself (P-9); every effect is checked against the
     * level in force at the point where it leaves A3Sys (P-8); any doubt lowers the level.
     */

    private import ScalarValues::*;
    private import A3SysMetamodel::AuthorityLevel;
    private import A3SysMetamodel::LevelRank;
    private import A3SysMetamodel::Permits;
    private import A3SysMetamodel::ComponentStatusKind;
    private import A3SysMetamodel::FunctionStatusKind;
    private import A3SysMetamodel::GoalStatusKind;
    private import A3SysMetamodel::SystemStatusKind;
    private import A3SysMetamodel::Adaptation;
    private import A3SysMetamodel::Decision;
    private import A3SysMetamodel::AdaptationModeKind;
    private import A3SysMetamodel::DynamicAssembly;
    private import A3SysMetamodel::HardConstraintsSatisfied;
    private import A3SysMetamodel::VerificationEvidence;
    private import A3SysMetamodel::VerificationMethodKind;
    private import A3SysMetamodel::GenerationMethodKind;
    private import A3SysArchitecture::Messages::*;

    /* ======================================================================================== */
    package Signals {
        doc /* Events accepted by the A3Sys state machines. */

        attribute def StartRequest { doc /* Launch of the A3Sys nodes with a deployment configuration. */ attribute replayMode : Boolean; }
        attribute def ShutdownRequest { doc /* Node shutdown (SIGINT / lifecycle shutdown). */ }
        attribute def ReasoningTick { doc /* Timer event every reasoning period (PF-01). */ }
        attribute def ConfigurationValid { doc /* Deployment configuration present and integrity-checked (AU-02). */ }
        attribute def ConfigurationInvalid { doc /* Deployment configuration missing or altered: A3Sys refuses to start. */ }
        attribute def ModelInconsistent { doc /* The reasoner reports an inconsistent self-model. */ }
        attribute def InternalFault { doc /* Exception, reasoner time-out or inconsistency (S9, P-4). */ attribute cause : String; }
        attribute def ReplayFinished;

        attribute def RaiseRequest {
            doc /* Raise request; only accepted from a human at the console and confirmed (P-9, AU-09). */
            attribute target : AuthorityLevel;
            attribute source : LevelChangeSourceKind;
            attribute confirmed : Boolean;
        }
        attribute def LowerRequest {
            doc
            /*
             * Lower request, accepted from anyone (P-9, AU-10): console, GCS (C2O on behalf of
             * the crew), FMS, or A3Sys itself. The authority manager turns console loss, stale
             * heartbeats and enforcement violations into automatic lower requests.
             */
            attribute target : AuthorityLevel;
            attribute source : LevelChangeSourceKind;
        }
        attribute def ConsoleLost { doc /* Console link lost: lower to the console-loss level of the configuration (S13). */ }
        attribute def StaleLevel { doc /* An effect point has not received a fresh authority heartbeat: it acts as if at L1 (AU-08). */ }
        attribute def EnforcementViolation { doc /* An effect point refused an action above the level in force, or with a label not admissible (S13, AU-14): lower to L1. */ attribute effectPoint : String; }
        attribute def DynamicModeRequest { doc /* Request to enter DYNAMIC mode: only from the operator at the console, confirmed, within the highest mode (P-11, AU-13). */ attribute source : LevelChangeSourceKind; attribute confirmed : Boolean; }
        attribute def StaticModeRequest { doc /* Request to return to STATIC mode: from anyone, at any time (P-11). */ attribute source : LevelChangeSourceKind; }
        attribute def HostLost { doc /* A companion computer stopped (S18). */ attribute host : String; }

        attribute def ComponentAvailable;
        attribute def ComponentLost;
        attribute def RequirementViolated;
        attribute def RequirementRestored;
        attribute def AlternativeApplied;
        attribute def NoAlternative;
        attribute def GoalActivated;
        attribute def GoalAchieved;
        attribute def GoalAborted;
        attribute def GoalThreatened { doc /* Anticipation: an objective is at risk (S4, S5). */ }
        attribute def GoalPredictedUnachievable { doc /* Anticipation: an objective will not be achieved (S6, S12). */ }
        attribute def GoalRecovered;
        attribute def SystemStarted;
        attribute def SystemStopped;
        attribute def DegradationDetected;
        attribute def AllNominal;
    }

    /* ======================================================================================== */
    package AuthorityCalcs {
        doc /* Admissibility of level changes (OpsCon 5.2). */

        calc def RaiseAdmissible {
            doc /* A raise is admissible only if requested by a human at the console, confirmed, above the current level and within the ceiling. */
            in current : AuthorityLevel;
            in target : AuthorityLevel;
            in ceiling : AuthorityLevel;
            in source : LevelChangeSourceKind;
            in confirmed : Boolean;
            return admissible : Boolean =
                source == LevelChangeSourceKind::CONSOLE and confirmed
                and LevelRank(target) > LevelRank(current)
                and LevelRank(target) <= LevelRank(ceiling);
        }

        calc def LowerAdmissible {
            doc /* A lower request from any source is admissible whenever it lowers the level; live levels never go below L1. */
            in current : AuthorityLevel;
            in target : AuthorityLevel;
            return admissible : Boolean =
                LevelRank(target) < LevelRank(current) and LevelRank(target) >= 1;
        }
    }

    /* ======================================================================================== */
    package SelfModelOperations {
        doc /* SysSelf operations over the self-model (OWL ontology through Owlready2). */

        action def CheckConfigurationIntegrity {
            doc /* Verify the deployment configuration digest; refuse to start if missing or altered (AU-02, P-6). */
            out attribute valid : Boolean;
        }
        action def LoadOntology {
            doc /* Load the application model of the deployment (A-1, SIL or mockup ABox) and the metamodel TBox. */
            in item document : OntologyDocument;
        }
        action def CheckComponentsPresent { doc /* Compare components present on the network with those in the model (SA-03). */ }
        action def UpdateMetric {
            doc /* Set the value of a metric (TPM / MOP) from an observer. */
            in attribute metricName : String;
            in attribute metricValue : Real;
        }
        action def UpdateStatus {
            doc /* Set the status of a component from an observer. */
            in attribute statusName : String;
            in attribute statusValue : ComponentStatusKind;
        }
        action def Reason {
            doc /* Run the OWL reasoner (Pellet / HermiT / Openllet): infer requirement, function, objective and value statuses (SA-08, SA-09). */
            out attribute consistent : Boolean;
        }
        action def SaveSnapshot {
            doc /* Save the self-model snapshot (RDF/XML) for the log and for L0 replay. */
            out item runSnapshot : OntologyDocument;
        }
    }

    /* ======================================================================================== */
    package AutonomicLoop {
        doc
        /*
         * Guarded MAPE-K cycle of the metacontroller (OpsCon Figure 3). The level in force
         * shapes planning (only admissible adaptations are selected for execution, AU-04);
         * inadmissible ones are recorded as would-have decisions (AD-10). Execution goes only
         * through effect points, each of which checks the level again (AU-05).
         */
        private import SelfModelOperations::*;
        private import Enforcement::GuardedEffect;

        action def Monitor {
            doc /* Write observer data (diagnostics, power, FCS telemetry, environment, mission) into the self-model (T7.2 item 2). */
        }
        action def Analyse {
            doc /* Reason over the self-model; propagate impacts on functions, objectives and values (SA-08, SA-09). */
            out attribute consistent : Boolean;
        }
        action def Anticipate {
            doc /* Project craft and environment states over the horizon: energy, sea state, detection vs stopping distance, GNSS, link, take-off (AN-01..AN-08). */
            out attribute threatsFound : Boolean;
        }
        action def SearchAlternatives {
            doc /* Search the VERIFIED catalogue for alternatives whose dependencies are available (AD-01, P-3). */
            out item candidates : Adaptation[0..*];
            out attribute found : Boolean;
        }
        action def AssembleDynamic {
            doc /* DYNAMIC mode only, when no VERIFIED alternative is found: the configuration generator (built-in, or external through IF-18) assembles configurations from the self-model within a time budget, labels them NOT-VERIFIED, records its method and stores them in the run-time ontology (AD-13, AD-16). */
            in attribute method : GenerationMethodKind;
            in attribute timeBudgetS : Real;
            in attribute maxCandidates : Integer;
            out item candidates : DynamicAssembly[0..*];
            out attribute found : Boolean;
        }
        action def CheckHardConstraints {
            doc
            /*
             * Evaluate HardConstraintsSatisfied (P-3) for every dynamic assembly, with the level
             * and ceiling in force, the unavailable components and functions of the self-model,
             * and the P-2 / CO-06 findings of the anticipator. Set hardConstraintsChecked;
             * log each rejected assembly with the constraint it violates (P-5).
             */
            in item candidates : DynamicAssembly[0..*];
            in attribute currentLevel : AuthorityLevel;
            in attribute ceiling : AuthorityLevel;
            out item passed : DynamicAssembly[0..*];
            out attribute anyPassed : Boolean;
        }
        action def VerifyConfiguration {
            doc
            /*
             * Optional run-time verification of the assemblies that passed the hard constraints
             * (AD-15), by the configuration verifier of the deployment, within a time budget.
             * FAILED: discarded and logged. INCONCLUSIVE or time-out: kept, reported as such.
             * PASSED: kept, with its evidence. The label stays NOT-VERIFIED in every case and
             * Table 10 still applies. Without a verifier (method NONE) all assemblies pass
             * through unchanged.
             */
            in item candidates : DynamicAssembly[0..*];
            in attribute method : VerificationMethodKind;
            in attribute timeBudgetS : Real;
            out item kept : DynamicAssembly[0..*];
            out item evidence : VerificationEvidence[0..*];
            out attribute anyKept : Boolean;
        }
        action def SelectByValue {
            doc /* Select the candidate that preserves most stakeholder value, preferring VERIFIED at equal value; compute the value changes (AD-02, P-3). */
            in item candidates : Adaptation[0..*];
            out item selected : Decision[0..1];
        }
        action def ClassifyByLevel {
            doc
            /*
             * Compare the required level of the selected adaptation with the level in force, and
             * its label with the mode, level and deployment (Table 10, LabelAdmissible):
             * admissible -> execute (L3 shadow, L4 confirmed/pre-approved, L5 automatic);
             * otherwise -> would-have decision (logged at L1, advised at L2).
             */
            in item selected : Decision[0..1];
            in attribute currentLevel : AuthorityLevel;
            in attribute currentMode : AdaptationModeKind;
            out attribute admissible : Boolean;
        }
        action def AwaitConfirmation {
            doc /* L4: present the adaptation at the console and wait for confirmation, unless pre-approved (AU-11; NOT-VERIFIED adaptations are never pre-approved). Lowering cancels it. */
            in item selected : Decision[0..1];
            out attribute approved : Boolean;
        }
        action def RecordWouldHave {
            doc /* Log the decision as would-have with reasons and value changes (AD-10); at L2 also send it as an advisory. */
            in item selected : Decision[0..1];
        }
        action def ReportNoAlternative {
            doc /* "No adaptation available", affected objective and value (AD-03, P-7). */
        }
        action def ReportAndLog {
            doc /* Publish the situation update and decision record to the console, logs and (L2+) GCS; every output stamped with the level (AU-07, P-5). */
        }
        action def EnterFaultOnInconsistency {
            doc /* Inconsistent self-model: raise InternalFault (S9). */
        }

        action def AutonomicCycle {
            doc /* One reasoning period of the metacontroller. */
            in attribute currentLevel : AuthorityLevel;
            in attribute currentMode : AdaptationModeKind;
            in attribute ceiling : AuthorityLevel;
            in attribute verifierMethod : VerificationMethodKind;
            in attribute verifierBudgetS : Real;

            first start;
            then action monitor : Monitor;
            then action analyse : Analyse;
            then decide;
                if analyse.consistent then anticipate;
                else fault;

            action anticipate : Anticipate;
            then action search : SearchAlternatives;
            then decide;
                if search.found then select;
                if not search.found and currentMode == AdaptationModeKind::DYNAMIC then assemble;
                else noAlternative;

            action assemble : AssembleDynamic;
            then decide;
                if assemble.found then checkHard;
                else noAlternative;

            action checkHard : CheckHardConstraints {
                in candidates = assemble.candidates;
                in currentLevel = AutonomicCycle::currentLevel;
                in ceiling = AutonomicCycle::ceiling;
            }
            then decide;
                if checkHard.anyPassed then verifyConfig;
                else noAlternative;

            action verifyConfig : VerifyConfiguration {
                in candidates = checkHard.passed;
                in method = AutonomicCycle::verifierMethod;
                in timeBudgetS = AutonomicCycle::verifierBudgetS;
            }
            then decide;
                if verifyConfig.anyKept then select;
                else noAlternative;

            action noAlternative : ReportNoAlternative;
            then report;

            action select : SelectByValue { in candidates = search.candidates; }
            then action classify : ClassifyByLevel {
                in selected = select.selected;
                in currentLevel = AutonomicCycle::currentLevel;
                in currentMode = AutonomicCycle::currentMode;
            }
            then decide;
                if classify.admissible and currentLevel == AuthorityLevel::L4 then confirm;
                if classify.admissible and currentLevel != AuthorityLevel::L4 then execute;
                else wouldHave;

            action confirm : AwaitConfirmation { in selected = select.selected; }
            then decide;
                if confirm.approved then execute;
                else wouldHave;

            action execute : GuardedEffect { in currentLevel = AutonomicCycle::currentLevel; }
            then report;

            action wouldHave : RecordWouldHave { in selected = select.selected; }
            then report;

            action report : ReportAndLog;
            then done;

            action fault : EnterFaultOnInconsistency;
            then done;
        }
    }

    /* ======================================================================================== */
    package Enforcement {
        doc /* The guard run by every effect point immediately before it acts (OpsCon 5.3.1, Figure 6). */

        action def CheckHeartbeat {
            doc /* Is the last authority state fresh (heartbeat within its period)? If not, act as at L1 (AU-08). */
            out attribute fresh : Boolean;
        }
        action def Act {
            doc /* Produce the effect: log record, console message, advisory, lifecycle request, load switch or command-path request, stamped with the level. */
        }
        action def Refuse {
            doc /* Refuse the action and drop the message. */
        }
        action def LogViolation {
            doc /* Log the enforcement violation with the offending action and the level in force. */
        }
        action def RequestLowerToL1 {
            doc /* Send an automatic LowerRequest(L1) to the authority manager (S13 variation). */
        }

        action def GuardedEffect {
            doc /* Permits(currentLevel, requiredLevel) and the label check (AU-14) at the point of effect, with a fresh heartbeat. */
            in attribute currentLevel : AuthorityLevel;
            in attribute requiredLevel : AuthorityLevel;
            in attribute labelAdmissible : Boolean;

            first start;
            then action heartbeat : CheckHeartbeat;
            then decide;
                if heartbeat.fresh and Permits(currentLevel, requiredLevel) and labelAdmissible then act;
                if not heartbeat.fresh and Permits(AuthorityLevel::L1, requiredLevel) and labelAdmissible then act;
                else refuse;

            action act : Act;
            then done;

            action refuse : Refuse;
            then action logViolation : LogViolation;
            then action lowerToL1 : RequestLowerToL1;
            then done;
        }

        action def DeactivateInterfaces {
            doc /* Lowering: deactivate the effector interfaces above the new level BEFORE announcing it; cancel pending L4 confirmations (AU-10). */
            in attribute newLevel : AuthorityLevel;
        }
        action def ActivateInterfaces {
            doc /* Raising: activate the effector interfaces up to the new level, THEN announce it (AU-09). */
            in attribute newLevel : AuthorityLevel;
        }
        action def AnnounceLevel {
            doc /* Publish the new authority state on the bus, to the console banner and to the GCS; log the change (P-10). */
            in attribute newLevel : AuthorityLevel;
        }
        action def DeactivateAllEffectors { doc /* Fault: stop adaptations, fall to STATIC, leave the configuration in use and report its label, deactivate effector interfaces, raise the status flag (P-4). */ }
    }

    /* ======================================================================================== */
    package AuthorityMachine {
        doc
        /*
         * Authority-level state machine of the authority manager (OpsCon Figure 5). Raises go
         * through `raising' (activate, then announce); lowers through `lowering' (deactivate,
         * then announce). Console loss, stale heartbeats and enforcement violations are
         * converted by the authority manager into automatic LowerRequests.
         */
        private import Signals::*;
        private import AuthorityCalcs::*;
        private import Enforcement::*;

        state def AuthorityLevelMachine {
            attribute ceiling : AuthorityLevel;
            attribute consoleLossLevel : AuthorityLevel;
            attribute requestedLevel : AuthorityLevel;

            entry; then off;

            state off { doc /* A3Sys not running. No effects. */ }
            state initializing { doc /* Configuration integrity check; ceiling loaded; effect interfaces inactive. */ }
            state replay { doc /* L0: replay of recorded logs; no live inputs; effects limited to the replay log. */ }
            state fault {
                doc /* Fault: no adaptations, effectors deactivated, banner shows Fault. Left only by restart. */
                entry action deactivateAll : DeactivateAllEffectors;
            }

            state live {
                doc /* Live levels L1..L5; always <= ceiling. Entry at L1. */
                entry; then l1;

                state l1 { doc /* Monitoring: assess, anticipate, log would-have decisions. */ entry action announce : AnnounceLevel { in newLevel = AuthorityLevel::L1; } }
                state l2 { doc /* Advisory: L1 + advisories to console, C2O (GCS) and T5.4. */ entry action announce : AnnounceLevel { in newLevel = AuthorityLevel::L2; } }
                state l3 { doc /* Shadow: L2 + reconfiguration of the shadow stack (no control authority). */ entry action announce : AnnounceLevel { in newLevel = AuthorityLevel::L3; } }
                state l4 { doc /* Supervised: L3 + active-stack and hardware reconfiguration, confirmed or pre-approved. */ entry action announce : AnnounceLevel { in newLevel = AuthorityLevel::L4; } }
                state l5 { doc /* Autonomous: L4 automatically, + objective and mission changes through the FMS command path. */ entry action announce : AnnounceLevel { in newLevel = AuthorityLevel::L5; } }

                state raising { entry action activate : ActivateInterfaces { in newLevel = requestedLevel; } }
                state lowering { entry action deactivate : DeactivateInterfaces { in newLevel = requestedLevel; } }

                /* Raise: by a human at the console only, confirmed, within the ceiling. */
                transition l1_raise first l1 accept rq : RaiseRequest
                    if RaiseAdmissible(AuthorityLevel::L1, rq.target, ceiling, rq.source, rq.confirmed)
                    do assign requestedLevel := rq.target then raising;
                transition l2_raise first l2 accept rq : RaiseRequest
                    if RaiseAdmissible(AuthorityLevel::L2, rq.target, ceiling, rq.source, rq.confirmed)
                    do assign requestedLevel := rq.target then raising;
                transition l3_raise first l3 accept rq : RaiseRequest
                    if RaiseAdmissible(AuthorityLevel::L3, rq.target, ceiling, rq.source, rq.confirmed)
                    do assign requestedLevel := rq.target then raising;
                transition l4_raise first l4 accept rq : RaiseRequest
                    if RaiseAdmissible(AuthorityLevel::L4, rq.target, ceiling, rq.source, rq.confirmed)
                    do assign requestedLevel := rq.target then raising;

                transition raising_l2 first raising if requestedLevel == AuthorityLevel::L2 then l2;
                transition raising_l3 first raising if requestedLevel == AuthorityLevel::L3 then l3;
                transition raising_l4 first raising if requestedLevel == AuthorityLevel::L4 then l4;
                transition raising_l5 first raising if requestedLevel == AuthorityLevel::L5 then l5;

                /* Lower: by anyone, in one action. */
                transition l2_lower first l2 accept rq : LowerRequest
                    if LowerAdmissible(AuthorityLevel::L2, rq.target)
                    do assign requestedLevel := rq.target then lowering;
                transition l3_lower first l3 accept rq : LowerRequest
                    if LowerAdmissible(AuthorityLevel::L3, rq.target)
                    do assign requestedLevel := rq.target then lowering;
                transition l4_lower first l4 accept rq : LowerRequest
                    if LowerAdmissible(AuthorityLevel::L4, rq.target)
                    do assign requestedLevel := rq.target then lowering;
                transition l5_lower first l5 accept rq : LowerRequest
                    if LowerAdmissible(AuthorityLevel::L5, rq.target)
                    do assign requestedLevel := rq.target then lowering;

                transition lowering_l1 first lowering if requestedLevel == AuthorityLevel::L1 then l1;
                transition lowering_l2 first lowering if requestedLevel == AuthorityLevel::L2 then l2;
                transition lowering_l3 first lowering if requestedLevel == AuthorityLevel::L3 then l3;
                transition lowering_l4 first lowering if requestedLevel == AuthorityLevel::L4 then l4;
            }

            transition off_initializing first off accept StartRequest then initializing;
            transition initializing_live first initializing accept ConfigurationValid then live;
            transition initializing_off first initializing accept ConfigurationInvalid then off;
            transition initializing_replay first initializing accept ReplayRequest then replay;
            transition replay_off first replay accept ReplayFinished then off;
            transition live_fault first live accept InternalFault then fault;
            transition live_off first live accept ShutdownRequest then off;
            transition fault_off first fault accept ShutdownRequest then off;
        }
    }

    /* ======================================================================================== */
    package ModeMachine {
        doc /* Adaptation-mode state machine of the authority manager (P-11, AU-13). */
        private import Signals::*;

        state def AdaptationModeMachine {
            attribute maxMode : AdaptationModeKind;
            entry; then static;
            state static { doc /* STATIC: only VERIFIED configurations. Initial mode, and the mode after any fault. */ }
            state dynamic { doc /* DYNAMIC: also NOT-VERIFIED configurations within the hard constraints and Table 10. */ }
            transition static_dynamic first static accept rq : DynamicModeRequest
                if rq.source == LevelChangeSourceKind::CONSOLE and rq.confirmed and maxMode == AdaptationModeKind::DYNAMIC
                then dynamic;
            transition dynamic_static first dynamic accept StaticModeRequest then static;
            transition dynamic_static_fault first dynamic accept InternalFault then static;
        }
    }

    /* ======================================================================================== */
    package Lifecycle {
        doc /* Lifecycle of the A3Sys core (ROS 2 lifecycle nodes). */
        private import Signals::*;
        private import SelfModelOperations::*;
        private import AutonomicLoop::AutonomicCycle;
        private import Enforcement::DeactivateAllEffectors;

        state def A3SysLifecycle {
            entry; then unconfigured;

            state unconfigured { doc /* Nodes created; nothing loaded. */ }
            state configuring {
                doc /* Integrity check of the deployment configuration, load the application model, check consistency and components present (SA-03). */
                entry action checkConfig : CheckConfigurationIntegrity;
            }
            state running {
                doc /* Reasoning period loop. */
                entry; then waiting;
                state waiting;
                state cycling { do action cycle : AutonomicCycle; }
                transition waiting_cycling first waiting accept ReasoningTick then cycling;
                transition cycling_waiting first cycling then waiting;
            }
            state failSilent {
                doc /* P-4: no adaptations, STATIC mode, configuration in use kept and its label reported, effectors deactivated, status flag raised. Craft unaffected (S9). */
                entry action deactivate : DeactivateAllEffectors;
            }
            state shuttingDown { entry action save : SaveSnapshot; }

            transition unconfigured_configuring first unconfigured accept StartRequest then configuring;
            transition configuring_running first configuring accept ConfigurationValid then running;
            transition configuring_unconfigured first configuring accept ConfigurationInvalid then unconfigured;
            transition configuring_failSilent first configuring accept ModelInconsistent then failSilent;
            transition running_failSilent first running accept InternalFault then failSilent;
            transition running_shuttingDown first running accept ShutdownRequest then shuttingDown;
            transition failSilent_shuttingDown first failSilent accept ShutdownRequest then shuttingDown;
            transition shuttingDown_done first shuttingDown then done;
        }
    }

    /* ======================================================================================== */
    package StatusMachines {
        doc /* Status machines of the self-model individuals (inferred by the reasoner). */
        private import Signals::*;

        state def ComponentStatusMachine {
            entry; then unavailable;
            state available;
            state unavailable;
            transition unavailable_available first unavailable accept ComponentAvailable then available;
            transition available_unavailable first available accept ComponentLost then unavailable;
        }

        state def FunctionStatusMachine {
            doc /* NOMINAL / DEGRADED / UNAVAILABLE of a function (capability). */
            entry; then nominal;
            state nominal;
            state degraded;
            state unavailable;
            transition nominal_degraded first nominal accept RequirementViolated then degraded;
            transition degraded_nominal first degraded accept RequirementRestored then nominal;
            transition degraded_nominal_alt first degraded accept AlternativeApplied then nominal;
            transition nominal_unavailable first nominal accept ComponentLost then unavailable;
            transition degraded_unavailable first degraded accept ComponentLost then unavailable;
            transition unavailable_nominal first unavailable accept AlternativeApplied then nominal;
        }

        state def ObjectiveStatusMachine {
            doc /* Objective status, including AT_RISK and PREDICTED_UNACHIEVABLE from anticipation. */
            entry; then inactive;
            state inactive;
            state inProgress;
            state atRisk;
            state predictedUnachievable;
            state completed;
            state failed;
            transition inactive_inProgress first inactive accept GoalActivated then inProgress;
            transition inProgress_atRisk first inProgress accept GoalThreatened then atRisk;
            transition atRisk_inProgress first atRisk accept GoalRecovered then inProgress;
            transition inProgress_predicted first inProgress accept GoalPredictedUnachievable then predictedUnachievable;
            transition atRisk_predicted first atRisk accept GoalPredictedUnachievable then predictedUnachievable;
            transition predicted_inProgress first predictedUnachievable accept GoalRecovered then inProgress;
            transition predicted_failed first predictedUnachievable accept GoalAborted then failed;
            transition inProgress_completed first inProgress accept GoalAchieved then completed;
            transition inProgress_failed first inProgress accept GoalAborted then failed;
            transition atRisk_failed first atRisk accept GoalAborted then failed;
        }

        state def SystemStatusMachine {
            entry; then offline;
            state offline;
            state online;
            state degraded;
            transition offline_online first offline accept SystemStarted then online;
            transition online_degraded first online accept DegradationDetected then degraded;
            transition degraded_online first degraded accept AllNominal then online;
            transition online_offline first online accept SystemStopped then offline;
            transition degraded_offline first degraded accept SystemStopped then offline;
        }
    }

    /* ======================================================================================== */
    package Services {
        doc /* Services and procedures of A3Sys beyond the autonomic cycle. */
        private import SelfModelOperations::*;

        action def ProduceReadinessReport {
            doc /* S1: components present, achievable capabilities and goals, mission feasibility, energy margin, ceiling (SA-10). */
            out item report : ReadinessReport;
        }
        action def ValidateTrajectory {
            doc /* S15 / T7.1 c: check capabilities needed, sea state along the route and energy reserve; answer valid or not with the binding constraint (AN-09). Informative, from L1. */
            in item request : TrajectoryValidationRequest;
            out item result : TrajectoryValidationResult;
        }
        action def EstimatePowerDemand {
            doc /* S16 / T7.3.2: power and energy of take-off, landing, sudden avoidance, strong winds; on line for the anticipator, off line for T4.1/T4.2 (AN-08). */
            in attribute phase : String;
            out attribute power : Real;
            out attribute energy : Real;
        }
        action def ReplayLog {
            doc /* S10: L0 replay with the same release and self-model, including the A-1 monitoring-mode logs through the adapters; reproduces assessments and decisions (PF-05, VV-10). */
            in item log : LogFile;
            out item records : LogRecord[0..*];
        }
        action def AnticipateFailsafe {
            doc /* S8, S12: from the failsafe parameters in the self-model, estimate the time left before an FCS failsafe fires and what it will do (AN-10). */
            in attribute failsafeName : String;
            out attribute timeToFailsafeS : Real;
        }
        action def InjectFault {
            doc /* Fault injector (A3Sys-M, A3Sys-S): inject a fault and log it as ground truth (C-23, P-5). Never available on A-1 (CO-12). */
            in item fault : FaultInjection;
            out item record : InjectedFaultRecord;
        }
        action def RunReadiness {
            first start;
            then action check : CheckConfigurationIntegrity;
            then action present : CheckComponentsPresent;
            then action reason : Reason;
            then action report : ProduceReadinessReport;
            then done;
        }
    }

    /* Re-exports used by A3SysArchitecture */
    alias AutonomicCycle for AutonomicLoop::AutonomicCycle;
    alias GuardedEffect for Enforcement::GuardedEffect;
    alias AuthorityLevelMachine for AuthorityMachine::AuthorityLevelMachine;
    alias AdaptationModeMachine for ModeMachine::AdaptationModeMachine;
    alias A3SysLifecycle for Lifecycle::A3SysLifecycle;
}
