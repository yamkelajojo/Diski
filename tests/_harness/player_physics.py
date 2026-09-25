"""Deterministic reference locomotion model used by player-physics tests.

Models a player as a steering physical body with bounded acceleration, a
speed-dependent turn-rate limit and velocity-aligned heading. All quantities
are S.I. units. These functions are the *contract* the engine locomotion
system must satisfy (PLAYER-LOC-*), not the engine implementation.
"""

from __future__ import annotations

import math

from tests._harness.vec import Vec3


class LocomotionConfig:
    """Physical limits of a player body."""

    def __init__(
        self,
        acceleration: float,
        max_speed: float,
        agility: float,          # turn rate scale factor (0..1)
        deceleration: float,     # braking magnitude (m/s^2)
        balance: float = 1.0,
    ):
        self.acceleration = float(acceleration)
        self.max_speed = float(max_speed)
        self.agility = float(agility)
        self.deceleration = float(deceleration)
        self.balance = float(balance)

    @property
    def turn_rate(self) -> float:
        # rad/s achievable at top speed; agility scales it.
        base = 2.0
        return base * self.agility


def realistically_reachable_speed(config: LocomotionConfig, time: float) -> float:
    """Maximum speed a stationary player can reach from rest in `time` seconds
    without violating the configured acceleration bound: v <= a * t."""
    return min(config.acceleration * time, config.max_speed)


def braking_distance(config: LocomotionConfig, v0: float) -> float:
    """Physics minimum stopping distance for v0 -> 0 at constant deceleration."""
    if v0 <= 0.0:
        return 0.0
    return (v0 * v0) / (2.0 * config.deceleration)


def max_turn_rate(config: LocomotionConfig, speed: float) -> float:
    """Maximum angular turn rate (rad/s) at a given speed.

    Turning capability grows sub-linearly with speed and is capped; at very
    low speed a player may rotate freely, at high speed the cap dominates.
    """
    if speed <= 0.05:
        return 8.0 * config.agility
    cap = config.turn_rate
    dynamic = (config.acceleration / max(speed, 0.05)) * config.agility
    return min(cap, dynamic)


class PlayerBody:
    """Reference player-body state used to test energy/speed invariants."""

    def __init__(self, config: LocomotionConfig, pos: Vec3 | None = None, vel: Vec3 | None = None):
        self.config = config
        self.pos = pos if pos is not None else Vec3(0.0, 0.0, 0.0)
        self.vel = vel if vel is not None else Vec3(0.0, 0.0, 0.0)
        self.heading = Vec3(1.0, 0.0, 0.0)  # facing +x

    def speed(self) -> float:
        return self.vel.horizontal().length()

    def desirable_speed(self, target_speed: float) -> float:
        """Speed this frame's update should be allowed to request."""
        return min(target_speed, self.config.max_speed)

    def step(self, dt: float, desired_velocity: Vec3) -> None:
        """Advance position/velocity toward a desired velocity subject to
        acceleration and turn-rate bounds."""
        desired = desired_velocity
        desired_speed = desired.length()

        # -- speed constraint -------------------------------------------------
        current = self.vel
        dv = desired - current
        max_speed_change = self.config.acceleration * dt

        # -- direction constraint (turn rate) --------------------------------
        speed = current.length()
        max_direction_delta = max_turn_rate(self.config, speed) * dt
        if max_direction_delta < math.pi:
            desired_dir = desired.normalized()
            current_dir = current.normalized() if speed > 1e-9 else desired_dir
            angle = _signed_angle(current_dir, desired_dir)
            if abs(angle) > max_direction_delta:
                clamped = _rotate(current_dir, math.copysign(max_direction_delta, angle))
                desired = clamped * min(desired_speed, self.config.max_speed)
            elif speed > 1e-9:
                desired = desired_dir * min(desired_speed, self.config.max_speed)
        else:
            desired = desired.normalized() * min(desired_speed, self.config.max_speed) if desired_speed > 0 else Vec3()

        dv2 = desired - current
        if dv2.length() > max_speed_change:
            dv2 = dv2.normalized() * max_speed_change
        self.vel = current + dv2
        self.pos = self.pos + self.vel * dt
        self.heading = self.vel.normalized() if self.vel.length() > 1e-9 else self.heading


def _signed_angle(a: Vec3, b: Vec3) -> float:
    cross = a.cross(b).z
    dot = a.dot(b)
    return math.atan2(cross, dot)


def _rotate(v: Vec3, angle: float) -> Vec3:
    c, s = math.cos(angle), math.sin(angle)
    return Vec3(v.x * c - v.y * s, v.x * s + v.y * c, v.z)
