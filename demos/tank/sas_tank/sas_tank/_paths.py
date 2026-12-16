# ASLab-UPM - SAS v3 - Tank example: source-tree fallback for the entry points (BSD-3-Clause)
"""When the generic SAS packages are not installed (no colcon build), take them from the
repository checkout, so that `python -m sas_tank.console` runs from the source tree."""
import importlib.util
import os
import sys


def ensure() -> None:
    if importlib.util.find_spec('sas') and importlib.util.find_spec('sas_mockups'):
        return
    pkg_root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
    for package in ('sas', 'sas_mockups'):
        path = os.path.join(pkg_root, package)
        if os.path.isdir(path) and path not in sys.path:
            sys.path.insert(0, path)


ensure()
