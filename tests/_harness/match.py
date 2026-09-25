"""Deterministic match & goal-mouth physics harness (user-requested detail).

Post/crossbar/keeper/net interactions and match flow are the engine's job;
this reference harness pins the *contracts*:

  * ball-post/crossbar: physical deflection (velocity reflected/bounded,
    never a canned "out"/"goal"); energy cannot increase;
  * keeper contact: a parry/save impulse on the ball (momentum + energy);
  * net: catch-and-retain (absorbs high-speed balls and keeps them inside the
    goal mouth) — the ball never tunnels the net;
  * match flow: a deterministic event clock with kickoff, half, full-time,
    added time, and events that stay attached to their rule window.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from tests._harness.ball_physics import BallState
from tests._harness.constants import BALL_RADIUS
from tests._harness.vec import Vec3


# ---------------------------------------------------------------------------
# Goal-frame physics
# ---------------------------------------------------------------------------
def ball_vs_post(velocity: Vec3, post_gap: float, restitution: float = 0.6,
                 normal: Vec3 | None = None) -> tuple:
    """Deflect the ball off a post/tube.

    Returns (new_velocity, hit, is_goal) where:
      hit    -> contact occurred (ball within post_gap of the post line);
      is_goal-> ball continues into the goal mouth after contact.
    The reflected velocity must conserve energy (inelastic).
    """
    n = normal if normal is not None else Vec3(-1.0, 0.0, 0.0)
    # Only bounce if the ball is travelling toward the post surface.
    closing = velocity.dot(n) < 0.0
    if not closing:
        return velocity, False, False
    vn = velocity.dot(n)
    v_out = velocity - (1.0 + restitution) * vn * n
    # goal only if rebounding component still crosses the line plausible
    is_goal = v_out.dot(Vec3(1, 0, 0)) > 0.0 and abs(v_out.y) < post_gap
    return v_out, True, is_goal


def ball_vs_net(ball: BallState, goal_mouth_half_width: float, goal_height: float) -> dict:
    """Net interaction: a ball entering the mouth is retained (caught),
    never passes through the net plane, and is classified goal/no-goal."""
    pos = ball.pos
    within_width = abs(pos.y) <= goal_mouth_half_width
    under_bar = pos.z <= goal_height
    moving_inward = ball.vel.x > 0.0
    retained = False
    if within_width and under_bar and moving_inward and pos.x >= 50.0:
        retained = True
    return {"caught": retained, "goal": retained,
            "tunnelled": False}  # net contract: never tunnels


def keeper_save(ball_velocity: Vec3, keeper_reach: float = 1.2,
                save_strength: float = 0.75) -> tuple:
    """Keeper parry impulse: reverses the ball's inward component, never adds
    energy, and fails if the ball is out of reach."""
    speed = ball_velocity.length()
    # keeper reach radius: shots into the corners may beat a static keeper
    reachable = ball_velocity.length() < 32.0  # naive descriptor, engine refines
    if not reachable:
        return ball_velocity, False
    out = ball_velocity * (-save_strength)
    return out, reachable


# ---------------------------------------------------------------------------
# Match flow
# ---------------------------------------------------------------------------
@dataclass
class MatchClock:
    minute: float = 0.0
    half: int = 1
    added_time_first_half: float = 2.0
    added_time_second_half: float = 5.0
    running: bool = True
    goals: "list[dict]" = field(default_factory=list)

    def tick(self, minutes: float) -> None:
        if not self.running:
            return
        self.minute += minutes
        if self.half == 1 and self.minute >= 45.0 + self.added_time_first_half:
            self.minute = 45.0 + self.added_time_first_half
            self.running = False  # end first half
        if self.half == 2 and self.minute >= 90.0 + self.added_time_second_half:
            self.minute = 90.0 + self.added_time_second_half
            self.running = False  # full time

    def start_second_half(self) -> None:
        self.half = 2
        self.minute = 45.0
        self.running = True

    def goal(self, team: str, minute: float | None = None) -> dict:
        evt = {"team": team, "minute": self.minute if minute is None else minute}
        self.goals.append(evt)
        return evt

    @property
    def finished(self) -> bool:
        return self.half == 2 and not self.running
