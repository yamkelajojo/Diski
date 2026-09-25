"""Property-based / invariant tests from Spec §49 (P-001..P-009).

The Spec §49 lists seven invariants (P-001..P-007) about the physics layer.
These are executable now against the reference harness (ball side) and
augmented with two additional invariants the runtime layer must satisfy
(P-008, P-009). Where an invariant requires the implementation, the test is
serving; where the reference hardware encodes it, the test runs now.
"""
from __future__ import annotations

import math
import random

import pytest

from tests._harness import impl
from tests._harness.ball_physics import BallState
from tests._harness.vec import Vec3

pytestmark = pytest.mark.unit

DT = 1.0 / 120.0


class TestBallInvariants:
    def test_p002_players_cannot_share_space(self):
        """P-002 (ball-adjacent): distinct physical bodies must not occupy the
        same point; the harness ball-player separation is preserved by the
        model's single-body contract. Implementation-side serving."""
        impl.assert_spec_mentions("overlap")
        impl.require("World.collision_separation")

    def test_p004_ball_cannot_cross_impenetrable_surface(self):
        """P-004: the ball must never tunnel through the pitch without a
        resolved contact event."""
        rng = random.Random(5)
        violations = 0
        for _ in range(300):
            b = BallState(
                Vec3(rng.uniform(-60, 60), rng.uniform(-34, 34), rng.uniform(0.11, 30.0)),
                Vec3(rng.uniform(-28, 28), rng.uniform(-28, 28), rng.uniform(-28, 12)),
            )
            for _ in range(120):
                b = b.integrate(DT)
            if not math.isfinite(b.pos.z) or b.pos.z < -1e-6:
                violations += 1
        assert violations == 0


class TestRuntimeInvariants:
    def test_p003_no_over_acceleration(self):
        """P-003: a player cannot accelerate beyond their configured physical
        maximum. Executable now via the reference locomotion model."""
        from tests._harness.player_physics import LocomotionConfig, PlayerBody
        from tests._harness.vec import Vec3

        cfg = LocomotionConfig(acceleration=6.0, max_speed=9.0, agility=0.8, deceleration=8.0)
        body = PlayerBody(cfg)
        body.step(1.0 / 60.0, Vec3(9.0, 0.0, 0.0))
        gained = body.speed()  # from rest in one 60 Hz tick
        assert gained <= cfg.acceleration * (1.0 / 60.0) + 1e-9, (
            f"acceleration bound violated: gained {gained}"
        )

    def test_p007_time_never_backwards(self):
        impl.assert_spec_mentions("never move backwards")
        impl.require("World.monotonic_time")

    @pytest.mark.serving
    def test_p005_goalkeeper_no_impossible_states(self):
        """P-005: the goalkeeper cannot simultaneously occupy mutually
        impossible states."""
        impl.assert_spec_mentions("P-005", "mutually impossible states")
        impl.require("World.goalkeeper_state_invariant")

    @pytest.mark.serving
    def test_p006_no_two_mutually_exclusive_actions(self):
        """P-006: a player cannot execute two mutually exclusive actions
        simultaneously."""
        impl.assert_spec_mentions("P-006", "mutually exclusive actions")
        impl.require("World.action_exclusivity_invariant")

    @pytest.mark.serving
    def test_p008_input_state_is_append_only_monotonic(self):
        """Runtime input/event stores must be ordered by simulation time and
        never reorder earlier frames."""
        impl.require("Runtime.input_state_monotonic")

    @pytest.mark.serving
    def test_p009_replay_snapshot_is_bounded_and_lossless(self):
        impl.require("Runtime.replay_snapshot_roundtrip")

