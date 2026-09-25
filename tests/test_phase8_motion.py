"""Phase 8 — field/pace balance & motion realism (the user directive: no
'field too big so I must always dash' nor 'field too small'; realistic sizing
and motion across the field).

Test-first contract for disko/motion.py, grounded in the researched numbers:

  * field = FIFA 105 x 68 m (our Field constants ALREADY match — these tests
    lock it).
  * elite top speed 8.3-10.3 m/s (30-37 km/h); ~33 sprints/match; a sprint
    lasts 2-4 s; 150-300 m per match at full sprint (1-3% of match time).
  * the FEEL metric: a half-pitch (52.5 m) sprint at match pace takes ~5-9 s
    (never ~1 s = too small, never ~25 s = too big); full length ~10-18 s;
    crossing the width ~6-11 s.
  * per-position distance bands (CIES): GK 2-5 km, CB 7-9.2, FB/winger
    9-11, CM 9-12 (avg 10.6), ST 8-10 km.
"""
from __future__ import annotations

import pytest

from disko.constants import Field
from disko.motion import (
    POSITION_DISTANCE_BANDS,
    Position,
    acceleration_time_to,
    distance_budget,
    full_length_time,
    half_pitch_time,
    sprint_distance,
    sprint_duration_seconds,
    sprint_time_to,
    width_time,
)

pytestmark = pytest.mark.player


# ---------------------------------------------------------------------------
# The core "does the field feel right?" contract
# ---------------------------------------------------------------------------
class TestFieldPaceBalance:
    def test_field_is_fifa_standard(self):
        """105 x 68 m — the FIFA recommendation; neither too big nor too
        small for a player sprinting at ~8.5 m/s."""
        assert Field.length == 105.0
        assert Field.width == 68.0

    def test_half_pitch_sprint_is_coherent(self):
        """The classic counter/transition burst: half the pitch must take a
        human 5-9 s at match pace. This is THE metric that prevents the
        'field feels too big / too small' failure."""
        for speed in (8.0, 8.7, 9.5):
            t = half_pitch_time(top_speed=speed)
            assert 5.0 <= t <= 9.0, f"half-pitch sprint {t:.2f}s is unphysical"

    def test_full_length_sprint_is_coherent(self):
        for speed in (8.0, 8.7, 9.5):
            t = full_length_time(top_speed=speed)
            assert 10.0 <= t <= 18.0, f"full-length sprint {t:.2f}s is unphysical"

    def test_width_cross_is_coherent(self):
        for speed in (8.0, 8.7, 9.5):
            t = width_time(top_speed=speed)
            assert 6.0 <= t <= 11.0

    def test_width_is_proportionally_smaller_than_length(self):
        """The pitch is a rectangle; crucially the WIDTH (68 m) is LONGER than
        half the length (52.5 m) — so a cross-field sprint takes a shade
        longer than a half-pitch one, and both are far under the full length.
        This ordering is what makes the shape feel like football."""
        assert width_time(8.7) > half_pitch_time(8.7)
        assert half_pitch_time(8.7) < full_length_time(8.7)
        assert width_time(8.7) < full_length_time(8.7)


# ---------------------------------------------------------------------------
# Sprint physics (2-phase accel-then-cruise)
# ---------------------------------------------------------------------------
class TestSprintPhysics:
    def test_acceleration_time_to_top_speed_is_human(self):
        """A footballer reaches top speed in ~1-3 s, not 0.1 s (teleport) nor
        20 s (sluggish)."""
        for speed in (8.0, 8.7, 10.0):
            t = acceleration_time_to(speed, accel=7.0)
            assert 1.0 <= t <= 3.5

    def test_sprint_time_to_respects_distance(self):
        assert sprint_time_to(10.0, 8.7, 7.0) < sprint_time_to(40.0, 8.7, 7.0)

    def test_sprint_duration_is_in_the_researched_window(self):
        """2-4 s per sprint (research: 'each lasting just 2 to 4 seconds')."""
        lo, hi = sprint_duration_seconds(top_speed=8.7)
        assert 2.0 <= lo <= hi <= 4.5

    def test_sprint_distance_across_a_match_is_bounded(self):
        """150-300 m per match at full sprint (research)."""
        total = sprint_distance(top_speed=8.7, sprints_per_match=33)
        assert 150.0 <= total <= 400.0


# ---------------------------------------------------------------------------
# Per-position distance budgets (CIES / JobsInFootball bands)
# ---------------------------------------------------------------------------
class TestPositionDistance:
    def test_bands_encompass_the_researched_means(self):
        assert POSITION_DISTANCE_BANDS[Position.GK][0] <= 5.0 <= POSITION_DISTANCE_BANDS[Position.GK][1]
        assert POSITION_DISTANCE_BANDS[Position.CB][0] <= 9.2 <= POSITION_DISTANCE_BANDS[Position.CB][1]
        assert POSITION_DISTANCE_BANDS[Position.CM][0] <= 10.6 <= POSITION_DISTANCE_BANDS[Position.CM][1]

    def test_ordering_by_workrate(self):
        """Midfielders run most, keepers least (the researched hierarchy)."""
        means = {k: sum(v) / 2 for k, v in POSITION_DISTANCE_BANDS.items()}
        assert means[Position.GK] < means[Position.CB]
        assert means[Position.ST] < means[Position.CM]
        assert means[Position.CB] < means[Position.FB]

    def test_distance_budget_is_position_scaled(self):
        """A midfielder's budget comfortably exceeds a keeper's."""
        assert distance_budget(Position.CM, minutes=90.0) > 2.0 * distance_budget(Position.GK, minutes=90.0)

    def test_distance_budget_scales_with_minutes(self):
        assert distance_budget(Position.CM, 90.0) > distance_budget(Position.CM, 45.0)
        assert distance_budget(Position.CM, 30.0) < distance_budget(Position.CM, 90.0)


class TestMotionDeterminism:
    def test_all_time_functions_are_pure(self):
        a = half_pitch_time(8.7)
        b = half_pitch_time(8.7)
        assert a == b
        assert sprint_time_to(20.0, 8.7, 7.0) == sprint_time_to(20.0, 8.7, 7.0)
