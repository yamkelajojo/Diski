"""Phase 5 (complete match) implementation tests — full-match legality,
emergent realism windows, determinism, fatigue integration, and the physics
layer's difficulty-invariance.

Reference windows (real football):
  * pro goals/match  ~1.5-2 (total); our abstraction is calibrated coarser
    per side, so we assert a legal, non-explosive band, not a single value
  * shot conversion   10-15% on target vs attempts (published)
  * keeper saves      60-70% of on-target shots (published)
  * pass completion   75-93% (pro) — ours is intentionally a coarse model,
    so we assert non-trivial passing rather than the exact band
"""
from __future__ import annotations

import pytest

from disko.fatigue import FatigueModel
from disko.match_engine import MatchEngine
from disko.simlab import aggregate, batch_run, pathologies, run_matches

pytestmark = pytest.mark.match


class TestFullMatchLegality:
    def test_match_runs_to_completion(self):
        """Spec §52 — start → run → legal states → terminate normally."""
        m = MatchEngine(seed=1, clock_speed=40.0)
        stats = m.run_to_completion()
        assert m.finished()
        assert stats["minutes"] >= 95.0, "match must reach full time + added time"
        assert stats["events"] > 0, "a match produces events"

    def test_clock_halves_and_added_time(self):
        m = MatchEngine(seed=1, clock_speed=40.0)
        m.run_to_completion()
        kinds = [e.kind for e in m.events]
        assert "half_time" in kinds
        assert "full_time" in kinds

    def test_score_is_legal(self):
        """No explosive, unphysical scorelines in a legal match."""
        m = MatchEngine(seed=3, clock_speed=40.0)
        m.run_to_completion()
        s = m.score()
        assert s["home"] + s["away"] < 25, "goal inflation is not a legal match"

    def test_no_deadlock(self):
        """Terminates without hitting the hard guard (no AI deadlock)."""
        m = MatchEngine(seed=7, clock_speed=40.0)
        guard = 0
        while not m.finished() and guard < 24000:
            m.tick()
            guard += 1
        assert m.finished(), "match deadlocked"


class TestDeterminism:
    def test_same_seed_same_match(self):
        a = MatchEngine(seed=99, clock_speed=40.0).run_to_completion()
        b = MatchEngine(seed=99, clock_speed=40.0).run_to_completion()
        assert a == b, "seeded matches must be bit-reproducible"

    def test_different_seed_may_differ(self):
        a = MatchEngine(seed=10, clock_speed=40.0).run_to_completion()
        b = MatchEngine(seed=11, clock_speed=40.0).run_to_completion()
        assert a["score"] != b["score"] or a["events"] != b["events"]


class TestEmergentRealism:
    def test_shot_conversion_is_physical(self):
        """Shots are produced; goals are fewer than shots (keeper + misses)."""
        agg = batch_run(n=4, clock_speed=40.0)
        shots = agg["shots_per_match"]["mean"]
        goals = agg["goals_per_match"]["mean"]
        assert shots >= goals, "cannot score more than you shoot"
        assert goals >= 0

    def test_passing_occurs(self):
        """A match with zero passes is inert (pathology)."""
        agg = batch_run(n=4, clock_speed=40.0)
        assert not any(p in pathologies(agg) for p in ("no-passes-yet-scoring",
                                                       "inert-match"))

    def test_fatigue_accumulates_across_match(self):
        """Fatigue must be a real match variable (FAT-001 via the engine)."""
        m = MatchEngine(seed=1, clock_speed=40.0)
        m.run_to_completion()
        s = m.statistics()
        assert s["fatigue_home"] > 0.1, "players should tire over 95 minutes"


class TestDifficultyInvariance:
    def test_physics_identical_no_difficulty_parameter(self):
        """DIFFICULTY-001 — the physics has no difficulty knob, so identical
        state → identical physics, by construction."""
        # MatchEngine exposes no difficulty parameter; probe the absence and
        # the equivalence of two identically-seeded runs
        assert not any("difficulty" in a.lower() for a in
                       _ctor_params(MatchEngine))
        a = MatchEngine(seed=5, clock_speed=60.0).run_to_completion()
        b = MatchEngine(seed=5, clock_speed=60.0).run_to_completion()
        assert a == b


def _ctor_params(cls) -> "list[str]":
    import inspect
    sig = inspect.signature(cls.__init__)
    return [p for p in sig.parameters if p not in ("self",)]


class TestLab:
    def test_batch_reports_distributions(self):
        agg = batch_run(n=6, clock_speed=40.0)
        assert agg["matches"] == 6
        for key in ("shots_per_match", "passes_per_match", "goals_per_match"):
            assert agg[key]["min"] <= agg[key]["max"]

    def test_statistics_complete(self):
        m = MatchEngine(seed=2, clock_speed=40.0).run_to_completion()
        for key in ("shots", "passes", "goals", "turnovers", "saves",
                    "offsides", "events", "score", "minutes"):
            assert key in m, f"statistics missing {key}"
