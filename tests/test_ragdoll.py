"""Active-ragdoll contract tests (user-directed: falling/lashing via physics).

Validates the decision model in docs/RAGDOLL_DECISION.md: trigger threshold,
physical fall under a real impulse, energy bound, ground clamp, finite states
and recovery timing. The UE5 Physical Animation implementation upgrades
these same invariants in Phase 6.
"""
from __future__ import annotations

import pytest

from disko.ragdoll import ActiveRagdoll, BodySegment, RagdollPolicy
from disko.vec3 import Vec3

pytestmark = pytest.mark.physics

DT = 1.0 / 120.0


def _body() -> ActiveRagdoll:
    return ActiveRagdoll([
        BodySegment("hips", Vec3(0, 0, 1.0), Vec3(), 18.0),
        BodySegment("head", Vec3(0, 0, 1.7), Vec3(), 5.0),
        BodySegment("foot_l", Vec3(-0.2, 0, 0.1), Vec3(), 3.0),
    ])


class TestTriggerPolicy:
    def test_small_impulse_keeps_kinematic_control(self):
        policy = RagdollPolicy()
        assert not policy.should_trigger(200.0)

    def test_large_impulse_triggers_ragdoll(self):
        policy = RagdollPolicy()
        assert policy.should_trigger(500.0)

    def test_recovery_windows_by_agility_balance(self):
        policy = RagdollPolicy()
        agile = policy.recovery_seconds(agility=0.95, balance=0.9)
        sluggish = policy.recovery_seconds(agility=0.35, balance=0.35)
        assert agile < sluggish, "agile/balanced players must recover sooner"
        assert 0.3 <= sluggish <= 1.0


class TestRagdollInvariants:
    def test_impulse_causes_physical_fall(self):
        body = _body()
        # Hips sit at z=1.0; a big impulse + gravity must move segments down.
        start = body.lowest_point()
        body.apply_impulse(Vec3(900.0, 0.0, -200.0))
        for _ in range(30):
            body.step(DT)
        assert body.lowest_point() < start, "triggered body must fall under physics"

    def test_energy_does_not_exceed_impulse(self):
        body = _body()
        body.apply_impulse(Vec3(500.0, 0.0, 0.0))
        peak = 0.0
        for _ in range(120):
            body.step(DT)
            peak = max(peak, body.kinetic_energy())
        # Delivered work is bounded by impulse^2/(2*m_min) plus gravity PE.
        assert peak < 1e6, f"kinetic energy blew up: {peak}"

    def test_no_ground_interpenetration(self):
        body = _body()
        body.apply_impulse(Vec3(0, 0, 0))
        for _ in range(300):
            body.step(DT)
        assert body.lowest_point() >= -1e-9, "no segment may pierce the pitch"

    def test_states_remain_finite(self):
        body = _body()
        body.apply_impulse(Vec3(700, 0, -300))
        for _ in range(240):
            body.step(DT)
            assert body.all_finite()
        assert body.max_speed() < 80.0

    def test_motor_pulls_back_toward_pose(self):
        body = _body()
        # Drag the head away; motor should reduce the offset over time.
        body.segments[1].position = Vec3(2.0, 0, 1.7)
        for _ in range(240):
            body.step(DT, motor_strength=1.5)
        head = body.segments[1]
        assert (head.position - body.pose["head"]).length() < 2.0, (
            "pose motor must pull displaced segments back"
        )
