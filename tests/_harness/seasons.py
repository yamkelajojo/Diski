"""Deterministic season & foliage model (user-requested atmosphere detail).

Autumn/village detail, made *physical* (user decision): falling leaves and
leaf litter interact with play:

* falling leaves are a deterministic per-seed particle schedule;
* settled litter forms a thin layer that reduces rolling friction (the ball
  skids/slides further and deviates laterally — same physics chain as wet);
* wet leaves reduce grip further (slip before grip bites);
* litter disperses when the ball rolls through or a player runs over it.

All quantities are deterministic; same (seed, season, environment) reproduces
the same leaf field (SIM-001).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass


class Season:
    SPRING = "spring"
    SUMMER = "summer"
    AUTUMN = "autumn"
    WINTER = "winter"

    ALL = (SPRING, SUMMER, AUTUMN, WINTER)

    @staticmethod
    def decode(value: str) -> str:
        value = value.lower()
        assert value in Season.ALL, value
        return value


@dataclass(frozen=True)
class Foliage:
    """Per-season foliage behaviour for a given environment class."""

    falling_rate: float       # leaves per second per tree cluster (0 = bare/green)
    litter_factor: float      # 0..1 -> how much settled litter reduces grip
    wet_leaves: bool          # whether rain makes the litter slicker

    @property
    def has_falling_leaves(self) -> bool:
        return self.falling_rate > 0.0


def foliage_for(season: str, environment_class: str, raining: bool = False) -> Foliage:
    """Foliage lookup: rural/suburban grounds are surrounded by trees; a
    professional stadium has almost none. Autumn = leaf fall."""
    season = Season.decode(season)
    trees = {"rural": 1.0, "suburban": 0.55, "professional": 0.08}[environment_class]

    if season == Season.AUTUMN:
        falling = 2.6 * trees
        litter = 0.30 * trees
    elif season == Season.WINTER:
        falling = 0.0
        litter = 0.12 * trees  # residual winter litter
    elif season == Season.SPRING:
        falling = 0.3 * trees
        litter = 0.02 * trees
    else:  # summer
        falling = 0.0
        litter = 0.0
    return Foliage(
        falling_rate=round(falling, 3),
        litter_factor=round(litter, 3),
        wet_leaves=raining,
    )


def litter_rolling_modifier(foliage: Foliage) -> dict:
    """Convert foliage litter into ball-rolling modifiers (physics chain).

    litter reduces grip => the effective rolling deceleration drops and a
    deterministic lateral drift is introduced. Wet leaves magnify the effect.
    """
    grip_loss = foliage.litter_factor
    if foliage.wet_leaves:
        grip_loss *= 1.6
    return {
        "rolling_decel_scale": max(1.0 - grip_loss, 0.25),
        "lateral_drift_magnitude": grip_loss * 0.9,  # m/s^2 of lateral noise ceiling
    }


class LeafSystem:
    """Deterministic falling/settling leaf field.

    Leaves spawn on a seeded schedule and settle around a coarse set of
    clusters (typical trees). The ball/players disperse settled litter when
    they pass within a radius.
    """

    def __init__(self, seed: int, foliage: Foliage, cluster_points=None):
        self.seed = seed
        self.foliage = foliage
        self.rng = random.Random(seed)
        if cluster_points is None:
            cluster_points = [(10.0, 40.0), (-20.0, -35.0), (45.0, 20.0)]
        self.clusters = list(cluster_points)
        self._settled = 0.0  # conservative mass proxy of settled litter

    def tick(self, dt: float) -> float:
        """Advance leaf-fall; return the number of leaves spawned this tick."""
        if not self.foliage.has_falling_leaves:
            return 0.0
        expected = self.foliage.falling_rate * dt * len(self.clusters)
        # Poisson-style deterministic rounding with fractional carry.
        self._carry = getattr(self, "_carry", 0.0) + expected
        spawned = math.floor(self._carry + self.rng.random() * 0.5)
        self._carry = max(self._carry - spawned, 0.0)
        self._settled += spawned * 0.001
        return float(spawned)

    def settled_litter(self) -> float:
        """Monotone-increasing litter proxy (dimensionless density)."""
        return self._settled

    def disperse_at(self, x, y, radius=1.0) -> float:
        """A ball/player at (x,y) scatters settled litter in `radius`."""
        for cx, cy in self.clusters:
            if math.hypot(cx - x, cy - y) < radius + 2.0:
                cleared = min(self._settled, 0.05)
                self._settled -= cleared
                return cleared
        return 0.0
