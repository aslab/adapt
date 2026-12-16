/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
 * Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * File    : A3SysAirShip.sysml - package A3SysAirShip
 * Role    : A3Sys applied to AIRSHIP A-1: the generic A3Sys model plus the application-
 *           specific content, source of the A3Sys self-model configuration items (SA-02).
 * Layout  : canonical layout of lyrical_pkg/tools/yaml2sysml.py. Edit by hand in the same
 *           style, or through yaml2sysml.py proposals; then run sysml2yaml.py (A3Sys 09).
 * Content : illustrative, to be agreed with the partners (TBD-05, TBD-06, TBD-07).
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysAirShip {
    doc
    /*
     * A3Sys applied to AIRSHIP A-1: the generic A3Sys model (package A3Sys) together with the
     * application-specific content of the system, written with the concepts of
     * A3SysMetamodel: its mission phases and its application model, the source of the A3Sys
     * self-model configuration items (SA-02). To apply A3Sys to another system, write another
     * package like this one (A3Sys 09).
     */

    public import A3Sys;
    private import ScalarValues::*;
    private import A3SysMetamodel::*;

    enum def FlightPhaseKind :> MissionPhaseKind {
        doc /* Flight phases of the A-1 wing-in-ground (WIG) craft. */
        GROUND;
        HUMP;
        TAKEOFF;
        CRUISE;
        LANDING;
        LANDED;
    }

    item def A1ApplicationModel :> ApplicationModel {
        doc
        /*
         * Application model: the system-specific content of the A3Sys self-model
         * (components, functions and designs, requirements, objectives, values, anticipation
         * parameters and the catalogue of verified adaptations). It is the source of the
         * configuration items a1_application_model.yaml and a1_catalogue.yaml, which
         * lyrical_pkg/tools/sysml2yaml.py generates from it (SA-02).
         */
        attribute modelName : String = "a1_application_model";
        attribute modelVersion : String = "3.0.0";

        /* SysSelf value layer: values (weight) and stakeholders ------------------------------- */
        item safety : Value { attribute :>> weight = 1.0; }
        item mission_completion : Value { attribute :>> weight = 0.6; }
        item timeliness : Value { attribute :>> weight = 0.3; }
        item energy_efficiency : Value { attribute :>> weight = 0.2; }

        item mission_director : Stakeholder { ref item :>> isInterestedIn = (safety, mission_completion); }
        item mission_commander : Stakeholder { ref item :>> isInterestedIn = (safety, mission_completion, timeliness); }
        item remote_pilot_in_command : Stakeholder { ref item :>> isInterestedIn = safety; }
        item future_cargo_owner : Stakeholder { ref item :>> isInterestedIn = (timeliness, mission_completion); }
        item maritime_authority : Stakeholder { ref item :>> isInterestedIn = safety; }

        /* Components (AIRSHIP metamodel) ------------------------------------------------------ */
        item laser_altimeter : Component {
            attribute :>> aigNode = "aig_node_altimeter";
            ref item :>> realizes = height_above_surface_estimation;
        }
        item lidar_ls180s2 : Component {
            attribute :>> aigNode = "aig_node_lidar";
            ref item :>> realizes = (height_above_surface_estimation, obstacle_detection, sea_surface_modelling);
        }
        item radar_ars548 : Component {
            attribute :>> aigNode = "aig_node_radar";
            ref item :>> realizes = (obstacle_detection, sea_surface_modelling);
        }
        item eo_cam_left : Component {
            attribute :>> aigNode = "aig_node_cameras";
            ref item :>> realizes = obstacle_detection;
        }
        item eo_cam_right : Component {
            attribute :>> aigNode = "aig_node_cameras";
            ref item :>> realizes = obstacle_detection;
        }
        item ir_cam : Component {
            attribute :>> aigNode = "aig_node_ir";
            ref item :>> realizes = obstacle_detection;
        }
        item gnss_simplertk3b : Component { ref item :>> realizes = (global_localisation, height_above_surface_estimation); }
        item imu_guide730 : Component;
        item air_data : Component { ref item :>> realizes = height_above_surface_estimation; }
        item ais_daisy : Component;
        item bms : Component { attribute :>> flightCritical = true; }
        item radio_link : Component { attribute :>> flightCritical = true; }
        item propulsion : Component { attribute :>> flightCritical = true; }
        item fcs : Component { attribute :>> flightCritical = true; }
        item fcs_barometer : Component {
            attribute :>> insideFcs = true;
            ref item :>> realizes = height_above_surface_estimation;
        }
        item fcs_imu : Component { attribute :>> insideFcs = true; }
        item ekf_localisation_node : Component { ref item :>> hostedOn = primary_computer; }
        item local_planner_node : Component { ref item :>> hostedOn = primary_computer; }
        item fusion_tracker_node : Component { ref item :>> hostedOn = primary_computer; }
        item fcs_sensor_set : Component {
            attribute :>> insideFcs = true;
            ref item :>> realizes = height_above_surface_estimation;
            attribute :>> deployments = (DeploymentKind::DEPLOY_M, DeploymentKind::DEPLOY_SIL);
        }
        item primary_computer : Component { attribute :>> aigNode = "aig_node_fms_primary"; }
        item secondary_computer : Component {
            attribute :>> aigNode = "aig_node_fms_secondary";
            attribute :>> deployments = (DeploymentKind::DEPLOY_M, DeploymentKind::DEPLOY_SIL);
        }

        /* Functions and function designs ------------------------------------------------------ */
        item height_above_surface_estimation : Function {
            ref item :>> designs = (height_from_laser_altimeter, height_from_lidar, height_from_gnss_baro, height_from_fcs_sensors);
            ref item :>> defaultDesign = height_from_laser_altimeter;
        }
        item height_from_laser_altimeter : FunctionDesign {
            ref item :>> solves = height_above_surface_estimation;
            ref item :>> requiresComponents = (laser_altimeter, ekf_localisation_node);
            attribute :>> expectedPerformance = 1.0;
        }
        item height_from_lidar : FunctionDesign {
            ref item :>> solves = height_above_surface_estimation;
            ref item :>> requiresComponents = (lidar_ls180s2, ekf_localisation_node);
            attribute :>> expectedPerformance = 0.8;
        }
        item height_from_gnss_baro : FunctionDesign {
            ref item :>> solves = height_above_surface_estimation;
            ref item :>> requiresComponents = (gnss_simplertk3b, air_data, ekf_localisation_node);
            attribute :>> expectedPerformance = 0.6;
        }
        item height_from_fcs_sensors : FunctionDesign {
            ref item :>> solves = height_above_surface_estimation;
            ref item :>> requiresComponents = fcs_sensor_set;
            attribute :>> expectedPerformance = 0.5;
            attribute :>> deployments = (DeploymentKind::DEPLOY_M, DeploymentKind::DEPLOY_SIL);
        }

        item global_localisation : Function {
            ref item :>> designs = gnss_ekf;
            ref item :>> defaultDesign = gnss_ekf;
            ref item :>> requirements = gnss_quality;
        }
        item gnss_ekf : FunctionDesign {
            ref item :>> solves = global_localisation;
            ref item :>> requiresComponents = (gnss_simplertk3b, imu_guide730, ekf_localisation_node);
            attribute :>> expectedPerformance = 1.0;
        }

        item obstacle_detection : Function {
            ref item :>> designs = (detection_radar_lidar_eo, detection_radar_ir);
            ref item :>> defaultDesign = detection_radar_lidar_eo;
            ref item :>> requirements = detection_vs_stopping;
        }
        item detection_radar_lidar_eo : FunctionDesign {
            ref item :>> solves = obstacle_detection;
            ref item :>> requiresComponents = (radar_ars548, lidar_ls180s2, eo_cam_left, eo_cam_right, fusion_tracker_node);
            attribute :>> expectedPerformance = 1.0;
        }
        item detection_radar_ir : FunctionDesign {
            ref item :>> solves = obstacle_detection;
            ref item :>> requiresComponents = (radar_ars548, ir_cam, fusion_tracker_node);
            attribute :>> expectedPerformance = 0.85;
        }

        item target_tracking : Function {
            ref item :>> designs = tracker_fusion_ais;
            ref item :>> defaultDesign = tracker_fusion_ais;
        }
        item tracker_fusion_ais : FunctionDesign {
            ref item :>> solves = target_tracking;
            ref item :>> requiresComponents = (fusion_tracker_node, ais_daisy);
            attribute :>> expectedPerformance = 1.0;
        }

        item sea_surface_modelling : Function {
            ref item :>> designs = sea_surface_lidar_radar;
            ref item :>> defaultDesign = sea_surface_lidar_radar;
        }
        item sea_surface_lidar_radar : FunctionDesign {
            ref item :>> solves = sea_surface_modelling;
            ref item :>> requiresComponents = (lidar_ls180s2, radar_ars548);
            attribute :>> expectedPerformance = 1.0;
        }

        item waypoint_guidance : Function {
            ref item :>> designs = local_planner;
            ref item :>> defaultDesign = local_planner;
        }
        item local_planner : FunctionDesign {
            ref item :>> solves = waypoint_guidance;
            ref item :>> requiresComponents = local_planner_node;
            attribute :>> expectedPerformance = 1.0;
        }

        item local_replanning : Function {
            ref item :>> designs = local_planner_replan;
            ref item :>> defaultDesign = local_planner_replan;
        }
        item local_planner_replan : FunctionDesign {
            ref item :>> solves = local_replanning;
            ref item :>> requiresComponents = local_planner_node;
            attribute :>> expectedPerformance = 1.0;
        }

        item communication_with_gcs : Function {
            ref item :>> designs = radio_433_866;
            ref item :>> defaultDesign = radio_433_866;
            ref item :>> requirements = (link_latency, link_rssi, link_timeout);
        }
        item radio_433_866 : FunctionDesign {
            ref item :>> solves = communication_with_gcs;
            ref item :>> requiresComponents = radio_link;
            attribute :>> expectedPerformance = 1.0;
        }

        item energy_supply : Function {
            ref item :>> designs = battery_bus;
            ref item :>> defaultDesign = battery_bus;
        }
        item battery_bus : FunctionDesign {
            ref item :>> solves = energy_supply;
            ref item :>> requiresComponents = bms;
            attribute :>> expectedPerformance = 1.0;
        }

        item take_off_thrust : Function {
            ref item :>> designs = electric_pushers_waterjets;
            ref item :>> defaultDesign = electric_pushers_waterjets;
            ref item :>> requirements = (takeoff_thrust, takeoff_mass);
        }
        item electric_pushers_waterjets : FunctionDesign {
            ref item :>> solves = take_off_thrust;
            ref item :>> requiresComponents = propulsion;
            attribute :>> expectedPerformance = 1.0;
        }

        /* Function requirements, bound to metrics --------------------------------------------- */
        item link_latency : FunctionRequirement {
            doc /* R1 latency <= 200 ms */
            ref item :>> constrains = communication_with_gcs;
            attribute :>> metricName = "rtt_ms";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 200.0;
        }
        item link_rssi : FunctionRequirement {
            doc /* R2 normalised RSSI >= 20 % */
            ref item :>> constrains = communication_with_gcs;
            attribute :>> metricName = "rssi_percent";
            attribute :>> comparison = ComparisonKind::AT_LEAST;
            attribute :>> threshold = 20.0;
        }
        item link_timeout : FunctionRequirement {
            doc /* R3 time without connection <= 10 s */
            ref item :>> constrains = communication_with_gcs;
            attribute :>> metricName = "time_without_link_s";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 10.0;
        }
        item gnss_quality : FunctionRequirement {
            ref item :>> constrains = global_localisation;
            attribute :>> metricName = "gnss_hdop";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 2.5;
        }
        item detection_vs_stopping : FunctionRequirement {
            ref item :>> constrains = obstacle_detection;
            attribute :>> metricName = "detection_margin_m";
            attribute :>> comparison = ComparisonKind::AT_LEAST;
            attribute :>> threshold = 0.0;
            attribute :>> phases = FlightPhaseKind::CRUISE;
        }
        item takeoff_thrust : FunctionRequirement {
            ref item :>> constrains = take_off_thrust;
            attribute :>> metricName = "thrust_margin_n";
            attribute :>> comparison = ComparisonKind::AT_LEAST;
            attribute :>> threshold = 0.0;
            attribute :>> phases = (FlightPhaseKind::HUMP, FlightPhaseKind::TAKEOFF);
        }
        item takeoff_mass : FunctionRequirement {
            ref item :>> constrains = take_off_thrust;
            attribute :>> metricName = "takeoff_mass_margin_kg";
            attribute :>> comparison = ComparisonKind::AT_LEAST;
            attribute :>> threshold = 0.0;
            attribute :>> phases = (FlightPhaseKind::GROUND, FlightPhaseKind::HUMP, FlightPhaseKind::TAKEOFF);
        }
        item energy_reserve : FunctionRequirement {
            attribute :>> metricName = "energy_margin_wh";
            attribute :>> comparison = ComparisonKind::AT_LEAST;
            attribute :>> threshold = 0.0;
            attribute :>> predicted = true;
        }
        item sea_state_destination : FunctionRequirement {
            attribute :>> metricName = "predicted_wave_height_destination_m";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 0.5;
            attribute :>> predicted = true;
        }
        item gnss_drift : FunctionRequirement {
            attribute :>> metricName = "predicted_drift_m";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 25.0;
            attribute :>> predicted = true;
        }

        /* FCS failsafes as known behaviours (SA-11) ------------------------------------------- */
        item gcs_link_loss : FcsFailsafe {
            doc /* ArduPilot GCS failsafe: return to launch after FS_LONG_TIMEOUT without GCS heartbeat (illustrative value, TBD-18) */
            attribute :>> failsafeName = "FS_GCS";
            attribute :>> trigger = "no GCS heartbeat (FS_GCS_ENABLE)";
            attribute :>> timeoutS = 30.0;
            attribute :>> failsafeAction = "RTL";
            ref item :>> watches = link_timeout;
        }
        item battery_low : FcsFailsafe {
            doc /* ArduPilot battery failsafe: low battery for BATT_LOW_TIMER (illustrative value, TBD-18) */
            attribute :>> failsafeName = "BATT_FS_LOW_ACT";
            attribute :>> trigger = "state of charge below battery_failsafe_soc for BATT_LOW_TIMER";
            attribute :>> timeoutS = 10.0;
            attribute :>> failsafeAction = "RTL";
            ref item :>> watches = energy_reserve;
        }

        /* Objectives with fallbacks ----------------------------------------------------------- */
        item reach_destination : Objective {
            ref item :>> isEnabledBy = (global_localisation, waypoint_guidance, energy_supply);
            ref item :>> requirements = (energy_reserve, sea_state_destination, gnss_drift);
            ref item :>> isAlignedWith = (mission_completion, timeliness);
            ref item :>> fallbacks = (return_to_last_connected_waypoint, land_in_place, return_to_launch, land_at_safe_location);
        }
        item hold_ige_altitude : Objective {
            ref item :>> isEnabledBy = height_above_surface_estimation;
            ref item :>> isAlignedWith = safety;
            attribute :>> phases = (FlightPhaseKind::TAKEOFF, FlightPhaseKind::CRUISE, FlightPhaseKind::LANDING);
        }
        item avoid_collision : Objective {
            ref item :>> isEnabledBy = (obstacle_detection, target_tracking);
            ref item :>> isAlignedWith = safety;
        }
        item supervised_operation : Objective {
            ref item :>> isEnabledBy = communication_with_gcs;
            ref item :>> isAlignedWith = safety;
        }
        item take_off : Objective {
            ref item :>> isEnabledBy = take_off_thrust;
            ref item :>> isAlignedWith = (mission_completion, safety);
            attribute :>> phases = (FlightPhaseKind::HUMP, FlightPhaseKind::TAKEOFF);
        }
        item land_in_place : Objective {
            ref item :>> isEnabledBy = height_above_surface_estimation;
            ref item :>> isAlignedWith = safety;
            attribute :>> isFallback = true;
        }
        item return_to_last_connected_waypoint : Objective {
            ref item :>> isEnabledBy = (global_localisation, waypoint_guidance);
            ref item :>> isAlignedWith = safety;
            attribute :>> isFallback = true;
        }
        item return_to_launch : Objective {
            ref item :>> isEnabledBy = (global_localisation, waypoint_guidance, energy_supply);
            ref item :>> isAlignedWith = safety;
            attribute :>> isFallback = true;
        }
        item land_at_safe_location : Objective {
            ref item :>> isEnabledBy = (global_localisation, waypoint_guidance);
            ref item :>> isAlignedWith = safety;
            attribute :>> isFallback = true;
        }

        /* Anticipation parameters ------------------------------------------------------------- */
        item parameters {
            attribute component_timeout_s : Real = 2.0;
            attribute battery_capacity_wh : Real = 6000.0;
            attribute energy_reserve_fraction : Real = 0.2;
            attribute craft_mass_kg : Real = 91.1;
            attribute power_p0_w : Real = 1500.0;
            attribute power_k_drag : Real = 2.2;
            attribute power_k_wind : Real = 25.0;
            attribute takeoff_thrust_per_kg_n : Real = 3.3;
            attribute max_takeoff_mass_kg : Real = 95.0;
            attribute takeoff_power_w : Real = 22000.0;
            attribute takeoff_duration_s : Real = 25.0;
            attribute landing_power_w : Real = 4000.0;
            attribute landing_duration_s : Real = 30.0;
            attribute avoidance_power_factor : Real = 1.6;
            attribute avoidance_duration_s : Real = 15.0;
            attribute deceleration_mps2 : Real = 1.5;
            attribute reaction_time_s : Real = 2.0;
            attribute gnss_drift_rate_mps : Real = 0.15;
            attribute ige_landing_wave_limit_m : Real = 0.5;
            attribute max_return_distance_m : Real = 3000.0;
            attribute sheltered_route_available : Boolean = true;
            attribute battery_failsafe_soc : Real = 0.15;
            attribute colreg_min_detection_quality : Real = 0.6;
        }

        /* Phase roles: synonyms of the generic IDLE, OPERATING, COMPLETED --------------------- */
        item phaseRoles {
            attribute GROUND : PhaseRoleKind = PhaseRoleKind::IDLE;
            attribute LANDED : PhaseRoleKind = PhaseRoleKind::COMPLETED;
        }

        /* Catalogue of verified adaptations (P-3) --------------------------------------------- */
        item a1_catalogue : Catalogue {
            attribute :>> releaseTag = "3.0.0";

            item power_cycle_altimeter : Adaptation {
                attribute :>> adaptationId = "power_cycle_altimeter";
                attribute :>> kind = AdaptationKind::POWER_CYCLE_NODE;
                attribute :>> target = AdaptationTargetKind::HARDWARE;
                attribute :>> requiredLevel = AuthorityLevel::L4;
                ref item :>> switchesComponent = laser_altimeter;
                attribute :>> aigNode = "aig_node_altimeter";
                ref item :>> onComponentUnavailable = laser_altimeter;
                attribute :>> priority = 10;
                attribute :>> maxAttempts = 1;
                attribute :>> settleTime = 4.0;
                attribute :>> preApprovable = true;
                attribute :>> reason = "power-cycle the altimeter node through the AiG network before substituting the estimator (C-18)";
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item switch_height_estimator : Adaptation {
                attribute :>> adaptationId = "switch_height_estimator";
                attribute :>> kind = AdaptationKind::SUBSTITUTE_FUNCTION_DESIGN;
                attribute :>> target = AdaptationTargetKind::STACK;
                attribute :>> requiredLevel = AuthorityLevel::L3;
                ref item :>> adaptsFunction = height_above_surface_estimation;
                ref item :>> onFunctionStatus = height_above_surface_estimation;
                attribute :>> priority = 5;
                attribute :>> preApprovable = true;
                attribute :>> reason = "activate the best available alternative height estimator (AD-04)";
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::DECREASED; }
            }

            item reweight_detection_fusion : Adaptation {
                attribute :>> adaptationId = "reweight_detection_fusion";
                attribute :>> kind = AdaptationKind::REWEIGHT_FUSION;
                attribute :>> target = AdaptationTargetKind::STACK;
                attribute :>> requiredLevel = AuthorityLevel::L3;
                ref item :>> adaptsFunction = obstacle_detection;
                ref item :>> appliesTo = detection_radar_ir;
                attribute :>> parametersJson = "{\"fusion_weights\": {\"radar\": 0.55, \"ir\": 0.3, \"lidar\": 0.1, \"eo\": 0.05}}";
                ref item :>> onFunctionStatus = obstacle_detection;
                ref item :>> onRequirementViolated = detection_vs_stopping;
                attribute :>> priority = 6;
                attribute :>> maxAttempts = 1;
                attribute :>> preApprovable = true;
                attribute :>> reason = "re-weight detection fusion towards RADAR and thermal camera (AD-05)";
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item reduce_cruise_speed : Adaptation {
                attribute :>> adaptationId = "reduce_cruise_speed";
                attribute :>> kind = AdaptationKind::SET_PARAMETERS;
                attribute :>> target = AdaptationTargetKind::MISSION;
                attribute :>> requiredLevel = AuthorityLevel::L5;
                attribute :>> parametersJson = "{\"cruise_speed_factor\": 0.7}";
                ref item :>> onRequirementViolated = (link_latency, link_rssi, detection_vs_stopping);
                attribute :>> priority = 3;
                attribute :>> maxAttempts = 1;
                attribute :>> reason = "apply more conservative flight parameters (AD-06, AD-12)";
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
                item vc_timeliness : ValueChange { ref item :>> affectedValue = timeliness; attribute :>> change = ValueChangeKind::DECREASED; }
            }

            item set_objective_return_to_last_link : Adaptation {
                attribute :>> adaptationId = "set_objective_return_to_last_link";
                attribute :>> kind = AdaptationKind::CHANGE_OBJECTIVE;
                attribute :>> target = AdaptationTargetKind::MISSION;
                attribute :>> requiredLevel = AuthorityLevel::L5;
                ref item :>> setsObjective = return_to_last_connected_waypoint;
                ref item :>> onRequirementViolated = link_timeout;
                attribute :>> requiresPredicates = "return_last_link_feasible";
                attribute :>> preferIfPredicates = "return_last_link_preferred";
                attribute :>> priority = 8;
                attribute :>> reason = "return to the last waypoint where the link was available, then land or loiter (AD-07)";
                item vc_mission_completion : ValueChange { ref item :>> affectedValue = mission_completion; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item set_objective_land_in_place : Adaptation {
                attribute :>> adaptationId = "set_objective_land_in_place";
                attribute :>> kind = AdaptationKind::CHANGE_OBJECTIVE;
                attribute :>> target = AdaptationTargetKind::MISSION;
                attribute :>> requiredLevel = AuthorityLevel::L5;
                ref item :>> setsObjective = land_in_place;
                ref item :>> onRequirementViolated = link_timeout;
                attribute :>> requiresPredicates = "landing_sea_state_ok";
                attribute :>> preferIfPredicates = "land_in_place_preferred";
                attribute :>> priority = 8;
                attribute :>> reason = "immediate water landing, wait for the link or recovery (AD-07)";
                item vc_mission_completion : ValueChange { ref item :>> affectedValue = mission_completion; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_timeliness : ValueChange { ref item :>> affectedValue = timeliness; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item set_objective_return_to_launch : Adaptation {
                attribute :>> adaptationId = "set_objective_return_to_launch";
                attribute :>> kind = AdaptationKind::CHANGE_OBJECTIVE;
                attribute :>> target = AdaptationTargetKind::MISSION;
                attribute :>> requiredLevel = AuthorityLevel::L5;
                ref item :>> setsObjective = return_to_launch;
                ref item :>> onRequirementViolated = (energy_reserve, gnss_drift, sea_state_destination);
                attribute :>> requiresPredicates = "rtl_feasible";
                attribute :>> priority = 7;
                attribute :>> reason = "return to launch (AD-08, S4, S6)";
                item vc_mission_completion : ValueChange { ref item :>> affectedValue = mission_completion; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item set_objective_land_at_safe_location : Adaptation {
                attribute :>> adaptationId = "set_objective_land_at_safe_location";
                attribute :>> kind = AdaptationKind::CHANGE_OBJECTIVE;
                attribute :>> target = AdaptationTargetKind::MISSION;
                attribute :>> requiredLevel = AuthorityLevel::L5;
                ref item :>> setsObjective = land_at_safe_location;
                ref item :>> onRequirementViolated = energy_reserve;
                attribute :>> requiresPredicates = "landing_sea_state_ok";
                attribute :>> priority = 6;
                attribute :>> reason = "land at a nearby safe location when RTL is not feasible (AD-08)";
                item vc_mission_completion : ValueChange { ref item :>> affectedValue = mission_completion; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_timeliness : ValueChange { ref item :>> affectedValue = timeliness; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item request_replan_sheltered : Adaptation {
                attribute :>> adaptationId = "request_replan_sheltered";
                attribute :>> kind = AdaptationKind::REQUEST_REPLAN;
                attribute :>> target = AdaptationTargetKind::MISSION;
                attribute :>> requiredLevel = AuthorityLevel::L5;
                attribute :>> argument = "sheltered_route";
                ref item :>> onRequirementViolated = sea_state_destination;
                attribute :>> requiresPredicates = "sheltered_route_available";
                attribute :>> priority = 8;
                attribute :>> reason = "re-plan via sheltered water (S6)";
                item vc_timeliness : ValueChange { ref item :>> affectedValue = timeliness; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
                item vc_mission_completion : ValueChange { ref item :>> affectedValue = mission_completion; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item recommend_abort_takeoff : Adaptation {
                attribute :>> adaptationId = "recommend_abort_takeoff";
                attribute :>> kind = AdaptationKind::RECOMMEND;
                attribute :>> target = AdaptationTargetKind::PEOPLE;
                attribute :>> requiredLevel = AuthorityLevel::L2;
                attribute :>> argument = "abort take-off (thrust below the value needed at the current mass)";
                ref item :>> onRequirementViolated = takeoff_thrust;
                attribute :>> priority = 1;
                attribute :>> reason = "recommendation only; no adaptation exists in the catalogue (P-7, S7)";
                item vc_mission_completion : ValueChange { ref item :>> affectedValue = mission_completion; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item recommend_reduce_payload : Adaptation {
                attribute :>> adaptationId = "recommend_reduce_payload";
                attribute :>> kind = AdaptationKind::RECOMMEND;
                attribute :>> target = AdaptationTargetKind::PEOPLE;
                attribute :>> requiredLevel = AuthorityLevel::L2;
                attribute :>> argument = "reduce the payload before take-off (take-off mass above the cleared limit)";
                ref item :>> onRequirementViolated = takeoff_mass;
                attribute :>> priority = 1;
                attribute :>> reason = "recommendation only; the payload is changed on the ground by the crew (P-7, S19)";
                item vc_mission_completion : ValueChange { ref item :>> affectedValue = mission_completion; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item fms_failover : Adaptation {
                attribute :>> adaptationId = "fms_failover";
                attribute :>> kind = AdaptationKind::FMS_FAILOVER;
                attribute :>> target = AdaptationTargetKind::STACK;
                attribute :>> requiredLevel = AuthorityLevel::L3;
                attribute :>> parametersJson = "{\"host\": \"secondary_computer\", \"nodes\": [\"ekf_localisation_node\", \"local_planner_node\", \"fusion_tracker_node\"]}";
                ref item :>> onComponentUnavailable = primary_computer;
                attribute :>> priority = 9;
                attribute :>> maxAttempts = 1;
                attribute :>> settleTime = 4.0;
                attribute :>> preApprovable = true;
                attribute :>> reason = "start the essential FMS nodes on the secondary companion computer after loss of the primary (AD-14, S18)";
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
                item vc_energy_efficiency : ValueChange { ref item :>> affectedValue = energy_efficiency; attribute :>> change = ValueChangeKind::DECREASED; }
            }

            item power_cycle_primary : Adaptation {
                attribute :>> adaptationId = "power_cycle_primary";
                attribute :>> kind = AdaptationKind::POWER_CYCLE_NODE;
                attribute :>> target = AdaptationTargetKind::HARDWARE;
                attribute :>> requiredLevel = AuthorityLevel::L4;
                ref item :>> switchesComponent = primary_computer;
                attribute :>> aigNode = "aig_node_fms_primary";
                ref item :>> onComponentUnavailable = primary_computer;
                attribute :>> priority = 4;
                attribute :>> maxAttempts = 1;
                attribute :>> settleTime = 20.0;
                attribute :>> preApprovable = true;
                attribute :>> reason = "power-cycle the primary companion computer through the AiG network; if it recovers, nodes can migrate back (S18, C-18)";
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }
        }
    }
}
