"""Perception & decision contract tests (Spec §16, §17, §18).

Each test encodes an acceptance criterion from the Spec (AI-PER-*, AI-DEC-*)
and asserts the spec still documents the requirement. They remain *serving*
(skipped) until the implementation exposes the named probe symbol inside
``tests/_impl``; nothing here builds game code.
"""
from __future__ import annotations

import pytest

from tests._harness import impl

pytestmark = pytest.mark.ai


class TestPerceptionContract:
    @pytest.mark.serving
    def test_ai_per001_occlusion_limits_perception(self):
        impl.assert_spec_mentions("AI-PER-001", "perfect knowledge", "omniscience")
        impl.require("Perception.occludes")

    @pytest.mark.serving
    def test_ai_per002_reaction_distance(self):
        impl.assert_spec_mentions("AI-PER-002", "awareness")
        impl.require("Perception.reaction_latency")

    @pytest.mark.serving
    def test_ai_per003_information_delay(self):
        impl.assert_spec_mentions("AI-PER-003", "latency")
        impl.require("Perception.info_latency")

    def test_perception_model_is_documented(self):
        """The world model must expose ball, trajectory, teammates, opponents,
        space, pressure, lanes, lines, goal, shape and offside context."""
        text = impl.spec_text().lower()
        for token in (
            "ball position", "ball trajectory", "teammates", "opponents",
            "open space", "passing lanes", "defensive lines", "offside",
        ):
            assert token in text, f"perception feature missing from spec: {token}"


class TestDecisionContract:
    @pytest.mark.serving
    def test_ai_dec001_target_future_receiver_position(self):
        impl.assert_spec_mentions("AI-DEC-001", "predicted position")
        impl.require("DecisionEngine.lead_receiver")

    @pytest.mark.serving
    def test_ai_dec002_pressure_changes_decisions(self):
        impl.assert_spec_mentions("AI-DEC-002", "pressure")
        impl.require("DecisionEngine.pressure_sensitivity")

    @pytest.mark.serving
    def test_ai_dec003_risk_emerges_from_context(self):
        impl.assert_spec_mentions("AI-DEC-003", "comeback")
        impl.require("DecisionEngine.context_risk")

    def test_decision_pipeline_is_documented(self):
        """The layered decision architecture must be present in the spec."""
        text = impl.spec_text().lower()
        for token in ("match state", "game phase", "team objective", "player role", "action evaluation"):
            assert token in text, f"decision layer missing: {token}"

    def test_action_vocabulary_is_documented(self):
        text = impl.spec_text().lower()
        for action in ("pass", "carry", "dribble", "shoot", "cross", "press", "contain", "cover", "intercept", "tackle", "clear", "shield"):
            assert action in text, f"action '{action}' missing from spec"
