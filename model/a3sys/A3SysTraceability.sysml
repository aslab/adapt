/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysTraceability.sysml - package A3SysTraceability
 * Baseline: A3Sys OpsCon v3.0, Table 11 (cross-reference) and Appendix D (GA coverage)
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysTraceability {
    doc
    /*
     * Satisfaction of the A3Sys requirements by elements of the deployments. The core is the
     * same in every deployment (DP-01): functional requirements are satisfied by elements of
     * the A3Sys-C core on A-1 (a3sysC.craft.fms.a3sys) and, for the console, mockups and
     * offline operation, by A3Sys-M. A3Sys-C is the deployment configuration kept available for
     * A-1 (not deployed within the project, CO-04); its core is the same as in A3Sys-M and
     * A3Sys-S. Fault injection, the secondary host and dynamic-mode testing are satisfied by
     * A3Sys-M and A3Sys-S. Derivations GA -> SN -> system requirements are in
     * A3SysRequirements::Derivations; verifications in A3SysVerification.
     */

    private import A3SysRequirements::*;
    private import A3SysArchitecture::Deployments::*;
    private import A3SysVerification::*;

    /* Stakeholder needs ------------------------------------------------------------------- */
    satisfy StakeholderNeeds::'SN-01' by a3sysC.craft.fms.a3sys.selfModelManager;
    satisfy StakeholderNeeds::'SN-02' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy StakeholderNeeds::'SN-03' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy StakeholderNeeds::'SN-04' by a3sysC.craft.fms.a3sys.selfModelManager;
    satisfy StakeholderNeeds::'SN-05' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy StakeholderNeeds::'SN-06' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy StakeholderNeeds::'SN-07' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy StakeholderNeeds::'SN-08' by a3sysC.craft;
    satisfy StakeholderNeeds::'SN-09' by a3sysC.craft.fms.a3sys;
    satisfy StakeholderNeeds::'SN-10' by a3sysC.craft.fms.a3sys.logger;
    satisfy StakeholderNeeds::'SN-11' by a3sysC.craft.fms.a3sys.replayer;
    satisfy StakeholderNeeds::'SN-12' by a3sysC.craft.fms;
    satisfy StakeholderNeeds::'SN-13' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-14' by a3sysC.ground.consoleComputer.console.controlPanel;
    satisfy StakeholderNeeds::'SN-15' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-16' by a3sysC.craft.fms.a3sys;
    satisfy StakeholderNeeds::'SN-17' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy StakeholderNeeds::'SN-18' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-19' by a3sysM;
    satisfy StakeholderNeeds::'SN-20' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-21' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-22' by a3sysC.ground.consoleComputer.console;
    satisfy StakeholderNeeds::'SN-23' by a3sysC.craft.fms.a3sys;
    satisfy StakeholderNeeds::'SN-24' by a3sysC.craft.fms.a3sys.anticipator.trajectoryValidator;
    satisfy StakeholderNeeds::'SN-25' by a3sysC.craft.fms.a3sys.anticipator.powerDemand;
    satisfy StakeholderNeeds::'SN-26' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy StakeholderNeeds::'SN-27' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy StakeholderNeeds::'SN-28' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy StakeholderNeeds::'SN-28' by a3sysC.craft.fms.a3sys.selfModelManager;
    satisfy StakeholderNeeds::'SN-29' by a3sysM.mockups.faultInjector;
    satisfy StakeholderNeeds::'SN-29' by a3sysS.faultInjector;
    satisfy StakeholderNeeds::'SN-30' by a3sysS.fms;
    satisfy StakeholderNeeds::'SN-31' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy StakeholderNeeds::'SN-32' by a3sysM.core.replayer;

    /* Constraints and policies ------------------------------------------------------------ */
    satisfy Constraints::'CO-01' by a3sysC.craft.fms.a3sys;
    satisfy Constraints::'CO-02' by a3sysC.craft.fms.a3sys;
    satisfy Constraints::'CO-03' by a3sysC.craft.fcs;
    satisfy Constraints::'CO-06' by a3sysC.craft.fms.a3sys;
    satisfy Constraints::'CO-07' by releaseAudit.pkg;
    satisfy Constraints::'CO-08' by releaseAudit.pkg;
    satisfy Constraints::'CO-09' by releaseAudit.pkg;
    satisfy Constraints::'CO-10' by a3sysM;
    satisfy Constraints::'CO-11' by a3sysC.ground.consoleComputer.console;
    satisfy Constraints::'CO-12' by a3sysC.config;

    satisfy Policies::'P-1' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy Policies::'P-2' by a3sysC.craft.fms.a3sys;
    satisfy Policies::'P-3' by a3sysC.craft.fms.a3sys.selfModelManager;
    satisfy Policies::'P-4' by a3sysC.craft.fms.a3sys;
    satisfy Policies::'P-5' by a3sysC.craft.fms.a3sys.logger;
    satisfy Policies::'P-6' by a3sysC.config;
    satisfy Policies::'P-7' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy Policies::'P-8' by a3sysC.craft.fms.a3sys;
    satisfy Policies::'P-9' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy Policies::'P-10' by a3sysC.ground.consoleComputer.console.banner;
    satisfy Policies::'P-11' by a3sysC.craft.fms.a3sys.authorityManager;

    /* Self-awareness, anticipation, adaptation ------------------------------------------- */
    satisfy SelfAwarenessRequirements::'SA-01' by a3sysC.craft.fms.a3sys.selfModelManager;
    satisfy SelfAwarenessRequirements::'SA-02' by a3sysC.craft.fms.a3sys.selfModelManager;
    satisfy SelfAwarenessRequirements::'SA-03' by a3sysC.craft.fms.a3sys.selfModelManager;
    satisfy SelfAwarenessRequirements::'SA-04' by a3sysC.craft.fms.a3sys.diagnosticsObserver;
    satisfy SelfAwarenessRequirements::'SA-05' by a3sysC.craft.fms.a3sys.powerObserver;
    satisfy SelfAwarenessRequirements::'SA-06' by a3sysC.craft.fms.a3sys.fcsTelemetryObserver;
    satisfy SelfAwarenessRequirements::'SA-07' by a3sysC.craft.fms.a3sys.environmentObserver;
    satisfy SelfAwarenessRequirements::'SA-08' by a3sysC.craft.fms.a3sys.selfModelManager.reasoner;
    satisfy SelfAwarenessRequirements::'SA-09' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy SelfAwarenessRequirements::'SA-10' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy SelfAwarenessRequirements::'SA-11' by a3sysC.craft.fms.a3sys.selfModelManager;
    satisfy SelfAwarenessRequirements::'SA-12' by a3sysC.craft.fms.a3sys.hostObserver;

    satisfy AnticipationRequirements::'AN-01' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy AnticipationRequirements::'AN-02' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy AnticipationRequirements::'AN-03' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy AnticipationRequirements::'AN-04' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy AnticipationRequirements::'AN-05' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy AnticipationRequirements::'AN-06' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy AnticipationRequirements::'AN-07' by a3sysC.craft.fms.a3sys.anticipator;
    satisfy AnticipationRequirements::'AN-08' by a3sysC.craft.fms.a3sys.anticipator.powerDemand;
    satisfy AnticipationRequirements::'AN-09' by a3sysC.craft.fms.a3sys.anticipator.trajectoryValidator;
    satisfy AnticipationRequirements::'AN-10' by a3sysC.craft.fms.a3sys.anticipator;

    satisfy AdaptationRequirements::'AD-01' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy AdaptationRequirements::'AD-02' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy AdaptationRequirements::'AD-03' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy AdaptationRequirements::'AD-04' by a3sysC.craft.fms.a3sys.reconfigurationExecutor;
    satisfy AdaptationRequirements::'AD-05' by a3sysC.craft.fms.a3sys.reconfigurationExecutor;
    satisfy AdaptationRequirements::'AD-06' by a3sysC.craft.fms.a3sys.objectiveClient;
    satisfy AdaptationRequirements::'AD-07' by a3sysC.craft.fms.a3sys.objectiveClient;
    satisfy AdaptationRequirements::'AD-08' by a3sysC.craft.fms.a3sys.objectiveClient;
    satisfy AdaptationRequirements::'AD-09' by a3sysC.craft.fms.a3sys.hardwareReconfigurator;
    satisfy AdaptationRequirements::'AD-10' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy AdaptationRequirements::'AD-11' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy AdaptationRequirements::'AD-12' by a3sysC.craft.fms.a3sys.objectiveClient;
    satisfy AdaptationRequirements::'AD-13' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy AdaptationRequirements::'AD-14' by a3sysS.fms.a3sys.reconfigurationExecutor;
    satisfy AdaptationRequirements::'AD-15' by a3sysM.core.metacontroller;
    satisfy AdaptationRequirements::'AD-16' by a3sysC.craft.fms.a3sys.configurationGenerator;
    satisfy AdaptationRequirements::'AD-16' by a3sysM.mockups.configurationGenerator;
    satisfy AdaptationRequirements::'AD-15' by a3sysM.mockups.configurationVerifier;

    /* Authority --------------------------------------------------------------------------- */
    satisfy AuthorityRequirements::'AU-01' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy AuthorityRequirements::'AU-02' by a3sysC.config;
    satisfy AuthorityRequirements::'AU-03' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy AuthorityRequirements::'AU-04' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy AuthorityRequirements::'AU-05' by a3sysC.craft.fms.a3sys.objectiveClient;
    satisfy AuthorityRequirements::'AU-05' by a3sysC.craft.fms.a3sys.reconfigurationExecutor;
    satisfy AuthorityRequirements::'AU-05' by a3sysC.craft.fms.a3sys.hardwareReconfigurator;
    satisfy AuthorityRequirements::'AU-05' by a3sysC.craft.fms.a3sys.advisoryReporter;
    satisfy AuthorityRequirements::'AU-05' by a3sysC.craft.fms.a3sys.consoleGateway;
    satisfy AuthorityRequirements::'AU-05' by a3sysC.craft.fms.a3sys.gcsBridge;
    satisfy AuthorityRequirements::'AU-05' by a3sysC.craft.fms.a3sys.logger;
    satisfy AuthorityRequirements::'AU-06' by a3sysC.craft.fms.a3sys;
    satisfy AuthorityRequirements::'AU-07' by a3sysC.craft.fms.a3sys.gcsBridge;
    satisfy AuthorityRequirements::'AU-08' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy AuthorityRequirements::'AU-09' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy AuthorityRequirements::'AU-10' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy AuthorityRequirements::'AU-11' by a3sysC.ground.consoleComputer.console.controlPanel;
    satisfy AuthorityRequirements::'AU-12' by a3sysS.fms.shadowStack;
    satisfy AuthorityRequirements::'AU-13' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy AuthorityRequirements::'AU-14' by a3sysC.craft.fms.a3sys.reconfigurationExecutor;

    /* Console ----------------------------------------------------------------------------- */
    satisfy ConsoleRequirements::'CN-01' by a3sysC.ground.consoleComputer.console;
    satisfy ConsoleRequirements::'CN-02' by a3sysC.ground.consoleComputer.console.banner;
    satisfy ConsoleRequirements::'CN-03' by a3sysC.ground.consoleComputer.console.situationView;
    satisfy ConsoleRequirements::'CN-04' by a3sysC.ground.consoleComputer.console.decisionsView;
    satisfy ConsoleRequirements::'CN-05' by a3sysC.ground.consoleComputer.console.controlPanel;
    satisfy ConsoleRequirements::'CN-06' by a3sysC.ground.consoleComputer.console.subsystemsView;
    satisfy ConsoleRequirements::'CN-07' by a3sysC.ground.consoleComputer.console.configurationsView;
    satisfy ConsoleRequirements::'CN-08' by a3sysM.console.scenarioPanel;

    /* Deployments ------------------------------------------------------------------------- */
    satisfy DeploymentRequirements::'DP-01' by releaseAudit.pkg;
    satisfy DeploymentRequirements::'DP-02' by releaseAudit.pkg;
    satisfy DeploymentRequirements::'DP-03' by a3sysM.mockups;
    satisfy DeploymentRequirements::'DP-04' by a3sysM.mockups.scenarioRunner;
    satisfy DeploymentRequirements::'DP-05' by a3sysS;
    satisfy DeploymentRequirements::'DP-05' by a3sysSHybrid;
    satisfy DeploymentRequirements::'DP-06' by a3sysC;
    satisfy DeploymentRequirements::'DP-07' by a3sysS.fms.shadowStack;
    satisfy DeploymentRequirements::'DP-08' by a3sysS.faultInjector;
    satisfy DeploymentRequirements::'DP-08' by a3sysSHybrid.faultInjector;
    satisfy DeploymentRequirements::'DP-09' by releaseAudit.pkg;
    satisfy DeploymentRequirements::'DP-10' by a3sysS.fms.secondaryComputer;

    /* Interfaces -------------------------------------------------------------------------- */
    satisfy InterfaceRequirements::'IF-01' by a3sysC.craft.fms.a3sys.diagnosticsIn;
    satisfy InterfaceRequirements::'IF-02' by a3sysC.craft.fms.a3sys.powerIn;
    satisfy InterfaceRequirements::'IF-03' by a3sysC.craft.fms.a3sys.telemetryIn;
    satisfy InterfaceRequirements::'IF-04' by a3sysC.craft.fms.a3sys.environmentIn;
    satisfy InterfaceRequirements::'IF-05' by a3sysC.craft.fms.a3sys.missionIn;
    satisfy InterfaceRequirements::'IF-06' by a3sysC.craft.fms.a3sys.validation;
    satisfy InterfaceRequirements::'IF-07' by a3sysC.craft.fms.a3sys.activeLifecycleOut;
    satisfy InterfaceRequirements::'IF-07' by a3sysC.craft.fms.a3sys.shadowLifecycleOut;
    satisfy InterfaceRequirements::'IF-08' by a3sysC.craft.fms.a3sys.loadSwitchOut;
    satisfy InterfaceRequirements::'IF-09' by a3sysC.craft.fms.a3sys.commandPathOut;
    satisfy InterfaceRequirements::'IF-10' by a3sysC.consoleLink;
    satisfy InterfaceRequirements::'IF-11' by a3sysC.gcsSummaries;
    satisfy InterfaceRequirements::'IF-11' by a3sysC.t54Summaries;
    satisfy InterfaceRequirements::'IF-12' by a3sysC.craft.fms.a3sys.logOut;
    satisfy InterfaceRequirements::'IF-13' by releaseAudit.pkg;
    satisfy InterfaceRequirements::'IF-14' by a3sysS.faultInjector.faultsOut;
    satisfy InterfaceRequirements::'IF-15' by a3sysM.core.logFileIn;
    satisfy InterfaceRequirements::'IF-16' by a3sysC.craft.fms.a3sys.hostIn;
    satisfy InterfaceRequirements::'IF-17' by a3sysC.craft.fms.a3sys.verificationOut;
    satisfy InterfaceRequirements::'IF-18' by a3sysC.craft.fms.a3sys.generationOut;

    /* Performance ------------------------------------------------------------------------- */
    satisfy PerformanceRequirements::'PF-01' by a3sysC.craft.fms.a3sys.metacontroller;
    satisfy PerformanceRequirements::'PF-02' by a3sysC.craft.fms.a3sys.authorityManager;
    satisfy PerformanceRequirements::'PF-03' by a3sysC.craft.fms;
    satisfy PerformanceRequirements::'PF-04' by a3sysC.craft.fms;
    satisfy PerformanceRequirements::'PF-05' by a3sysC.craft.fms.a3sys.replayer;
    satisfy PerformanceRequirements::'PF-06' by a3sysS.faultInjector;

    /* Verification requirements are satisfied by the campaigns ---------------------------- */
    satisfy VerificationRequirements::'VV-01' by mockupCampaign;
    satisfy VerificationRequirements::'VV-02' by mockupCampaign;
    satisfy VerificationRequirements::'VV-03' by silCampaign;
    satisfy VerificationRequirements::'VV-04' by hilCampaign;
    satisfy VerificationRequirements::'VV-05' by a1Campaign;
    satisfy VerificationRequirements::'VV-06' by mockupCampaign;
    satisfy VerificationRequirements::'VV-07' by mockupCampaign;
    satisfy VerificationRequirements::'VV-08' by releaseAudit;
    satisfy VerificationRequirements::'VV-09' by releaseAudit;
    satisfy VerificationRequirements::'VV-10' by mockupCampaign;
    satisfy VerificationRequirements::'VV-11' by mockupCampaign;
    satisfy VerificationRequirements::'VV-12' by mockupCampaign;
}
