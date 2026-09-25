"""Phase 6 — interception, trap/first-touch, one-touch passing, passing
divergence (Spec §17/§18/§21, PASS-001/002/003, CONTROL-001; brief:
"interceptions, mistaken turnovers, mistaken interceptions, trap velocity,
one-touch passing velocity/divergence, shooting power/precision").

Test-first contract for disko/passing_receiving.py:

  * INTERCEPTION is a judgement-by-glance: a defender reading the lane may
    *attempt* a cut and may get it right or wrong (a "mistaken interception"
    is a physical misread, not a coin flip).
  * TRAPPING follows CONTROL-001 (incoming speed / first_touch / pressure)
    and produces a real trap velocity — a heavy touch genuinely separates
    player from ball.
  * ONE-TOUCH passing re-launches the ball at a speed/angle whose
    divergence grows with pressure and weak-foot use (PASS-002/003).
  * SHOOTING precision/power from ball_striking & finishing, degraded by
    pressure — no pre-scripted "miss".
"""
from __future__ import annotations

import pytest

from disko.passing_receiving import (
    interception_chance,
    pass_divergence,
    one_touch_pass_speed,
    shoot_precision,
    trap_velocity,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# Interceptions (right and wrong reads)
# ---------------------------------------------------------------------------
class TestInterceptions:
    def test_interception_read_improves_with_anticipation(self):
        good = interception_chance(anticipation=90, lane_length=12.0, agility=80)
        poor = interception_chance(anticipation=30, lane_length=30.0, agility=40)
        assert good > poor

    def test_longer_lane_is_harder_to_intercept(self):
        short = interception_chance(70, lane_length=8.0, agility=70)
        long_ = interception_chance(70, lane_length=28.0, agility=70)
        assert short > long_

    def test_interception_is_a_pure_probability(self):
        """chance must be a probability in [0,1] — the *mistake* is that a
        near-coin-flip read can be attempted and lost, not an error code."""
        for _ in range(50):
            p = interception_chance(65, 18.0, 60)
            assert 0.0 <= p <= 1.0

    def test_mistaken_interception_is_attempt_then_miss(self):
        """A defender who commits to a cut and arrives a step late has done a
        'mistaken interception' — the model exposes an *attempt*, and the
        physical margin decides won/lost; no `IsMistake` boolean."""
        for _ in range(100):
            # a weak read against a fast-moving differ-ent play
            p = interception_chance(25, lane_length=26.0, agility=25)
            assert p < 0.5, "a bad read should more often than not fail to intercept"

    def test_determinism(self):
        assert interception_chance(70, 15.0, 70) == interception_chance(70, 15.0, 70)


# ---------------------------------------------------------------------------
# Trap / first touch velocity (CONTROL-001)
# ---------------------------------------------------------------------------
class TestTrapVelocity:
    def test_trap_velocity_scales_with_incoming_speed(self):
        hard = trap_velocity(incoming_speed=24.0, first_touch=80, pressure=0.0)
        soft = trap_velocity(incoming_speed=12.0, first_touch=80, pressure=0.0)
        assert hard.speed > soft.speed, "a harder pass leaves a hotter touch"

    def test_better_first_touch_kills_more_pace(self):
        good = trap_velocity(incoming_speed=20.0, first_touch=95, pressure=0.0)
        bad = trap_velocity(incoming_speed=20.0, first_touch=35, pressure=0.0)
        assert good.speed < bad.speed, "elite first touch deadens the ball"

    def test_pressure_worsens_the_touch(self):
        rushed = trap_velocity(incoming_speed=20.0, first_touch=90, pressure=0.9)
        calm = trap_velocity(incoming_speed=20.0, first_touch=90, pressure=0.0)
        assert rushed.divergence_deg >= calm.divergence_deg

    def test_heavy_touch_creates_real_separation(self):
        """A heavy touch must genuinely separate ball from player (the brief's
        'trap velocity') -- reported as distance, not a faked turnover."""
        heavy = trap_velocity(incoming_speed=26.0, first_touch=20, pressure=0.6)
        assert heavy.separation_m > 1.0, "a heavy touch spits the ball out"


# ---------------------------------------------------------------------------
# One-touch passing velocity / divergence (PASS-001/002/003)
# ---------------------------------------------------------------------------
class TestOneTouchPassing:
    def test_one_touch_speed_in_window(self):
        """A one-touch return must land inside a plausible ground-pass window."""
        for _ in range(50):
            v = one_touch_pass_speed(distance=18.0, technique=75, pressure=0.2)
            assert 6.0 <= v <= 26.0

    def test_divergence_grows_with_weak_foot(self):
        strong = pass_divergence(technique=70, pressure=0.2, weak_foot_used=False)
        weak = pass_divergence(technique=70, pressure=0.2, weak_foot_used=True)
        assert weak > strong

    def test_divergence_grows_with_pressure(self):
        calm = pass_divergence(technique=70, pressure=0.0, weak_foot_used=False)
        rushed = pass_divergence(technique=70, pressure=0.9, weak_foot_used=False)
        assert rushed > calm

    def test_divergence_is_bounded_by_elite_technique(self):
        assert pass_divergence(technique=98, pressure=0.0) < 3.0, \
            "an elite one-touch pass is close to laced"


# ---------------------------------------------------------------------------
# Shooting power / precision
# ---------------------------------------------------------------------------
class TestShootingPrecision:
    def test_precision_improves_with_finishing(self):
        marksman = shoot_precision(distance=20.0, finishing=92, ball_striking=85, pressure=0.0)
        donkey = shoot_precision(distance=20.0, finishing=40, ball_striking=40, pressure=0.0)
        assert marksman > donkey

    def test_precision_falls_with_distance_and_pressure(self):
        close = shoot_precision(distance=12.0, finishing=80, ball_striking=80, pressure=0.0)
        far_rushed = shoot_precision(distance=30.0, finishing=80, ball_striking=80, pressure=0.8)
        assert close > far_rushed

    def test_precision_is_probability_bounded(self):
        for _ in range(50):
            p = shoot_precision(18.0, 70, 70, 0.4)
            assert 0.0 <= p <= 1.0
