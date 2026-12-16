# ASLab-UPM - A3Sys v3 - test path set-up of MyRobot in Gazebo (BSD-3-Clause)
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)                                         # a3sys_myrobot_gazebo
APPS = os.path.dirname(PKG)                                         # applications/myrobot
PKG_ROOT = os.path.normpath(os.path.join(APPS, '..', '..'))           # lyrical_pkg (source tree)
for p in (PKG, os.path.join(PKG, 'tools'), os.path.join(APPS, 'a3sys_myrobot_mockups'),
          os.path.join(PKG_ROOT, 'a3sys_mockups'), os.path.join(PKG_ROOT, 'a3sys')):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)
