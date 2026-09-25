"""Pitch-zone awareness (Spec §20, §33; brief: wings mean crossing/curlers;
central means direct shooting; long-range shooting when in front with no
defender in sight; pass for the easier goal when ahead of the defence;
cross-field passes to huge open space).

The pitch is partitioned into LATERAL zones (left / central / right) and
LONGITUDINAL stretches (own third / midfield / final third). The ZONE drives
the playstyle — a flank position biases crossing and the curling (finesse)
finish; central positions bias the direct shot; the policy is a *pure
function of position, game state and an explicit seed* (never which player
stands there).
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field

from disko.constants import Field
from disko.vec3 import Vec3

# flank threshold: outside ±~17.5 m is a wing corridor (68 m wide pitch,
# central corridor ~35 m in the middle)
FLANK_Y = Field.width * 0.26


class Zone(enum.Enum):
    LEFT = "left"
    CENTRAL = "central"
    RIGHT = "right"


class Stretch(enum.Enum):
    OWN_THIRD = "own third"
    MIDFIELD = "midfield"
    FINAL_THIRD = "final third"


def lateral_zone(pos: Vec3) -> Zone:
    """Lateral band from |y|. Pure geometry, exhaustive and symmetric."""
    if abs(pos.y) > FLANK_Y:
        return Zone.LEFT if pos.y < 0 else Zone.RIGHT
    return Zone.CENTRAL


def zone_of(pos: Vec3) -> Zone:
    return lateral_zone(pos)


def x_band(pos: Vec3, attacking_right: bool) -> Stretch:
    """Longitudinal stretch measured toward the team's attacking goal."""
    rel = pos.x if attacking_right else -pos.x
    third = Field.length / 6.0
    if rel < -third:
        return Stretch.OWN_THIRD
    if rel > third:
        return Stretch.FINAL_THIRD
    return Stretch.MIDFIELD


def longitudinal_stretch(pos: Vec3, attacking_right: bool) -> Stretch:
    return x_band(pos, attacking_right)


def penalty_box_distance(pos: Vec3) -> float:
    """Distance from the penalty-area edge line (~16.5 m out). A ball deeper
    into the box is closer to goal — distance shrinks toward 0 at the edge."""
    edge = Field.length / 2 - Field.penalty_area_length
    return abs(abs(pos.x) - edge)


def wing_influence(pos: Vec3) -> float:
    """0..1 — how strongly a position reads as 'wing play' (for cross-field
    targeting: the opposite flank scores high when the near side is congested)."""
    return min(1.0, abs(pos.y) / (Field.width / 2))


# ---------------------------------------------------------------------------
# Policy: zone -> playstyle biases (crossing, curler, shoot, pass, switch)
# ---------------------------------------------------------------------------
@dataclass
class ZonePolicy:
    zone: Zone
    stretch: Stretch
    biases: dict = field(default_factory=dict)


def _seeded_rng(seed: float) -> float:
    x = int((seed % 1.0) * (1 << 53)) or 1
    x = (x * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
    return (x >> 11) / float(1 << 53)


def zone_policy(vec: Vec3, has_ball: bool = True, defenders_near: int = 0,
                advanced: bool = False, attacking_right: bool = True,
                seed: float = 0.5) -> ZonePolicy:
    """The playstyle bias induced by the zone this player occupies.

    * WING (in a crossing stretch) -> cross + curler (finesse from wide)
    * CENTRAL -> direct 'shoot' bias
    * In front of the defence with no defender in sight -> long-range shot
    * A defender in sight when ahead -> pass (the easier goal)
    The `seed` lets the engine fold its match RNG in; default is fully
    deterministic.
    """
    zone = lateral_zone(vec)
    stretch = x_band(vec, attacking_right)
    r = _seeded_rng(seed)
    near_box = abs(vec.x) >= Field.length / 2 - 26.0

    # --- baseline playstyle by zone -------------------------------------
    if zone is Zone.CENTRAL:
        cross, curler, shoot = 0.10, 0.15, 0.30 + (0.35 if advanced else 0.0)
    else:
        cross = 0.30 + (0.25 if stretch in (Stretch.FINAL_THIRD, Stretch.MIDFIELD) else 0.05)
        curler = 0.26 if stretch is Stretch.FINAL_THIRD else 0.18
        shoot = 0.10

    # cross-field: the far flank is the outlet when space opens (brief)
    switch = 0.10 + 0.30 * wing_influence(vec) * (1.0 if not has_ball else 0.5)
    # passing for the easier goal when a defender is in sight and ahead
    pass_bias = 0.24 + (0.18 if defenders_near >= 1 and advanced else 0.0)
    # long-range license: in front, no defender in sight, final third
    if advanced and defenders_near == 0 and near_box and not has_ball:
        pass_bias -= 0.05
    if has_ball and advanced and defenders_near == 0 and not near_box:
        shoot += 0.12         # long-range shooting when clear in front
        cross -= 0.05

    biases = {"cross": cross, "curler": curler, "shoot": shoot,
              "pass": pass_bias, "switch": switch,
              "carry": 0.20, "hold": 0.10 + 0.05 * defenders_near}

    # deterministic micro-jitter so two identical situations are reproducible
    # but the policy is never a hardcoded table
    jitter = 0.03 * (r - 0.5)
    biases = {k: round(max(0.0, v + jitter), 4) for k, v in biases.items()}
    return ZonePolicy(zone=zone, stretch=stretch, biases=biases)
