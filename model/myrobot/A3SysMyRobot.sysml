/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
 * Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * File    : A3SysMyRobot.sysml - package A3SysMyRobot
 * Role    : A3Sys applied to MyRobot: the generic A3Sys model plus the application-
 *           specific content, source of the A3Sys self-model configuration items (SA-02).
 * Layout  : canonical layout of lyrical_pkg/tools/yaml2sysml.py. Edit by hand in the same
 *           style, or through yaml2sysml.py proposals; then run sysml2yaml.py (A3Sys 09).
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysMyRobot {
    doc
    /*
     * A3Sys applied to MyRobot: the generic A3Sys model (package A3Sys) together with the
     * application-specific content of the system, written with the concepts of
     * A3SysMetamodel: its mission phases and its application model, the source of the A3Sys
     * self-model configuration items (SA-02). To apply A3Sys to another system, write another
     * package like this one (A3Sys 09).
     */

    public import A3Sys;
    private import ScalarValues::*;
    private import A3SysMetamodel::*;

    enum def RobotPhaseKind :> MissionPhaseKind {
        doc /* Mission phases of the system. */
        PARKED;
        NAVIGATING;
        ARRIVED;
    }

    item def MyRobotApplicationModel :> ApplicationModel {
        doc
        /*
         * Application model: the system-specific content of the A3Sys self-model
         * (components, functions and designs, requirements, objectives, values, anticipation
         * parameters and the catalogue of verified adaptations). It is the source of the
         * configuration items my_robot_application_model.yaml and my_robot_catalogue.yaml, which
         * lyrical_pkg/tools/sysml2yaml.py generates from it (SA-02).
         */
        attribute modelName : String = "my_robot_application_model";
        attribute modelVersion : String = "1.0.0";

        /* SysSelf value layer: values (weight) and stakeholders ------------------------------- */
        item robot_integrity : Value { attribute :>> weight = 1.0; }
        item exploration : Value { attribute :>> weight = 0.6; }
        item efficiency : Value { attribute :>> weight = 0.3; }

        item robotic_worker : Stakeholder { ref item :>> isInterestedIn = robot_integrity; }
        item mine_worker : Stakeholder { ref item :>> isInterestedIn = (exploration, efficiency); }

        /* Components (AIRSHIP metamodel) ------------------------------------------------------ */
        item lidar : Component { attribute :>> aigNode = "pdu_port_3"; }
        item camera : Component;
        item pointcloud_to_laserscan : Component;
        item amcl : Component;
        item nav2 : Component;
        item base : Component { attribute :>> flightCritical = true; }
        item operator_link : Component;

        /* Functions and function designs ------------------------------------------------------ */
        item navigation : Function {
            ref item :>> designs = (nav_lidar, nav_camera);
            ref item :>> defaultDesign = nav_lidar;
            ref item :>> requirements = pose_covariance;
        }
        item nav_lidar : FunctionDesign {
            ref item :>> solves = navigation;
            ref item :>> requiresComponents = (lidar, amcl, nav2, base);
            attribute :>> expectedPerformance = 0.9;
        }
        item nav_camera : FunctionDesign {
            ref item :>> solves = navigation;
            ref item :>> requiresComponents = (camera, pointcloud_to_laserscan, amcl, nav2, base);
            attribute :>> expectedPerformance = 0.5;
        }

        item operator_communication : Function {
            ref item :>> designs = operator_radio;
            ref item :>> defaultDesign = operator_radio;
        }
        item operator_radio : FunctionDesign {
            ref item :>> solves = operator_communication;
            ref item :>> requiresComponents = operator_link;
            attribute :>> expectedPerformance = 1.0;
        }

        /* Function requirements, bound to metrics --------------------------------------------- */
        item pose_covariance : FunctionRequirement {
            doc /* pose uncertainty <= 0.5 m */
            ref item :>> constrains = navigation;
            attribute :>> metricName = "pose_cov_m";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 0.5;
            attribute :>> phases = RobotPhaseKind::NAVIGATING;
        }
        item goal_reachable : FunctionRequirement {
            doc /* battery range above reserve covers the remaining distance (predicted) */
            attribute :>> metricName = "goal_range_margin_m";
            attribute :>> comparison = ComparisonKind::AT_LEAST;
            attribute :>> threshold = 0.0;
            attribute :>> phases = RobotPhaseKind::NAVIGATING;
            attribute :>> predicted = true;
        }

        /* Objectives with fallbacks ----------------------------------------------------------- */
        item waypoints_goal : Objective {
            ref item :>> isEnabledBy = (navigation, operator_communication);
            ref item :>> requirements = goal_reachable;
            ref item :>> isAlignedWith = (exploration, efficiency);
            ref item :>> fallbacks = safe_waypoint;
        }
        item safe_waypoint : Objective {
            ref item :>> isEnabledBy = navigation;
            ref item :>> isAlignedWith = robot_integrity;
            attribute :>> isFallback = true;
        }

        /* Anticipation parameters ------------------------------------------------------------- */
        item parameters {
            attribute component_timeout_s : Real = 2.0;
            attribute full_battery_range_m : Real = 3000.0;
            attribute battery_reserve_fraction : Real = 0.1;
        }

        /* Phase roles: synonyms of the generic IDLE, OPERATING, COMPLETED --------------------- */
        item phaseRoles {
            attribute PARKED : PhaseRoleKind = PhaseRoleKind::IDLE;
            attribute ARRIVED : PhaseRoleKind = PhaseRoleKind::COMPLETED;
        }

        /* Catalogue of verified adaptations (P-3) --------------------------------------------- */
        item my_robot_catalogue : Catalogue {
            attribute :>> releaseTag = "1.0.0";

            item power_cycle_lidar : Adaptation {
                attribute :>> adaptationId = "power_cycle_lidar";
                attribute :>> kind = AdaptationKind::POWER_CYCLE_NODE;
                attribute :>> target = AdaptationTargetKind::HARDWARE;
                attribute :>> requiredLevel = AuthorityLevel::L4;
                ref item :>> switchesComponent = lidar;
                attribute :>> aigNode = "pdu_port_3";
                ref item :>> onComponentUnavailable = lidar;
                attribute :>> priority = 10;
                attribute :>> maxAttempts = 1;
                attribute :>> settleTime = 4.0;
                attribute :>> preApprovable = true;
                attribute :>> reason = "power-cycle the LiDAR through the power distribution unit before giving it up";
                item vc_robot_integrity : ValueChange { ref item :>> affectedValue = robot_integrity; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item use_camera_scan : Adaptation {
                attribute :>> adaptationId = "use_camera_scan";
                attribute :>> kind = AdaptationKind::SUBSTITUTE_FUNCTION_DESIGN;
                attribute :>> target = AdaptationTargetKind::STACK;
                attribute :>> requiredLevel = AuthorityLevel::L3;
                ref item :>> adaptsFunction = navigation;
                ref item :>> appliesTo = nav_camera;
                ref item :>> onFunctionStatus = navigation;
                ref item :>> onRequirementViolated = pose_covariance;
                attribute :>> priority = 5;
                attribute :>> maxAttempts = 1;
                attribute :>> settleTime = 3.0;
                attribute :>> preApprovable = true;
                attribute :>> reason = "camera point cloud through pointcloud_to_laserscan replaces the LiDAR scan (SysSelf Sc1, Sc4)";
                item vc_robot_integrity : ValueChange { ref item :>> affectedValue = robot_integrity; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_exploration : ValueChange { ref item :>> affectedValue = exploration; attribute :>> change = ValueChangeKind::PRESERVED; }
                item vc_efficiency : ValueChange { ref item :>> affectedValue = efficiency; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item go_to_safe_waypoint : Adaptation {
                attribute :>> adaptationId = "go_to_safe_waypoint";
                attribute :>> kind = AdaptationKind::CHANGE_OBJECTIVE;
                attribute :>> target = AdaptationTargetKind::MISSION;
                attribute :>> requiredLevel = AuthorityLevel::L5;
                ref item :>> setsObjective = safe_waypoint;
                ref item :>> onFunctionStatus = operator_communication;
                ref item :>> onRequirementViolated = goal_reachable;
                attribute :>> requiresPredicates = "safe_waypoint_reachable";
                attribute :>> priority = 7;
                attribute :>> reason = "wait at the safe waypoint for maintenance (SysSelf Sc5)";
                item vc_exploration : ValueChange { ref item :>> affectedValue = exploration; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_robot_integrity : ValueChange { ref item :>> affectedValue = robot_integrity; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item recommend_operator_check : Adaptation {
                attribute :>> adaptationId = "recommend_operator_check";
                attribute :>> kind = AdaptationKind::RECOMMEND;
                attribute :>> target = AdaptationTargetKind::PEOPLE;
                attribute :>> requiredLevel = AuthorityLevel::L2;
                attribute :>> argument = "check the operator link and the robot from the operator station";
                ref item :>> onFunctionStatus = operator_communication;
                attribute :>> priority = 1;
                attribute :>> reason = "recommendation to people when the operator link is lost";
                item vc_robot_integrity : ValueChange { ref item :>> affectedValue = robot_integrity; attribute :>> change = ValueChangeKind::PRESERVED; }
            }
        }
    }
}
