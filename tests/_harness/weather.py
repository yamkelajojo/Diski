"""Deterministic weather model (Spec §24, §39, §40, §44, §61).

Weather couples to the simulation the way the Spec requires:

    clear/overcast/rainy  ->  surface wetness  ->  pitch friction (ball rolls
                                further, players slide) and bounce parameters
    wind                  ->  direct external force on the ball in flight
                                (aerodynamic drag acts on the RELATIVE wind,
                                exactly as the literature trajectory models
                                do — Kelley et al., Goff & Carré)

Wind enters the ball's force sum as a gusted, deterministic vector field; it
is therefore a *physical* input (P-005 style — no hidden stat boosts), and the
same weather+seed reproduces the same match (SIM-001).
"""
from __future__ import annotations

import math
import random

from tests._harness.vec import Vec3


class WeatherState:
    """Immutable weather snapshot; holds wind as a horizontal vector (m/s)."""

    def __init__(
        self,
        condition: str = "clear",
        wind_vector: Vec3 | None = None,
        temperature_c: float = 18.0,
    ):
        assert condition in {"clear", "overcast", "rain", "heavy rain", "night", "evening"}, condition
        self.condition = condition
        self.wind = wind_vector if wind_vector is not None else Vec3(0.0, 0.0, 0.0)
        self.temperature_c = float(temperature_c)

    def wetness(self) -> float:
        """0..1 surface wetness implied by the condition."""
        return {
            "clear": 0.0,
            "overcast": 0.0,
            "evening": 0.0,
            "night": 0.0,
            "rain": 0.6,
            "heavy rain": 1.0,
        }[self.condition]


def derive_surface(wetness: float) -> str:
    """Map wetness to the closest surface preset (continuous df approach).

    The engine may blend surface parameters continuously; this helper chooses
    the preset for scenario fixtures.
    """
    if wetness >= 0.8:
        return "wet_pitch"
    if wetness <= 0.05:
        return "dry_professional"
    if wetness <= 0.35:
        return "worn_grass"
    return "wet_pitch"


def make_wind(seed: int, base: Vec3, gust_magnitude: float = 3.0, gust_period_s: float = 8.0) -> "callable":
    """Return a deterministic wind(t) sampler, gusted around `base`.

    t is match time in seconds. The gust is a smooth sinusoid per axis whose
    phase is derived from the seed, so the same seed reproduces the identical
    wind history for the whole match (SIM-001).
    """
    phase_x = float(seed % 360)
    phase_y = float((seed * 7 + 13) % 360)

    def sample(t: float) -> Vec3:
        gx = gust_magnitude * math.sin((2 * math.pi / gust_period_s) * t + phase_x)
        gy = gust_magnitude * 0.5 * math.sin((2 * math.pi / gust_period_s) * t + phase_y)
        return base + Vec3(gx, gy, 0.0)

    return sample


def wind_force_on_ball(ball_relative_velocity: Vec3, air_density: float = 1.225, area: float = 0.038, cd: float = 0.4) -> Vec3:
    """Drag force computed against the *relative* wind (v_ball - v_wind).

    Exact same functional form as the ball's own drag, so weather enters
    physics rather than being a cosmetic overlay.
    """
    speed = ball_relative_velocity.length()
    if speed < 1e-9:
        return Vec3(0.0, 0.0, 0.0)
    magnitude = 0.5 * air_density * speed * speed * area * cd
    return ball_relative_velocity.normalized() * (-magnitude)
