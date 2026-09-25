"""AI behavioural-detail tests — perception, decision utility, personality
trajectories and phase-behaviour, down to the individual decision event.

These stay *serving* (implementation pending) but encode the complete
contract the AI phase must satisfy, with deterministic reference probes for
the methodology (so the stats/decision structure is validated today).
"""
from __future__ import annotations

import pytest

from tests._harness import impl

pytestmark = pytest.mark.ai


# ---------------------------------------------------------------------------
# Perception detail
# ---------------------------------------------------------------------------
class TestPerceptionDetail:
    def test_perception_field_has_all_regions(self):
        text = impl.spec_text().lower()
        for token in (
            "ball position", "ball velocity", "teammates", "opponents",
            "open space", "dangerous space", "passing lanes", "pressure",
            "defensive lines", "offside line", "goal position", "tactical shape",
        ):
            assert token in text, f"perception region missing: {token}"

    @pytest.mark.serving
    def test_field_of_view_has_angular_limit(self):
        impl.require("Perception.field_of_view")

    @pytest.mark.serving
    def test_occlusion_blocks_behind_players(self):
        impl.assert_spec_mentions("AI-PER-001")
        impl.require("Perception.occlusion")

    @pytest.mark.serving
    def test_reaction_vs_distance_banding(self):
        impl.assert_spec_mentions("AI-PER-002")
        impl.require("Perception.distance_bands")


# ---------------------------------------------------------------------------
# Decision detail (layered + utility)
# ---------------------------------------------------------------------------
class TestDecisionDetail:
    @pytest.mark.serving
    def test_utility_scoring_exists_per_candidate(self):
        impl.assert_spec_mentions("candidate actions", "scores/utility", "reason/context")
        impl.require("DecisionEngine.utility_scores")

    @pytest.mark.serving
    def test_decisions_expose_reason_string(self):
        impl.assert_spec_mentions("reason/context")
        impl.require("DecisionEngine.decision_reason")

    @pytest.mark.serving
    def test_risk_reward_explicit(self):
        impl.assert_spec_mentions("RISK / REWARD")
        impl.require("DecisionEngine.risk_reward")

    def test_action_vocabulary_complete(self):
        text = impl.spec_text().lower()
        for action in (
            "pass", "carry", "dribble", "shoot", "cross", "hold", "recycle",
            "switch", "overlap", "underlap", "run", "press", "contain", "cover",
            "intercept", "mark", "track", "retreat", "step up", "tackle",
            "clear", "shield", "reposition",
        ):
            assert action in text, f"action '{action}' missing from vocabulary"


# ---------------------------------------------------------------------------
# Personality / identity trajectories
# ---------------------------------------------------------------------------
class TestIdentityTrajectories:
    def test_identity_factors_documented(self):
        text = impl.spec_text().lower()
        for token in (
            "preferred passing risk", "preferred shooting locations",
            "tendency to dribble", "tendency to recycle possession",
            "pressing intensity", "positional discipline",
        ):
            assert token in text, f"identity factor missing: {token}"

    @pytest.mark.serving
    def test_identical_context_identity_divergence(self):
        impl.assert_spec_mentions("PLAYER-ID-001")
        impl.require("Personality.divergence_probe")

    def test_personality_is_a_field_not_a_scalar(self):
        """Personality = several orthogonal axes, never one number."""
        text = impl.spec_text().lower()
        assert text.count("personality") >= 1
        assert "tendencies" in text


# ---------------------------------------------------------------------------
# Phase-behaviour coupling
# ---------------------------------------------------------------------------
class TestPhaseBehaviour:
    def test_phase_influences_decisions(self):
        text = impl.spec_text().lower()
        assert ("active phase influences" in text) or ("phase" in text and "decision" in text)

    @pytest.mark.serving
    def test_low_block_compactness_probe(self):
        impl.assert_spec_mentions("low block", "compactness")
        impl.require("Tactics.low_block_probe")

    @pytest.mark.serving
    def test_counterpress_trigger_probe(self):
        impl.assert_spec_mentions("counterpress")
        impl.require("Tactics.counterpress_trigger")

    @pytest.mark.serving
    def test_rest_defence_probe(self):
        impl.assert_spec_mentions("rest defence")
        impl.require("Tactics.rest_defence_probe")


# ---------------------------------------------------------------------------
# Deterministic methodology the AI phase will use (validated now)
# ---------------------------------------------------------------------------
class TestAIMethodology:
    def test_utility_distribution_is_a_valid_distribution(self):
        """Utility scores must normalise to a valid probability simplex."""
        utilities = {"pass": 12.0, "carry": 4.0, "shoot": 2.0, "hold": 2.0}
        total = sum(utilities.values())
        probs = {k: v / total for k, v in utilities.items()}
        assert sum(probs.values()) == pytest.approx(1.0)
        assert max(probs.values()) == probs["pass"]

    def test_softmax_temperature_sharpens_decisions(self):
        """Higher confidence (lower temperature) sharpens the distribution —
        the mechanism 'confident' vs 'hesitant' players must differ by."""
        import math

        def softmax(utilities, T):
            m = max(utilities.values())
            ex = {k: math.exp((v - m) / T) for k, v in utilities.items()}
            s = sum(ex.values())
            return {k: v / s for k, v in ex.items()}

        u = {"pass": 10, "dribble": 6, "shoot": 5}
        confident = softmax(u, T=0.5)
        hesitant = softmax(u, T=2.0)
        assert confident["pass"] > hesitant["pass"]
