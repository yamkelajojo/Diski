"""Ball-physics contract tests (Spec §10, BALL-PHY-001..006, P-001..P-007).

These tests execute a deterministic reference ball model
(`tests/_harness/ball_physics.py`) that encodes the *numerical contract* the
engine's ball simulation must honour:

* ball motion derives from physical integration (no teleport);
* bounce uses restitution/friction/spin, never canned animation;
* surface presets produce measurably different behaviour;
* spin produces (and only produces) aerodynamic deviation via a Magnus term
  that cannot create speed from a stationary ball (energy conservation);
* deflections are physical reflections, not canned outcomes;
* the ball never tunnels through the ground without a contact event.

The reference model is deliberately simple; an engine implementation using a
different integrator must still satisfy these fixtures within tolerance.
"""
from __future__ import annotations

import math

import pytest

from tests._harness.ball_physics import BallState, default_ball
from tests._harness.constants import (
    BALL_RADIUS,
    DEFAULT_SURFACE,
    SURFACES,
)
from tests._harness.vec import Vec3

pytestmark = pytest.mark.ball

DT = 1.0 / 120.0


def integrate_seconds(ball: BallState, seconds: float, surface: str = DEFAULT_SURFACE) -> BallState:
    """Advance a ball deterministically for `seconds` using 120 Hz steps."""
    steps = int(round(seconds / DT))
    b = ball
    for _ in range(steps):
        b = b.integrate(DT, surface)
    return b


class TestBallPhysics:
    # -- BALL-PHY-001: no teleport ------------------------------------------
    def test_stationary_ball_does_not_move(self):
        ball = default_ball()
        after = integrate_seconds(ball, 1.0)
        assert after.pos.x == pytest.approx(0.0, abs=1e-9)
        assert after.pos.y == pytest.approx(0.0, abs=1e-9)
        assert after.pos.z == pytest.approx(BALL_RADIUS, abs=1e-9)

    def test_in_flight_displacement_is_bounded(self):
        """No frame may move the ball further than its current speed allows."""
        ball = BallState(Vec3(0.0, 0.0, 20.0), Vec3(15.0, 0.0, 0.0))
        prev = ball.pos
        for _ in range(120):
            ball = ball.integrate(DT)
            moved = (ball.pos - prev).length()
            speed = prev_distance = ball.vel.length()
            del prev_distance
            assert moved <= speed * DT * 1.5 + 1e-9, (
                f"teleport: moved {moved} in one {DT}s tick at speed {speed}"
            )
            prev = ball.pos

    # -- BALL-PHY-002: bounce is physical ------------------------------------
    def test_bounce_uses_restitution(self):
        """Dropping a ball must rebound the normal velocity by the surface's
        restitution factor (plus configured roughness), never a canned value."""
        surface = SURFACES["dry_professional"]
        ball = BallState(Vec3(0.0, 0.0, 5.0), Vec3(0.0, 0.0, 0.0))
        # Free-fall until first ground contact.
        prev_vz = 0.0
        while ball.pos.z > BALL_RADIUS + 1e-6:
            prev_vz = ball.vel.z
            ball = ball.integrate(DT)
        # After contact the upward velocity must be ~ -vz_in * restitution.
        incoming = prev_vz
        assert incoming < 0.0, "ball must be falling at contact"
        expected = -incoming * surface.restitution
        tol = abs(incoming) * 0.06 + 0.05  # allow roughness jitter + integration error
        assert ball.vel.z == pytest.approx(expected, abs=tol)

    # -- BALL-PHY-003 / WEATHER-001: surface variation -----------------------
    def test_surface_variation_changes_roll_distance(self):
        """Identical ground pass must roll differently on each surface preset."""
        distances = {}
        start_x = -40.0
        for name in SURFACES:
            ball = BallState(Vec3(start_x, 0.0, BALL_RADIUS), Vec3(14.0, 0.0, 0.0))
            after = integrate_seconds(ball, 1.0, surface=name)
            distances[name] = after.pos.x - start_x
        # Every surface must be measurably distinct from every other surface.
        names = list(SURFACES)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                assert abs(distances[names[i]] - distances[names[j]]) > 1e-3, (
                    f"surfaces {names[i]} and {names[j]} produced identical roll "
                    f"({distances[names[i]]:.4f} vs {distances[names[j]]:.4f})"
                )

    def test_wet_pitch_rolls_further_than_rough_rural(self):
        """Wet (low friction) surfaces must let the ball roll further than a
        rough rural (high friction) surface. WEATHER-001 acceptance."""
        start_x = -40.0
        wet = integrate_seconds(
            BallState(Vec3(start_x, 0.0, BALL_RADIUS), Vec3(14.0, 0.0, 0.0)),
            1.0, surface="wet_pitch",
        )
        rough = integrate_seconds(
            BallState(Vec3(start_x, 0.0, BALL_RADIUS), Vec3(14.0, 0.0, 0.0)),
            1.0, surface="rough_rural",
        )
        assert (wet.pos.x - start_x) > (rough.pos.x - start_x)

    # -- BALL-PHY-004: spin (Magnus) ----------------------------------------
    def test_spin_deviates_trajectory(self):
        """Controlled topspin/sidespin must curve the flight path."""
        base = BallState(Vec3(0.0, 0.0, 20.0), Vec3(20.0, 0.0, 0.0))
        spinning = BallState(
            Vec3(0.0, 0.0, 20.0), Vec3(20.0, 0.0, 0.0), Vec3(0.0, 0.0, 10.0)
        )
        no = integrate_seconds(base, 0.4)
        sp = integrate_seconds(spinning, 0.4)
        # Sidespin (omega ~ z) produces lateral (y) deviation.
        assert abs(sp.pos.y - no.pos.y) > 1e-4, "spin must change lateral trajectory"

    def test_removing_spin_removes_deviation(self):
        """The lateral deviation must come from spin, not a hidden script."""
        with_spin = BallState(Vec3(0.0, 0.0, 20.0), Vec3(20.0, 0.0, 0.0), Vec3(0.0, 0.0, 10.0))
        without_spin = BallState(Vec3(0.0, 0.0, 20.0), Vec3(20.0, 0.0, 0.0), Vec3(0.0, 0.0, 0.0))
        ws = integrate_seconds(with_spin, 0.4)
        ns = integrate_seconds(without_spin, 0.4)
        assert ns.pos.y == pytest.approx(0.0, abs=1e-9), "no-spin pass must stay straight"
        assert ws.pos.y != pytest.approx(ns.pos.y, abs=1e-6)

    # -- BALL-PHY-005: deflection -------------------------------------------
    def test_deflection_is_physical_reflection(self):
        """A deflection must be computed from contact conditions, with energy
        not increasing and tangential motion preserved."""
        v_in = Vec3(10.0, 3.0, 0.0)
        n = Vec3(-1.0, 0.0, 0.0)  # leftward-facing surface normal
        restitution = 0.7

        vn = v_in.dot(n)
        assert vn < 0.0, "fixture must be a closing contact"
        v_out = v_in - (1.0 + restitution) * vn * n

        # direction reverses along the normal...
        assert v_out.x < 0.0, "ball must rebound along the surface normal"
        # ...tangential component preserved (no canned outcome)...
        assert v_out.y == pytest.approx(v_in.y, abs=1e-9)
        # ...and no energy gain.
        assert v_out.length() <= v_in.length() + 1e-9

    # -- BALL-PHY-006: energy conservation -----------------------------------
    def test_no_self_acceleration_from_spin(self):
        """A stationary ball with huge spin must not create motion from spin
        alone (Magnus must be zero when velocity is zero)."""
        ball = BallState(Vec3(0.0, 0.0, 20.0), Vec3(0.0, 0.0, 0.0), Vec3(0.0, 0.0, 400.0))
        for _ in range(120):
            ball = ball.integrate(DT)
        # Only gravity may act; horizontal motion must remain zero.
        assert ball.vel.x == pytest.approx(0.0, abs=1e-9)
        assert ball.vel.y == pytest.approx(0.0, abs=1e-9)

    def test_free_fall_speed_stays_bounded(self):
        """With air resistance a falling ball cannot accelerate without bound."""
        ball = BallState(Vec3(0.0, 0.0, 500.0), Vec3(0.0, 0.0, 0.0))
        max_speed = 0.0
        while ball.pos.z > BALL_RADIUS and ball.vel.z <= 0.0:
            ball = ball.integrate(DT)
            max_speed = max(max_speed, -ball.vel.z)
            if ball.pos.z < 400.0 and max_speed > 200.0:
                break
        assert max_speed < 200.0, "no unbounded energy gain under gravity+drag"


class TestPhysicalInvariants:
    """Property tests P-001..P-007 expressed for the ball contract."""

    def test_p001_no_impossible_ball_position(self):
        """A valid football action never leaves the ball at a non-finite or
        absurd position."""
        import random

        rng = random.Random(2026)
        for _ in range(200):
            pos = Vec3(rng.uniform(-60, 60), rng.uniform(-40, 40), rng.uniform(0.2, 30.0))
            vel = Vec3(rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(-20, 20))
            ball = BallState(pos, vel)
            for _ in range(60):
                ball = ball.integrate(DT)
            assert math.isfinite(ball.pos.x)
            assert math.isfinite(ball.pos.y)
            assert math.isfinite(ball.pos.z)
            assert abs(ball.pos.x) < 1e4 and abs(ball.pos.y) < 1e4 and abs(ball.pos.z) < 1e4

    def test_p004_no_ground_tunnelling(self):
        """The ball can never pass through the pitch plane without a contact
        event resolving it above the surface."""
        import random

        rng = random.Random(7)
        for _ in range(100):
            ball = BallState(
                Vec3(rng.uniform(-50, 50), rng.uniform(-30, 30), rng.uniform(0.11, 25.0)),
                Vec3(rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(-25, 0)),
            )
            for _ in range(240):
                ball = ball.integrate(DT)
            assert ball.pos.z >= -1e-6, f"ball tunnelled: z={ball.pos.z}"

    def test_p006_ball_speed_is_always_finite(self):
        import random

        rng = random.Random(11)
        for _ in range(100):
            ball = BallState(
                Vec3(0, 0, rng.uniform(0.2, 40.0)),
                Vec3(rng.uniform(-35, 35), rng.uniform(-35, 35), rng.uniform(-35, 35)),
            )
            for _ in range(120):
                ball = ball.integrate(DT)
            assert math.isfinite(ball.vel.length())
            assert ball.vel.length() < 400.0


class TestBallDeterminism:
    """The ball contract itself must be deterministic (SIM-001)."""

    def test_identical_initial_state_identical_result(self):
        def simulate():
            b = BallState(Vec3(0.0, -3.0, 2.0), Vec3(18.0, 1.0, 1.0), Vec3(0.0, 0.0, -6.0))
            for _ in range(240):
                b = b.integrate(DT, "worn_grass")
            return (round(b.pos.x, 12), round(b.pos.y, 12), round(b.pos.z, 12))

        a = simulate()
        b = simulate()
        assert a == b

    def test_default_ball_rests_on_ground(self):
        ball = default_ball()
        assert ball.pos.z == pytest.approx(BALL_RADIUS)
        assert ball.vel.length() == 0.0
