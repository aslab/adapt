# ASLab-UPM - A3Sys v3 - test path set-up of the Tank example (BSD-3-Clause)
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)                                         # a3sys_tank
HUMBLE = os.path.normpath(os.path.join(PKG, '..', '..', '..'))      # humble_pkg (source tree)
for p in (PKG, os.path.join(HUMBLE, 'a3sys_mockups'), os.path.join(HUMBLE, 'a3sys')):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)
