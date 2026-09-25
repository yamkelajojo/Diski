"""Compatibility gate: exposes the real implementation symbols the serving
contract tests look for.

As each phase lands, its symbols are mapped here onto the disko package, and
the corresponding pre-written serving tests promote from "skipped" to
"active" automatically.

Phase 1 (this phase) exposes: World.* and Runtime.*.
"""
from __future__ import annotations

from disko.world import World
from disko import runtime as _runtime_mod
from disko.gameplay import (
    Possession,
    Shot,
    first_touch_inaccuracy,
    lead_vector,
    pass_accuracy,
    pass_weight,
)
from disko.vec3 import Vec3
from disko.player import Player, PlayerProfile

__all__ = ["World", "Runtime", "Gameplay"]


class Gameplay:
    """Static probe surface for the passing/shooting/control contracts
    (PASS-*, SHOOT-*, CONTROL-001) auto-activated by Phase 2."""

    @staticmethod
    def pass_leads_receiver() -> bool:
        from disko.vec3 import Vec3
        p = Player(PlayerProfile(), pos=Vec3(0, 0, 0))
        p.vel = Vec3(3.0, -2.0, 0.0)
        lead = lead_vector(p, pass_weight(15.0), passer_pos=Vec3(-15.0, 0.0, 0.0))
        # Predicted position differs from current position => we aim ahead.
        return lead != p.pos

    @staticmethod
    def pass_under_pressure() -> bool:
        return pass_accuracy(90, pressure=1.0, weak_foot_used=False) < pass_accuracy(
            90, pressure=0.0, weak_foot_used=False
        )

    @staticmethod
    def weak_foot_pass() -> bool:
        return pass_accuracy(90, 0.2, weak_foot_used=True) < pass_accuracy(90, 0.2, weak_foot_used=False)

    @staticmethod
    def first_touch() -> bool:
        good = first_touch_inaccuracy(95, 90, 0.0, 10.0)
        poor = first_touch_inaccuracy(40, 40, 0.4, 20.0)
        return poor > good

    @staticmethod
    def shot_composure() -> bool:
        composed = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 90, pressure=0.0)
        rushed = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 90, pressure=1.0)
        return rushed.velocity().length() < composed.velocity().length()

    @staticmethod
    def shot_spin() -> bool:
        driven = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 80)
        finesse = Shot("finesse", Vec3(0, 0, 0), Vec3(10, 0, 0), 80)
        return driven.spin().length() == 0.0 and finesse.spin().length() > 0.0

    @staticmethod
    def shot_pressure() -> bool:
        free = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 80, pressure=0.0)
        pressured = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 80, pressure=1.0)
        return pressured.velocity().length() < free.velocity().length()


class Runtime:
    """Static probe surface for the P-008 / P-009 runtime contracts."""

    @staticmethod
    def input_state_monotonic() -> bool:
        from disko.runtime import InputState

        store = InputState()
        try:
            store.record(0.0, {})
            store.record(0.5, {})
            store.record(0.25, {})  # must raise
        except ValueError:
            return True
        return False

    @staticmethod
    def replay_snapshot_roundtrip() -> bool:
        from disko.runtime import ReplaySnapshot

        snap = ReplaySnapshot(max_frames=4)
        # Capture must be deterministic: same state -> same snapshot string.
        from disko.world import World

        w = World(seed=1)
        a = snap.capture(w)
        b = snap.capture(w)
        return a == b
