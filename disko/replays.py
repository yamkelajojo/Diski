"""Cinematic replay direction (user directive: replays must be cinematic,
movie-like, perfectly timed, cohesive and seamless; slow-mo at the strike,
slight things, all flowing; then hand the shot list to the UE5 camera).

The director is the HEADLESS half: it consumes the event log and produces a
deterministic, TIMING-LEGAL shot list (anchored to the real event minutes,
non-overlapping windows, monotonically ordered) with per-shot angles and a
slow-motion speed ramp that slows into the strike and snaps back smoothly.
"""
from __future__ import annotations

import math

# a compact camera-angle lexicon, each with a motivating broadcast/film cue
CINEMATIC_ANGLES = {
    "broadcast":   {"yaw": 0.0,  "pitch": 12.0, "mood": "neutral wide"},
    "low_touchline": {"yaw": 12.0, "pitch": 2.0, "mood": "grass-level energy"},
    "hero_behind":   {"yaw": 180.0, "pitch": 14.0, "mood": "dramatic follow"},
    "crane":         {"yaw": 30.0, "pitch": 46.0, "mood": "epic pull-back"},
    "striker_pov":   {"yaw": 90.0, "pitch": 8.0, "mood": "on-the-ball intensity"},
    "goal_net_cam":  {"yaw": 0.0, "pitch": 10.0, "mood": "behind the goal"},
}

# which moments deserve a slow-mo ramp (a strike / collision)
RAMPED_KINDS = {"shot", "goal", "heavy_foul", "save"}

# dramatic angles by event kind
_KIND_ANGLES = {
    "goal":      ("goal_net_cam", "crane", "hero_behind"),
    "save":      ("striker_pov", "hero_behind"),
    "heavy_foul": ("low_touchline", "hero_behind"),
    "shot":      ("striker_pov", "low_touchline"),
    "miss":      ("hero_behind", "crane"),
    "post":      ("goal_net_cam", "crane"),
}
_DEFAULT_WINDOW = 4.5
_MIN_WINDOW = 2.0
_MAX_WINDOW = 9.0


def _draw(seed: int) -> float:
    x = (int(seed) ^ 0x9E3779B97F4A7C15) & ((1 << 64) - 1) or 1
    x = (x * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
    return (x >> 11) / float(1 << 53)


def is_ramped(kind: str) -> bool:
    return kind in RAMPED_KINDS


def speed_at(t: float, strike_t: float = 0.5) -> float:
    """Playback speed (0..1) across a shot window, with the strike at
    `strike_t`. Slow into the strike, snap back after — continuous and smooth
    (cosine envelope), never below a floor, never above 1.0."""
    t = min(1.0, max(0.0, t))
    if t <= strike_t:
        u = t / strike_t
        # decelerate into the strike: 1.0 -> floor
        floor = 0.25
        s = floor + (1.0 - floor) * (1.0 - u) ** 1.5
    else:
        u = (t - strike_t) / (1.0 - strike_t)
        floor = 0.25
        s = floor + (1.0 - floor) * u ** 1.5
    return round(min(1.0, max(floor, s)), 4)


def build_shot_list(events: "list[tuple[str, float]]", seed: int = 0) -> "list[dict]":
    """events: list of (kind, minute). Returns a deterministic, timing-legal
    shot list anchored to the parent events' minutes."""
    events = sorted(events, key=lambda e: e[1])
    shots = []
    cursor = 0.0
    for i, (kind, minute) in enumerate(events):
        r = _draw(seed * 7919 + i * 31)
        window = _MIN_WINDOW + r * (_MAX_WINDOW - _MIN_WINDOW)
        start = max(minute, cursor)
        # never overlap with the previous shot (seamlessness contract)
        if shots:
            start = max(start, shots[-1]["time"] + shots[-1]["window_s"])
        angles = _KIND_ANGLES.get(kind, ("broadcast",))
        angle = angles[int(r * len(angles)) % len(angles)]
        shots.append({
            "kind": kind,
            "time": round(start, 4),
            "window_s": round(window, 2),
            "angle": angle,
            "ramped": is_ramped(kind),
            "strike_t": round(0.5 + 0.2 * (r - 0.5), 4),  # the slow-mo centre
        })
        cursor = round(start + window, 4)
    return shots


class ReplayDirector:
    """Prioritises the cinematic moments and builds the shot list with a
    maximum shot budget (a 90' match cannot hold 400 replays). Only
    *capturable* moments are directed — ordinary passes/subs/offsides never
    make the reel."""

    PRIORITY = {"goal": 0, "heavy_foul": 1, "save": 2, "post": 3,
                "shot": 4, "miss": 5, "interception": 6}

    def __init__(self, max_shots: int = 12):
        self.max_shots = max_shots

    def direct(self, events: "list[tuple[str, float]]", seed: int = 0) -> "list[dict]":
        capturable = [(k, t) for k, t in events if k in self.PRIORITY]
        ranked = sorted(capturable,
                        key=lambda e: (self.PRIORITY.get(e[0], 9), e[1]))
        return build_shot_list(ranked[:self.max_shots], seed=seed)
