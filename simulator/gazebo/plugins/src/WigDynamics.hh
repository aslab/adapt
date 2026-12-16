// ===========================================================================================
// ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
// Project : AIRSHIP (Horizon Europe GA 101096487)
// System  : AIRSHIP simulator - Gazebo system with the dynamics of a WIG craft on and over water
// Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
// ===========================================================================================
#ifndef AIRSHIP_SIM_WIG_DYNAMICS_HH_
#define AIRSHIP_SIM_WIG_DYNAMICS_HH_

#include <memory>

#include <gz/sim/System.hh>

namespace airship_sim
{
  class WigDynamicsPrivate;

  /// \brief Air and water forces on a wing-in-ground (WIG) craft.
  ///
  /// One system for everything that acts on the craft besides gravity, contacts and
  /// thrust, so that the craft behaves both as a boat and as an aircraft flying close to
  /// the water:
  ///
  /// - **Hydrostatics.** Buoyancy of a set of displacement boxes (hull, floats), computed
  ///   from the volume of each box under the water plane and applied at its centre of
  ///   buoyancy, so heel and trim produce righting moments.
  /// - **Hydrodynamics.** While the keel is under the surface: quadratic resistance along
  ///   and across the hull, planing lift that grows with speed, heave and rotational
  ///   damping.
  /// - **Aerodynamic surfaces** (wing halves, tail, fin): lift and drag from the local
  ///   airflow, linear up to the stall and flat plate beyond it, with an optional control
  ///   joint (aileron, elevator, rudder). Below <min_airspeed> a surface gives no force,
  ///   so a craft drifting or bobbing on the water is not pushed by spurious lift.
  /// - **Ground effect** on the surfaces that declare <ground_effect_span>: at height h
  ///   above the water the induced drag falls by phi = (16 h/b)^2 / (1 + (16 h/b)^2)
  ///   (McCormick) and the lift slope grows to that of a wing of aspect ratio AR/phi
  ///   (Helmbold).
  /// - **Parasitic air drag** of the craft.
  ///
  /// The water is the plane z = <surface_z>; the sea is calm. Over land the surface
  /// height used for ground effect is still the sea level.
  ///
  /// SDF parameters:
  ///
  ///   <link_name>base_link</link_name>      link that carries the forces
  ///   <surface_z>0</surface_z>              [m]
  ///   <air_density>1.225</air_density>      [kg/m^3]
  ///   <water_density>1025</water_density>   [kg/m^3]
  ///   <gravity>9.80665</gravity>            [m/s^2]
  ///   <air_drag_area>0.35</air_drag_area>   CD0 x area of hull, floats, pylons [m^2]
  ///   <min_airspeed>3</min_airspeed>        [m/s]
  ///   <hydrostatics>
  ///     <box><pose>x y z r p y</pose><size>sx sy sz</size></box>   (link frame)
  ///   </hydrostatics>
  ///   <hull>
  ///     <keel>0 0 -0.30</keel>  <length>3.8</length>  <beam>0.6</beam>
  ///     <max_immersion>0.45</max_immersion>
  ///     <cd_longitudinal>0.30</cd_longitudinal>  <cd_lateral>1.0</cd_lateral>
  ///     <cl_planing>0.60</cl_planing>  <planing_cp_x>0.2</planing_cp_x>
  ///     <heave_damping>600</heave_damping>  <rotational_damping>150</rotational_damping>
  ///   </hull>
  ///   <surface name="...">                  any number of them
  ///     <cp>x y z</cp>                      aerodynamic centre, link frame [m]
  ///     <forward>1 0 0</forward>  <upward>0 0 1</upward>   chord and lift directions
  ///     <area>2.75</area>  <aspect_ratio>5.5</aspect_ratio>
  ///     <cla>4.4</cla>                      lift slope out of ground effect [1/rad]
  ///     <alpha0>-0.08</alpha0>              zero-lift angle of attack [rad]
  ///     <alpha_stall>0.22</alpha_stall>     stall, measured from alpha0 [rad]
  ///     <cd0>0.01</cd0>  <oswald>0.85</oswald>
  ///     <control_joint>aileron_left_joint</control_joint>
  ///     <control_cl_per_rad>-1.0</control_cl_per_rad>
  ///     <ground_effect_span>5.5</ground_effect_span>
  ///   </surface>
  class WigDynamics
      : public gz::sim::System,
        public gz::sim::ISystemConfigure,
        public gz::sim::ISystemPreUpdate
  {
    public: WigDynamics();
    public: ~WigDynamics() override;

    public: void Configure(const gz::sim::Entity &_entity,
                           const std::shared_ptr<const sdf::Element> &_sdf,
                           gz::sim::EntityComponentManager &_ecm,
                           gz::sim::EventManager &_eventMgr) override;

    public: void PreUpdate(const gz::sim::UpdateInfo &_info,
                           gz::sim::EntityComponentManager &_ecm) override;

    private: std::unique_ptr<WigDynamicsPrivate> dataPtr;
  };
}

#endif
