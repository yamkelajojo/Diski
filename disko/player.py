"""Player profile + physical body (Phase 1 locomotion).

A player is a steering body with ordered speed/heading constraints:
    1. linear acceleration bound (cannot instantly reach sprint speed),
    2. speed / agility / balance dependent turn rate,
    3. hard maximum speed.

The profile mirrors the DB attribute structure (§13): acceleration,
sprint_speed, agility, balance, strength, stamina, jumping, recovery.
"""
from __future__ import annotations

import math

from disko.vec3 import Vec3

DEFAULT_MAX_SPEED = 8.5   # m/s (typical sprint)
DEFAULT_ACCEL = 6.0       # m/s^2


class PlayerProfile:
    def __init__(self, **attrs):
        self.acceleration = float(attrs.get("acceleration", DEFAULT_ACCEL))
        self.sprint_speed = float(attrs.get("sprint_speed", DEFAULT_MAX_SPEED))
        self.agility = float(attrs.get("agility", 0.7))
        self.balance = float(attrs.get("balance", 0.7))
        self.strength = float(attrs.get("strength", 0.7))
        self.stamina = float(attrs.get("stamina", 0.7))
        self.jumping = float(attrs.get("jumping", 0.7))
        self.recovery = float(attrs.get("recovery", 0.7))

    @property
    def max_speed(self) -> float:
        return self.sprint_speed

    @property
    def turn_rate(self) -> float:
        return 2.0 * self.agility


def max_turn_rate(profile: PlayerProfile, speed: float) -> float:
    """Speed/agility-dependent turn rate (rad/s); tightens at speed."""
    if speed <= 0.05:
        return 8.0 * profile.agility
    cap = profile.turn_rate
    dynamic = (profile.acceleration / max(speed, 0.05)) * profile.agility
    return min(cap, dynamic)


class Player:
    def __init__(self, profile: PlayerProfile | None = None, pos: Vec3 | None = None):
        self.profile = profile or PlayerProfile()
        self.pos = pos if pos is not None else Vec3(0.0, 0.0, 0.0)
        self.vel = Vec3(0.0, 0.0, 0.0)
        self.heading = Vec3(1.0, 0.0, 0.0)

    def speed(self) -> float:
        return self.vel.horizontal().length()

    def step(self, dt: float, desired: Vec3) -> None:
        """Advance toward `desired` (a world-space velocity) subject to
        acceleration and turn-rate constraints."""
        desired_speed = desired.length()
        max_change = self.profile.acceleration * dt
        max_dir = max_turn_rate(self.profile, self.speed()) * dt

        if max_dir < math.pi:
            desired_dir = desired.normalized()
            current_dir = self.vel.normalized() if self.speed() > 1e-9 else desired_dir
            angle = _signed_angle(current_dir, desired_dir)
            if abs(angle) > max_dir:
                clamped = _rotate(current_dir, math.copysign(max_dir, angle))
                desired = clamped * min(desired_speed, self.profile.max_speed)
            elif self.speed() > 1e-9:
                desired = desired_dir * min(desired_speed, self.profile.max_speed)
        elif desired_speed > 0:
            desired = desired.normalized() * min(desired_speed, self.profile.max_speed)

        dv = desired - self.vel
        if dv.length() > max_change:
            dv = dv.normalized() * max_change
        self.vel = self.vel + dv
        self.pos = self.pos + self.vel * dt
        if self.vel.length() > 1e-9:
            self.heading = self.vel.normalized()


def _signed_angle(a: Vec3, b: Vec3) -> float:
    return math.atan2(a.cross(b).z, a.dot(b))


def _rotate(v: Vec3, angle: float) -> Vec3:
    c, s = math.cos(angle), math.sin(angle)
    return Vec3(v.x * c - v.y * s, v.x * s + v.y * c, v.z)
