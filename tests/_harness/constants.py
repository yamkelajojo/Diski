"""Physical constants, football field geometry and surface presets.

All physical quantities use S.I. units (metres, seconds, kilograms).

Every constant in this file is traceable to a published source or a clearly
flagged engineering estimate. Sources are cited in docs/PHYSICS.md; the
harness tests (test_ball.py, test_physics_validation.py) pin the *behaviour*
these constants produce so a regression is caught even without reading the
prose.

Axis convention:
    x  length along pitch (home->away positive, centre x=0)
    y  width across pitch (centre line)
    z  height above pitch surface (up positive)
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# Generic physics
# ---------------------------------------------------------------------------
GRAVITY = 9.80665          # m/s^2 standard gravity (CODATA)
AIR_DENSITY = 1.225        # kg/m^3 dry air at sea level, 15 °C

# ---------------------------------------------------------------------------
# Football ball constants — FIFA "Size 5"
# ---------------------------------------------------------------------------
BALL_MASS = 0.43           # kg   (Laws of the Game: 410–450 g)
BALL_RADIUS = 0.11         # m    (Laws of the Game: circumference 68–70 cm)

# Aerodynamic force = 0.5 * rho * v^2 * A * C
BALL_CROSS_SECTION = 0.0380  # m^2  (pi * R^2; matches published A ~0.033-0.038)

# --- Drag coefficient as a function of speed (drag crisis) ------------------
# Below the drag crisis (Re < ~2e5, i.e. v < ~14 m/s) a soccer ball has
# Cd ~ 0.45-0.5; above it the boundary layer trips turbulent and Cd falls to
# ~0.2. Trajectory analysis (Goff & Carré / "Trajectory analysis of a soccer
# ball") found a constant Cd = 0.2 reproduced a real 21.9 m shot range; the
# low-speed value derives from wind-tunnel Cd ~0.5 (Asai et al. 2007).
DRAG_CD_LOW_SPEED = 0.45
DRAG_CD_HIGH_SPEED = 0.20
DRAG_CRISIS_SPEED_LO = 14.0   # m/s  start of drag-crisis transition
DRAG_CRISIS_SPEED_HI = 20.0   # m/s  end of drag-crisis transition

# --- Magnus (spin) force ----------------------------------------------------
# Magnitude anchored to Asai et al. (2007): at 26 m/s and 8 rev/s a ball is
# deflected ~4 m/s laterally (=> ~7 m/s^2 of lateral acceleration at those
# conditions). The model expresses side force through the spin parameter
# Sp = omega * R / v with side-force coefficient Cs = C_MAGNUS * Sp.
C_MAGNUS = 1.0          # spin-parameter -> side-force coefficient gain
CS_MAX = 0.4            # saturate pathological spin

SPIN_DECAY_AIR = 0.15   # 1/s angular-velocity decay while in flight

# Ground-contact speed below which a bounce becomes inelastic (ball settles).
SETTLE_VZ = 0.4         # m/s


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

    rolling_decel : constant horizontal deceleration while in ground contact,
                    m/s^2 (= effective_rolling_coefficient * g). Real driven
                    passes roll 15-30 m on grass, so the effective rolling
                    coefficient is 0.3-0.6 (grass absorbs energy far more than
                    a hard rolling surface would).
    restitution   : bounciness (0..1) for the normal velocity component at
                    impact. Grass is ~0.55-0.7 (IAW drop tests ~1.2-1.4 m
                    rebound from a 2 m drop).
    roughness     : 0..1 deterministic scatter applied to bounce direction.
    """

    def __init__(self, rolling_decel: float, restitution: float, roughness: float = 0.0):
        if rolling_decel < 0.0:
            raise ValueError("rolling_decel must be non-negative")
        if not 0.0 <= restitution <= 1.0:
            raise ValueError("restitution must be within [0, 1]")
        if not 0.0 <= roughness <= 1.0:
            raise ValueError("roughness must be within [0, 1]")
        self.rolling_decel = float(rolling_decel)
        self.restitution = float(restitution)
        self.roughness = float(roughness)

    def __repr__(self) -> str:  # pragma: no cover - debug only
        return (
            f"Surface(rolling_decel={self.rolling_decel}, "
            f"restitution={self.restitution}, roughness={self.roughness})"
        )


# Preset surfaces that must produce *measurably different* ball behaviour
# (BALL-PHY-003, WEATHER-001, PITCH-* requirements).
SURFACES = {
    "dry_professional": Surface(rolling_decel=3.92, restitution=0.62, roughness=0.02),
    "worn_grass": Surface(rolling_decel=4.90, restitution=0.56, roughness=0.28),
    "wet_pitch": Surface(rolling_decel=2.74, restitution=0.66, roughness=0.05),
    "rough_rural": Surface(rolling_decel=5.88, restitution=0.45, roughness=0.45),
}

DEFAULT_SURFACE = "dry_professional"


def drag_coefficient(speed: float) -> float:
    """Drag crisis Cd(v): smooth transition between low- and high-speed Cd."""
    if speed <= DRAG_CRISIS_SPEED_LO:
        return DRAG_CD_LOW_SPEED
    if speed >= DRAG_CRISIS_SPEED_HI:
        return DRAG_CD_HIGH_SPEED
    t = (speed - DRAG_CRISIS_SPEED_LO) / (DRAG_CRISIS_SPEED_HI - DRAG_CRISIS_SPEED_LO)
    return DRAG_CD_LOW_SPEED - (DRAG_CD_LOW_SPEED - DRAG_CD_HIGH_SPEED) * t


def tolerance_eps() -> float:
    """Numerical tolerance used for floating-point equality checks."""
    return 1e-6


def is_windows() -> bool:
    return os.name == "nt"
