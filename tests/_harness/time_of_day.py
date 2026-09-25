"""Deterministic accelerated-cinematic time-of-day model (user decision).

A match that kicks off near sunset must end under floodlights at night, but
a real 90-minute sky moves too slowly to register on screen — so the model
maps the match clock onto an *accelerated* sky timeline:

* `sky_progress` maps match minutes -> 0..1 across the sky's daylight window;
* solar elevation is a smooth proxy driving daylight <-> night;
* light colour blends day -> golden hour -> dusk -> night;
* floodlights fade in as daylight falls below a threshold;
* pure functions of (kickoff_local, match_minutes, duration), so the whole
  lighting timeline is reproducible from a seed/clock (SIM-001).
"""
from __future__ import annotations

import math


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def sky_progress(match_minutes: float, duration_minutes: float = 90.0) -> float:
    """Accelerated sky time fraction across the match window."""
    return _clamp(match_minutes / duration_minutes, 0.0, 1.0)


def solar_elevation(progress: float, kickoff_elevation: float, end_elevation: float) -> float:
    """Linear elevation ramp from kickoff (positive = up) to full time.

    A sunset kickoff has kickoff_elevation small-positive and end_elevation
    negative (below horizon). Accelerated: the whole transit happens across
    the match, not across real hours.
    """
    return kickoff_elevation + (end_elevation - kickoff_elevation) * progress


def daylight_factor(elevation: float, horizon: float = 0.0) -> float:
    """0..1 daylight, with a soft dusk shoulder instead of a hard cut."""
    # Soft transition band: full day > +8 deg, full night < -8 deg.
    return _clamp((elevation - horizon + 8.0) / 16.0, 0.0, 1.0)


def light_colour(daylight: float) -> tuple:
    """Sky/sun colour from daylight: day white-gold -> dusk orange -> night blue.

    Returns (r, g, b) each 0..1.
    """
    day = (1.00, 0.98, 0.92)      # slightly warm daylight
    dusk = (0.95, 0.55, 0.25)     # golden hour
    night = (0.08, 0.12, 0.28)    # cool night sky

    if daylight >= 0.66:
        return day
    if daylight <= 0.33:
        return night
    # blend day->dusk in [0.66..0.5], dusk->night in [0.5..0.33]
    if daylight >= 0.5:
        t = (0.66 - daylight) / 0.16
        return tuple(day[i] + (dusk[i] - day[i]) * t for i in range(3))
    t = (0.5 - daylight) / 0.17
    return tuple(dusk[i] + (night[i] - dusk[i]) * t for i in range(3))


def floodlight_intensity(daylight: float, threshold: float = 0.45) -> float:
    """Stadium floodlights fade in once daylight drops below threshold."""
    if daylight >= threshold:
        return 0.0
    return _clamp((threshold - daylight) / threshold, 0.0, 1.0)


class TimeOfDay:
    """Convenience state object: evaluates the whole sky timeline."""

    def __init__(self, kickoff_elevation: float, end_elevation: float, duration_minutes: float = 90.0):
        self.kickoff_elevation = kickoff_elevation
        self.end_elevation = end_elevation
        self.duration_minutes = duration_minutes

    def at(self, match_minutes: float) -> dict:
        p = sky_progress(match_minutes, self.duration_minutes)
        elev = solar_elevation(p, self.kickoff_elevation, self.end_elevation)
        day = daylight_factor(elev)
        return {
            "progress": p,
            "solar_elevation_deg": elev,
            "daylight": day,
            "light_colour": light_colour(day),
            "floodlights": floodlight_intensity(day),
        }
