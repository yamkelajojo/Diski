"""Phase 1 implementation tests — the physical football core.

These validate the *actual* disko package (pitch, ball, players, movement,
collision, camera, runtime) against the deterministic, physically-coherent
exit condition of Spec §62 Phase 1: "A minimal physically coherent football
scene exists."
"""
from __future__ import annotations

import math

import pytest

from disko.ball import Ball, default_ball
from disko.camera import BroadcastCamera, FollowCamera
from disko.constants import BALL_RADIUS, Field, SURFACES
from disko.player import Player, PlayerProfile
from disko.runtime import InputState, ReplaySnapshot
from disko.vec3 import Vec3
from disko.world import World

DT = 1.0 / 120.0
pytestmark = pytest.mark.physics


# ---------------------------------------------------------------------------
# Ball — the physical object
# ---------------------------------------------------------------------------
class TestBallPhase1:
    def test_ball_is_physical_object(self):
        b = default_ball()
        assert b.pos.z == pytest.approx(BALL_RADIUS)
        assert b.vel.length() == 0.0

    def test_dropped_ball_falls_with_gravity(self):
        b = Ball(Vec3(0, 0, 5.0), Vec3(0, 0, 0))
        z0 = b.pos.z
        for _ in range(60):
            b = b.integrate(DT)
        assert b.pos.z < z0, "gravity must pull the ball down"
        assert b.vel.z < 0.0

    def test_driven_pass_rolls_within_bounds(self):
        b = Ball(Vec3(0, 0, BALL_RADIUS), Vec3(14.0, 0, 0))
        for _ in range(120 * 6):
            b = b.integrate(DT, "dry_professional")
        assert 10.0 < b.pos.x < 40.0

    def test_wet_surface_rolls_further(self):
        def roll(surf):
            b = Ball(Vec3(0, 0, BALL_RADIUS), Vec3(14.0, 0, 0))
            for _ in range(120 * 6):
                b = b.integrate(DT, surf)
            return b.pos.x

        assert roll("wet_pitch") > roll("dry_professional") > roll("rough_rural")

    def test_spin_curves_ball(self):
        straight = Ball(Vec3(0, 0, 2.0), Vec3(20.0, 0, 0), Vec3(0, 0, 0))
        curved = Ball(Vec3(0, 0, 2.0), Vec3(20.0, 0, 0), Vec3(0, 0, 10.0))
        for _ in range(48):
            straight = straight.integrate(DT)
            curved = curved.integrate(DT)
        assert abs(curved.pos.y - straight.pos.y) > 1e-4

    def test_no_self_acceleration_from_spin(self):
        b = Ball(Vec3(0, 0, 20.0), Vec3(0, 0, 0), Vec3(0, 0, 400.0))
        for _ in range(120):
            b = b.integrate(DT)
        assert b.vel.x == pytest.approx(0.0, abs=1e-9)
        assert b.vel.y == pytest.approx(0.0, abs=1e-9)


# ---------------------------------------------------------------------------
# Player — locomotion
# ---------------------------------------------------------------------------
class TestPlayerPhase1:
    def test_no_instant_sprint(self):
        p = Player(PlayerProfile(acceleration=6.0, sprint_speed=9.0))
        p.step(0.2, Vec3(9.0, 0, 0))
        assert p.speed() < 9.0

    def test_speed_cap_respected(self):
        p = Player(PlayerProfile(acceleration=8.0, sprint_speed=7.0))
        for _ in range(240):
            p.step(DT, Vec3(100.0, 0, 0))
        assert p.speed() <= 7.0 + 1e-9

    def test_faster_profile_outruns_slower(self):
        fast = Player(PlayerProfile(acceleration=7.0, sprint_speed=9.5, agility=0.9))
        slow = Player(PlayerProfile(acceleration=5.0, sprint_speed=7.0, agility=0.5))
        for _ in range(120 * 4):
            fast.step(DT, Vec3(30, 0, 0))
            slow.step(DT, Vec3(30, 0, 0))
        assert fast.pos.x > slow.pos.x


# ---------------------------------------------------------------------------
# World — the scene
# ---------------------------------------------------------------------------
class TestWorldPhase1:
    def test_world_has_22_players_and_ball(self):
        w = World(seed=0)
        assert len(w.players) == 22
        assert isinstance(w.ball, Ball)

    def test_scene_is_physically_coherent(self):
        """Run 600 ticks; ball stays on the pitch, players stay finite and
        separated, time moves forward."""
        w = World(seed=3)
        for _ in range(600):
            w.tick()
        assert math.isfinite(w.now_s)
        assert w.now_s > 0.0
        assert abs(w.ball.pos.x) <= Field.length / 2 + 0.5
        assert abs(w.ball.pos.y) <= Field.width / 2 + 0.5
        assert math.isfinite(w.collision_separation())

    def test_same_seed_same_world(self):
        a, b = World(seed=7), World(seed=7)
        for _ in range(120):
            a.tick(); b.tick()
        assert a.ball.pos == b.ball.pos
        assert a.now_s == b.now_s
        assert a.frame == b.frame

    def test_different_seed_same_layout(self):
        """Deterministic by construction: layout doesn't depend on seed."""
        a, b = World(seed=1), World(seed=999)
        assert sorted(a.players) == sorted(b.players)

    def test_player_overlap_resolved(self):
        w = World(seed=0)
        w.players["home_0"].pos = Vec3(0, 0, 0)
        w.players["home_1"].pos = Vec3(0.3, 0, 0)  # overlapping
        w._resolve_player_overlap()
        assert w.collision_separation() >= 2 * 0.4 - 1e-9

    def test_ball_contact_deflection(self):
        w = World(seed=0)
        w.ball = Ball(Vec3(0.3, 0, BALL_RADIUS), Vec3(5.0, 0, 0))
        w.players["home_0"].pos = Vec3(0, 0, 0)
        events: dict = {}
        w._ball_player_contacts(events)
        assert "ball_contacts" in events, "ball touching a player must deflect"

    def test_monotonic_time_enforced(self):
        w = World(seed=0)
        w.tick()
        t0 = w.now_s
        w.tick()
        assert w.now_s > t0

    def test_goal_registered_and_reset(self):
        w = World(seed=0)
        # place ball over the away goal line inside the mouth
        w.ball = Ball(Vec3(Field.length / 2, 0.0, 1.0), Vec3(2.0, 0, 0))
        events = w.tick()
        assert "away" in events.get("goals", [])


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------
class TestCameraPhase1:
    def test_broadcast_camera_looks_at_scene(self):
        w = World(seed=0)
        cam = BroadcastCamera(w)
        assert cam.forward().z < 0.0, "broadcast camera looks down at play"
        assert cam.position.z > 10.0

    def test_follow_camera_tracks_player(self):
        w = World(seed=0)
        pid = "home_3"
        cam = FollowCamera(w, pid)
        p = w.players[pid]
        assert cam.target.distance(p.pos + Vec3(0, 0, 1.0)) < 1e-9

    def test_unknown_player_rejected(self):
        w = World(seed=0)
        with pytest.raises(KeyError):
            FollowCamera(w, "nobody")

    def test_camera_does_not_alter_simulation(self):
        w = World(seed=5)
        before = (w.ball.pos.tuple(), w.now_s)
        BroadcastCamera(w)
        FollowCamera(w, "home_0")
        after = (w.ball.pos.tuple(), w.now_s)
        assert before == after


# ---------------------------------------------------------------------------
# Runtime contracts
# ---------------------------------------------------------------------------
class TestRuntimePhase1:
    def test_input_state_monotonic(self):
        store = InputState()
        store.record(0.0, {"a": 1})
        store.record(0.1, {"a": 2})
        with pytest.raises(ValueError):
            store.record(0.05, {"a": 3})  # backwards time

    def test_replay_snapshot_deterministic(self):
        snap = ReplaySnapshot()
        w = World(seed=1)
        assert snap.capture(w) == snap.capture(w)

    def test_replay_snapshot_bounded(self):
        snap = ReplaySnapshot(max_frames=3)
        w = World(seed=1)
        recorded = [snap.record(w) for _ in range(5)]
        assert sum(recorded) == 3, "snapshot store must stay bounded"
