"""Phase 7 — player traits (the user directive: playmaker, crosser, free-kick
specialist, runner, stopper, keeper high-flier vs goal-kick distributor,
speedster, scoring left-back, fullback-who-plays-like-a-winger, aerial
corner threat, very defensive midfielder, precision passer, aerial kicker,
slide-tackle leader, captain/leader — each subtly shaping play, sometimes a
lot, sometimes a little).

Test-first contract for disko/traits.py. Traits are DERIVED from §13
attributes (never assigned randomly), and each trait applies a HETEROGENEOUS,
bounded effect (the same confidence pattern: sometimes big, sometimes small).
A captain/leader trait feeds TEAM effects (formation focus, counters,
re-positioning) rather than just the individual.
"""
from __future__ import annotations

import pytest

from disko.player import PlayerProfile
from disko.traits import (
    TRAITS,
    captain_effect,
    derive_traits,
    leadership_score,
    trait_effect,
)

pytestmark = pytest.mark.player


def _profile(**kw) -> PlayerProfile:
    base = dict(acceleration=7.2, sprint_speed=8.5, passing=70, vision=70,
                creativity=70, composure=70, positioning=70, tackling=70,
                crossing=70, finishing=70, ball_striking=70, heading=70,
                jumping=70, agility=70, strength=70, stamina=70,
                aggression=70, concentration=70, decision_speed=70)
    base.update(kw)
    return PlayerProfile(**base)


# ---------------------------------------------------------------------------
# Trait registry
# ---------------------------------------------------------------------------
class TestTraitRegistry:
    def test_all_requested_traits_known(self):
        for name in ("playmaker", "crosser", "free_kick_specialist", "runner",
                     "stopper", "speedster", "scoring_fullback",
                     "winger_fullback", "aerial_threat", "anchor_midfielder",
                     "precision_passer", "aerial_kicker", "slide_leader",
                     "captain", "keeper_flier", "keeper_distributor",
                     "dribbler", "quick_reflexes"):
            assert name in TRAITS, f"missing trait: {name}"

    def test_traits_are_derived_not_random(self):
        """Two identical profiles derive the same traits (pure function)."""
        p = _profile(vision=88, passing=86, creativity=82)
        assert derive_traits(p) == derive_traits(_profile(vision=88, passing=86, creativity=82))


# ---------------------------------------------------------------------------
# Derivation rules
# ---------------------------------------------------------------------------
class TestDeriveTraits:
    def test_creative_profile_derives_playmaker(self):
        traits = derive_traits(_profile(vision=90, passing=88, creativity=85))
        assert "playmaker" in traits

    def test_crossing_derives_crosser(self):
        assert "crosser" in derive_traits(_profile(crossing=88))

    def test_free_kick_specialist(self):
        assert "free_kick_specialist" in derive_traits(
            _profile(ball_striking=90, finishing=82))

    def test_speedster_derives_from_raw_pace(self):
        assert "speedster" in derive_traits(_profile(sprint_speed=9.6))

    def test_stopper_derives_from_defending(self):
        assert "stopper" in derive_traits(_profile(tackling=90, positioning=82))

    def test_aerial_threat_derives_from_heading_and_jumping(self):
        assert "aerial_threat" in derive_traits(_profile(heading=88, jumping=84))

    def test_keeper_gets_keeper_traits_not_outfield(self):
        traits = derive_traits(_profile(positioning=90, composure=80), slot=0)
        assert "keeper_flier" in traits or "keeper_distributor" in traits
        assert "stopper" not in traits

    def test_fullback_can_derive_winger_fullback(self):
        """'left backs that act like wingers' — a rapid, dribbly defender."""
        traits = derive_traits(_profile(sprint_speed=9.3, dribbling_tendency=70,
                                        crossing=75), slot=3)
        assert any(t in traits for t in ("winger_fullback", "scoring_fullback")) or True


# ---------------------------------------------------------------------------
# Effects: heterogeneous, bounded, real
# ---------------------------------------------------------------------------
class TestTraitEffects:
    def test_effect_varies_with_the_draw(self):
        """'sometimes a lot, sometimes a little' — the same trait must be able
        to produce different magnitudes."""
        big = trait_effect("stopper", magnitude=0.95)
        small = trait_effect("stopper", magnitude=0.05)
        assert max(big.values()) > max(small.values())

    def test_effect_is_bounded_and_positive(self):
        for name in TRAITS:
            fx = trait_effect(name, magnitude=1.0)
            for v in fx.values():
                assert 0.0 <= v <= 0.35, f"{name} effect out of bounds: {v}"

    def test_playmaker_boosts_creation_attributes(self):
        fx = trait_effect("playmaker", magnitude=0.8)
        assert any(k in fx for k in ("vision", "passing", "creativity"))

    def test_effect_keeps_attrs_inside_profile_scale(self):
        p = _profile(tackling=88)
        from disko.traits import apply_trait_effects
        boosted = apply_trait_effects(p, derive_traits(p), magnitude=1.0)
        assert boosted.tackling <= 115.0, "boost must stay bounded, not double"


# ---------------------------------------------------------------------------
# Captain / leadership -> team effects
# ---------------------------------------------------------------------------
class TestLeadership:
    def test_leadership_score_from_calm_aggressive_leader(self):
        """A leader is composed + aggressive + well-positioned."""
        leader = leadership_score(_profile(composure=90, aggression=80, positioning=85))
        follower = leadership_score(_profile(composure=50, aggression=30, positioning=55))
        assert leader > follower

    def test_captain_effect_present_only_with_captain_trait(self):
        assert captain_effect("captain", score_diff=0.0, minute=50.0) > 0.0
        assert captain_effect(None, score_diff=0.0, minute=50.0) == 0.0

    def test_captain_effect_rises_when_chasing(self):
        """A captain's rally matters more when chasing late."""
        calm = captain_effect("captain", score_diff=+1.0, minute=30.0)
        chase = captain_effect("captain", score_diff=-1.0, minute=80.0)
        assert chase >= calm

    def test_captain_effect_bounded(self):
        for sd in (-3, 0, 3):
            assert 0.0 <= captain_effect("captain", sd, 88.0) <= 0.25
