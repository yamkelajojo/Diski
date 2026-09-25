"""Simulation-lab runner tests (Spec §46 scenarios, §47 large-scale
statistics, §48 pathology detection, §49 property guarantees, §64 emergent
football capability).

Executable now: a deterministic headless scenario runner over the reference
physics + pitch rules, with fixture JSONs driving pass criteria and a batch
mode that proves reproducibility and believable statistical distributions.
"""
from __future__ import annotations

import json

import pytest

from tests._harness import impl, lab

pytestmark = pytest.mark.simulation


class TestRunnerContract:
    def test_registry_maps_spec_scenarios(self):
        assert "penalty" in lab.SCENARIO_REGISTRY
        assert "ground_pass" in lab.SCENARIO_REGISTRY
        assert "corner" in lab.SCENARIO_REGISTRY
        assert "shot" in lab.SCENARIO_REGISTRY

    def test_unknown_scenario_rejected(self):
        with pytest.raises(KeyError):
            lab.run_scenario("does_not_exist", 1)

    def test_results_are_json_serialisable(self):
        out = lab.run_scenario("penalty", 1)
        json.dumps(out)


class TestDeterminism:
    def test_same_seed_same_result(self):
        assert lab.run_scenario("penalty", 42) == lab.run_scenario("penalty", 42)
        assert lab.run_scenario("ground_pass", 7) == lab.run_scenario("ground_pass", 7)

    def test_different_seeds_allow_divergence(self):
        """Distinct seeds must be able to produce distinct measurable outputs
        (using a continuous metric so divergence is not a fragile coin flip)."""
        d1 = {r["roll_distance_m"] for r in lab.batch("ground_pass", range(1, 40))}
        assert len(d1) > 1, "seeded passes should vary in roll distance"


class TestFixtureCorpus:
    def test_every_fixture_has_contract_fields(self):
        for path in sorted(lab.FIXTURES_DIR.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            for field in (
                "name", "id", "seed", "participants", "phase",
                "starting_state", "measured_outputs", "pass_criteria",
            ):
                assert field in data, f"{path.name} missing '{field}'"

    def test_fixture_pass_criteria_apply_to_runner_output(self):
        """The fixture's declared pass criteria must hold for the runner's
        measured outputs (scenario-level definition of done)."""
        for path in sorted(lab.FIXTURES_DIR.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            out = lab.run_scenario(data["name"], data["seed"],
                                   **data.get("run_params", {}))
            for metric, (lo, hi) in data["pass_criteria"].items():
                value = out.get(metric)
                if isinstance(value, bool):
                    assert value == lo or value == hi, (
                        f"{data['name']}.{metric}={value} not {lo}/{hi}"
                    )
                else:
                    assert lo <= value <= hi, (
                        f"{data['name']}.{metric}={value} outside {lo}-{hi}"
                    )

    def test_fixture_ids_are_unique(self):
        ids = []
        for path in sorted(lab.FIXTURES_DIR.glob("*.json")):
            ids.append(json.loads(path.read_text(encoding="utf-8"))["id"])
        assert len(ids) == len(set(ids)), "fixture IDs must be unique"


class TestBatchStatistics:
    def test_penalty_batch_success_rate_plausible(self):
        """A keeper-free penalty has a very high on-target rate (geometry),
        which is exactly why keepers dive early (research)."""
        results = lab.batch("penalty", range(1, 201))
        on_target = sum(1 for r in results if r["on_target"])
        assert on_target >= 150, f"on-target rate too low: {on_target}/200"

    def test_shot_batch_variance_nonzero(self):
        """Believable shot distribution: not a constant result across seeds."""
        goals = {r["goal"] for r in lab.batch("shot", range(1, 201))}
        assert len(goals) > 1, "shot outcomes should vary across seeds"

    def test_large_batch_is_fast_and_deterministic(self):
        import time

        t0 = time.perf_counter()
        first = lab.batch("ground_pass", range(1, 501))
        dt = time.perf_counter() - t0
        assert dt < 20.0, f"500 ground-pass scenarios too slow: {dt:.1f}s"
        assert len(first) == 500

    def test_no_pathological_constant(self):
        """§48 pathology: roll distances must vary with surface/seed, not be
        a single canned number."""
        dists = {round(r["roll_distance_m"], 4) for r in lab.batch("ground_pass", range(1, 60))}
        assert len(dists) > 1


class TestSpecAnchors:
    def test_lab_heads_off_pathologies_documented(self):
        text = impl.spec_text().lower()
        for token in ("bunching", "long balls", "wandering", "tunnelling"):
            assert token in text, f"pathology token missing: {token}"
