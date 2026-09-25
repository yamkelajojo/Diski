"""Deterministic reference ball-physics model used by the ball test suite.

This is NOT the engine implementation. It is the numerical *contract* the
engine's ball simulation must match within tolerance. The algorithms are:

* stratified (RK4) integration of translation
* - gravity
* - aerodynamic drag with a drag-crisis coefficient curve Cd(v)
* - Magnus side force F_m = 0.5 * rho * v^2 * A * C_MAGNUS * Sp,
    where Sp = omega * R / v is the spin parameter, along the unit vector
    (omega x v_hat) — magnitude anchored to Asai et al. (2007): ~4 m/s of
    lateral deflection at 26 m/s, 8 rev/s.
* ground contact: restitution bounce (inelastic below SETTLE_VZ) and constant
    rolling deceleration from the Surface surface parameters
* goal-line / crossbar classification for shot outcomes

The exact parameterisation and its published sources are in docs/PHYSICS.md.
"""
from __future__ import annotations

import math

from tests._harness.constants import (
    AIR_DENSITY,
    BALL_CROSS_SECTION,
    BALL_MASS,
    BALL_RADIUS,
    C_MAGNUS,
    CS_MAX,
    DEFAULT_SURFACE,
    Field,
    GRAVITY,
    SETTLE_VZ,
    SPIN_DECAY_AIR,
    SURFACES,
    drag_coefficient,
)
from tests._harness.vec import Vec3


class BallState:
    """Position (m), velocity (m/s) and angular velocity (rad/s)."""

    def __init__(self, pos: Vec3, vel: Vec3, angular: Vec3 | None = None):
        self.pos = pos
        self.vel = vel
        self.angular = angular if angular is not None else Vec3(0.0, 0.0, 0.0)

    def clone(self) -> "BallState":
        return BallState(self.pos, self.vel, self.angular)

    # ------------------------------------------------------------------
    # Aerodynamics
    # ------------------------------------------------------------------
    def spin_parameter_magnitude(self) -> float:
        """Spin parameter |Sp| = |omega| * R / |v| (dimensionless)."""
        v = self.vel.length()
        if v < 1e-9:
            return 0.0
        return self.angular.length() * BALL_RADIUS / v

    def magnus_force(self) -> Vec3:
        """Side force along the (omega x v_hat) direction.

        Magnitude = 0.5 * rho * v^2 * A * C_MAGNUS * Sp (Sp capped at CS_MAX),
        so the force is *exactly zero* when either velocity or spin is zero —
        a spinning stationary ball cannot accelerate itself horizontally
        (BALL-PHY-006 / P-001 energy conservation).
        """
        v = self.vel
        speed = v.length()
        omega = self.angular
        if speed < 1e-9 or omega.length() < 1e-9:
            return Vec3(0.0, 0.0, 0.0)
        sp = min(self.spin_parameter_magnitude(), CS_MAX)
        magnitude = 0.5 * AIR_DENSITY * speed * speed * BALL_CROSS_SECTION * C_MAGNUS * sp
        direction = omega.cross(v.normalized()).normalized()
        return direction * magnitude

    def drag_force(self) -> Vec3:
        speed = self.vel.length()
        if speed < 1e-9:
            return Vec3(0.0, 0.0, 0.0)
        cd = drag_coefficient(speed)
        magnitude = 0.5 * AIR_DENSITY * speed * speed * BALL_CROSS_SECTION * cd
        return self.vel.normalized() * (-magnitude)  # opposite to motion

    def forces(self) -> Vec3:
        """Total external aerodynamic + gravitational force (no ground term)."""
        return self.drag_force() + self.magnus_force() + Vec3(0.0, 0.0, -GRAVITY * BALL_MASS)

    def _derivatives(self):
        acceleration = self.forces() / BALL_MASS
        return self.vel, acceleration

    # ------------------------------------------------------------------
    # Integration
    # ------------------------------------------------------------------
    def integrate(self, dt: float, surface_name: str = DEFAULT_SURFACE) -> "BallState":
        """Advance dt seconds (stratified RK4) then resolve ground contact."""
        dt = float(dt)
        if dt <= 0.0:
            raise ValueError("timestep must be positive")

        def rhs(state):
            return state._derivatives()

        k1v, k1a = rhs(self)
        s2 = self.clone()
        s2.pos = self.pos + k1v * (dt / 2.0)
        s2.vel = self.vel + k1a * (dt / 2.0)
        k2v, k2a = rhs(s2)
        s3 = self.clone()
        s3.pos = self.pos + k2v * (dt / 2.0)
        s3.vel = self.vel + k2a * (dt / 2.0)
        k3v, k3a = rhs(s3)
        s4 = self.clone()
        s4.pos = self.pos + k3v * dt
        s4.vel = self.vel + k3a * dt
        k4v, k4a = rhs(s4)

        new_pos = self.pos + (k1v + k2v * 2.0 + k3v * 2.0 + k4v) * (dt / 6.0)
        new_vel = self.vel + (k1a + k2a * 2.0 + k3a * 2.0 + k4a) * (dt / 6.0)

        new_angular = self.angular * (1.0 - SPIN_DECAY_AIR * dt)
        return BallState(new_pos, new_vel, new_angular)._ground_response(surface_name)

    # ------------------------------------------------------------------
    # Ground contact
    # ------------------------------------------------------------------
    def _ground_response(self, surface_name: str) -> "BallState":
        surface = SURFACES[surface_name]
        pos = self.pos
        vel = self.vel

        if pos.z <= BALL_RADIUS and vel.z <= 0.0:
            # Normal bounce with restitution; deterministic roughness scatter
            # scales with impact speed. Below SETTLE_VZ the contact is
            # inelastic (the ball settles — no perpetual micro-bouncing).
            impact_speed = vel.length()
            bounce_vz = -vel.z * surface.restitution
            bounce_vz += surface.roughness * impact_speed * 0.01 * (1.0 if bounce_vz >= 0 else -1.0)
            if abs(vel.z) < SETTLE_VZ:
                bounce_vz = 0.0

            # Constant rolling deceleration along the horizontal plane.
            horizontal = Vec3(vel.x, vel.y, 0.0)
            hspeed = horizontal.length()
            dt = 1.0 / 120.0
            new_hspeed = max(hspeed - surface.rolling_decel * dt, 0.0)
            horizontal = (horizontal / hspeed * new_hspeed) if hspeed > 1e-12 else Vec3(0.0, 0.0, 0.0)

            pos = Vec3(pos.x, pos.y, BALL_RADIUS)
            vel = Vec3(horizontal.x, horizontal.y, max(bounce_vz, 0.0))
        return BallState(pos, vel, self.angular)

    # ------------------------------------------------------------------
    # Outcome classification helpers
    # ------------------------------------------------------------------
    def is_in_goal(self) -> bool:
        """True if the ball is inside a goal mouth."""
        p = self.pos
        return (
            abs(p.x) >= Field.length / 2.0
            and abs(p.y) <= Field.goal_width / 2.0
            and p.z <= Field.goal_height
        )


def default_ball(pos: "Vec3 | None" = None) -> BallState:
    """Ball at rest on the centre spot (or given position), on the ground."""
    p = pos if pos is not None else Vec3(0.0, 0.0, BALL_RADIUS)
    return BallState(p, Vec3(0.0, 0.0, 0.0))
