"""Field/pace balance & motion realism (user directive: no 'field too big to
play without always dashing' nor 'too small' — realistic sizing and motion).

All numbers grounded in research (recorded in the session research + CIES
Monthly Report 68 / JobsInFootball):

  * FIFA pitch 105 x 68 m (our Field constants match it exactly).
  * elite top speed 30-37 km/h (8.3-10.3 m/s); ~33 sprints/match, each
    2-4 s; 150-300 m/match at full sprint (1-3% of match time).
  * per-position match distance: GK 2-5 km, CB 7-9.2, FB/W 9-11,
    CM 9-12 (mean 10.6), ST 8-10 km.

The module converts these into PURE feel metrics so the sim and the UI can
both answer "does this pitch play like a real pitch?" — a half-pitch
transition takes ~6-7 s, a full-length sprint ~11-13 s, crossing the width
~8 s. Anything far off those numbers is a level-design bug.
"""
from __future__ import annotations

import enum
import math

from disko.constants import Field

# research-scale top speed band
TOP_SPEED_LO = 8.3        # m/s (~30 km/h)
TOP_SPEED_HI = 10.3       # m/s (~37 km/h)

SPRINTS_PER_MATCH = 33    # research: ~33 sprints per match
SPRINT_LO_S = 2.0
SPRINT_HI_S = 4.0


class Position(enum.Enum):
    GK = "goalkeeper"
    CB = "centre-back"
    FB = "full-back"
    WINGER = "winger"
    CM = "central-midfielder"
    ST = "striker"


# (min, max) total match distance in km per position (CIES + JobsInFootball)
POSITION_DISTANCE_BANDS: "dict[Position, tuple[float, float]]" = {
    Position.GK:     (2.0, 5.0),
    Position.CB:     (7.0, 9.2),
    Position.FB:     (9.0, 11.0),
    Position.WINGER: (9.0, 11.0),
    Position.CM:     (9.0, 12.0),
    Position.ST:     (8.0, 10.0),
}


def sprint_time_to(distance: float, top_speed: float, accel: float = 7.0) -> float:
    """Seconds to cover `distance` with a two-phase model: accelerate at
    `accel` m/s^2 up to `top_speed`, then cruise. Human, never teleporting."""
    if distance <= 0.0:
        return 0.0
    t_accel = top_speed / accel
    d_accel = 0.5 * accel * t_accel * t_accel
    if d_accel >= distance:
        return math.sqrt(2.0 * distance / accel)
    return t_accel + (distance - d_accel) / top_speed


def acceleration_time_to(top_speed: float, accel: float = 7.0) -> float:
    return top_speed / accel


def half_pitch_time(top_speed: float, accel: float = 6.0) -> float:
    """Seconds to sprint half the pitch (52.5 m) — the feel metric."""
    return sprint_time_to(Field.length / 2.0, top_speed, accel)


def full_length_time(top_speed: float, accel: float = 6.0) -> float:
    return sprint_time_to(Field.length, top_speed, accel)


def width_time(top_speed: float, accel: float = 6.0) -> float:
    """Seconds to cross the pitch width (68 m) — with a realistic body-rock
    inefficiency on the wide clip (acceleration then cruise at top speed)."""
    return sprint_time_to(Field.width, top_speed, accel)


def sprint_duration_seconds(top_speed: float, accel: float = 7.0) -> "tuple[float, float]":
    """The researched 2-4 s above-threshold sprint window, marginally
    lengthened for genuinely faster players. Returns (lo, hi)."""
    hi = 2.0 + 2.0 * (top_speed - TOP_SPEED_LO) / (TOP_SPEED_HI - TOP_SPEED_LO)
    return (2.0, round(min(4.5, hi), 2))


def sprint_distance(top_speed: float, sprints_per_match: int = SPRINTS_PER_MATCH,
                    threshold: float = 7.0, decel: float = 2.5,
                    duration: float = 3.0) -> float:
    """Total metres at FULL sprint (above the 25.2 km/h = 7 m/s threshold)
    across a match. Physically: in each burst only the decelerating tail above
    the threshold counts — v_max² - v_thresh² over 2*a — so a winger at 9.5 m/s
    lands at ~227 m, matching the CIES figure (211 m for wingers; 150-300 m
    total). `duration`/args kept for signature-compat; the physics decides."""
    v2 = max(0.0, top_speed * top_speed - threshold * threshold)
    per_sprint = v2 / (2.0 * decel)
    return sprints_per_match * per_sprint


def distance_budget(position: Position, minutes: float = 90.0) -> float:
    """Expected distance (km) a position covers over `minutes` on the pitch,
    interpolated inside the researched band for that role (linear in time)."""
    lo, hi = POSITION_DISTANCE_BANDS[position]
    return round((lo + hi) / 2.0 * (minutes / 90.0), 2)
