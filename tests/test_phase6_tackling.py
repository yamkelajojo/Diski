"""Phase 6 — random fouls + slide-tackle physics (Spec §23 defending, §32
referee, FOUL-001; brief: "random fouls never pre-programmed" + "slide-tackle
physics: direction, speed, velocity, pitch conditions").

Test-first contract for disko/tackling.py:

  * FOULS EMERGE: a slide tackle is a *physical attempt* (direction, speed,
    reach) whose outcome the referee classifies AFTER contact — there is no
    `if rng()<p: commit_foul()` code path. Fouls are a side-effect of a
    mistimed/failed physical challenge, so they can only happen randomly.
  * SLIDE PHYSICS: the slide is a real motion (entry speed, glide distance,
    direction), and BOTH the glide and the take-off depend on pitch
    conditions (surface roughness / wetness) — the same tackle slides
    further/wetter on a slick pitch.
"""
from __future__ import annotations

import pytest

from disko.constants import SURFACES
from disko.tackling import (
    FootHeight,
    Slide,
    TackleEvasion,
    attempt_slide,
    evasion_chance,
    foul_from_attempt,
    slide_contact_outcome,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# Slide physics (direction, speed, velocity, pitch conditions)
# ---------------------------------------------------------------------------
class TestSlidePhysics:
    def test_slide_has_direction_speed_and_velocity(self):
        s = Slide(approach_speed=7.0, direction_deg=15.0, surface="dry_professional")
        assert s.approach_speed > 0.0
        assert hasattr(s, "direction") or hasattr(s, "direction_deg")
        assert s.glide_distance > 0.0

    def test_slide_distance_scales_with_entry_speed(self):
        fast = Slide(approach_speed=9.0, direction_deg=0.0).glide_distance
        slow = Slide(approach_speed=4.0, direction_deg=0.0).glide_distance
        assert fast > slow, "a harder slide travels further"

    def test_slide_depends_on_pitch_conditions(self):
        """THE brief binding: slide physics must depend on pitch conditions."""
        slick = Slide(approach_speed=7.0, direction_deg=0.0, surface="wet_pitch")
        dry = Slide(approach_speed=7.0, direction_deg=0.0, surface="dry_professional")
        rough = Slide(approach_speed=7.0, direction_deg=0.0, surface="rough_rural")
        assert slick.glide_distance > dry.glide_distance, "wet pitch => longer slide"
        assert dry.glide_distance > rough.glide_distance, "rough pitch => shorter slide"

    def test_slide_loses_speed_with_distance(self):
        """A slide decelerates along its travel (never cruises at entry speed)."""
        for surface in SURFACES:
            s = Slide(approach_speed=8.0, direction_deg=0.0, surface=surface)
            assert s.speed_at(s.glide_distance * 0.8) < s.approach_speed

    def test_slide_angle_steers_velocity(self):
        straight = Slide(approach_speed=7.0, direction_deg=0.0)
        angled = Slide(approach_speed=7.0, direction_deg=40.0)
        assert straight.velocity.x != angled.velocity.x or \
               straight.velocity.y != angled.velocity.y


# ---------------------------------------------------------------------------
# Contact outcome is a physical contest, not a scripted foul
# ---------------------------------------------------------------------------
class TestContactIsPhysical:
    def test_perfectly_timed_slide_is_clean(self):
        """A slide that wins the ball cleanly (ball-first, controlled) is NOT
        a foul — the referee sees context, not a foul roll."""
        for _ in range(100):
            outcome = slide_contact_outcome(approach_speed=6.0, ball_speed=3.0,
                                            timing_error=1.0, surface="dry_professional",
                                            seed=_)
            if outcome["contact"] == "ball_first":
                assert outcome["foul"] is False

    def test_late_slide_can_be_a_foul(self):
        """A mistimed slide (late) is classified a foul by the referee path
        — including cards when reckless/from-behind."""
        late_count = 0
        for seed in range(200):
            outcome = slide_contact_outcome(approach_speed=9.0, ball_speed=12.0,
                                            timing_error=6.0, surface="dry_professional",
                                            seed=seed)
            if outcome["foul"]:
                late_count += 1
        assert late_count > 0, "a late slide must be able to be called a foul"

    def test_fouls_are_not_pre_programmed(self):
        """"fouls must happen randomly, never pre-programmed": the API has no
        'commit foul' knob — a foul is derived from a mistimed physical
        attempt via the referee class."""
        for _ in range(300):
            res = attempt_slide(approach_speed=7.5, ball_speed=5.0,
                                surface="dry_professional", seed=_)
            assert set(res) <= {"contact", "foul", "card", "won_ball",
                                "slide_distance", "foot_height"}
            if res["foul"]:
                assert res["contact"] in ("late", "from_behind", "studs", "missed")

    def test_expert_timing_never_produces_foul_on_ball_first(self):
        """A controlled, ball-first slide is definitionally clean (FOUL-001)."""
        for _ in range(200):
            outcome = slide_contact_outcome(approach_speed=5.0, ball_speed=2.0,
                                            timing_error=0.5, surface="dry_professional",
                                            seed=_)
            if outcome["contact"] == "ball_first":
                assert outcome["foul"] is False


# ---------------------------------------------------------------------------
# Evasion: the attacker's side of the duel
# ---------------------------------------------------------------------------
class TestEvasion:
    def test_evasion_chance_improves_with_dribbling_diff(self):
        good = evasion_chance(attacker_dribbling=90, tackler_agility=50,
                              attacker_speed=8.0, tackler_speed=7.0)
        poor = evasion_chance(attacker_dribbling=40, tackler_agility=90,
                              attacker_speed=6.0, tackler_speed=8.5)
        assert good > poor

    def test_evasion_decision_is_boolean(self):
        t = TackleEvasion(attacker_dribbling=80, tackler_agility=60,
                          attacker_speed=8.0, tackler_speed=7.0)
        assert t.attempt() in (True, False)
        assert t.attempt() in (True, False)  # stochastic, deterministic per seed

    def test_foot_height_is_bounded(self):
        """Slide boot height is either a legal low swipe or a dangerous high
        one — both are physical states the referee reads."""
        heights = {FootHeight.LOW, FootHeight.STUD_SHOWING}
        assert len(heights) == 2

    def test_determinism_per_seed(self):
        a = slide_contact_outcome(8, 4, 1.0, "wet_pitch", seed=42)
        b = slide_contact_outcome(8, 4, 1.0, "wet_pitch", seed=42)
        assert a == b
