"""Footedness (Spec §13 `weak_foot`/`preferred_foot`; user directive: players
must DECIDE between their stronger and weaker foot; weaker-foot ability/
experience is a stat).

The decision, not just the rating:
  * ball on the strong side, time available   -> strong foot (no penalty)
  * ball on the weak side, no set-up window   -> weak foot (you have no time to
    shift — you play it with whatever foot the ball arrives at)
  * under pressure / short window the weak foot is FORCED; the technique
    penalty is recovered by the `weak_foot` rating (experience): an 85-weak-foot
    player is nearly as clean as on his strong foot.
  * "Both"-footed players never take a penalty.

Pure and deterministic: the caller supplies the draw (the match RNG), so the
decision stays bit-reproducible.
"""
from __future__ import annotations

# how much of the foot gap can be closed by practise: at weak_foot=0 you keep
# a floor of raw competence, at 100 you are indistinguishable from the strong foot
CAPABILITY_FLOOR = 0.40
CAPABILITY_SPAN = 0.60

_SHIFT_WINDOW_S = 0.5      # time needed to shift the ball onto the strong foot
_SHIFT_PRESSURE = 0.6      # pressure above which shifting is abandoned


def weak_foot_capability(weak_foot: float) -> float:
    """0..1 — how close to full technique the weaker foot performs, from the
    §13 weak_foot rating (0..100)."""
    wf = min(100.0, max(0.0, weak_foot)) / 100.0
    return CAPABILITY_FLOOR + CAPABILITY_SPAN * wf


def weak_foot_penalty(weak_foot: float, foot: str) -> float:
    """Technique factor applied to a touch: 1.0 for the strong foot, and the
    weak foot's capability otherwise."""
    if foot == "strong":
        return 1.0
    return weak_foot_capability(weak_foot)


def _draw(seed: float) -> float:
    x = int((seed % 1.0) * (1 << 53)) or 1
    x = (x * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
    return (x >> 11) / float(1 << 53)


def choose_foot(preferred: str, weak_foot: float, ball_side: str,
                pressure: float, time_window_s: float,
                seed: float = 0.5) -> dict:
    """Which foot plays the next touch, and the technique factor.

    * preferred  — "Left" | "Right" | "Both"
    * ball_side  — which side of the body the ball is arriving on
    * pressure   — 0..1 opposing proximity
    * time_window_s — seconds until contact (set-up budget)
    """
    if preferred == "Both":
        return {"foot": "strong", "technique_factor": 1.0}

    strong_side = "left" if preferred == "Left" else "right"
    on_strong = (ball_side == strong_side)

    if on_strong:
        p_weak = 0.0                    # no reason to use the weak foot
    else:
        can_shift = time_window_s >= _SHIFT_WINDOW_S and pressure <= _SHIFT_PRESSURE
        if can_shift:
            p_weak = 0.15               # normally shift; occasionally you still
        else:                           # take it on the (forced) weak foot
            p_weak = 0.70 + 0.25 * min(1.0, max(0.0, pressure))

    foot = "weak" if _draw(seed) < p_weak else "strong"
    return {"foot": foot,
            "technique_factor": weak_foot_penalty(weak_foot, foot)}
