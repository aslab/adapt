/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : SAS - Self-Adapting System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : SAS.sysml - root package SAS
 * Baseline: A3Sys OpsCon v3.0 (doc/OpsCon/A3Sys_OpsCon_v3.md)
 * Previous: model v1 (as-implemented ROS package), export/AirShip_A3Sys_v1.sysml
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */

package SAS {
    doc
    /*
     * Root package of the SysML v2 model of the AIRSHIP Awareness, Anticipation and
     * Adaptation System (SAS), version 3.0.
     *
     * SAS is delivered as a ROS 2 package that provides the A3 capability (awareness,
     * anticipation, adaptation) for the AIRSHIP WIG craft. It covers every A3 provision of the
     * grant agreement, provides the authority levels L0-L5 in each deployment, enforces the
     * authority level pervasively, and has its own graphical control console. The same package
     * is deployed as SAS-M (mockups, one Linux laptop, no external elements), SAS-S
     * (SAS SIL simulator, ArduPlane SITL) and SAS-C (complete, e.g. for an A-1 system). SAS-C is kept available for deployment
     * but is not expected to be deployed within the project (CO-04); the HIL/ironbird bench is used only if a
     * deployment is requested. Full-scale evidence comes from the L0 replay of A-1 logs.
     *
     * Version 3.0 adds: VERIFIED / NOT-VERIFIED configurations with STATIC / DYNAMIC adaptation
     * modes and a run-time ontology (P-3, P-11); FCS failsafes and FCS internal sensors in the
     * self-model; a secondary companion computer with FMS failover and node migration (C-22);
     * console subsystem and configuration views and fault injection on SAS-M and SAS-S,
     * never on A-1 (C-23, CO-12); scenarios S17 and S18.
     *
     * The model v3.0 follows the A3Sys OpsCon v3.0 and uses its identifiers (SN, CO, P, AS, C, S).
     * Model v1, which described the as-implemented ros_pkg/ (autonomic_handler, mission_manager,
     * ArduPilot SITL bench), is kept unchanged as export/AirShip_A3Sys_v1.sysml.
     *
     * Packages (one per file):
     *   - SASConcerns       : stakeholders (OpsCon user classes) and concerns
     *   - SASRequirements   : grant agreement provisions, OpsCon needs, constraints, policies,
     *                           assumptions and derived system requirements
     *   - SASMetamodel      : self-model vocabulary (SysSelf value layer + AIRSHIP metamodel +
     *                           authority and catalogue, mission phases, phase roles, deployments)
     *   - SASArchitecture   : messages, ports, interfaces, SAS core and console, AIRSHIP
     *                           systems, mockups and the deployment contexts M, S, C and HIL
     *   - SASBehavior       : guarded MAPE-K cycle, authority-level machine, lifecycle, status machines
     *   - SASScenarios      : use cases, OpsCon scenarios S1-S19 and interaction sequences
     *   - SASVerification   : verification cases and campaigns per deployment
     *   - SASTraceability   : satisfy relationships
     *   - SASViews          : viewpoints, views, diagrams and tables
     *
     * SAS contains no application-specific content. Each application imports SAS: SAS
     * applied to MyRobot is the package SASMyRobot (SASMyRobot.sysml), which also
     * holds the MyRobot content, the source of the YAML self-model; Tank is SASTank.
     *
     * Sources: OpsCon v3.0 (governing), review A3Sys_12, AIRSHIP DoA as amended by amendment 7 (work.md),
     * D7.2 draft, doc/A3Sys_07_Ontology_Analysis.md, ros_pkg/config/airship.rdf.
     */

    public import SASConcerns;
    public import SASRequirements;
    public import SASMetamodel;
    public import SASArchitecture;
    public import SASBehavior;
    public import SASScenarios;
    public import SASVerification;
    public import SASTraceability;
    public import SASViews;
}
