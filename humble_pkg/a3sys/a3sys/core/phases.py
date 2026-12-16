# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (P-6); SysML A3SysMetamodel::PhaseRoleKind, MissionPhaseKind
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Generic phase roles of a mission, independent of the application.

A3Sys reasons about three roles, valid for any supervised system:

* IDLE      - ready and at rest before a run; reconfiguration and level raises allowed (P-6);
* OPERATING - executing a run, in any application-specific phase;
* COMPLETED - the run has ended and the system is at rest again.

The application names its own phases (A-1: GROUND, HUMP, TAKEOFF, CRUISE, LANDING, LANDED) and
maps some of them to roles in ``phase_roles`` of the application model, e.g.
``{GROUND: IDLE, LANDED: COMPLETED}``: these are its synonyms of the generic terms. A phase that
is not mapped is OPERATING. The generic names themselves are always understood.
"""
from typing import Mapping, Optional

IDLE = 'IDLE'
OPERATING = 'OPERATING'
COMPLETED = 'COMPLETED'
PHASE_ROLES = (IDLE, OPERATING, COMPLETED)
UNKNOWN_PHASES = ('UNKNOWN', '')


def phase_role(phase: Optional[str], roles: Mapping[str, str]) -> Optional[str]:
    """The role of `phase`; None if the phase is not reported (UNKNOWN or empty)."""
    phase = str(phase or '')
    if phase in UNKNOWN_PHASES:
        return None
    if phase in PHASE_ROLES:
        return phase
    return roles.get(phase, OPERATING)


def at_rest(phase: Optional[str], roles: Mapping[str, str]) -> bool:
    """IDLE or COMPLETED. An unreported phase counts as at rest, as before (P-6 at start-up)."""
    return phase_role(phase, roles) in (IDLE, COMPLETED, None)


def phase_matches(phase: Optional[str], phases, roles: Mapping[str, str]) -> bool:
    """Whether `phase` is one of `phases`, given either as application phases or as roles."""
    return str(phase or '') in phases or phase_role(phase, roles) in phases
