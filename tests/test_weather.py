"""Weather simulation contract tests (Spec §24 weather, §40 audio/atmosphere
§41 environment, §42 lighting, §46 wet pitch scenarios).

Executable now: weather -> surface mapping (WEATHER-001 physics side),
deterministic wind field (SIM-001), wind force computed against *relative*
wind velocity, and full weather-state coverage. Crowd/audio/vendors/lighting
coupling stay serving until the presentation implementation lands.
"""
from __future__ import annotations

import pytest

from tests._harness import impl
from tests._harness.vec import Vec3
from tests._harness.weather import (
    WeatherState,
    derive_surface,
    make_wind,
    wind_force_on_ball,
)

pytestmark = pytest.mark.physics


class TestWeatherState:
    def test_all_conditions_supported(self):
        for cond in ("clear", "overcast", "rain", "heavy rain", "evening", "night"):
            WeatherState(condition=cond)

    def test_invalid_condition_rejected(self):
        with pytest.raises(AssertionError):
            WeatherState(condition="tornado")

    def test_wetness_ranks_conditions(self):
        assert WeatherState("heavy rain").wetness() > WeatherState("rain").wetness() > WeatherState("clear").wetness()


class TestWeatherToSurface:
    def test_rain_maps_to_wet_surface(self):
        assert derive_surface(WeatherState("rain").wetness()) == "wet_pitch"

    def test_heavy_rain_and_clear_map_validly(self):
        assert derive_surface(WeatherState("heavy rain").wetness()) == "wet_pitch"
        assert derive_surface(WeatherState("clear").wetness()) == "dry_professional"

    def test_mapping_is_deterministic(self):
        a = derive_surface(0.5)
        b = derive_surface(0.5)
        assert a == b


class TestWind:
    def test_wind_is_deterministic_per_seed(self):
        w1 = make_wind(seed=42, base=Vec3(2.0, 0.0, 0.0))
        w2 = make_wind(seed=42, base=Vec3(2.0, 0.0, 0.0))
        for t in (0.0, 12.3, 59.0, 100.0):
            assert w1(t) == w2(t), f"wind diverged at t={t} (same seed)"

    def test_wind_slows_a_ball_thrown_into_it(self):
        """Wind is a *physical* input: a ball flying against the wind must
        experience decelerating relative drag."""
        ball_velocity = Vec3(18.0, 0.0, 0.0)
        wind = Vec3(-7.0, 0.0, 0.0)  # headwind
        relative = ball_velocity - wind
        force = wind_force_on_ball(relative)
        # Force opposes motion => negative x-component (deceleration along +x).
        assert force.x < 0.0

    def test_tailwind_reduces_drag(self):
        ball_velocity = Vec3(18.0, 0.0, 0.0)
        tailwind = Vec3(5.0, 0.0, 0.0)
        headwind = Vec3(-5.0, 0.0, 0.0)

        f_tail = wind_force_on_ball(ball_velocity - tailwind)
        f_head = wind_force_on_ball(ball_velocity - headwind)
        # |relative| smaller with tailwind => smaller drag magnitude.
        assert f_tail.length() < f_head.length()


class TestWeatherSpecAnchor:
    def test_weather_gameplay_link_documented(self):
        text = impl.spec_text().lower()
        for token in ("wet pitch", "friction", "bounce"):
            assert token in text, f"weather-gameplay token missing: {token}"

    def test_wind_audio_lighting_documented(self):
        text = impl.spec_text().lower()
        for token in ("wind", "lighting", "rain"):
            assert token in text, f"environment token missing: {token}"


class TestWeatherPresentationServing:
    @pytest.mark.serving
    def test_rain_visual_ground_wetting(self):
        impl.assert_spec_mentions("puddles", "wetness")
        impl.require("Weather.visual_wetting")

    @pytest.mark.serving
    def test_rain_audio_layer(self):
        impl.assert_spec_mentions("weather")
        impl.require("Audio.weather_layer")

    @pytest.mark.serving
    def test_night_lighting(self):
        impl.assert_spec_mentions("stadium lighting", "night")
        impl.require("Lighting.time_of_day")
