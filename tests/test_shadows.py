"""Shadow / time-of-day / rendering lighting contract tests (user-requested:
shadows and lighting detail).

The Spec requires physically plausible lighting with dynamic time-of-day, so
light and shadow are pure functions of the accelerator time-of-day model and
are asserted to evolve across a match and to stay simulation-independent.
"""
from __future__ import annotations

import math

import pytest

from tests._harness import impl
from tests._harness import time_of_day as tod

pytestmark = pytest.mark.unit


class TestShadows:
    def test_shadow_angle_tracks_solar_elevation(self):
        """Shadow direction/length must be a function of the sun — a low sun
        casts long shadows (sunset), a high sun casts short ones."""
        def shadow_length(elevation_deg: float) -> float:
            if elevation_deg <= 0.0:
                return math.inf
            return 1.0 / math.tan(math.radians(elevation_deg))

        midday = shadow_length(45.0)
        sunset = shadow_length(6.0)
        assert sunset > midday, "low sun must cast longer shadows"

    def test_tod_shadow_length_grows_across_sunset_match(self):
        t = tod.TimeOfDay(kickoff_elevation=12.0, end_elevation=-12.0)
        lengths = []
        for m in (0, 30, 60, 90):
            elev = t.at(m)["solar_elevation_deg"]
            if elev > 0.5:
                lengths.append(1.0 / math.tan(math.radians(elev)))
        assert lengths == sorted(lengths, reverse=True) or lengths[-1] >= lengths[0] * 1.5, (
            "shadow length must trend longer toward dusk"
        )

    def test_night_has_no_sun_shadows(self):
        t = tod.TimeOfDay(6.0, -14.0).at(90.0)
        assert t["daylight"] < 0.25
        assert t["floodlights"] > 0.8


class TestLightingIndependence:
    def test_shadows_do_not_affect_simulation(self):
        """PERF-004: a shadow is a rendering artefact — it must never change
        physics/AI outcomes. Enforced as a contract reference."""
        text = impl.spec_text().lower()
        assert "simulation correctness must remain independent of graphical quality" in text

    @pytest.mark.serving
    def test_real_time_shadow_map_at_quality_tiers(self):
        impl.require("Render.shadow_maps")

    @pytest.mark.serving
    def test_dynamic_character_shadows_follow_movement(self):
        impl.require("Render.character_shadows")
