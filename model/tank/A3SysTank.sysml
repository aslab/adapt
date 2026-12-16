/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
 * Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * File    : A3SysTank.sysml - package A3SysTank
 * Role    : A3Sys applied to Tank: the generic A3Sys model plus the application-
 *           specific content, source of the A3Sys self-model configuration items (SA-02).
 * Layout  : canonical layout of lyrical_pkg/tools/yaml2sysml.py. Edit by hand in the same
 *           style, or through yaml2sysml.py proposals; then run sysml2yaml.py (A3Sys 09).
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */
package A3SysTank {
    doc
    /*
     * A3Sys applied to Tank: the generic A3Sys model (package A3Sys) together with the
     * application-specific content of the system, written with the concepts of
     * A3SysMetamodel: its mission phases and its application model, the source of the A3Sys
     * self-model configuration items (SA-02). To apply A3Sys to another system, write another
     * package like this one (A3Sys 09).
     */

    public import A3Sys;
    private import ScalarValues::*;
    private import A3SysMetamodel::*;

    enum def TankPhaseKind :> MissionPhaseKind {
        doc /* Mission phases of the system. */
        SETTLING;
        REGULATING;
        SAFE_HOLD;
    }

    item def TankApplicationModel :> ApplicationModel {
        doc
        /*
         * Application model: the system-specific content of the A3Sys self-model
         * (components, functions and designs, requirements, objectives, values, anticipation
         * parameters and the catalogue of verified adaptations). It is the source of the
         * configuration items tank_application_model.yaml and tank_catalogue.yaml, which
         * lyrical_pkg/tools/sysml2yaml.py generates from it (SA-02).
         */
        attribute modelName : String = "tank_application_model";
        attribute modelVersion : String = "1.0.0";

        /* SysSelf value layer: values (weight) and stakeholders ------------------------------- */
        item safety : Value { attribute :>> weight = 1.0; }
        item product_quality : Value { attribute :>> weight = 0.5; }

        item plant_operator : Stakeholder { ref item :>> isInterestedIn = (safety, product_quality); }
        item process_owner : Stakeholder { ref item :>> isInterestedIn = product_quality; }

        /* Components (AIRSHIP metamodel) ------------------------------------------------------ */
        item temperature_sensor : Component { ref item :>> realizes = temperature_sensing; }
        item heater : Component { ref item :>> realizes = heating; }
        item controller_switch : Component;
        item mpc_controller : Component { ref item :>> realizes = temperature_control; }
        item lqr_controller : Component { ref item :>> realizes = temperature_control; }
        item pid_controller : Component { ref item :>> realizes = temperature_control; }

        /* Functions and function designs ------------------------------------------------------ */
        item temperature_sensing : Function {
            ref item :>> designs = probe;
            ref item :>> defaultDesign = probe;
        }
        item probe : FunctionDesign {
            ref item :>> solves = temperature_sensing;
            ref item :>> requiresComponents = temperature_sensor;
            attribute :>> expectedPerformance = 1.0;
        }

        item heating : Function {
            ref item :>> designs = electric_heater;
            ref item :>> defaultDesign = electric_heater;
        }
        item electric_heater : FunctionDesign {
            ref item :>> solves = heating;
            ref item :>> requiresComponents = heater;
            attribute :>> expectedPerformance = 1.0;
        }

        item temperature_control : Function {
            ref item :>> designs = (control_mpc, control_lqr, control_pid);
            ref item :>> defaultDesign = control_mpc;
            ref item :>> requirements = (temperature_tracking, preferred_controller);
        }
        item control_mpc : FunctionDesign {
            ref item :>> solves = temperature_control;
            ref item :>> requiresComponents = (mpc_controller, controller_switch);
            attribute :>> expectedPerformance = 1.0;
        }
        item control_lqr : FunctionDesign {
            ref item :>> solves = temperature_control;
            ref item :>> requiresComponents = (lqr_controller, controller_switch);
            attribute :>> expectedPerformance = 0.8;
        }
        item control_pid : FunctionDesign {
            ref item :>> solves = temperature_control;
            ref item :>> requiresComponents = (pid_controller, controller_switch);
            attribute :>> expectedPerformance = 0.6;
        }

        /* Function requirements, bound to metrics --------------------------------------------- */
        item temperature_tracking : FunctionRequirement {
            doc /* once regulating, the tank stays within 3 C of the set point */
            ref item :>> constrains = temperature_control;
            attribute :>> metricName = "tracking_error_c";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 3.0;
            attribute :>> phases = TankPhaseKind::REGULATING;
        }
        item preferred_controller : FunctionRequirement {
            doc /* no better controller has been healthy for restore_delay_s */
            ref item :>> constrains = temperature_control;
            attribute :>> metricName = "controller_quality_gap";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 0.0;
        }
        item temperature_limit : FunctionRequirement {
            doc /* the tank stays below 90 C (the hardware cutout is at 95 C) */
            attribute :>> metricName = "tank_temperature_c";
            attribute :>> comparison = ComparisonKind::AT_MOST;
            attribute :>> threshold = 90.0;
        }

        /* Objectives with fallbacks ----------------------------------------------------------- */
        item maintain_temperature : Objective {
            ref item :>> isEnabledBy = (temperature_sensing, heating, temperature_control);
            ref item :>> requirements = temperature_limit;
            ref item :>> isAlignedWith = (product_quality, safety);
            ref item :>> fallbacks = safe_hold;
        }
        item safe_hold : Objective {
            ref item :>> isEnabledBy = temperature_sensing;
            ref item :>> isAlignedWith = safety;
            attribute :>> isFallback = true;
        }

        /* Anticipation parameters ------------------------------------------------------------- */
        item parameters {
            attribute component_timeout_s : Real = 2.0;
            attribute restore_delay_s : Real = 10.0;
            attribute prediction_horizon_s : Real = 60.0;
            attribute capacity_j_per_k : Real = 8000.0;
            attribute ua_w_per_k : Real = 30.0;
            attribute ambient_c : Real = 20.0;
            attribute heater_max_w : Real = 3000.0;
        }

        /* Phase roles: synonyms of the generic IDLE, OPERATING, COMPLETED --------------------- */
        item phaseRoles { attribute SAFE_HOLD : PhaseRoleKind = PhaseRoleKind::COMPLETED; }

        /* Catalogue of verified adaptations (P-3) --------------------------------------------- */
        item tank_catalogue : Catalogue {
            attribute :>> releaseTag = "1.0.0";

            item switch_controller : Adaptation {
                attribute :>> adaptationId = "switch_controller";
                attribute :>> kind = AdaptationKind::SUBSTITUTE_FUNCTION_DESIGN;
                attribute :>> target = AdaptationTargetKind::STACK;
                attribute :>> requiredLevel = AuthorityLevel::L3;
                ref item :>> adaptsFunction = temperature_control;
                ref item :>> onFunctionStatus = temperature_control;
                ref item :>> onRequirementViolated = temperature_tracking;
                attribute :>> priority = 10;
                attribute :>> maxAttempts = 1;
                attribute :>> settleTime = 15.0;
                attribute :>> preApprovable = true;
                attribute :>> reason = "hand temperature control to the best usable alternative controller (MPC, then LQR, then PID)";
                item vc_product_quality : ValueChange { ref item :>> affectedValue = product_quality; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item restore_preferred_controller : Adaptation {
                attribute :>> adaptationId = "restore_preferred_controller";
                attribute :>> kind = AdaptationKind::SUBSTITUTE_FUNCTION_DESIGN;
                attribute :>> target = AdaptationTargetKind::STACK;
                attribute :>> requiredLevel = AuthorityLevel::L3;
                ref item :>> adaptsFunction = temperature_control;
                ref item :>> onRequirementViolated = preferred_controller;
                attribute :>> priority = 8;
                attribute :>> maxAttempts = 1;
                attribute :>> settleTime = 15.0;
                attribute :>> preApprovable = true;
                attribute :>> reason = "return to the best controller once it has been healthy for restore_delay_s";
                item vc_product_quality : ValueChange { ref item :>> affectedValue = product_quality; attribute :>> change = ValueChangeKind::INCREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item enter_safe_hold : Adaptation {
                attribute :>> adaptationId = "enter_safe_hold";
                attribute :>> kind = AdaptationKind::CHANGE_OBJECTIVE;
                attribute :>> target = AdaptationTargetKind::MISSION;
                attribute :>> requiredLevel = AuthorityLevel::L5;
                ref item :>> setsObjective = safe_hold;
                ref item :>> onFunctionStatus = (temperature_control, temperature_sensing, heating);
                ref item :>> onRequirementViolated = temperature_limit;
                attribute :>> priority = 5;
                attribute :>> reason = "switch the heater off and hold the tank safe until people intervene";
                item vc_product_quality : ValueChange { ref item :>> affectedValue = product_quality; attribute :>> change = ValueChangeKind::DECREASED; }
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }

            item recommend_controller_repair : Adaptation {
                attribute :>> adaptationId = "recommend_controller_repair";
                attribute :>> kind = AdaptationKind::RECOMMEND;
                attribute :>> target = AdaptationTargetKind::PEOPLE;
                attribute :>> requiredLevel = AuthorityLevel::L2;
                attribute :>> argument = "inspect and restart the failed controller";
                ref item :>> onComponentUnavailable = (mpc_controller, lqr_controller, pid_controller);
                attribute :>> priority = 1;
                attribute :>> reason = "a redundant controller is lost; redundancy is reduced until it is repaired";
                item vc_safety : ValueChange { ref item :>> affectedValue = safety; attribute :>> change = ValueChangeKind::PRESERVED; }
            }
        }
    }
}
