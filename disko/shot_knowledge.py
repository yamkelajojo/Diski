"""Shot knowledge (Spec §25) — source-annotated velocities + rev-derived spin.

Speeds (m/s), from published studies [docs/GAME_INTELLIGENCE_RESEARCH.md]:

  driven (instep)   ~27.9 ± 1.3   (male instep kick)                 [1]
  volley            ~26.0          (first-time strike window, upper instep)
  finesse (inside)  26.9 (inside-foot) but *less driven* in game ~21
  header            ~18-20         (head speed, no run-up ~15-20 m/s)
  lofted / chip     ~17            (decelerating parabola)

Spin (rad/s), converted from measured revolution rates:
  finesse curl  = 7 rev/s -> ~44 rad/s (side spin) → Magnus curve
  lofted        = 4 rev/s -> ~25 rad/s (backspin) → dip/lift
  driven        = 0 (little-to-no spin; straight power)

The game thresholds match the flight-time tables the ball physics is
validated against (penalty ~26-35 m/s -> 0.3-0.5 s contact windows).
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
)
from disko.vec3 import Vec3

REV_TO_RAD = 2.0 * math.pi


class ShotKnowledge:
    """Do we know how hard this shot kind is, at what spin, and how it curves?"""

    VELOCITY = {
        "driven": 27.9,
        "volley": 26.0,
        "finesse": 21.0,
        "header": 18.0,
        "lofted": 17.0,
    }

    SPIN = {  # rad/s, rev-derived
        "driven": Vec3(0.0, 0.0, 0.0),
        "volley": Vec3(0.0, 0.0, 0.0),
        "finesse": Vec3(0.0, 0.0, -44.0),
        "header": Vec3(0.0, 0.0, 0.0),
        "lofted": Vec3(0.0, -25.0, 0.0),
    }

    REV = {"finesse": 7.0, "lofted": 4.0, "driven": 0.0, "volley": 0.0, "header": 0.0}

    @classmethod
    def speed(cls, kind: str, technique: float = 100.0, pressure: float = 0.0) -> float:
        if kind not in cls.VELOCITY:
            raise KeyError(f"unknown shot kind {kind!r}")
        t = technique / 100.0
        return cls.VELOCITY[kind] * (0.72 + 0.28 * t) * (1.0 - 0.4 * pressure)

    @classmethod
    def spin(cls, kind: str, technique: float = 100.0) -> Vec3:
        if kind not in cls.SPIN:
            raise KeyError(f"unknown shot kind {kind!r}")
        base = cls.SPIN[kind]
        return base * (0.7 + 0.3 * technique / 100.0)

    @classmethod
    def lateral_deviation_estimate(cls, kind: str, distance_m: float) -> float:
        """First-order Magnus lateral deflection (m), using the *same* Magnus
        force law as disko.ball:  F = 0.5·ρ·v²·A·C_m·sp,  sp=ωR/v.

        Cross-check: 26 m/s, 8 rev/s (~50 rad/s) deflects ~4 m/s laterally
        (Asai et al. wind tunnel) — i.e. OoM ~1-3 m over a 20-25 m flight."""
        if kind not in cls.REV:
            return 0.0
        rev = cls.REV[kind]
        if rev <= 0:
            return 0.0
        v = cls.VELOCITY[kind]
        omega = rev * REV_TO_RAD
        sp = min(omega * BALL_RADIUS / v, CS_MAX)
        a_lat = 0.5 * AIR_DENSITY * v * v * BALL_CROSS_SECTION * C_MAGNUS * sp / BALL_MASS
        t = distance_m / v
        return 0.5 * a_lat * t * t


def curve_presence(kind: str) -> bool:
    """Does this shot kind curve at all?"""
    return kind in ("finesse", "lofted")
