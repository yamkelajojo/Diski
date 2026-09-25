"""Disko — simulation-first 3D football simulator (Phase 1 core).

Phase 1 directory scope (Spec §62): pitch + players + ball + physics +
movement + collision + basic camera. This package is the pure-Python,
deterministic simulation core; the rendered engine build later re-uses these
numerical contracts.

Public surface:
    Vec3, Field, Surface, SURFACES, DEFAULT_SURFACE, drag_coefficient,
    Ball, PlayerProfile, Player, World, Camera, BroadcastCamera, FollowCamera,
    runtime (input-state + replay-snapshot contracts)
"""
from disko.vec3 import Vec3
from disko.constants import (
    AIR_DENSITY,
    BALL_CROSS_SECTION,
    BALL_MASS,
    BALL_RADIUS,
    DEFAULT_SURFACE,
    GRAVITY,
    Field,
    Surface,
    SURFACES,
    drag_coefficient,
)
from disko.ball import Ball
from disko.player import Player, PlayerProfile
from disko.world import World
from disko.camera import BroadcastCamera, Camera, FollowCamera
from disko import runtime
from disko import constants

__all__ = [
    "Vec3",
    "Field",
    "Surface",
    "SURFACES",
    "DEFAULT_SURFACE",
    "drag_coefficient",
    "AIR_DENSITY",
    "BALL_MASS",
    "BALL_RADIUS",
    "BALL_CROSS_SECTION",
    "GRAVITY",
    "Ball",
    "PlayerProfile",
    "Player",
    "World",
    "Camera",
    "BroadcastCamera",
    "FollowCamera",
    "runtime",
    "constants",
]
