"""Passing & receiving personality (Spec §17/§18/§21, PASS-001/002/003,
CONTROL-001; brief: interceptions, mistaken turnovers, mistaken interceptions,
trap velocity, one-touch passing velocity/divergence, shooting power/precision).

Everything here feeds the existing physical ball and decision layers:

  * INTERCEPTION is a judged-by-glance read (anticipation/agility/lane length)
    — a bad read is a *mistaken interception*: the defender commits and misses.
  * TRAP (CONTROL-001) returns a real `trap velocity` — a heavy touch
    separates the ball from the receiver by real metres.
  * ONE-TOUCH passing re-launches at PASS-* speeds whose divergence grows
    with pressure/weak foot; elite technique stays laced.
  * SHOOT precision/power from finishing + ball_striking, degraded by pressure
    and distance — never a pre-scripted miss.
"""
from __future__ import annotations

from dataclasses import dataclass


def interception_chance(anticipation: float, lane_length: float,
                        agility: float) -> float:
    """Probability a defender reading the passing lane gets a foot to it.
    Anticipation + agility vs the time the ball takes to cross the lane."""
    read = anticipation / 100.0
    quickness = agility / 100.0
    # a longer lane gives the defender more time to read BUT more ground to cover;
    # the published sweet spot is decisive over 10-20 m lanes
    lane_factor = max(0.25, min(1.0, 18.0 / max(lane_length, 1.0)))
    p = 0.08 + read * 0.55 * lane_factor + quickness * 0.20 * lane_factor
    return min(0.90, max(0.0, p))


@dataclass
class TrapResult:
    speed: float                 # ball speed after the touch (m/s)
    divergence_deg: float        # angular scatter from the intended control
    separation_m: float          # how far a heavy touch spits the ball
    controlled: bool


@dataclass
class PassVector:
    speed: float
    divergence_deg: float


def trap_velocity(incoming_speed: float, first_touch: float,
                  pressure: float) -> TrapResult:
    """CONTROL-001: the ball after a controlling touch. Elite first touch
    kills pace; pressure and a hard incoming pass leave a hot touch."""
    t = first_touch / 100.0
    kill = 0.30 + t * 0.55
    speed = incoming_speed * (1.0 - kill) + pressure * incoming_speed * 0.25
    divergence = (1.0 - t) * 26.0 + pressure * 30.0
    separation = speed * 0.18       # a hot touch rolls away
    controlled = speed <= incoming_speed * 0.35
    return TrapResult(speed=round(speed, 2), divergence_deg=round(divergence, 2),
                      separation_m=round(separation, 2), controlled=controlled)


def one_touch_pass_speed(distance: float, technique: float,
                         pressure: float) -> float:
    """PASS-001/002: one-touch re-launch speed in the ground-pass window."""
    base = 8.0 + min(16.0, distance * 0.55)
    t = technique / 100.0
    return min(26.0, max(6.0, base * (0.8 + 0.2 * t) * (1.0 - pressure * 0.25)))


def pass_divergence(technique: float, pressure: float,
                    weak_foot_used: bool = False) -> float:
    """PASS-002/003: angular scatter (deg) of a one-touch pass."""
    t = max(0.0, min(100.0, technique)) / 100.0
    spread = (1.0 - t) * 14.0 + pressure * 16.0
    if weak_foot_used:
        spread += 7.0
    return round(spread, 2)


def shoot_precision(distance: float, finishing: float,
                    ball_striking: float, pressure: float) -> float:
    """Precision (probability of hitting the intended target area) for a shot
    from `distance` m, from finishing + ball_striking, degraded by pressure."""
    f = finishing / 100.0
    s = ball_striking / 100.0
    base = 0.34 + 0.34 * f + 0.22 * s - distance * 0.012
    base *= (1.0 - pressure * 0.45)
    return min(0.95, max(0.0, base))
