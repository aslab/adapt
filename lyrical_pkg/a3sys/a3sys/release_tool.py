# ===========================================================================================
# ASLab-UPM - A3Sys v3 - release tool (BSD-3-Clause)
# Baseline: OpsCon v3.0 (CO-07 releases; AU-02 integrity; DP-02)
# ===========================================================================================
"""Regenerate or verify config/release_manifest.json (sha256 of every configuration item)."""
import argparse
import os
import sys

from a3sys.core.config import ConfigurationError, load_configuration, write_manifest

from a3sys import __version__


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config_root', help='package config directory')
    parser.add_argument('--write', action='store_true', help='regenerate the manifest')
    parser.add_argument('--release', default=__version__)
    args = parser.parse_args(argv)
    if args.write:
        manifest = write_manifest(args.config_root, args.release)
        print(f'manifest written: {len(manifest["files"])} items, release {args.release}')
    status = 0
    for name in sorted(os.listdir(os.path.join(args.config_root, 'deployments'))):
        try:
            config = load_configuration(f'deployments/{name}', args.config_root)
            print(f'OK  {name}: {config.deployment} ceiling {config.ceiling.name}')
        except ConfigurationError as exc:
            print(f'BAD {name}: {exc}')
            status = 1
    return status


if __name__ == '__main__':
    sys.exit(main())
