# ===========================================================================================
# ASLab-UPM - A3Sys v3 - L0 replay command line (BSD-3-Clause)
# Baseline: A3Sys OpsCon v3.0 (L0 Offline / replay; S10; PF-05; VV-06)
# ===========================================================================================
"""Replay a recorded A3Sys log at L0 with the same release and self-model; report differences."""
import argparse
import os
import sys

from a3sys.core.config import ConfigurationError, load_configuration
from a3sys.core.core import replay_log
from a3sys.core.recorder import Recorder


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', help='A3Sys JSON-lines log')
    parser.add_argument('--deployment', required=True, help='deployment configuration name')
    parser.add_argument('--config-package', default='', help='application package holding config/ (e.g. a3sys_myrobot)')
    parser.add_argument('--config-root', default='', help='config directory (instead of --config-package)')
    parser.add_argument('--out', default='', help='directory of the replay log')
    args = parser.parse_args(argv)
    try:
        root = args.config_root
        if not root:
            from a3sys.ros.core_node import resolve_config_root
            root = resolve_config_root('', args.config_package)
        config = load_configuration(f'deployments/{args.deployment}.yaml', root)
    except ConfigurationError as exc:
        print(f'refused: {exc}', file=sys.stderr)
        return 2
    recorder = Recorder(args.out or os.path.join(config.log_dir, 'replay'), prefix='a3sys_replay')
    summary = replay_log(config, args.log, recorder)
    print(f'L0 replay: {summary["cycles"]} cycles, {summary["reproduced"]} decisions reproduced, '
          f'{summary["differing"]} differing; log {recorder.path}')
    return 0 if summary['differing'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
