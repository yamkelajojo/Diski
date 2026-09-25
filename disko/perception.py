"""Perception system (Spec §16, AI-PER-001..003).

Every AI player has an imperfect world model: field of view (angular),
occlusion (blockers hide targets), distance-based reaction latency, and
information latency (the model is slightly stale). Implementations feed the
decision engine; never omniscience.
"""
from __future__ import annotations

import math

from disko.vec3 import Vec3

REACTION_UNIMPEDED = 0.16    # s — near, in-FOV base
PERIPHERAL_PENALTY = 0.12    # s — out of FOV
OCCLUSION_PENALTY = 0.10     # s — a blocker sits between player and ball
INFO_LATENCY = 0.10          # s — world model staleness
OCCLUSION_HALF_ANGLE_DEG = 12.0  # how wide a blocker's shadow cone is


def in_field_of_view(observer: Vec3, facing: Vec3, target: Vec3,
                     half_angle_deg: float = 120.0, max_range: float = 40.0) -> bool:
    """True if `target` is within the angular cone and range of the observer."""
    to = target - observer
    d = to.length()
    if d > max_range or d < 1e-9:
        return d <= max_range and d > 1e-9  # behind observer -> false
    angle = math.degrees(_angle_between(facing, to))
    return angle <= half_angle_deg


def occludes(observer: Vec3, target: Vec3, blocker: Vec3,
             half_angle_deg: float = OCCLUSION_HALF_ANGLE_DEG) -> bool:
    """True when `blocker` hides `target` from `observer` (blocker is closer
    and inside the shadow cone toward the target)."""
    to_target = target - observer
    to_blocker = blocker - observer
    d_target = to_target.length()
    d_blocker = to_blocker.length()
    if d_target < 1e-9 or d_blocker < 1e-9 or d_blocker >= d_target:
        return False
    angle = math.degrees(_angle_between(to_blocker, to_target))
    return angle <= half_angle_deg


def reaction_latency(distance_m: float, in_fov: bool, occluded: bool) -> float:
    """Delay before a player can react to something (AI-PER-002/003)."""
    latency = REACTION_UNIMPEDED + distance_m * 0.008
    if not in_fov:
        latency += PERIPHERAL_PENALTY
    if occluded:
        latency += OCCLUSION_PENALTY
    return latency


def information_latency() -> float:
    """World-model staleness every perception update carries (AI-PER-003)."""
    return INFO_LATENCY


def distance_band(distance_m: float) -> str:
    """Spatial salience bands for AI update frequency (Spec §55 tiers)."""
    if distance_m <= 5.0:
        return "immediate"
    if distance_m <= 15.0:
        return "near"
    if distance_m <= 30.0:
        return "mid"
    return "far"


def occlusion(observer: Vec3, target: Vec3, blocker: Vec3) -> bool:
    """Alias used by the AI-PER-001 contract (occludes without extra kwargs)."""
    return occludes(observer, target, blocker)


def _angle_between(a: Vec3, b: Vec3) -> float:
    denom = a.length() * b.length()
    if denom < 1e-12:
        return math.pi
    c = max(-1.0, min(1.0, a.dot(b) / denom))
    return math.acos(c)
