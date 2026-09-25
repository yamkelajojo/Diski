"""Phase 4b (team intelligence) — transition / phase-model / tactics tests.

Grounded (docs/GAME_INTELLIGENCE_RESEARCH.md):
  * counterpress window ~5 s (Guardiola 5-second rule; regained-in-5s studies)
  * counterattack window 8-12 s (focus first 5 s: regain -> forward pass ->
    runners -> early strike)
  * defensive transition ~12 s; compactness 25-35 m horizontal.
"""
from __future__ import annotations

import pytest

from disko import phase as P
from disko import tactics as T
from disko.constants import Field
from disko.vec3 import Vec3

pytestmark = pytest.mark.tactics


class TestPhaseModel:
    def test_all_spec_phases_present(self):
        """Spec §22 enumeration must be complete."""
        for expected in ("build-up", "progression", "final third",
                         "loss of possession", "counterpress",
                         "defensive transition", "low block", "high press",
                         "counterattack", "set piece"):
            assert any(expected in p for p in P.PHASES), expected

    def test_phase_policies_are_distinct(self):
        machine = P.PhaseMachine()
        assert machine.distinct_policies(), "phases must actually change behaviour"

    def test_low_block_deeper_tighter_than_high_press(self):
        low = P.PHASE_POLICIES[P.LOW_BLOCK]
        high = P.PHASE_POLICIES[P.HIGH_PRESS]
        assert low["line_height"] < high["line_height"]
        assert low["pressing"] < high["pressing"]
        assert low["risk"] < high["risk"]

    def test_ball_position_drives_phase(self):
        machine = P.PhaseMachine()
        # team attacking right: ball deep in own half -> low block (defending)
        assert machine.evaluate(-40.0, attacking_right=True) == P.LOW_BLOCK
        # ball advanced -> progression, then final third
        assert machine.evaluate(40.0, attacking_right=True) == P.FINAL_THIRD
        assert machine.evaluate(15.0, attacking_right=True) == P.PROGRESSION

    def test_turnover_with_back_pass_triggers_counterpress(self):
        machine = P.PhaseMachine()
        oracle = P.TransitionOracle(possession_team="home", back_pass=True,
                                    press_intensity=0.8)
        machine._possession = "home"
        machine.on_possession_change("away", oracle, position_advantage=0.8)
        assert machine.phase == P.COUNTERPRESS

    def test_turnover_without_trigger_recovers(self):
        machine = P.PhaseMachine()
        machine._possession = "home"
        oracle = P.TransitionOracle(possession_team="home", press_intensity=0.3)
        machine.on_possession_change("away", oracle, position_advantage=0.3)
        assert machine.phase == P.DEFENSIVE_TRANSITION

    def test_counterattack_window_expires(self):
        """The counterattack 8-12 s window must close and settle."""
        machine = P.PhaseMachine()
        machine._possession = "home"
        machine.set_phase(P.COUNTERATTACK, window=12.0)
        machine.expire_windows(13.0)
        assert machine.phase != P.COUNTERATTACK, "a dead counter cannot linger"


class TestFormation:
    def test_formation_integrity_is_a_structure_not_a_coordinate(self):
        """TEAM-TAC-001 — starting structure, not permanent coordinates."""
        anchors = T.assign_formation("4-3-3", -Field.length / 2, True)
        goals = {k: v for k, v in anchors.items() if k != 0}
        assert T.formation_integrity(goals, -Field.length / 2, True)

    def test_all_supported_formations_have_10_outfield(self):
        for f in T.SUPPORTED_FORMATIONS:
            anchors = T.assign_formation(f, -Field.length / 2, True)
            assert len(anchors) == 11, f  # 10 outfield + GK

    def test_forward_lines_advance(self):
        anchors = T.assign_formation("4-3-3", -Field.length / 2, True)
        # striker (last outfield index) touches closer to the opponent goal
        assert anchors[10].x > anchors[1].x


class TestTeamMovement:
    def test_possession_shape_pushes_up(self):
        """TEAM-TAC-002 — possession = structure transforms (depth)."""
        anchors = T.assign_formation("4-3-3", -Field.length / 2, True)
        shape = T.possession_shape(anchors, Vec3(0, 0, 0), -Field.length / 2, True)
        for idx in (1, 4, 7, 10):
            assert shape[idx].x > anchors[idx].x, f"player {idx} must push upfield"

    def test_compactness_scores_tightly_packed_team_higher(self):
        """TEAM-TAC-003 — a compact block scores higher than a stretched one."""
        tight = {"a": Vec3(0, -8, 0), "b": Vec3(0, 8, 0), "c": Vec3(12, 0, 0)}
        loose = {"a": Vec3(0, -30, 0), "b": Vec3(0, 30, 0), "c": Vec3(45, 0, 0)}
        c_tight = T.defensive_compactness(tight, Vec3(6, 0, 0), -Field.length / 2, True)
        c_loose = T.defensive_compactness(loose, Vec3(6, 0, 0), -Field.length / 2, True)
        assert c_tight > c_loose

    def test_width_is_maintained(self):
        """TEAM-TAC-004 — settled possession keeps real width."""
        anchors = T.assign_formation("4-3-3", -Field.length / 2, True)
        w = T.maintain_width(anchors, Vec3(0, 0, 0))
        assert w > 30.0, "4-3-3 must stay ~ half a pitch wide"
