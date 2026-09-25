"""Off-ball movement intelligence (Spec §21, OFFBALL-001).

Players continuously answer "where should I be?", not "where is the ball?".
Desired positions are tactical gradients — toward/away from ball, checking
to, running behind, creating width/depth — each a weighted pull a player's
locomotion then chases.
"""
from __future__ import annotations

from disko.vec3 import Vec3


def support_position(ball: Vec3, teammate: Vec3, distance: float = 8.0) -> Vec3:
    """A supporting angle: near the ball but not on top of the carrier."""
    d = (teammate - ball).horizontal()
    if d.length() < 1e-6:
        return teammate + Vec3(4.0, 4.0, 0.0)
    return teammate + d.normalized() * distance


def checking_run(player: Vec3, ball: Vec3) -> Vec3:
    """Move toward the ball (check) when isolated — the closest point on a
    short approach line."""
    to_ball = ball - player
    if to_ball.horizontal().length() < 3.0:
        return player
    return player + to_ball.horizontal().normalized() * 3.0


def run_behind(last_defender: Vec3, goal: Vec3, lateral_offset: float = 4.0) -> Vec3:
    """A poacher's run target beyond the last defender's line, offset wide."""
    beyond = last_defender + (goal - last_defender).normalized() * 5.0
    return Vec3(beyond.x, last_defender.y + lateral_offset, 0.0)


def drag_clear_of_ball(player: Vec3, ball: Vec3, distance: float = 10.0) -> Vec3:
    """Move AWAY from the ball to drag the marker (OFFBALL-001 space creation)."""
    away = (player - ball).horizontal()
    if away.length() < 1e-6:
        away = Vec3(1.0, 1.0, 0.0)
    return player + away.normalized() * distance


def create_width(position: Vec3, ball: Vec3, sign: float = 1.0) -> Vec3:
    """Wide ball-side flanking position (stretches the defence)."""
    to_ball = ball - position
    perp = Vec3(-to_ball.y, to_ball.x, 0.0)
    if perp.length() < 1e-6:
        perp = Vec3(0.0, 1.0, 0.0)
    return position + perp.normalized() * (10.0 * sign)


def create_depth(position: Vec3, goal: Vec3) -> Vec3:
    """A run toward goal (depth beyond the current line)."""
    return position + (goal - position).normalized() * 8.0
