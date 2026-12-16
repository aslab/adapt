// ===========================================================================================
// ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
// Project : AIRSHIP (Horizon Europe GA 101096487)
// System  : AIRSHIP simulator - Gazebo system with the dynamics of a WIG craft on and over water
// Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
// ===========================================================================================
#include "WigDynamics.hh"

#include <algorithm>
#include <cmath>
#include <optional>
#include <string>
#include <vector>

#include <gz/common/Console.hh>
#include <gz/math/Box.hh>
#include <gz/math/Plane.hh>
#include <gz/math/Pose3.hh>
#include <gz/math/Vector3.hh>
#include <gz/plugin/Register.hh>
#include <gz/sim/Joint.hh>
#include <gz/sim/Link.hh>
#include <gz/sim/Model.hh>
#include <sdf/Element.hh>

namespace airship_sim
{
namespace
{
/// Lift-curve slope of a finite wing of aspect ratio A [1/rad] (Helmbold).
double LiftSlope(double _aspectRatio)
{
  return 2.0 * GZ_PI * _aspectRatio /
         (2.0 + std::sqrt(_aspectRatio * _aspectRatio + 4.0));
}

/// Smooth step from 0 (x <= a) to 1 (x >= b).
double SmoothStep(double _x, double _a, double _b)
{
  const double t = std::clamp((_x - _a) / (_b - _a), 0.0, 1.0);
  return t * t * (3.0 - 2.0 * t);
}

/// Child value of an optional element, or the default.
template <typename T>
T Param(const sdf::ElementConstPtr &_elem, const std::string &_name, const T &_default)
{
  if (!_elem || !_elem->HasElement(_name))
    return _default;
  return _elem->Get<T>(_name, _default).first;
}

struct DisplacementBox
{
  gz::math::Pose3d pose;
  gz::math::Boxd box;
};

struct Surface
{
  std::string name;
  gz::math::Vector3d cp;
  gz::math::Vector3d forward{1, 0, 0};
  gz::math::Vector3d upward{0, 0, 1};
  double area{1.0};
  double aspectRatio{5.0};
  double cla{4.0};
  double alpha0{0.0};
  double alphaStall{0.25};
  double cd0{0.01};
  double oswald{0.85};
  std::string controlJointName;
  gz::sim::Joint controlJoint{gz::sim::kNullEntity};
  double controlClPerRad{0.0};
  double groundEffectSpan{0.0};  // 0: no ground effect
};
}  // namespace

class WigDynamicsPrivate
{
  public: gz::sim::Model model{gz::sim::kNullEntity};
  public: gz::sim::Link link{gz::sim::kNullEntity};
  public: bool valid{false};

  public: double surfaceZ{0.0};
  public: double rhoAir{1.225};
  public: double rhoWater{1025.0};
  public: double gravity{9.80665};
  public: double airDragArea{0.35};
  public: double minAirspeed{3.0};

  public: std::vector<DisplacementBox> boxes;
  public: std::vector<Surface> surfaces;

  // Hull
  public: gz::math::Vector3d keel{0, 0, -0.30};
  public: double length{3.8};
  public: double beam{0.6};
  public: double maxImmersion{0.45};
  public: double cdLongitudinal{0.30};
  public: double cdLateral{1.0};
  public: double clPlaning{0.60};
  public: double planingCpX{0.2};
  public: double heaveDamping{600.0};
  public: double rotationalDamping{150.0};

  public: void Hydrostatics(gz::sim::EntityComponentManager &_ecm,
                            const gz::math::Pose3d &_pose);
  public: void Hydrodynamics(gz::sim::EntityComponentManager &_ecm,
                             const gz::math::Pose3d &_pose);
  public: void Aerodynamics(gz::sim::EntityComponentManager &_ecm,
                            const gz::math::Pose3d &_pose);
};

//////////////////////////////////////////////////
WigDynamics::WigDynamics() : dataPtr(std::make_unique<WigDynamicsPrivate>())
{
}

//////////////////////////////////////////////////
WigDynamics::~WigDynamics() = default;

//////////////////////////////////////////////////
void WigDynamics::Configure(const gz::sim::Entity &_entity,
                            const std::shared_ptr<const sdf::Element> &_sdf,
                            gz::sim::EntityComponentManager &_ecm,
                            gz::sim::EventManager &)
{
  auto &d = *this->dataPtr;
  d.model = gz::sim::Model(_entity);
  if (!d.model.Valid(_ecm))
  {
    gzerr << "WigDynamics must be attached to a model.\n";
    return;
  }

  const auto linkName = _sdf->Get<std::string>("link_name", "base_link").first;
  d.link = gz::sim::Link(d.model.LinkByName(_ecm, linkName));
  if (!d.link.Valid(_ecm))
  {
    gzerr << "WigDynamics: link [" << linkName << "] not found.\n";
    return;
  }
  d.link.EnableVelocityChecks(_ecm, true);

  d.surfaceZ = _sdf->Get<double>("surface_z", d.surfaceZ).first;
  d.rhoAir = _sdf->Get<double>("air_density", d.rhoAir).first;
  d.rhoWater = _sdf->Get<double>("water_density", d.rhoWater).first;
  d.gravity = _sdf->Get<double>("gravity", d.gravity).first;
  d.airDragArea = _sdf->Get<double>("air_drag_area", d.airDragArea).first;
  d.minAirspeed = _sdf->Get<double>("min_airspeed", d.minAirspeed).first;

  if (const auto hydro = _sdf->FindElement("hydrostatics"))
  {
    for (auto e = hydro->FindElement("box"); e; e = e->GetNextElement("box"))
    {
      DisplacementBox b;
      b.pose = Param<gz::math::Pose3d>(e, "pose", gz::math::Pose3d::Zero);
      b.box = gz::math::Boxd(Param<gz::math::Vector3d>(e, "size", gz::math::Vector3d::Zero));
      d.boxes.push_back(b);
    }
  }

  const auto hull = _sdf->FindElement("hull");
  d.keel = Param<gz::math::Vector3d>(hull, "keel", d.keel);
  d.length = Param<double>(hull, "length", d.length);
  d.beam = Param<double>(hull, "beam", d.beam);
  d.maxImmersion = Param<double>(hull, "max_immersion", d.maxImmersion);
  d.cdLongitudinal = Param<double>(hull, "cd_longitudinal", d.cdLongitudinal);
  d.cdLateral = Param<double>(hull, "cd_lateral", d.cdLateral);
  d.clPlaning = Param<double>(hull, "cl_planing", d.clPlaning);
  d.planingCpX = Param<double>(hull, "planing_cp_x", d.planingCpX);
  d.heaveDamping = Param<double>(hull, "heave_damping", d.heaveDamping);
  d.rotationalDamping = Param<double>(hull, "rotational_damping", d.rotationalDamping);

  for (auto e = _sdf->FindElement("surface"); e; e = e->GetNextElement("surface"))
  {
    Surface s;
    s.name = e->Get<std::string>("name", "surface").first;
    s.cp = Param<gz::math::Vector3d>(e, "cp", s.cp);
    s.forward = Param<gz::math::Vector3d>(e, "forward", s.forward).Normalize();
    s.upward = Param<gz::math::Vector3d>(e, "upward", s.upward).Normalize();
    s.area = Param<double>(e, "area", s.area);
    s.aspectRatio = Param<double>(e, "aspect_ratio", s.aspectRatio);
    s.cla = Param<double>(e, "cla", LiftSlope(s.aspectRatio));
    s.alpha0 = Param<double>(e, "alpha0", s.alpha0);
    s.alphaStall = Param<double>(e, "alpha_stall", s.alphaStall);
    s.cd0 = Param<double>(e, "cd0", s.cd0);
    s.oswald = Param<double>(e, "oswald", s.oswald);
    s.controlJointName = Param<std::string>(e, "control_joint", "");
    s.controlClPerRad = Param<double>(e, "control_cl_per_rad", 0.0);
    s.groundEffectSpan = Param<double>(e, "ground_effect_span", 0.0);
    if (!s.controlJointName.empty())
    {
      s.controlJoint = gz::sim::Joint(d.model.JointByName(_ecm, s.controlJointName));
      if (!s.controlJoint.Valid(_ecm))
      {
        gzerr << "WigDynamics: control joint [" << s.controlJointName
              << "] of surface [" << s.name << "] not found.\n";
        return;
      }
      s.controlJoint.EnablePositionCheck(_ecm, true);
    }
    d.surfaces.push_back(s);
  }

  d.valid = true;
  gzmsg << "WigDynamics: " << d.boxes.size() << " displacement boxes, "
        << d.surfaces.size() << " aerodynamic surfaces, water surface at z = "
        << d.surfaceZ << " m.\n";
}

//////////////////////////////////////////////////
void WigDynamics::PreUpdate(const gz::sim::UpdateInfo &_info,
                            gz::sim::EntityComponentManager &_ecm)
{
  if (_info.paused || !this->dataPtr->valid)
    return;
  const auto pose = this->dataPtr->link.WorldPose(_ecm);
  if (!pose)
    return;

  this->dataPtr->Hydrostatics(_ecm, *pose);
  this->dataPtr->Hydrodynamics(_ecm, *pose);
  this->dataPtr->Aerodynamics(_ecm, *pose);
}

//////////////////////////////////////////////////
void WigDynamicsPrivate::Hydrostatics(gz::sim::EntityComponentManager &_ecm,
                                      const gz::math::Pose3d &_pose)
{
  for (const auto &b : this->boxes)
  {
    // The water plane in the box frame: a point x of the box is under water when
    // p.z + (R x).z < surfaceZ, i.e. x . (R^T z) < surfaceZ - p.z
    const gz::math::Pose3d boxWorld = _pose * b.pose;
    gz::math::Vector3d normal =
        boxWorld.Rot().RotateVectorReverse(gz::math::Vector3d::UnitZ);
    // gz-math's Box::VolumeBelow and CenterOfVolumeBelow fail when a component of the
    // plane normal is tiny but not zero (below about 1e-7 to 1e-9): the volume comes out
    // 0 or the centre is wrong. Rounding errors in the attitude produce such components
    // whenever the heading is not exactly 0 (e.g. a craft starting to the west), and the
    // craft then lost its buoyancy. Components below 1e-5 (a tilt of 1e-5 rad) are zeroed.
    constexpr double kTiny = 1e-5;
    if (std::abs(normal.X()) < kTiny) normal.X(0.0);
    if (std::abs(normal.Y()) < kTiny) normal.Y(0.0);
    normal.Normalize();
    const gz::math::Planed water(normal, this->surfaceZ - boxWorld.Pos().Z());

    const double volume = b.box.VolumeBelow(water);
    if (volume <= 0.0)
      continue;
    const auto centre = b.box.CenterOfVolumeBelow(water);
    if (!centre)
      continue;

    const gz::math::Vector3d force(0, 0, this->rhoWater * this->gravity * volume);
    const gz::math::Vector3d pointInLink = b.pose.Pos() + b.pose.Rot().RotateVector(*centre);
    this->link.AddWorldForce(_ecm, force, pointInLink);
  }
}

//////////////////////////////////////////////////
void WigDynamicsPrivate::Hydrodynamics(gz::sim::EntityComponentManager &_ecm,
                                       const gz::math::Pose3d &_pose)
{
  const auto vel = this->link.WorldLinearVelocity(_ecm);
  const auto angVel = this->link.WorldAngularVelocity(_ecm);
  if (!vel || !angVel)
    return;

  const gz::math::Vector3d keelWorld = _pose.Pos() + _pose.Rot().RotateVector(this->keel);
  const double immersion = std::min(this->surfaceZ - keelWorld.Z(), this->maxImmersion);
  if (immersion <= 0.0)
    return;  // Clear of the water: flying, or on land.

  const gz::math::Vector3d xb = _pose.Rot().RotateVector(gz::math::Vector3d::UnitX);
  const gz::math::Vector3d yb = _pose.Rot().RotateVector(gz::math::Vector3d::UnitY);
  const double u = vel->Dot(xb);
  const double vLat = vel->Dot(yb);
  const double halfRho = 0.5 * this->rhoWater;
  const double wet = std::min(1.0, 4.0 * immersion / this->maxImmersion);

  // Resistance along and across the hull, at mid-immersion
  const double resistance =
      -halfRho * this->cdLongitudinal * this->beam * immersion * u * std::abs(u);
  const double sideForce =
      -halfRho * this->cdLateral * this->length * immersion * vLat * std::abs(vLat);
  this->link.AddWorldForce(_ecm, xb * resistance + yb * sideForce,
                           this->keel + gz::math::Vector3d(0, 0, 0.5 * immersion));

  // Planing lift (forward motion only) and heave damping
  const double uFwd = std::max(u, 0.0);
  const double planing = halfRho * this->clPlaning * this->beam * immersion * uFwd * uFwd;
  const double heave = -this->heaveDamping * wet * vel->Z();
  this->link.AddWorldForce(_ecm, gz::math::Vector3d(0, 0, planing + heave),
                           this->keel + gz::math::Vector3d(this->planingCpX, 0, 0));

  // Rotational damping of the water
  this->link.AddWorldWrench(_ecm, gz::math::Vector3d::Zero,
                            -this->rotationalDamping * wet * *angVel);
}

//////////////////////////////////////////////////
void WigDynamicsPrivate::Aerodynamics(gz::sim::EntityComponentManager &_ecm,
                                      const gz::math::Pose3d &_pose)
{
  const auto linkVel = this->link.WorldLinearVelocity(_ecm);
  if (!linkVel)
    return;

  // Parasitic drag of the craft
  const double linkSpeed = linkVel->Length();
  if (linkSpeed > 1e-3)
  {
    this->link.AddWorldForce(
        _ecm, -0.5 * this->rhoAir * this->airDragArea * linkSpeed * *linkVel);
  }

  for (const auto &s : this->surfaces)
  {
    const auto vel = this->link.WorldLinearVelocity(_ecm, s.cp);
    if (!vel)
      continue;
    const gz::math::Vector3d forward = _pose.Rot().RotateVector(s.forward);
    const gz::math::Vector3d upward = _pose.Rot().RotateVector(s.upward);
    const gz::math::Vector3d spanDir = forward.Cross(upward).Normalized();

    // Airflow in the plane of the section (still air: airflow = -velocity)
    const gz::math::Vector3d v = *vel - spanDir * vel->Dot(spanDir);
    const double speed = v.Length();
    if (speed < this->minAirspeed)
      continue;

    const double alpha = std::atan2(-v.Dot(upward), v.Dot(forward));
    const double alphaEff = alpha - s.alpha0;
    const double q = 0.5 * this->rhoAir * speed * speed;

    // Ground effect
    double phi = 1.0;
    double kLift = 1.0;
    if (s.groundEffectSpan > 0.0)
    {
      const gz::math::Vector3d cpWorld = _pose.Pos() + _pose.Rot().RotateVector(s.cp);
      const double hb = std::max(cpWorld.Z() - this->surfaceZ, 0.01 * s.groundEffectSpan) /
                        s.groundEffectSpan;
      const double x = 16.0 * hb;
      phi = std::max(x * x / (1.0 + x * x), 0.05);
      kLift = LiftSlope(s.aspectRatio / phi) / LiftSlope(s.aspectRatio);
    }

    double delta = 0.0;
    if (s.controlJoint.Entity() != gz::sim::kNullEntity)
    {
      const auto pos = s.controlJoint.Position(_ecm);
      if (pos && !pos->empty())
        delta = pos->front();
    }

    // Attached flow: linear lift and induced drag; separated flow: flat plate
    const double stall = SmoothStep(std::abs(alphaEff), s.alphaStall, s.alphaStall + 0.15);
    const double clAttached = s.cla * kLift * alphaEff + s.controlClPerRad * delta;
    const double cdAttached = s.cd0 + phi * clAttached * clAttached /
                                          (GZ_PI * s.oswald * s.aspectRatio);
    const double clPlate = std::sin(2.0 * alphaEff);
    const double cdPlate = s.cd0 + 2.0 * std::sin(alphaEff) * std::sin(alphaEff);
    const double cl = (1.0 - stall) * clAttached + stall * clPlate;
    const double cd = (1.0 - stall) * cdAttached + stall * cdPlate;

    const gz::math::Vector3d liftDir = spanDir.Cross(v).Normalized();
    const gz::math::Vector3d dragDir = -v / speed;
    const gz::math::Vector3d force = q * s.area * (cl * liftDir + cd * dragDir);
    this->link.AddWorldForce(_ecm, force, s.cp);
  }
}

}  // namespace airship_sim

GZ_ADD_PLUGIN(airship_sim::WigDynamics,
              gz::sim::System,
              airship_sim::WigDynamics::ISystemConfigure,
              airship_sim::WigDynamics::ISystemPreUpdate)

GZ_ADD_PLUGIN_ALIAS(airship_sim::WigDynamics, "airship_sim::WigDynamics")
