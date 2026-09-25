"""Per-player match moments: distance covered, sprints and zone-occupancy
(the user directive: "see where players were busiest when I dive into match
player stats").

Every AI tick, each player records their current grid cell + speed into a
PlayerMoments accumulator; statistics() then flattens it into a per-player
busiest-zone + distance figure for the match screen.

Zones are the same grid the tactics/zones modules use: lateral (left/central/
right) x longitudinal (own third / middle third / attacking third) — nine
cells — so the match screen speaks the same language as the AI.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from disko.constants import Field

THIRD = Field.length / 6.0
FLANK = Field.width * 0.26

_LAT = ("left", "central", "right")
_LON_RIGHT = ("own third", "middle third", "attacking third")
_LON_LEFT = ("attacking third", "middle third", "own third")


class ZoneMap:
    """The 3x3 grid every player's position maps onto."""

    @staticmethod
    def lateral(y: float) -> int:
        if y < -FLANK:
            return 0
        if y > FLANK:
            return 2
        return 1

    @staticmethod
    def longitudinal(x: float) -> int:
        if x < -THIRD:
            return 0
        if x > THIRD:
            return 2
        return 1

    @staticmethod
    def label(li: int, longi: int, attacking_right: bool = True) -> str:
        lon = (_LON_RIGHT if attacking_right else _LON_LEFT)[longi]
        return f"{_LAT[li]}:{lon}"


@dataclass
class PlayerMoments:
    """Accumulated per-player activity for one match."""

    distance_m: float = 0.0
    sprints: int = 0
    samples: int = 0
    _occ: "dict[tuple[int, int], float]" = field(default_factory=dict)

    SPRINT_SPEED = 7.0     # m/s — high-speed running threshold

    def record(self, pos, speed: float, dt: float, attacking_right: bool) -> None:
        self.distance_m += max(0.0, speed) * dt
        if speed >= self.SPRINT_SPEED:
            self.sprints += 1
        li = ZoneMap.lateral(pos.y)
        longi = ZoneMap.longitudinal(pos.x)
        self._occ[(li, longi)] = self._occ.get((li, longi), 0.0) + dt
        self.samples += 1

    def occupancy(self) -> "dict[str, float]":
        """Seconds of match time spent in each of the nine zones."""
        out = {}
        for (li, longi), secs in self._occ.items():
            out[f"{_LAT[li]}:{_LON_RIGHT[longi]}"] = round(secs, 2)
        return out

    def dominant_zone(self) -> "str | None":
        if not self._occ:
            return None
        (li, longi) = max(self._occ, key=self._occ.get)
        return f"{_LAT[li]}:{_LON_RIGHT[longi]}"


def dominant_zone_name(moments: PlayerMoments) -> "str | None":
    """Where the player was busiest (lat:lon), for stat screens."""
    return moments.dominant_zone()
