#!/usr/bin/env python3
# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3 b self-model as OWL ontology; 7.3 reasoners; SA-03)
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Export the OWL 2 ontology of an A3Sys self-model to a file, on demand.

At start-up A3Sys builds an OWL 2 ontology from the self-model and the catalogue of a
deployment configuration and checks it with Pellet or HermiT (a3sys.core.owl). That ontology
lives only in memory. This tool writes the same ontology to a file, for other uses: opening
it in Protégé, querying it with SPARQL, citing it in a deliverable, or comparing releases.

The axioms are exactly those of ``a3sys.core.owl.build_ontology``: the file is the ontology
A3Sys checks for that deployment configuration. The tool only adds annotations, which do not
change what a reasoner infers: rdfs:label on every individual, rdfs:comment with the
requirement's ``doc`` and the adaptation's ``reason``, and on the ontology a comment naming
its source and owl:versionInfo with the model version and catalogue release.

The input is a deployment configuration, because the self-model is restricted to the
elements of its deployment kind (ApplicationModel.restrict_to). The configuration is
integrity-checked against the release manifest, as at start-up, unless --no-verify is given.

Usage:
    selfmodel2owl.py --config-package a3sys_myrobot --deployment myrobot_m [-o myrobot_m.owl]
    selfmodel2owl.py --config-root <app_pkg>/config --deployment a3sys_m --check pellet
    selfmodel2owl.py --config-package a3sys_airship --all --output-dir owl/

Requirements: Owlready2 (0.51 in the A3Sys image); Java for --check.
Exit status: 0 written, 1 configuration error or inconsistent ontology, 2 usage error.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys
from typing import List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
PKG_ROOT = os.path.normpath(os.path.join(HERE, '..'))

try:
    import a3sys.core.owl  # noqa: F401  (installed, or already on PYTHONPATH)
except ImportError:
    sys.path.insert(0, os.path.join(PKG_ROOT, 'a3sys'))

from a3sys.core.catalogue import Catalogue, CatalogueError  # noqa: E402
from a3sys.core.config import ConfigurationError, load_configuration  # noqa: E402
from a3sys.core.levels import LEVEL_NAMES, Level  # noqa: E402
from a3sys.core.owl import IRI, build_ontology, check_consistency, owlready_available  # noqa: E402
from a3sys.core.selfmodel import ApplicationModel, ModelError  # noqa: E402

FORMATS = ('rdfxml', 'ntriples')
EXTENSIONS = {'rdfxml': '.owl', 'ntriples': '.nt'}


def config_root_of(package: str) -> str:
    """Config directory of an application package: installed share directory, else source tree."""
    try:
        from ament_index_python.packages import get_package_share_directory
        return os.path.join(get_package_share_directory(package), 'config')
    except Exception:  # no ROS, or package not installed: look in lyrical_pkg/applications
        matches = glob.glob(os.path.join(PKG_ROOT, 'applications', '*', package, 'config'))
        if not matches:
            raise ConfigurationError(f'application package {package} not found (installed or in '
                                     f'{os.path.join(PKG_ROOT, "applications")})')
        return matches[0]


def deployments_in(config_root: str) -> List[str]:
    return sorted(os.path.splitext(os.path.basename(p))[0]
                  for p in glob.glob(os.path.join(config_root, 'deployments', '*.yaml')))


def annotate(onto, model: ApplicationModel, catalogue: Catalogue, config, source: str) -> None:
    """Labels and comments for human readers; no logical axioms."""
    onto.metadata.comment.append(
        f'A3Sys self-model of {model.name}, deployment configuration {config.name} '
        f'({config.deployment}), generated from {source} by lyrical_pkg/tools/selfmodel2owl.py. '
        f'Same axioms as the ontology A3Sys checks at start-up (a3sys.core.owl.build_ontology).')
    onto.metadata.versionInfo.append(
        f'model {model.version}; catalogue {catalogue.name} {catalogue.release}; release {config.release}')
    for individual in onto.individuals():
        individual.label = [individual.name]
    for name, spec in model.requirements.items():
        if spec.get('doc') and onto[name] is not None:
            onto[name].comment = [str(spec['doc'])]
    for adaptation in catalogue.adaptations.values():
        if adaptation.reason and onto[adaptation.id] is not None:
            onto[adaptation.id].comment = [adaptation.reason]
    for level in Level:
        if 0 <= int(level) <= 5 and onto[f'L{int(level)}'] is not None:
            onto[f'L{int(level)}'].comment = [LEVEL_NAMES[level]]


def export(config_root: str, deployment: str, output: str, fmt: str, check: Optional[str],
           verify: bool) -> str:
    """Write the ontology of one deployment configuration; return a one-line report."""
    import owlready2 as owl
    config = load_configuration(f'deployments/{deployment}.yaml', config_root, verify=verify)
    model = ApplicationModel.load(config.application_model_path, config.deployment)
    catalogue = Catalogue.load(config.catalogue_path, model)
    verdict = 'not checked'
    if check:
        _, verdict = check_consistency(model, catalogue, check, save_to=os.devnull)
    onto = build_ontology(model, catalogue, owl.World())
    package = os.path.basename(os.path.dirname(os.path.abspath(config_root)))
    annotate(onto, model, catalogue, config, f'{package}/config/deployments/{deployment}.yaml')
    directory = os.path.dirname(os.path.abspath(output))
    os.makedirs(directory, exist_ok=True)
    onto.save(file=output, format=fmt)
    n_ind = len(list(onto.individuals()))
    n_cls = len(list(onto.classes()))
    return f'{output}: {n_cls} classes, {n_ind} individuals, IRI {onto.base_iri}; {verdict}'


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description='Export the OWL 2 ontology A3Sys builds from a deployment configuration '
                    '(self-model and catalogue).')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--config-package', help='application package, e.g. a3sys_myrobot')
    source.add_argument('--config-root', help='config directory of an application package')
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument('--deployment', help='deployment configuration name, e.g. myrobot_m')
    which.add_argument('--all', action='store_true', help='every deployment configuration of the package')
    parser.add_argument('-o', '--output', help='output file (one deployment; default <deployment>.owl)')
    parser.add_argument('--output-dir', default='.', help='output directory (default: current)')
    parser.add_argument('--format', choices=FORMATS, default='rdfxml',
                        help='rdfxml (OWL/RDF-XML, default) or ntriples')
    parser.add_argument('--check', choices=('pellet', 'hermit'),
                        help='run the reasoner first and write nothing if the ontology is inconsistent')
    parser.add_argument('--no-verify', action='store_true',
                        help='do not check the configuration items against the release manifest')
    args = parser.parse_args(argv)

    if args.all and args.output:
        parser.error('--output names one file; with --all use --output-dir')
    if not owlready_available():
        print('error: owlready2 is not installed (pip install owlready2==0.51)', file=sys.stderr)
        return 1
    try:
        root = args.config_root or config_root_of(args.config_package)
        names = deployments_in(root) if args.all else [args.deployment]
        if not names:
            raise ConfigurationError(f'no deployment configurations in {root}/deployments')
        for name in names:
            output = args.output or os.path.join(args.output_dir, name + EXTENSIONS[args.format])
            print(export(root, name, output, args.format, args.check, not args.no_verify))
    except (ConfigurationError, ModelError, CatalogueError, OSError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
