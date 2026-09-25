"""Presentation-layer contract tests (Spec §29 camera, §30 replay, §31
animation, §34 audio, §36 atmosphere, §37 rendering, §43 input, §44 debug).

For each presentation acceptance criterion we encode a serving test plus a
documentation-anchor assertion so the contract cannot silently drift.
"""
from __future__ import annotations

import pytest

from tests._harness import impl

pytestmark = pytest.mark.unit


class TestAnimationContract:
    @pytest.mark.serving
    def test_anim001_foot_ball_contact(self):
        impl.assert_spec_mentions("ANIM-001", "foot")
        impl.require("Animation.foot_contact")

    @pytest.mark.serving
    def test_anim002_movement_consistency(self):
        impl.assert_spec_mentions("ANIM-002")
        impl.require("Animation.movement_consistency")

    @pytest.mark.serving
    def test_anim003_no_skating(self):
        impl.assert_spec_mentions("ANIM-003", "skating", "root motion")
        impl.require("Animation.no_skating")


class TestAtmosphereContract:
    @pytest.mark.serving
    def test_crowd001_intensity_profiles(self):
        impl.assert_spec_mentions("CROWD-001", "goal")
        impl.require("Crowd.intensity")

    def test_environment_classes_documented(self):
        text = impl.spec_text().lower()
        for token in ("professional", "suburban", "rural"):
            assert token in text

    def test_sa_atmosphere_is_required(self):
        text = impl.spec_text().lower()
        core = ("drums", "whistles", "chants", "flags", "banners", "vendors", "traffic", "birds", "wind")
        for token in core:
            assert token in text, f"SA atmosphere token missing: {token}"


class TestWeatherContract:
    @pytest.mark.serving
    def test_weather001_wet_vs_dry_surface(self):
        impl.assert_spec_mentions("WEATHER-001", "wet")
        impl.require("Weather.surface_effect")

    def test_weather_states_documented(self):
        text = impl.spec_text().lower()
        for token in ("clear", "overcast", "rain", "heavy rain", "evening", "night"):
            assert token in text, f"weather state missing: {token}"


class TestInputCameraReplayContracts:
    def test_windows_input_is_primary(self):
        text = impl.spec_text().lower()
        assert "keyboard" in text and ("controller" in text or "gamepad" in text)
        assert "mobile is not" in text or "mobile is **not**" in text

    def test_camera_modes_documented(self):
        text = impl.spec_text().lower()
        for cam in ("broadcast", "tactical", "player-follow", "replay", "free camera"):
            assert cam in text, f"camera mode missing: {cam}"

    def test_replay_records_state(self):
        text = impl.spec_text().lower()
        for token in ("player transforms", "ball state", "slow motion", "scrubbing"):
            assert token in text, f"replay token missing: {token}"

    def test_debug_visualisation_documented(self):
        text = impl.spec_text().lower()
        for token in ("perception", "passing lanes", "tactical zones", "fatigue", "predicted ball trajectory"):
            assert token in text, f"debug overlay missing: {token}"
