/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3Sys.sysml - root package A3Sys
 * Baseline: A3Sys OpsCon v3.0 (doc/OpsCon/A3Sys_OpsCon_v3.md)
 * Previous: model v1 (as-implemented ROS package), export/AirShip_A3Sys_v1.sysml
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */

package A3Sys {
    doc
    /*
     * Root package of the SysML v2 model of the AIRSHIP Awareness, Anticipation and
     * Adaptation System (A3Sys), version 3.0.
     *
     * A3Sys is delivered as a ROS 2 package that provides the A3 capability (awareness,
     * anticipation, adaptation) for the AIRSHIP WIG craft. It covers every A3 provision of the
     * grant agreement, provides the authority levels L0-L5 in each deployment, enforces the
     * authority level pervasively, and has its own graphical control console. The same package
     * is deployed as A3Sys-M (mockups, one Linux laptop, no external elements), A3Sys-S
     * (A3Sys SIL simulator, ArduPlane SITL) and A3Sys-C (complete, e.g. for an A-1 system). A3Sys-C is kept available for deployment
     * but is not expected to be deployed within the project (CO-04); the HIL/ironbird bench is used only if a
     * deployment is requested. Full-scale evidence comes from the L0 replay of A-1 logs.
     *
     * Version 3.0 adds: VERIFIED / NOT-VERIFIED configurations with STATIC / DYNAMIC adaptation
     * modes and a run-time ontology (P-3, P-11); FCS failsafes and FCS internal sensors in the
     * self-model; a secondary companion computer with FMS failover and node migration (C-22);
     * console subsystem and configuration views and fault injection on A3Sys-M and A3Sys-S,
     * never on A-1 (C-23, CO-12); scenarios S17 and S18.
     *
     * The model v3.0 follows the A3Sys OpsCon v3.0 and uses its identifiers (SN, CO, P, AS, C, S).
     * Model v1, which described the as-implemented ros_pkg/ (autonomic_handler, mission_manager,
     * ArduPilot SITL bench), is kept unchanged as export/AirShip_A3Sys_v1.sysml.
     *
     * Packages (one per file):
     *   - A3SysConcerns       : stakeholders (OpsCon user classes) and concerns
     *   - A3SysRequirements   : grant agreement provisions, OpsCon needs, constraints, policies,
     *                           assumptions and derived system requirements
     *   - A3SysMetamodel      : self-model vocabulary (SysSelf value layer + AIRSHIP metamodel +
     *                           authority and catalogue, mission phases, phase roles, deployments)
     *   - A3SysArchitecture   : messages, ports, interfaces, A3Sys core and console, AIRSHIP
     *                           systems, mockups and the deployment contexts M, S, C and HIL
     *   - A3SysBehavior       : guarded MAPE-K cycle, authority-level machine, lifecycle, status machines
     *   - A3SysScenarios      : use cases, OpsCon scenarios S1-S19 and interaction sequences
     *   - A3SysVerification   : verification cases and campaigns per deployment
     *   - A3SysTraceability   : satisfy relationships
     *   - A3SysViews          : viewpoints, views, diagrams and tables
     *
     * A3Sys contains no application-specific content. Each application imports A3Sys: A3Sys
     * applied to MyRobot is the package A3SysMyRobot (A3SysMyRobot.sysml), which also
     * holds the MyRobot content, the source of the YAML self-model; Tank is A3SysTank.
     *
     * Sources: OpsCon v3.0 (governing), review A3Sys_12, AIRSHIP DoA as amended by amendment 7 (work.md),
     * D7.2 draft, doc/A3Sys_07_Ontology_Analysis.md, ros_pkg/config/airship.rdf.
     */

    public import A3SysConcerns;
    public import A3SysRequirements;
    public import A3SysMetamodel;
    public import A3SysArchitecture;
    public import A3SysBehavior;
    public import A3SysScenarios;
    public import A3SysVerification;
    public import A3SysTraceability;
    public import A3SysViews;
}
