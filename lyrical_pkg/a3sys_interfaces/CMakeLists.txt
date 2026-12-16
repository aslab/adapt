# ASLab-UPM - A3Sys v3 - ROS 2 interface definitions (BSD-3-Clause)
cmake_minimum_required(VERSION 3.10)
project(a3sys_interfaces)

find_package(ament_cmake REQUIRED)
find_package(builtin_interfaces REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/A3SysSummary.msg" "msg/Advisory.msg" "msg/Anticipation.msg" "msg/AuthorityState.msg" "msg/DecisionRecord.msg" "msg/EntityStatus.msg" "msg/HostStatus.msg" "msg/LevelChange.msg" "msg/LogRecord.msg" "msg/MissionState.msg" "msg/SituationUpdate.msg" "msg/StackConfiguration.msg" "msg/ValueChange.msg" 
  "srv/CommandPath.srv" "srv/ConfirmAdaptation.srv" "srv/GetReadiness.srv" "srv/InjectFault.srv" "srv/MigrateNodes.srv" "srv/PreApprove.srv" "srv/Reconfigure.srv" "srv/SelectScenario.srv" "srv/SetLevel.srv" "srv/SetMode.srv" "srv/StartReplay.srv" "srv/SwitchLoad.srv" "srv/ValidateTrajectory.srv" 
  DEPENDENCIES builtin_interfaces
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
