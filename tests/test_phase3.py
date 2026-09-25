"""Phase 3 (individual AI) implementation tests — perception, decision,
personality, off-ball movement, defensive intelligence.

Exit condition (Spec §62 Phase 3): AI players can meaningfully play football
without hardcoded choreography.
"""
from __future__ import annotations

import pytest

from disko.decision import DecisionEngine, Situation
from disko.defending import (
    double_chase_request,
    defensive_line_step,
    should_contain,
    threat_angle,
)
from disko.offball import (
    checking_run,
    create_depth,
    create_width,
    drag_clear_of_ball,
    run_behind,
    support_position,
)
from disko.perception import (
    distance_band,
    in_field_of_view,
    information_latency,
    occludes,
    reaction_latency,
)
from disko.player import PlayerProfile
from disko.vec3 import Vec3

pytestmark = pytest.mark.ai


# ---------------------------------------------------------------------------
# Perception
# ---------------------------------------------------------------------------
class TestPerceptionPhase3:
    def test_fov_includes_front_excludes_back(self):
        o, f = Vec3(0, 0, 0), Vec3(1, 0, 0)
        assert in_field_of_view(o, f, Vec3(5, 0, 0))
        assert not in_field_of_view(o, f, Vec3(-5, 0, 0))

    def test_occlusion_hides_target(self):
        assert occludes(Vec3(0, 0, 0), Vec3(10, 0, 0), Vec3(3, 0, 0))

    def test_occlusion_requires_blocker_closer(self):
        assert not occludes(Vec3(0, 0, 0), Vec3(10, 0, 0), Vec3(20, 0, 0))

    def test_reaction_latency_grows_with_distance(self):
        assert reaction_latency(2, True, False) < reaction_latency(30, True, False)

    def test_reaction_latency_penalties(self):
        base = reaction_latency(2, True, False)
        occ = reaction_latency(2, True, True)
        perf = reaction_latency(2, False, False)
        assert occ > base and perf > base

    def test_info_latency_positive(self):
        assert information_latency() > 0.0

    def test_distance_bands(self):
        assert distance_band(2) == "immediate"
        assert distance_band(10) == "near"
        assert distance_band(20) == "mid"
        assert distance_band(100) == "far"


# ---------------------------------------------------------------------------
# Decision engine
# ---------------------------------------------------------------------------
class TestDecisionPhase3:
    def test_outcome_exposes_reason_and_candidates(self):
        engine = DecisionEngine()
        d = engine.decide(PlayerProfile(has_ball_unused=0), Situation(has_ball=True))
        assert d.chosen in engine.ACTIONS
        assert d.candidates
        assert "chose" in d.reason()

    def test_creative_midfielder_prefers_risky_cardinality(self):
        engine = DecisionEngine()
        creative = PlayerProfile(vision=95, passing_risk=95, creativity=95, dribbling=80)
        conservative = PlayerProfile(vision=50, passing_risk=10, creativity=15, dribbling=20)
        a = engine.decide(creative, Situation(has_ball=True, passing_option_quality=0.8))
        b = engine.decide(conservative, Situation(has_ball=True, passing_option_quality=0.8))
        assert a.chosen != b.chosen, "distinct personalities must diverge (PLAYER-ID-001)"

    def test_defensive_actions_only_without_ball(self):
        engine = DecisionEngine()
        profile = PlayerProfile(tackling=90, defensive_aggression=80)
        on_ball = engine.decide(profile, Situation(has_ball=True))
        off_ball = engine.decide(profile, Situation(has_ball=False))
        on_actions = {c.action for c in on_ball.candidates}
        # "tackle"/"press"/"contain" are only candidates without the ball
        assert "tackle" not in on_actions
        off_actions = {c.action for c in off_ball.candidates}
        assert "tackle" in off_actions

    def test_lead_receiver_is_ahead_of_moving_target(self):
        engine = DecisionEngine()
        origin = Vec3(0, 0, 0)
        lead = engine.lead_receiver(Vec3(10, 0, 0), Vec3(5, 0, 0), 10.0, origin)
        assert lead.x > 10.0

    def test_pressure_changes_utility(self):
        engine = DecisionEngine()
        profile = PlayerProfile()
        assert engine.pressure_sensitivity(profile, 0.0, 1.0)

    def test_context_risk_from_context_only(self):
        engine = DecisionEngine()
        # A balanced creator: outright shooting is situational, so the shift
        # must come from context + risk_tolerance alone.
        profile = PlayerProfile(creativity=90, risk_tolerance=70, vision=80,
                                shooting_tendency=50, finishing=65)
        losing = Situation(has_ball=True, distance_to_goal=26.0, score=-1, time_remaining_min=4.0)
        winning = Situation(has_ball=True, distance_to_goal=26.0, score=1, time_remaining_min=80.0)
        assert engine.context_risk(profile, losing, winning), (
            "losing late must shift the decision via context alone"
        )


# ---------------------------------------------------------------------------
# Off-ball movement
# ---------------------------------------------------------------------------
class TestOffBallPhase3:
    def test_drag_clear_creates_space(self):
        ball, player = Vec3(0, 0, 0), Vec3(4, 0, 0)
        target = drag_clear_of_ball(player, ball, 10.0)
        assert (target - ball).horizontal().length() > 4.0, "must move AWAY to create space"

    def test_checking_run_moves_toward_ball(self):
        ball, player = Vec3(0, 0, 0), Vec3(15, 0, 0)
        target = checking_run(player, ball)
        assert (target - ball).horizontal().length() < 15.0

    def test_run_behind_goes_beyond_defender(self):
        defender, goal = Vec3(20, 0, 0), Vec3(52.5, 0, 0)
        target = run_behind(defender, goal)
        assert target.x > defender.x, "run behind must track beyond the line"

    def test_width_and_depth_are_orthogonal(self):
        ball, player, goal = Vec3(0, 0, 0), Vec3(10, 2, 0), Vec3(52.5, 0, 0)
        wide = create_width(player, ball, sign=1.0)
        deep = create_depth(player, goal)
        assert wide.y != player.y, "width changes the lateral channel"
        assert deep.x != player.x or deep.y != player.y, "depth changes the line"

    def test_support_position_keeps_distance(self):
        ball, mate = Vec3(0, 0, 0), Vec3(3, 0, 0)
        spot = support_position(ball, mate, 8.0)
        assert spot.distance(mate) == pytest.approx(8.0)


# ---------------------------------------------------------------------------
# Defensive intelligence
# ---------------------------------------------------------------------------
class TestDefendingPhase3:
    def test_isolated_defender_contains(self):
        assert should_contain(Vec3(2, 0, 0), Vec3(3, 0, 0), cover=False, aggression=0.2)

    def test_covered_defender_can_engage(self):
        assert not should_contain(Vec3(2, 0, 0), Vec3(3, 0, 0), cover=True, aggression=0.2)

    def test_double_chase_only_when_outnumbered(self):
        ball = Vec3(0, 0, 0)
        assignments = {"a": Vec3(0.5, 0, 0), "b": Vec3(1.0, 0, 0)}
        assert double_chase_request(assignments, ball, ratio=1.5)
        assignments2 = {"a": Vec3(0.5, 0, 0), "b": Vec3(25.0, 0, 0)}
        assert not double_chase_request(assignments2, ball, ratio=1.5)

    def test_line_steps_on_threat_within_discipline(self):
        assert defensive_line_step(0.0, True, discipline=80.0) > 0.0
        assert defensive_line_step(0.0, False, discipline=80.0) == 0.0
        assert defensive_line_step(0.0, True, discipline=100.0) <= 3.0

    def test_threat_angle_geometry(self):
        defender, attacker, goal = Vec3(0, 5, 0), Vec3(0, 0, 0), Vec3(0, -52.5, 0)
        angle = threat_angle(defender, attacker, goal)
        assert 0.0 <= angle <= 180.0
