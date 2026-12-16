# ASLab-UPM - SAS v3 - MyRobot mockups: source-tree fallback for the entry points (BSD-3-Clause)
"""When the SAS packages are not installed (no colcon build), take them from the repository
checkout, so that `python -m sas_myrobot_mockups.console` runs from the source tree."""
import importlib.util
import os
import sys


def ensure() -> None:
    if all(importlib.util.find_spec(p) for p in ('sas', 'sas_mockups', 'sas_myrobot')):
        return
    here = os.path.dirname(os.path.abspath(__file__))
    myrobot = os.path.normpath(os.path.join(here, '..', '..'))              # demos/myrobot
    pkg_root = os.path.normpath(os.path.join(myrobot, '..', '..'))            # repository top folder
    for path in (os.path.join(pkg_root, 'sas'), os.path.join(pkg_root, 'sas_mockups'),
                 os.path.join(myrobot, 'sas_myrobot')):
        if os.path.isdir(path) and path not in sys.path:
            sys.path.insert(0, path)


ensure()
