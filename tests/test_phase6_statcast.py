"""Phase 6 — post-match statistics, ratings & man-of-the-match (Spec §47
statistics, §52/§58 observability; brief: "rich/interesting stats", player
ratings, man-of-the-match; "don't be shy about sophisticated libraries").

Test-first contract for disko/statcast.py — a small, dependency-light stats
pipeline (pure stdlib: no numpy/pandas required, so it runs anywhere the
engine runs; the luminance/event weighting mirrors the published match-
analysis metrics recorded in session research).
"""
from __future__ import annotations

import pytest

from disko.statcast import (
    MatchReport,
    RateableEvent,
    likelihood_of_goal,
    mom_rating,
    player_rating,
    rating_scale,
    shot_value,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# Ratings (0..10 scale)
# ---------------------------------------------------------------------------
class TestRatings:
    def test_rating_is_on_ten_point_scale(self):
        for _ in range(50):
            r = rating_scale()
            assert 0.0 <= r.min <= r.max <= 10.0

    def test_player_rating_rewards_positive_actions(self):
        base = player_rating(positives=("goal", "assist"), negatives=(), minutes=90)
        subdued = player_rating(positives=(), negatives=("turnover",), minutes=90)
        assert base > subdued

    def test_goals_weight_heavily(self):
        goal = player_rating(positives=("goal",), negatives=(), minutes=60)
        pass_ = player_rating(positives=("pass",), negatives=(), minutes=60)
        assert goal > pass_

    def test_errors_penalise(self):
        clean = player_rating(positives=("pass",), negatives=(), minutes=90)
        error = player_rating(positives=("pass",), negatives=("error", "error"), minutes=90)
        assert clean > error


# ---------------------------------------------------------------------------
# Man of the match + xG-style shot value
# ---------------------------------------------------------------------------
class TestManOfTheMatch:
    def test_mom_is_highest_rated(self):
        report = MatchReport()
        report.note("home", 9, "goal", minute=34.0)
        report.note("home", 10, "assist", minute=34.0)
        report.note("away", 3, "turnover", minute=70.0)
        mom = report.man_of_the_match()
        assert mom["player"] == "home:9"
        assert mom["rating"] >= report.ratings["away:3"]

    def test_mom_events_are_rich(self):
        """'richest/interesting stats': the report must carry the events that
        decided the award, not just a name."""
        report = MatchReport()
        report.note("home", 10, "goal", minute=88.0)
        mom = report.man_of_the_match()
        assert "highlights" in mom and mom["highlights"]

    def test_shot_value_matches_distance_logic(self):
        near = shot_value(distance_m=8.0)
        far = shot_value(distance_m=30.0)
        assert near > far

    def test_likelihood_of_goal_is_probability(self):
        for d in (6, 12, 20, 30):
            assert 0.0 <= likelihood_of_goal(d) <= 1.0


# ---------------------------------------------------------------------------
# Report persistence
# ---------------------------------------------------------------------------
class TestMatchReport:
    def test_report_is_deterministic_for_same_input(self):
        evts = [("home", 9, "goal", 20.0), ("away", 4, "turnover", 40.0)]
        a = MatchReport().ingest(evts)
        b = MatchReport().ingest(evts)
        assert a.ratings == b.ratings

    def test_rateable_event_kinds_known(self):
        for kind in ("goal", "assist", "pass", "turnover", "foul", "save",
                     "interception", "shot", "shot_on_target", "error"):
            assert kind in RateableEvent.WEIGHTS
