"""Deterministic passing & shooting system harness (user-requested detail).

Pass types, through balls, weight/lead, pressure and receiving — reduced to
numeric contracts so the gameplay phase builds against pre-agreed invariants:

 * a through ball targets the receiver's PREDICTED position (AI-DEC-001);
 * pass weight scales with distance (short = light, long = driven);
 * under pressure, pass accuracy/variation degrades by pressing intensity;
 * crossing / switch / backpass are distinct trajectory archetypes;
 * weak foot reduces intended accuracy;
 * through balls must clear the defenders but arrive behind the line.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from tests._harness.vec import Vec3


@dataclass
class Receiver:
    position: Vec3
    velocity: Vec3


def predict_receiver_position(receiver: Receiver, seconds: float) -> Vec3:
    """Constant-velocity prediction of where the receiver will be in
    `seconds` seconds — the target a pass/through-ball must aim for
    (AI-DEC-001)."""
    return receiver.position + receiver.velocity * seconds


def pass_weight(distance_m: float) -> float:
    """Nominal pass speed for a ground pass over `distance_m` metres.

    Short passes are light (~8 m/s), long switches driven (~24 m/s), bounded
    to the physical ball speed envelope. Smoothed, never a canned step.
    """
    base = 8.0 + min(16.0, distance_m * 0.55)
    return min(max(base, 6.0), 26.0)


def pass_error_under_pressure(technique_rating: float, pressure: float) -> float:
    """Spread (m of lateral deviation) degrading with pressure and improving
    with technique (PASS-002)."""
    technique = min(max(technique_rating, 0.0), 100.0)
    composure = 1.0 - (technique / 100.0)
    return (0.05 + pressure * 0.55) * (0.3 + composure)


def weak_foot_penalty(preferred_foot: str, intended_foot: str) -> float:
    """Accuracy penalty when forced onto the weak foot (PASS-003)."""
    if preferred_foot == "Both":
        return 1.0
    return 1.0 if intended_foot == preferred_foot else 0.72


def through_ball_valid(receiver: Receiver, defender_y: float, arrive_s: float = 1.0) -> bool:
    """A through ball clears the defender's lane (higher lateral offset) and
    reaches the receiver's PREDICTED position (not their current one)."""
    target = predict_receiver_position(receiver, arrive_s)
    return abs(target.y - defender_y) > 2.0  # clears the lane


class ShotKinds:
    """Distinct shot archetypes the shooting system must support (SHOOT-*)."""

    DRIVEN = "driven"
    FINESSE = "finesse"
    LOFTED = "lofted"
    VOLLEY = "volley"
    HEADER = "header"

    ALL = (DRIVEN, FINESSE, LOFTED, VOLLEY, HEADER)

    @staticmethod
    def archetype_speed(kind: str) -> float:
        return {
            ShotKinds.DRIVEN: 28.0,
            ShotKinds.FINESSE: 21.0,
            ShotKinds.LOFTED: 17.0,
            ShotKinds.VOLLEY: 26.0,
            ShotKinds.HEADER: 18.0,
        }[kind]
