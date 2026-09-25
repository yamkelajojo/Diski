"""Phase 4d (aerial play) — ball-in-air, volley/header timing, trap-vs-
first-time, aerial duels, crossing.

Grounded (docs/GAME_INTELLIGENCE_RESEARCH.md):
  * penalty-ball flight ~0.3-0.5 s (NeuroTracker 11 m @ 25-35 m/s)
  * volley/header contact must be a *timed* event, not a button
"""
from __future__ import annotations

import pytest

from disko.aerial import (
    Arrival,
    aerial_contest,
    cross_trajectory,
    crossing_accuracy,
    first_time_strike_probability,
    predict_arrival,
    volley_contact_quality,
)
from disko.ball import Ball
from disko.player import PlayerProfile
from disko.vec3 import Vec3

pytestmark = pytest.mark.physics


class TestArrivalPrediction:
    def test_lofted_corner_kind_service_has_an_aerial_arrival(self):
        """A lofted cross is airborne mid-way and arrives with real time."""
        b = Ball(Vec3(0, 0, 0.11), Vec3(14, 0, 12))
        arrival = predict_arrival(b, prediction_distance=30.0)
        assert arrival is not None
        assert arrival.time_to > 0.1
        assert arrival.height >= 0.0

    def test_grounded_ball_arrives_immediately(self):
        b = Ball(Vec3(0, 0, 0.11), Vec3(5, 0, 0))
        arrival = predict_arrival(b, prediction_distance=6.0)
        assert arrival is not None
        assert arrival.height < 1.4


class TestTrapVsFirstTime:
    def test_clean_arrival_first_time_preferred(self):
        profile = PlayerProfile(ball_striking=90, composure=80)
        arrival = Arrival(position=Vec3(11, 0, 0), time_to=0.9, height=0.8,
                          speed=12.0)
        assert first_time_strike_probability(profile, arrival) > 0.5

    def test_late_arrival_forces_a_trap(self):
        """When the ball arrives inside the reaction window, a good player
        traps instead of striking (skill trade-off)."""
        profile = PlayerProfile(ball_striking=95, composure=90)
        late = Arrival(position=Vec3(8, 0, 0), time_to=0.18, height=0.6,
                       speed=26.0)
        assert first_time_strike_probability(profile, late) < 0.3

    def test_volley_quality_degrades_on_fast_dropping_ball(self):
        skilled = PlayerProfile(ball_striking=90)
        clean = Arrival(position=Vec3(9, 0, 0), time_to=0.7, height=1.0,
                        speed=10.0)
        rushed = Arrival(position=Vec3(9, 0, 0), time_to=0.25, height=1.0,
                         speed=30.0)
        assert volley_contact_quality(skilled, clean) > volley_contact_quality(skilled, rushed)


class TestAerialContests:
    def test_contest_won_by_better_headers(self):
        winner = aerial_contest(85, 70, 75, 75, 1.0, 1.0, 0.0)
        assert winner == 1, "the better jumper+header wins"

    def test_tie_breaks_by_position(self):
        # equal ability, one attacker in front: front player wins the near-fall
        winner = aerial_contest(75, 75, 75, 75, 5.0, 3.0, 4.0)
        assert winner == 1


class TestCrossing:
    def test_all_kinds_deliver_a_service_ball(self):
        origin = Vec3(-30, 30, 0.11)
        zone = Vec3(8, -4, 1.2)
        for kind in ("front-post", "far-post", "pull-back"):
            svc = cross_trajectory(kind, origin, zone, crossing=80)
            assert svc is not None
            assert svc.vel.z > 0, "a cross is lofted"

    def test_cross_accuracy_improves_with_technique(self):
        good = crossing_accuracy(90, 0.0, 20.0)
        poor = crossing_accuracy(40, 0.0, 20.0)
        assert good > poor

    def test_cross_accuracy_bounded(self):
        for p, d in ((0.0, 10.0), (1.0, 45.0)):
            a = crossing_accuracy(50, p, d)
            assert 0.0 <= a <= 1.0
