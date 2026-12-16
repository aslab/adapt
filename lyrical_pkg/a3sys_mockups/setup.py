# ASLab-UPM - A3Sys v3 (BSD-3-Clause)

from setuptools import find_packages, setup

package_name = 'a3sys_mockups'

setup(
    name=package_name,
    version='3.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ASLab-UPM',
    maintainer_email='aslab@upm.es',
    description='A3Sys generic headless harness and scenario runner (mockup worlds are in the application packages)',
    license='BSD-3-Clause',
    extras_require={'test': ['pytest']},
    entry_points={'console_scripts': []},
)
