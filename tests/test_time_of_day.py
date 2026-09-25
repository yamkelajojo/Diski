"""Accelerated-cinematic time-of-day & lighting tests (user decision:
sunset kickoff must end at night).

The sky timeline is a pure function of the match clock, so the whole
lighting progression is reproducible and testable without rendering.
"""
from __future__ import annotations

import pytest

from tests._harness import impl
from tests._harness import time_of_day as tod

pytestmark = pytest.mark.unit


class TestSunsetToNight:
    def test_sunset_kickoff_ends_at_night(self):
        """The user's canonical requirement: a match at sunset must finish at
        night (accelerated mapping)."""
        t = tod.TimeOfDay(kickoff_elevation=6.0, end_elevation=-14.0, duration_minutes=90.0)
        start = t.at(0.0)
        end = t.at(90.0)
        assert start["daylight"] > 0.5, "kickoff near sunset should still have daylight"
        assert end["daylight"] < 0.25, "full time must be night"
        assert start["solar_elevation_deg"] > end["solar_elevation_deg"]

    def test_progress_is_monotonic(self):
        t = tod.TimeOfDay(8.0, -15.0)
        prev = -1.0
        for m in (0, 15, 30, 45, 60, 75, 90):
            p = t.at(m)["progress"]
            assert p >= prev
            prev = p

    def test_floodlights_fade_in_as_daylight_falls(self):
        t = tod.TimeOfDay(6.0, -14.0)
        early = t.at(0.0)["floodlights"]
        late = t.at(90.0)["floodlights"]
        assert early <= 0.05
        assert late > 0.8, "floodlights must be on at night"

    def test_light_colour_transitions_to_night(self):
        t = tod.TimeOfDay(6.0, -14.0)
        c0 = t.at(0.0)["light_colour"]
        c1 = t.at(90.0)["light_colour"]
        assert c0 != c1
        # night is blue-dominant -> b component dominates over r
        assert c1[2] > c1[0]


class TestPureFunctions:
    def test_daylight_factor_bounds(self):
        assert tod.daylight_factor(30.0) == 1.0
        assert tod.daylight_factor(-30.0) == 0.0
        assert 0.0 < tod.daylight_factor(0.0) < 1.0

    def test_solar_elevation_ramp_smooth(self):
        e = [tod.solar_elevation(tod.sky_progress(m), 8.0, -16.0) for m in (0, 45, 90)]
        assert e[0] > e[1] > e[2]

    def test_day_match_floodlights_off(self):
        t = tod.TimeOfDay(45.0, 30.0)  # midday -> still day
        assert all(t.at(m)["floodlights"] == 0.0 for m in (0, 45, 90))


class TestToDSpecAnchor:
    def test_spec_requires_time_of_day_and_night(self):
        text = impl.spec_text().lower()
        for token in ("time of day", "night", "dynamic time", "evening"):
            assert token in text, f"missing lighting token: {token}"

    @pytest.mark.serving
    def test_sun_sky_rendering(self):
        impl.require("Lighting.sun_sky")

    @pytest.mark.serving
    def test_dynamic_shadows_track_sun(self):
        impl.require("Lighting.dynamic_shadows")
