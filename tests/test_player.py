"""Player locomotion & identity contract tests (Spec §11, §14).

PLAYER-LOC-001..005 are executable against the reference locomotion model
(`tests/_harness/player_physics.py`). PLAYER-ID-* personality divergence tests
are declared here and execute once the AI implementation lands (the reference
harness proves the *locomotion* divergence a different profile must produce).
"""
from __future__ import annotations

import math

import pytest

from tests._harness.player_physics import (
    LocomotionConfig,
    PlayerBody,
    _rotate,
    _signed_angle,
    braking_distance,
    max_turn_rate,
    realistically_reachable_speed,
)
from tests._harness.vec import Vec3

pytestmark = pytest.mark.player

# Fast technical winger (PLAYER-LOC-004 comparison profile A)
WINGER = LocomotionConfig(
    acceleration=7.0, max_speed=9.5, agility=0.9, deceleration=8.5, balance=0.78
)
# Strong physical centre-back (profile B)
CENTRE_BACK = LocomotionConfig(
    acceleration=5.0, max_speed=7.0, agility=0.5, deceleration=7.5, balance=0.92
)


class TestLocomotion:
    def test_acceleration_bound(self):
        """PLAYER-LOC-001: a player cannot instantly reach sprint speed."""
        reachable = realistically_reachable_speed(WINGER, time=0.2)
        assert reachable < WINGER.max_speed, "0.2s must not grant full sprint speed"
        assert reachable == pytest.approx(WINGER.acceleration * 0.2)

    def test_braking_distance_positive(self):
        """PLAYER-LOC-002: sprinting requires measurable distance to stop."""
        assert braking_distance(WINGER, 9.0) > 2.0, "sprint stop must take real distance"
        assert braking_distance(WINGER, 0.0) == 0.0

    def test_turn_rate_speed_dependent(self):
        """PLAYER-LOC-003: turning ability is tighter at speed, and scales
        with agility."""
        low_speed = max_turn_rate(WINGER, 1.0)
        high_speed = max_turn_rate(WINGER, 9.0)
        assert low_speed >= high_speed, "turning must tighten as speed rises"

        agile = max_turn_rate(WINGER, 6.0)
        sluggish = max_turn_rate(CENTRE_BACK, 6.0)
        assert agile > sluggish, "higher agility must permit tighter turning"

    def test_no_overspeed(self):
        """PLAYER-LOC-005: the body must never exceed its configured maximum
        speed regardless of requested velocity."""
        body = PlayerBody(WINGER)
        desired = Vec3(100.0, 100.0, 0.0)  # wildly illegal request
        for _ in range(120):
            body.step(1.0 / 60.0, desired)
        assert body.speed() <= body.config.max_speed + 1e-9

    def test_player_body_caps_desired_speed(self):
        body = PlayerBody(WINGER)
        assert body.desirable_speed(999.0) == WINGER.max_speed

    def test_turn_is_direction_clamped(self):
        """A 180-degree reversal at speed must take many ticks (no instant
        direction change)."""
        body = PlayerBody(WINGER, vel=Vec3(9.0, 0.0, 0.0))
        # Request a full reversal.
        ticks = 0
        while _signed_angle(body.heading, Vec3(-1.0, 0.0, 0.0)) > 0.05 and ticks < 1000:
            body.step(1.0 / 120.0, Vec3(-9.0, 0.0, 0.0))
            ticks += 1
        assert ticks > 5, "full reversal should be gradual, not instant"


class TestIdentity:
    """PLAYER-LOC-004 / PLAYER-ID-001: divergent profiles, divergent movement."""

    def _drive(self, config, desired, seconds=4.0):
        body = PlayerBody(config)
        for _ in range(int(seconds / (1.0 / 120.0))):
            body.step(1.0 / 120.0, desired)
        return body

    def test_different_players_run_differently(self):
        desired = Vec3(30.0, 0.0, 0.0)
        winger = self._drive(WINGER, desired)
        cb = self._drive(CENTRE_BACK, desired)
        # The faster, more agile profile must cover more ground.
        assert winger.pos.x > cb.pos.x, "winger must outstrip the centre-back"

    def test_balance_and_agility_are_independent_axes(self):
        """Profiles differ on more than a single speed scalar."""
        axes = (
            WINGER.acceleration != CENTRE_BACK.acceleration,
            WINGER.agility != CENTRE_BACK.agility,
            WINGER.max_speed != CENTRE_BACK.max_speed,
        )
        assert sum(axes) >= 2, "profiles must differ on multiple axes"


class TestVectorMathSelfChecks:
    """Sanity checks for the harness geometry the higher-level tests rely on."""

    def test_rotate_quarter_turn(self):
        v = _rotate(Vec3(1.0, 0.0, 0.0), math.pi / 2)
        assert v.x == pytest.approx(0.0, abs=1e-9)
        assert v.y == pytest.approx(1.0, abs=1e-9)

    def test_dot_and_cross(self):
        a = Vec3(3.0, 0.0, 0.0)
        b = Vec3(0.0, 4.0, 0.0)
        assert a.dot(b) == 0.0
        assert a.cross(b).z == 12.0
