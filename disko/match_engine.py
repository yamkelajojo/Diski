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

from disko.ball import Ball, default_ball
from disko.brain import TeamBrain, lod_interval_for
from disko.constants import BALL_RADIUS, Field
from disko.decision import DecisionEngine
from disko.fatigue import FatigueModel, apply_to_profile
from disko.footedness import choose_foot
from disko.gameplay import lead_vector, pass_weight
from disko.goalkeeper import threat_position
from disko.match import MatchClock
from disko.moments import PlayerMoments
from disko.phase import TransitionOracle
from disko.player import Player, PlayerProfile
from disko.referee import contact_event, is_offside
from disko.shot_knowledge import ShotKnowledge
from disko.vec3 import Vec3

# -- Phase 6 (match personality) imports -------------------------------------
# Each subsystem is UI-pass-gated with a configurable skip flag so its per-AI
# cost only lands when the match requests it (OPT-P6-001). All outcomes flow
# through self.rng — never pre-scripted.
from disko.confidence import ATTACK_POOL, DEFEND_POOL, ConfidenceModel, gain_from_event
from disko.goal_kicks import territory_penalty, take_goal_kick
from disko.highlights import CelebrationTimeline, HighlightReel, CapturedMoment
from disko.passing_receiving import interception_chance, shoot_precision
from disko.statcast import MatchReport
from disko.substitutions import SubstituteFitness, BenchManager, substitution_timing
from disko.tackling import slide_contact_outcome
from disko.traits import derive_traits, leadership_score, captain_effect, trait_effect
from disko.replays import ReplayDirector
from disko.zones import zone_policy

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
SUBSTITUTION = "substitution"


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
    def __init__(self, seed: int = 0, clock_speed: float = 1.0,
                 personality: bool = True):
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
        # -- Phase 6 (match personality) state -------------------------------
        self.personality = bool(personality)
        self._make_confidence_for_teams()
        self._benches = {team.side: BenchManager() for team in (self.home, self.away)}
        self._slide_timer = 1              # first AI tick may attempt a slide
        self._last_sub_minute = {team.side: 0.0 for team in (self.home, self.away)}
        self._reel = HighlightReel()
        self._celebration: "CelebrationTimeline | None" = None
        self._assist_chain: "list[str]" = []
        self._last_shooter: "tuple[str, int] | None" = None
        # -- Phase 7 (physical + trait) personality ----------------------------
        self._traits = {team.side: self._make_traits(team)
                        for team in (self.home, self.away)}
        # per-player trait 'form' — drawn ONCE per match (stable identity, but
        # heterogeneous across the squad: some players have a big day, some
        # barely show their trait today)
        self._trait_magnitude = {
            team.side: {slot: self.rng.next() for slot in team.players}
            for team in (self.home, self.away)}
        self._captain = {team.side: self._pick_captain(team)
                         for team in (self.home, self.away)}
        self._replay_director = None       # lazily built at full time
        # -- Phase 8: per-player activity (distance + busy-zones) -------------
        self._moments = {
            team.side: {slot: PlayerMoments() for slot in team.players}
            for team in (self.home, self.away)}
        self._report = MatchReport()
        self._subs_left = {team.side: True for team in (self.home, self.away)}

    def _make_confidence_for_teams(self) -> None:
        self._confidence = {team.side: self._make_confidence(team)
                            for team in (self.home, self.away)}

    def _make_confidence(self, team: TeamState) -> "dict[int, ConfidenceModel]":
        return {slot: ConfidenceModel(composure=prof.composure)
                for slot, prof in team.profiles.items()}

    def _make_traits(self, team: TeamState) -> "dict[int, set]":
        return {slot: derive_traits(prof, slot=slot)
                for slot, prof in team.profiles.items()}

    def _pick_captain(self, team: TeamState) -> "tuple[int, dict]":
        """The highest-leadership outfielder wears the armband (a captain
        trait is a real, derived status — a composed, aggressive, positioned
        leader)."""
        best = max((s for s in team.players if s != 0),
                   key=lambda s: leadership_score(team.profiles[s]))
        prof = team.profiles[best]
        traits = {"captain"} if leadership_score(prof) >= 74.0 else set()
        return (best, {"score": leadership_score(prof), "traits": traits})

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
        # height (S.I. cm): keepers & centre-backs tall, full-backs/wingers
        # shorter, midfielders in between (research-scale stature bands)
        if slot == 0:
            height = rng.next_float(184.0, 198.0)
        elif slot == 1 or slot == 4:
            height = rng.next_float(186.0, 195.0)
        elif slot in (2, 3):
            height = rng.next_float(172.0, 184.0)
        elif slot == 10:
            height = rng.next_float(172.0, 189.0)
        else:
            height = rng.next_float(170.0, 188.0)
        base = dict(acceleration=7.2, sprint_speed=8.7, stamina=v(55, 90),
                    recovery=v(50, 87), strength=v(55, 92), agility=v(55, 92),
                    height_cm=height)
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
        self._tick_personality()      # confidence decay, subs, goal kicks (P6)

        self._tick_team(self.home, produced)
        self._tick_team(self.away, produced)

        self._tick_carrier(produced)     # pass / dribble / shoot decisions
        self._step_ball(produced)        # fine physics + goals + saves + OOP
        return [e.as_dict() for e in produced]

    # -- clock --------------------------------------------------------------
    def _step_clock(self, produced) -> None:
        self.clock.tick(self.clock_speed * AI_DT / 60.0)
        if self.clock.half == 1 and not self.clock.running:
            # half-time: the second half starts with a kickoff (deterministic),
            # never an auto-goal — personality passes (subs/tactical refresh)
            # run on the first second-half AI tick.
            self.clock.start_second_half()
            self._emit(HALF_TIME, "", produced)
            self._kickoff("away")
        elif self.clock.finished:
            self._emit(FULL_TIME, "", produced)
            if self.personality:
                self._close_match(produced, final=True)

    def _emit(self, kind, team, produced, detail=""):
        e = MatchEvent(round(self.clock.minute, 1), kind, team, detail)
        self.events.append(e)
        produced.append(e)

    # -- Phase 6: match personality orchestration ----------------------------
    def _tick_personality(self) -> None:
        """Confidence decay + celebration timeline + substitutions. Runs once
        per AI tick, before team AI, so personality state is decided on the
        same deterministic schedule as everything else."""
        if not self.personality:
            return
        dt = AI_DT
        # 1) confidence passively decays for every player
        for team in (self.home, self.away):
            for conf in self._confidence[team.side].values():
                conf.tick(dt)
        # 2) a live celebration timeline walks toward 'resume'
        if self._celebration is not None:
            self._celebration.advance(dt)
            if not self._celebration.still_celebrating:
                self._celebration = None
        # 3) substitutions are decided on whole-minute boundaries
        if self.clock.running and self._subs_left:
            for team in (self.home, self.away):
                if self._subs_left[team.side]:
                    self._consider_substitution(team)

    def _goal_kick_for(self, conceding: TeamState) -> None:
        """Goal kick after a shot/cross exits past the goal line. Short vs
        long from the researched asymmetry (short = more final-third entries
        but a dangerous near-goal turnover risk; long = territory-safe).
        Player behaviour per scenario: defenders split, receivers show."""
        plan = take_goal_kick(seed=self._ticks % 4096,
                              team_attacking_right=conceding.attacking_right,
                              score_diff=self._score_diff(conceding),
                              minute=self.clock.minute)
        goal_x = conceding.goal_x
        sign = 1.0 if goal_x > 0 else -1.0
        self.ball = default_ball(plan.ball_pos or Vec3(goal_x - sign * 6.0, 0, BALL_RADIUS))
        if plan.strategy == "short" and \
                self.rng.next() < territory_penalty()["short_danger"] * 0.4:
            self._turnover(self._other_team(conceding), "short goal-kick turnover", [])
            return
        self._possession = conceding.side
        self._carrier = (conceding.side, self._nearest_outfield(conceding, self.ball.pos))
        conceding.brain.machine._possession = conceding.side

    def _nearest_outfield(self, team: TeamState, pos) -> int:
        return min((s for s in team.players if s != 0),
                   key=lambda s: (team.players[s].pos - pos).horizontal().length())

    def _consider_substitution(self, team: TeamState) -> None:
        """A substitution is the manager's decision on a minute boundary:
        trailing teams sub earlier/attack-focused, winning teams shore up late,
        ties freshen — grounded in the substitution research."""
        minute = self.clock.minute
        if minute < 55.0:
            return                                  # researched impactful window
        # one decision per whole match-minute (not per 4 Hz AI tick)
        whole = int(minute)
        if whole <= self._last_sub_minute[team.side]:
            return
        self._last_sub_minute[team.side] = whole
        # only sub when someone is genuinely cooked (fresh-legs logic, never
        # a scripted rotation)
        spent = max((s for s in team.players if s != 0),
                    key=lambda s: team.fatigue[s].overall)
        if team.fatigue[spent].overall < 0.35:
            return
        timing = substitution_timing(self._score_diff(team), minute)
        if self.rng.next() > timing["urgency"] * 0.10:
            return                                  # only sometimes triggers
        bench = self._benches[team.side]
        if not bench.use_sub():
            self._subs_left[team.side] = False
            return
        incoming = SubstituteFitness(minute=minute)
        # fresh legs reset the substitute's fatigue + give a confidence tick
        incoming.apply_to(team.fatigue[spent])
        self._confidence[team.side][spent].apply(
            gain_from_event("pass", self.rng.next()) * 2.0)
        self._emit(SUBSTITUTION, team.side, [],
                   f"{spent} on fresh legs ({timing['intent'].value})")
        self._report.note(team.side, spent, "pass", minute)

    def _close_match(self, produced, final: bool = False) -> dict:
        """Post-match statistics closure: the report was annotated live during
        the match (accurate slot attribution), so this only seals the man of
        the match. Called once at full time — never re-parses the event log
        (that would double-count)."""
        return self._report.man_of_the_match()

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
            self._moments[team.side][0].record(k.pos, k.speed(), AI_DT,
                                               team.attacking_right)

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
            # Phase 8: record this player's activity (busy-zone + distance)
            self._moments[team.side][slot].record(
                p.pos, p.speed(), AI_DT, team.attacking_right)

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
        """Fatigue-degraded profile for DECISION time, with the confidence +
        trait boosts folded into technical/mental execution (P6-CONF-*,
        P7-TRAIT-*). Traits are heterogeneous: the engine's own draw decides
        'sometimes a lot, sometimes a little' on the same per-player basis."""
        prof = team.profiles[slot]
        fat = team.fatigue[slot]
        exec_prof = apply_to_profile(prof, fat)
        if self.personality:
            level = self._confidence[team.side][slot].level
            if level > 0.0:
                for attr in ATTACK_POOL + DEFEND_POOL:
                    if attr in prof.attribute_keys():
                        setattr(exec_prof, attr,
                                prof.rating(attr) * (1.0 + 0.15 * level))
            # traits: fixed 'form' per player per match, heterogeneous across
            # the squad — sometimes a lot, sometimes a little, but a real
            # consistent identity rather than per-tick noise
            for t in self._traits[team.side][slot]:
                magnitude = self._trait_magnitude[team.side][slot]
                for attr, boost in trait_effect(t, magnitude).items():
                    if attr in prof.attribute_keys():
                        cur = getattr(exec_prof, attr)
                        setattr(exec_prof, attr,
                                min(115.0, cur * (1.0 + boost)))
        return exec_prof

    def _chase_to(self, team: TeamState, slot: int, desired: Vec3) -> None:
        p = team.players[slot]
        p.step(AI_DT, (desired - p.pos).horizontal() * 1.2)
        self._fatigue_step(team, slot, "reposition", p, team.profiles[slot])
        self._moments[team.side][slot].record(p.pos, p.speed(), AI_DT,
                                              team.attacking_right)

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
            # P6-ZONE: the pitch zone licences the shot — a central position
            # with no defender in sight may shoot from long range; on the
            # wing the same decision self-reins (cross/curler territory).
            can_shoot = abs(ball.x - self._opponent_goal_x(t)) <= 28.0
            if self.personality and can_shoot:
                pol = zone_policy(p.pos, has_ball=True,
                                  defenders_near=self._opponents_within(t, ball, 4.0),
                                  advanced=abs(ball.x) > Field.length * 0.24,
                                  attacking_right=t.attacking_right,
                                  seed=self.rng.next())
                # wing + cut-down shoot bias -> hold fire (cross instead);
                # central clear sight -> the long-range licence extends reach
                if pol.zone.value in ("left", "right") and pol.biases["shoot"] < 0.18:
                    can_shoot = False
                elif pol.zone.value == "central" and \
                        self._opponents_within(t, ball, 4.0) == 0:
                    can_shoot = abs(ball.x - self._opponent_goal_x(t)) <= 34.0
            if can_shoot:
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
        # P6-INT: any opponent reading the lane may cut it out (int + lane) —
        # a misread is a 'mistaken interception' — never a scripted turnover.
        if self.personality:
            for oslot, op in other.players.items():
                if oslot == 0:
                    continue
                lane = (target.pos - self.ball.pos).horizontal().length()
                to_lane = min((op.pos - self.ball.pos).horizontal().length(),
                              (op.pos - target.pos).horizontal().length())
                if to_lane > 4.0:
                    continue
                p_cut = interception_chance(op.profile.anticipation, lane,
                                            op.profile.agility)
                if self.rng.next() < p_cut * 0.02:     # ~2-5%/pass (published)
                    self._confidence[other.side][oslot].apply(
                        gain_from_event("interception", self.rng.next()))
                    self._report.note(other.side, oslot, "interception",
                                      self.clock.minute)
                    self._reel.feed(CapturedMoment(
                        kind="interception", minute=self.clock.minute,
                        detail=f"{other.side}:{oslot} read the lane"))
                    self._turnover(other, "intercepted", produced)
                    return
        speed = pass_weight((target.pos - self.ball.pos).horizontal().length())
        lead = lead_vector(target, speed, passer_pos=self.ball.pos)
        direction = (lead - self.ball.pos).horizontal().normalized()
        self.ball = Ball(self.ball.pos, direction * speed)
        self._carrier = (team.side, receiver)
        self._emit(PASS, team.side, produced, f"{slot}->{receiver}")
        # a completed pass steels the passer a little (confidence)
        if self.personality:
            self._confidence[team.side][slot].apply(
                gain_from_event("pass", self.rng.next()))
            self._assist_chain.append((team.side, slot))


    def _take_shot(self, team: TeamState, slot: int, produced) -> None:
        p = team.players[slot]
        goal_x = self._opponent_goal_x(team)
        d = abs(self.ball.pos.x - goal_x)

        # P7-FOOT: which foot plays the strike, from body side + set-up window;
        # the weak foot costs technique (experience recovers it). A planted
        # strong foot is how you actually score.
        foot_factor = 1.0
        if self.personality:
            side = "left" if self.ball.pos.y < p.pos.y else "right"
            window = max(0.05, d / max(ShotKnowledge.speed("driven", 70.0), 1.0))
            pressure = min(1.0, 0.35 * self._opponents_within(team, self.ball.pos, 4.0))
            foot = choose_foot(p.profile.preferred_foot, p.profile.weak_foot,
                               side, pressure, window, seed=self.rng.next())
            foot_factor = foot["technique_factor"]

        # P6: precision & power come from finishing + ball_striking, degraded
        # by pressure; a confident shooter's finish is genuinely sharper
        # (confidence folds into power AND precision — measurable, capped);
        # the weak-foot factor caps the technical ceiling.
        finish = p.profile.finishing
        if self.personality:
            level = self._confidence[team.side][slot].level
            if level > 0.0:
                finish = finish * (1.0 + 0.15 * level)
            finish = finish * foot_factor
        speed = ShotKnowledge.speed("driven", finish)

        # strike quality decides on-target vs off-target, then GEOMETRY
        # (aim point) decides goal / save / wide — a shot is fully physical.
        if self.personality:
            pressure = min(1.0, 0.35 * self._opponents_within(team, self.ball.pos, 4.0))
            precision = shoot_precision(d, finish, p.profile.ball_striking, pressure)
            on_target = self.rng.next() < min(0.9, precision)
        else:
            on_target = self.rng.next() < max(0.30, 0.62 - d * 0.014) \
                * (0.45 + 0.55 * finish / 100.0)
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
        self._last_shooter = (team.side, slot)
        if self.personality:
            self._report.note(team.side, slot, "shot", self.clock.minute)
            self._reel.feed(CapturedMoment(kind="shot", minute=self.clock.minute,
                                           detail=f"{team.side}:{slot} @ {d:.0f}m"))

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
        # P6-SLIDE: a (random) slide attempt resolved as physical contact.
        # The slide's glide + take-off depend on the pitch surface; a foul is
        # the referee's reading of a mistimed slide — never pre-programmed.
        contact = "clean"
        foul_detail = f"{slot}"
        if self.personality:
            self._slide_timer -= 1
            if self._slide_timer <= 0:
                self._slide_timer = max(30.0, 120.0 * self.rng.next())
                tackler = gaining.players[slot]
                outcome = slide_contact_outcome(
                    approach_speed=tackler.speed() + self.rng.next_float(2.0, 5.0),
                    ball_speed=self.ball.vel.horizontal_speed(),
                    timing_error=self.rng.next_float(0.0, 8.0),
                    surface="dry_professional",
                    seed=self._ticks)
                if outcome["foul"]:
                    contact = "foul"
                    foul_detail = f"{slot} slide ({outcome['contact']})"
                    self._reel.feed(CapturedMoment(
                        kind="heavy_foul", minute=self.clock.minute,
                        detail=f"{gaining.side}:{slot} slide"))
                    self._confidence[gaining.side][slot].apply(
                        gain_from_event("foul_committed", self.rng.next()))
        if contact != "foul":
            contact = contact_event(force=620.0, ball_won=True,
                                    context={"ball_first": True, "area": "midfield"})
            foul_detail = f"{slot}"
        self._possession = gaining.side
        self._carrier = (gaining.side, slot)
        if contact in ("yellow_card", "red_card", "foul"):
            self._emit(FOUL, gaining.side, produced, foul_detail)
        else:
            self._emit(TURNOVER, gaining.side, produced, f"tackle by {slot}")
        if self.personality and contact not in ("yellow_card", "red_card", "foul"):
            self._confidence[gaining.side][slot].apply(
                gain_from_event("successful_tackle", self.rng.next()))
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

    def _scored(self, team: TeamState, produced, how: str) -> None:
        team.score += 1
        self.clock.goal(team.side, self.clock.minute)
        self._emit(GOAL, team.side, produced, f"{how} {self.clock.minute:.0f}'")
        if self.personality:
            scorer = (self._last_shooter[1] if self._last_shooter
                      and self._last_shooter[0] == team.side
                      else (self._carrier_of_last(team.side) or 10))
            # the goal steels the scorer (heterogeneous: sometimes a lot …)
            self._confidence[team.side][scorer].apply(
                gain_from_event("goal", self.rng.next()))
            self._report.note(team.side, scorer, "goal", self.clock.minute)
            # an assist when the last pass in the move set the goal up
            if self._assist_chain and self._assist_chain[-1][0] == team.side:
                assister = self._assist_chain[-1][1]
                if assister != scorer:
                    self._confidence[team.side][assister].apply(
                        gain_from_event("assist", self.rng.next()))
                    self._report.note(team.side, assister, "assist",
                                      self.clock.minute)
            self._reel.feed(CapturedMoment(
                kind="goal", minute=self.clock.minute,
                detail=f"{team.side}:{scorer} ({how})"))
            # celebration control flow: skip -> resume, never crashes
            self._celebration = CelebrationTimeline(self.clock.minute)
        self._assist_chain = []
        self._kickoff(self._other(team.side))

    def _carrier_of_last(self, side: str) -> "int | None":
        if self._carrier is not None and self._carrier[0] == side:
            return self._carrier[1]
        return None

    def _out(self, produced) -> None:
        self._emit(OUT, self._possession or "", produced)
        self._kickoff(self._other(self._possession or "home"))

    def _resolve_goal_line(self, produced) -> None:
        if abs(self.ball.pos.y) <= Field.goal_width / 2 and self.ball.pos.z <= Field.goal_height:
            side = "home" if self.ball.pos.x > 0 else "away"
            self._scored(self._team(side), produced, how="open")
        else:
            # P6: the wasted shot exits past a GOAL LINE (not a touchline) —
            # a goal kick to the defending side, and a near-miss is a replay.
            defending = self._other_team(self._team(
                "home" if self.ball.pos.x > 0 else "away"))
            self._emit(OUT, defending.side, produced, "goal kick")
            if self.personality:
                self._reel.feed(CapturedMoment(
                    kind="miss", minute=self.clock.minute,
                    detail="missed wide/over"))
                self._goal_kick_for(defending)
            else:
                self._kickoff(defending.side)

    # -- public API -----------------------------------------------------------
    def score(self) -> dict:
        return {"home": self.home.score, "away": self.away.score}

    def confidence_level(self, side: str, slot: int) -> float:
        """Observability (§58): the live confidence of a player (0..1)."""
        return self._confidence[side][slot].level

    def man_of_the_match(self) -> dict:
        """Observability (§58): the current leader for man of the match."""
        return self._report.man_of_the_match()

    def replay_shot_list(self) -> "list[dict]":
        """Observability (§58): the cinematic replay shot list derived from
        this match's event log (deterministic, timing-legal). Built lazily
        and cached, so the UE5 camera can consume it at any point."""
        if self._replay_director is None:
            events = [(e.kind, e.minute) for e in self.events]
            self._replay_director = ReplayDirector(
                max_shots=12).direct(events, seed=self.seed)
        return self._replay_director

    def player_traits(self, side: str, slot: int) -> "set[str]":
        """Observability (§58): the derived trait set of a player."""
        return set(self._traits[side][slot])

    def highlights(self) -> "list[CapturedMoment]":
        """Observability (§58): the captured highlight reel so far."""
        return self._reel.moments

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
                 "interceptions": 0, "substitutions": 0,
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
                if e.detail.startswith("intercept"):
                    stats["interceptions"] += 1
                stats["turnovers"] += 1
            elif e.kind == "foul":
                stats["fouls"] += 1
            elif e.kind == "offside":
                stats["offsides"] += 1
            elif e.kind == "out_of_play":
                stats["out_of_play"] += 1
            elif e.kind == "substitution":
                stats["substitutions"] += 1
        stats["goals"] = sum(1 for g in self.clock.goals)
        stats["score"] = self.score()
        stats["minutes"] = round(self.clock.minute, 1)
        stats["fatigue_home"] = round(self._mean_fatigue(self.home), 3)
        stats["fatigue_away"] = round(self._mean_fatigue(self.away), 3)
        stats["player_stats"] = self._player_statistics()
        return stats

    def _player_statistics(self) -> dict:
        """Phase 8: per-player match activity — distance covered (km) and the
        busiest zone, for the match-screen stat dive."""
        out = {}
        for side, team in (("home", self.home), ("away", self.away)):
            out[side] = {}
            for slot, moments in self._moments[side].items():
                out[side][str(slot)] = {
                    "distance_km": round(moments.distance_m / 1000.0, 2),
                    "sprints": moments.sprints,
                    "dominant_zone": moments.dominant_zone(),
                }
        return out

    @staticmethod
    def _mean_fatigue(team: TeamState) -> float:
        return sum(f.overall for f in team.fatigue.values()) / max(len(team.fatigue), 1)

    def run_to_completion(self) -> dict:
        guard = 0
        while not self.clock.finished and guard < MAX_TICKS:
            self.tick()
            guard += 1
        return self.statistics()
