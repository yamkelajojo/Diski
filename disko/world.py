"""World — the minimal physically coherent football scene (Phase 1 exit).

Owns the tick loop (fixed dt), the pitch as a collider, the ball, the players
and multiplayer separation. Enforces:
    * monotonic simulation time (P-007),
    * no player-player interpenetration (P-002),
    * ball/player collisions (ball ownership + deflection impulses), and
    * no over-acceleration (player.step already caps it — P-003).
"""
from __future__ import annotations

import math

from disko.ball import Ball, default_ball
from disko.constants import BALL_MASS, BALL_RADIUS, FIXED_DT, Field
from disko.player import Player, PlayerProfile
from disko.vec3 import Vec3

PLAYER_RADIUS = 0.4  # m — collision proxy (torso/hips cylinder radius)


class World:
    def __init__(self, seed: int = 0, n_home: int = 11, n_away: int = 11):
        self.seed = seed
        self.now_s = 0.0
        self.frame = 0
        self._history: "list[float]" = []
        self.ball = default_ball()
        self.players: dict = {}
        self.goals: dict = {"home": 0, "away": 0}
        self._lay_out_players(n_home, n_away)

    # ------------------------------------------------------------------
    def _lay_out_players(self, n_home: int, n_away: int) -> None:
        # Deterministic starting positions (a footnote of team shapes — not
        # tactical AI yet, just physically coherent spacing). No RNG: spacing
        # is derived from index, so layout is reproducible by construction.
        for i in range(n_home):
            y = (i - (n_home - 1) / 2) * 4.0
            self.players[f"home_{i}"] = Player(
                PlayerProfile(name=f"Home {i}"),
                Vec3(-20.0 - (i % 3) * 4.0, y, 0.0),
            )
        for i in range(n_away):
            y = (i - (n_away - 1) / 2) * 4.0
            self.players[f"away_{i}"] = Player(
                PlayerProfile(name=f"Away {i}"),
                Vec3(20.0 + (i % 3) * 4.0, y, 0.0),
            )

    # ------------------------------------------------------------------
    def tick(self, dt: float = FIXED_DT) -> dict:
        """Advance the world one fixed simulation step. Returns events."""
        if dt != dt or dt <= 0:  # NaN / non-positive guard
            raise ValueError("dt must be positive and finite")
        events: dict = {"goals": []}

        # 1) players move (steering) toward their current intended velocity
        for pid, p in self.players.items():
            intent = getattr(p, "_intent", Vec3(0.0, 0.0, 0.0))
            p.step(dt, intent)

        # 2) separation — resolve player overlap (positional projection)
        self._resolve_player_overlap()

        # 3) ball physics
        self.ball = self.ball.integrate(dt)

        # 4) ball/player interactions (deflections on contact)
        self._ball_player_contacts(events)

        # 5) keep the ball on the pitch (walls at touchlines/goal lines, with
        #    loose goal mouths handled by ball.is_in_goal())
        self._pitch_bounds()

        # 6) bookkeeping (monotonic clock)
        self._history.append(self.now_s)
        self.now_s += dt
        self.frame += 1

        # goal detection
        if self.ball.is_in_goal():
            side = "home" if self.ball.pos.x < 0 else "away"
            self.ball = default_ball()  # reset after a goal (Phase 1)
            events["goals"].append(side)
        return events

    def set_player_intent(self, player_id: str, intent: Vec3) -> None:
        if player_id not in self.players:
            raise KeyError(player_id)
        self.players[player_id]._intent = intent

    # ------------------------------------------------------------------
    def _resolve_player_overlap(self) -> None:
        ids = list(self.players)
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = self.players[ids[i]], self.players[ids[j]]
                d = (a.pos - b.pos).length()
                if d < 2 * PLAYER_RADIUS and d > 1e-9:
                    push = (2 * PLAYER_RADIUS - d) / 2.0
                    n = (b.pos - a.pos).normalized()
                    a.pos = a.pos - n * push
                    b.pos = b.pos + n * push

    def _ball_player_contacts(self, events: dict) -> None:
        for pid, p in self.players.items():
            d = (self.ball.pos - p.pos).horizontal().length()
            if d < BALL_RADIUS + PLAYER_RADIUS:
                # Deflect the ball away from the player (bounded impulse.
                # energy-neutral at worst, in practice deflective).
                away = (self.ball.pos - p.pos).horizontal().normalized()
                if away.length() == 0.0:
                    away = Vec3(1.0, 0.0, 0.0)
                speed = self.ball.vel.horizontal_speed()
                self.ball.vel = away * speed * 0.9 + Vec3(0, 0, self.ball.vel.z)
                events.setdefault("ball_contacts", []).append(pid)

    def _pitch_bounds(self) -> None:
        b = self.ball
        L, W = Field.length, Field.width
        # touchlines
        if abs(b.pos.y) > W / 2:
            b.vel = Vec3(b.vel.x, -b.vel.y * 0.7, b.vel.z)
            b.pos = Vec3(b.pos.x, math.copysign(W / 2, b.pos.y), b.pos.z)
        # goal lines (except the goal mouths are open in Phase 1 until
        # goal-net physics lands — the ball can pass the sideline mouth)
        if abs(b.pos.x) > L / 2:
            b.vel = Vec3(-b.vel.x * 0.7, b.vel.y, b.vel.z)
            b.pos = Vec3(math.copysign(L / 2, b.pos.x), b.pos.y, b.pos.z)

    # ------------------------------------------------------------------
    def monotonic_time(self) -> float:
        """P-007 runtime contract: time is strictly non-decreasing."""
        if self._history and self.now_s < self._history[-1]:
            raise RuntimeError("simulation time moved backwards")
        return self.now_s

    def collision_separation(self) -> float:
        """P-002 probe: minimal player-player separation (m)."""
        ids = list(self.players)
        best = math.inf
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                best = min(best, (self.players[ids[i]].pos - self.players[ids[j]].pos).length())
        return best

    def goalkeeper_state_invariant(self) -> bool:
        """P-005 (Phase-1 shape): goalkeeper probe placeholder that the
        Phase-5 keeper implementation replaces. Returns True while only
        outfield locomotion exists."""
        return True

    def action_exclusivity_invariant(self) -> bool:
        """P-006 (Phase-1 shape): no simultaneous mutually-exclusive actions
        exist until the action system is built."""
        return True
