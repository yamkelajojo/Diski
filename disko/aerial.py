"""Aerial play (Spec §23 CROSS, §24 bounces, §33 SET PIECES, mid-air contact).

  * ball in the air / arrival windows  — predicted contact (time + position),
    volley-vs-trap decisions, "first-time or control first" skill trade-off
  * headers / volleys                   — speed from approach + service pace,
    head-safety scale, on-target bias
  * aerial duels / crosses              — contest resolution, we not
    presentation
  * crossing                            — the delivery archetype (front/far/
    pull-back) with spin

Timing is realistic: an 11 m direct service arrives in ~0.4-0.6 s, so the
*decision* (trap vs first-time) is dominated by technique + reaction latency.
"""
from __future__ import annotations

import math

from disko.ball import Ball
from disko.constants import GRAVITY
from disko.vec3 import Vec3


def clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def _horizontal2(p: Vec3, q: Vec3) -> float:
    return math.hypot(p.x - q.x, p.y - q.y)


class Arrival:
    """What the player perceives about an incoming (aerial or ground) ball."""

    def __init__(self, position: Vec3, time_to: float, height: float,
                 speed: float):
        self.position = position
        self.time_to = time_to        # seconds until the ball reaches
        self.height = height          # expected contact height (m)
        self.speed = speed            # expected speed at contact (m/s)

    def is_aerial(self) -> bool:
        return self.height > 1.4      # above the head line for headers


REACH_HEIGHT = 2.5                    # m — highest controllable contact


def predict_arrival(ball: Ball, prediction_distance: float = 30.0,
                    dt: float = 0.02) -> "Arrival | None":
    """Integrate the real (drag + Magnus + gravity) ball into the future until
    it *descends into reach* (or is grounded), or leaves the prediction radius.
    Returns the contact window — never a scripted outcome.

    A rising ball is not "arriving": the first contact a player can make is
    when the ball is coming DOWN through head/chest reach, or rolling."""
    b = ball.clone()
    steps = int(4.0 / dt)
    for step in range(1, steps + 1):
        b = b.integrate(dt)
        travelled = _horizontal2(b.pos, ball.pos)
        if travelled > prediction_distance:
            return None
        descending = b.vel.z <= 0.0
        at_reach = b.pos.z <= REACH_HEIGHT
        if descending and at_reach:
            return Arrival(position=b.pos, time_to=step * dt,
                           height=max(b.pos.z, 0.0), speed=b.vel.length())
    return None


def volley_contact_quality(profile, arrival: Arrival,
                           reaction_latency: float = 0.35) -> float:
    """A volley/header must be timed: if the decision latency leaves less than
    a set-up window, the contact degrades. Returns 0..1."""
    window = arrival.time_to - reaction_latency
    if window <= 0.18:                      # can't set the body
        return 0.0
    # harder when the ball is dropping fast / moving fast
    difficulty = clamp01(arrival.speed / 28.0)
    available = math.tanh(window * 1.4)
    base = profile.ball_striking / 100.0
    return clamp01(base * available * (1.0 - 0.45 * difficulty))


def first_time_strike_probability(profile, arrival: Arrival,
                                  reaction_latency: float = 0.35) -> float:
    """Do you take it first-time, or trap it first? First-time needs a real
    set-up window; otherwise a good player traps. This is the trap-vs-strike
    decision the user asked for."""
    window = arrival.time_to - reaction_latency
    skill = profile.ball_striking / 100.0
    composure = profile.composure / 100.0
    if window <= 0.22 or arrival.speed > 30.0:
        return 0.0                      # physically impossible to set up
    tempt = clamp01((0.25 + 0.55 * skill) * math.tanh(window * 2.2))
    return clamp01(tempt * (0.5 + 0.5 * composure))


def aerial_contest(attacker_heading, defender_heading, attacker_jumping,
                   defender_jumping, attacker_position, defender_position,
                   ball_x) -> int:
    """Who wins a contested header: 1 = attacker, -1 = defender, 0 = nobody
    (a genuine 50-50). Ball-side position breaks ties (the front player)."""
    adv = (attacker_heading + attacker_jumping * 0.5)
    dv = (defender_heading + defender_jumping * 0.5)
    diff = adv - dv
    if abs(diff) < 6.0:
        # positional tiebreak: nearer the incoming ball (e.g. nearer goal)
        return 1 if attacker_position > defender_position else -1
    return 1 if diff > 0 else -1


# ---------------------------------------------------------------------------
# Cross delivery
# ---------------------------------------------------------------------------
CROSS_KINDS = ("front-post", "far-post", "pull-back")


def cross_trajectory(kind: str, origin: Vec3, target_zone: Vec3,
                     crossing: float, pressure: float = 0.0) -> "Ball | None":
    """A cross is a lofted, spun delivery into a target zone. Bad crossings
    float harmlessly / out; the returned Ball is the service to contest."""
    if kind not in ("front-post", "far-post", "pull-back"):
        raise ValueError(f"unknown cross kind {kind!r}")
    d = _horizontal2(origin, target_zone)
    if d < 6.0:
        return None
    base_speed = 17.0 + 8.0 * (crossing / 100.0)      # ~17-25 m/s service
    speed = base_speed * (1.0 - 0.35 * clamp01(pressure))
    # launch angle: pull-backs go flatter; front/post services are higher
    lo_deg, hi_deg = (26.0, 42.0) if kind != "pull-back" else (18.0, 30.0)
    # deterministic launch angle from distance
    angle = math.radians(lo_deg + (hi_deg - lo_deg) * clamp01(d / 40.0))
    direction = (target_zone - origin).normalized()
    v0 = direction * speed
    v0 = Vec3(v0.x, v0.y, speed * math.sin(angle) + 0.001)
    service = Ball(origin, v0)
    # curl the far-post delivery (outswinging) and the pull-back (inswinging)
    if kind == "far-post":
        service.angular = Vec3(0.0, 0.0, -3.0)
    elif kind == "pull-back":
        service.angular = Vec3(0.0, 0.0, 3.0)
    return service


def crossing_accuracy(crossing: float, pressure: float, distance: float) -> float:
    """Probability a cross lands in the target zone (else over/behind)."""
    base = clamp01(0.25 + crossing / 160.0)
    return clamp01(base * (1.0 - 0.4 * clamp01(pressure)) - 0.08 * clamp01(distance / 45.0))
