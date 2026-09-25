"""Deterministic pitch-degradation & user-contact models (user detail scope).

* PitchDeformation tracks wear (sliding tackles, foot drags, ball impacts)
  and returns data describing the deformed region so rendering/audio can
  react; it never changes ball physics on its own (that is the surface
  model's job).
* Contact physics models player-player and player-ball interactions as
  physical impulses with energy bounds, momentum transfer and off-balance
  outcomes (foundations for DEF-*, duels, soft first touch).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from tests._harness.vec import Vec3


# ---------------------------------------------------------------------------
# Pitch deformation
# ---------------------------------------------------------------------------
@dataclass
class Divot:
    x: float
    y: float
    depth_cm: float
    kind: str  # 'slide' | 'foot_drag' | 'ball_impact' | 'boot_scuff'


class PitchDeformation:
    """Discrete-event wear model. Deterministic, event-driven, bounded."""

    def __init__(self, length: float = 105.0, width: float = 68.0):
        self.length = length
        self.width = width
        self.events: "list[Divot]" = []
        self._total_depth_cm = 0.0

    def record_slide(self, x: float, y: float, intensity: float) -> Divot:
        depth = 6.0 * min(max(intensity, 0.0), 2.0)
        return self._add(x, y, depth, "slide")

    def record_foot_drag(self, x: float, y: float, force: float) -> Divot:
        depth = 0.8 * min(max(force, 0.0), 3.0)
        return self._add(x, y, depth, "foot_drag")

    def record_ball_impact(self, x: float, y: float, speed: float) -> Divot:
        depth = 0.06 * min(max(speed, 0.0), 40.0)
        return self._add(x, y, depth, "ball_impact")

    def _add(self, x, y, depth_cm, kind) -> Divot:
        d = Divot(x=float(x), y=float(y), depth_cm=round(depth_cm, 3), kind=kind)
        self.events.append(d)
        self._total_depth_cm += depth_cm
        return d

    @property
    def event_count(self) -> int:
        return len(self.events)

    def total_wear_cm(self) -> float:
        return self._total_depth_cm

    def slides(self) -> "list[Divot]":
        return [d for d in self.events if d.kind == "slide"]

    def has_deformation_in(self, zone) -> bool:
        for d in self.events:
            if zone[0] <= d.x <= zone[1] and zone[2] <= d.y <= zone[3]:
                return True
        return False


# ---------------------------------------------------------------------------
# Contact physics (player-player / player-ball)
# ---------------------------------------------------------------------------
@dataclass
class ContactBody:
    mass: float
    velocity: Vec3
    position: Vec3


def contact_impulse(a: ContactBody, b: ContactBody, restitution: float = 0.3,
                    normal: Vec3 | None = None) -> "tuple[ContactBody, ContactBody, float]":
    """Resolve a single point of contact along `normal` (unit).

    Newtonian impulse with restitution; total momentum conserved; kinetic
    energy never increases (inelastic collision).

    Derivation (standard spheres):
      rel_vn  = (v_b - v_a) · n          (approach speed along normal)
      mu      = 1 / (1/m_a + 1/m_b)      (reduced mass)
      j       = -(1 + e) * rel_vn * mu   (impulse magnitude)
      v_a'    = v_a - (j/m_a) * n        (impulse pushes A back along n)
      v_b'    = v_b + (j/m_b) * n        (impulse pushes B forward along n)

    For a closing head-on collision (rel_vn < 0), j is positive and the
    relative normal velocity afterwards is -e * rel_vn; energy loss equals
    (1 - e^2) * mu * rel_vn^2 / 2.
    """
    if normal is None:
        d = (b.position - a.position)
        normal = d.normalized() if d.length() > 1e-9 else Vec3(1.0, 0.0, 0.0)
    rel_vn = (b.velocity - a.velocity).dot(normal)
    if rel_vn >= 0.0:
        # separating or stationary — no contact impulse
        return a, b, 0.0

    e = min(max(restitution, 0.0), 1.0)
    mu = 1.0 / (1.0 / a.mass + 1.0 / b.mass)
    j = -(1.0 + e) * rel_vn * mu  # > 0
    jn = normal * j
    a2 = ContactBody(a.mass, a.velocity - jn / a.mass, a.position)
    b2 = ContactBody(b.mass, b.velocity + jn / b.mass, b.position)
    return a2, b2, j


def squash_and_offset(body_a: ContactBody, body_b: ContactBody, tol: float = 0.05) -> tuple:
    """Return True when two bodies interpenetrate below tolerance — the
    geometry the engine must prevent (P-002)."""
    d = (body_a.position - body_b.position).length()
    return d < tol
