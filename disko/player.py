"""Player profile + physical body.

Phase 1 delivered the physical body (bounded locomotion). Phase 3 extends the
profile to carry the FULL §13 attribute set — physical (S.I. for locomotion),
technical, mental and behavioural (0..100 ratings) — so personality, decision
and perception systems have real data to work with, mirroring the DB schema.
"""
from __future__ import annotations

import math

from disko.vec3 import Vec3

DEFAULT_MAX_SPEED = 8.5   # m/s
DEFAULT_ACCEL = 6.0       # m/s^2


def _rating(attrs: dict, key: str, default: float = 65.0) -> float:
    return float(attrs.get(key, default))


class PlayerProfile:
    """A player's full attribute set (§13).

    Physical fields are S.I. (m/s, m/s^2); technical/mental/behavioural
    fields are 0..100 ratings. Unknown keys are accepted and normalised.
    """

    def __init__(self, name: str = "", **attrs):
        self.name = name
        # -- physical (S.I.) -------------------------------------------------
        self.acceleration = float(attrs.get("acceleration", DEFAULT_ACCEL))
        self.sprint_speed = float(attrs.get("sprint_speed", DEFAULT_MAX_SPEED))
        self.height_cm = float(attrs.get("height_cm", 180.0))
        self.agility = _rating(attrs, "agility", 70)
        self.balance = _rating(attrs, "balance", 70)
        self.strength = _rating(attrs, "strength", 70)
        self.stamina = _rating(attrs, "stamina", 70)
        self.jumping = _rating(attrs, "jumping", 70)
        self.recovery = _rating(attrs, "recovery", 70)

        # -- technical (0..100) ---------------------------------------------
        self.first_touch = _rating(attrs, "first_touch")
        self.passing = _rating(attrs, "passing")
        self.crossing = _rating(attrs, "crossing")
        self.finishing = _rating(attrs, "finishing")
        self.ball_striking = _rating(attrs, "ball_striking")
        self.dribbling = _rating(attrs, "dribbling")
        self.weak_foot = _rating(attrs, "weak_foot")
        self.tackling = _rating(attrs, "tackling")
        self.heading = _rating(attrs, "heading")

        # -- mental (0..100) -------------------------------------------------
        self.composure = _rating(attrs, "composure")
        self.anticipation = _rating(attrs, "anticipation")
        self.positioning = _rating(attrs, "positioning")
        self.vision = _rating(attrs, "vision")
        self.decision_speed = _rating(attrs, "decision_speed")
        self.risk_tolerance = _rating(attrs, "risk_tolerance")
        self.concentration = _rating(attrs, "concentration")
        self.aggression = _rating(attrs, "aggression")
        self.creativity = _rating(attrs, "creativity")
        self.discipline = _rating(attrs, "discipline")

        # -- behavioural tendencies (0..100) ---------------------------------
        self.passing_risk = _rating(attrs, "passing_risk")
        self.dribbling_tendency = _rating(attrs, "dribbling_tendency")
        self.shooting_tendency = _rating(attrs, "shooting_tendency")
        self.pressing_intensity = _rating(attrs, "pressing_intensity")
        self.defensive_aggression = _rating(attrs, "defensive_aggression")
        self.positional_discipline = _rating(attrs, "positional_discipline")
        self.preferred_foot = attrs.get("preferred_foot", "Right")

    # -- helpers -------------------------------------------------------------
    @property
    def max_speed(self) -> float:
        return self.sprint_speed

    @property
    def turn_rate(self) -> float:
        return 2.0 * (self.agility / 100.0)

    def rating(self, attr: str) -> float:
        """Generic attribute lookup by name (personality / decision use)."""
        return float(getattr(self, attr))

    @staticmethod
    def attribute_keys() -> "tuple[str, ...]":
        """All §13 attribute keys (for cloning / degradation passes)."""
        return (
            "acceleration", "sprint_speed", "height_cm", "agility", "balance",
            "strength", "stamina", "jumping", "recovery",
            "first_touch", "passing", "crossing", "finishing", "ball_striking",
            "dribbling", "weak_foot", "tackling", "heading",
            "composure", "anticipation", "positioning", "vision",
            "decision_speed", "risk_tolerance", "concentration", "aggression",
            "creativity", "discipline",
            "passing_risk", "dribbling_tendency", "shooting_tendency",
            "pressing_intensity", "defensive_aggression",
            "positional_discipline", "preferred_foot",
        )


def max_turn_rate(profile: PlayerProfile, speed: float) -> float:
    if speed <= 0.05:
        return 8.0 * (profile.agility / 100.0)
    cap = profile.turn_rate
    dynamic = (profile.acceleration / max(speed, 0.05)) * (profile.agility / 100.0)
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
