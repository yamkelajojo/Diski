"""Defensive intelligence (Spec §23, DEF-001..003).

Defenders understand distance, angle, threat, cover and timing — they delay
when isolated, contain/jockey rather than dive in, and share a line with
behind-the-ball discipline. Produces intents the world feeds into
locomotion, and decision probes the DEF-* contracts assert.
"""
from __future__ import annotations

import math

from disko.vec3 import Vec3


def threat_angle(defender: Vec3, attacker: Vec3, goal: Vec3) -> float:
    """Degrees of goal mouth the attacker is exposing (threat geometry, GK-001)."""
    to_goal = goal - attacker
    to_def = defender - attacker
    if to_goal.length() < 1e-9 or to_def.length() < 1e-9:
        return 0.0
    a = max(-1.0, min(1.0, to_goal.normalized().dot(to_def.normalized())))
    return math.degrees(math.acos(a))


def should_contain(defender: Vec3, attacker: Vec3, cover: bool, aggression: float) -> bool:
    """DEF-001: delay when no cover and not aggressive — never lunge."""
    if cover:
        return False
    return aggression < 0.5


def double_chase_request(assignments: "dict[str, Vec3]", ball: Vec3,
                         ratio: float = 1.25) -> bool:
    """DEF-002: two defenders chasing the SAME ball is only permitted when
    otherwise outnumbered; containment returns False."""
    chasing = 0
    for target in assignments.values():
        if (target - ball).horizontal().length() < 3.0:
            chasing += 1
    return chasing >= 2 and ratio > 1.0  # only defensible as numbers


def defensive_line_step(line_y: float, offside_trigger: bool, discipline: float,
                        max_step: float = 3.0) -> float:
    """DEF-003: the line steps up on through-ball threats within discipline
    bounds (never teleports)."""
    if not offside_trigger:
        return line_y
    step = max_step * (discipline / 100.0)
    return line_y + step


def press_target(ball: Vec3, target: Vec3, intensity: float) -> Vec3:
    """Position to press: close the ball carrier, biasing by intensity."""
    return ball + (target - ball).normalized() * max(1.5 - intensity, 0.5)
