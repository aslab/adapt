# ===========================================================================================
# ASLab-UPM - A3Sys v3 - headless scenario regression of A3Sys-M, A-1 application (BSD-3-Clause)
# Baseline: A3Sys OpsCon v3.0 (S14 step 5; DP-04; VV-01) / SysML MockupScenarioRegression
# ===========================================================================================
"""Run the A-1 scenarios S1-S19 at every applicable level headless (generic runner a3sys_mockups.ci)."""
import sys

from a3sys_mockups.ci import run_suite

from . import harness


def main(argv=None) -> int:
    return run_suite(harness, argv, default_config='a3sys_m')


if __name__ == '__main__':
    sys.exit(main())
