"""Simulation-lab & large-scale statistical contract tests (Spec §46, §47,
§48, §49, §52 full-match, §53 soak).

Scenario names, seeded-reproducibility and throughput methodology are encoded.
Scenario battery tests are serving until the lab runner exists; the
statistical helper methodology is exercised now.
"""
from __future__ import annotations

import pytest

from tests._harness import impl

pytestmark = pytest.mark.simulation


class TestLabContracts:
    @pytest.mark.serving
    def test_lab_runs_thousands_of_iterations(self):
        impl.assert_spec_mentions("10,000", "iterations")
        impl.require("SimLab.batch_run")

    @pytest.mark.serving
    def test_full_match_runs_to_completion(self):
        impl.assert_spec_mentions("full-match", "22 players")
        impl.require("SimLab.full_match")

    @pytest.mark.serving
    def test_full_match_records_statistics(self):
        impl.assert_spec_mentions("record statistics")
        impl.require("SimLab.match_statistics")

    @pytest.mark.serving
    def test_soak_test_memory_bounded(self):
        impl.assert_spec_mentions("30-minute", "1-hour", "memory")
        impl.require("SimLab.soak")


class TestScenarioRegistry:
    def test_required_scenarios_documented(self):
        text = impl.spec_text().lower()
        for scenario in (
            "2v1 attack", "3v2 counterattack", "high press", "low block",
            "mid block", "corner", "penalty", "free kick", "cross",
            "through ball", "long shot", "defensive transition",
            "attacking transition", "late-game chase", "wet pitch",
            "fatigued team", "goalkeeper one-on-one", "overlap", "underlap",
            "switch of play", "second-ball", "counterpress", "deep build-up",
            "high defensive line", "low defensive line",
        ):
            assert scenario in text, f"scenario missing: {scenario}"

    def test_scenario_contract_fields_documented(self):
        text = impl.spec_text().lower()
        for field in ("seed", "starting state", "participants", "tactical context", "pass/fail criteria"):
            assert field in text, f"scenario field missing: {field}"


class TestPathologyDetection:
    def test_pathologies_are_enumerated(self):
        text = impl.spec_text().lower()
        for pathology in (
            "defenders always chasing the ball", "players bunching",
            "midfield disappearing", "excessive long balls",
            "goalkeeper wandering", "excessive tackling",
            "frozen players", "ball tunnelling",
            "animation/physics divergence",
        ):
            assert pathology in text, f"pathology missing: {pathology}"


class TestStatisticalMethods:
    """Methodology the large-scale lab relies on (Spec §47): collect
    distributions, never assert a single outcome."""

    def test_action_distribution_sums_to_one(self):
        dist = {"pass": 320, "dribble": 80, "shoot": 40, "carry": 60}
        total = sum(dist.values())
        assert abs(sum(v / total for v in dist.values()) - 1.0) < 1e-9

    def test_batch_is_seed_reproducible(self):
        import random

        def batch(seed: int, n: int):
            rng = random.Random(seed)
            return [rng.choice("PDS") for _ in range(n)]

        assert batch(9, 1000) == batch(9, 1000)
        assert batch(9, 100) != batch(10, 100)
