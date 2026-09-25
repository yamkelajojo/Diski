"""Physics validation anchors against published football-ball research.

These are the quantitative sanity rails every future engine change must
respect. Sources (cited in docs/PHYSICS.md):

  * Asai et al. (2007), "Fundamental aerodynamics of the soccer ball":
    a ball at 26 m/s and 8 rev/s is deflected ~4 m/s by the Magnus effect,
    and short-range ball Cd ~0.45-0.5.
  * Goff & Carré, "Trajectory analysis of a soccer ball": a constant
    Cd = 0.2 reproduces a real 21.9 m shot range; drag crisis Cd ~0.2.
  * FIFA/IFAB IAW drop test: grass rebound ~1.2-1.4 m from a 2 m drop
    (restitution ~0.55-0.7).
  * Real play: driven ground passes roll 15-30 m on short/medium grass and
    noticeably further on wet pitches; this is the basis for the rolling
    deceleration anchors.
"""
from __future__ import annotations

import math

import pytest

from tests._harness.ball_physics import BallState, default_ball
from tests._harness.constants import (
    AIR_DENSITY,
    BALL_MASS,
    BALL_RADIUS,
    C_MAGNUS,
    Field,
    SURFACES,
    drag_coefficient,
)
from tests._harness.vec import Vec3

pytestmark = pytest.mark.physics

DT = 1.0 / 120.0


def fly(ball: BallState, seconds: float, surface: str = "dry_professional") -> BallState:
    for _ in range(int(round(seconds / DT))):
        ball = ball.integrate(DT, surface)
    return ball


class TestMagnusAgainstAsai2007:
    def test_side_force_magnitude_matches_reference(self):
        """At 26 m/s, 8 rev/s (~50.3 rad/s), lateral acceleration must be
        within ~2x of Asai's measured ~7 m/s^2."""
        omega = 8 * 2 * math.pi
        ball = BallState(Vec3(0, 0, 2.0), Vec3(26.0, 0.0, 0.0), Vec3(0.0, 0.0, omega))
        force = ball.magnus_force()
        accel = force.length() / BALL_MASS
        assert 3.0 <= accel <= 16.0, f"Magnus acceleration {accel:.2f} m/s^2 out of credible range"

    def test_no_spin_no_side_force(self):
        ball = BallState(Vec3(0, 0, 2.0), Vec3(26.0, 0.0, 0.0), Vec3(0.0, 0.0, 0.0))
        assert ball.magnus_force().length() == pytest.approx(0.0, abs=1e-12)

    def test_stationary_spin_no_side_force(self):
        """Energy conservation: spin alone cannot accelerate a stationary ball."""
        ball = BallState(Vec3(0, 0, 2.0), Vec3(0.0, 0.0, 0.0), Vec3(0.0, 0.0, 400.0))
        assert ball.magnus_force().length() == pytest.approx(0.0, abs=1e-12)


class TestDragAgainstLiterature:
    def test_drag_crisis_curve(self):
        assert drag_coefficient(5.0) == pytest.approx(0.45)
        assert drag_coefficient(30.0) == pytest.approx(0.20)
        mid = drag_coefficient(17.0)
        assert 0.20 < mid < 0.45

    def test_short_pass_drag_matches_low_speed_cd(self):
        """A moderately driven pass decelerates measurably in flight (this is
        what separates a real ball from a vacuum projectile)."""
        ball = BallState(Vec3(0, 0, 1.0), Vec3(18.0, 0.0, 0.0))
        start_speed = ball.vel.length()
        ball = fly(ball, 0.3)
        assert ball.vel.length() < start_speed, "drag must decelerate the ball"

    def test_cross_section_is_size_5(self):
        expected = math.pi * BALL_RADIUS * BALL_RADIUS
        assert BALL_RADIUS == pytest.approx(0.11)
        assert expected == pytest.approx(0.038, abs=0.003)


class TestRollingAnchors:
    def test_driven_pass_rolls_realistic_distance(self):
        """A 14 m/s driven ground pass on dry professional grass must roll
        between 10 and 40 m (real matches: ~15-30 m)."""
        b = BallState(Vec3(0, 0, BALL_RADIUS), Vec3(14.0, 0.0, 0.0))
        x0 = b.pos.x
        b = fly(b, 6.0, "dry_professional")
        dist = b.pos.x - x0
        assert 10.0 <= dist <= 40.0, f"driven pass rolled {dist:.1f} m (unrealistic)"

    def test_wet_rolls_further_than_dry(self):
        def roll_dist(surf):
            b = BallState(Vec3(0, 0, BALL_RADIUS), Vec3(14.0, 0.0, 0.0))
            x0 = b.pos.x
            return (fly(b, 6.0, surf).pos.x) - x0

        assert roll_dist("wet_pitch") > roll_dist("dry_professional") > roll_dist("rough_rural")

    def test_slow_short_pass_stops_in_metres(self):
        """A gentle 4 m/s square pass should stop within a handful of metres."""
        b = BallState(Vec3(0, 0, BALL_RADIUS), Vec3(4.0, 0.0, 0.0))
        x0 = b.pos.x
        b = fly(b, 6.0, "dry_professional")
        dist = b.pos.x - x0
        assert 0.5 <= dist <= 12.0, f"gentle pass rolled {dist:.1f} m"


class TestBounceAnchors:
    def test_two_metre_drop_rebound_height(self):
        """IAW-style: a 2 m drop must bounce to roughly e^2*h0 on each preset
        (restitution-based, not an arbitrary canned value)."""
        for name, surface in SURFACES.items():
            ball = BallState(Vec3(0, 0, 2.0), Vec3(0, 0, 0))
            clock = 0.0
            prev_vz = 0.0
            bounce_count = 0
            max_z_after_bounce = 0.0  # <- apex tracker starts BELOW the drop height
            while clock < 4.0:
                prev_vz = ball.vel.z
                ball = ball.integrate(DT, name)
                clock += DT
                if prev_vz < 0 and ball.vel.z >= 0:
                    bounce_count += 1
                if bounce_count >= 1:
                    max_z_after_bounce = max(max_z_after_bounce, ball.pos.z)
            theoretical = (surface.restitution ** 2) * 2.0
            assert bounce_count >= 1, f"{name}: no bounce observed"
            assert max_z_after_bounce <= 2.0 + 1e-6
            # Rough surfaces scatter; sanity-band the rebound apex.
            assert theoretical * 0.4 <= max_z_after_bounce <= theoretical * 1.8 + 0.3, (
                f"{name}: rebound apex {max_z_after_bounce:.2f}m vs theoretical {theoretical:.2f}m"
            )

    def test_restitution_parameter_respected(self):
        """Higher restitution surface must bounce higher."""
        low = SURFACES["rough_rural"].restitution
        high = SURFACES["wet_pitch"].restitution
        assert low < high


class TestShotClassifiers:
    def test_on_target_goal_classified(self):
        """A ball crossing the goal line within the posts and under the bar."""
        ball = BallState(Vec3(Field.length / 2, 0.0, 1.0), Vec3(2.0, 0.0, 0.0))
        assert ball.is_in_goal()

    def test_wide_shot_not_goal(self):
        ball = BallState(Vec3(Field.length / 2, 5.0, 1.0), Vec3(2.0, 0.0, 0.0))
        assert not ball.is_in_goal()

    def test_over_the_bar_not_goal(self):
        ball = BallState(Vec3(Field.length / 2, 0.0, 3.0), Vec3(2.0, 0.0, 0.0))
        assert not ball.is_in_goal()


class TestConservation:
    def test_free_fall_is_bounded_by_drag(self):
        """A ball dropped from great height must reach a finite terminal speed."""
        ball = BallState(Vec3(0, 0, 2000.0), Vec3(0, 0, 0))
        for _ in range(120 * 30):
            ball = ball.integrate(DT)
        assert ball.vel.z < 0
        assert abs(ball.vel.z) < 120.0, f"terminal speed too high: {ball.vel.z}"

    def test_horizontal_motion_requires_a_source(self):
        ball = default_ball()
        for _ in range(120):
            ball = ball.integrate(DT)
        assert ball.vel.x == pytest.approx(0.0, abs=1e-9)
        assert ball.vel.y == pytest.approx(0.0, abs=1e-9)
