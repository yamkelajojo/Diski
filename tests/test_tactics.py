"""Team AI & tactics contract tests (Spec §19, §20, §21, §22, §29).

TEAM-TAC-001..004 and OFFBALL-001 acceptance criteria encoded as serving
tests, plus documentation-anchor tests that keep the contracts honest against
the authoritative spec while implementation is pending.
"""
from __future__ import annotations

import pytest

from tests._harness import impl

pytestmark = pytest.mark.tactics


class TestFormationContract:
    @pytest.mark.serving
    def test_team_tac001_formation_integrity(self):
        impl.assert_spec_mentions("TEAM-TAC-001", "formation")
        impl.require("Tactics.formation_integrity")

    @pytest.mark.serving
    def test_team_tac002_possession_transformation(self):
        impl.assert_spec_mentions("TEAM-TAC-002", "build-up")
        impl.require("Tactics.possession_shape")

    @pytest.mark.serving
    def test_team_tac003_defensive_compactness(self):
        impl.assert_spec_mentions("TEAM-TAC-003", "compactness")
        impl.require("Tactics.defensive_compactness")

    @pytest.mark.serving
    def test_team_tac004_width(self):
        impl.assert_spec_mentions("TEAM-TAC-004", "width")
        impl.require("Tactics.maintain_width")


class TestOffBallContract:
    @pytest.mark.serving
    def test_offball001_striker_moves_away_to_create_space(self):
        impl.assert_spec_mentions("OFFBALL-001", "create space")
        impl.require("OffBall.create_space_run")


class TestPhaseModelDocumented:
    def test_phases_are_enumerated(self):
        text = impl.spec_text().lower()
        for phase in (
            "build-up", "progression", "final third", "counterpress",
            "defensive transition", "low block", "high press", "counterattack",
        ):
            assert phase in text, f"phase missing: {phase}"

    def test_coordinated_team_concepts_documented(self):
        text = impl.spec_text().lower()
        for concept in (
            "create space", "occupy space", "attack space", "deny space",
            "close passing lanes", "create passing lanes", "overload", "isolate",
            "switch play", "stretch the defence", "compress the pitch",
        ):
            assert concept in text, f"team concept missing: {concept}"

    def test_momentum_is_emergent_not_hidden(self):
        """Spec §29 forbids a hidden teamMomentum += 10 mechanic."""
        text = impl.spec_text()
        assert "teamMomentum" in text, "spec must name the anti-pattern it forbids"
        assert "Never manipulate the result" in text or "never rig the result" in text.lower()
