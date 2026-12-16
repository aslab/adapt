# ASLab-UPM - A3Sys v3 - Tank example application of A3Sys (BSD-3-Clause)
import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'a3sys_tank'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('config/*.json')),
        (os.path.join('share', package_name, 'config', 'deployments'), glob('config/deployments/*.yaml')),
        (os.path.join('share', package_name, 'config', 'models'), glob('config/models/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ASLab-UPM',
    maintainer_email='aslab@upm.es',
    description='A3Sys v3 - Tank example: redundant temperature controllers managed by A3Sys',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={
        'console_scripts': [
            'a3sys_tank_console = a3sys_tank.console:main',
            'a3sys_tank_ci = a3sys_tank.ci:main',
        ],
    },
)
