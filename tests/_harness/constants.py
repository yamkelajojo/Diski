"""Physical constants, football field geometry and surface presets.

All physical quantities use S.I. units (metres, seconds, kilograms). These
values are the *contract* the future engine implementation must honour; the
deterministic physics harness is built on top of them.
"""

from __future__ import annotations

import os
from pathlib import Path

# Repo root (the directory containing this checkout).
ROOT = Path(__file__).resolve().parents[2]

# -- generic physical constants ---------------------------------------------
GRAVITY = 9.80665          # m/s^2 standard gravity
AIR_DENSITY = 1.225        # kg/m^3 dry air at sea level

# -- football ball constants (FIFA "size 5") ---------------------------------
BALL_MASS = 0.43           # kg
BALL_RADIUS = 0.11         # m
BALL_DRAG_COEF = 0.25      # dimensionless drag coefficient
MAGNUS_COEF = 0.0175       # kg per (rad/s * m/s): Magnus force scale factor


class Field:
    """Association-football pitch geometry per the Laws of the Game."""

    length = 105.0              # m, goal line to goal line
    width = 68.0                # m, touchline to touchline
    goal_width = 7.32           # m
    goal_height = 2.44          # m
    penalty_area_length = 16.5  # m from goal line
    penalty_area_width = 40.32  # m total width
    goal_area_length = 5.5      # m from goal line
    goal_area_width = 18.32     # m total width
    centre_circle_radius = 9.15  # m
    penalty_spot_distance = 11.0  # m from goal line
    corner_arc_radius = 1.0     # m


class Surface:
    """Ground-interaction parameters governing ball roll/bounce behaviour.

    friction     : rolling friction deceleration factor (m/s^2 at v==0 limit)
    restitution  : bounciness (0..1) for the normal velocity component
    roughness    : 0..1 irregularity; adds deterministic bounce perturbation
    """

    def __init__(self, friction: float, restitution: float, roughness: float = 0.0):
        self.friction = float(friction)
        self.restitution = float(restitution)
        self.roughness = float(roughness)

    def __repr__(self) -> str:  # pragma: no cover - debug only
        return f"Surface(friction={self.friction}, restitution={self.restitution}, roughness={self.roughness})"


# Preset surfaces that must produce *measurably different* ball behaviour
# (BALL-PHY-003, WEATHER-001, PITCH-* requirements).
SURFACES = {
    "dry_professional": Surface(friction=0.35, restitution=0.62, roughness=0.02),
    "worn_grass": Surface(friction=0.28, restitution=0.58, roughness=0.25),
    "wet_pitch": Surface(friction=0.16, restitution=0.66, roughness=0.05),
    "rough_rural": Surface(friction=0.42, restitution=0.45, roughness=0.45),
}

DEFAULT_SURFACE = "dry_professional"


def tolerance_eps() -> float:
    """Numerical tolerance used for floating-point equality checks."""
    return 1e-6


def is_windows() -> bool:
    return os.name == "nt"
