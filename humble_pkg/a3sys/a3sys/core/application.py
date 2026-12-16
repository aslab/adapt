# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3 b observers, anticipator, effectors; P-2, P-3; AN-10; DP-01)
#           SysML A3SysArchitecture::Core::Application (application interface)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""The application interface: what each supervised system adds to the generic A3Sys core.

A3Sys is generic: the self-model, the metacontroller, the authority manager and the effect-point
guards are the same for every system. Three things are not, and an application supplies them:

  observation     how the system's own signals become observations of the self-model
                  (component health, metrics, mission and environment state);
  evaluation      how the system's state is projected and evaluated: derived and predicted
                  metrics, the predicates used by the catalogue, trajectory validation,
                  readiness figures and system-specific services (e.g. power demand);
  reconfiguration how an adaptation reaches the system: the transports behind the effect
                  points (stack reconfiguration, node power, mission command path).

An application is a subclass of Application in its own package (A-1: a3sys_airship), named in
the deployment configuration (`application: package.module:Class`). The ROS part (input
subscriptions, services, effector transports) is a separate adapter named by `ros_adapter`
(see a3sys.ros.application), so that this module and the core stay free of ROS.
"""
import importlib
from typing import Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple


class Evaluation(NamedTuple):
    """Output of the evaluation of one cycle."""

    derived: Dict[str, float]          # metrics computed by the application (observed or predicted)
    predicates: Dict[str, bool]        # names used by requiresPredicates / preferIfPredicates
    anticipations: List[dict]          # records: name, subject, predicted, threshold, horizon_s, threat, detail


class ApplicationError(Exception):
    """The application named in the deployment configuration cannot be loaded: A3Sys refuses to start."""


class Application:
    """Generic application: no application-specific observation, evaluation or effectors.

    It is enough to run A3Sys on a system whose signals are all generic (diagnostics, metrics
    published as diagnostic values, mission objective and phase) and whose adaptations need no
    predicates. Applications override the hooks they need.
    """

    name = 'generic'

    def __init__(self, model, config):
        self.model = model
        self.config = config
        self.observers = None
        self.log: Callable[[str, dict], None] = lambda category, payload: None   # set by the core

    # ----------------------------------------------------------------------- observation
    def bind(self, observers) -> None:
        """Called once by the core with the generic observers (a3sys.core.selfmodel.Observers).

        Application-specific observation methods write through them: component_seen,
        set_metrics, power_nodes, environment, mission and app_state.
        """
        self.observers = observers

    # ------------------------------------------------------------------------ evaluation
    def evaluate(self, observations) -> Evaluation:
        """Derived metrics, predicates and anticipation records for one cycle (T7.3)."""
        return Evaluation({}, {}, [])

    def validate_trajectory(self, xs: Sequence[float], ys: Sequence[float], speed_mps: float,
                            situation, observations) -> Optional[Tuple[bool, str, List[str]]]:
        """Trajectory validation for guidance (S15): (valid, binding constraint, reasons), or None
        if the application does not provide it."""
        return None

    def readiness(self, situation, metrics: Dict[str, float]) -> dict:
        """Application figures added to the pre-mission readiness report (S1)."""
        return {}

    def key_metrics(self) -> Sequence[str]:
        """Metrics shown by the console next to the situation (e.g. energy margin)."""
        return ()

    def hard_constraint_inputs(self, assembly, situation, observations,
                               evaluation) -> Tuple[Optional[bool], Optional[bool]]:
        """The two inputs of HardConstraintsSatisfied that the self-model alone cannot decide
        (P-3): (conflicts with the crew or an FCS failsafe, degrades COLREG compliance or crew
        awareness). None means it cannot be established, which counts as violated.

        Generic rule for the first: when the model declares FCS failsafes and the evaluation
        anticipates them (records named 'failsafe:<name>' with the time to fire in 'predicted'
        and 'active' while it acts), the assembly conflicts if a failsafe is acting or would fire
        before the assembly settles (AN-10). The second is application knowledge: None here, so
        an application must state it before any NOT-VERIFIED assembly can be selected.
        """
        anticipations = getattr(evaluation, 'anticipations', None)
        if anticipations is None:
            anticipations = evaluation[2] if len(evaluation) > 2 else []
        predicates = getattr(evaluation, 'predicates', None)
        if predicates is None:
            predicates = evaluation[1] if len(evaluation) > 1 else {}
        conflicts = None
        if self.model.failsafes:
            records = [a for a in anticipations if str(a.get('name', '')).startswith('failsafe:')]
            if records:
                conflicts = bool(predicates.get('fcs_failsafe_active', False)) or any(
                    a.get('active') or float(a.get('predicted', float('inf'))) <= float(assembly.settle_s)
                    for a in records)
        return conflicts, None

    def default_fallback_objective(self) -> str:
        """Objective used by the S13 defective-decision fault injection: the first fallback."""
        for name, spec in self.model.objectives.items():
            if spec.get('fallback'):
                return name
        return next(iter(self.model.objectives), '')

    # ------------------------------------------------------------------- reconfiguration
    def transports(self) -> Dict[str, Dict[str, Callable]]:
        """Transports of the effect points, by effect point (logger, console, advisory, gcs,
        reconfig, hardware, objective; reconfig also carries migrate_active and migrate_shadow). Those given here take precedence over the transports
        passed to the core; in ROS the adapter provides them instead."""
        return {}


def load_class(spec: str, kind: str = 'application'):
    """Import 'package.module:Class'."""
    module_name, _, class_name = spec.partition(':')
    if not module_name or not class_name:
        raise ApplicationError(f'{kind} {spec!r}: expected package.module:Class')
    try:
        module = importlib.import_module(module_name)
    except ImportError as exc:
        raise ApplicationError(f'{kind} {spec!r}: cannot import {module_name} ({exc})') from exc
    try:
        return getattr(module, class_name)
    except AttributeError as exc:
        raise ApplicationError(f'{kind} {spec!r}: {module_name} has no {class_name}') from exc


def load_application(spec: str, model, config) -> Application:
    """The application of the deployment configuration, or the generic one if none is named."""
    if not spec:
        return Application(model, config)
    cls = load_class(spec)
    if not (isinstance(cls, type) and issubclass(cls, Application)):
        raise ApplicationError(f'application {spec!r} is not a subclass of a3sys.core.application.Application')
    return cls(model, config)
