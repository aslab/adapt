# ASLab-UPM - A3Sys v3 - MyRobot mockups: source-tree fallback for the entry points (BSD-3-Clause)
"""When the A3Sys packages are not installed (no colcon build), take them from the repository
checkout, so that `python -m a3sys_myrobot_mockups.console` runs from the source tree."""
import importlib.util
import os
import sys


def ensure() -> None:
    if all(importlib.util.find_spec(p) for p in ('a3sys', 'a3sys_mockups', 'a3sys_myrobot')):
        return
    here = os.path.dirname(os.path.abspath(__file__))
    myrobot = os.path.normpath(os.path.join(here, '..', '..'))              # applications/myrobot
    pkg_root = os.path.normpath(os.path.join(myrobot, '..', '..'))            # lyrical_pkg
    for path in (os.path.join(pkg_root, 'a3sys'), os.path.join(pkg_root, 'a3sys_mockups'),
                 os.path.join(myrobot, 'a3sys_myrobot')):
        if os.path.isdir(path) and path not in sys.path:
            sys.path.insert(0, path)


ensure()
