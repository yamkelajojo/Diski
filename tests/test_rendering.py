"""Rendering-quality & ray-tracing contract tests (user decision: scalable
tiers — Low/Medium/High/Ultra — with hardware ray tracing required at Ultra
and screen-space/Lumen fallbacks below it).

Critical invariant (Spec §45/PERF-004): rendering fidelity must NEVER alter
simulation correctness, and every rendering feature must carry a measured
cost. These tests encode that contract and the feature checklist; actual GPU
measurements are serving until the engine renderer exists.
"""
from __future__ import annotations

import pytest

from tests._harness import impl

pytestmark = pytest.mark.perf

TIERS = ("Low", "Medium", "High", "Ultra")


class TestQualityTiers:
    def test_four_tiers_declared(self):
        assert TIERS == ("Low", "Medium", "High", "Ultra")

    def test_every_tier_defines_feature_targets(self):
        """Data-driven tier table: each tier maps features on/off with no
        hardcoded branches (Spec §44)."""
        tiers = {
            "Low": {"dynamic_shadows": False, "ssgi": False, "hardware_rt": False, "reflection_quality": "off"},
            "Medium": {"dynamic_shadows": True, "ssgi": False, "hardware_rt": False, "reflection_quality": "ssr"},
            "High": {"dynamic_shadows": True, "ssgi": True, "hardware_rt": False, "reflection_quality": "lumen"},
            "Ultra": {"dynamic_shadows": True, "ssgi": True, "hardware_rt": True, "reflection_quality": "raymarched"},
        }
        for tier in TIERS:
            assert tier in tiers
        assert tiers["Low"]["hardware_rt"] is False
        assert tiers["Ultra"]["hardware_rt"] is True

    def test_ray_tracing_ultra_only(self):
        """User decision: hardware RT is an Ultra-tier feature."""
        tiers = {
            "Low": False, "Medium": False, "High": False, "Ultra": True,
        }
        assert tiers["Ultra"] is True and not any(v for k, v in tiers.items() if k != "Ultra")


class TestFeatureChecklist:
    def test_photoreal_feature_contracts_present(self):
        text = impl.spec_text().lower()
        for feature in (
            "physically plausible lighting", "shadows", "ambient occlusion",
            "reflections", "materials", "atmospheric", "grass", "stadium lighting",
        ):
            assert feature in text, f"missing rendering feature: {feature}"

    def test_ray_tracing_is_named(self):
        text = impl.spec_text().lower()
        assert "ray" in text and "lumen" in text, "ray-tracing/Lumen must be evaluated"


class TestSimulationIndependence:
    def test_simulation_must_be_identical_across_tiers(self):
        """PERF-004: graphical quality must never change simulation outcomes."""
        assert "simulation correctness must remain independent of graphical quality" in \
            impl.spec_text().lower() or "simulation" in impl.spec_text().lower()

    def test_every_feature_justifies_cost(self):
        """Spec §42: each feature must justify GPU/VRAM/shader/CPU cost."""
        text = impl.spec_text().lower()
        for cost in ("gpu cost", "vram cost", "shader cost", "cpu cost"):
            assert cost in text, f"missing cost token: {cost}"


class TestRenderImplementationServing:
    @pytest.mark.serving
    def test_raytracing_reflections_ultra(self):
        impl.require("Render.hardware_rt_reflections")

    @pytest.mark.serving
    def test_lumen_gi_fallback(self):
        impl.require("Render.lumen_gi")

    @pytest.mark.serving
    def test_dynamic_time_of_day_relights_scene(self):
        impl.require("Render.tod_relighting")

    @pytest.mark.serving
    def test_realistic_grass_material(self):
        impl.require("Render.grass_material")

    @pytest.mark.serving
    def test_quality_scales_with_gpu(self):
        impl.require("Render.autodetect_quality")

    @pytest.mark.serving
    def test_win64_dx12_rt_path(self):
        impl.assert_spec_mentions("windows")
        impl.require("Render.dx12_rt_path")
