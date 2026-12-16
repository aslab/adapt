#!/usr/bin/env python3
# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : SAS v3 - Self-Adapting System
# Baseline: A3Sys OpsCon v3.0 (5.3 b, 7.3; SA-11, C-22); SysML SASMyRobot::MyRobotApplicationModel;
#           SA-02 (self-model derived from the engineering model); CO-08 (open source only)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Generate the SAS self-model configuration items from the SysML v2 engineering model.

The SysML application model (an ``item def`` such as ``SASMyRobot::MyRobotApplicationModel``)
is the source; the YAML application model and catalogue loaded by SAS at run time are
generated from it, so that the run-time self-model is derived from the engineering model
(SA-02) instead of being kept in step by hand.

The parser is purpose-built and open source (CO-08). It is not a general SysML v2 parser:
it reads the restricted subset that application models are written in and rejects anything
else with a located error, so that an unsupported construct can never be silently dropped.

Supported subset, inside the application-model ``item def`` body::

    doc /* ... */                                  documentation of the enclosing element
    /* ... */                                      comment (ignored)
    attribute NAME : TYPE = VALUE;                 attribute with a value (parameters, model name)
    attribute :>> NAME = VALUE;                    redefined attribute value
    ref item :>> NAME = VALUE;                     redefined reference value
    item NAME : TYPE;                              element without features
    item NAME : TYPE { ... }                       element with features (may nest elements)
    item NAME { ... }                              untyped element (parameters, phaseRoles)

and, in the package outside the ``item def``, the application's phase enumeration::

    enum def NAME :> MissionPhaseKind { doc /* ... */ LIT; ... }

whose literals are the only values allowed in ``phases`` (``NAME::LIT``).

VALUE is a number, a string literal, ``true``/``false``, an enumeration literal ``Kind::LIT``,
a reference to a sibling element by name, or a parenthesised list ``(v1, v2, ...)``.

A full parser such as the Syside Automator Python library (Sensmetry, proprietary, licence
required) could replace the parser below; it is not used so that generation and the drift
test run everywhere, including the container, with open-source software only.

Usage:  ros2 run sas_model_tools sas_sysml2yaml   (or python3 sas_model_tools/sas_model_tools/sysml2yaml.py)
        sysml2yaml.py [--model model/myrobot/SASMyRobot.sysml] [--definition MyRobotApplicationModel]
                      [--output-dir demos/myrobot/sas_myrobot/config/models] [--check]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


def find_repository() -> str:
    """Top folder of the SAS checkout: the first folder holding model/sas, searched upwards from
    this file (source tree) and then from the working directory (installed with colcon)."""
    for start in (HERE, os.getcwd()):
        folder = os.path.abspath(start)
        while True:
            if os.path.isdir(os.path.join(folder, 'model', 'sas')):
                return folder
            parent = os.path.dirname(folder)
            if parent == folder:
                break
            folder = parent
    return os.getcwd()


REPO = find_repository()
DEFAULT_MODEL = os.path.join(REPO, 'model', 'myrobot', 'SASMyRobot.sysml')
DEFAULT_DEFINITION = 'MyRobotApplicationModel'
DEFAULT_OUTPUT = os.path.join(REPO, 'demos', 'myrobot', 'sas_myrobot', 'config', 'models')


class SysmlSubsetError(Exception):
    """A construct outside the supported subset, or an inconsistent application model."""


# --------------------------------------------------------------------------------- tokens
TOKEN_RE = re.compile(r'''
    (?P<ws>\s+)
  | (?P<line_comment>//[^\n]*)
  | (?P<block_comment>/\*.*?\*/)
  | (?P<string>"(?:[^"\\]|\\.)*")
  | (?P<number>-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)
  | (?P<redefines>:>>)
  | (?P<qname>[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*)
  | (?P<punct>[{}();,=:])
''', re.S | re.X)


@dataclass
class Token:
    kind: str
    text: str
    line: int


def tokenize(text: str, first_line: int = 1) -> List[Token]:
    tokens: List[Token] = []
    pos, line = 0, first_line
    while pos < len(text):
        m = TOKEN_RE.match(text, pos)
        if not m:
            raise SysmlSubsetError(f'line {line}: unexpected character {text[pos]!r}')
        kind = m.lastgroup
        value = m.group()
        if kind not in ('ws', 'line_comment'):
            tokens.append(Token(kind, value, line))
        line += value.count('\n')
        pos = m.end()
    return tokens


# ---------------------------------------------------------------------------------- model
@dataclass
class Ref:
    """A reference to another element of the application model, by name."""
    name: str


@dataclass
class PhaseEnum:
    """The application's mission phases: `enum def NAME :> MissionPhaseKind { LIT; ... }`."""
    name: str
    literals: List[str]
    doc: Optional[str] = None
    line: int = 0


@dataclass
class EnumLiteral:
    enum: str
    literal: str


Value = Union[float, int, str, bool, Ref, EnumLiteral, List[Any]]


@dataclass
class Element:
    name: str
    type: Optional[str]
    line: int
    doc: Optional[str] = None
    features: Dict[str, Value] = field(default_factory=dict)
    children: List['Element'] = field(default_factory=list)
    phase_enum: Optional['PhaseEnum'] = None       # on the root: the application's phase enumeration

    def get(self, feature: str, default: Any = None) -> Any:
        return self.features.get(feature, default)


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.i = 0

    # helpers
    def peek(self, offset: int = 0) -> Optional[Token]:
        j = self.i + offset
        return self.tokens[j] if j < len(self.tokens) else None

    def take(self, text: Optional[str] = None, kind: Optional[str] = None) -> Token:
        tok = self.peek()
        if tok is None:
            raise SysmlSubsetError('unexpected end of model')
        if (text is not None and tok.text != text) or (kind is not None and tok.kind != kind):
            want = text or kind
            raise SysmlSubsetError(f'line {tok.line}: expected {want!r}, found {tok.text!r}')
        self.i += 1
        return tok

    def at(self, text: str, offset: int = 0) -> bool:
        tok = self.peek(offset)
        return tok is not None and tok.text == text

    # grammar
    def body(self, owner: Element) -> None:
        """Statements up to (not including) the closing brace of `owner`."""
        while not self.at('}'):
            tok = self.peek()
            if tok is None:
                raise SysmlSubsetError(f'line {owner.line}: unclosed body of {owner.name}')
            if tok.kind == 'block_comment':
                self.i += 1
            elif tok.text == 'doc':
                self.i += 1
                comment = self.take(kind='block_comment')
                owner.doc = clean_doc(comment.text)
            elif tok.text == 'attribute' and self.at(':>>', 1):
                self.i += 2
                self.assignment(owner)
            elif tok.text == 'ref' and self.at('item', 1) and self.at(':>>', 2):
                self.i += 3
                self.assignment(owner)
            elif tok.text == 'attribute':
                self.i += 1
                name = self.take(kind='qname').text
                self.take(':')
                self.take(kind='qname')                       # the attribute type
                if self.at('='):
                    self.i += 1
                    owner.features[name] = self.value()
                self.take(';')
            elif tok.text == 'item':
                self.i += 1
                owner.children.append(self.element())
            else:
                raise SysmlSubsetError(
                    f'line {tok.line}: unsupported construct {tok.text!r} in {owner.name} '
                    f'(application models use doc, attribute, ref item :>> and item)')

    def assignment(self, owner: Element) -> None:
        name = self.take(kind='qname').text
        self.take('=')
        owner.features[name] = self.value()
        self.take(';')

    def element(self) -> Element:
        name_tok = self.take(kind='qname')
        element_type = None
        if self.at(':'):
            self.i += 1
            element_type = self.take(kind='qname').text
        element = Element(name_tok.text, element_type, name_tok.line)
        if self.at(';'):
            self.i += 1
        else:
            self.take('{')
            self.body(element)
            self.take('}')
        return element

    def value(self) -> Value:
        tok = self.take()
        if tok.text == '(':
            items = [self.value()]
            while self.at(','):
                self.i += 1
                items.append(self.value())
            self.take(')')
            return items
        if tok.kind == 'number':
            return float(tok.text) if any(c in tok.text for c in '.eE') else int(tok.text)
        if tok.kind == 'string':
            return json.loads(tok.text)
        if tok.kind == 'qname':
            if tok.text in ('true', 'false'):
                return tok.text == 'true'
            if '::' in tok.text:
                enum, literal = tok.text.rsplit('::', 1)
                return EnumLiteral(enum, literal)
            return Ref(tok.text)
        raise SysmlSubsetError(f'line {tok.line}: unsupported value {tok.text!r}')


def clean_doc(comment: str) -> str:
    inner = comment[2:-2]
    lines = [line.strip().lstrip('*').strip() for line in inner.splitlines()]
    return ' '.join(part for part in lines if part)


def find_definition(text: str, name: str) -> Tuple[str, int]:
    """Body tokens and first line of `item def <name> [:> ApplicationModel] { ... }`."""
    m = re.search(r'\bitem\s+def\s+' + re.escape(name) + r'\s*(?::>\s*[A-Za-z_][\w:]*\s*)?\{', text)
    if not m:
        raise SysmlSubsetError(f'item def {name} not found')
    tokens = tokenize(text[m.end():], text[:m.end()].count('\n') + 1)
    depth = 1
    for idx, tok in enumerate(tokens):
        if tok.text == '{':
            depth += 1
        elif tok.text == '}':
            depth -= 1
            if depth == 0:
                return tokens[:idx + 1], tokens[0].line if tokens else 1   # keep the closing brace
    raise SysmlSubsetError(f'item def {name}: unbalanced braces')


def find_phase_enum(text: str) -> Optional[PhaseEnum]:
    """The one `enum def NAME :> MissionPhaseKind { ... }` of the file, if any.

    The metamodel types `phases` by the generic, value-less MissionPhaseKind; each application
    package specialises it with an enumeration of its own phases (flight phases for A-1).
    """
    found = list(re.finditer(r'\benum\s+def\s+([A-Za-z_]\w*)\s*:>\s*' + PHASE_BASE + r'\s*\{', text))
    if not found:
        return None
    first_line = lambda pos: text[:pos].count('\n') + 1   # noqa: E731
    if len(found) > 1:
        raise SysmlSubsetError(f'line {first_line(found[1].start())}: more than one enum def specialises '
                               f'{PHASE_BASE}; an application has one phase enumeration')
    m = found[0]
    end = text.find('}', m.end())
    if end < 0:
        raise SysmlSubsetError(f'line {first_line(m.start())}: enum def {m.group(1)}: unclosed body')
    phase_enum = PhaseEnum(m.group(1), [], None, first_line(m.start()))
    tokens = tokenize(text[m.end():end], first_line(m.end()))
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.kind == 'block_comment':
            i += 1
        elif tok.text == 'doc' and i + 1 < len(tokens) and tokens[i + 1].kind == 'block_comment':
            phase_enum.doc = clean_doc(tokens[i + 1].text)
            i += 2
        else:
            if tok.text == 'enum':
                i += 1
            lit = tokens[i] if i < len(tokens) else tok
            if lit.kind != 'qname' or '::' in lit.text or i + 1 >= len(tokens) or tokens[i + 1].text != ';':
                raise SysmlSubsetError(f'line {lit.line}: enum def {phase_enum.name}: expected `LITERAL;`, '
                                       f'found {lit.text!r}')
            if lit.text in phase_enum.literals:
                raise SysmlSubsetError(f'line {lit.line}: enum def {phase_enum.name}: duplicate {lit.text}')
            phase_enum.literals.append(lit.text)
            i += 2
    return phase_enum


def parse_application_model(path: str, definition: str = DEFAULT_DEFINITION) -> Element:
    with open(path, encoding='utf-8') as f:
        text = f.read()
    tokens, line = find_definition(text, definition)
    root = Element(definition, None, line)
    parser = Parser(tokens)
    parser.body(root)
    root.phase_enum = find_phase_enum(text)
    return root


# ------------------------------------------------------------------------------- generation
PHASE_BASE = 'MissionPhaseKind'
COMPARISON = {'AT_MOST': 'LE', 'AT_LEAST': 'GE'}
TARGET_LEVEL = {'PEOPLE': 'L2', 'STACK': 'L3', 'HARDWARE': 'L4', 'MISSION': 'L5'}
TRIGGERS = (('onComponentUnavailable', 'component_unavailable'),
            ('onFunctionStatus', 'function_status'),
            ('onRequirementViolated', 'requirement_violated'))


def as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


class Generator:
    def __init__(self, root: Element):
        self.root = root
        self.by_name: Dict[str, Element] = {}
        for element in root.children:
            if element.name in self.by_name:
                raise SysmlSubsetError(f'line {element.line}: duplicate element {element.name}')
            self.by_name[element.name] = element

    def of_type(self, type_name: str) -> List[Element]:
        return [e for e in self.root.children if e.type == type_name]

    def ref(self, value: Any, expected: str, where: Element) -> str:
        if not isinstance(value, Ref):
            raise SysmlSubsetError(f'line {where.line}: {where.name}: expected a reference, got {value!r}')
        target = self.by_name.get(value.name)
        if target is None or target.type != expected:
            raise SysmlSubsetError(
                f'line {where.line}: {where.name}: {value.name} is not a {expected} of the model')
        return value.name

    def refs(self, value: Any, expected: str, where: Element) -> List[str]:
        return [self.ref(v, expected, where) for v in as_list(value)]

    @staticmethod
    def enum(value: Any, enum: str, where: Element) -> str:
        if not isinstance(value, EnumLiteral) or value.enum != enum:
            raise SysmlSubsetError(f'line {where.line}: {where.name}: expected a {enum} literal, got {value!r}')
        return value.literal

    def enums(self, value: Any, enum: str, where: Element) -> List[str]:
        return [self.enum(v, enum, where) for v in as_list(value)]

    def phases(self, value: Any, where: Element) -> List[str]:
        phase_enum = self.root.phase_enum
        if phase_enum is None:
            raise SysmlSubsetError(f'line {where.line}: {where.name}: phases need an `enum def NAME :> '
                                   f'{PHASE_BASE}` in the application package')
        literals = self.enums(value, phase_enum.name, where)
        for lit in literals:
            if lit not in phase_enum.literals:
                raise SysmlSubsetError(f'line {where.line}: {where.name}: {phase_enum.name} has no literal {lit}')
        return literals

    # application model ---------------------------------------------------------------
    def application_model(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            'model': self.root.get('modelName'),
            'version': self.root.get('modelVersion'),
        }
        out['values'] = {v.name: {'weight': float(v.get('weight', 1.0))} for v in self.of_type('Value')}
        out['stakeholders'] = {s.name: self.refs(s.get('isInterestedIn'), 'Value', s)
                               for s in self.of_type('Stakeholder')}

        components: Dict[str, Any] = {}
        for c in self.of_type('Component'):
            spec: Dict[str, Any] = {}
            if c.get('aigNode') is not None:
                spec['aig_node'] = c.get('aigNode')
            if c.get('flightCritical'):
                spec['flight_critical'] = True
            if c.get('insideFcs'):
                spec['inside_fcs'] = True
            if c.get('hostedOn') is not None:
                spec['hosted_on'] = self.ref(c.get('hostedOn'), 'Component', c)
            if c.get('realizes') is not None:
                spec['realizes'] = self.refs(c.get('realizes'), 'Function', c)
            if c.get('deployments') is not None:
                spec['deployments'] = self.enums(c.get('deployments'), 'DeploymentKind', c)
            components[c.name] = spec
        out['components'] = components

        functions: Dict[str, Any] = {}
        for f in self.of_type('Function'):
            designs: Dict[str, Any] = {}
            for dname in self.refs(f.get('designs'), 'FunctionDesign', f):
                d = self.by_name[dname]
                if self.ref(d.get('solves'), 'Function', d) != f.name:
                    raise SysmlSubsetError(f'line {d.line}: {dname} does not solve {f.name}')
                spec = {'requires': self.refs(d.get('requiresComponents'), 'Component', d),
                        'quality': float(d.get('expectedPerformance', 0.0))}
                if d.get('deployments') is not None:
                    spec['deployments'] = self.enums(d.get('deployments'), 'DeploymentKind', d)
                designs[dname] = spec
            fspec: Dict[str, Any] = {'default': self.ref(f.get('defaultDesign'), 'FunctionDesign', f),
                                     'designs': designs}
            if fspec['default'] not in designs:
                raise SysmlSubsetError(f'line {f.line}: {f.name}: default design is not one of its designs')
            if f.get('requirements') is not None:
                fspec['requirements'] = self.refs(f.get('requirements'), 'FunctionRequirement', f)
            functions[f.name] = fspec
        out['functions'] = functions

        requirements: Dict[str, Any] = {}
        for r in self.of_type('FunctionRequirement'):
            spec = {'metric': r.get('metricName'),
                    'op': COMPARISON[self.enum(r.get('comparison'), 'ComparisonKind', r)],
                    'threshold': float(r.get('threshold'))}
            if r.doc:
                spec['doc'] = r.doc
            if r.get('phases') is not None:
                spec['phases'] = self.phases(r.get('phases'), r)
            if r.get('predicted'):
                spec['predicted'] = True
            requirements[r.name] = spec
        out['requirements'] = requirements

        failsafes: Dict[str, Any] = {}
        for fs in self.of_type('FcsFailsafe'):
            spec = {'fcs_name': fs.get('failsafeName'), 'trigger': fs.get('trigger'),
                    'timeout_s': float(fs.get('timeoutS')), 'action': fs.get('failsafeAction')}
            if fs.get('watches') is not None:
                spec['watches'] = self.refs(fs.get('watches'), 'FunctionRequirement', fs)
            if fs.doc:
                spec['doc'] = fs.doc
            if None in (spec['fcs_name'], spec['trigger'], spec['action']):
                raise SysmlSubsetError(f'line {fs.line}: {fs.name}: failsafeName, trigger, timeoutS and '
                                       f'failsafeAction are required')
            failsafes[fs.name] = spec
        if failsafes:
            out['failsafes'] = failsafes

        objectives: Dict[str, Any] = {}
        for o in self.of_type('Objective'):
            spec = {'functions': self.refs(o.get('isEnabledBy'), 'Function', o)}
            if o.get('requirements') is not None:
                spec['requirements'] = self.refs(o.get('requirements'), 'FunctionRequirement', o)
            spec['values'] = self.refs(o.get('isAlignedWith'), 'Value', o)
            if o.get('fallbacks') is not None:
                spec['fallbacks'] = self.refs(o.get('fallbacks'), 'Objective', o)
            if o.get('phases') is not None:
                spec['phases'] = self.phases(o.get('phases'), o)
            if o.get('isFallback'):
                spec['fallback'] = True
            objectives[o.name] = spec
        out['objectives'] = objectives

        params = self.by_name.get('parameters')
        if params is None or params.type is not None:
            raise SysmlSubsetError('the untyped element `item parameters { ... }` is missing')
        out['parameters'] = dict(params.features)

        roles = self.by_name.get('phaseRoles')
        if roles is not None:
            if roles.type is not None or roles.children:
                raise SysmlSubsetError(f'line {roles.line}: phaseRoles must be an untyped element of attributes')
            phase_enum = self.root.phase_enum
            out['phase_roles'] = {}
            for phase, value in roles.features.items():
                if phase_enum is None or phase not in phase_enum.literals:
                    where = phase_enum.name if phase_enum else f'an enum def :> {PHASE_BASE}'
                    raise SysmlSubsetError(f'line {roles.line}: phaseRoles: {phase} is not a literal of {where}')
                out['phase_roles'][phase] = self.enum(value, 'PhaseRoleKind', roles)
        return out

    # catalogue -------------------------------------------------------------------------
    def catalogue(self) -> Dict[str, Any]:
        catalogues = self.of_type('Catalogue')
        if len(catalogues) != 1:
            raise SysmlSubsetError(f'expected one Catalogue in the model, found {len(catalogues)}')
        cat = catalogues[0]
        adaptations: Dict[str, Any] = {}
        for a in cat.children:
            if a.type != 'Adaptation':
                raise SysmlSubsetError(f'line {a.line}: {a.name}: catalogue entries must be Adaptation')
            if a.get('adaptationId') != a.name:
                raise SysmlSubsetError(f'line {a.line}: {a.name}: adaptationId must equal the element name')
            target = self.enum(a.get('target'), 'AdaptationTargetKind', a)
            level = self.enum(a.get('requiredLevel'), 'AuthorityLevel', a)
            if TARGET_LEVEL[target] != level:
                raise SysmlSubsetError(f'line {a.line}: {a.name}: target {target} needs requiredLevel '
                                       f'{TARGET_LEVEL[target]}, not {level}')
            spec: Dict[str, Any] = {'kind': self.enum(a.get('kind'), 'AdaptationKind', a), 'target': target}
            if a.get('switchesComponent') is not None:
                spec['component'] = self.ref(a.get('switchesComponent'), 'Component', a)
            if a.get('aigNode') is not None:
                spec['node'] = a.get('aigNode')
            if a.get('adaptsFunction') is not None:
                spec['function'] = self.ref(a.get('adaptsFunction'), 'Function', a)
            if a.get('appliesTo') is not None:
                designs = self.refs(a.get('appliesTo'), 'FunctionDesign', a)
                spec['design'] = designs[0] if len(designs) == 1 else designs
            if a.get('setsObjective') is not None:
                spec['objective'] = self.ref(a.get('setsObjective'), 'Objective', a)
            if a.get('parametersJson') is not None:
                spec['params'] = json.loads(a.get('parametersJson'))
            if a.get('argument') is not None:
                spec['argument'] = a.get('argument')
            trigger: Dict[str, List[str]] = {}
            for feature, key in TRIGGERS:
                if a.get(feature) is not None:
                    expected = {'onComponentUnavailable': 'Component', 'onFunctionStatus': 'Function',
                                'onRequirementViolated': 'FunctionRequirement'}[feature]
                    trigger[key] = self.refs(a.get(feature), expected, a)
            if not trigger:
                raise SysmlSubsetError(f'line {a.line}: {a.name}: no trigger')
            spec['trigger'] = trigger
            if a.get('requiresPredicates') is not None:
                spec['requires'] = [str(v) for v in as_list(a.get('requiresPredicates'))]
            if a.get('preferIfPredicates') is not None:
                spec['prefer_if'] = [str(v) for v in as_list(a.get('preferIfPredicates'))]
            for feature, key, cast in (('priority', 'priority', int), ('maxAttempts', 'max_attempts', int),
                                       ('settleTime', 'settle_s', float)):
                if a.get(feature) is not None:
                    spec[key] = cast(a.get(feature))
            if a.get('label') is not None:
                label = self.enum(a.get('label'), 'ConfigurationLabelKind', a)
                if label != 'VERIFIED':
                    raise SysmlSubsetError(f'line {a.line}: {a.name}: the catalogue holds only VERIFIED '
                                           f'adaptations (P-3)')
            if a.get('preApprovable'):
                spec['pre_approvable'] = True
            changes: Dict[str, str] = {}
            for vc in a.children:
                if vc.type != 'ValueChange':
                    raise SysmlSubsetError(f'line {vc.line}: {vc.name}: unexpected element in {a.name}')
                changes[self.ref(vc.get('affectedValue'), 'Value', vc)] = \
                    self.enum(vc.get('change'), 'ValueChangeKind', vc)
            if changes:
                spec['value_changes'] = changes
            if a.get('reason') is not None:
                spec['reason'] = a.get('reason')
            adaptations[a.name] = spec
        return {'catalogue': cat.name, 'release': cat.get('releaseTag'), 'adaptations': adaptations}


# ----------------------------------------------------------------------------------- output
def header(title: str, model_path: str, definition: str) -> str:
    source = os.path.relpath(model_path, REPO)
    return (
        '# ===========================================================================================\n'
        f'# ASLab-UPM - SAS v3 - {title}\n'
        '# GENERATED - DO NOT EDIT. Edit the SysML source and regenerate:\n'
        f'#   source   : {source}, item def {definition}\n'
        '#   generator: sas_model_tools.sysml2yaml (SA-02)\n'
        '# Illustrative content, to be agreed with the partners (TBD-05, TBD-06, TBD-07).\n'
        '# Configuration item: covered by config/release_manifest.json (AU-02, P-6); regenerate the\n'
        '# manifest after regenerating this file (sas_release <config_root> --write).\n'
        '# ===========================================================================================\n')


def dump(data: Dict[str, Any]) -> str:
    return yaml.safe_dump(data, sort_keys=False, default_flow_style=None, width=110, allow_unicode=True)


def generate(model_path: str = DEFAULT_MODEL, definition: str = DEFAULT_DEFINITION
             ) -> Dict[str, Tuple[Dict[str, Any], str]]:
    """{file name: (data, text)} for the application model and the catalogue."""
    gen = Generator(parse_application_model(model_path, definition))
    app, cat = gen.application_model(), gen.catalogue()
    return {
        f'{app["model"]}.yaml': (app, header('Application model (self-model ABox)', model_path, definition) + dump(app)),
        f'{cat["catalogue"]}.yaml': (cat, header('Catalogue of verified adaptations (P-3)', model_path, definition) + dump(cat)),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--model', default=DEFAULT_MODEL, help='SysML file with the application model')
    parser.add_argument('--definition', default=DEFAULT_DEFINITION, help='item def to generate from')
    parser.add_argument('--output-dir', default=DEFAULT_OUTPUT, help='where the YAML files are written')
    parser.add_argument('--check', action='store_true',
                        help='do not write; exit 1 if a committed file differs in content from the model')
    args = parser.parse_args(argv)
    try:
        files = generate(args.model, args.definition)
    except SysmlSubsetError as exc:
        print(f'sysml2yaml: {exc}', file=sys.stderr)
        return 2
    status = 0
    for name, (data, text) in files.items():
        path = os.path.join(args.output_dir, name)
        if args.check:
            with open(path, encoding='utf-8') as f:
                same = yaml.safe_load(f) == data
            print(f'{"OK  " if same else "DIFF"} {path}')
            status |= not same
        else:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
            print(f'written {path}')
    return int(status)


if __name__ == '__main__':
    sys.exit(main())
