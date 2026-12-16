# AIRSHIP simulator - Gazebo plugins for the WIG craft (Gazebo Harmonic, gz-sim8).
cmake_minimum_required(VERSION 3.16)
project(airship_sim_plugins LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE RelWithDebInfo)
endif()

find_package(gz-plugin2 REQUIRED COMPONENTS register)
find_package(gz-sim8 REQUIRED)

add_library(WigDynamics SHARED src/WigDynamics.cc)
target_link_libraries(WigDynamics
  PRIVATE
    gz-plugin2::register
    gz-sim8::gz-sim8)

install(TARGETS WigDynamics LIBRARY DESTINATION lib)
