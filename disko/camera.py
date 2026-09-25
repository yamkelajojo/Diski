"""Basic camera system (Phase 1: broadcast + player-follow).

Cameras are pure functions of the world state; they never influence the
simulation (Spec §45 / rendering independence).
"""
from __future__ import annotations

from disko.constants import Field
from disko.vec3 import Vec3


class Camera:
    """A view pose: position + look-at target."""

    def __init__(self, position: Vec3, target: Vec3):
        self.position = position
        self.target = target

    def forward(self) -> Vec3:
        return (self.target - self.position).normalized()


class BroadcastCamera(Camera):
    """High, angled match camera — the default readable view (Spec §44)."""

    def __init__(self, world):
        # centre pitch, elevated, slightly biased toward the ball's x.
        px = world.ball.pos.x * 0.25
        position = Vec3(px, 2.0, 22.0)
        target = Vec3(world.ball.pos.x, world.ball.pos.y, 0.5)
        super().__init__(position, target)


class FollowCamera(Camera):
    """Third-person camera trailing a specific player."""

    def __init__(self, world, player_id: str):
        if player_id not in world.players:
            raise KeyError(player_id)
        p = world.players[player_id]
        behind = -p.heading * 6.0
        position = p.pos + behind + Vec3(0.0, 0.0, 2.4)
        target = p.pos + Vec3(0.0, 0.0, 1.0)
        super().__init__(position, target)
