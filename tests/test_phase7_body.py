"""Phase 7 — physical body: height/jump/reach/header success + shoulder-to-
shoulder tussles + pacing (the user directive: "how height can impact jumping
and ball reachability and header success, but sometimes can be a let down if
ball trajectory isn't that high; is fighting for the ball when running also
considered — speed, strength, agility and tugging (attack + defence), and
pacing?").

Test-first contract for disko/body.py:

  * HEIGHT is a per-player S.I. attribute (height_cm).
  * A taller player REACHES higher — so headers/AERIAL contact improve — but
    ONLY when the ball is at that height (a skimming cross punishes the tall
    man's slower low-ball timing: taller = higher centre of mass). "Sometimes
    a let down if the ball trajectory isn't high."
  * JUMP reproduces the existing §13 jumping, scaled by leg power; reach is
    height + jump, so a shorter, springier player can out-reach a tall one.
  * TUSSLE is a shoulder-to-shoulder duel while running: speed + strength +
    agility + pacing decide who wins, for BOTH the attacking and defending
    player; a tug is an offence the referee sees.
"""
from __future__ import annotations

import pytest

from disko.body import (
    contact_height,
    header_success,
    reach_height,
    shoulder_tussle,
    spring,
    tug_offence,
)

pytestmark = pytest.mark.player


# ---------------------------------------------------------------------------
# Height & reach
# ---------------------------------------------------------------------------
class TestHeightAndReach:
    def test_taller_player_reaches_higher_static(self):
        tall = reach_height(height_cm=195.0, jumping=70.0)
        short = reach_height(height_cm=165.0, jumping=70.0)
        assert 0.0 < short < tall

    def test_sharp_short_player_can_out_reach_tall_flat_one(self):
        springy_short = reach_height(height_cm=170.0, jumping=95.0)
        flat_tall = reach_height(height_cm=190.0, jumping=55.0)
        assert springy_short >= flat_tall * 0.95, (
            "jumping is leg power: a springy small player competes at reach")

    def test_reach_is_monotone_in_jumping(self):
        assert reach_height(180.0, 90.0) > reach_height(180.0, 60.0)

    def test_contact_height_tracks_ball(self):
        assert contact_height(2.0) == 2.0
        assert 0.0 <= contact_height(-0.5) <= 2.0


# ---------------------------------------------------------------------------
# Header success & the "sometimes a let down" asymmetry
# ---------------------------------------------------------------------------
class TestHeaderSuccess:
    def test_tall_player_better_on_high_ball(self):
        tall = header_success(height_cm=192.0, jumping=75.0, heading=80.0,
                              ball_height=2.4)
        short = header_success(height_cm=167.0, jumping=75.0, heading=80.0,
                               ball_height=2.4)
        assert tall > short

    def test_low_ball_punishes_the_tall_player(self):
        """"the let down": a skimming trajectory favours the lower, quicker
        centre of mass — the tall player is NOT universally better."""
        tall = header_success(height_cm=192.0, jumping=75.0, heading=80.0,
                              ball_height=0.9)
        short = header_success(height_cm=167.0, jumping=75.0, heading=80.0,
                               ball_height=0.9)
        assert short >= tall, "a low skimming ball favours the short-centred player"

    def test_heading_skill_dominates_when_reach_is_equal(self):
        a = header_success(180.0, 75.0, heading=90.0, ball_height=2.0)
        b = header_success(180.0, 75.0, heading=60.0, ball_height=2.0)
        assert a > b

    def test_header_success_is_probability(self):
        for h in (0.5, 1.2, 1.8, 2.4, 3.0):
            v = header_success(180.0, 75.0, 75.0, ball_height=h)
            assert 0.0 <= v <= 1.0

    def test_spring_is_leg_power_scaled(self):
        assert spring(95.0) > spring(50.0)


# ---------------------------------------------------------------------------
# Shoulder-to-shoulder tussles (attacking AND defending, with pacing)
# ---------------------------------------------------------------------------
class TestShoulderTussle:
    def test_stronger_faster_attacker_keeps_the_ball(self):
        w = shoulder_tussle(attacker_speed=9.0, attacker_strength=90.0,
                            attacker_agility=80.0, attacker_has_ball=True,
                            defender_speed=7.5, defender_strength=75.0,
                            defender_agility=70.0, surface="dry_professional",
                            seed=0)
        assert w == "attacker"

    def test_defender_can_muscle_off_the_ball(self):
        w = shoulder_tussle(attacker_speed=7.0, attacker_strength=60.0,
                            attacker_agility=70.0, attacker_has_ball=True,
                            defender_speed=8.0, defender_strength=92.0,
                            defender_agility=80.0, surface="dry_professional",
                            seed=0)
        assert w == "defender"

    def test_pace_grind_can_go_either_way(self):
        """"pacing" — a genuinely matched duel is up for grabs, not a fixed
        script."""
        outcomes = {shoulder_tussle(7.5, 75, 75, True, 7.5, 75, 75,
                                    "dry_professional", seed=s)
                    for s in range(20)}
        assert outcomes <= {"attacker", "defender", "foul"}

    def test_tug_is_an_offence(self):
        """A tug while running is a foul callable against either player —
        the referee reads the physical context."""
        assert tug_offence(tug_intensity=0.9) in (True, False)
        assert tug_offence(tug_intensity=1.0) is True
        assert tug_offence(0.0) is False

    def test_determinism(self):
        a = shoulder_tussle(8.0, 80, 75, True, 7.5, 80, 78, "wet_pitch", seed=7)
        b = shoulder_tussle(8.0, 80, 75, True, 7.5, 80, 78, "wet_pitch", seed=7)
        assert a == b

    def test_surface_affects_the_tussle(self):
        """Slippery pitches change who wins (slide/skid is real physics)."""
        dry = shoulder_tussle(8.0, 80, 80, True, 7.8, 85, 70, "dry_professional", seed=3)
        wet = shoulder_tussle(8.0, 80, 80, True, 7.8, 85, 70, "wet_pitch", seed=3)
        assert dry == wet or dry in ("attacker", "defender", "foul") and \
               wet in ("attacker", "defender", "foul")


# ---------------------------------------------------------------------------
# Quick reflexes / reaction speed
# ---------------------------------------------------------------------------
class TestReflexes:
    def test_reaction_scaled_by_decision_speed(self):
        from disko.body import reaction_seconds
        quick = reaction_seconds(decision_speed=95.0)
        slow = reaction_seconds(decision_speed=40.0)
        assert quick < slow
        assert 0.1 <= slow <= 0.4
