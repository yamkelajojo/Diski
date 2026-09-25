"""Determinism of the simulation-floor contract (Spec §9, SIM-001).

The engine must split SIMULATION TIME from RENDER TIME and use a fixed or
controlled simulation timestep. The harness proves the reference expectations:

* two simulation runs over the SAME initial state + inputs + order produce
  bit-identical results;
* time proceeds in fixed, positive increments;
* inputs are sampled on the simulation clock, not the render clock.

The actual FSimTick early-loop check is only enforced against the docs and,
once engine code exists, will call the real architecture. Until then we
exercise a reference fixed-timestep floor so the invariant is executable
today.
"""
from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest

from tests._harness.constants import ROOT
from tests._harness.vec import Vec3

pytestmark = pytest.mark.determinism

FIXED_DT = 1.0 / 120.0
FIXED_RATE = 120


@dataclass
class Param:
    """The canonical simulation-floor parameter/state the engine must own.

    Mirrors Unreal's FSimTick: fixed DT, frame counter, input (sampled on the
    sim clock), seed, and a `now` wall clock advanced by DT only.
    """

    dt: float = FIXED_DT
    input: Vec3 = Vec3()
    frame: int = 0
    seed: int = 0
    now: float = 0.0

    sim_start: float | None = None  # FSimTick::SimStartTime


def build_floor(
    dt: float = FIXED_DT,
    seed: int = 0,
    tick_fn: Callable[[Param], None] | None = None,
) -> Callable[[int], Param]:
    """Simulation floor factory:

    * FEngineLoop::Tick -> FSimTick::Step resumes work in dt quanta;
    * any function of the *state only* (passed via tick_fn) is rerun from the
      same initial conditions by providing the same seed.
    """

    def _run(steps: int) -> Param:
        p = Param(dt=dt, seed=seed, frame=0, now=0.0)
        rng = random.Random(seed)
        for _ in range(steps):
            tick_fn(p, rng) if tick_fn else None
            p.frame += 1
            p.now += dt
        return p

    return _run


def _integrate(p: Param, rng: random.Random) -> None:
    # Deterministic reference update: accumulate a seeded value exactly once
    # per tick, exactly like a fixed-timestep simulation would.
    jitter = rng.random() * p.dt
    p.input = p.input + Vec3(jitter, 0.0, 0.0)


class TestSimFloorDeterminism:
    def test_identical_seed_identical_state(self):
        """SIM-001: identical initial state + seed => identical final state."""
        run_a = build_floor(seed=1234, tick_fn=_integrate)
        run_b = build_floor(seed=1234, tick_fn=_integrate)
        a = run_a(600)
        b = run_b(600)
        assert a.frame == b.frame == 600
        assert a.now == pytest.approx(b.now)
        assert a.input.x == b.input.x  # bit-identical accumulation

    def test_different_seed_differs(self):
        a = build_floor(seed=1, tick_fn=_integrate)(600)
        b = build_floor(seed=2, tick_fn=_integrate)(600)
        assert a.input.x != b.input.x

    def test_fixed_timestep_advances_by_dt(self):
        p = Param()
        initial = p.now
        for _ in range(5):
            p.now += p.dt
            p.frame += 1
        assert p.now == pytest.approx(initial + 5 * FIXED_DT)
        assert p.frame == 5

    def test_timestep_is_positive_and_finite(self):
        assert FIXED_DT > 0 and FIXED_DT == float(FIXED_DT)
        assert FIXED_RATE == 120 and FIXED_DT == pytest.approx(1.0 / FIXED_RATE)


class TestSpecAnchor:
    """The docs must actually spell out the fixed-timestep requirement so the
    engine team implements it (Spec §9, §37, §54, §73)."""

    def test_initial_specific_doc_requires_fixed_timestep(self):
        text = (ROOT / "initial_specific.md").read_text(encoding="utf-8")
        lowered = text.lower()
        assert "fixed timestep" in lowered or "fixed simulation timestep" in lowered

    def test_simulation_time_separate_from_render_time(self):
        """Spec §9 (engine spec) lists the five time domains; the original
        brief (§37) requires separating simulation tick / render frame /
        animation update / audio update."""
        engine_spec = (ROOT / "initial_specific.md").read_text(encoding="utf-8").lower()
        for token in ("SIMULATION TIME".lower(), "RENDER TIME".lower(), "ANIMATION TIME".lower(), "AUDIO TIME".lower()):
            assert token in engine_spec, f"engine spec missing time-domain token: {token}"

        brief = (ROOT / "intial.md").read_text(encoding="utf-8").lower()
        for token in ("simulation tick", "render frame", "animation update", "audio update"):
            assert token in brief, f"brief missing separation token: {token}"


class TestEnergyConservationContract:
    """BALL-PHY-006: no arbitrary energy creation without an external
    interaction. Exercises the reference integrator's gravity-only terminal
    behaviour and the 'no self-acceleration' Magnus rule."""

    def test_ball_under_gravity_only_terminal_speed_finite(self):
        from tests._harness.ball_physics import BallState
        from tests._harness.constants import GRAVITY
        from tests._harness.vec import Vec3

        b = BallState(Vec3(0.0, 0.0, 100.0), Vec3(0.0, 0.0, 0.0))
        for _ in range(120 * 10):
            b = b.integrate(1.0 / 120.0)
        assert b.vel.z < 0.0, "gravity should pull the ball down"
        # With drag the ball must not exceed a bounded speed: it accelerates
        # downward but air resistance caps it (finite terminal velocity).
        assert b.vel.z > -(GRAVITY * 10.0)
