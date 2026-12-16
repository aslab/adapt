# ASLab-UPM - SAS v3 - headless scenario regression of the MyRobot example (BSD-3-Clause)
"""Run the MyRobot scenarios at every applicable level headless (generic runner sas_mockups.ci)."""
import sys

from sas_mockups.ci import run_suite

from . import harness


def main(argv=None) -> int:
    return run_suite(harness, argv, default_config='myrobot_m')


if __name__ == '__main__':
    sys.exit(main())
