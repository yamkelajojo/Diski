"""Tactical adjustment, reformation & re-positioning (user directive: traits/
leaders influence 'formation, player-team focus, counters, reformations,
re-positioning'; quick re-considerations, adjustments, quick reflexes).

The manager/leader responds to match state by ADJUSTING, never teleporting:
  * reform_request() — the mode chosen from score + minute + leader strength,
  * shape_reform()    — re-shapes an 11-slot anchor set under pitch bounds,
  * reposition_candidates() — which outfielder slots are candidates (never the
    keeper),
  * adjacency to the engine's existing possession_shape / compactness.
"""
from __future__ import annotations

import enum
import math

from disko.constants import Field


class SensibleAdjustment(enum.Enum):
    WIDER = "wider"
    COMPACT = "compact"
    PRESS_HIGH = "press_high"
    HOLD = "hold"
    NONE = "none"


def adjustment_magnitude(score_diff: float, minute: float,
                         leader_score: float) -> dict:
    """How urgently to adjust (0..1) and how far afield to reposition.
    Purely from score + minute + the best leader on the pitch."""
    urgency = 0.0
    if score_diff < 0.0:
        urgency = 0.35 + 0.4 * min(1.0, abs(score_diff) / 3.0)
    elif score_diff > 0.0:
        urgency = 0.2 if minute < 70.0 else 0.45
    else:
        urgency = 0.15 if minute > 60.0 else 0.05
    late = 0.15 if minute >= 75.0 else 0.0
    leadership = 0.1 * (leader_score / 100.0)
    urgency = min(1.0, urgency + late + leadership)
    return {"urgency": round(urgency, 4),
            "reposition_radius": round(1.5 + 4.0 * urgency, 2)}


def reform_request(score_diff: float, minute: float, leader: float) -> SensibleAdjustment:
    """What shape change the circumstances call for."""
    m = adjustment_magnitude(score_diff, minute, leader)
    if m["urgency"] < 0.15:
        return SensibleAdjustment.NONE
    if score_diff < 0.0:
        if minute >= 70.0:
            return SensibleAdjustment.PRESS_HIGH
        return SensibleAdjustment.WIDER
    if minute >= 75.0:
        return SensibleAdjustment.HOLD
    return SensibleAdjustment.COMPACT


def _clamp_xy(x: float, y: float):
    x = max(-Field.length / 2, min(Field.length / 2, x))
    y = max(-Field.width / 2, min(Field.width / 2, y))
    return x, y


def shape_reform(anchors: "dict[int, tuple[float, float]]", mode: str,
                 ball_x: float, attacking_right: bool) -> "dict[int, tuple[float, float]]":
    """Re-shape slot anchors by a mode. Modes: wider (stretch), compact
    (narrow), press_high (push up), hold (drop + narrow). Runs the same pure
    transform the tactics layer uses — no teleporting, bounded to the pitch."""
    mode = SensibleAdjustment(mode) if isinstance(mode, str) else mode
    out = {}
    sign = 1.0 if attacking_right else -1.0
    for slot, (x, y) in anchors.items():
        if slot == 0:                       # keeper stays near their line
            out[slot] = _clamp_xy(x, y)
            continue
        nx, ny = x, y
        if mode in (SensibleAdjustment.WIDER, SensibleAdjustment.PRESS_HIGH):
            ny = y * 1.25
        elif mode in (SensibleAdjustment.COMPACT, SensibleAdjustment.HOLD):
            ny = y * 0.55
            nx = x - sign * 3.0
        if mode == SensibleAdjustment.PRESS_HIGH:
            nx = x + sign * 8.0
        if mode == SensibleAdjustment.HOLD:
            nx = x - sign * 6.0
        out[slot] = _clamp_xy(nx, ny)
    return out


def reposition_candidates(n_players: int, exclude_slot: int = 0) -> "list[int]":
    """Which outfielder slots are candidates for a re-position pass (never
    the keeper)."""
    return [s for s in range(n_players) if s != exclude_slot]
