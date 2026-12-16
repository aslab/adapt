/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysVerification.sysml - package A3SysVerification
 * Baseline: A3Sys OpsCon v3.0, sections 5.4, 7 and Appendix D (VV-01..VV-12)
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysVerification {
    doc
    /*
     * Verification of A3Sys (model v3.0), organised by deployment (OpsCon 5.4): A3Sys-M carries
     * the bulk of the functional, enforcement, mode and fault-injection verification in CI;
     * A3Sys-S verifies closed-loop behaviour with fault injection (S8, S12, S17 in detail); the
     * L0 replay of A-1 logs gives the full-scale evidence. A3Sys-C on HIL/ironbird and on A-1
     * is verified only if a deployment is requested (CO-04). Release audits verify the package.
     */

    private import VerificationCases::*;
    private import A3SysRequirements::*;
    private import A3SysArchitecture::Deployments::*;
    private import A3SysArchitecture::Release::A3SysPackage;

    /* ======================================================================================== */
    /* A3Sys-M (laptop, mockups, continuous integration)                                        */
    /* ======================================================================================== */

    verification def MockupScenarioRegression {
        doc /* VV-01: every scenario S1-S19 at every applicable level, headless in CI, from fixed seeds. */
        subject laptop : A3SysMLaptop;
        objective {
            verify VerificationRequirements::'VV-01';
            verify DeploymentRequirements::'DP-03';
            verify DeploymentRequirements::'DP-04';
            verify AuthorityRequirements::'AU-01';
            verify AuthorityRequirements::'AU-04';
            verify SelfAwarenessRequirements::'SA-01';
            verify SelfAwarenessRequirements::'SA-03';
            verify SelfAwarenessRequirements::'SA-04';
            verify SelfAwarenessRequirements::'SA-05';
            verify SelfAwarenessRequirements::'SA-06';
            verify SelfAwarenessRequirements::'SA-07';
            verify SelfAwarenessRequirements::'SA-08';
            verify SelfAwarenessRequirements::'SA-09';
            verify SelfAwarenessRequirements::'SA-10';
            verify SelfAwarenessRequirements::'SA-11';
            verify SelfAwarenessRequirements::'SA-12';
            verify AnticipationRequirements::'AN-01';
            verify AnticipationRequirements::'AN-02';
            verify AnticipationRequirements::'AN-03';
            verify AnticipationRequirements::'AN-04';
            verify AnticipationRequirements::'AN-05';
            verify AnticipationRequirements::'AN-06';
            verify AnticipationRequirements::'AN-07';
            verify AnticipationRequirements::'AN-09';
            verify AnticipationRequirements::'AN-10';
            verify AdaptationRequirements::'AD-01';
            verify AdaptationRequirements::'AD-02';
            verify AdaptationRequirements::'AD-03';
            verify AdaptationRequirements::'AD-04';
            verify AdaptationRequirements::'AD-05';
            verify AdaptationRequirements::'AD-06';
            verify AdaptationRequirements::'AD-07';
            verify AdaptationRequirements::'AD-08';
            verify AdaptationRequirements::'AD-09';
            verify AdaptationRequirements::'AD-10';
            verify AdaptationRequirements::'AD-11';
            verify AdaptationRequirements::'AD-12';
            verify Policies::'P-3';
            verify Policies::'P-5';
            verify Policies::'P-7';
        }
        first start;
        then action launchHeadless { doc /* Launch A3Sys-M headless with the mockup configuration. */ }
        then action runScenarioMatrix { doc /* For each scenario and applicable level: run from seed with scripted faults. */ }
        then action compareExpected { doc /* Compare statuses, decisions (executed / would-have), advisories and logs with expected outcomes. */ }
        then done;
        return verdict : VerdictKind;
    }

    verification def AuthorityEnforcementTest {
        doc /* VV-02: per effect point, no effect above the level; transitions; injected out-of-level actions (S13). */
        subject laptop : A3SysMLaptop;
        objective {
            verify VerificationRequirements::'VV-02';
            verify AuthorityRequirements::'AU-02';
            verify AuthorityRequirements::'AU-03';
            verify AuthorityRequirements::'AU-05';
            verify AuthorityRequirements::'AU-06';
            verify AuthorityRequirements::'AU-07';
            verify AuthorityRequirements::'AU-08';
            verify AuthorityRequirements::'AU-09';
            verify AuthorityRequirements::'AU-10';
            verify AuthorityRequirements::'AU-11';
            verify AuthorityRequirements::'AU-12';
            verify Policies::'P-1';
            verify Policies::'P-6';
            verify Policies::'P-8';
            verify Policies::'P-9';
            verify PerformanceRequirements::'PF-02';
        }
        first start;
        then action perEffectPoint { doc /* For each effect point and each level L0-L5: attempt its effect; expect it only when Permits(level, required). */ }
        then action levelTransitions { doc /* Raise within / above ceiling, raise from non-console source, lower from every source, console loss, stale heartbeat. */ }
        then action injectedViolation { doc /* Fault injector sends an L5 action at L4: refused, logged, level lowered to L1. */ }
        then action stampCheck { doc /* Every output carries the level in force; GCS bridge drops messages stamped above the level. */ }
        then action tamperedConfiguration { doc /* Altered configuration: A3Sys refuses to start. */ }
        then done;
        return verdict : VerdictKind;
    }

    verification def ConsoleTest {
        doc /* Console independent of GCS and T5.4; level conspicuous in every view; controls (S13, S14). */
        subject laptop : A3SysMLaptop;
        objective {
            verify ConsoleRequirements::'CN-01';
            verify ConsoleRequirements::'CN-02';
            verify ConsoleRequirements::'CN-03';
            verify ConsoleRequirements::'CN-04';
            verify ConsoleRequirements::'CN-05';
            verify ConsoleRequirements::'CN-06';
            verify ConsoleRequirements::'CN-07';
            verify ConsoleRequirements::'CN-08';
            verify Constraints::'CO-11';
            verify Policies::'P-10';
        }
        return verdict : VerdictKind;
    }

    verification def FaultHandlingTest {
        doc /* S9: reasoner exception, time-out and inconsistency lead to Fault, fail silent, craft unaffected. */
        subject laptop : A3SysMLaptop;
        objective {
            verify Policies::'P-4';
            verify Constraints::'CO-06';
        }
        return verdict : VerdictKind;
    }

    verification def DynamicModeTest {
        doc /* VV-11: STATIC/DYNAMIC transitions; label checks per level and deployment (Table 10); built-in and mock generator candidates; HardConstraintsSatisfied on dynamic assemblies, one violating assembly per constraint; mock verifier verdicts PASSED, FAILED, INCONCLUSIVE and time-out; no pre-approval of NOT-VERIFIED; fall to STATIC on fault (S17). */
        subject laptop : A3SysMLaptop;
        objective {
            verify VerificationRequirements::'VV-11';
            verify AdaptationRequirements::'AD-13';
            verify AuthorityRequirements::'AU-13';
            verify AuthorityRequirements::'AU-14';
            verify AdaptationRequirements::'AD-15';
            verify AdaptationRequirements::'AD-16';
            verify InterfaceRequirements::'IF-17';
            verify InterfaceRequirements::'IF-18';
            verify Policies::'P-11';
        }
        return verdict : VerdictKind;
    }

    verification def FailoverTest {
        doc /* VV-12: loss of the primary companion computer and node migration (S18). */
        subject laptop : A3SysMLaptop;
        objective {
            verify VerificationRequirements::'VV-12';
            verify AdaptationRequirements::'AD-14';
            verify DeploymentRequirements::'DP-10';
            verify InterfaceRequirements::'IF-16';
        }
        return verdict : VerdictKind;
    }

    verification def FaultInjectionTest {
        doc /* Fault injection on A3Sys-M: external, environmental and internal faults from the console and from scenario files; ground truth logged; detection metrics measured; the A-1 configuration refuses fault injection (CO-12). */
        subject laptop : A3SysMLaptop;
        objective {
            verify DeploymentRequirements::'DP-08';
            verify InterfaceRequirements::'IF-14';
            verify PerformanceRequirements::'PF-06';
            verify Constraints::'CO-12';
        }
        return verdict : VerdictKind;
    }

    verification def A1LogReplayTest {
        doc /* VV-10: L0 replay of the A-1 monitoring-mode logs through the adapters; comparison with crew and FCS actions (S10, AS-04). */
        subject laptop : A3SysMLaptop;
        objective {
            verify VerificationRequirements::'VV-10';
            verify DeploymentRequirements::'DP-09';
            verify InterfaceRequirements::'IF-15';
        }
        return verdict : VerdictKind;
    }

    verification def ReplayTest {
        doc /* VV-06: L0 replay of recorded runs reproduces the decisions (S10). */
        subject laptop : A3SysMLaptop;
        objective {
            verify VerificationRequirements::'VV-06';
            verify PerformanceRequirements::'PF-05';
        }
        return verdict : VerdictKind;
    }

    verification def OfflineLaptopCheck {
        doc /* VV-07: A3Sys-M installs and runs on a commodity Linux laptop with networking disabled (S14). */
        subject laptop : A3SysMLaptop;
        objective {
            verify VerificationRequirements::'VV-07';
            verify Constraints::'CO-10';
        }
        return verdict : VerdictKind;
    }

    verification def PowerDemandStudy {
        doc /* S16: power-demand estimates for take-off, landing, sudden avoidance and strong winds, delivered to T4.1/T4.2. */
        subject laptop : A3SysMLaptop;
        objective { verify AnticipationRequirements::'AN-08'; }
        return verdict : VerdictKind;
    }

    /* ======================================================================================== */
    /* A3Sys-S (SIL)                                                                            */
    /* ======================================================================================== */

    verification def SilScenarioTest {
        doc /* VV-03: closed-loop scenarios on the A3Sys SIL simulator (ArduPlane SITL) at L1-L5 with fault injection; S8, S12 and S17 in detail; results for D7.2. */
        subject bench : A3SysSilBench;
        objective {
            verify VerificationRequirements::'VV-03';
            verify DeploymentRequirements::'DP-01';
            verify DeploymentRequirements::'DP-05';
            verify DeploymentRequirements::'DP-07';
            verify InterfaceRequirements::'IF-01';
            verify InterfaceRequirements::'IF-02';
            verify InterfaceRequirements::'IF-03';
            verify InterfaceRequirements::'IF-04';
            verify InterfaceRequirements::'IF-05';
            verify InterfaceRequirements::'IF-06';
            verify InterfaceRequirements::'IF-07';
            verify InterfaceRequirements::'IF-08';
            verify InterfaceRequirements::'IF-09';
            verify InterfaceRequirements::'IF-11';
            verify DeploymentRequirements::'DP-08';
            verify DeploymentRequirements::'DP-09';
            verify DeploymentRequirements::'DP-10';
        }
        first start;
        then action launchSil { doc /* Launch the A3Sys SIL simulator (ArduPlane SITL with Gazebo or JSBSim), FMS with active and shadow stacks or their mockups, GCS and console. */ }
        then action runMission { doc /* Fly the scenario mission; inject the scenario faults (nodes, topics, simulator settings, SITL parameters), logged as ground truth. */ }
        then action observe { doc /* Record A3Sys logs, self-model snapshots, stack and FCS behaviour. */ }
        then action evaluate { doc /* Compare with expected outcome and with the A3Sys-M run of the same scenario. */ }
        then done;
        return verdict : VerdictKind;
    }

    verification def SilHybridScenarioTest {
        doc
        /*
         * VV-03 on the hybrid form of A3Sys-S (A3SysSilHybridBench; D7.2 Appendix B): ArduPlane
         * SITL and the JSBSim WIG model with the A3Sys-M mockups, without ROS 2. Run matrix (one run
         * per line, fresh SITL each): S8 at L1 and L5 (GCS link lost by range; ArduPlane GCS
         * failsafe); S12 at L1 and L5 (battery drain; ArduPlane battery failsafe through the
         * battery coupling); S17 at L1, L3, L4 and L5 (altimeter and LiDAR lost); S17f at L5 (and
         * FMS air data lost: height from the FCS internal sensors, health from SYS_STATUS); S17b
         * at L5 (and a SITL barometer disabled: no alternative). Each run is checked against the
         * outcome of its level and the S11 invariants; detection latency, false alarms and missed
         * faults are measured against the ground truth (PF-06). Run of 14 December 2026: 10 runs,
         * all pass, no false alarms, no missed faults.
         */
        subject bench : A3SysSilHybridBench;
        objective {
            verify VerificationRequirements::'VV-03';
            verify DeploymentRequirements::'DP-05';
            verify DeploymentRequirements::'DP-08';
            verify InterfaceRequirements::'IF-14';
            verify PerformanceRequirements::'PF-06';
        }
        first start;
        then action startSitl { doc /* Fresh ArduPlane SITL on JSBSim, parameters wiped; wait for the GNSS fix. */ }
        then action setFailsafeParameters { doc /* FS_GCS_ENABL, FS_LONG_TIMEOUT, FS_LONG_ACTN, BATT_LOW_MAH, BATT_FS_LOW_ACT from the failsafes of the application model. */ }
        then action raiseLevel { doc /* Raise to the level of the run from the console source, before take-off; pre-approve the S17 adaptations at L4. */ }
        then action flyMission { doc /* Arm in AUTO, take off from the water, fly the circuit in ground effect; inject the scenario faults 40 s after CRUISE, logged as ground truth. */ }
        then action checkRun { doc /* Expected outcome at the level, S11 invariants, FCS failsafes and their times, decisions and their times, height design in use. */ }
        then done;
        return verdict : VerdictKind;
    }

    /* ======================================================================================== */
    /* A3Sys-C on HIL / ironbird and on A-1                                                     */
    /* ======================================================================================== */

    verification def HilTimingLoadTest {
        doc /* VV-04: timing, load and interfaces on the real FMS, FCS and AiG (T8.3); only if a deployment of A3Sys-C is requested. */
        subject bench : HilIronbirdBench;
        objective {
            verify VerificationRequirements::'VV-04';
            verify PerformanceRequirements::'PF-01';
            verify PerformanceRequirements::'PF-03';
            verify PerformanceRequirements::'PF-04';
            verify InterfaceRequirements::'IF-10';
            verify InterfaceRequirements::'IF-12';
            verify InterfaceRequirements::'IF-13';
        }
        return verdict : VerdictKind;
    }

    verification def A1MonitoringRun {
        doc /* VV-05: A3Sys-C runs on A-1 at the authorised ceiling (default L2, STATIC); debrief comparison (T8.4); only if A3Sys-C is deployed. */
        subject operation : A1Operation;
        objective {
            verify VerificationRequirements::'VV-05';
            verify DeploymentRequirements::'DP-06';
            verify Constraints::'CO-01';
            verify Constraints::'CO-03';
            verify Constraints::'CO-05';
            verify Policies::'P-2';
        }
        return verdict : VerdictKind;
    }

    /* ======================================================================================== */
    /* Release audits                                                                           */
    /* ======================================================================================== */

    verification def LicenceAudit {
        doc /* VV-08: every dependency of the release is open source; new code in Python unless another requirement applies. */
        subject pkg : A3SysPackage;
        objective {
            verify VerificationRequirements::'VV-08';
            verify Constraints::'CO-02';
            verify Constraints::'CO-07';
            verify Constraints::'CO-08';
            verify Constraints::'CO-09';
            verify DeploymentRequirements::'DP-02';
        }
        return verdict : VerdictKind;
    }

    verification def GrantCoverageReview {
        doc /* VV-09: every GA provision traced to verified requirements before D7.2 (OpsCon Appendix D). */
        subject pkg : A3SysPackage;
        objective {
            verify VerificationRequirements::'VV-09';
            verify Constraints::'CO-04';
            verify GrantAgreement::'GA-01';
            verify GrantAgreement::'GA-02';
            verify GrantAgreement::'GA-03';
            verify GrantAgreement::'GA-04';
            verify GrantAgreement::'GA-05';
            verify GrantAgreement::'GA-06';
            verify GrantAgreement::'GA-07';
            verify GrantAgreement::'GA-08';
            verify GrantAgreement::'GA-09';
            verify GrantAgreement::'GA-10';
            verify GrantAgreement::'GA-11';
            verify GrantAgreement::'GA-12';
            verify GrantAgreement::'GA-13';
            verify GrantAgreement::'GA-14';
            verify GrantAgreement::'GA-15';
            verify GrantAgreement::'GA-16';
            verify GrantAgreement::'GA-17';
            verify GrantAgreement::'GA-18';
            verify GrantAgreement::'GA-19';
            verify GrantAgreement::'GA-20';
            verify GrantAgreement::'GA-21';
        }
        return verdict : VerdictKind;
    }

    /* ======================================================================================== */
    /* Campaigns                                                                                */
    /* ======================================================================================== */

    part mockupCampaign {
        doc /* A3Sys-M campaign: runs in CI on every change. */
        verification regression : MockupScenarioRegression { subject laptop = a3sysM; }
        verification enforcement : AuthorityEnforcementTest { subject laptop = a3sysM; }
        verification console : ConsoleTest { subject laptop = a3sysM; }
        verification faultHandling : FaultHandlingTest { subject laptop = a3sysM; }
        verification replay : ReplayTest { subject laptop = a3sysM; }
        verification offline : OfflineLaptopCheck { subject laptop = a3sysM; }
        verification powerDemand : PowerDemandStudy { subject laptop = a3sysM; }
        verification dynamicMode : DynamicModeTest { subject laptop = a3sysM; }
        verification failover : FailoverTest { subject laptop = a3sysM; }
        verification faultInjection : FaultInjectionTest { subject laptop = a3sysM; }
        verification a1LogReplay : A1LogReplayTest { subject laptop = a3sysM; }
    }

    part silCampaign {
        doc /* A3Sys-S campaign (D7.2 results). */
        verification scenarios : SilScenarioTest { subject bench = a3sysS; }
        verification hybridScenarios : SilHybridScenarioTest { subject bench = a3sysSHybrid; }
    }

    part hilCampaign {
        doc /* A3Sys-C on HIL / ironbird (T8.3); only if a deployment of A3Sys-C is requested. */
        verification timingLoad : HilTimingLoadTest { subject bench = a3sysCHil; }
    }

    part a1Campaign {
        doc /* A3Sys-C on A-1 (T8.4); only if A3Sys-C is deployed. */
        verification monitoringRun : A1MonitoringRun { subject operation = a3sysC; }
    }

    part releaseAudit {
        doc /* Per release (DP-02). */
        part pkg : A3SysPackage;
        verification licence : LicenceAudit { subject :>> pkg = releaseAudit.pkg; }
        verification grantCoverage : GrantCoverageReview { subject :>> pkg = releaseAudit.pkg; }
    }
}
