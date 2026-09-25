"""Pitch deformation & contact-physics tests (user detail scope).

* slide/foot/ball impacts leave divots (data events, deterministic, bounded);
* player-player and player-ball contacts conserve momentum and never gain
  energy (DEF-*, P-006 foundations);
* bodies must not interpenetrate (P-002 geometry).
"""
from __future__ import annotations

import math

import pytest

from tests._harness import impl
from tests._harness.pitch_and_contact import (
    ContactBody,
    PitchDeformation,
    contact_impulse,
    squash_and_offset,
)
from tests._harness.vec import Vec3

pytestmark = pytest.mark.physics


class TestPitchDeformation:
    def test_slide_leaves_divot(self):
        p = PitchDeformation()
        d = p.record_slide(10.0, 5.0, intensity=1.0)
        assert d.kind == "slide"
        assert d.depth_cm > 0
        assert p.event_count == 1

    def test_harder_slide_deeper_divot(self):
        p = PitchDeformation()
        soft = p.record_slide(0, 0, 0.3).depth_cm
        hard = p.record_slide(0, 0, 2.0).depth_cm
        assert hard > soft

    def test_events_are_bounded_and_deterministic(self):
        a = PitchDeformation()
        b = PitchDeformation()
        for x in range(10):
            a.record_foot_drag(x, 0, 1.5)
            b.record_foot_drag(x, 0, 1.5)
        assert a.event_count == b.event_count == 10
        assert a.total_wear_cm() == b.total_wear_cm()

    def test_deformation_detectable_in_zone(self):
        p = PitchDeformation()
        p.record_slide(20.0, 12.0, 1.0)
        assert p.has_deformation_in((15, 25, 10, 14))
        assert not p.has_deformation_in((-10, -5, -10, -5))

    def test_wear_registers_for_multiple_kinds(self):
        p = PitchDeformation()
        p.record_slide(0, 0, 1)
        p.record_foot_drag(1, 1, 1)
        p.record_ball_impact(2, 2, 20)
        kinds = {d.kind for d in p.events}
        assert kinds == {"slide", "foot_drag", "ball_impact"}


class TestContactPhysics:
    def test_shoulder_charge_transfers_momentum(self):
        """Player-player contact: momentum conserved, lower-mass body moves
        more, and the collision is inelastic (no energy gain)."""
        a = ContactBody(mass=80.0, velocity=Vec3(4.0, 0, 0), position=Vec3(0, 0, 0))
        b = ContactBody(mass=70.0, velocity=Vec3(-1.0, 0, 0), position=Vec3(0.2, 0, 0))
        a2, b2, j = contact_impulse(a, b)
        total_before = a.mass * a.velocity + b.mass * b.velocity
        total_after = a2.mass * a2.velocity + b2.mass * b2.velocity
        for axis in ("x", "y", "z"):
            assert getattr(total_before, axis) == pytest.approx(getattr(total_after, axis), abs=1e-9)
        assert j > 0.0, "closing contact must produce an impulse"

    def test_contact_never_increases_kinetic_energy(self):
        a = ContactBody(mass=80.0, velocity=Vec3(5.0, 0, 0), position=Vec3(0, 0, 0))
        b = ContactBody(mass=75.0, velocity=Vec3(-2.0, 0, 0), position=Vec3(0.1, 0, 0))
        ke = lambda m, v: 0.5 * m * (v.dot(v))
        before = ke(a.mass, a.velocity) + ke(b.mass, b.velocity)
        a2, b2, _ = contact_impulse(a, b)
        after = ke(a2.mass, a2.velocity) + ke(b2.mass, b2.velocity)
        assert after <= before + 1e-9

    def test_separating_bodies_no_impulse(self):
        a = ContactBody(mass=80.0, velocity=Vec3(3.0, 0, 0), position=Vec3(0, 0, 0))
        b = ContactBody(mass=80.0, velocity=Vec3(4.0, 0, 0), position=Vec3(0.1, 0, 0))
        a2, b2, j = contact_impulse(a, b)
        assert j == 0.0
        assert a2.velocity == a.velocity and b2.velocity == b.velocity


class TestInterpenetration:
    def test_bodies_cannot_overlap_beyond_tolerance(self):
        a = ContactBody(80.0, Vec3(0, 0, 0), Vec3(0, 0, 0))
        b = ContactBody(80.0, Vec3(0, 0, 0), Vec3(0.01, 0, 0))
        assert squash_and_offset(a, b), "0.01 m separation must be caught"

    def test_distinct_bodies_are_fine(self):
        a = ContactBody(80.0, Vec3(0, 0, 0), Vec3(0, 0, 0))
        b = ContactBody(80.0, Vec3(0, 0, 0), Vec3(2.0, 0, 0))
        assert not squash_and_offset(a, b)


class TestContactSpecAnchors:
    def test_duel_collision_terms_documented(self):
        text = impl.spec_text().lower()
        for token in ("shoulder challenge", "strength", "balance", "collisions", "duels"):
            assert token in text, f"missing contact token: {token}"

    @pytest.mark.serving
    def test_slide_tackle_matches_ball_contact(self):
        impl.assert_spec_mentions("tackle")
        impl.require("Gameplay.slide_tackle_contact")

    @pytest.mark.serving
    def test_soft_first_touch_contact(self):
        impl.assert_spec_mentions("first touch", "first-touch")
        impl.require("Gameplay.first_touch_contact")

    @pytest.mark.serving
    def test_divot_rendering_and_audio(self):
        impl.require("Pitch.divot_visual_and_audio")
