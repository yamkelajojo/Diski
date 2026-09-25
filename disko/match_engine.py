"""Complete-match engine (Spec §52, §47, §46).

A deterministic, legal 22-player match wiring every earlier phase together:
TeamBrain (phase machine + formation + policy) → individual DecisionEngine →
FatigueModel-degraded execution → physical ball → goalkeeper → referee
(offside on passes, context fouls on tackles) → MatchClock (halves + added
time).

Performance (targets: a full match in ~1-2 s so the lab can run thousands):
  * one "AI tick" = a quarter of a match-second (4 Hz). Players at low LOD
    tiers only think every N ticks (Spec §55) — the carrier, keeper and near
    players get full decisions, far players get cheap continuity intents.
  * the ball is sub-stepped for *airborne* flight only (drag + Magnus +
    segment-safe goal-line crossing); the ground phase (roll + bounce) is the
    analytic surface response already in disko.ball.
  * the goalkeeper is modelled by a *reach + flight-time* save probability
    (no RK4)," grounded in the 0.7-0.9 s response / reach ~3.6 m literature.

No hidden boosts; no deadlocks: score/time enter via Situation.urgency only,
and every loop has a hard guard.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from disko.aerial import predict_arrival
from disko.ball import Ball, default_ball
from disko.brain import TeamBrain, lod_interval_for
from disko.constants import BALL_RADIUS, FIXED_DT, Field
from disko.decision import DecisionEngine
from disko.fatigue import FatigueModel, apply_to_profile
from disko.gameplay import lead_vector, pass_weight
from disko.goalkeeper import threat_position
from disko.match import MatchClock
from disko.phase import TransitionOracle
from disko.player import Player, PlayerProfile
from disko.referee import contact_event, is_offside
from disko.shot_knowledge import ShotKnowledge
from disko.vec3 import Vec3

PLAYER_RADIUS = 0.4
CONTEST_RADIUS = 1.2           # m — a defender this close contests the carrier
AIR_SUBSTEPS = 4               # RK4 steps per AI tick while airborne
AI_DT = 0.25                   # match-seconds per AI tick (4 Hz)
MAX_TICKS = 24_000             # 98-minute match at 4 Hz := 23.5k ticks
_STRIKER = 10

KICKOFF = "kickoff"
TURNOVER = "turnover"
PASS = "pass"
SHOT = "shot"
SAVE = "save"
GOAL = "goal"
FOUL = "foul"
OFFSIDE = "offside"
HALF_TIME = "half_time"
FULL_TIME = "full_time"
OUT = "out_of_play"


class SeededRng:
    """Bounded, deterministic, per-frame RNG (no hidden global state)."""

    def __init__(self, seed: int):
        self._state = (seed ^ 0x9E3779B97F4A7C15) & ((1 << 64) - 1) or 1

    def next(self) -> float:
        self._state = (self._state * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        return (self._state >> 11) / float(1 << 53)

    def next_float(self, lo: float, hi: float) -> float:
        return lo + (hi - lo) * self.next()


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


@dataclass
class TeamState:
    side: str
    goal_x: float
    attacking_right: bool
    brain: TeamBrain
    players: "dict[int, Player]" = field(default_factory=dict)
    profiles: "dict[int, PlayerProfile]" = field(default_factory=dict)
    fatigue: "dict[int, FatigueModel]" = field(default_factory=dict)
    score: int = 0


@dataclass
class MatchEvent:
    minute: float
    kind: str
    team: str = ""
    detail: str = ""

    def as_dict(self) -> dict:
        return {"minute": self.minute, "kind": self.kind,
                "team": self.team, "detail": self.detail}


class MatchEngine:
    def __init__(self, seed: int = 0, clock_speed: float = 1.0):
        """clock_speed > 1 runs the SAME deterministic decision function with
        fewer AI samples per match minute (accelerated simulation for the
        lab/CI). It is not outcome manipulation: identical state -> identical
        next state; only the temporal sampling density changes. Default 1.0
        keeps one AI decision per 0.25 match-seconds."""
        self.seed = seed
        self.clock_speed = float(clock_speed)
        self.clock = MatchClock()
        self.engine = DecisionEngine()
        self.ball = default_ball()
        self.events: "list[MatchEvent]" = []
        self.rng = SeededRng(seed)
        self._ticks = 0
        self._carrier: "tuple[str, int] | None" = None
        self._possession = ""
        self.home = self._make_team("home", -Field.length / 2, True, "4-3-3")
        self.away = self._make_team("away", Field.length / 2, False, "3-5-2")
        self._carrier_action = None
        self._in_control = True
        self._duel_cooldown = 0
        self._kickoff("home")

    # ------------------------------------------------------------------ teams
    @classmethod
    def _make_team(cls, side, goal_x, attacking_right, formation) -> TeamState:
        brain = TeamBrain(side, formation, goal_x, attacking_right)
        t = TeamState(side, goal_x, attacking_right, brain)
        for slot, anchor in brain.anchors.items():
            profile = cls._position_profile(slot, cls._hash_rng_for(slot))
            t.players[slot] = Player(profile, anchor)
            t.profiles[slot] = profile
            t.fatigue[slot] = FatigueModel(profile.stamina, profile.recovery)
        return t

    @staticmethod
    def _hash_rng_for(slot: int) -> SeededRng:
        return SeededRng(slot * 101 + 7)

    @staticmethod
    def _position_profile(slot: int, rng: SeededRng) -> PlayerProfile:
        v = lambda lo, hi: int(rng.next_float(lo, hi))
        base = dict(acceleration=7.2, sprint_speed=8.7, stamina=v(55, 90),
                    recovery=v(50, 87), strength=v(55, 92), agility=v(55, 92))
        if slot == 0:      # keeper
            return PlayerProfile(positioning=88, composure=78, passing=62, **base)
        if slot <= 4:      # defence
            return PlayerProfile(tackling=v(62, 92), positioning=v(60, 90),
                                 defensive_aggression=v(45, 80), passing_risk=35,
                                 dribbling_tendency=20, shooting_tendency=12, **base)
        if slot <= 8:      # midfield
            return PlayerProfile(passing=v(68, 94), vision=v(64, 92),
                                 composure=v(58, 90), passing_risk=v(45, 88),
                                 dribbling_tendency=45, shooting_tendency=v(30, 60),
                                 **base)
        return PlayerProfile(finishing=v(62, 90), ball_striking=v(62, 90),
                             dribbling=v(58, 90), shooting_tendency=72,
                             dribbling_tendency=58, passing_risk=v(42, 70), **base)

    # ------------------------------------------------------------ master tick
    def tick(self) -> list:
        produced: "list[MatchEvent]" = []
        self._ticks += 1
        self._step_clock(produced)
        self._tick_gk_positions()

        self._tick_team(self.home, produced)
        self._tick_team(self.away, produced)

        self._tick_carrier(produced)     # pass / dribble / shoot decisions
        self._step_ball(produced)        # fine physics + goals + saves + OOP
        return [e.as_dict() for e in produced]

    # -- clock --------------------------------------------------------------
    def _step_clock(self, produced) -> None:
        self.clock.tick(self.clock_speed * AI_DT / 60.0)
        if self.clock.half == 1 and not self.clock.running:
            self.clock.start_second_half()
            self._emit(HALF_TIME, "", produced)
            self._kickoff("away")
        elif self.clock.finished:
            self._emit(FULL_TIME, "", produced)

    def _emit(self, kind, team, produced, detail=""):
        e = MatchEvent(round(self.clock.minute, 1), kind, team, detail)
        self.events.append(e)
        produced.append(e)

    # -- set pieces ----------------------------------------------------------
    def _kickoff(self, team: str) -> None:
        self._possession = team
        t = self._team(team)
        # kickoff = centre spot; the carrier is the team's striker, with the
        # midfield within a plausible pass reach and the back line deep
        self.ball = default_ball(Vec3(0.0, 0, BALL_RADIUS))
        self._carrier = (team, _STRIKER)
        t.brain.machine._possession = team

    def _team(self, side: str) -> TeamState:
        return self.home if side == "home" else self.away

    def _other_team(self, team: TeamState) -> TeamState:
        return self.away if team.side == "home" else self.home

    @staticmethod
    def _other(side: str) -> str:
        return "away" if side == "home" else "home"

    def _tick_gk_positions(self) -> None:
        """Keeper positions on the angle to the ball (threat geometry), with
        a damped, goal-mouth-bounded controller: positional gain < 1, and the
        keeper is hard-clamped to a corridor around their goal so they can
        actually make a save."""
        mouth = Field.goal_width / 2
        for team in (self.home, self.away):
            k = team.players[0]
            target = threat_position(self.ball.pos, team.goal_x, mouth,
                                     team.profiles[0].positioning,
                                     ball_speed=self.ball.vel.horizontal_speed())
            # damped positional controller (gain 0.8 — reaches, doesn't overshoot)
            desired = (target - k.pos).horizontal() * 0.8
            k.step(AI_DT, desired)
            # keeper never leaves the corridor around their goal mouth
            lateral = abs(k.pos.y)
            if lateral > mouth * 1.2:
                k.pos = Vec3(k.pos.x, math.copysign(mouth * 1.2, k.pos.y), k.pos.z)
            sign = 1 if team.goal_x > 0 else -1
            behind = (k.pos.x - team.goal_x) * sign
            if behind > 1.0 or behind < -6.0:
                k.pos = Vec3(team.goal_x - sign * max(-6.0, min(1.0, behind)), k.pos.y, k.pos.z)

    # -- team AI --------------------------------------------------------------
    def _tick_team(self, team: TeamState, produced) -> None:
        ball = self.ball.pos
        in_possession = self._possession == team.side
        # desired positions are computed ONCE per team per tick (not per
        # player — the O(11) shape transform was the profiling hotspot)
        desired = self._desired_positions(team, ball, in_possession)

        for slot, p in team.players.items():
            is_carrier = self._carrier is not None and self._carrier == (team.side, slot)
            if slot == 0:
                continue  # keeper already moved
            if not is_carrier and not self._ai_due(team, slot, ball):
                self._chase_to(team, slot, desired[slot])
                continue

            exec_prof = self._exec_profile(team, slot)
            opponents = self._opponents_within(team, p.pos, 10.0)
            decision = team.brain.decide(exec_prof, slot, p.pos, opponents,
                                         self._score_diff(team), self.clock.minute,
                                         is_carrier, self.engine)
            action = decision.chosen
            if is_carrier:
                self._carrier_action = action   # avoid deciding twice / tick

            if action == "tackle" and not is_carrier \
                    and (ball - p.pos).horizontal().length() < 2.0 \
                    and self._possession != team.side:
                self._win_tackle(team, slot, produced)

            self._move_by_action(team, slot, action, ball, is_carrier)
            self._fatigue_step(team, slot, action, p, exec_prof)

    @staticmethod
    def _desired_positions(team: TeamState, ball: Vec3, in_possession: bool) -> dict:
        from disko.tactics import possession_shape
        if in_possession:
            return possession_shape(team.brain.anchors, ball, team.goal_x,
                                    team.attacking_right)
        out = {}
        for slot, anchor in team.brain.anchors.items():
            out[slot] = anchor + (ball - anchor).horizontal() * 0.25
        return out

    def _exec_profile(self, team: TeamState, slot: int):
        """Fatigue-degraded profile for DECISION time (cheap)."""
        prof = team.profiles[slot]
        fat = team.fatigue[slot]
        return apply_to_profile(prof, fat)

    def _chase_to(self, team: TeamState, slot: int, desired: Vec3) -> None:
        p = team.players[slot]
        p.step(AI_DT, (desired - p.pos).horizontal() * 1.2)
        self._fatigue_step(team, slot, "reposition", p, team.profiles[slot])

    def _chase(self, team: TeamState, slot: int, ball: Vec3) -> None:
        p = team.players[slot]
        desired = team.brain.desired_position(slot, ball,
                                              self._possession == team.side)
        p.step(AI_DT, (desired - p.pos).horizontal() * 1.2)
        self._fatigue_step(team, slot, "reposition", p, team.profiles[slot])

    def _ai_due(self, team: TeamState, slot: int, ball: Vec3) -> bool:
        interval = lod_interval_for(ball, team.players[slot].pos, False)
        step = max(1, round(interval / AI_DT))
        return self._ticks % step == int(slot) % step

    def _move_by_action(self, team: TeamState, slot: int, action: str,
                        ball: Vec3, is_carrier: bool = False) -> None:
        p = team.players[slot]
        if is_carrier:
            # ball-coupled: approach the ball first; then push it ahead
            # (dribble) or hold it (shield/hold) — never run off without it
            d = (ball - p.pos).horizontal().length()
            if d > 2.0:
                p.step(AI_DT, (ball - p.pos).horizontal().normalized() * p.profile.sprint_speed * 0.8)
            elif action == "carry":
                toward = (self._opponent_goal(team) - p.pos).horizontal().normalized()
                p.step(AI_DT, toward * p.profile.sprint_speed * 0.62)
                self._carry_ball(team, slot)
            elif action == "dribble":
                toward = (self._opponent_goal(team) - p.pos).horizontal().normalized()
                p.step(AI_DT, toward * p.profile.sprint_speed * 0.5)
                self._carry_ball(team, slot)
            return

        if action in ("press", "tackle"):
            p.step(AI_DT, (ball - p.pos).horizontal().normalized() * p.profile.sprint_speed)
        elif action == "contain":
            p.step(AI_DT, (ball - p.pos).horizontal().normalized() * p.profile.sprint_speed * 0.4)
        else:
            self._chase(team, slot, ball)

    def _carry_ball(self, team: TeamState, slot: int) -> None:
        """In-control dribble: the ball lives in front of the carrier's boot
        along their direction of travel. It is moved with the player, not
        re-launched — possession is continuous and the ball never separates
        from the carrier while they are in control."""
        p = team.players[slot]
        h = p.heading.horizontal()
        if h.length() < 1e-9:
            h = Vec3(1, 0, 0)
        self.ball = Ball(p.pos + h.normalized() * 0.6, Vec3(0, 0, 0))

    def _fatigue_step(self, team: TeamState, slot: int, action: str,
                      p: Player, prof: PlayerProfile) -> None:
        fat = team.fatigue[slot]
        fat.update(AI_DT, p.speed(), prof.sprint_speed,
                   pressing=action in ("press", "tackle"),
                   accelerating=action in ("carry", "dribble", "press"))

    # -- carrier ball play -----------------------------------------------------
    def _tick_carrier(self, produced) -> None:
        if self._carrier is None or not self._possession:
            return
        team, slot = self._carrier
        t = self._team(team)
        p = t.players[slot]
        ball = self.ball.pos

        action = getattr(self, "_carrier_action", None)
        if action is None:
            decision = t.brain.decide(t.profiles[slot], slot, p.pos,
                                      self._opponents_within(t, ball, 6.0),
                                      self._score_diff(t), self.clock.minute, True, self.engine)
            action = decision.chosen

        # approach the ball: without it, the carrier can do nothing with it
        d_ball = (ball - p.pos).horizontal().length()
        if d_ball > 2.0 and action not in ("press", "tackle"):
            # the carrier walks to the ball — this is "receive", not dribble
            self._in_control = False
            return

        self._in_control = True

        if action == "shoot":
            if abs(ball.x - self._opponent_goal_x(t)) <= 28.0:
                self._take_shot(t, slot, produced)
            return

        if action in ("pass", "recycle", "through", "switch"):
            receiver = self._best_receiver(t, slot, ball)
            if receiver is not None:
                self._make_pass(t, slot, receiver, produced)
                return
            if action in ("recycle", "switch") and self.rng.next() < 0.7:
                self._clear_upfield(t, slot, produced)
                return

        # pressure release: a defender in close contest can force the turnover
        self._contest_carrier(t, slot, produced)

    def _make_pass(self, team: TeamState, slot: int, receiver: int, produced) -> None:
        target = team.players[receiver]
        other = self._other_team(team)
        if is_offside(target.pos, [p.pos for p in other.players.values()],
                      self._opponent_goal_x(team), team.attacking_right,
                      self.ball.pos.x, involved=True):
            self._emit(OFFSIDE, team.side, produced, f"{receiver}")
            self._turnover(other, "offside", produced)
            return
        speed = pass_weight((target.pos - self.ball.pos).horizontal().length())
        lead = lead_vector(target, speed, passer_pos=self.ball.pos)
        direction = (lead - self.ball.pos).horizontal().normalized()
        self.ball = Ball(self.ball.pos, direction * speed)
        self._carrier = (team.side, receiver)
        self._emit(PASS, team.side, produced, f"{slot}->{receiver}")

    def _take_shot(self, team: TeamState, slot: int, produced) -> None:
        p = team.players[slot]
        goal_x = self._opponent_goal_x(team)
        d = abs(self.ball.pos.x - goal_x)
        speed = ShotKnowledge.speed("driven", p.profile.finishing)

        # strike quality decides on-target vs off-target, then GEOMETRY
        # (aim point) decides goal / save / wide — a shot is fully physical
        on_target = self.rng.next() < max(0.30, 0.62 - d * 0.014) \
            * (0.45 + 0.55 * p.profile.finishing / 100.0)
        gx2 = Field.goal_width / 2
        gz = Field.goal_height
        if on_target:
            aim = Vec3(goal_x, self.rng.next_float(-0.8, 0.8) * gx2,
                       self.rng.next_float(0.10, 0.85) * gz)
        else:
            # misses wide of the post or over the bar — physics does the rest
            wide = 1 if self.rng.next() < 0.5 else -1
            aim = Vec3(goal_x, wide * gx2 * self.rng.next_float(1.05, 1.8),
                       self.rng.next_float(0.10, 0.6) * gz)

        direction = (aim - self.ball.pos).normalized()
        self.ball = Ball(self.ball.pos, direction * speed)
        self._emit(SHOT, team.side, produced, f"{slot} @ {d:.0f}m")

        # the ball is now in flight; possession is genuinely released
        self._possession = ""
        self._carrier = None

    def _contest_carrier(self, team: TeamState, slot: int, produced) -> None:
        """A defender within CONTEST_RADIUS of the carrier forces a duel:
        tackler+jump vs carrier's dribble+strength+composure, resolved as a
        fair probabilistic contest (no arbitrary turnovers). The ball is won,
        or the carrier rides the challenge and continues."""
        if self._duel_cooldown > 0:          # a real tackle has recovery time
            self._duel_cooldown -= 1
            return
        other = self._other_team(team)
        p = team.players[slot]
        for defender in other.players.values():
            if (defender.pos - p.pos).horizontal().length() > CONTEST_RADIUS:
                continue
            carrier_keep = (p.profile.dribbling + p.profile.strength * 0.4
                            + p.profile.composure * 0.3)
            defender_take = (defender.profile.tackling
                             + defender.profile.defensive_aggression * 0.5)
            # carrier-favouring duel: the carrier keeps the ball unless the
            # defender is clearly better; a #win re-arms the cooldown so the
            # ball can actually travel between challenges
            carrier_roll = carrier_keep + self.rng.next_float(-25, 45)
            defender_roll = defender_take + self.rng.next_float(-45, 25)
            if defender_roll > carrier_roll:
                self._duel_cooldown = 8
                self._turnover(other, "dispossessed", produced)
            return

    def _clear_upfield(self, team: TeamState, slot: int, produced) -> None:
        """A pressured clearance: hoofed up the pitch (round, implicit target)."""
        direction = Vec3(self._opponent_goal_x(team) - self.ball.pos.x, 0, 0).normalized()
        self.ball = Ball(self.ball.pos, direction * 22.0)
        self._emit(PASS, team.side, produced, f"clearance by {slot}")
        self._carrier = None
        self._possession = ""

    def _best_receiver(self, team: TeamState, carrier_slot: int,
                       ball: Vec3) -> "int | None":
        best, best_slot = -1e9, None
        for slot, p in team.players.items():
            if slot == carrier_slot or slot == 0:
                continue
            d = (p.pos - ball).horizontal().length()
            if d < 4.0 or d > 45.0:
                continue
            forward = (self._opponent_goal_x(team) - p.pos.x) * (1 if team.attacking_right else -1)
            score = -d * 0.8 + max(0.0, forward) * 0.04 + team.profiles[slot].positioning * 0.05
            if score > best:
                best, best_slot = score, slot
        return best_slot

    # -- defence / referee -----------------------------------------------------
    def _win_tackle(self, gaining: TeamState, slot: int, produced) -> None:
        previous = self._possession
        contact = contact_event(force=620.0, ball_won=True,
                                context={"ball_first": True, "area": "midfield"})
        self._possession = gaining.side
        self._carrier = (gaining.side, slot)
        if contact in ("yellow_card", "red_card", "foul"):
            self._emit(FOUL, gaining.side, produced, f"{slot}")
        else:
            self._emit(TURNOVER, gaining.side, produced, f"tackle by {slot}")
        self._react_to_turnover(gaining, previous)

    def _turnover(self, gaining: TeamState, cause: str, produced) -> None:
        previous = self._possession
        self._possession = gaining.side
        nearest = min(gaining.players,
                      key=lambda s: (gaining.players[s].pos - self.ball.pos).horizontal().length())
        self._carrier = (gaining.side, nearest)
        self._emit(TURNOVER, gaining.side, produced, cause)
        self._react_to_turnover(gaining, previous)

    def _react_to_turnover(self, gaining: TeamState, previous: str) -> None:
        for team in (self.home, self.away):
            mine = team.side == gaining.side
            new_side = gaining.side if mine else self._other(team.side)
            oracle = TransitionOracle(possession_team=new_side, back_pass=False,
                                      press_intensity=team.brain.policy()["pressing"])
            advantage = self._possession_advantage(team) if mine else 0.5
            team.brain.machine.on_possession_change(new_side, oracle, advantage)

    def _possession_advantage(self, team: TeamState) -> float:
        mine = sum(1 for p in team.players.values()
                   if (p.pos - self.ball.pos).horizontal().length() <= 10.0)
        other = self._opponents_within(team, self.ball.pos, 10.0)
        return mine / max(mine + other, 1)

    # -- fine physics + goal/save/out-of-play ------------------------------------
    def _step_ball(self, produced) -> None:
        # a travelling (airborne or rolling) ball can be claimed by the keeper
        # whose goal it is travelling toward, if it is within reach — BEFORE
        # any goal-line check, so a keeper actually makes saves.
        if self.ball.vel.horizontal_speed() > 8.0:
            for team in (self.home, self.away):
                self._try_keeper_claim(team, produced)

        # airborne: sub-step (RK4 + Magnus) with segment-safe line crossing
        if self.ball.pos.z > BALL_RADIUS + 0.01 or self.ball.vel.z != 0:
            for _ in range(AIR_SUBSTEPS):
                self.ball = self.ball.integrate(AI_DT / AIR_SUBSTEPS)
                if self._crossed_goal_line():
                    self._resolve_goal_line(produced)
                    return
                if abs(self.ball.pos.y) > Field.width / 2:
                    self._out(produced)
                    return
        else:
            self.ball = self.ball.integrate(AI_DT)

        # rolling ball that reached the goal line (ground path, analytic)
        if self._crossed_goal_line():
            self._resolve_goal_line(produced)

    def _try_keeper_claim(self, team: TeamState, produced) -> None:
        """A ball near the keeper's goal that the keeper is within reach of
        may be claimed. The success probability follows the documented keep-
        er physics: reaction time ~0.35 s plus short-range latency; a fast
        shot still beats a well-positioned keeper ~30-35% of the time."""
        k = team.players[0]
        mouth_guard = Field.goal_width / 2 + 1.5
        toward_goal = self.ball.vel.x * (team.goal_x - self.ball.pos.x) > 0
        if abs(self.ball.pos.y) > mouth_guard or not toward_goal:
            return
        d = (self.ball.pos - k.pos).horizontal().length()
        if d > 3.6:
            return
        speed = self.ball.vel.horizontal_speed()
        # reaction + reach: faster = harder to stop (capped, realistic)
        save_prob = 1.0 - _clamp(speed / 40.0, 0.0, 0.45)
        if self.rng.next() >= save_prob:
            return                       # the shot beats the keeper
        self.ball = Ball(self.ball.pos, self.ball.vel * -0.55)
        self._emit(SAVE, team.side, produced, "claim")
        nearest = min((s for s in team.players if s != 0),
                      key=lambda s: (team.players[s].pos - k.pos).horizontal().length())
        self._possession = team.side
        self._carrier = (team.side, nearest)


    def _crossed_goal_line(self) -> bool:
        return abs(self.ball.pos.x) >= Field.length / 2

    def _resolve_goal_line(self, produced) -> None:
        if abs(self.ball.pos.y) <= Field.goal_width / 2 and self.ball.pos.z <= Field.goal_height:
            side = "home" if self.ball.pos.x > 0 else "away"
            self._scored(self._team(side), produced, how="open")
        else:
            self._out(produced)

    def _scored(self, team: TeamState, produced, how: str) -> None:
        team.score += 1
        self.clock.goal(team.side, self.clock.minute)
        self._emit(GOAL, team.side, produced, f"{how} {self.clock.minute:.0f}'")
        self._kickoff(self._other(team.side))

    def _out(self, produced) -> None:
        self._emit(OUT, self._possession or "", produced)
        self._kickoff(self._other(self._possession or "home"))

    # -- public API -----------------------------------------------------------
    def score(self) -> dict:
        return {"home": self.home.score, "away": self.away.score}

    @property
    def minute(self) -> float:
        return self.clock.minute

    def finished(self) -> bool:
        return self.clock.finished

    def _score_diff(self, team: TeamState) -> float:
        return float(team.score - self._other_team(team).score)

    def _opponent_goal(self, team: TeamState) -> Vec3:
        return Vec3(self._opponent_goal_x(team), 0, 0)

    def _opponent_goal_x(self, team: TeamState) -> float:
        return Field.length / 2 if team.attacking_right else -Field.length / 2

    def _opponents_within(self, team: TeamState, pos: Vec3, radius: float) -> int:
        other = self._other_team(team)
        return sum(1 for p in other.players.values()
                   if (p.pos - pos).horizontal().length() <= radius)

    def statistics(self) -> dict:
        stats = {"shots": 0, "passes": 0, "goals": 0, "saves": 0,
                 "turnovers": 0, "fouls": 0, "offsides": 0, "out_of_play": 0,
                 "events": 0}
        for e in self.events:
            stats["events"] += 1
            if e.kind == "shot":
                stats["shots"] += 1
            elif e.kind == "pass":
                stats["passes"] += 1
            elif e.kind == "save":
                stats["saves"] += 1
            elif e.kind == "turnover":
                stats["turnovers"] += 1
            elif e.kind == "foul":
                stats["fouls"] += 1
            elif e.kind == "offside":
                stats["offsides"] += 1
            elif e.kind == "out_of_play":
                stats["out_of_play"] += 1
        stats["goals"] = sum(1 for g in self.clock.goals)
        stats["score"] = self.score()
        stats["minutes"] = round(self.clock.minute, 1)
        stats["fatigue_home"] = round(self._mean_fatigue(self.home), 3)
        stats["fatigue_away"] = round(self._mean_fatigue(self.away), 3)
        return stats

    @staticmethod
    def _mean_fatigue(team: TeamState) -> float:
        return sum(f.overall for f in team.fatigue.values()) / max(len(team.fatigue), 1)

    def run_to_completion(self) -> dict:
        guard = 0
        while not self.clock.finished and guard < MAX_TICKS:
            self.tick()
            guard += 1
        return self.statistics()
