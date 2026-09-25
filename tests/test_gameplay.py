"""Gameplay action contract tests (Spec §18 passing, §21 ball control,
§22 shooting, §23 defending, §40 goalkeeper, §41 match rules).

Each acceptance criterion (PASS-*, CONTROL-001, SHOOT-*, DEF-*, GK-*,
OFFSIDE-001, FOUL-001, CONTEXT-*, DIFFICULTY-001) is encoded as a serving
contract test, so each build phase has a locked definition-of-done before any
gameplay code is written.
"""
from __future__ import annotations

import pytest

from tests._harness import impl

pytestmark = pytest.mark.unit


class TestPassingContract:
    @pytest.mark.serving
    def test_pass001_lead_moving_receiver(self):
        impl.assert_spec_mentions("PASS-001", "lead")
        impl.require("Gameplay.pass_leads_receiver")

    @pytest.mark.serving
    def test_pass002_pressure_degrades_accuracy(self):
        impl.assert_spec_mentions("PASS-002", "pressure")
        impl.require("Gameplay.pass_under_pressure")

    @pytest.mark.serving
    def test_pass003_weak_foot_matters(self):
        impl.assert_spec_mentions("PASS-003", "weak foot")
        impl.require("Gameplay.weak_foot_pass")


class TestControlShootingDefendingContracts:
    @pytest.mark.serving
    def test_control001_first_touch_varies_by_profile(self):
        impl.assert_spec_mentions("CONTROL-001", "first-touch")
        impl.require("Gameplay.first_touch")

    @pytest.mark.serving
    def test_shoot001_composed_vs_rushed_differ(self):
        impl.assert_spec_mentions("SHOOT-001", "composed")
        impl.require("Gameplay.shot_composure")

    @pytest.mark.serving
    def test_shoot002_spin_alters_shot(self):
        impl.assert_spec_mentions("SHOOT-002", "Spin")
        impl.require("Gameplay.shot_spin")

    @pytest.mark.serving
    def test_shoot003_pressure_affects_shot(self):
        impl.assert_spec_mentions("SHOOT-003", "Pressure")
        impl.require("Gameplay.shot_pressure")

    @pytest.mark.serving
    def test_def001_delay_not_always_tackle(self):
        impl.assert_spec_mentions("DEF-001", "delay")
        impl.require("Gameplay.defender_delay")

    @pytest.mark.serving
    def test_def002_no_double_chase(self):
        impl.assert_spec_mentions("DEF-002", "chase")
        impl.require("Gameplay.defender_double_chase")

    @pytest.mark.serving
    def test_def003_defensive_line_discipline(self):
        impl.assert_spec_mentions("DEF-003", "offside")
        impl.require("Gameplay.defensive_line")


class TestGoalkeeperContract:
    @pytest.mark.serving
    def test_gk001_threat_geometry_positioning(self):
        impl.assert_spec_mentions("GK-001", "goal-threat geometry")
        impl.require("Goalkeeper.positioning")

    @pytest.mark.serving
    def test_gk002_no_unreasonable_wandering(self):
        impl.assert_spec_mentions("GK-002", "outside the box")
        impl.require("Goalkeeper.stays_home")

    @pytest.mark.serving
    def test_gk003_rebounds_create_new_decisions(self):
        impl.assert_spec_mentions("GK-003", "Rebounds")
        impl.require("Goalkeeper.rebound_state")


class TestMatchRulesContract:
    @pytest.mark.serving
    def test_offside001_deterministic_fixtures(self):
        impl.assert_spec_mentions("OFFSIDE-001", "offside fixtures")
        impl.require("MatchRules.offside")

    @pytest.mark.serving
    def test_foul001_context_based_referee(self):
        impl.assert_spec_mentions("FOUL-001", "collision")
        impl.require("MatchRules.foul")

    @pytest.mark.serving
    def test_context001_late_game_risk_differs(self):
        impl.assert_spec_mentions("CONTEXT-001", "88'")
        impl.require("MatchRules.late_game_context")

    @pytest.mark.serving
    def test_difficulty001_physics_identical(self):
        impl.assert_spec_mentions("DIFFICULTY-001", "physics layer")
        impl.require("Difficulty.physics_invariance")


class TestAntiScripting:
    def test_spec_forbids_scripted_core(self):
        """Anti-scripting (§65): core match sim must not depend on forced
        sequence choreography."""
        text = impl.spec_text().lower()
        assert "scripted choreography" in text or "must not depend on scripted" in text

    def test_spec_forbids_cheating(self):
        """Spec §39 (brief) and §31/§66 (engine spec) must forbid cheating
        difficulty via at least one strong anti-cheat phrasing, and must
        explicitly forbid secret manipulation."""
        text = impl.spec_text().lower()
        anti_cheat_tokens = (
            "do not cheat",
            "never manipulate the result",
            "not cheating",
            "do not secretly",
            "does not cheat",
        )
        assert any(t in text for t in anti_cheat_tokens), (
            "spec must forbid cheating difficulty"
        )
        assert "secretly" in text, "spec must name the forbidden secret mechanics"

    def test_spec_requires_context002_physics_unchanged(self):
        """CONTEXT-002: match context must never modify physical laws."""
        impl.assert_spec_mentions("CONTEXT-002", "physical laws")


class TestRegressionRequirement:
    """Spec §67: every discovered bug becomes a permanent test.
    PLAYER-LOC-017 is the spec's own example of a regression ID, so the
    regression-numbering policy must be documented."""

    def test_regression_numbering_policy_documented(self):
        text = impl.spec_text()
        assert "PLAYER-LOC-017" in text, "spec must retain its regression-ID example"
        assert "regression" in text.lower()

    @pytest.mark.serving
    def test_fatigue002_progressive_accumulation(self):
        """FAT-002: fatigue must accumulate progressively, not switch at
        arbitrary thresholds."""
        impl.assert_spec_mentions("FAT-002", "progressively")
        impl.require("Fatigue.progressive_accumulation")

