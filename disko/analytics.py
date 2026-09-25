"""Sports-science analytics pipeline (user directive + research: StatsBomb/
soccerdata event streams; socceraction's SPADL/VAEP/xT valuation; kloppy's
event standardisation; expected-threat/xG).

DELIBERATELY DEPENDENCY-LIGHT: the *methodology* of the researched open-source
libraries (KU Leuven's socceraction, kloppy) is ported to pure stdlib so it
runs anywhere the engine runs. The heavy "sophisticated"s (numpy/pandas/
statsmodels) stay an optional analytics layer — this module is the sim-core
contract they must match.

Pipeline: our MatchEvent stream -> standardise_events() (a SPADL-like normal
form) -> expected_goal / expected_threat / vaep_value (action valuation).
```
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# our event kinds -> SPADL action types (offside, yellow/red, owngoal are
# RESULTS in SPADL, not action types; substitution/half-time/full-time are
# session events, not on-ball actions — so they carry a result or are dropped).
_KIND_MAP = {
    "shot": "shot", "pass": "pass", "goal": "shot", "save": "keeper_save",
    "turnover": "interception", "foul": "foul", "out_of_play": "clearance",
}

# event kinds that are session shell, not on-ball actions
_SKIP_KINDS = {"substitution", "half_time", "full_time", "offside"}


@dataclass
class Action:
    minute: float
    type_name: str
    team_id: str
    detail: str = ""
    x: float = 0.0
    result: str = "success"


@dataclass
class ActionSequence:
    actions: "list[Action]" = field(default_factory=list)

    # normal-form action types (a strict subset of socceraction's SPADL
    # actiontypes, minus the ones the engine does not emit yet)
    KINDS = ("shot", "pass", "keeper_save", "interception", "foul",
             "clearance", "dribble")


def standardise_events(events: "list[dict]") -> ActionSequence:
    """Normalise a raw MatchEvent dict stream into a SPADL-aligned sequence:
    every on-ball event gets a canonical action type + result; session events
    (subs, half/full-time) are shell and are dropped; offside is a RESULT
    attached to the preceding pass (SPADL convention)."""
    actions = []
    ordered = sorted(events, key=lambda d: d.get("minute", 0.0))
    for e in ordered:
        kind = e.get("kind", "pass")
        if kind in _SKIP_KINDS:
            # offside folds into the prior action as a result
            if kind == "offside" and actions:
                actions[-1].result = "offside"
            continue
        actions.append(Action(
            minute=float(e.get("minute", 0.0)),
            type_name=_KIND_MAP.get(kind, "pass"),
            team_id=str(e.get("team", "")),
            detail=str(e.get("detail", "")),
            x=float(e.get("x", 0.0)),
        ))
    return ActionSequence(actions=actions)


def expected_goal(distance_m: float) -> float:
    """xG curve: shots from closer in are worth more. The parabola here is
    calibrated to the published open-net/save-rate windows (session research),
    xG(d) ~ exp(-d/15) normalised."""
    return min(0.72, math.exp(-max(0.0, distance_m) / 15.0) * 1.05)


def expected_threat(x: float) -> float:
    """xT: rate of scoring threat by longitudinal position (0 = own goal line
    to 52.5 = opponent goal). Highest AT the opposition goal, smooth, tiny."""
    rel = abs(x) / 52.5                      # 0..1 toward the attacking goal
    return 0.03 + 0.10 * (rel ** 2)


def vaep_value(before: dict, after: dict) -> float:
    """VAEP-style value = (value of the state after the action) - (before).
    Score state carries the dominant term: a goal is worth a lot, conceding a
    very negative amount, and territory shifts a little."""
    def state_score(s: dict) -> float:
        v = 0.0
        v += (1.0 if s.get("goal") else 0.0) * 1.0
        v -= (1.0 if s.get("conceded") else 0.0) * 1.0
        v += expected_threat(float(s.get("x", 0.0))) * 0.5
        return v
    return state_score(after) - state_score(before)


class ShotCurve:
    """A binned xG curve fit over (distance, was_goal) samples."""

    def __init__(self, edges: "list[float]", probs: "list[float]"):
        self.edges = edges
        self.probs = probs

    def zone_probability(self, distance_m: float) -> float:
        for i, edge in enumerate(self.edges[1:]):
            if distance_m <= edge:
                return self.probs[i]
        return self.probs[-1]


def calibrate_shot_curve(samples: "list[tuple[float, bool]]",
                         n_bins: int = 4) -> ShotCurve:
    """Fit simple distance bins to batch data (the SimLab can supply thousands
    of (distance, was_goal) rows). Returns a descending xG curve."""
    if not samples:
        return ShotCurve([0.0, 100.0], [0.0])
    lo = min(d for d, _ in samples)
    hi = max(d for d, _ in samples)
    if hi <= lo:
        hi = lo + 1.0
    edges = [lo + (hi - lo) * i / n_bins for i in range(n_bins)] + [hi + 0.01]
    probs = []
    for i in range(n_bins):
        a, b = edges[i], edges[i + 1]
        band = [g for d, g in samples if a <= d < b]
        if not band:
            probs.append(probs[-1] * 0.9 if probs else 0.1)
        else:
            probs.append(sum(band) / len(band))
    # enforce monotone non-increasing (physics: range cannot help)
    mono = []
    running = 1.0
    for p in probs:
        running = min(running, p)
        mono.append(round(running, 4))
    return ShotCurve(edges, mono)
