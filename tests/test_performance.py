"""Performance-budget & soak contract tests (Spec §54, §55, §73, §37, §38).

Budgets are declared from the Spec (§73 explicit budgets) and the target
machine (DOJO: Windows 11 Pro, 8 GB RAM, Acer A315-57G). These are the
contract the performance phase must meet; the executable micro-benchmarks
in the harness (LRU bounds, integration tick cost) prove the contract
machinery works today, while the full-match/soak/packaged benchmarks are
marked serving until the simulation exists.
"""
from __future__ import annotations

import time

import pytest

from tests._harness import impl
from tests._harness.lru import LRUCache

pytestmark = pytest.mark.perf

# ---------------------------------------------------------------------------
# Explicit budget contract (Spec §73) — target machine DOJO
# ---------------------------------------------------------------------------
BUDGETS = {
    "simulation_tick_hz": 120,          # fixed sim timestep (Spec §9)
    "simulation_tick_budget_s": 1.0 / 120.0,
    "ai_tick_fraction_max": 0.30,       # total AI <= 30% of sim tick (Spec §55)
    "physics_tick_fraction_max": 0.20,
    "frame_budget_s": 1.0 / 30.0,       # floor fps must not starve sim
    "memory_growth_per_10k_frames_bytes": 32 * 1024 * 1024,  # soak bound
    "quality_tiers": ("Low", "Medium", "High", "Ultra"),     # PERF-004
}


class TestBudgets:
    def test_budgets_are_declared(self):
        assert BUDGETS["simulation_tick_hz"] == 120
        assert BUDGETS["quality_tiers"] == ("Low", "Medium", "High", "Ultra")

    def test_spec_requires_explicit_budgets(self):
        text = impl.spec_text()
        for token in ("Simulation", "AI", "Physics", "Animation", "Rendering", "Audio", "Memory", "VRAM"):
            assert token.lower() in text.lower()

    def test_perf004_quality_tiers_in_spec(self):
        impl.assert_spec_mentions("Low", "Medium", "High", "Ultra")


class TestHarnessMicroCosts:
    """Deterministic micro-benchmarks proving the budget harness works and is
    bounded (these never flake: they assert generous absolute ceilings)."""

    def test_integration_tick_is_cheap(self):
        from tests._harness.ball_physics import BallState
        from tests._harness.vec import Vec3

        b = BallState(Vec3(0, 0, 20.0), Vec3(15, 1, 2))
        start = time.perf_counter()
        n = 10_000
        for _ in range(n):
            b = b.integrate(1.0 / 120.0)
        elapsed = time.perf_counter() - start
        # Generous ceiling: a full-match sim runs 120k of these per second
        # of match; each must be microseconds, not milliseconds.
        assert (elapsed / n) < 1e-3, f"integration too slow: {elapsed / n * 1e6:.2f} us/tick"

    def test_lru_cache_bounds_memory(self):
        """PERF-RT: runtime stores must be bounded and evict deterministically."""
        cache = LRUCache(capacity=3)
        for k in range(10):
            cache.put(k, k * 2)
        assert len(cache) == 3, "cache must not grow past its capacity"
        assert cache.get(7) is not None
        assert cache.get(0) is None, "least-recently-used entry must be evicted"

    def test_lru_eviction_order(self):
        cache = LRUCache(capacity=2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.get("a")          # 'a' becomes most-recently-used
        cache.put("c", 3)       # evicts 'b' (LRU)
        assert "b" not in cache
        assert cache.ages() == ["a", "c"]


class TestFullMatchPerformance:
    """PERF-001..PERF-003 — serving until the simulation exists."""

    @pytest.mark.serving
    def test_perf001_no_simulation_starvation(self):
        impl.assert_spec_mentions("22-player match")
        impl.require("PerfProbe.full_match")

    @pytest.mark.serving
    def test_perf002_subsystem_budget_caps(self):
        impl.assert_spec_mentions("budget")
        impl.require("PerfProbe.subsystem_profiles")

    @pytest.mark.serving
    def test_perf003_ai_cost_bounded_by_spectators(self):
        impl.assert_spec_mentions("spectators")
        impl.require("PerfProbe.ai_scale_with_crowd")
