/*
 * ===========================================================================================
 * ASLab - Autonomous Systems Laboratory
 * Universidad Politecnica de Madrid (UPM)
 * -------------------------------------------------------------------------------------------
 * Project : AIRSHIP - Autonomous Flying Ships for Inter-Island and Inland Waters Transport
 *           Horizon Europe GA 101096487, tasks T7.2 and T7.3
 * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System
 * Model   : SysML v2 system model, version 3.0 (2026-12-12)
 * File    : A3SysConcerns.sysml - package A3SysConcerns
 * Baseline: A3Sys OpsCon v3.0 (doc/OpsCon/A3Sys_OpsCon_v2.md), sections 3.5, 5.5
 * Repo    : https://github.com/aslab/airship_a3sys
 * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
 * ===========================================================================================
 */

package A3SysConcerns {
    doc
    /*
     * Stakeholders of A3Sys and their concerns, following the ISO/IEC/IEEE 42010 conventions
     * supported by SysML v2. Stakeholders are the user classes and other involved personnel of
     * OpsCon v3.0 (Tables 3 and 12, section 5.5.4). Concerns are framed by the requirements in
     * A3SysRequirements and by the viewpoints in A3SysViews.
     */

    package Stakeholders {
        doc /* Stakeholders with interests in, or concerns relative to, A3Sys (OpsCon 5.5). 
         *
         * The stakeholders and users listed here are those of the A-1 operation in the OpsCon.
         * The actual stakeholders and users of A3Sys may indeed be more, because A3Sys targets a
         * wider community than the AIRSHIP A-1 campaign: other WIG craft, other operators and
         * other autonomous systems built on SysSelf.
         */

        abstract part def Stakeholder {
            doc /* An entity with interests in, or concerns relative to, a system. */
        }

        /* Flight crew (D3.3 section 6.1) ---------------------------------------------------- */

        part def MissionDirector :> Stakeholder {
            doc
            /*
             * MD. Approves mission plans and risk levels; final go/no-go. Receives the A3Sys
             * readiness report; decides the A3Sys authority ceiling for each A-1 campaign.
             */
        }
        part def MissionCommander :> Stakeholder {
            doc
            /*
             * MC. Runs the mission; vessel commander at sea. Receives A3Sys findings from the C2O
             * (L2 and above) and at debriefs; may order A3Sys to be lowered or disabled.
             */
        }
        part def RemotePilotInCommand :> Stakeholder {
            doc
            /*
             * RPIC. Flies all phases and handles manual reversion. Receives no A3Sys information
             * directly; A3Sys never overrides, delays or masks an RPIC command (P-2).
             */
        }
        part def C2Operator :> Stakeholder {
            doc
            /*
             * C2O, the A3Sys operator if A3Sys-C is deployed. Uses the A3Sys Control Console (never
             * fault injection, CO-12): sets the level within the ceiling, confirms L4 adaptations,
             * lowers or disables A3Sys on request, relays findings to the MC.
             */
        }
        part def SafetyObserver :> Stakeholder {
            doc /* SO. Monitors traffic and hazards; calls stop/hold. May call Abort; A3Sys findings never replace it. */
        }

        /* Engineering ----------------------------------------------------------------------- */

        part def AutonomyDeveloper :> Stakeholder {
            doc
            /*
             * Developers of the GNC and perception software (UL, INESC TEC, UPM). Provide
             * component descriptions, function designs, alternatives and interface definitions;
             * run their scenarios on A3Sys-M.
             */
        }
        part def A3SysDeveloper :> Stakeholder {
            doc /* ASLab-UPM developers and knowledge engineers of A3Sys (T7.2, T7.3). */
        }
        part def Evaluator :> Stakeholder {
            doc /* Data analyst / evaluator. Runs L0 replays and compares A3Sys decisions with crew actions and outcomes. */
        }
        part def ReleaseManager :> Stakeholder {
            doc /* Maintainer / release manager. Keeps self-model, catalogue, mockups and deployment configurations consistent and under configuration control. */
        }
        part def PowerSystemDesigner :> Stakeholder {
            doc /* Designers of the propulsion DC microgrid (T4.1, T4.2). Receive power-demand estimates (T7.3.2). */
        }
        part def IntegrationPartner :> Stakeholder {
            doc
            /*
             * Partners whose subsystems A3Sys observes or integrates with: TAU (airframe,
             * avionics, AiG, FCS, test programme), UL (GNC), INESC TEC (perception, sense and
             * avoid), UPM (control, SIL/HIL, situational awareness), Trisolaris (T5.4). The A3Sys
             * team models their components from the deliverables (AS-03); they may review them.
             */
        }

        /* Other involved personnel ---------------------------------------------------------- */

        part def MaritimeAuthority :> Stakeholder {
            doc
            /*
             * Traficom (Finnish Transport and Communications Agency) for A-1 operation; IMO WIG
             * guidelines (MSC.1/Circ.1592) and COLREG apply. If A3Sys-C is deployed, needs assurance
             * that A3Sys does not alter the authorised arrangement and that its ceiling is enforced.
             */
        }
        part def Reviewer :> Stakeholder {
            doc /* European Commission (Horizon Europe), project officer and experts: coverage of the grant agreement, evidence. */
        }
        part def FutureWigOperator :> Stakeholder {
            doc /* Future WIG operators, class societies and regulators: explainability and controllable authority of self-adaptive autonomy. */
        }
    }

    private import Stakeholders::*;

    /* ---------------------------------------------------------------------------------------- */
    /* Concern definitions                                                                       */
    /* ---------------------------------------------------------------------------------------- */

    concern def OperationalSafety {
        doc /* A3Sys never reduces the safety of the current operations, whatever authority level is in use (O-4). */
        subject system;
        stakeholder md : MissionDirector;
        stakeholder mc : MissionCommander;
        stakeholder authority : MaritimeAuthority;
    }

    concern def HumanAuthority {
        doc /* Human authority is never reduced: RPIC commands, Abort calls and FCS failsafes always prevail (P-2). */
        subject system;
        stakeholder rpic : RemotePilotInCommand;
        stakeholder mc : MissionCommander;
        stakeholder so : SafetyObserver;
    }

    concern def AuthorityControl {
        doc
        /*
         * The authority A3Sys actually uses is explicit, bounded by a ceiling, enforced at every
         * effect point and conspicuous to the crew (P-1, P-8, P-9, P-10).
         */
        subject system;
        stakeholder md : MissionDirector;
        stakeholder c2o : C2Operator;
        stakeholder authority : MaritimeAuthority;
    }

    concern def MissionAchievement {
        doc /* Mission goals are achieved, or degraded gracefully, whenever safely possible. */
        subject system;
        stakeholder mc : MissionCommander;
        stakeholder future : FutureWigOperator;
    }

    concern def SelfAwareness {
        doc /* The craft knows the state of its components and how well they fulfil their functions (DoA T7.2). */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder c2o : C2Operator;
    }

    concern def Anticipation {
        doc /* The craft projects the states of itself and the environment and foresees mission-level degradations (DoA T7.3). */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder mc : MissionCommander;
    }

    concern def Adaptation {
        doc /* The craft adapts its configuration or objectives to preserve value (DoA T7.3.3, concept). */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder c2o : C2Operator;
    }

    concern def Explainability {
        doc /* Every assessment and decision is traceable to model facts and reported in mission and stakeholder-value terms. */
        subject system;
        stakeholder c2o : C2Operator;
        stakeholder evaluator : Evaluator;
        stakeholder future : FutureWigOperator;
    }

    concern def OperatorWorkload {
        doc /* A3Sys information must not degrade situational awareness or COLREG compliance, nor distract the RPIC (CO-06). */
        subject system;
        stakeholder rpic : RemotePilotInCommand;
        stakeholder mc : MissionCommander;
    }

    concern def Interoperability {
        doc /* A3Sys integrates with the FMS, FCS, GCS and T5.4 interface only through defined ROS 2 interfaces (CO-02). */
        subject system;
        stakeholder partner : IntegrationPartner;
        stakeholder dev : A3SysDeveloper;
    }

    concern def IndependentDevelopment {
        doc /* A3Sys is developed, tested and released independently of the other AIRSHIP elements (CO-07). */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder partner : IntegrationPartner;
        stakeholder rm : ReleaseManager;
    }

    concern def Openness {
        doc /* Only open-source third-party software; new code in Python unless another language is required (CO-08, CO-09). */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder agency : Reviewer;
    }

    concern def ComputationalFeasibility {
        doc /* A3Sys runs on the FMS (Jetson Orin) within an agreed budget, without affecting the timing of the autonomy stack (AS-01). */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder partner : IntegrationPartner;
    }

    concern def ModelTraceability {
        doc /* The self-model is derived from the engineering models; requirements trace to the grant agreement and the OpsCon. */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder agency : Reviewer;
    }

    concern def GrantCoverage {
        doc /* Every A3 provision of the grant agreement is covered by the A3Sys package (OpsCon Appendix D). */
        subject system;
        stakeholder agency : Reviewer;
        stakeholder dev : A3SysDeveloper;
    }

    concern def Testability {
        doc /* A3Sys is verifiable on A3Sys-M (laptop, CI) and A3Sys-S with fault injection, on the HIL/ironbird bench and A-1 if deployed, and replayable at L0, including the A-1 logs. */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder evaluator : Evaluator;
        stakeholder agency : Reviewer;
    }

    concern def Deployability {
        doc /* The same package deploys as A3Sys-M, A3Sys-S and A3Sys-C with all L0-L5 capabilities. */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder partner : IntegrationPartner;
        stakeholder rm : ReleaseManager;
    }

    concern def SystemBreakdown {
        doc /* Which parts make up A3Sys and the systems it runs over, and how they are interconnected. */
        subject system;
        stakeholder dev : A3SysDeveloper;
        stakeholder partner : IntegrationPartner;
    }

    concern def PowerDemand {
        doc /* Power needed in critical WIG mission phases, for sizing the DC microgrid (T7.3.2). */
        subject system;
        stakeholder designer : PowerSystemDesigner;
    }

    /* ---------------------------------------------------------------------------------------- */
    /* Concern usages (framed by viewpoints and requirements)                                    */
    /* ---------------------------------------------------------------------------------------- */

    concern safety : OperationalSafety;
    concern humanAuthority : HumanAuthority;
    concern authorityControl : AuthorityControl;
    concern missionAchievement : MissionAchievement;
    concern selfAwareness : SelfAwareness;
    concern anticipation : Anticipation;
    concern adaptation : Adaptation;
    concern explainability : Explainability;
    concern operatorWorkload : OperatorWorkload;
    concern interoperability : Interoperability;
    concern independentDevelopment : IndependentDevelopment;
    concern openness : Openness;
    concern computationalFeasibility : ComputationalFeasibility;
    concern modelTraceability : ModelTraceability;
    concern grantCoverage : GrantCoverage;
    concern testability : Testability;
    concern deployability : Deployability;
    concern systemBreakdown : SystemBreakdown;
    concern powerDemand : PowerDemand;
}
