"""Goalkeeper system (Spec §27, GK-001..003).

Positioning off *threat geometry* (angle to the ball, its expected shot
window), saves that reverse the ball rather than catch-and-delete, and
rebounds that re-enter play as new decisions. No superhuman teleports —
reacts through the same perception latency the outfield uses.

    * GK travel           2-5 km/match (research)
    * full response       ~0.7-0.9 s (NeuroTracker/Daily Mail sources)
    * reaction-time       ~0.3 s at short range from perception latency
"""
from __future__ import annotations

import math

from disko.constants import Field
from disko.vec3 import Vec3


def _clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def threat_position(ball: Vec3, goal_x: float, goal_half_width: float,
                    positioning: float, ball_speed: float = 0.0) -> Vec3:
    """GK-001: the keeper's ready spot is on the goal line, offset toward the
    near post side of the ball's angle and out a *small* assertive step
    (ball-side cut). A keeper never abandons the goal frame unless closing a
    1v1 — the angle-cut out step is bounded to the goal area (~5.5 m)."""
    # lateral: cover the ball's side of the goal mouth, bounded to the posts
    lateral = max(-goal_half_width, min(goal_half_width,
                                         ball.y * 0.35 * (positioning / 100.0)))
    # assertive step out of the line, only when the ball is near and in front
    d = max(abs(ball.x - goal_x), 1.0)
    out = (positioning / 100.0) * min(2.5, 6.0 * min(1.0, 22.0 / d))
    sign = 1.0 if goal_x > 0 else -1.0
    # keeper steps TOWARD the ball (out of goal), never behind their own line
    return Vec3(goal_x - sign * min(out, 5.0), lateral, 0.0)


def stays_home(ball: Vec3, keeper: Vec3, goal_line_y: float = Field.width / 2) -> bool:
    """GK-002: never wanders past a sane line. A keeper only leaves the goal
    frame when the ball is within a configured reach and no further than ~11 m
    out; otherwise they keep the line."""
    lateral = abs(keeper.y)
    if lateral > goal_line_y * 0.4:
        return False
    from_goal = abs(ball.x - keeper.x)
    return from_goal < 11.0


def reach_save_probability(ball: Vec3, keeper: Vec3, ball_speed: float,
                           reaction_latency: float = 0.35, reach: float = 3.6) -> float:
    """Probability the keeper parries/saves this shot, from distance + speed
    + reaction. A 30 m/s ball from 11 m arrives in ~0.44 s — reaction
    dominates; lower speeds give the keeper real time."""
    d2 = _horizontal(ball, keeper)
    eta = d2 / max(ball_speed, 1e-6) if d2 > 0 else 0.4
    time_budget = eta - reaction_latency
    if time_budget <= 0.0:
        return 0.0
    # must also be within reach of the dive
    reachable = d2 <= reach
    base = _clamp01(math.tanh(time_budget * 1.6))
    return _clamp01(base * (1.0 if reachable else 0.15))


def parry(ball_vel: Vec3, keeper: Vec3, ball: Vec3, save_power: float) -> "Vec3 | None":
    """A save reverses the ball's inward component (never adds energy) — and
    only when it is within reach. Returns the new ball velocity or None."""
    d = _horizontal(ball, keeper)
    if d > 3.6:
        return None
    inward = -ball_vel  # reverse
    return inward * (0.55 + 0.45 * _clamp01(save_power))


def rebound_state(ball: Vec3, ball_vel: Vec3, keeper: Vec3,
                  save_power: float, reach: float = 3.6) -> dict:
    """GK-003: after a save the ball re-enters play as a new decision state
    (rebound), with a lean on where the parry pushes it."""
    if _horizontal(ball, keeper) > reach:
        return {"saved": False, "reason": "out of reach",
                "rebound_velocity": ball_vel}
    out = parry(ball_vel, keeper, ball, save_power)
    return {"saved": out is not None, "reason": "parried" if out else "held",
            "rebound_velocity": out if out is not None else Vec3(0, 0, 0)}


def _horizontal(a: Vec3, b: Vec3) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)
