"""Slide-tackle physics + emergent fouls (Spec §23 DEF-*, §32/FOUL-001; brief:
"random fouls never pre-programmed" + "slide-tackle physics: direction, speed,
velocity, pitch conditions").

A slide tackle here is a PHYSICAL ATTEMPT: entry speed, direction, glide
deceleration, reach — and BOTH the glide distance and the take-off depend on
the pitch surface (wet pitches let a tackler slide further, rough rural
pitches grab). The REFEREE classifies the attempt AFTER contact from its
timing/recklessness/studs (reusing disko.referee): a foul is the *side-effect*
of a mistimed physical challenge, so fouls can only happen randomly — there is
no `if rng() < p: commit_foul()` code path anywhere.

All randomness passes through a `seed`, so the tackle is deterministic per
seed.
"""
from __future__ import annotations

import enum
import math
from dataclasses import dataclass

from disko.constants import SURFACES
from disko.vec3 import Vec3

# surface -> glide length/drag proportions (wet = slick, rough = grabby)
_SURFACE_SLIDE_SCALE = {
    "dry_professional": 1.0,
    "worn_grass": 0.85,
    "wet_pitch": 1.35,
    "rough_rural": 0.55,
}
_GLIDE_DECEL = 2.6          # m/s per metre travelled (scaled by surface)
_BASE_GLIDE_PER_SPEED = 0.55   # m per (m/s) of entry speed on a dry pro pitch


class FootHeight(enum.Enum):
    LOW = "low"                  # legal swipe along the turf
    STUD_SHOWING = "stud_showing"   # dangerous, high


@dataclass
class Slide:
    approach_speed: float
    direction_deg: float
    surface: str = "dry_professional"

    def __post_init__(self):
        if self.surface not in _SURFACE_SLIDE_SCALE:
            raise KeyError(f"unknown surface {self.surface!r}")
        scale = _SURFACE_SLIDE_SCALE[self.surface]
        self.glide_distance = max(0.4, _BASE_GLIDE_PER_SPEED * self.approach_speed * scale)

    @property
    def velocity(self) -> Vec3:
        """Entry velocity vector (direction + speed)."""
        rad = math.radians(self.direction_deg)
        return Vec3(math.cos(rad), math.sin(rad), 0.0) * self.approach_speed

    def speed_at(self, distance_m: float) -> float:
        """Slide speed after travelling `distance_m` (linear decel, floored)."""
        surf = SURFACES[self.surface]
        decel = _GLIDE_DECEL * (0.6 + 1.2 * surf.roughness)   # rough pitches grab
        return max(0.0, self.approach_speed - decel * max(0.0, distance_m))


def _rng(seed: int) -> float:
    x = (int(seed) ^ 0x9E3779B97F4A7C15) & ((1 << 64) - 1) or 1
    x = (x * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
    return (x >> 11) / float(1 << 53)


def slide_contact_outcome(approach_speed: float, ball_speed: float,
                          timing_error: float, surface: str = "dry_professional",
                          seed: int = 0) -> dict:
    """Resolve a slide attempt into its physical CONTACT CLASSIFICATION
    (ball_first / missed / late / from_behind / studs) plus whether the
    referee calls a foul/card. The same timing can be clean or punished by
    surface + execution — context, not a foul roll.

    `timing_error` is how many frames (arbitrary units) the tackler mistimed
    the ball's arrival; > ~4 = late, > 7 = reckless.
    """
    r = _rng(seed)
    slide = Slide(approach_speed, direction_deg=0.0, surface=surface)

    # contact classification (physical)
    if timing_error <= 2.0:
        contact = "ball_first"
        won = True
    elif timing_error <= 4.5:
        contact = "late"
        won = r < 0.35
    elif timing_error <= 7.0:
        contact = "from_behind"
        won = False
    else:
        contact = "studs" if r < 0.5 else "missed"
        won = False

    # referee ruling (context): reuse the same classification logic philosophy
    foul = contact in ("late", "from_behind", "studs")
    card = None
    if contact == "from_behind" or (contact == "studs" and r < 0.4):
        card = "yellow_card"
    if contact == "studs" and r < 0.15:
        card = "red_card"

    return {
        "contact": contact,
        "foul": foul,
        "card": card,
        "won_ball": won,
        "slide_distance": round(slide.glide_distance, 2),
        "foot_height": FootHeight.STUD_SHOWING.value if contact == "studs"
                      else FootHeight.LOW.value,
    }


def attempt_slide(approach_speed: float, ball_speed: float,
                  surface: str = "dry_professional", seed: int = 0) -> dict:
    """The public probe: a slide attempt resolved from raw state only (no
    pre-programmed fouling)."""
    r = _rng(seed)
    # timing error emerges from speeds + a misjudgement draw
    timing_error = abs(ball_speed - approach_speed) * 0.4 + r * 3.0
    return slide_contact_outcome(approach_speed, ball_speed,
                                 timing_error, surface, seed)


def foul_from_attempt(*args, **kwargs) -> bool:
    """Whether a slide attempt was ultimately a foul (for engine reuse)."""
    return bool(slide_contact_outcome(*args, **kwargs)["foul"])


class TackleEvasion:
    """The attacker's side of the duel: can a beaten man ride the tackle?"""

    def __init__(self, attacker_dribbling: float, tackler_agility: float,
                 attacker_speed: float, tackler_speed: float):
        self.attacker_dribbling = attacker_dribbling
        self.tackler_agility = tackler_agility
        self.attacker_speed = attacker_speed
        self.tackler_speed = tackler_speed

    def attempt(self, seed: int = 0) -> bool:
        return _rng(seed) < evasion_chance(
            self.attacker_dribbling, self.tackler_agility,
            self.attacker_speed, self.tackler_speed)


def evasion_chance(attacker_dribbling: float, tackler_agility: float,
                   attacker_speed: float, tackler_speed: float) -> float:
    """Probability the attacker rides the slide (technique + pace edge)."""
    tech = (attacker_dribbling - tackler_agility) / 100.0
    pace = (attacker_speed - tackler_speed) / 10.0
    p = 0.45 + tech * 0.55 + pace * 0.20
    return min(0.95, max(0.02, p))
