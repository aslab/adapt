# AIRSHIP simulator - Gazebo plugins for the WIG craft.
# Gazebo Jetty (gz-sim 10, paired with ROS 2 Lyrical) by default; Gazebo Harmonic (gz-sim 8)
# with GZ_VERSION=harmonic. Jetty dropped the major version from the package and target names.
cmake_minimum_required(VERSION 3.16)
project(airship_sim_plugins LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE RelWithDebInfo)
endif()

if(NOT DEFINED ENV{GZ_VERSION} OR "$ENV{GZ_VERSION}" STREQUAL "jetty")
  find_package(gz-plugin REQUIRED COMPONENTS register)
  find_package(gz-sim REQUIRED)
  set(GZ_PLUGIN_TARGET gz-plugin::register)
  set(GZ_SIM_TARGET gz-sim::gz-sim)
  message(STATUS "Building against Gazebo Jetty")
elseif("$ENV{GZ_VERSION}" STREQUAL "harmonic")
  find_package(gz-plugin2 REQUIRED COMPONENTS register)
  find_package(gz-sim8 REQUIRED)
  set(GZ_PLUGIN_TARGET gz-plugin2::register)
  set(GZ_SIM_TARGET gz-sim8::gz-sim8)
  message(STATUS "Building against Gazebo Harmonic")
else()
  message(FATAL_ERROR "Unsupported GZ_VERSION: $ENV{GZ_VERSION} (use jetty or harmonic)")
endif()

add_library(WigDynamics SHARED src/WigDynamics.cc)
target_link_libraries(WigDynamics
  PRIVATE
    ${GZ_PLUGIN_TARGET}
    ${GZ_SIM_TARGET})

install(TARGETS WigDynamics LIBRARY DESTINATION lib)
