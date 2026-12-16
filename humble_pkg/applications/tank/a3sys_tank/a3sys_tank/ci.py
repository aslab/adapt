# ASLab-UPM - A3Sys v3 - headless scenario regression of the Tank example (BSD-3-Clause)
"""Run the Tank scenarios at every applicable level headless (generic runner a3sys_mockups.ci)."""
import sys

from . import _paths  # noqa: F401  (source-tree fallback, before any a3sys import)
from a3sys_mockups.ci import run_suite  # noqa: E402

from . import harness  # noqa: E402


def main(argv=None) -> int:
    return run_suite(harness, argv, default_config='tank_m')


if __name__ == '__main__':
    sys.exit(main())
