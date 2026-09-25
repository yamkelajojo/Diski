"""Physical ball simulation — the centre of the simulation.

Deterministic RK4 translation with drag crisis + Magnus + gravity, plus
ground contact (restitution bounce, rolling deceleration). This is the
implementation the ball contract tests validate; the numerical model is the
one provenance'd in docs/PHYSICS.md.
"""
from __future__ import annotations

import math

from disko.constants import (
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
from disko.vec3 import Vec3


class Ball:
    """Ball state: position (m), velocity (m/s), angular velocity (rad/s)."""

    def __init__(self, pos: Vec3, vel: Vec3, angular: Vec3 | None = None):
        self.pos = pos
        self.vel = vel
        self.angular = angular if angular is not None else Vec3(0.0, 0.0, 0.0)

    def clone(self) -> "Ball":
        return Ball(self.pos, self.vel, self.angular)

    # -- aerodynamics --------------------------------------------------------
    def spin_parameter_magnitude(self) -> float:
        v = self.vel.length()
        if v < 1e-9:
            return 0.0
        return self.angular.length() * BALL_RADIUS / v

    def magnus_force(self) -> Vec3:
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
        return self.vel.normalized() * (-magnitude)

    def forces(self) -> Vec3:
        return self.drag_force() + self.magnus_force() + Vec3(0.0, 0.0, -GRAVITY * BALL_MASS)

    def _derivatives(self):
        return self.vel, self.forces() / BALL_MASS

    # -- integration ---------------------------------------------------------
    def integrate(self, dt: float, surface_name: str = DEFAULT_SURFACE) -> "Ball":
        dt = float(dt)
        if dt <= 0.0:
            raise ValueError("timestep must be positive")

        def rhs(b):
            return b._derivatives()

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
        return Ball(new_pos, new_vel, new_angular)._ground_response(surface_name, dt)

    def _ground_response(self, surface_name: str, dt: float = 1.0 / 120.0) -> "Ball":
        surface = SURFACES[surface_name]
        pos, vel = self.pos, self.vel
        if pos.z <= BALL_RADIUS and vel.z <= 0.0:
            impact_speed = vel.length()
            bounce_vz = -vel.z * surface.restitution
            bounce_vz += surface.roughness * impact_speed * 0.01 * (1.0 if bounce_vz >= 0 else -1.0)
            if abs(vel.z) < SETTLE_VZ:
                bounce_vz = 0.0

            h = Vec3(vel.x, vel.y, 0.0)
            hspeed = h.length()
            new_hspeed = max(hspeed - surface.rolling_decel * dt, 0.0)
            h = (h / hspeed * new_hspeed) if hspeed > 1e-12 else Vec3()
            pos = Vec3(pos.x, pos.y, BALL_RADIUS)
            vel = Vec3(h.x, h.y, max(bounce_vz, 0.0))
        return Ball(pos, vel, self.angular)

    # -- helpers -------------------------------------------------------------
    def is_in_goal(self) -> bool:
        p = self.pos
        return (
            abs(p.x) >= Field.length / 2.0
            and abs(p.y) <= Field.goal_width / 2.0
            and p.z <= Field.goal_height
        )


def default_ball(pos: "Vec3 | None" = None) -> Ball:
    p = pos if pos is not None else Vec3(0.0, 0.0, BALL_RADIUS)
    return Ball(p, Vec3(0.0, 0.0, 0.0))
