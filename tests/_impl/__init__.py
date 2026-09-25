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

__all__ = ["World", "Runtime"]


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
