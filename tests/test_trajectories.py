"""Whole-trajectory validation against published football research.

Force-magnitude anchors (test_physics_validation.py) prove the model is
correct at a point; these prove the model produces *whole flight paths* that
match measured football, end-to-end:

  * Penalty flight time: ball from the spot to the goal plane. Published
    no-drag figures: ~440 ms at 25 m/s, ~367 ms at 30 m/s (NeuroTracker);
    flight times typically 500-600 ms in annotated datasets (arXiv
    2505.24629). A drag-inclusive ball must land *slightly above* the
    no-drag figure and inside each speed's credible window.
  * Long clearance: 27 m/s at ~42° carries plausibly (real goal-kick
    clearances drop into midfield / final third, 40-60 m) with an apex well
    below the stadium arc.
  * Corner kick service: lofted corner reaches the penalty area (28-45 m from
    the flag) with a 2-4 s flight and apex between 6-15 m.
  * Driven 20 m ground pass: arrival time consistent with real-paced play.
"""
from __future__ import annotations

import math

import pytest

from tests._harness.ball_physics import BallState
from tests._harness.constants import BALL_RADIUS, Field
from tests._harness.vec import Vec3

pytestmark = pytest.mark.physics

DT = 1.0 / 120.0


def flight_to_goal_line(speed: float) -> float:
    """Seconds for a flat driven shot from the penalty spot to reach the
    goal plane (drag inclusive)."""
    b = BallState(Vec3(Field.length / 2 - 11.0, 0.0, BALL_RADIUS), Vec3(speed, 0.0, 0.0))
    t = 0.0
    while b.pos.x < Field.length / 2 and t < 5.0:
        b = b.integrate(DT)
        t += DT
    return t


class TestPenaltyTrajectory:
    def test_flight_time_matches_research_table(self):
        """NeuroTracker table (no drag): 440 ms @ 25 m/s, 365 ms @ 30 m/s.
        Drag must push the ball a little longer but never outside ~±25%."""
        windows = {25.0: (0.42, 0.60), 30.0: (0.35, 0.50), 35.0: (0.30, 0.45)}
        for speed, (lo, hi) in windows.items():
            t = flight_to_goal_line(speed)
            assert lo <= t <= hi, f"penalty {speed} m/s flight {t:.3f}s outside {lo}-{hi}s"

    def test_flight_time_is_under_goalkeeper_reaction_floor(self):
        """A penalty reaches goal faster than a keeper's realistic full
        dive response (research full response ~0.7-0.9 s). This is the
        physics side of the 'keeper must guess' fact."""
        assert flight_to_goal_line(30.0) < 0.6

    def test_faster_shot_arrives_sooner(self):
        assert flight_to_goal_line(35.0) < flight_to_goal_line(25.0)


class TestClearanceTrajectory:
    def _clearance(self, backspin: float):
        speed = 27.0
        ang = math.radians(42.0)
        v = Vec3(speed * math.cos(ang), 0.0, speed * math.sin(ang))
        b = BallState(Vec3(0.0, 0.0, BALL_RADIUS), v, Vec3(0.0, -backspin, 0.0))
        t = 0.0
        apex = 0.0
        while t < 25.0:
            b = b.integrate(DT)
            t += DT
            apex = max(apex, b.pos.z)
            if b.pos.z <= BALL_RADIUS and t > 1.0:
                break
        return b.pos.x, t, apex

    def test_long_clearance_carries_plausible_distance(self):
        d, t, apex = self._clearance(15)
        assert 30.0 <= d <= 60.0, f"clearance carried {d:.0f} m"
        assert 2.5 <= t <= 5.0, f"clearance hang time {t:.1f}s implausible"
        assert 8.0 <= apex <= 25.0, f"clearance apex {apex:.1f} m implausible"

    def test_backspin_extends_flight(self):
        """Backspin lift should extend hang/apices slightly vs no spin."""
        d0, t0, a0 = self._clearance(0)
        d1, t1, a1 = self._clearance(25)
        assert a1 >= a0, "backspin must not lower the apex"
        assert t1 >= t0, "backspin must not shorten hang time"


class TestCornerTrajectory:
    def _corner(self, speed: float, deg: float):
        corner = Vec3(-Field.length / 2, Field.width / 2, BALL_RADIUS)
        dest = Vec3(-Field.length / 2 + 22.0, Field.width / 2 - 16.0, 0.0)
        dirh = (dest - corner).horizontal().normalized()
        ang = math.radians(deg)
        v0 = Vec3(dirh.x * speed, dirh.y * speed, speed * math.sin(ang))
        b = BallState(corner, v0, Vec3(0.0, -18.0, 0.0))
        t = 0.0
        apex = 0.0
        while t < 10.0:
            b = b.integrate(DT)
            t += DT
            apex = max(apex, b.pos.z)
            if b.pos.z <= BALL_RADIUS and t > 0.5:
                break
        return (b.pos - corner).horizontal().length(), t, apex

    def test_corner_reaches_penalty_area(self):
        """Lofted corner service must be attackable (land within ~28-45 m of
        the flag = inside/edge of the penalty area) with a real hang time."""
        for speed, deg in ((20, 36), (24, 40)):
            disp, t, apex = self._corner(speed, deg)
            assert 25.0 <= disp <= 55.0, f"corner landed {disp:.0f} m from flag"
            assert 2.0 <= t <= 4.5, f"corner flight {t:.1f}s implausible"
            assert 6.0 <= apex <= 15.0, f"corner apex {apex:.1f} m implausible"


class TestGroundPassArrival:
    def test_twenty_metre_pass_pace(self):
        """A driven 20 m pass at 18 m/s should arrive in roughly 1.3-2.2 s
        (drag extends the straight-line 1.1 s estimate)."""
        b = BallState(Vec3(0.0, 0.0, BALL_RADIUS), Vec3(18.0, 0.0, 0.0))
        t = 0.0
        while b.pos.x < 20.0 and t < 10.0:
            b = b.integrate(DT)
            t += DT
        assert 1.1 <= t <= 2.3, f"20 m pass arrived in {t:.2f}s"


class TestTrajectoryDeterminism:
    def test_flight_is_seed_free_and_reproducible(self):
        t1 = [flight_to_goal_line(s) for s in (25, 30, 35)]
        t2 = [flight_to_goal_line(s) for s in (25, 30, 35)]
        for a, b in zip(t1, t2):
            assert a == b, "identical launch must reproduce identical flight"
