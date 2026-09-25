"""Post-match statistics, ratings & man-of-the-match (Spec §47, §52, §58;
brief: "richest/interesting stats", player ratings, man-of-the-match).

Deliberately dependency-light (pure stdlib) so the stats pipeline runs on the
naked engine everywhere the simulation runs — the "sophisticated library"
comfort is reserved for the renderer/analytics layer, and the WEIGHTING
mirrors published match-analysis metrics (goal involvement >> volume actions;
errors deduct; keepers rated on saves, not touches).

Deterministic: same event stream -> same ratings -> same man of the match.
"""
from __future__ import annotations

import math
from types import SimpleNamespace


class RateableEvent:
    """Contribution weights per event kind (positives raise, negatives cut)."""

    WEIGHTS = {
        "goal": 5.0,
        "assist": 3.0,
        "shot_on_target": 1.2,
        "save": 1.5,
        "interception": 1.1,
        "key_pass": 1.2,
        "pass": 0.05,
        "shot": 0.2,
        "foul": -0.6,
        "turnover": -0.8,
        "error": -1.5,
    }


def shot_value(distance_m: float) -> float:
    """xG-like shot quality from distance alone (smooth, bounded)."""
    return math.exp(-max(0.0, distance_m) / 14.0)


def likelihood_of_goal(distance_m: float) -> float:
    return min(0.8, shot_value(distance_m))


def rating_scale():
    """A min/max (0..10) rating scale descriptor object."""
    return SimpleNamespace(min=0.0, max=10.0)


def player_rating(positives=(), negatives=(), minutes: float = 90.0) -> float:
    """Weighted base rating on a 0..10 scale for a player's event line."""
    score = 6.0
    for kind in positives:
        score += RateableEvent.WEIGHTS.get(kind, 0.0)
    for kind in negatives:
        score += RateableEvent.WEIGHTS.get(kind, 0.0)
    # playing fewer minutes slightly caps the volume contribution
    if minutes < 45.0:
        score -= 0.5
    return round(min(10.0, max(0.0, score)), 2)


class MatchReport:
    """Accumulates rateable events per player, then rates the field."""

    def __init__(self):
        self._players: "dict[str, dict]" = {}
        self.events: "list[dict]" = []

    def note(self, team: str, slot: int, kind: str, minute: float = 0.0):
        key = f"{team}:{slot}"
        rec = self._players.setdefault(
            key, {"team": team, "slot": slot, "positives": [], "negatives": [],
                  "minutes": 0.0, "highlights": []})
        rec["minutes"] = minute
        if RateableEvent.WEIGHTS.get(kind, 0.0) >= 0:
            rec["positives"].append(kind)
        else:
            rec["negatives"].append(kind)
        self.events.append({"player": key, "kind": kind, "minute": minute})
        return self

    def ingest(self, events) -> "MatchReport":
        for team, slot, kind, minute in events:
            self.note(team, slot, kind, minute)
        return self

    @property
    def ratings(self) -> dict:
        out = {}
        for key, rec in self._players.items():
            out[key] = player_rating(rec["positives"], rec["negatives"],
                                     minutes=rec["minutes"])
        return out

    def man_of_the_match(self) -> dict:
        ratings = self.ratings
        if not ratings:
            return {"player": None, "rating": 0.0, "highlights": []}
        best_key = max(ratings, key=ratings.get)
        highlights = [e for e in self.events if e["player"] == best_key and
                      e["kind"] in ("goal", "assist", "save", "interception", "key_pass")]
        return {"player": best_key, "rating": ratings[best_key],
                "highlights": highlights[-6:]}


def mom_rating(report: MatchReport) -> dict:
    return report.man_of_the_match()
