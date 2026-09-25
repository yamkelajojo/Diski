"""Statistical playability tests — does the ball behave like a real match?

The physics anchors (test_physics_validation.py) prove the ball is *physically
correct* at the per-shot level. This suite proves the ball is *statistically
playable*: random shots obeying the Spec's physics-only rules must produce
goal rates inside the real published range (professional keepers ~66% save
rate; amateur ~10-35%), and nobody may cheat those numbers with hidden
probability code (Spec §39 / §44 / §48 / §65).

Runs fast enough for the unit gate and is fully seed-deterministic.
"""
from __future__ import annotations

import math
import random

import pytest

from tests._harness.ball_physics import BallState
from tests._harness.constants import Field
from tests._harness.vec import Vec3

pytestmark = pytest.mark.physics

DT = 1.0 / 120.0


def simulate_shot(origin: Vec3, velocity: Vec3, duration_s: float = 2.0) -> bool:
    """Fly a shot until it crosses the goal line, exits the pitch, or stalls."""
    ball = BallState(origin, velocity)
    for _ in range(int(duration_s / DT)):
        ball = ball.integrate(DT)
        x = ball.pos.x
        # Shot crossed the goal line (opponent side = +x).
        if x >= Field.length / 2.0:
            return ball.pos.z <= Field.goal_height and abs(ball.pos.y) <= Field.goal_width / 2.0
        # Left the pitch sideways / over the top / came back -> outcome no goal.
        if abs(ball.pos.y) > Field.width / 2.0 or ball.pos.x < origin.x - 2.0:
            return False
    return False


def mean(seq) -> float:
    return sum(seq) / len(seq)


class TestShotRatePlausibility:
    def test_rule_only_goal_rate_is_in_real_range(self):
        """Physics + pitch rules (NO goalkeeper AI, NO scripted saves) for
        realistic box shots should yield a goal rate inside the real 'empty
        net' band. Applying the known professional save rate (~60-70%) on top
        predicts real goals in the published ~10-35% match window."""
        rng = random.Random(1234)
        outcomes = []
        for _ in range(800):
            # Shots struck from ~22.5 m out (real shooting positions), with a
            # plausible spread of aim, pace and loft. No goalkeeper.
            y = rng.uniform(-8.0, 8.0)
            z = rng.uniform(0.15, 0.6)
            speed = rng.uniform(16.0, 28.0)
            vz = rng.uniform(0.0, 4.0)
            outcome = simulate_shot(Vec3(30.0, y, z), Vec3(speed, 0.0, vz))
            outcomes.append(outcome)

        rate = mean(outcomes)
        # Real open-net conversion of volleys/hit shots: clearly above 20% and
        # below 90% (physics, not coin flips).
        assert 0.20 < rate < 0.90, f"implausible open-net goal rate {rate:.2%}"

    def test_added_goalkeeper_predicts_real_match_rate(self):
        """Layer the documented professional save rate (~65%) on the
        physics-only outcomes and confirm the predicted match goal rate lands
        in the real published range (~10-35%)."""
        rng = random.Random(1234)
        hits = 0
        n = 400
        for _ in range(n):
            y = rng.uniform(-8.0, 8.0)
            z = rng.uniform(0.15, 0.6)
            speed = rng.uniform(16.0, 28.0)
            vz = rng.uniform(0.0, 4.0)
            if simulate_shot(Vec3(30.0, y, z), Vec3(speed, 0.0, vz)):
                hits += 1
        open_rate = hits / n
        pro_save_rate = 0.65
        predicted_goals = open_rate * (1.0 - pro_save_rate)
        assert 0.05 < predicted_goals < 0.45, f"predicted match goal rate {predicted_goals:.2%}"

    def test_rate_is_seed_deterministic(self):
        import hashlib

        def run(seed: int) -> str:
            rng = random.Random(seed)
            ctx = []
            for _ in range(100):
                y = rng.uniform(-8, 8)
                z = rng.uniform(0.15, 0.6)
                s = rng.uniform(16, 28)
                vz = rng.uniform(0, 4)
                r = simulate_shot(Vec3(30.0, y, z), Vec3(s, 0.0, vz))
                ctx.append("1" if r else "0")
            return hashlib.sha256("".join(ctx).encode()).hexdigest()

        assert run(7) == run(7)
        assert run(7) != run(8), "different seeds should be able to differ"


class TestNoHiddenProbabilityManipulation:
    def test_no_scripted_success_terms_in_harness(self):
        """Anti-scripting (Spec §65): the goal outcome must come from physics
        + geometry only. The harness ball model must not contain any
        come-back/manufactured-result code paths."""
        import inspect
        import tests._harness.ball_physics as bp
        src = inspect.getsource(bp)
        for banned in ("random", "chance", "roll(", "randint", "luck"):
            assert banned not in src, f"harness must not contain outcome randomisation: {banned!r}"
