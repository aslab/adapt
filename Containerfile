# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487)
# System  : FMS development image: ROS 2 Lyrical Luth (Ubuntu 26.04), MAVROS and the ArduPilot
#           ROS 2 (DDS) workspace. Base of the simulator image (simulator/Containerfile).
#           Multi-arch: amd64 and arm64 (Apple silicon).
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
# Build (from the repository root): podman build -t fms:latest .
ARG ROS_BASE_IMAGE=docker.io/library/ros:lyrical-ros-core
FROM ${ROS_BASE_IMAGE}

ARG USERNAME=oper
# Set your graphical environment.
ARG DISPLAY=:0
ARG XDG_RUNTIME_DIR=/run/user/1000
ARG XAUTHORITY="$XDG_RUNTIME_DIR/.mutter-Xwaylandauth*"

RUN apt-get update && apt-get upgrade -y && apt-get install -y sudo
COPY --chmod=755 initcnt /usr/bin
# Ubuntu 26.04 images ship a user "ubuntu" with UID 1000. Remove it so that $USERNAME gets
# UID 1000 and matches the host user under `podman run --userns=keep-id`.
RUN if id ubuntu >/dev/null 2>&1; then userdel -r ubuntu; fi
RUN useradd -m -s /bin/bash -G sudo $USERNAME && passwd -d $USERNAME
RUN echo "source /opt/ros/$ROS_DISTRO/setup.bash" >> /home/$USERNAME/.bashrc
RUN echo "$USERNAME ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/${USERNAME}
RUN chmod 0440 /etc/sudoers.d/${USERNAME}

RUN echo "#Graphics setup." >> /home/$USERNAME/.bashrc
RUN echo "export DISPLAY=$DISPLAY" >> /home/$USERNAME/.bashrc
RUN echo "export XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR" >> /home/$USERNAME/.bashrc
RUN echo "export XAUTHORITY=$XAUTHORITY" >> /home/$USERNAME/.bashrc

# Ardupilot Build dependencies.
RUN apt-get install -y git python3-colcon-core python3-colcon-bash python3-colcon-cmake \
    python3-colcon-ros python3-colcon-python-setup-py python3-colcon-package-selection \
    python3-colcon-parallel-executor python3-vcstool python3-rosdep
# Micro-XRCE-DDS-Gen dependencies. Its Gradle 7.6 wrapper cannot run on Java 25, the default
# Java of Ubuntu 26.04, so the generator is built and run with OpenJDK 17.
RUN apt-get install -y openjdk-17-jdk-headless
# MAVROS dependencies.
RUN apt-get install -y ros-${ROS_DISTRO}-mavros

USER $USERNAME
RUN mkdir -p /home/$USERNAME/fms/src
WORKDIR /home/$USERNAME/fms

# Ardupilot setup. ArduPilot's own repos files cover Humble and Jazzy only; ros2.lyrical.repos
# takes the Lyrical branch of the micro-ROS Agent.
COPY ros2/ros2.lyrical.repos /tmp/ros2.lyrical.repos
RUN vcs import --recursive --input /tmp/ros2.lyrical.repos src
# The ArduPilot prerequisites script makes a Python venv (~/venv-ardupilot) on Ubuntu 24.04 and
# later, because the system Python is externally managed (PEP 668).
RUN AP_DOCKER_BUILD=1 SKIP_AP_EXT_ENV=1 SKIP_AP_GRAPHIC_ENV=0 SKIP_AP_COV_ENV=1 \
    DO_AP_STM_ENV=0 DO_PYTHON_VENV_ENV=1 USER=$USERNAME \
    src/ardupilot/Tools/environment_install/install-prereqs-ubuntu.sh -y
RUN sudo rosdep init && rosdep update && \
    rosdep install --rosdistro ${ROS_DISTRO} --from-paths src --ignore-src -r -y \
        --skip-keys microxrcedds_agent

# Micro-XRCE-DDS-Gen setup.
RUN git clone --recurse-submodules --branch v4.7.0 \
    https://github.com/ardupilot/Micro-XRCE-DDS-Gen.git src/Micro-XRCE-DDS-Gen
WORKDIR /home/$USERNAME/fms/src/Micro-XRCE-DDS-Gen
RUN JAVA_HOME=$(dirname $(dirname $(readlink -f /usr/lib/jvm/java-17-openjdk-*/bin/java))) \
    ./gradlew assemble
RUN echo "export PATH=\$PATH:/home/$USERNAME/fms/src/Micro-XRCE-DDS-Gen/scripts" >> \
    ~/.ardupilot_env

# Build Ardupilot.
WORKDIR /home/$USERNAME/fms
# RUN commands are executed as `/bin/sh -c`, which in Ubuntu is /bin/dash. But we need /bin/bash
# to run commands in the ROS environment.
RUN /bin/bash -c "source /opt/ros/$ROS_DISTRO/setup.bash; \
    source ~/.ardupilot_env; \
    colcon build --packages-up-to ardupilot_dds_tests"

# Install Geographic-lib datasets required by MAVROS.
RUN sudo /opt/ros/$ROS_DISTRO/lib/mavros/install_geographiclib_datasets.sh

# Cleanup.
RUN sudo apt-get clean && sudo rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*
