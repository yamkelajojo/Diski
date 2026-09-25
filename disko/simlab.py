"""Simulation Lab (Spec §46, §47, §48, §52, §53).

A deterministic batch runner over the MatchEngine: thousands of seeded full
matches, aggregated into distributions (never single-outcome assertions),
with pathology detection (Spec §48) and memory-bounded soak runs.

No outcome manipulation: every match is a pure function of its seed via the
MatchEngine, so the lab can never "rig" a result — it can only measure the
emergent behaviour of the simulation.
"""
from __future__ import annotations

import statistics as _stat

from disko.match_engine import MatchEngine


# ---------------------------------------------------------------------------
# Distribution collection (Spec §47)
# ---------------------------------------------------------------------------
def run_matches(seeds, clock_speed: float = 4.0) -> "list[dict]":
    """Run a full match per seed; returns one statistics dict per match."""
    out = []
    for seed in seeds:
        m = MatchEngine(seed=seed, clock_speed=clock_speed)
        out.append(m.run_to_completion())
    return out


def batch_run(n: int = 20, clock_speed: float = 4.0, start_seed: int = 0) -> dict:
    """Run `n` full matches and return the aggregate distribution."""
    seeds = list(range(start_seed, start_seed + n))
    matches = run_matches(seeds, clock_speed=clock_speed)
    return aggregate(matches, seeds)


def aggregate(matches: "list[dict]", seeds: "list[int]") -> dict:
    """Mean/median/range over the recorded statistics of a batch."""
    def dist(key):
        vals = [m[key] for m in matches]
        return {"mean": round(_stat.mean(vals), 2),
                "median": round(_stat.median(vals), 1),
                "min": min(vals), "max": max(vals)}

    totals = {key: dist(key) for key in
              ("shots", "passes", "goals", "turnovers", "saves", "offsides")}

    return {
        "matches": len(matches),
        "seeds": list(seeds),
        "shots_per_match": totals["shots"],
        "passes_per_match": totals["passes"],
        "goals_per_match": totals["goals"],
        "turnovers_per_match": totals["turnovers"],
        "saves_per_match": totals["saves"],
        "offsides_per_match": totals["offsides"],
        "avg_minutes": round(_stat.mean(m["minutes"] for m in matches), 1),
        "avg_fatigue_home": round(_stat.mean(m["fatigue_home"] for m in matches), 3),
        "avg_fatigue_away": round(_stat.mean(m["fatigue_away"] for m in matches), 3),
    }


def full_match(seed: int = 0, clock_speed: float = 4.0) -> dict:
    """A single complete match to legal finish (Spec §52)."""
    return MatchEngine(seed=seed, clock_speed=clock_speed).run_to_completion()


def match_statistics(seed: int = 0, clock_speed: float = 4.0) -> dict:
    """A match with its full recorded statistics (Spec §52 / §47)."""
    return full_match(seed, clock_speed=clock_speed)


# ---------------------------------------------------------------------------
# Pathology detection (Spec §48)
# ---------------------------------------------------------------------------
def pathologies(stats: dict) -> "list[str]":
    """Detect systemic problems from aggregate statistics. Returns a list of
    pathology labels (empty = none detected)."""
    found = []
    if stats["passes_per_match"]["mean"] == 0 and stats["goals_per_match"]["mean"] > 0:
        found.append("no-passes-yet-scoring")      # all goals off solo runs
    if stats["passes_per_match"]["mean"] == 0 and stats["shots_per_match"]["mean"] == 0:
        found.append("inert-match")                # nobody does anything
    if stats["goals_per_match"]["max"] >= 30:
        found.append("goal-inflation")             # scores are unphysical
    if stats["shots_per_match"]["mean"] > 60:
        found.append("shot-spam")                  # everyone shooting on sight
    return found


# ---------------------------------------------------------------------------
# Soak (Spec §53)
# ---------------------------------------------------------------------------
def soak(n_matches: int = 3, clock_speed: float = 4.0) -> dict:
    """Run several consecutive matches, tracking event growth + a bounded
    event memory (the engine never keeps per-tick frame data — only events —
    so memory stays bounded by construction)."""
    seeds = list(range(0, n_matches))
    matches = run_matches(seeds, clock_speed=clock_speed)
    agg = aggregate(matches, seeds)
    agg["soak_matches"] = n_matches
    agg["event_totals"] = [m["events"] for m in matches]
    return agg
