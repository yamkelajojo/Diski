"""Engine constants — physical quantities, field geometry, surface presets.

Mirrors the test-contract values in tests/_harness/constants.py (single
source of truth duplicated deliberately: implementation must satisfy — and
may refine — the reference *within tolerance*, but never contradict it).
"""
from __future__ import annotations

# generic physics
GRAVITY = 9.80665          # m/s^2
AIR_DENSITY = 1.225        # kg/m^3

# size-5 ball
BALL_MASS = 0.43           # kg
BALL_RADIUS = 0.11         # m
BALL_CROSS_SECTION = 0.0380  # m^2

# drag crisis
DRAG_CD_LOW_SPEED = 0.45
DRAG_CD_HIGH_SPEED = 0.20
DRAG_CRISIS_SPEED_LO = 14.0
DRAG_CRISIS_SPEED_HI = 20.0

# Magnus
C_MAGNUS = 1.0
CS_MAX = 0.4

# ground / rolling
SPIN_DECAY_AIR = 0.15
SETTLE_VZ = 0.4

# simulation
FIXED_DT = 1.0 / 120.0


class Field:
    length = 105.0
    width = 68.0
    goal_width = 7.32
    goal_height = 2.44
    penalty_area_length = 16.5
    penalty_area_width = 40.32
    goal_area_length = 5.5
    goal_area_width = 18.32
    centre_circle_radius = 9.15
    penalty_spot_distance = 11.0
    corner_arc_radius = 1.0


class Surface:
    def __init__(self, rolling_decel: float, restitution: float, roughness: float = 0.0):
        self.rolling_decel = float(rolling_decel)
        self.restitution = float(restitution)
        self.roughness = float(roughness)

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"Surface(rolling_decel={self.rolling_decel}, "
            f"restitution={self.restitution}, roughness={self.roughness})"
        )


SURFACES = {
    "dry_professional": Surface(3.92, 0.62, 0.02),
    "worn_grass": Surface(4.90, 0.56, 0.28),
    "wet_pitch": Surface(2.74, 0.66, 0.05),
    "rough_rural": Surface(5.88, 0.45, 0.45),
}

DEFAULT_SURFACE = "dry_professional"


def drag_coefficient(speed: float) -> float:
    if speed <= DRAG_CRISIS_SPEED_LO:
        return DRAG_CD_LOW_SPEED
    if speed >= DRAG_CRISIS_SPEED_HI:
        return DRAG_CD_HIGH_SPEED
    t = (speed - DRAG_CRISIS_SPEED_LO) / (DRAG_CRISIS_SPEED_HI - DRAG_CRISIS_SPEED_LO)
    return DRAG_CD_LOW_SPEED - (DRAG_CD_LOW_SPEED - DRAG_CD_HIGH_SPEED) * t
