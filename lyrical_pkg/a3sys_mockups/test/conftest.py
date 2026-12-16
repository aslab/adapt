# ASLab-UPM - A3Sys v3 - test path set-up of the generic mockup harness (BSD-3-Clause)
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
A3SYS = os.path.join(os.path.dirname(PKG), 'a3sys')
for p in (PKG, A3SYS):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)
