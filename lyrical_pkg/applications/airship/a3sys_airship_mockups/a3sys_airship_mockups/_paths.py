# ASLab-UPM - A3Sys v3 - A-1 mockups: source-tree fallback for the entry points (BSD-3-Clause)
"""When the A3Sys packages are not installed (no colcon build), take them from the repository
checkout, so that `python -m a3sys_airship_mockups.console` runs from the source tree."""
import importlib.util
import os
import sys


def ensure() -> None:
    if all(importlib.util.find_spec(p) for p in ('a3sys', 'a3sys_mockups', 'a3sys_airship')):
        return
    here = os.path.dirname(os.path.abspath(__file__))
    airship = os.path.normpath(os.path.join(here, '..', '..'))              # applications/airship
    pkg_root = os.path.normpath(os.path.join(airship, '..', '..'))            # lyrical_pkg
    for path in (os.path.join(pkg_root, 'a3sys'), os.path.join(pkg_root, 'a3sys_mockups'),
                 os.path.join(airship, 'a3sys_airship')):
        if os.path.isdir(path) and path not in sys.path:
            sys.path.insert(0, path)


ensure()
