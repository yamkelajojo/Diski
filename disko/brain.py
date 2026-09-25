"""Team brain (Spec §19, §55) — wires phase → tactics → individual decisions.

This is the layer between the Team-phases (disko/phase.py) and the
individuals (disko/decision.py). It answers, each AI pass:

    * what phase is my team in, and which spatial discipline does that impose
    * what is my desired position this tick (phase policy via anchor shape)
    * what individual action do I take (Score-AI / LOD gated so intelligence
      is concentrated where it matters, Spec §55)

Cost: a LOD-tiered evaluation so AI expense stays bounded and *prioritised*
(immediate/nearball full decisions; far players get continuity intents).
"""
from __future__ import annotations

import math

from disko.constants import Field
from disko.decision import DecisionEngine, Situation
from disko.perception import distance_band
from disko.phase import PHASE_POLICIES, PhaseMachine
from disko.player import PlayerProfile
from disko.vec3 import Vec3

# LOD tiers (Spec §55). Interval is "sim seconds between full decisions" —
# lower tier = more frequent. Tuned so nearby/relevant players think at
# 2-4 Hz (real match-pace), far players drift on continuity intents.
LOD_INTERVALS = {
    0: 0.25,   # immediate interaction   (every AI tick / 4 Hz)
    1: 0.5,    # nearby players          (2 Hz)
    2: 1.0,    # tactically relevant     (1 Hz)
    3: 2.0,    # low relevance           (0.5 Hz, keep continuity)
}
TIER_NAMES = ("immediate", "near", "mid", "far")

# distance → tier, through the existing perception bands
BAND_TO_TIER = {"immediate": 0, "near": 1, "mid": 2, "far": 3}


def lod_interval_for(ball: Vec3, player_pos: Vec3, has_ball: bool) -> int:
    """Which update interval (in sim seconds) this player's full AI runs on.

    Musn't be arbitrary: band comes from disko.perception.distance_band, and
    the ball-carrier always tier 0."""
    if has_ball:
        return 0
    band = distance_band((ball - player_pos).horizontal().length())
    return LOD_INTERVALS[BAND_TO_TIER[band]]


class TeamBrain:
    """A per-team coordinator: phase machine + tactical intent projection."""

    def __init__(self, team: str, formation: str = "4-3-3",
                 goal_x: float = -Field.length / 2, attacking_right: bool = True):
        self.team = team
        self.formation = formation
        self.goal_x = goal_x
        self.attacking_right = attacking_right
        self.machine = PhaseMachine()
        from disko.tactics import assign_formation
        self.anchors = assign_formation(formation, goal_x, attacking_right)

    def phase(self) -> str:
        return self.machine.phase

    def policy(self) -> dict:
        return self.machine.policy()

    def has_possession(self) -> bool:
        return self.machine.possession == self.team

    def desired_position(self, slot: int, ball: Vec3,
                         using_possession_shape: bool) -> Vec3:
        """Where this slot's player should *want* to be this pass: the
        formation anchor, transformed by the phase (in possession: stretch/
        push; out of possession: compact toward the ball)."""
        from disko.tactics import possession_shape
        anchor = self.anchors.get(slot)
        if anchor is None:
            return Vec3(0, 0, 0)
        if using_possession_shape:
            return possession_shape(self.anchors, ball, self.goal_x,
                                    self.attacking_right).get(slot, anchor)
        # out of possession: compress toward the ball (compactness)
        to_ball = ball - anchor
        squeeze = 0.25                           # move a quarter of the way
        return anchor + to_ball.horizontal() * squeeze

    def opponent_goal_x(self) -> float:
        return Field.length / 2 if self.attacking_right else -Field.length / 2

    def own_goal_distance(self, ball: Vec3) -> float:
        return abs(ball.x - self.goal_x)

    def unit_compactness(self, positions: "dict[int, Vec3]") -> float:
        """Live width+length squeeze metric of the projected shape (0..1)."""
        from disko.tactics import defensive_compactness
        return defensive_compactness(
            {str(k): v for k, v in positions.items()}, Vec3(0, 0, 0),
            self.goal_x, self.attacking_right)

    def situation_for(self, slot: int, pos: Vec3, opponents_in_10m: int,
                      score_diff: float, clock_minute: float,
                      has_ball: bool) -> Situation:
        """Build the individual Situation from team context + pressure,
        loading score/time so urgency drives decisions (AI-DEC-003).

        distance_to_goal is measured to the OPPONENT's goal line (the goal
        this player attacks) — not their own — so range genuinely makes
        'shoot' attractive near the box and inert at the halfway line."""
        anchor = self.anchors.get(slot, Vec3(0, 0, 0))
        advanced = abs(pos.x - self.opponent_goal_x()) < Field.length * 0.34
        pressure = min(1.0, opponents_in_10m * 0.35)
        time_remaining = max(0.0, 90.0 - clock_minute)
        return Situation(has_ball=has_ball,
                         pressure=pressure,
                         distance_to_goal=abs(pos.x - self.opponent_goal_x()),
                         passing_option_quality=0.6 - pressure * 0.4,
                         score=score_diff,
                         time_remaining_min=time_remaining,
                         advanced_position=advanced,
                         under_immediate_threat=opponents_in_10m >= 1 and has_ball)

    def decide(self, profile: PlayerProfile, slot: int, pos: Vec3,
               opponents_in_10m: int, score_diff: float, clock_minute: float,
               has_ball: bool, engine: DecisionEngine) -> "object":
        """Individual decision fed by team context (not raw world geometry)."""
        return engine.decide(profile, self.situation_for(
            slot, pos, opponents_in_10m, score_diff, clock_minute, has_ball))
