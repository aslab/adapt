#!/usr/bin/env python3
# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: SA-02 (self-model derived from the engineering model); CO-08 (open source only)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Reverse engineering of the A3Sys self-model: YAML -> SysML, as recommendations.

The SysML application model (model/airship/A3SysAirShip.sysml) is the source of the YAML
self-model, which sysml2yaml.py generates. This tool goes the other way, for the cases where
the content was changed in YAML (a trial on the bench, a partner's proposal, a first model
of a new system). It never changes the SysML silently:

* By default it compares the YAML with what the SysML generates and reports every
  difference, element by element, with the SysML text to add, replace or remove, and a
  unified diff of the whole proposed file. Nothing is written. Exit 1 if there are
  differences, 0 if the two agree.
* ``--proposal FILE`` also writes the complete proposed SysML file to FILE, for review.
* ``--apply`` overwrites the SysML file with the proposal. It refuses when the SysML file is
  not in the canonical layout this tool writes, because hand-written comments or formatting
  would then be lost; and after writing it checks that the SysML generates the YAML again.
* ``--new`` renders a complete SysML application model from YAML alone (no existing SysML),
  for a new system.

Canonical layout: the file this tool renders. Keeping the SysML file in it (editing by hand
in the same style, or through ``--apply``) keeps proposals small and ``--apply`` possible.

Usage:
  yaml2sysml.py                                   recommend changes (A-1 defaults)
  yaml2sysml.py --proposal /tmp/proposed.sysml    also write the proposed file
  yaml2sysml.py --apply                           apply, if the SysML is canonical
  yaml2sysml.py --check-canonical                 is the SysML file in canonical layout?
  yaml2sysml.py --new --app X.yaml --catalogue Y.yaml --package P --definition D --output F
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sysml2yaml  # noqa: E402
from sysml2yaml import PHASE_BASE, REPO, PhaseEnum, SysmlSubsetError  # noqa: E402

DEFAULT_MODEL = sysml2yaml.DEFAULT_MODEL
DEFAULT_APP = os.path.join(sysml2yaml.DEFAULT_OUTPUT, 'a1_application_model.yaml')
DEFAULT_CAT = os.path.join(sysml2yaml.DEFAULT_OUTPUT, 'a1_catalogue.yaml')
DEFAULT_PACKAGE = 'A3SysAirShip'
DEFAULT_DEFINITION = 'A1ApplicationModel'
DEFAULT_PHASE_ENUM = 'FlightPhaseKind'

OP = {'LE': 'AT_MOST', 'GE': 'AT_LEAST'}
SECTIONS = ('values', 'stakeholders', 'components', 'functions', 'requirements', 'failsafes',
            'objectives', 'parameters', 'phase_roles')
SECTION_TITLE = {
    'values': 'SysSelf value layer: values (weight) and stakeholders',
    'components': 'Components (AIRSHIP metamodel)',
    'functions': 'Functions and function designs',
    'requirements': 'Function requirements, bound to metrics',
    'failsafes': 'FCS failsafes as known behaviours (SA-11)',
    'objectives': 'Objectives with fallbacks',
    'parameters': 'Anticipation parameters',
    'phase_roles': 'Phase roles: synonyms of the generic IDLE, OPERATING, COMPLETED',
}
I1, I2, I3, I4 = '    ', '        ', '            ', '                '


# ------------------------------------------------------------------------------- rendering
def literal(value: Any) -> str:
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    raise SysmlSubsetError(f'cannot render value {value!r}')


def refs(names: Any) -> str:
    names = names if isinstance(names, list) else [names]
    return names[0] if len(names) == 1 else '(' + ', '.join(names) + ')'


def enums(enum: str, literals: Any) -> str:
    literals = literals if isinstance(literals, list) else [literals]
    items = [f'{enum}::{lit}' for lit in literals]
    return items[0] if len(items) == 1 else '(' + ', '.join(items) + ')'


def element(indent: str, name: str, type_name: Optional[str], lines: List[str],
            doc: Optional[str] = None, children: Optional[List[str]] = None) -> str:
    """One `item` usage: on one line when it has a single feature and nothing else."""
    head = f'item {name} : {type_name}' if type_name else f'item {name}'
    if not lines and not doc and not children:
        return f'{indent}{head};'
    if len(lines) == 1 and not doc and not children:
        return f'{indent}{head} {{ {lines[0]} }}'
    out = [f'{indent}{head} {{']
    inner = indent + I1
    if doc:
        out.append(f'{inner}doc /* {doc} */')
    out += [inner + line for line in lines]
    out += children or []
    out.append(f'{indent}}}')
    return '\n'.join(out)


def type_of(value: Any) -> str:
    if isinstance(value, bool):
        return 'Boolean'
    if isinstance(value, int):
        return 'Integer'
    if isinstance(value, float):
        return 'Real'
    if isinstance(value, str):
        return 'String'
    raise SysmlSubsetError(f'parameter value {value!r} is not a number, boolean or string')


def used_phases(app: Dict[str, Any]) -> List[str]:
    """Phase literals used in the YAML (requirements, objectives, phase_roles), in order of first use."""
    out: List[str] = []
    for section in ('requirements', 'objectives'):
        for spec in (app.get(section) or {}).values():
            for lit in spec.get('phases') or []:
                if lit not in out:
                    out.append(lit)
    for lit in app.get('phase_roles') or {}:
        if lit not in out:
            out.append(lit)
    return out


def phase_enum_for(app: Dict[str, Any], existing: Optional[PhaseEnum],
                   name: str = DEFAULT_PHASE_ENUM, literals: Optional[List[str]] = None) -> Optional[PhaseEnum]:
    """The phase enumeration to render: the existing one plus any phase the YAML uses that it lacks.

    Literals are never removed: an enumeration may name phases that no requirement uses yet.
    """
    used = used_phases(app)
    if existing is None:
        if not used and not literals:
            return None
        base = list(literals or [])
        return PhaseEnum(name, base + [lit for lit in used if lit not in base], 'Mission phases of the system.')
    return PhaseEnum(existing.name, existing.literals + [lit for lit in used if lit not in existing.literals],
                     existing.doc, existing.line)


class Renderer:
    """Renders application-model and catalogue data (as loaded from YAML) as SysML."""

    def __init__(self, app: Dict[str, Any], cat: Dict[str, Any], phase_enum: Optional[PhaseEnum] = None):
        self.app, self.cat = app, cat
        self.phase_enum = phase_enum if phase_enum is not None else phase_enum_for(app, None)
        self.constrains: Dict[str, str] = {}
        for fname, spec in app.get('functions', {}).items():
            for r in spec.get('requirements', []) or []:
                self.constrains.setdefault(r, fname)

    # groups: one top-level YAML key -> the SysML text of its element(s)
    def value(self, name: str, spec: Dict[str, Any]) -> str:
        return element(I2, name, 'Value', [f'attribute :>> weight = {literal(float(spec.get("weight", 1.0)))};'])

    def stakeholder(self, name: str, values: List[str]) -> str:
        return element(I2, name, 'Stakeholder', [f'ref item :>> isInterestedIn = {refs(values)};'] if values else [])

    def component(self, name: str, spec: Dict[str, Any]) -> str:
        spec = spec or {}
        lines = []
        if 'aig_node' in spec:
            lines.append(f'attribute :>> aigNode = {literal(spec["aig_node"])};')
        if spec.get('flight_critical'):
            lines.append('attribute :>> flightCritical = true;')
        if spec.get('inside_fcs'):
            lines.append('attribute :>> insideFcs = true;')
        if 'hosted_on' in spec:
            lines.append(f'ref item :>> hostedOn = {spec["hosted_on"]};')
        if spec.get('realizes'):
            lines.append(f'ref item :>> realizes = {refs(spec["realizes"])};')
        if 'deployments' in spec:
            lines.append(f'attribute :>> deployments = {enums("DeploymentKind", spec["deployments"])};')
        return element(I2, name, 'Component', lines)

    def failsafe(self, name: str, spec: Dict[str, Any]) -> str:
        lines = [f'attribute :>> failsafeName = {literal(spec["fcs_name"])};',
                 f'attribute :>> trigger = {literal(spec["trigger"])};',
                 f'attribute :>> timeoutS = {literal(float(spec["timeout_s"]))};',
                 f'attribute :>> failsafeAction = {literal(spec["action"])};']
        if spec.get('watches'):
            lines.append(f'ref item :>> watches = {refs(spec["watches"])};')
        return element(I2, name, 'FcsFailsafe', lines, doc=spec.get('doc'))

    def function(self, name: str, spec: Dict[str, Any]) -> str:
        lines = [f'ref item :>> designs = {refs(list(spec["designs"]))};',
                 f'ref item :>> defaultDesign = {spec["default"]};']
        if spec.get('requirements'):
            lines.append(f'ref item :>> requirements = {refs(spec["requirements"])};')
        out = [element(I2, name, 'Function', lines)]
        for dname, d in spec['designs'].items():
            dlines = [f'ref item :>> solves = {name};',
                      f'ref item :>> requiresComponents = {refs(d.get("requires", []))};',
                      f'attribute :>> expectedPerformance = {literal(float(d.get("quality", 0.0)))};']
            if 'deployments' in d:
                dlines.append(f'attribute :>> deployments = {enums("DeploymentKind", d["deployments"])};')
            out.append(element(I2, dname, 'FunctionDesign', dlines))
        return '\n'.join(out)

    def requirement(self, name: str, spec: Dict[str, Any]) -> str:
        lines = []
        if name in self.constrains:
            lines.append(f'ref item :>> constrains = {self.constrains[name]};')
        lines += [f'attribute :>> metricName = {literal(spec["metric"])};',
                  f'attribute :>> comparison = ComparisonKind::{OP[spec["op"]]};',
                  f'attribute :>> threshold = {literal(float(spec["threshold"]))};']
        if 'phases' in spec:
            lines.append(f'attribute :>> phases = {enums(self.phase_enum.name, spec["phases"])};')
        if spec.get('predicted'):
            lines.append('attribute :>> predicted = true;')
        return element(I2, name, 'FunctionRequirement', lines, doc=spec.get('doc'))

    def objective(self, name: str, spec: Dict[str, Any]) -> str:
        lines = []                      # an empty list is omitted: the generator reads it back as []
        if spec.get('functions'):
            lines.append(f'ref item :>> isEnabledBy = {refs(spec["functions"])};')
        if spec.get('requirements'):
            lines.append(f'ref item :>> requirements = {refs(spec["requirements"])};')
        if spec.get('values'):
            lines.append(f'ref item :>> isAlignedWith = {refs(spec["values"])};')
        if spec.get('fallbacks'):
            lines.append(f'ref item :>> fallbacks = {refs(spec["fallbacks"])};')
        if 'phases' in spec:
            lines.append(f'attribute :>> phases = {enums(self.phase_enum.name, spec["phases"])};')
        if spec.get('fallback'):
            lines.append('attribute :>> isFallback = true;')
        return element(I2, name, 'Objective', lines)

    def parameters(self, params: Dict[str, Any]) -> str:
        lines = [f'attribute {k} : {type_of(v)} = {literal(v)};' for k, v in params.items()]
        return element(I2, 'parameters', None, lines)

    def phase_roles(self, roles: Dict[str, str]) -> str:
        lines = [f'attribute {k} : PhaseRoleKind = PhaseRoleKind::{v};' for k, v in roles.items()]
        return element(I2, 'phaseRoles', None, lines)

    def adaptation(self, name: str, a: Dict[str, Any]) -> str:
        level = sysml2yaml.TARGET_LEVEL[a['target']]
        lines = [f'attribute :>> adaptationId = {literal(name)};',
                 f'attribute :>> kind = AdaptationKind::{a["kind"]};',
                 f'attribute :>> target = AdaptationTargetKind::{a["target"]};',
                 f'attribute :>> requiredLevel = AuthorityLevel::{level};']
        if 'component' in a:
            lines.append(f'ref item :>> switchesComponent = {a["component"]};')
        if 'node' in a:
            lines.append(f'attribute :>> aigNode = {literal(a["node"])};')
        if 'function' in a:
            lines.append(f'ref item :>> adaptsFunction = {a["function"]};')
        if 'design' in a:
            lines.append(f'ref item :>> appliesTo = {refs(a["design"])};')
        if 'objective' in a:
            lines.append(f'ref item :>> setsObjective = {a["objective"]};')
        if 'params' in a:
            lines.append(f'attribute :>> parametersJson = {literal(json.dumps(a["params"]))};')
        if 'argument' in a:
            lines.append(f'attribute :>> argument = {literal(a["argument"])};')
        trigger = a.get('trigger', {}) or {}
        for feature, key in sysml2yaml.TRIGGERS:
            if key in trigger:
                lines.append(f'ref item :>> {feature} = {refs(trigger[key])};')
        if a.get('requires'):
            lines.append(f'attribute :>> requiresPredicates = {enums_or_strings(a["requires"])};')
        if a.get('prefer_if'):
            lines.append(f'attribute :>> preferIfPredicates = {enums_or_strings(a["prefer_if"])};')
        for key, feature, cast in (('priority', 'priority', int), ('max_attempts', 'maxAttempts', int),
                                   ('settle_s', 'settleTime', float)):
            if key in a:
                lines.append(f'attribute :>> {feature} = {literal(cast(a[key]))};')
        if a.get('pre_approvable'):
            lines.append('attribute :>> preApprovable = true;')
        if 'reason' in a:
            lines.append(f'attribute :>> reason = {literal(a["reason"])};')
        children = [element(I4, f'vc_{v}', 'ValueChange',
                            [f'ref item :>> affectedValue = {v}; attribute :>> change = ValueChangeKind::{c};'])
                    for v, c in (a.get('value_changes') or {}).items()]
        return element(I3, name, 'Adaptation', lines, children=children)

    def phase_enum_def(self) -> List[str]:
        pe = self.phase_enum
        if pe is None:
            return []
        out = [f'{I1}enum def {pe.name} :> {PHASE_BASE} {{']
        if pe.doc:
            out.append(f'{I2}doc /* {pe.doc} */')
        out += [f'{I2}{lit};' for lit in pe.literals]
        return out + [f'{I1}}}', '']

    # whole file -------------------------------------------------------------------------
    def group(self, section: str, key: str) -> str:
        """SysML text for one YAML entry (`section`.`key`); used for recommendations."""
        if section == 'adaptations':
            return self.adaptation(key, self.cat['adaptations'][key])
        if section == 'parameters':
            return self.parameters(self.app['parameters'])
        if section == 'phase_roles':
            return self.phase_roles(self.app.get('phase_roles') or {})
        spec = self.app[section][key]
        return {'values': self.value, 'stakeholders': self.stakeholder, 'components': self.component,
                'functions': self.function, 'requirements': self.requirement, 'failsafes': self.failsafe,
                'objectives': self.objective}[section](key, spec)

    def render(self, package: str, definition: str, file_name: str) -> str:
        app, cat = self.app, self.cat
        body: List[str] = [
            f'{I2}doc',
            f'{I2}/*',
            f'{I2} * Application model: the system-specific content of the A3Sys self-model',
            f'{I2} * (components, functions and designs, requirements, objectives, values, anticipation',
            f'{I2} * parameters and the catalogue of verified adaptations). It is the source of the',
            f'{I2} * configuration items {app["model"]}.yaml and {cat["catalogue"]}.yaml, which',
            f'{I2} * lyrical_pkg/tools/sysml2yaml.py generates from it (SA-02).',
            f'{I2} */',
            f'{I2}attribute modelName : String = {literal(app["model"])};',
            f'{I2}attribute modelVersion : String = {literal(str(app["version"]))};',
        ]

        def section(title: str, items: List[str]) -> None:
            body.append('')
            body.append(f'{I2}/* {title} ' + '-' * max(3, 84 - len(title)) + ' */')
            body.extend(items)

        section(SECTION_TITLE['values'],
                [self.value(k, v) for k, v in app.get('values', {}).items()] + [''] +
                [self.stakeholder(k, v) for k, v in app.get('stakeholders', {}).items()])
        section(SECTION_TITLE['components'], [self.component(k, v) for k, v in app.get('components', {}).items()])
        functions = [self.function(k, v) for k, v in app.get('functions', {}).items()]
        section(SECTION_TITLE['functions'], sum(([f, ''] for f in functions), [])[:-1])
        section(SECTION_TITLE['requirements'], [self.requirement(k, v) for k, v in app.get('requirements', {}).items()])
        if app.get('failsafes'):
            section(SECTION_TITLE['failsafes'], [self.failsafe(k, v) for k, v in app['failsafes'].items()])
        section(SECTION_TITLE['objectives'], [self.objective(k, v) for k, v in app.get('objectives', {}).items()])
        section(SECTION_TITLE['parameters'], [self.parameters(app.get('parameters', {}))])
        if app.get('phase_roles'):
            section(SECTION_TITLE['phase_roles'], [self.phase_roles(app['phase_roles'])])
        adaptations = [self.adaptation(k, v) for k, v in cat.get('adaptations', {}).items()]
        section('Catalogue of verified adaptations (P-3)',
                [f'{I2}item {cat["catalogue"]} : Catalogue {{',
                 f'{I3}attribute :>> releaseTag = {literal(str(cat["release"]))};', ''] +
                sum(([a, ''] for a in adaptations), [])[:-1] + [f'{I2}}}'])

        if package == DEFAULT_PACKAGE:
            system = 'AIRSHIP A-1'
        else:                               # A3SysMyRobot -> MyRobot
            system = package[5:] if package.startswith('A3Sys') and len(package) > 5 else package
        head = [
            '/*',
            ' * ===========================================================================================',
            ' * ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)',
            ' * Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3',
            ' * System  : A3Sys - AIRSHIP Awareness, Anticipation and Adaptation System',
            f' * File    : {file_name} - package {package}',
            f' * Role    : A3Sys applied to {system}: the generic A3Sys model plus the application-',
            ' *           specific content, source of the A3Sys self-model configuration items (SA-02).',
            ' * Layout  : canonical layout of lyrical_pkg/tools/yaml2sysml.py. Edit by hand in the same',
            ' *           style, or through yaml2sysml.py proposals; then run sysml2yaml.py (A3Sys 09).',
        ] + ([' * Content : illustrative, to be agreed with the partners (TBD-05, TBD-06, TBD-07).']
             if package == DEFAULT_PACKAGE else []) + [
            ' * Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.',
            ' * ===========================================================================================',
            ' */',
            f'package {package} {{',
            f'{I1}doc',
            f'{I1}/*',
            f'{I1} * A3Sys applied to {system}: the generic A3Sys model (package A3Sys) together with the',
            f'{I1} * application-specific content of the system, written with the concepts of',
            f'{I1} * A3SysMetamodel: its mission phases and its application model, the source of the A3Sys',
            f'{I1} * self-model configuration items (SA-02). To apply A3Sys to another system, write another',
            f'{I1} * package like this one (A3Sys 09).',
            f'{I1} */',
            '',
            f'{I1}public import A3Sys;',
            f'{I1}private import ScalarValues::*;',
            f'{I1}private import A3SysMetamodel::*;',
            '',
        ] + self.phase_enum_def() + [
            f'{I1}item def {definition} :> ApplicationModel {{',
        ]
        return '\n'.join(head + body + [f'{I1}}}', '}', ''])


def enums_or_strings(values: Any) -> str:
    values = values if isinstance(values, list) else [values]
    items = [literal(str(v)) for v in values]
    return items[0] if len(items) == 1 else '(' + ', '.join(items) + ')'


# ------------------------------------------------------------------------------ comparison
def diff_data(old: Any, new: Any, path: str = '') -> List[str]:
    """Readable differences between two YAML data trees (old = from SysML, new = YAML)."""
    if isinstance(old, dict) and isinstance(new, dict):
        out = []
        for key in list(old) + [k for k in new if k not in old]:
            sub = f'{path}.{key}' if path else str(key)
            if key not in new:
                out.append(f'removed  {sub}')
            elif key not in old:
                out.append(f'added    {sub} = {json.dumps(new[key], ensure_ascii=False)}')
            else:
                out += diff_data(old[key], new[key], sub)
        return out
    if old != new:
        return [f'changed  {path}: {json.dumps(old, ensure_ascii=False)} -> {json.dumps(new, ensure_ascii=False)}']
    return []


def changed_entries(model: Dict[str, Any], yml: Dict[str, Any], sections) -> List[Tuple[str, str, str]]:
    """(section, key, 'added'|'removed'|'changed') for each top-level entry that differs."""
    out = []
    for section in sections:
        old, new = model.get(section, {}) or {}, yml.get(section, {}) or {}
        if section in ('parameters', 'phase_roles'):
            if old != new:
                out.append((section, section, 'changed' if old and new else 'removed' if old else 'added'))
            continue
        for key in list(old) + [k for k in new if k not in old]:
            if key not in new:
                out.append((section, key, 'removed'))
            elif key not in old:
                out.append((section, key, 'added'))
            elif old[key] != new[key]:
                out.append((section, key, 'changed'))
    return out


def load_yaml(path: str) -> Dict[str, Any]:
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)


def model_data(model_path: str, definition: str):
    root = sysml2yaml.parse_application_model(model_path, definition)
    gen = sysml2yaml.Generator(root)
    return root, gen.application_model(), gen.catalogue()


def recommend(model_path: str, definition: str, package: str, app_yaml: Dict[str, Any],
              cat_yaml: Dict[str, Any], out=sys.stdout) -> Tuple[bool, str, bool]:
    """Print recommendations. Returns (differs, proposed text, current file is canonical)."""
    root, app_model, cat_model = model_data(model_path, definition)
    with open(model_path, encoding='utf-8') as f:
        current = f.read()
    rel = os.path.relpath(model_path, REPO)
    existing = root.phase_enum
    canonical_now = Renderer(app_model, cat_model, existing).render(
        package, definition, os.path.basename(model_path)) == current
    phase_enum = phase_enum_for(app_yaml, existing)
    renderer = Renderer(app_yaml, cat_yaml, phase_enum)
    proposed = renderer.render(package, definition, os.path.basename(model_path))
    lines_by_name = {e.name: e.line for e in root.children}
    for cat_el in root.children:
        for a in cat_el.children:
            lines_by_name.setdefault(a.name, a.line)

    details = diff_data(app_model, app_yaml) + diff_data(cat_model, cat_yaml)
    if not details:
        print(f'{rel}: the SysML already generates this YAML; nothing to recommend.', file=out)
        return False, proposed, canonical_now

    print(f'Differences between {rel} (item def {definition}) and the YAML:', file=out)
    for d in details:
        print(f'  {d}', file=out)
    print('\nRecommended SysML changes (review each one before editing the model):', file=out)
    if phase_enum is not None and (existing is None or phase_enum.literals != existing.literals):
        added = [lit for lit in phase_enum.literals if existing is None or lit not in existing.literals]
        where = f'line {existing.line}' if existing else 'new element, before the item def'
        print(f'\n--- CHANGED phase enumeration {phase_enum.name} ({where}): add {", ".join(added)}', file=out)
        print('Replace the enumeration with:', file=out)
        print('\n'.join(renderer.phase_enum_def()).rstrip(), file=out)
    entries = changed_entries(app_model, app_yaml, SECTIONS) + \
        changed_entries(cat_model, cat_yaml, ('adaptations',))
    for section, key, what in entries:
        where = f'line {lines_by_name[key]}' if key in lines_by_name else 'new element'
        print(f'\n--- {what.upper()} {section}.{key} ({where})', file=out)
        if what == 'removed':
            print(f'Remove `item {"phaseRoles" if section == "phase_roles" else key}` from the SysML'
                  + (' (and its function designs)' if section == 'functions' else '') + '.', file=out)
        else:
            print(('Replace the element with:' if what == 'changed' else 'Add:'), file=out)
            print(renderer.group(section, key), file=out)
    print('\nWhole-file diff of the proposal (canonical layout):', file=out)
    out.writelines(difflib.unified_diff(current.splitlines(True), proposed.splitlines(True),
                                               f'{rel} (current)', f'{rel} (proposed)'))
    if not canonical_now:
        print('\nNote: the SysML file is not in canonical layout, so the diff also shows layout '
              'changes and --apply is refused. Edit the elements above by hand.', file=out)
    return True, proposed, canonical_now


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--model', default=DEFAULT_MODEL, help='SysML application-model file')
    parser.add_argument('--definition', default=DEFAULT_DEFINITION, help='item def of the application model')
    parser.add_argument('--package', default=DEFAULT_PACKAGE, help='package of the SysML file')
    parser.add_argument('--app', default=DEFAULT_APP, help='application-model YAML')
    parser.add_argument('--catalogue', default=DEFAULT_CAT, help='catalogue YAML')
    parser.add_argument('--proposal', help='write the complete proposed SysML file here')
    parser.add_argument('--apply', action='store_true', help='overwrite the SysML file with the proposal')
    parser.add_argument('--check-canonical', action='store_true', help='report whether the SysML is canonical')
    parser.add_argument('--new', action='store_true', help='render a new SysML file from YAML only')
    parser.add_argument('--output', help='with --new: the SysML file to write')
    parser.add_argument('--phase-enum', default=DEFAULT_PHASE_ENUM,
                        help=f'with --new: name of the phase enumeration (specialises {PHASE_BASE})')
    parser.add_argument('--phases', help='with --new: comma-separated phase literals, in order; '
                                         'phases used in the YAML but not listed are appended')
    args = parser.parse_args(argv)
    try:
        if args.check_canonical:
            root, app_m, cat_m = model_data(args.model, args.definition)
            with open(args.model, encoding='utf-8') as f:
                ok = Renderer(app_m, cat_m, root.phase_enum).render(
                    args.package, args.definition, os.path.basename(args.model)) == f.read()
            print(f'{"canonical" if ok else "NOT canonical"}: {args.model}')
            return 0 if ok else 1
        app_yaml, cat_yaml = load_yaml(args.app), load_yaml(args.catalogue)
        if args.new:
            if not args.output:
                parser.error('--new needs --output')
            if os.path.exists(args.output):
                print(f'yaml2sysml: {args.output} exists; --new never overwrites (use the default mode)',
                      file=sys.stderr)
                return 2
            phases = [p for p in (args.phases or '').split(',') if p]
            phase_enum = phase_enum_for(app_yaml, None, args.phase_enum, phases)
            text = Renderer(app_yaml, cat_yaml, phase_enum).render(args.package, args.definition,
                                                                   os.path.basename(args.output))
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(text)
            check = sysml2yaml.Generator(sysml2yaml.parse_application_model(args.output, args.definition))
            assert check.application_model() == app_yaml and check.catalogue() == cat_yaml
            print(f'written {args.output}')
            return 0
        differs, proposed, canonical_now = recommend(args.model, args.definition, args.package, app_yaml, cat_yaml)
        if args.proposal:
            with open(args.proposal, 'w', encoding='utf-8') as f:
                f.write(proposed)
            print(f'\nproposal written to {args.proposal}')
        if args.apply and differs:
            if not canonical_now:
                print('yaml2sysml: --apply refused: the SysML file is not in canonical layout and hand-written '
                      'text would be lost. Apply the recommendations by hand.', file=sys.stderr)
                return 2
            with open(args.model, 'w', encoding='utf-8') as f:
                f.write(proposed)
            _, app_m, cat_m = model_data(args.model, args.definition)
            if app_m != app_yaml or cat_m != cat_yaml:
                raise SysmlSubsetError('applied SysML does not generate the YAML; restore it from git')
            print(f'applied to {args.model}; now run sysml2yaml.py and refresh the release manifest')
            return 0
        return 1 if differs else 0
    except SysmlSubsetError as exc:
        print(f'yaml2sysml: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
