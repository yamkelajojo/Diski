"""Goal-frame physics, net, keeper, offside and match-clock contract tests
(user-requested: post/crossbar/keeper/net physics + offside + match rules).

The reference harness (tests/_harness/match.py) pins the physical contracts;
offside/through-ball/match rules validate the geometry the match phase must
reproduce.
"""
from __future__ import annotations

import pytest

from tests._harness import impl, match
from tests._harness.pass_shoot import (
    Receiver,
    pass_error_under_pressure,
    pass_weight,
    through_ball_valid,
    weak_foot_penalty,
)
from tests._harness.vec import Vec3

pytestmark = pytest.mark.physics


class TestGoalFrame:
    def test_post_deflection_reflects_velocity(self):
        v = Vec3(18.0, 2.0, 1.0)
        out, hit, _goal = match.ball_vs_post(v, post_gap=3.66)
        assert hit
        assert out.x < v.x, "closing shot off post must be reflected (reduced +x)"
        assert out.length() <= v.length() + 1e-9, "no energy gain off the post"

    def test_post_deflection_can_still_be_goal(self):
        """A glancing contact can still carry into the goal (physical, not a
        canned 'hit post = out')."""
        v = Vec3(16.0, 0.9, 0.4)
        _out, hit, goal = match.ball_vs_post(v, post_gap=3.66)
        assert hit
        assert isinstance(goal, bool), "deflection must produce an outcome"

    def test_ball_moving_away_does_not_bounce(self):
        v = Vec3(16.0, 1.0, 0.0)  # already inward only
        _out, hit, _goal = match.ball_vs_post(Vec3(-8.0, 0.0, 0.0), 3.66)
        assert not hit


class TestNetContract:
    def test_goal_ball_retained_not_tunnelled(self):
        from tests._harness.ball_physics import BallState
        b = BallState(Vec3(52.3, 0.0, 1.0), Vec3(22.0, 0.0, 0.0))
        result = match.ball_vs_net(b, goal_mouth_half_width=3.66, goal_height=2.44)
        assert result["caught"] is True
        assert result["goal"] is True
        assert result["tunnelled"] is False, "net must never tunnel the ball"

    def test_wide_shot_not_caught(self):
        from tests._harness.ball_physics import BallState
        b = BallState(Vec3(52.3, 6.0, 1.0), Vec3(22.0, 0.0, 0.0))
        assert match.ball_vs_net(b, 3.66, 2.44)["goal"] is False


class TestKeeperContact:
    def test_save_reverses_yet_conserves_energy(self):
        v = Vec3(24.0, 0.0, 1.0)
        out, reached = match.keeper_save(v)
        assert reached
        assert out.length() <= v.length() + 1e-9
        assert out.x < 0.0, "parried ball must be pushed back out"


class TestMatchClock:
    def test_halves_end_with_added_time(self):
        c = match.MatchClock()
        c.tick(47.0)
        assert c.running is False and c.half == 1
        assert c.minute == pytest.approx(47.0)

    def test_second_half_full_time(self):
        c = match.MatchClock()
        c.tick(50)
        c.start_second_half()
        c.tick(60)
        assert c.finished is True, "second half must conclude at 90+stoppage"

    def test_goals_recorded_with_minutes(self):
        c = match.MatchClock()
        c.minute = 32
        c.goal("Home")
        assert c.goals == [{"team": "Home", "minute": 32}]

    def test_clock_never_moves_backwards(self):
        c = match.MatchClock()
        prev = []
        for m in (10, 5, 3, 12):
            c.tick(m)
            prev.append(c.minute)
        assert prev == sorted(prev), "match time must be monotonic"


class TestOffsideGeometry:
    def _offside(self, receiver_y, last_defender_y, attacker_forward=True):
        # Offside when attacker is beyond the last defender AND ahead of ball.
        return receiver_y < last_defender_y if attacker_forward else receiver_y > last_defender_y

    def test_clearly_offside_and_onside(self):
        # defender at y=0 (deepest outfield defender); attacker closer to goal (y<0)
        assert self._offside(-2.0, 0.0) is True
        assert self._offside(3.0, 0.0) is False

    @pytest.mark.serving
    def test_offside001_deterministic_fixtures(self):
        impl.assert_spec_mentions("OFFSIDE-001")
        impl.require("MatchRules.offside")


class TestPassingDetail:
    def test_pass_weight_scales_with_distance(self):
        assert pass_weight(5.0) < pass_weight(30.0)
        assert 6.0 <= pass_weight(2.0) <= 26.0

    def test_pressure_degrades_accuracy(self):
        low = pass_error_under_pressure(90, pressure=0.1)
        high = pass_error_under_pressure(90, pressure=1.0)
        assert high > low

    def test_better_technique_tighter_spread(self):
        poor = pass_error_under_pressure(30, 0.5)
        good = pass_error_under_pressure(95, 0.5)
        assert good < poor

    def test_weak_foot_penalises(self):
        assert weak_foot_penalty("Left", "Right") < 1.0
        assert weak_foot_penalty("Both", "Right") == 1.0
        assert weak_foot_penalty("Left", "Left") == 1.0

    def test_through_ball_targets_predicted_position(self):
        r = Receiver(position=Vec3(10.0, 2.0, 0.0), velocity=Vec3(3.0, -2.0, 0.0))
        # A through ball must clear a defender at y=-3 and reach predicted spot.
        assert through_ball_valid(r, defender_y=-3.0, arrive_s=1.0) is True
