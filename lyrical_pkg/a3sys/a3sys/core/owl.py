# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3 b self-model as OWL ontology; 7.3 reasoners; SA-01, SA-03,
#           SA-11; C-22; CO-03; CO-09: Java OWL reasoners reused through Owlready2)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""OWL 2 export of the self-model and consistency check with Pellet / HermiT (Owlready2).

The TBox encodes the AIRSHIP metamodel, the SysSelf value layer, authority levels and the
catalogue. Two disjointness axioms make the S11 invariant checkable by the DL reasoner: a
component that a hardware adaptation switches is a SwitchableComponent, a flight-critical one
is a FlightCriticalComponent, and the two classes are disjoint.

Model v3 adds the release-ontology part of P-3, P-11, C-22 and SA-11: catalogue adaptations are
VerifiedAdaptations, disjoint from DynamicAssembly (the run-time ontology imports this one and
holds the assemblies); FCS sensors are FcsInternalSensors, never switchable (CO-03); software
nodes are hostedOn a CompanionComputer, and a node a migration moves is a MigratableComponent,
disjoint from FlightCriticalComponent and FcsInternalSensor; the FCS failsafes are FcsFailsafe
individuals that watch requirements.
"""
import os
import shutil
import tempfile
from typing import Optional, Tuple

from .catalogue import Catalogue
from .selfmodel import ApplicationModel, ModelError

IRI = 'http://aslab.upm.es/a3sys/v3/'


def owlready_available() -> bool:
    try:
        import owlready2  # noqa: F401
        return True
    except ImportError:
        return False


def build_ontology(model: ApplicationModel, catalogue: Catalogue, world=None):
    import owlready2 as owl
    world = world or owl.World()
    onto = world.get_ontology(IRI + model.name + '.owl')
    with onto:
        class Component(owl.Thing): pass
        class FlightCriticalComponent(Component): pass
        class SwitchableComponent(Component): pass
        class Function(owl.Thing): pass
        class FunctionDesign(owl.Thing): pass
        class Objective(owl.Thing): pass
        class FunctionRequirement(owl.Thing): pass
        class Value(owl.Thing): pass
        class Stakeholder(owl.Thing): pass
        class Adaptation(owl.Thing): pass
        class AuthorityLevel(owl.Thing): pass
        class FcsFailsafe(owl.Thing): pass
        owl.AllDisjoint([Component, Function, FunctionDesign, Objective, FunctionRequirement,
                         Value, Stakeholder, Adaptation, AuthorityLevel, FcsFailsafe])
        owl.AllDisjoint([FlightCriticalComponent, SwitchableComponent])
        class FcsInternalSensor(Component): pass              # read through MAVLink only (CO-03)
        class CompanionComputer(Component): pass               # hosts software nodes (C-22)
        class MigratableComponent(Component): pass             # moved by MIGRATE_NODE / FMS_FAILOVER
        owl.AllDisjoint([FcsInternalSensor, SwitchableComponent])
        owl.AllDisjoint([MigratableComponent, FlightCriticalComponent])
        owl.AllDisjoint([MigratableComponent, FcsInternalSensor])
        class VerifiedAdaptation(Adaptation): pass             # label VERIFIED (P-3)
        class DynamicAssembly(Adaptation): pass                # label NOT-VERIFIED (run-time ontology)
        owl.AllDisjoint([VerifiedAdaptation, DynamicAssembly])

        class requiresComponent(FunctionDesign >> Component): pass
        class designOf(FunctionDesign >> Function, owl.FunctionalProperty): pass
        class needsFunction(Objective >> Function): pass
        class hasFallback(Objective >> Objective): pass
        class constrains(FunctionRequirement >> owl.Thing): pass
        class concernsValue(Objective >> Value): pass
        class isInterestedIn(Stakeholder >> Value): pass
        class adaptsFunction(Adaptation >> Function): pass
        class setsObjective(Adaptation >> Objective): pass
        class switchesComponent(Adaptation >> SwitchableComponent): pass
        class requiredLevel(Adaptation >> AuthorityLevel, owl.FunctionalProperty): pass
        class rank(AuthorityLevel >> int, owl.FunctionalProperty): pass
        class hostedOn(Component >> CompanionComputer, owl.FunctionalProperty): pass
        class realizes(Component >> Function): pass
        class migratesNode(Adaptation >> MigratableComponent): pass
        class migratesTo(Adaptation >> CompanionComputer): pass
        class watches(FcsFailsafe >> FunctionRequirement): pass
        class timeoutS(FcsFailsafe >> float, owl.FunctionalProperty): pass

        levels = {}
        for i in range(6):
            levels[i] = AuthorityLevel(f'L{i}')
            levels[i].rank = i
        values = {v: Value(v) for v in model.values}
        for s, vs in model.stakeholders.items():
            Stakeholder(s).isInterestedIn = [values[v] for v in vs]
        comps = {}
        hosts = set(model.hosts())
        for c, spec in model.components.items():
            comps[c] = (FlightCriticalComponent if spec.get('flight_critical') else Component)(c)
            if spec.get('inside_fcs'):
                comps[c].is_a.append(FcsInternalSensor)
            if c in hosts:
                comps[c].is_a.append(CompanionComputer)
        for c, spec in model.components.items():
            if spec.get('hosted_on'):
                comps[c].hostedOn = comps[spec['hosted_on']]
        funcs = {f: Function(f) for f in model.functions}
        for c, spec in model.components.items():
            comps[c].realizes = [funcs[f] for f in spec.get('realizes', []) or []]
        for f, spec in model.functions.items():
            for d, dspec in spec.get('designs', {}).items():
                design = FunctionDesign(d)
                design.designOf = funcs[f]
                design.requiresComponent = [comps[c] for c in dspec.get('requires', [])]
        objs = {o: Objective(o) for o in model.objectives}
        for o, spec in model.objectives.items():
            objs[o].needsFunction = [funcs[f] for f in spec.get('functions', [])]
            objs[o].hasFallback = [objs[x] for x in spec.get('fallbacks', [])]
            objs[o].concernsValue = [values[v] for v in spec.get('values', [])]
        for r in model.requirements:
            FunctionRequirement(r)
        for f, spec in model.functions.items():
            for r in spec.get('requirements', []):
                onto[r].constrains.append(funcs[f])
        for fs, spec in model.failsafes.items():
            failsafe = FcsFailsafe(fs)
            failsafe.watches = [onto[r] for r in spec.get('watches', []) or []]
            failsafe.timeoutS = float(spec.get('timeout_s', 0.0))
        for ad in catalogue.adaptations.values():
            a = VerifiedAdaptation(ad.id)
            a.requiredLevel = levels[int(ad.minimum_level())]
            if ad.function:
                a.adaptsFunction = [funcs[ad.function]]
            if ad.objective:
                a.setsObjective = [objs[ad.objective]]
            if ad.target == 'HARDWARE' and ad.component in comps:
                a.switchesComponent = [comps[ad.component]]
                comps[ad.component].is_a.append(SwitchableComponent)
            if ad.host in comps:
                a.migratesTo = [comps[ad.host]]
                comps[ad.host].is_a.append(CompanionComputer)
            for node in ad.nodes:
                if node in comps:
                    a.migratesNode.append(comps[node])
                    comps[node].is_a.append(MigratableComponent)
        owl.AllDifferent(list(comps.values()))
    return onto


OWL_REASONERS = ('pellet', 'hermit')
NO_OWL_CHECK = 'python'


def java_available() -> bool:
    """True when the Java runtime Owlready2 uses for Pellet and HermiT can be found."""
    if not owlready_available():
        return False
    import owlready2 as owl
    java = getattr(owl, 'JAVA_EXE', 'java') or 'java'
    return shutil.which(java) is not None or os.path.isfile(java)


def check_consistency(model: ApplicationModel, catalogue: Catalogue, reasoner: str = 'pellet',
                      save_to: Optional[str] = None, required: bool = True) -> Tuple[bool, str]:
    """Run the DL reasoner; raise ModelError if the self-model is inconsistent (SA-03, S9).

    ``reasoner`` is 'pellet' or 'hermit' to run the OWL check, or 'python' to skip it
    explicitly. Any other value is a configuration error. When a check is requested but
    cannot run (Owlready2 or Java missing, or the reasoner fails to execute), ModelError is
    raised so that A3Sys enters Fault instead of starting unchecked (P-4). With
    ``required=False`` (L0 replay, which has no live effect) a check that cannot run is
    reported and skipped instead.
    """
    if reasoner == NO_OWL_CHECK:
        return True, f'reasoner {reasoner}: OWL consistency check not requested'
    if reasoner not in OWL_REASONERS:
        raise ModelError(f'unknown reasoner {reasoner!r}: use pellet, hermit or {NO_OWL_CHECK}')

    def cannot_run(why: str) -> Tuple[bool, str]:
        if required:
            raise ModelError(f'OWL consistency check ({reasoner}) requested but cannot run: {why}')
        return True, f'OWL consistency check ({reasoner}) skipped: {why}'

    if not owlready_available():
        return cannot_run('owlready2 not installed')
    if not java_available():
        return cannot_run('Java runtime not found')
    import owlready2 as owl
    world = owl.World()
    onto = build_ontology(model, catalogue, world)
    try:
        with onto:
            if reasoner == 'pellet':
                owl.sync_reasoner_pellet(world, infer_property_values=False, debug=0)
            else:
                owl.sync_reasoner_hermit(world, debug=0)
    except owl.OwlReadyInconsistentOntologyError as exc:
        raise ModelError(f'self-model inconsistent ({reasoner}): {exc}') from exc
    except Exception as exc:  # Java crash, missing JAR, subprocess failure, ...
        return cannot_run(f'reasoner failed to run ({type(exc).__name__}: {exc})')
    inconsistent = list(world.inconsistent_classes())
    if inconsistent:
        raise ModelError(f'unsatisfiable classes: {inconsistent}')
    if save_to:
        onto.save(file=save_to, format='rdfxml')
    else:
        path = os.path.join(tempfile.gettempdir(), f'{model.name}.owl')
        onto.save(file=path, format='rdfxml')
    return True, f'self-model consistent ({reasoner})'
