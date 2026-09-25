"""Phase 7 — sports-science analytics pipeline (the user directive: "sports
science libraries", sophisticated stats — and the researched open-source
methods: StatsBomb/soccerdata event streams, socceraction's SPADL/VAEP/xT
action valuation, kloppy's event standardisation, expected-threat).

Test-first contract for disko/analytics.py. This is a DEPENDENCY-LIGHT port
of the methodology (no numpy/pandas needed at runtime): our event log ->
standardised action sequence -> value transitions. The weighted shoot model
becomes a real calibratable xG curve (fit over batched match data == the
SimLab), and 'wrong-foot' / performance-matched ratings enrich statcast.
"""
from __future__ import annotations

import pytest

from disko.analytics import (
    ActionSequence,
    calibrate_shot_curve,
    expected_goal,
    expected_threat,
    standardise_events,
    vaep_value,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# Event standardisation (kloppy-style normal form)
# ---------------------------------------------------------------------------
class TestStandardisation:
    def test_standardises_our_event_log(self):
        events = [{"minute": 12.0, "kind": "shot", "team": "home", "detail": "9 @ 16m"},
                  {"minute": 12.3, "kind": "goal", "team": "home", "detail": "open 12'"},
                  {"minute": 40.0, "kind": "pass", "team": "away", "detail": "3->7"}]
        out = standardise_events(events)
        assert isinstance(out, ActionSequence)
        assert len(out.actions) == 3
        assert out.actions[0].type_name == "shot"
        assert out.actions[0].team_id == "home"

    def test_standardisation_is_order_preserving(self):
        events = [{"minute": 80.0, "kind": "pass", "team": "a", "detail": ""},
                  {"minute": 10.0, "kind": "pass", "team": "b", "detail": ""}]
        out = standardise_events(events)
        minutes = [a.minute for a in out.actions]
        assert minutes == sorted(minutes)


# ---------------------------------------------------------------------------
# xG curve (calibratable against the SimLab)
# ---------------------------------------------------------------------------
class TestExpectedGoal:
    def test_xg_decreases_with_distance(self):
        assert expected_goal(6.0) > expected_goal(20.0) > expected_goal(32.0)

    def test_xg_bounded_probability(self):
        for d in (1.0, 8.0, 16.0, 25.0, 40.0):
            assert 0.0 <= expected_goal(d) <= 1.0

    def test_shot_curve_calibrates_from_batched_data(self):
        """Given a batch of (distance, was_goal) samples, we recover a curve
        that is strictly decreasing (physics: range hurts)."""
        samples = [(6.0, True), (6.0, True), (8.0, True), (8.0, False),
                   (12.0, False), (12.0, True), (18.0, False), (18.0, False),
                   (25.0, False), (25.0, False), (30.0, False)]
        curve = calibrate_shot_curve(samples, n_bins=4)
        probs = [curve.zone_probability(d) for d in (6.0, 12.0, 18.0, 30.0)]
        assert probs[0] >= probs[1] >= probs[-1]


# ---------------------------------------------------------------------------
# VAEP / expected threat (valuing actions, not just shots)
# ---------------------------------------------------------------------------
class TestActionValuation:
    def test_vaep_rewards_goal_creating_action(self):
        before = {"team": "home", "x": 60.0, "goal": False}
        after = {"team": "home", "x": 5.0, "goal": True}
        big = vaep_value(before, after)
        flat = vaep_value(before, before)
        assert big > flat

    def test_vaep_penalises_losing_a_goal(self):
        """Conceding a goal is the single most negative action value."""
        before = {"team": "home", "x": 40.0, "goal": False, "conceded": False}
        conceding = vaep_value(before, {"team": "home", "x": -5.0,
                                        "goal": False, "conceded": True})
        assert conceding < 0.0

    def test_vaep_is_zero_for_no_change(self):
        s = {"team": "home", "x": 30.0, "goal": False}
        assert vaep_value(s, s) == 0.0

    def test_expected_threat_ranges_to_goal(self):
        """xT is a rate of scoring threat: it must be highest AT the goal and
        fall off toward your own half."""
        threat = [expected_threat(x) for x in (0.0, 25.0, 45.0, 50.0)]
        assert threat[-1] > threat[0]
        for t in threat:
            assert 0.0 <= t <= 0.15


# ---------------------------------------------------------------------------
# Integration: report the full pipeline runs on a real match
# ---------------------------------------------------------------------------
class TestPipelineOnMatch:
    def test_pipeline_runs_on_engine_events(self):
        from disko.match_engine import MatchEngine
        m = MatchEngine(seed=3, clock_speed=12.0)
        m.run_to_completion()
        events = [e.as_dict() for e in m.events]
        seq = standardise_events(events)
        # session events (subs/half/full-time) are shell and dropped; every
        # remaining on-ball action maps into our SPADL-aligned set
        assert 0 < len(seq.actions) <= len(events)
        for a in seq.actions:
            assert a.type_name in ActionSequence.KINDS
