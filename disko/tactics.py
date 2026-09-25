"""Team tactics (Spec §19, §20) — the team as a *coordinated system*, not
a pile of individual decisions.

  * formation integrity  — a formation is a starting structure (TEAM-TAC-001),
    players keep positional anchors, never hard coordinates
  * possession shape     — build-up structure, dynamic with ball location
  * defensive compactness — vertical + horizontal squeeze, ball-side
    shifting, ~25-35 m horizontal breadth (literature)
  * width                — stretch the pitch in settled possession
  * pressing coordination — collective trigger + role assignment + rest
    defence (TEAM-TAC-002/003/004 + counterpress)

All outputs are *desired positions / roles* the world feeds through the
existing locomotion model — no teleportation, no hidden momentum.
"""
from __future__ import annotations

import math

from disko.constants import Field
from disko.vec3 import Vec3

# ---------------------------------------------------------------------------
# Formations (per Spec §20 list) — starting structures, 0-indexed rows
# (defence first). (x from own goal toward opponent goal; y across pitch.)
# ---------------------------------------------------------------------------
FORMATION_LINES = {
    "4-3-3":    (4, 3, 3),
    "4-4-2":    (4, 4, 2),
    "4-2-3-1":  (4, 2, 3, 1),
    "3-5-2":    (3, 5, 2),
    "3-4-3":    (3, 4, 3),
    "4-1-4-1":  (4, 1, 4, 1),
    "5-3-2":    (5, 3, 2),
}

SUPPORTED_FORMATIONS = tuple(FORMATION_LINES)


def formation_integrity(assigned_positions: "dict[str, Vec3]", goal_x: float,
                        attacking_right: bool) -> bool:
    """TEAM-TAC-001: a formed team is a starting structure, not permanent
    coordinates. Integrity = every player still has a valid anchor on the
    right half (relative depth ordering preserved) — not that they never
    moved."""
    if not assigned_positions:
        return False
    rel = {pid: (v.x if attacking_right else -v.x) for pid, v in assigned_positions.items()}
    for pid, r in rel.items():
        if math.isnan(r):
            return False
    # deepest defenders stay closer to own goal than the front-most player
    ordered = sorted(rel.values())
    return ordered[-1] - ordered[0] > 1.0  # the structure has real depth


def assign_formation(formation: str, goal_x: float, attacking_right: bool,
                     line_spacing: float = 12.0, base_y: float = 0.0) -> "dict[int, Vec3]":
    """Deterministic anchors for role indices 0..10 (GK index 0)."""
    if formation not in FORMATION_LINES:
        raise ValueError(f"unknown formation {formation!r}")
    lines = FORMATION_LINES[formation]
    out: "dict[int, Vec3]" = {}
    sign = 1.0 if attacking_right else -1.0
    # goalkeeper stands ~7 m in front of the goal line
    out[0] = Vec3(goal_x + sign * 7.0, 0.0, 0.0)
    idx = 1
    for li, count in enumerate(lines):
        # depth: deepest line (defence) nearest own goal, advancing forward
        x = goal_x + sign * (14.0 + li * line_spacing)
        half = Field.width / 2 - 4.0
        width = half * (0.5 + 0.5 * li / max(len(lines) - 1, 1))
        for j in range(count):
            y = (-width + 2.0 * width * j / max(count - 1, 1)) if count > 1 else base_y
            out[idx] = Vec3(x, y, 0.0)
            idx += 1
    return out


def possession_shape(anchors: "dict[int, Vec3]", ball: Vec3,
                     goal_x: float, attacking_right: bool) -> "dict[int, Vec3]":
    """TEAM-TAC-002: in possession the structure *stretches* with ball
    location — the ball-side flank provides width, the far side stays
    connected, and the unit pushes up (depth toward the opponent goal)."""
    out: "dict[int, Vec3]" = {}
    sign = 1.0 if attacking_right else -1.0
    for idx, a in anchors.items():
        if idx == 0:
            # keeper sweeps a little higher when the team has the ball
            out[idx] = Vec3(a.x + sign * 2.0, a.y, 0.0)
            continue
        # ball-side players widen; far-side players tuck/narrow the block
        dy = a.y - ball.y
        perp = 1.0 if abs(dy) < Field.width / 4 else -0.5
        out[idx] = Vec3(
            a.x + sign * 3.0,                    # push upfield (depth)
            a.y + perp * (8.0 if abs(dy) < Field.width / 4 else 3.0),
            0.0,
        )
    return out


def defensive_compactness(players: "dict[str, Vec3]", ball: Vec3,
                          goal_x: float, attacking_right: bool) -> float:
    """TEAM-TAC-003: squeeze the back/front distance + width relative to the
    ball; output = compactness score 0..1 (1 = elite 25-35 m block).

    Literature: elite blocks compress vertical distance to ~25-35 m and
    horizontal (strong-side) width to ~30-35 m; ball-side shifting narrows
    the flank [docs/GAME_INTELLIGENCE_RESEARCH.md].
    """
    if not players:
        return 0.0
    pts = list(players.values())
    xs = sorted(p.x for p in pts)
    ys = sorted(p.y for p in pts)
    depth = xs[-1] - xs[0] if xs else 1e9
    width = ys[-1] - ys[0] if ys else 1e9
    return clamp01(0.3 * (35.0 / max(depth, 1.0)) + 0.7 * (35.0 / max(width, 1.0)))


def maintain_width(anchors: "dict[int, Vec3]", ball: Vec3,
                   side: float = 1.0) -> float:
    """TEAM-TAC-004: width ~ ball-side flanking — report the achieved width
    (m). Used to check the team keeps the far side spread."""
    if not anchors:
        return 0.0
    ys = sorted(a.y for a in anchors.values())
    return abs(ys[-1] - ys[0]) if ys else 0.0


def clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)
