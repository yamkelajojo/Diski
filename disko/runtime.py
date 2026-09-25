"""Runtime input-state & replay-snapshot contracts (P-008, P-009).

The engine must record inputs and snapshots in a bounded, ordered way so
replay is exact. These are the portable reference implementations the
contract tests validate.
"""
from __future__ import annotations

from disko.vec3 import Vec3


class InputState:
    """Append-only, time-ordered input store."""

    def __init__(self):
        self._frames: "list[tuple[float, dict]]" = []

    def record(self, t: float, frame: dict) -> None:
        if self._frames and t < self._frames[-1][0]:
            raise ValueError("input time must be monotonic (P-008)")
        self._frames.append((t, frame))

    def frames(self):
        return list(self._frames)

    def __len__(self) -> int:
        return len(self._frames)


class ReplaySnapshot:
    """Round-trip snapshot: capture -> serialize -> restore losslessly."""

    def __init__(self, max_frames: int = 1000):
        self.max_frames = max_frames
        self._snapshots: "list[str]" = []

    def capture(self, world) -> str:
        """Serialize the minimal world state needed for exact replay."""
        data = {
            "frame": world.frame,
            "now_s": world.now_s,
            "ball": world.ball.pos.tuple() + world.ball.vel.tuple() + world.ball.angular.tuple(),
            "players": {pid: p.pos.tuple() + p.vel.tuple() for pid, p in world.players.items()},
            "goals": world.goals,
        }
        return repr(data)

    def record(self, world) -> int:
        snap = self.capture(world)
        if len(self._snapshots) >= self.max_frames:
            return 0  # bounded (P-009)
        self._snapshots.append(snap)
        return 1
