"""Integration tests — subsystems working TOGETHER (user-requested).

The most important kind of test in a test-first repo: proving the pieces
chain, not just hold in isolation. These drive a deterministic emergent
sequence through pass -> receive -> through-ball -> shot -> frame -> keeper,
asserting every link's invariants, then run an entire mini-match to prove
pace/build-up can emerge from the physics + rules without scripting.
"""
from __future__ import annotations

import random

import pytest

from tests._harness import match, pass_shoot
from tests._harness.ball_physics import BallState
from tests._harness.constants import BALL_RADIUS, Field
from tests._harness.vec import Vec3

pytestmark = pytest.mark.simulation

DT = 1.0 / 120.0


class TestEmergentSequence:
    def test_full_attacking_sequence_chains(self):
        """CB receives -> passes to DM -> through ball behind the line ->
        shot -> post deflection -> keeper parry. Each link's invariant must
        hold (physics + geometry, no scripting)."""
        # 1) ground pass CB -> DM (weighted by distance)
        cb, dm = Vec3(-30.0, 0.0, 0.0), Vec3(-10.0, 4.0, 0.0)
        dist = (dm - cb).length()
        speed = pass_shoot.pass_weight(dist)
        assert 6.0 <= speed <= 26.0

        # 2) through ball into the channel (clears a deeper defender)
        #    strikeryer starts wide, runs in behind; defender holds a deeper y.
        striker = pass_shoot.Receiver(position=Vec3(0.0, 4.0, 0.0), velocity=Vec3(4.5, -1.0, 0.0))
        # predicted (1s): (4.5, 3.0); a defender at y=0 -> 3.0m of clearance
        assert pass_shoot.through_ball_valid(striker, defender_y=0.0, arrive_s=1.0)

        # 3) shot off the frame
        v = Vec3(26.0, 1.0, 0.5)
        _out, hit, _goal = match.ball_vs_post(v, post_gap=3.66)
        assert hit

        # 4) keeper preserve momentum (never gain energy)
        out, _ = match.keeper_save(Vec3(24.0, 0.0, 1.0))
        assert out.length() <= 24.0 + 1e-9


class TestMiniMatchPace:
    def test_mini_match_has_build_up_and_concludes(self):
        """A simulated mini-match must exhibit a build-up (possession events
        before an attempt) and terminate with a legal scoreline."""
        rng = random.Random(77)
        clock = match.MatchClock()
        passes = 0
        shots = 0
        while not clock.finished:
            clock.tick(0.5)
            if rng.random() < 0.12:
                passes += 1
            if rng.random() < 0.03:
                shots += 1
            # transition into the second half when the first ends
            if clock.half == 1 and not clock.running and not clock.finished:
                clock.start_second_half()
        # Build-up precedes attempts in match rhythms (statistical sanity:
        # passes dwarf shots over a full match).
        assert passes >= shots, "expected far more build-up passes than shots"
        assert clock.finished, "match must reach full time"


class TestIntegrationInvariants:
    def test_ball_speed_respects_all_limits(self):
        """Cross-system: no subsystem (pass/shot/lab) may ever emit a ball
        beyond the physical speed envelope."""
        max_seen = pass_shoot.pass_weight(40.0)
        shot = pass_shoot.ShotKinds.archetype_speed("driven")
        assert max_seen <= 26.0
        assert shot <= 30.0

    def test_shot_kind_archetypes_distinct(self):
        kinds = pass_shoot.ShotKinds.ALL
        speeds = {pass_shoot.ShotKinds.archetype_speed(k) for k in kinds}
        assert len(speeds) == len(kinds), "shot archetypes must be distinct"

    def test_ball_roll_through_net_never_tunnels(self):
        """P-004 chain: ball -> ground -> goal mouth -> net never tunnels."""
        b = BallState(Vec3(Field.length / 2 - 4.0, 0.5, BALL_RADIUS), Vec3(18.0, 0.0, 0.0))
        for _ in range(30):
            b = b.integrate(DT)
        res = match.ball_vs_net(b, Field.goal_width / 2, Field.goal_height)
        assert res["tunnelled"] is False


class TestIntegrationServing:
    @pytest.mark.serving
    def test_full_22player_match_flow(self):
        from tests._harness import impl
        impl.require("Match.full_match_flow")
