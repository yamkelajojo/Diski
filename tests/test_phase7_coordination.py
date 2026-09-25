"""Phase 7 — quick re-consideration, tactical adjustment & reformation (the
user directive: traits/leaders can influence "formation, player-team focus,
counters, reformations, re-positioning" — quick re-considerations,
adjustments, quick reflexes; also weight/fatigue-aware repositioning).

Test-first contract for disko/coordination.py. A manager/leader responds to
match state by ADJUSTING, not teleporting: the formation re-shapes under
constraint (the team stays a legal 11-man unit), and a leader accelerates
realignment when chasing/leaking.
"""
from __future__ import annotations

import pytest

from disko.constants import Field
from disko.coordination import (
    SensibleAdjustment,
    adjustment_magnitude,
    reform_request,
    reposition_candidates,
    shape_reform,
)

pytestmark = pytest.mark.tactics


# ---------------------------------------------------------------------------
# Quick re-consideration
# ---------------------------------------------------------------------------
class TestReconsideration:
    def test_losing_team_adjusts_more_urgently(self):
        losing = adjustment_magnitude(score_diff=-2.0, minute=70.0, leader_score=70.0)
        cruising = adjustment_magnitude(score_diff=+2.0, minute=70.0, leader_score=70.0)
        assert losing["urgency"] > cruising["urgency"]

    def test_leader_accelerates_realignment(self):
        led = adjustment_magnitude(score_diff=-1.0, minute=75.0, leader_score=90.0)
        headless = adjustment_magnitude(score_diff=-1.0, minute=75.0, leader_score=30.0)
        assert led["urgency"] >= headless["urgency"]

    def test_magnitude_is_bounded_and_positive(self):
        for sd in (-3, -1, 0, 1, 3):
            m = adjustment_magnitude(sd, 55.0, 60.0)
            assert 0.0 <= m["urgency"] <= 1.0
            assert m["reposition_radius"] <= 6.0


# ---------------------------------------------------------------------------
# Reformation (shape under constraint)
# ---------------------------------------------------------------------------
class TestReformation:
    def test_shape_reform_keeps_eleven_players(self):
        anchors = {i: (float(i), 0.0) for i in range(11)}
        new_shape = shape_reform(anchors, mode="wider", ball_x=0.0,
                                 attacking_right=True)
        assert len(new_shape) == 11

    def test_wider_mode_actually_widens(self):
        anchors = {0: (0.0, 0.0), 1: (10.0, -2.0), 2: (10.0, 2.0)}
        wider = shape_reform(anchors, mode="wider", ball_x=0.0, attacking_right=True)
        ys = [v[1] for v in wider.values()]
        assert max(ys) - min(ys) > 4.0

    def test_compact_mode_narrows(self):
        anchors = {0: (0.0, 0.0), 1: (10.0, -18.0), 2: (10.0, 18.0)}
        compact = shape_reform(anchors, mode="compact", ball_x=0.0, attacking_right=True)
        ys = [v[1] for v in compact.values()]
        assert max(ys) - min(ys) < 34.0

    def test_shape_bound_to_pitch(self):
        anchors = {0: (0.0, 0.0)}
        new_shape = shape_reform(anchors, mode="wider", ball_x=49.0, attacking_right=True)
        for x, y in new_shape.values():
            assert abs(x) <= Field.length / 2
            assert abs(y) <= Field.width / 2

    def test_reform_request_returns_valid_token(self):
        req = reform_request(score_diff=-1.0, minute=80.0, leader=85.0)
        assert req in (
            SensibleAdjustment.WIDER, SensibleAdjustment.COMPACT,
            SensibleAdjustment.PRESS_HIGH, SensibleAdjustment.HOLD,
            SensibleAdjustment.NONE,
        )


# ---------------------------------------------------------------------------
# Repositioning candidates
# ---------------------------------------------------------------------------
class TestRepositioning:
    def test_keeper_never_repositioned_by_rotation(self):
        cands = reposition_candidates(11, exclude_slot=0)
        assert 0 not in cands

    def test_candidates_scale_with_number_of_players(self):
        assert len(reposition_candidates(11, exclude_slot=0)) <= 11
        assert len(reposition_candidates(11, exclude_slot=0)) >= 2

    def test_determinism(self):
        assert reposition_candidates(11, 0) == reposition_candidates(11, 0)
