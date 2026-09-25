"""Dependency-free deterministic test harness for Disko.

Everything in this package must be pure Python (stdlib only) so the suite runs
identically on:

* the developer's Windows 10/11 x64 target machine, and
* any CI / sandbox Linux environment.

The harness models the *contracts* the engine must honour (S.I.-unit ball and
player physics, energy conservation, determinism, spatial partitioning, caching,
and the data-driven registry schema). It is the reference checker; the real
engine implementation must at minimum match its numerical contracts.
"""
from tests._harness.vec import Vec3  # noqa: F401
from tests._harness.constants import (  # noqa: F401
    ROOT,
    AIR_DENSITY,
    BALL_MASS,
    BALL_RADIUS,
    GRAVITY,
    Field,
    Surface,
    SURFACES,
    DEFAULT_SURFACE,
)
from tests._harness.ball_physics import BallState  # noqa: F401
from tests._harness.player_physics import LocomotionConfig, PlayerBody  # noqa: F401
from tests._harness.stats import mean, rms, mu_sigma  # noqa: F401

__all__ = [
    "ROOT",
    "AIR_DENSITY",
    "BALL_MASS",
    "BALL_RADIUS",
    "GRAVITY",
    "Field",
    "Surface",
    "SURFACES",
    "DEFAULT_SURFACE",
    "Vec3",
    "BallState",
    "LocomotionConfig",
    "PlayerBody",
    "mean",
    "rms",
    "mu_sigma",
]
