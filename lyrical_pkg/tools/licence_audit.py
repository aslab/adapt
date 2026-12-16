#!/usr/bin/env python3
# ===========================================================================================
# ASLab-UPM - A3Sys v3 - open-source licence audit (OpsCon v3.0 CO-08, VV-08) (BSD-3-Clause)
# ===========================================================================================
"""Check that every package and every declared dependency of A3Sys has an open-source licence.

Reads the package.xml files under the given source folder, collects their own licence and their
dependencies, and checks each dependency against the table below (system packages and Python
modules). Exits 1 if a package has no OSI licence or a dependency is unknown or proprietary.
"""
import os
import sys
import xml.etree.ElementTree as ET

OSI = {'Apache-2.0', 'BSD-3-Clause', 'BSD-2-Clause', 'MIT', 'LGPL-3.0', 'LGPL-2.1', 'GPL-2.0',
       'GPL-3.0', 'AGPL-3.0', 'GPL-2.0-with-classpath-exception', 'PSF-2.0', 'EPL-2.0', 'MPL-2.0'}

# Dependency -> licence (ROS 2 Lyrical core packages are Apache-2.0 or BSD-3-Clause).
KNOWN = {
    'rclpy': 'Apache-2.0', 'std_msgs': 'Apache-2.0', 'diagnostic_msgs': 'Apache-2.0', 'sensor_msgs': 'Apache-2.0',
    'builtin_interfaces': 'Apache-2.0', 'geometry_msgs': 'Apache-2.0', 'launch': 'Apache-2.0',
    'launch_ros': 'Apache-2.0', 'launch_testing': 'Apache-2.0', 'ament_index_python': 'Apache-2.0',
    'ament_cmake': 'Apache-2.0', 'rosidl_default_generators': 'Apache-2.0',
    'rosidl_default_runtime': 'Apache-2.0', 'rosidl_interface_packages': 'Apache-2.0',
    'ament_lint_auto': 'Apache-2.0', 'ament_lint_common': 'Apache-2.0',
    'python3-pytest': 'MIT', 'python3-yaml': 'MIT', 'python3-tk': 'PSF-2.0',
    'python3-owlready2': 'LGPL-3.0', 'owlready2': 'LGPL-3.0',
    'default-jre-headless': 'GPL-2.0-with-classpath-exception',
    # Java reasoners shipped with Owlready2. Pellet 2.3.1 is dual-licensed AGPL-3.0 / commercial
    # (owlready2/pellet/LICENSE.txt); A3Sys runs it unmodified as a separate process.
    'pellet': 'AGPL-3.0', 'hermit': 'LGPL-3.0',
    'ardupilot_msgs': 'GPL-3.0', 'mavros_msgs': 'BSD-3-Clause',
    # MyRobot in Gazebo (a3sys_myrobot_gazebo): Gazebo bridge, Nav2, TF, RViz
    'action_msgs': 'Apache-2.0', 'nav_msgs': 'Apache-2.0', 'tf2_ros': 'BSD-3-Clause',
    'ros_gz_sim': 'Apache-2.0', 'ros_gz_bridge': 'Apache-2.0', 'nav2_msgs': 'Apache-2.0',
    'nav2_bringup': 'Apache-2.0', 'pointcloud_to_laserscan': 'BSD-3-Clause', 'rviz2': 'BSD-3-Clause',
}
EXTRA = ['owlready2', 'default-jre-headless', 'pellet', 'hermit']   # installed by the Containerfile
DEPENDENCY_TAGS = ('depend', 'build_depend', 'exec_depend', 'test_depend', 'buildtool_depend',
                   'build_export_depend', 'member_of_group')


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    root = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    own, deps = {}, {}
    for folder, _, files in os.walk(root):
        if 'package.xml' in files and '/build' not in folder and '/install' not in folder:
            tree = ET.parse(os.path.join(folder, 'package.xml')).getroot()
            name = tree.findtext('name')
            own[name] = tree.findtext('license')
            for tag in DEPENDENCY_TAGS:
                for element in tree.findall(tag):
                    deps.setdefault(element.text.strip(), set()).add(name)
    status = 0
    print('A3Sys packages:')
    for name, licence in sorted(own.items()):
        ok = licence in OSI
        status |= not ok
        print(f'  {"OK " if ok else "BAD"} {name:22} {licence}')
    print('Dependencies:')
    for dep in sorted(set(deps) | set(EXTRA)):
        if dep in own:
            continue
        licence = KNOWN.get(dep)
        ok = licence in OSI
        status |= not ok
        users = ', '.join(sorted(deps.get(dep, {'Containerfile'})))
        print(f'  {"OK " if ok else "BAD"} {dep:28} {licence or "UNKNOWN":34} ({users})')
    print('licence audit:', 'PASSED' if status == 0 else 'FAILED')
    return int(status)


if __name__ == '__main__':
    sys.exit(main())
