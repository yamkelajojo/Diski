"""Deterministic simulation-lab runner (Spec §46, §47, §49; Phase 0 exit).

Runs seeded, headless football scenarios against the reference physics +
pitch rules and reports measured outputs. All randomness flows from the
scenario seed; identical (scenario, seed, inputs) => identical results
(SIM-001). This is the first half of Phase 0's required *deterministic
scenario runner*; once the engine's simulation core lands it is replaced or
backed by the implementation-level runner.

Design contract (from Spec §46):
    every scenario declares seed, starting state, participants, tactical
    context, measured outputs and pass criteria.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from tests._harness.ball_physics import BallState
from tests._harness.constants import BALL_RADIUS, Field
from tests._harness.vec import Vec3

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"
DT = 1.0 / 120.0


# ---------------------------------------------------------------------------
# Free scenario functions (truth table: physics + geometry only)
# ---------------------------------------------------------------------------
def scenario_penalty(seed: int, speed: float = 27.0, y: float = 0.0, z: float = BALL_RADIUS) -> dict:
    """Penalty kick from the spot; reports flight time and on-target/goal."""
    rng = random.Random(seed)
    vy = rng.uniform(-1.5, 1.5)
    vz = rng.uniform(0.0, 1.0)
    b = BallState(Vec3(Field.length / 2 - 11.0, y, z), Vec3(speed, vy, vz))
    t = 0.0
    while b.pos.x < Field.length / 2 and t < 5.0:
        b = b.integrate(DT)
        t += DT
    crossed = b.pos.x >= Field.length / 2
    on_target = False
    goal = False
    if crossed:
        on_target = abs(b.pos.y) <= Field.goal_width / 2
        goal = on_target and b.pos.z <= Field.goal_height
    return {"flight_time_s": t, "crossed_line": crossed, "on_target": on_target, "goal": goal}


def scenario_ground_pass(seed: int, speed: float = 14.0, surface: str = "dry_professional") -> dict:
    """Driven ground pass; reports roll distance until stop."""
    rng = random.Random(seed)
    angle = rng.uniform(-math.radians(5), math.radians(5))
    b = BallState(Vec3(0.0, 0.0, BALL_RADIUS), Vec3(speed * math.cos(angle), 0.0, 0.0))
    x0 = b.pos.x
    t = 0.0
    while b.vel.horizontal_speed() > 0.05 and t < 120.0:
        b = b.integrate(DT, surface)
        t += DT
    return {"roll_distance_m": b.pos.x - x0, "roll_time_s": t}


def scenario_corner(seed: int, speed: float = 22.0, deg: float = 38.0) -> dict:
    """Lofted corner; reports hang time, apex and landing displacement."""
    rng = random.Random(seed)
    corner = Vec3(-Field.length / 2, Field.width / 2, BALL_RADIUS)
    dest = Vec3(-Field.length / 2 + 22.0, Field.width / 2 - 16.0, 0.0)
    dirh = (dest - corner).horizontal().normalized()
    ang = math.radians(deg + rng.uniform(-2.0, 2.0))
    v0 = Vec3(dirh.x * speed, dirh.y * speed, speed * math.sin(ang))
    b = BallState(corner, v0, Vec3(0.0, -18.0, 0.0))
    t = 0.0
    apex = 0.0
    while t < 10.0:
        b = b.integrate(DT)
        t += DT
        apex = max(apex, b.pos.z)
        if b.pos.z <= BALL_RADIUS and t > 0.5:
            break
    return {"flight_time_s": t, "apex_m": apex,
            "landing_disp_m": (b.pos - corner).horizontal().length()}


def scenario_shot(seed: int, distance_out: float = 22.5, speed: float = 22.0) -> dict:
    """Open-play shot; reports whether geometry alone beats a real keeper line."""
    rng = random.Random(seed)
    y = rng.uniform(-8.0, 8.0)
    vz = rng.uniform(0.0, 4.0)
    start_x = Field.length / 2 - distance_out
    b = BallState(Vec3(start_x, y, 0.4), Vec3(speed, 0.0, vz))
    t = 0.0
    while b.pos.x < Field.length / 2 and b.pos.x > start_x - 10.0 and t < 4.0:
        b = b.integrate(DT)
        t += DT
    on_target = False
    goal = False
    if b.pos.x >= Field.length / 2:
        on_target = abs(b.pos.y) <= Field.goal_width / 2
        goal = on_target and b.pos.z <= Field.goal_height
    return {"on_target": on_target, "goal": goal}


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------
def _scenario_clearance(seed: int, backspin: float = 15.0) -> dict:
    """Long keeper clearance; reports carry distance / hang time / apex."""
    rng = random.Random(seed)
    ang = math.radians(42.0 + rng.uniform(-2.0, 2.0))
    speed = 27.0
    b = BallState(
        Vec3(0.0, 0.0, BALL_RADIUS),
        Vec3(speed * math.cos(ang), 0.0, speed * math.sin(ang)),
        Vec3(0.0, -backspin, 0.0),
    )
    t = 0.0
    apex = 0.0
    while t < 25.0:
        b = b.integrate(DT)
        t += DT
        apex = max(apex, b.pos.z)
        if b.pos.z <= BALL_RADIUS and t > 1.0:
            break
    return {"carry_m": b.pos.x, "hang_time_s": t, "apex_m": apex}


def _scenario_rebound(seed: int, incoming_speed: float = 20.0) -> dict:
    """Rebounded save/parry: ball strikes an assumed goalmouth surface and
    rebounds; reports returned speed (post = inelastic but physical)."""
    rng = random.Random(seed)
    v_in = Vec3(incoming_speed, rng.uniform(-3, 3), rng.uniform(-2, 2))
    n = Vec3(-1.0, 0.0, 0.0)  # goal-line normal
    restitution = 0.5
    vn = v_in.dot(n)
    if vn >= 0.0:
        return {"rebound_speed": v_in.length(), "contact": False}
    v_out = v_in - (1.0 + restitution) * vn * n
    return {"rebound_speed": v_out.length(), "contact": True,
            "tangential_preserved": math.isclose(v_out.y, v_in.y, abs_tol=1e-6)}


SCENARIO_REGISTRY = {
    "penalty": scenario_penalty,
    "ground_pass": scenario_ground_pass,
    "corner": scenario_corner,
    "shot": scenario_shot,
    "clearance": _scenario_clearance,
    "rebound": _scenario_rebound,
}


def run_scenario(name: str, seed: int, **overrides) -> dict:
    """Run one scenario; returns a metrics dict (deep-comparable, JSON-safe)."""
    if name not in SCENARIO_REGISTRY:
        raise KeyError(f"unknown scenario {name!r}")
    result = SCENARIO_REGISTRY[name](seed, **overrides)
    result["scenario"] = name
    result["seed"] = seed
    return result


def batch(scenario: str, seeds, **overrides) -> "list[dict]":
    return [run_scenario(scenario, int(s), **overrides) for s in seeds]
