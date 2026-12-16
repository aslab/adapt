# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - AIRSHIP Awareness, Anticipation and Adaptation System
# Baseline: A3Sys OpsCon v3.0 (5.3.3 interfaces) / SysML A3SysArchitecture::Core::Application
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""ROS part of the application interface (see a3sys.core.application).

The generic core node subscribes /diagnostics, /a3sys/in/mission and
/a3sys/in/stack_configuration, and connects the effect points to the generic services named in
the deployment configuration (effectors). An application's ROS adapter adds the rest:

  create_inputs()       subscriptions to the system's own topics, written into the self-model
                        through core.selfmodel.observers and core.application;
  create_services()     application services offered by the core process (A-1: power demand);
  effector_entities()   transports that replace the generic ones, by effect point
                        ('reconfig', 'hardware', 'objective'), for systems whose reconfiguration
                        does not use the generic Reconfigure / SwitchLoad / CommandPath services.

Every callback that touches the core must hold `lock`.
"""
import threading
from typing import Callable, Dict, List, Tuple

from rclpy.node import Node

EntityFactory = Callable[[Node], Tuple[Dict[str, Callable], List[object]]]


class RosApplicationAdapter:
    def __init__(self, node: Node, core, lock: threading.RLock):
        self.node = node
        self.core = core
        self.application = core.application
        self.lock = lock

    def now(self) -> float:
        return self.node.get_clock().now().nanoseconds * 1e-9

    def create_inputs(self) -> None:
        """Subscriptions to the application's own input topics."""

    def create_services(self) -> None:
        """Application services offered by the core process."""

    def effector_entities(self) -> Dict[str, EntityFactory]:
        """Effector transports that replace the generic ones, by effect point name."""
        return {}
