# ASLab-UPM - SAS v3 - tests of the MyRobot example application (BSD-3-Clause)
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)                                         # sas_myrobot
PKG_ROOT = os.path.normpath(os.path.join(PKG, '..', '..', '..'))      # repository top folder (source tree)
for p in (PKG, os.path.join(PKG_ROOT, 'sas')):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)
