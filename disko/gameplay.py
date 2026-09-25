"""Phase 2 (ball play) — receiving, trapping, passing, shooting, possession.

The gameplay layer converts player intent + technique ratings into ball
actions, all driving the physical ball (no canned outcomes):

* receiving — first touch depends on incoming speed, first_touch, balance,
  pressure (CONTROL-001)
* passing — purpose-weighted speed; leads a moving receiver (PASS-001);
  under pressure accuracy spread grows (PASS-002); weak foot penalises
  (PASS-003)
* shooting — kind (driven/finesse/lofted/volley/header) -> speed + spin;
  composed vs rushed differ (SHOOT-001); spin alters curve (SHOOT-002);
  pressure degrades quality (SHOOT-003)
* possession — who has the ball, and receivers become targets before the
  ball arrives (AI-DEC-001)
"""
from __future__ import annotations

import math

from disko.ball import Ball
from disko.constants import BALL_RADIUS
from disko.player import Player
from disko.vec3 import Vec3


def pass_weight(distance_m: float) -> float:
    """Nominal ground-pass speed for a given distance (data-driven curve)."""
    base = 8.0 + min(16.0, distance_m * 0.55)
    return min(max(base, 6.0), 26.0)


def pass_accuracy(technique: float, pressure: float, weak_foot_used: bool) -> float:
    """Angular/spatial accuracy 0..1: improves with technique, degrades with
    pressure and weak foot (PASS-002, PASS-003)."""
    t = min(max(technique, 0.0), 100.0) / 100.0
    spread = 0.30 + (1.0 - t) * 0.55 + pressure * 0.7
    if weak_foot_used:
        spread += 0.15
    return max(0.05, 1.0 - spread)


def lead_vector(receiver: Player, pass_speed: float, passer_pos: Vec3 | None = None) -> Vec3:
    """Predicted receiver position when a pass at `pass_speed` arrives —
    the ball must be aimed at this, not the receiver's current spot
    (PASS-001 / AI-DEC-001)."""
    origin = passer_pos if passer_pos is not None else Vec3(0, 0, 0)
    distance = (receiver.pos - origin).horizontal().length()
    if distance < 1e-6:
        return receiver.pos
    arrival_s = distance / max(pass_speed, 1e-6)
    return receiver.pos + receiver.vel * arrival_s


def first_touch_inaccuracy(first_touch: float, balance: float, pressure: float,
                           incoming_speed: float) -> float:
    """First-touch spread in metres (CONTROL-001)."""
    t = (100.0 - first_touch) / 100.0
    b = (100.0 - balance) / 100.0
    return 0.05 + t * 0.6 + b * 0.3 + pressure * 0.35 + incoming_speed * 0.005


class Shot:
    """A shot resolved into ball velocity + spin from kind and technique."""

    ARCHETYPE_SPEED = {
        "driven": 28.0,
        "finesse": 21.0,
        "lofted": 17.0,
        "volley": 26.0,
        "header": 18.0,
    }

    def __init__(self, kind: str, origin: Vec3, target: Vec3, technique: float,
                 pressure: float = 0.0, spin_axis: Vec3 | None = None):
        if kind not in self.ARCHETYPE_SPEED:
            raise KeyError(f"unknown shot kind {kind!r}")
        self.kind = kind
        self.origin = origin
        self.target = target
        self.technique = technique
        self.pressure = pressure
        self.spin_axis = spin_axis

    def velocity(self) -> Vec3:
        base = self.ARCHETYPE_SPEED[self.kind]
        # COMposure/pressure quality factor (SHOOT-001/003)
        t = self.technique / 100.0
        rush = 1.0 - self.pressure * 0.4
        speed = base * (0.75 + 0.25 * t) * rush
        direction = (self.target - self.origin).normalized()
        return direction * speed

    def spin(self) -> Vec3:
        if self.spin_axis is not None:
            return self.spin_axis
        if self.kind == "finesse":
            return Vec3(0.0, 0.0, -6.0)  # curling side spin
        if self.kind == "lofted":
            return Vec3(0.0, -4.0, 0.0)  # backspin for dip/lift
        return Vec3(0.0, 0.0, 0.0)


def first_touch_contact(incoming_speed: float, technique: float, balance: float) -> bool:
    """A controlled first touch is contact between boot and ball: modelled as
    a deflective impulse damped by technique/balance. Returns True when the
    touch succeeds in killing excessive ball speed (CONTROL-001 anchor)."""
    kill = 0.3 + (technique / 100.0) * 0.55 + (balance / 100.0) * 0.15
    return incoming_speed * (1.0 - kill) < incoming_speed * 0.72


def slide_tackle_contact(tackler_speed: float, ball_speed: float, tackling: float) -> bool:
    """A slide tackle meets the ball at boot height and wins it only when
    technique overcomes ball pace (DEF-* anchor)."""
    win_threshold = ball_speed * (1.4 - tackling / 100.0)
    return tackler_speed >= win_threshold * 0.4


class Possession:
    """Tracks the current ball owner and nearest-receiver target."""

    def __init__(self):
        self.owner: "str | None" = None
        self.target_player_id: "str | None" = None

    def claim(self, player_id: str) -> None:
        self.owner = player_id

    def release(self) -> None:
        self.owner = None
        self.target_player_id = None

    def pick_target(self, receivers: "dict[str, Player]", passer: Player, pass_speed: float) -> "str | None":
        """Choose the receiver whose PREDICTED position is closest to the
        desired pass direction, i.e. the ball leads them (AI-DEC-001)."""
        best, best_id = None, None
        for pid, p in receivers.items():
            spot = lead_vector(p, pass_speed, passer_pos=passer.pos)
            dist = spot.distance(passer.pos)
            if best is None or dist < best:
                best, best_id = dist, pid
        self.target_player_id = best_id
        return best_id
