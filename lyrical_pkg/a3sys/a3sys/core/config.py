# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3.1 item 1, 5.4 Table 9; AU-02, AU-13, P-6, P-11, CO-12)
#           SysML A3SysArchitecture::Release::DeploymentConfiguration
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Deployment configuration: release-controlled, integrity-checked, read-only at run time."""
import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import yaml

from .levels import STATIC, Level, parse_mode

MANIFEST_NAME = 'release_manifest.json'
DEPLOYMENTS = ('DEPLOY_M', 'DEPLOY_SIL', 'DEPLOY_HIL', 'DEPLOY_SOI')
# ROS services behind the effect points (generic defaults; an application's deployment
# configuration names its own, or its ROS adapter provides other transports).
DEFAULT_EFFECTORS = {
    'reconfigure_active': '/a3sys/effect/reconfigure_active',
    'reconfigure_shadow': '/a3sys/effect/reconfigure_shadow',
    'switch_load': '/a3sys/effect/switch_load',
    'command_path': '/a3sys/effect/command_path',
    'migrate_active': '/a3sys/effect/migrate_active',     # node start, stop or migration (C-22)
    'migrate_shadow': '/a3sys/effect/migrate_shadow',
}
GENERATION_METHODS = ('SELF_MODEL_REASONING', 'CONSTRAINT_SOLVING', 'SEARCH_BASED', 'MOCK')
VERIFICATION_METHODS = ('NONE', 'MOCK', 'FORMAL_VERIFICATION', 'MODEL_EXECUTION', 'DIGITAL_TWIN_SIMULATION')


@dataclass(frozen=True)
class GeneratorSettings:
    """Configuration generator of the deployment (AD-16): method, time budget, maximum candidates.

    `plugin` names an external generator (package.module:Class, IF-18); without it the built-in
    SelfModelConfigurationGenerator is used for SELF_MODEL_REASONING."""

    method: str = 'SELF_MODEL_REASONING'
    time_budget_s: float = 0.5
    max_candidates: int = 5
    plugin: str = ''


@dataclass(frozen=True)
class VerifierSettings:
    """Run-time configuration verifier of the deployment (AD-15). NONE: no verifier."""

    method: str = 'NONE'
    time_budget_s: float = 1.0
    horizon_s: float = 60.0
    plugin: str = ''


class ConfigurationError(Exception):
    """The deployment configuration is missing, altered or invalid: A3Sys refuses to start."""


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for chunk in iter(lambda: handle.read(65536), b''):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class DeploymentConfiguration:
    """Immutable deployment configuration (frozen dataclass: read-only at run time)."""

    name: str
    deployment: str
    ceiling: Level
    console_loss_level: Optional[Level]
    initial_level: Level
    raise_only_when_at_rest: bool                # raise only in an IDLE or COMPLETED phase (P-6)
    allow_fault_injection: bool                  # never on DEPLOY_SOI (CO-12, noFaultInjectionOnSoi)
    fms_command_path_connected: bool
    shadow_stack_available: bool
    switchable_nodes: tuple
    reasoning_period_s: float
    heartbeat_period_s: float
    stale_after_s: float
    console_timeout_s: float
    confirmation_timeout_s: float
    reasoner: str
    application_model_path: str
    catalogue_path: str
    release: str
    digest: str
    log_dir: str
    application: str = ''               # package.module:Class (a3sys.core.application)
    ros_adapter: str = ''               # package.module:Class (a3sys.ros.application)
    effectors: Dict = field(default_factory=lambda: dict(DEFAULT_EFFECTORS), hash=False, compare=False)
    extra: Dict = field(default_factory=dict, hash=False, compare=False)
    max_mode: str = STATIC                       # highest adaptation mode (P-11, Table 9)
    generator: GeneratorSettings = GeneratorSettings()
    verifier: VerifierSettings = VerifierSettings()

    def summary(self) -> Dict:
        return {
            'name': self.name, 'deployment': self.deployment,
            'ceiling': self.ceiling.name, 'max_mode': self.max_mode,
            'fault_injection': self.allow_fault_injection,
            'console_loss_level': self.console_loss_level.name if self.console_loss_level is not None else 'unchanged',
            'release': self.release, 'digest': self.digest,
            'application': self.application or 'generic',
        }


def _resolve(root: str, relative: str) -> str:
    return relative if os.path.isabs(relative) else os.path.normpath(os.path.join(root, relative))


def load_manifest(config_root: str) -> Dict:
    path = os.path.join(config_root, MANIFEST_NAME)
    if not os.path.isfile(path):
        raise ConfigurationError(f'release manifest missing: {path}')
    with open(path, 'r', encoding='utf-8') as handle:
        return json.load(handle)


def _check_digest(manifest: Dict, config_root: str, relative: str) -> str:
    path = _resolve(config_root, relative)
    if not os.path.isfile(path):
        raise ConfigurationError(f'configuration item missing: {relative}')
    expected = manifest.get('files', {}).get(relative)
    if expected is None:
        raise ConfigurationError(f'configuration item not in release manifest: {relative}')
    actual = sha256_file(path)
    if actual != expected:
        raise ConfigurationError(f'configuration item altered: {relative} (sha256 {actual[:12]} != {expected[:12]})')
    return actual


def load_configuration(config_file: str, config_root: Optional[str] = None,
                       verify: bool = True) -> DeploymentConfiguration:
    """Load and integrity-check a deployment configuration (AU-02).

    config_file may be absolute or relative to config_root (the package config directory).
    """
    if config_root is None:
        config_root = os.path.dirname(os.path.dirname(os.path.abspath(config_file)))
    path = _resolve(config_root, config_file)
    if not os.path.isfile(path):
        raise ConfigurationError(f'deployment configuration missing: {path}')
    relative = os.path.relpath(path, config_root)
    with open(path, 'r', encoding='utf-8') as handle:
        data = yaml.safe_load(handle) or {}

    items = [relative, data.get('application_model', ''), data.get('catalogue', '')]
    digest = hashlib.sha256()
    release = ''
    if verify:
        manifest = load_manifest(config_root)
        release = str(manifest.get('release', ''))
        for item in items:
            if not item:
                raise ConfigurationError(f'{relative}: application_model and catalogue are required')
            digest.update(_check_digest(manifest, config_root, item).encode())
    else:
        for item in items:
            if item and os.path.isfile(_resolve(config_root, item)):
                digest.update(sha256_file(_resolve(config_root, item)).encode())

    deployment = str(data.get('deployment', ''))
    if deployment not in DEPLOYMENTS:
        raise ConfigurationError(f'{relative}: unknown deployment {deployment!r}')
    try:
        ceiling = Level.parse(data['ceiling'])
        initial = Level.parse(data.get('initial_level', 'L1'))
        loss = data.get('console_loss_level')
        loss_level = None if loss in (None, 'unchanged') else Level.parse(loss)
    except (KeyError, ValueError) as exc:
        raise ConfigurationError(f'{relative}: invalid level ({exc})') from exc
    if ceiling < Level.L1:
        raise ConfigurationError(f'{relative}: the ceiling must be at least L1')
    if initial < Level.L1 or initial > ceiling:
        raise ConfigurationError(f'{relative}: initial level must be within L1..ceiling')
    if loss_level is not None and (loss_level > ceiling or loss_level < Level.L1):
        raise ConfigurationError(f'{relative}: console-loss level must be within L1..ceiling')

    try:
        max_mode = parse_mode(data.get('max_mode', STATIC))
    except ValueError as exc:
        raise ConfigurationError(f'{relative}: {exc}') from exc
    allow_fault_injection = bool(data.get('allow_fault_injection', False))
    if deployment == 'DEPLOY_SOI' and allow_fault_injection:
        raise ConfigurationError(f'{relative}: fault injection is never available on the system of '
                                 f'interest (CO-12, noFaultInjectionOnSoi)')
    generator = _generator_settings(relative, data.get('configuration_generator'))
    verifier = _verifier_settings(relative, data.get('configuration_verifier'))

    if 'raise_only_on_ground' in data:
        # renamed key: refused, never ignored, so that P-6 cannot be switched off unnoticed
        raise ConfigurationError(f'{relative}: raise_only_on_ground was renamed raise_only_when_at_rest')
    switchable: List[str] = list(data.get('switchable_nodes', []) or [])
    effectors = dict(DEFAULT_EFFECTORS)
    unknown = set((data.get('effectors') or {})) - set(DEFAULT_EFFECTORS)
    if unknown:
        raise ConfigurationError(f'{relative}: unknown effectors {sorted(unknown)}')
    effectors.update({k: str(v) for k, v in (data.get('effectors') or {}).items()})
    return DeploymentConfiguration(
        name=os.path.splitext(os.path.basename(path))[0],
        deployment=deployment,
        ceiling=ceiling,
        console_loss_level=loss_level,
        initial_level=initial,
        raise_only_when_at_rest=bool(data.get('raise_only_when_at_rest', False)),
        allow_fault_injection=allow_fault_injection,
        fms_command_path_connected=bool(data.get('fms_command_path_connected', True)),
        shadow_stack_available=bool(data.get('shadow_stack_available', True)),
        switchable_nodes=tuple(switchable),
        reasoning_period_s=float(data.get('reasoning_period_s', 1.0)),
        heartbeat_period_s=float(data.get('heartbeat_period_s', 0.2)),
        stale_after_s=float(data.get('stale_after_s', 1.0)),
        console_timeout_s=float(data.get('console_timeout_s', 3.0)),
        confirmation_timeout_s=float(data.get('confirmation_timeout_s', 60.0)),
        reasoner=str(data.get('reasoner', 'python')),
        application_model_path=_resolve(config_root, data['application_model']),
        catalogue_path=_resolve(config_root, data['catalogue']),
        release=release,
        digest=digest.hexdigest(),
        log_dir=os.path.expanduser(str(data.get('log_dir', '~/.ros/a3sys'))),
        application=str(data.get('application', '') or ''),
        ros_adapter=str(data.get('ros_adapter', '') or ''),
        effectors=effectors,
        extra=dict(data.get('extra', {}) or {}),
        max_mode=max_mode,
        generator=generator,
        verifier=verifier,
    )


def _generator_settings(relative: str, data) -> GeneratorSettings:
    data = dict(data or {})
    unknown = set(data) - {'method', 'time_budget_s', 'max_candidates', 'plugin'}
    if unknown:
        raise ConfigurationError(f'{relative}: configuration_generator: unknown keys {sorted(unknown)}')
    method = str(data.get('method', 'SELF_MODEL_REASONING')).upper()
    if method not in GENERATION_METHODS:
        raise ConfigurationError(f'{relative}: configuration_generator: unknown method {method}')
    settings = GeneratorSettings(method, float(data.get('time_budget_s', 0.5)),
                                 int(data.get('max_candidates', 5)), str(data.get('plugin', '') or ''))
    if settings.max_candidates < 1 or settings.time_budget_s <= 0:
        raise ConfigurationError(f'{relative}: configuration_generator: budget and candidates must be positive')
    if method in ('CONSTRAINT_SOLVING', 'SEARCH_BASED') and not settings.plugin:
        raise ConfigurationError(f'{relative}: configuration_generator: {method} needs a plugin (IF-18)')
    return settings


def _verifier_settings(relative: str, data) -> VerifierSettings:
    data = dict(data or {})
    unknown = set(data) - {'method', 'time_budget_s', 'horizon_s', 'plugin'}
    if unknown:
        raise ConfigurationError(f'{relative}: configuration_verifier: unknown keys {sorted(unknown)}')
    method = str(data.get('method', 'NONE')).upper()
    if method not in VERIFICATION_METHODS:
        raise ConfigurationError(f'{relative}: configuration_verifier: unknown method {method}')
    settings = VerifierSettings(method, float(data.get('time_budget_s', 1.0)), float(data.get('horizon_s', 60.0)),
                                str(data.get('plugin', '') or ''))
    if method not in ('NONE', 'MOCK') and not settings.plugin:
        raise ConfigurationError(f'{relative}: configuration_verifier: {method} needs a plugin (IF-17)')
    return settings


def write_manifest(config_root: str, release: str) -> Dict:
    """Regenerate the release manifest (release tool, not used at run time)."""
    files = {}
    for sub in ('deployments', 'models'):
        folder = os.path.join(config_root, sub)
        for name in sorted(os.listdir(folder)):
            if name.endswith(('.yaml', '.yml')):
                rel = f'{sub}/{name}'
                files[rel] = sha256_file(os.path.join(config_root, rel))
    manifest = {'release': release, 'files': files}
    with open(os.path.join(config_root, MANIFEST_NAME), 'w', encoding='utf-8') as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write('\n')
    return manifest
