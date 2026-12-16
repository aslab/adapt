# ASLab-UPM - SAS v3 - test path set-up of MyRobot in Gazebo (BSD-3-Clause)
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)                                         # sas_myrobot_gazebo
APPS = os.path.dirname(PKG)                                         # demos/myrobot
PKG_ROOT = os.path.normpath(os.path.join(APPS, '..', '..'))           # repository top folder (source tree)
for p in (PKG, os.path.join(PKG, 'tools'), os.path.join(APPS, 'sas_myrobot_mockups'),
          os.path.join(PKG_ROOT, 'sas_mockups'), os.path.join(PKG_ROOT, 'sas')):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)
