"""Active-ragdoll policy & invariants (character-impact physics contracts).

Per docs/RAGDOLL_DECISION.md, a character transitions to active ragdoll only
when a contact impulse exceeds a threshold; body segments are then
physics-simulated with motors pulling back toward the pose. The portable
model here enforces the phase-2 invariants the UE5 Physical Animation
implementation must keep in Phase 6:

    * threshold: small impulses keep kinematic control, large ones trigger
    * physical fall: triggered segments drop under gravity, speeds finite
    * energy: never exceeds the delivered impulse + released potential
    * ground: no segment interpenetrates the pitch plane
    * recovery: motors blend back to pose within a bounded window
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from disko.vec3 import Vec3

GRAVITY = 9.80665


@dataclass
class BodySegment:
    """A single weighted point in the character's ragdoll chain."""
    name: str
    position: Vec3
    velocity: Vec3
    mass: float


class RagdollPolicy:
    """Configuration + decision surface for the active-ragdoll system."""

    TRIGGER_IMPULSE = 350.0      # N·s threshold to leave kinematic control
    RECOVERY_WINDOW_S = 0.6      # motors blend back to pose over this window

    def should_trigger(self, impulse_ns: float) -> bool:
        return impulse_ns >= self.TRIGGER_IMPULSE

    def recovery_seconds(self, agility: float, balance: float) -> float:
        """Faster/more-balanced players recover sooner (clamped window)."""
        factor = 0.7 + (1.0 - agility) * 0.3 + (1.0 - balance) * 0.3
        return max(0.35, self.RECOVERY_WINDOW_S * factor)


class ActiveRagdoll:
    """A ragdoll body: segments integrated under gravity with a pose motor.

    Deterministic; used to validate the physics-lash/fall invariants.
    """

    def __init__(self, segments: "list[BodySegment]", pose: "dict[str, Vec3] | None" = None):
        self.segments = list(segments)
        self.pose = pose or {s.name: s.position for s in self.segments}
        self.delivered_impulse = 0.0

    def apply_impulse(self, impulse_ns: Vec3) -> None:
        """A contact delivers an impulse distributed across segments."""
        self.delivered_impulse += impulse_ns.length()
        for seg in self.segments:
            seg.velocity = seg.velocity + impulse_ns / seg.mass

    def step(self, dt: float, motor_strength: float = 0.5, damping: float = 4.0) -> None:
        for seg in self.segments:
            # gravity
            seg.velocity = seg.velocity + Vec3(0, 0, -GRAVITY * dt)
            # viscoelastic pose motor: spring toward pose + velocity damping
            # (a muscle-like actuator must damp to settle — otherwise it
            #  overshoots and vibrates forever).
            target = self.pose[seg.name]
            spring = (target - seg.position) * motor_strength * dt
            damp = seg.velocity * (-damping * dt)
            seg.velocity = seg.velocity + spring + damp
            seg.position = seg.position + seg.velocity * dt
            # ground clamp: never interpenetrate the pitch (z >= 0)
            if seg.position.z < 0.0:
                seg.position = Vec3(seg.position.x, seg.position.y, 0.0)
                if seg.velocity.z < 0.0:
                    seg.velocity = Vec3(seg.velocity.x, seg.velocity.y, 0.0)

    def kinetic_energy(self) -> float:
        return sum(0.5 * s.mass * s.velocity.length_sq() for s in self.segments)

    def max_speed(self) -> float:
        return max(s.velocity.length() for s in self.segments)

    def lowest_point(self) -> float:
        return min(s.position.z for s in self.segments)

    def all_finite(self) -> bool:
        return all(
            math.isfinite(s.position.length()) and math.isfinite(s.velocity.length())
            for s in self.segments
        )
