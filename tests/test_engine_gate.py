"""Engine-selection gate tests (Spec §4.1, E-001..E-007).

Until the Phase-0 spike populates the measured results, these tests are
*serving* (skipped). They encode the acceptance threshold each candidate
engine must meet; when the implementation/spike tooling lands they become
active. The docs must continue to name all seven capabilities in the interim.
"""
from __future__ import annotations

import pytest

from tests._harness import impl

pytestmark = pytest.mark.architecture

ENGINE_GATE_IDS = ["E-001", "E-002", "E-003", "E-004", "E-005", "E-006", "E-007"]


class TestEngineGateDocumented:
    def test_docs_name_all_seven_gates(self):
        text = impl.spec_text()
        for gate in ENGINE_GATE_IDS:
            assert gate in text, f"engine gate {gate} missing from spec/docs"

    def test_engine_decision_doc_names_default_candidate(self):
        path = impl.ROOT / "docs" / "ENGINE_DECISION.md"
        assert path.exists()
        content = path.read_text(encoding="utf-8")
        assert "Unreal Engine" in content

    def test_engine_decision_doc_has_rejection_section(self):
        content = (impl.ROOT / "docs" / "ENGINE_DECISION.md").read_text(encoding="utf-8")
        assert "Rejected alternatives" in content


class TestEngineCapabilities:
    """All seven capability gates, one test each (serving until the spike)."""

    @pytest.mark.serving
    def test_e001_twenty_two_player_simulation(self):
        impl.assert_spec_mentions("22 football players", "full pitch")
        impl.require("EngineGate.e001")

    @pytest.mark.serving
    def test_e002_physics_control(self):
        impl.assert_spec_mentions("rigid-body physics", "custom forces", "ball spin")
        impl.require("EngineGate.e002")

    @pytest.mark.serving
    def test_e003_character_locomotion(self):
        impl.assert_spec_mentions("responsive locomotion", "animation blending", "IK")
        impl.require("EngineGate.e003")

    @pytest.mark.serving
    def test_e004_ai_scaling(self):
        impl.assert_spec_mentions("AI update frequencies", "simulation levels of detail")
        impl.require("EngineGate.e004")

    @pytest.mark.serving
    def test_e005_automated_testing(self):
        impl.assert_spec_mentions("unit tests", "functional tests", "stress tests")
        impl.require("EngineGate.e005")

    @pytest.mark.serving
    def test_e006_packaged_windows_build(self):
        impl.assert_spec_mentions("Packaged Windows build")
        impl.require("EngineGate.e006")

    @pytest.mark.serving
    def test_e007_simulation_lab(self):
        impl.assert_spec_mentions("simulation lab")
        impl.require("EngineGate.e007")
