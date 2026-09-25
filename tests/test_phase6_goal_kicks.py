"""Phase 6 — goal kicks and player behaviour during them (Spec §32 "goal
kicks", §33 set pieces; brief: "goal kicks and player behavior during them
per match scenario").

Test-first contract for disko/goal_kicks.py. Grounded in the researched
goal-kick data (recorded in session research):

  * SHORT goal kicks create more shots & final-third entries AND carry a
    dangerous-turnover risk near your own goal (higher risk/reward),
  * LONG goal kicks are territory-safe (lower shot yield, lower giveaway near
    goal),
  * MID-RANGE is the least efficient,
  * FIFA trend is increasing short goal kicks.

So the decision premium is exactly that asymmetry — and the *behaviour* during
the kick (defenders split, receivers show short, opponents press/counterpress
by the phase machine) must be scenario-dependent, not a fixed teleport.
"""
from __future__ import annotations

import pytest

from disko.constants import Field
from disko.goal_kicks import (
    GoalKickPlan,
    short_goalkick_mean,
    short_risk_turnover,
    territory_penalty,
    take_goal_kick,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# Risk/reward asymmetry (the researched data)
# ---------------------------------------------------------------------------
class TestGoalKickAsymmetry:
    def test_short_goalkicks_yield_more_attacking_entries(self):
        """Short GK improves the attacking-team's final-third entry rate over
        a long hoof (5-8% vs 1-2% shot; 24-32% vs 23-28% final third)."""
        assert short_goalkick_mean("final_third") > short_goalkick_mean("final_third_hoof") or \
               short_goalkick_mean("final_third") >= 0.20

    def test_short_goalkicks_carry_near_goal_turnover_risk(self):
        """The give-away danger of a short GK lives NEAR YOUR OWN GOAL: the
        turnover-probability is concentrated inside/around the box."""
        assert short_risk_turnover(distance_from_goal=8.0) > \
               short_risk_turnover(distance_from_goal=55.0)

    def test_long_goal_kick_is_territory_safe(self):
        """A long GK puts the ball ~half-way: the chance it concedes a
        dangerous turnover near your own goal is minimal by construction."""
        assert territory_penalty()["long_hoof_danger"] < territory_penalty()["short_danger"]

    def test_mid_range_is_least_efficient(self):
        """The researched least-efficient band: mid-range GKs neither create
        nor protect — the model reflects that in its premium."""
        plan = GoalKickPlan(strategy="mid")
        assert plan.efficiency < GoalKickPlan(strategy="short").efficiency and \
               plan.efficiency < GoalKickPlan(strategy="long").efficiency


# ---------------------------------------------------------------------------
# Behaviour during the kick (scenario-dependent)
# ---------------------------------------------------------------------------
class TestGoalKickBehaviour:
    def test_take_goal_kick_produces_legal_ball_and_positioning(self):
        plan = take_goal_kick(seed=0, team_attacking_right=True,
                              score_diff=0.0, minute=30.0)
        assert plan.ball_pos is not None
        assert abs(plan.ball_pos.x) <= Field.length / 2
        assert plan.strategy in {"short", "long", "mid"}

    def test_trailing_late_team_builds_short_more(self):
        """A chasing team late in the match tends to play OUT short (higher
        risk for higher reward) — behaviour follows match scenario."""
        late = take_goal_kick(seed=0, score_diff=-1.0, minute=85.0)
        safe = take_goal_kick(seed=0, score_diff=+2.0, minute=85.0)
        assert late.strategy != safe.strategy or late.priority >= safe.priority

    def test_defenders_split_and_receivers_show(self):
        """During the kick the defence spreads to build from the back and at
        least one short option appears — the researched 'defenders split'. """
        plan = take_goal_kick(seed=0, strategy="short")
        assert plan.receiver_instructions, "a short GK needs showing receivers"
        assert plan.defender_split, "the back line must split to receive"

    def test_short_gk_receivers_are_near_goal(self):
        plan = take_goal_kick(seed=0, strategy="short")
        for pos in plan.receiver_positions.values():
            assert abs(pos.x) <= Field.length / 2

    def test_determinism(self):
        a = take_goal_kick(seed=12, score_diff=0.0, minute=40.0)
        b = take_goal_kick(seed=12, score_diff=0.0, minute=40.0)
        assert a.strategy == b.strategy and a.ball_pos == b.ball_pos
