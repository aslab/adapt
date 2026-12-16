/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : SAS - Self-Adapting System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : SASTraceability.sysml - package SASTraceability
 * Baseline: A3Sys OpsCon v3.0, Table 11 (cross-reference) and Appendix D (GA coverage)
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package SASTraceability {
    doc
    /*
     * Satisfaction of the SAS requirements by elements of the deployments. The core is the
     * same in every deployment (DP-01): functional requirements are satisfied by elements of
     * the SAS-C core on A-1 (sasC.craft.fms.sas) and, for the console, mockups and
     * offline operation, by SAS-M. SAS-C is the deployment configuration kept available for
     * A-1 (not deployed within the project, CO-04); its core is the same as in SAS-M and
     * SAS-S. Fault injection, the secondary host and dynamic-mode testing are satisfied by
     * SAS-M and SAS-S. Derivations GA -> SN -> system requirements are in
     * SASRequirements::Derivations; verifications in SASVerification.
     */

    private import SASRequirements::*;
    private import SASArchitecture::Deployments::*;
    private import SASVerification::*;

    /* Stakeholder needs ------------------------------------------------------------------- */
    satisfy StakeholderNeeds::'SN-01' by sasC.craft.fms.sas.selfModelManager;
    satisfy StakeholderNeeds::'SN-02' by sasC.craft.fms.sas.metacontroller;
    satisfy StakeholderNeeds::'SN-03' by sasC.craft.fms.sas.metacontroller;
    satisfy StakeholderNeeds::'SN-04' by sasC.craft.fms.sas.selfModelManager;
    satisfy StakeholderNeeds::'SN-05' by sasC.craft.fms.sas.metacontroller;
    satisfy StakeholderNeeds::'SN-06' by sasC.craft.fms.sas.anticipator;
    satisfy StakeholderNeeds::'SN-07' by sasC.craft.fms.sas.authorityManager;
    satisfy StakeholderNeeds::'SN-08' by sasC.craft;
    satisfy StakeholderNeeds::'SN-09' by sasC.craft.fms.sas;
    satisfy StakeholderNeeds::'SN-10' by sasC.craft.fms.sas.logger;
    satisfy StakeholderNeeds::'SN-11' by sasC.craft.fms.sas.replayer;
    satisfy StakeholderNeeds::'SN-12' by sasC.craft.fms;
    satisfy StakeholderNeeds::'SN-13' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-14' by sasC.ground.consoleComputer.console.controlPanel;
    satisfy StakeholderNeeds::'SN-15' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-16' by sasC.craft.fms.sas;
    satisfy StakeholderNeeds::'SN-17' by sasC.craft.fms.sas.authorityManager;
    satisfy StakeholderNeeds::'SN-18' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-19' by sasM;
    satisfy StakeholderNeeds::'SN-20' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-21' by releaseAudit.pkg;
    satisfy StakeholderNeeds::'SN-22' by sasC.ground.consoleComputer.console;
    satisfy StakeholderNeeds::'SN-23' by sasC.craft.fms.sas;
    satisfy StakeholderNeeds::'SN-24' by sasC.craft.fms.sas.anticipator.trajectoryValidator;
    satisfy StakeholderNeeds::'SN-25' by sasC.craft.fms.sas.anticipator.powerDemand;
    satisfy StakeholderNeeds::'SN-26' by sasC.craft.fms.sas.anticipator;
    satisfy StakeholderNeeds::'SN-27' by sasC.craft.fms.sas.metacontroller;
    satisfy StakeholderNeeds::'SN-28' by sasC.craft.fms.sas.authorityManager;
    satisfy StakeholderNeeds::'SN-28' by sasC.craft.fms.sas.selfModelManager;
    satisfy StakeholderNeeds::'SN-29' by sasM.mockups.faultInjector;
    satisfy StakeholderNeeds::'SN-29' by sasS.faultInjector;
    satisfy StakeholderNeeds::'SN-30' by sasS.fms;
    satisfy StakeholderNeeds::'SN-31' by sasC.craft.fms.sas.anticipator;
    satisfy StakeholderNeeds::'SN-32' by sasM.core.replayer;

    /* Constraints and policies ------------------------------------------------------------ */
    satisfy Constraints::'CO-01' by sasC.craft.fms.sas;
    satisfy Constraints::'CO-02' by sasC.craft.fms.sas;
    satisfy Constraints::'CO-03' by sasC.craft.fcs;
    satisfy Constraints::'CO-06' by sasC.craft.fms.sas;
    satisfy Constraints::'CO-07' by releaseAudit.pkg;
    satisfy Constraints::'CO-08' by releaseAudit.pkg;
    satisfy Constraints::'CO-09' by releaseAudit.pkg;
    satisfy Constraints::'CO-10' by sasM;
    satisfy Constraints::'CO-11' by sasC.ground.consoleComputer.console;
    satisfy Constraints::'CO-12' by sasC.config;

    satisfy Policies::'P-1' by sasC.craft.fms.sas.authorityManager;
    satisfy Policies::'P-2' by sasC.craft.fms.sas;
    satisfy Policies::'P-3' by sasC.craft.fms.sas.selfModelManager;
    satisfy Policies::'P-4' by sasC.craft.fms.sas;
    satisfy Policies::'P-5' by sasC.craft.fms.sas.logger;
    satisfy Policies::'P-6' by sasC.config;
    satisfy Policies::'P-7' by sasC.craft.fms.sas.metacontroller;
    satisfy Policies::'P-8' by sasC.craft.fms.sas;
    satisfy Policies::'P-9' by sasC.craft.fms.sas.authorityManager;
    satisfy Policies::'P-10' by sasC.ground.consoleComputer.console.banner;
    satisfy Policies::'P-11' by sasC.craft.fms.sas.authorityManager;

    /* Self-awareness, anticipation, adaptation ------------------------------------------- */
    satisfy SelfAwarenessRequirements::'SA-01' by sasC.craft.fms.sas.selfModelManager;
    satisfy SelfAwarenessRequirements::'SA-02' by sasC.craft.fms.sas.selfModelManager;
    satisfy SelfAwarenessRequirements::'SA-03' by sasC.craft.fms.sas.selfModelManager;
    satisfy SelfAwarenessRequirements::'SA-04' by sasC.craft.fms.sas.diagnosticsObserver;
    satisfy SelfAwarenessRequirements::'SA-05' by sasC.craft.fms.sas.powerObserver;
    satisfy SelfAwarenessRequirements::'SA-06' by sasC.craft.fms.sas.fcsTelemetryObserver;
    satisfy SelfAwarenessRequirements::'SA-07' by sasC.craft.fms.sas.environmentObserver;
    satisfy SelfAwarenessRequirements::'SA-08' by sasC.craft.fms.sas.selfModelManager.reasoner;
    satisfy SelfAwarenessRequirements::'SA-09' by sasC.craft.fms.sas.metacontroller;
    satisfy SelfAwarenessRequirements::'SA-10' by sasC.craft.fms.sas.metacontroller;
    satisfy SelfAwarenessRequirements::'SA-11' by sasC.craft.fms.sas.selfModelManager;
    satisfy SelfAwarenessRequirements::'SA-12' by sasC.craft.fms.sas.hostObserver;

    satisfy AnticipationRequirements::'AN-01' by sasC.craft.fms.sas.anticipator;
    satisfy AnticipationRequirements::'AN-02' by sasC.craft.fms.sas.anticipator;
    satisfy AnticipationRequirements::'AN-03' by sasC.craft.fms.sas.anticipator;
    satisfy AnticipationRequirements::'AN-04' by sasC.craft.fms.sas.anticipator;
    satisfy AnticipationRequirements::'AN-05' by sasC.craft.fms.sas.anticipator;
    satisfy AnticipationRequirements::'AN-06' by sasC.craft.fms.sas.anticipator;
    satisfy AnticipationRequirements::'AN-07' by sasC.craft.fms.sas.anticipator;
    satisfy AnticipationRequirements::'AN-08' by sasC.craft.fms.sas.anticipator.powerDemand;
    satisfy AnticipationRequirements::'AN-09' by sasC.craft.fms.sas.anticipator.trajectoryValidator;
    satisfy AnticipationRequirements::'AN-10' by sasC.craft.fms.sas.anticipator;

    satisfy AdaptationRequirements::'AD-01' by sasC.craft.fms.sas.metacontroller;
    satisfy AdaptationRequirements::'AD-02' by sasC.craft.fms.sas.metacontroller;
    satisfy AdaptationRequirements::'AD-03' by sasC.craft.fms.sas.metacontroller;
    satisfy AdaptationRequirements::'AD-04' by sasC.craft.fms.sas.reconfigurationExecutor;
    satisfy AdaptationRequirements::'AD-05' by sasC.craft.fms.sas.reconfigurationExecutor;
    satisfy AdaptationRequirements::'AD-06' by sasC.craft.fms.sas.objectiveClient;
    satisfy AdaptationRequirements::'AD-07' by sasC.craft.fms.sas.objectiveClient;
    satisfy AdaptationRequirements::'AD-08' by sasC.craft.fms.sas.objectiveClient;
    satisfy AdaptationRequirements::'AD-09' by sasC.craft.fms.sas.hardwareReconfigurator;
    satisfy AdaptationRequirements::'AD-10' by sasC.craft.fms.sas.metacontroller;
    satisfy AdaptationRequirements::'AD-11' by sasC.craft.fms.sas.metacontroller;
    satisfy AdaptationRequirements::'AD-12' by sasC.craft.fms.sas.objectiveClient;
    satisfy AdaptationRequirements::'AD-13' by sasC.craft.fms.sas.metacontroller;
    satisfy AdaptationRequirements::'AD-14' by sasS.fms.sas.reconfigurationExecutor;
    satisfy AdaptationRequirements::'AD-15' by sasM.core.metacontroller;
    satisfy AdaptationRequirements::'AD-16' by sasC.craft.fms.sas.configurationGenerator;
    satisfy AdaptationRequirements::'AD-16' by sasM.mockups.configurationGenerator;
    satisfy AdaptationRequirements::'AD-15' by sasM.mockups.configurationVerifier;

    /* Authority --------------------------------------------------------------------------- */
    satisfy AuthorityRequirements::'AU-01' by sasC.craft.fms.sas.authorityManager;
    satisfy AuthorityRequirements::'AU-02' by sasC.config;
    satisfy AuthorityRequirements::'AU-03' by sasC.craft.fms.sas.authorityManager;
    satisfy AuthorityRequirements::'AU-04' by sasC.craft.fms.sas.metacontroller;
    satisfy AuthorityRequirements::'AU-05' by sasC.craft.fms.sas.objectiveClient;
    satisfy AuthorityRequirements::'AU-05' by sasC.craft.fms.sas.reconfigurationExecutor;
    satisfy AuthorityRequirements::'AU-05' by sasC.craft.fms.sas.hardwareReconfigurator;
    satisfy AuthorityRequirements::'AU-05' by sasC.craft.fms.sas.advisoryReporter;
    satisfy AuthorityRequirements::'AU-05' by sasC.craft.fms.sas.consoleGateway;
    satisfy AuthorityRequirements::'AU-05' by sasC.craft.fms.sas.gcsBridge;
    satisfy AuthorityRequirements::'AU-05' by sasC.craft.fms.sas.logger;
    satisfy AuthorityRequirements::'AU-06' by sasC.craft.fms.sas;
    satisfy AuthorityRequirements::'AU-07' by sasC.craft.fms.sas.gcsBridge;
    satisfy AuthorityRequirements::'AU-08' by sasC.craft.fms.sas.authorityManager;
    satisfy AuthorityRequirements::'AU-09' by sasC.craft.fms.sas.authorityManager;
    satisfy AuthorityRequirements::'AU-10' by sasC.craft.fms.sas.authorityManager;
    satisfy AuthorityRequirements::'AU-11' by sasC.ground.consoleComputer.console.controlPanel;
    satisfy AuthorityRequirements::'AU-12' by sasS.fms.shadowStack;
    satisfy AuthorityRequirements::'AU-13' by sasC.craft.fms.sas.authorityManager;
    satisfy AuthorityRequirements::'AU-14' by sasC.craft.fms.sas.reconfigurationExecutor;

    /* Console ----------------------------------------------------------------------------- */
    satisfy ConsoleRequirements::'CN-01' by sasC.ground.consoleComputer.console;
    satisfy ConsoleRequirements::'CN-02' by sasC.ground.consoleComputer.console.banner;
    satisfy ConsoleRequirements::'CN-03' by sasC.ground.consoleComputer.console.situationView;
    satisfy ConsoleRequirements::'CN-04' by sasC.ground.consoleComputer.console.decisionsView;
    satisfy ConsoleRequirements::'CN-05' by sasC.ground.consoleComputer.console.controlPanel;
    satisfy ConsoleRequirements::'CN-06' by sasC.ground.consoleComputer.console.subsystemsView;
    satisfy ConsoleRequirements::'CN-07' by sasC.ground.consoleComputer.console.configurationsView;
    satisfy ConsoleRequirements::'CN-08' by sasM.console.scenarioPanel;

    /* Deployments ------------------------------------------------------------------------- */
    satisfy DeploymentRequirements::'DP-01' by releaseAudit.pkg;
    satisfy DeploymentRequirements::'DP-02' by releaseAudit.pkg;
    satisfy DeploymentRequirements::'DP-03' by sasM.mockups;
    satisfy DeploymentRequirements::'DP-04' by sasM.mockups.scenarioRunner;
    satisfy DeploymentRequirements::'DP-05' by sasS;
    satisfy DeploymentRequirements::'DP-05' by sasSHybrid;
    satisfy DeploymentRequirements::'DP-06' by sasC;
    satisfy DeploymentRequirements::'DP-07' by sasS.fms.shadowStack;
    satisfy DeploymentRequirements::'DP-08' by sasS.faultInjector;
    satisfy DeploymentRequirements::'DP-08' by sasSHybrid.faultInjector;
    satisfy DeploymentRequirements::'DP-09' by releaseAudit.pkg;
    satisfy DeploymentRequirements::'DP-10' by sasS.fms.secondaryComputer;

    /* Interfaces -------------------------------------------------------------------------- */
    satisfy InterfaceRequirements::'IF-01' by sasC.craft.fms.sas.diagnosticsIn;
    satisfy InterfaceRequirements::'IF-02' by sasC.craft.fms.sas.powerIn;
    satisfy InterfaceRequirements::'IF-03' by sasC.craft.fms.sas.telemetryIn;
    satisfy InterfaceRequirements::'IF-04' by sasC.craft.fms.sas.environmentIn;
    satisfy InterfaceRequirements::'IF-05' by sasC.craft.fms.sas.missionIn;
    satisfy InterfaceRequirements::'IF-06' by sasC.craft.fms.sas.validation;
    satisfy InterfaceRequirements::'IF-07' by sasC.craft.fms.sas.activeLifecycleOut;
    satisfy InterfaceRequirements::'IF-07' by sasC.craft.fms.sas.shadowLifecycleOut;
    satisfy InterfaceRequirements::'IF-08' by sasC.craft.fms.sas.loadSwitchOut;
    satisfy InterfaceRequirements::'IF-09' by sasC.craft.fms.sas.commandPathOut;
    satisfy InterfaceRequirements::'IF-10' by sasC.consoleLink;
    satisfy InterfaceRequirements::'IF-11' by sasC.gcsSummaries;
    satisfy InterfaceRequirements::'IF-11' by sasC.t54Summaries;
    satisfy InterfaceRequirements::'IF-12' by sasC.craft.fms.sas.logOut;
    satisfy InterfaceRequirements::'IF-13' by releaseAudit.pkg;
    satisfy InterfaceRequirements::'IF-14' by sasS.faultInjector.faultsOut;
    satisfy InterfaceRequirements::'IF-15' by sasM.core.logFileIn;
    satisfy InterfaceRequirements::'IF-16' by sasC.craft.fms.sas.hostIn;
    satisfy InterfaceRequirements::'IF-17' by sasC.craft.fms.sas.verificationOut;
    satisfy InterfaceRequirements::'IF-18' by sasC.craft.fms.sas.generationOut;

    /* Performance ------------------------------------------------------------------------- */
    satisfy PerformanceRequirements::'PF-01' by sasC.craft.fms.sas.metacontroller;
    satisfy PerformanceRequirements::'PF-02' by sasC.craft.fms.sas.authorityManager;
    satisfy PerformanceRequirements::'PF-03' by sasC.craft.fms;
    satisfy PerformanceRequirements::'PF-04' by sasC.craft.fms;
    satisfy PerformanceRequirements::'PF-05' by sasC.craft.fms.sas.replayer;
    satisfy PerformanceRequirements::'PF-06' by sasS.faultInjector;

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
