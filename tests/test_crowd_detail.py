"""Crowd & fan detail tests (user decision: layered detail).

* Stadium crowds = behavioural segments (Kop / main stand / away end) with
  reaction latency and intensity envelopes, instanced at scale.
* Community crowds = hand-placed, individually varied spectators: vendors,
  drummers, kids on fences, standing locals.
* Reactions are event-driven (goal/save/tackle/near-miss/card/corner/foul),
  never a timed loop.
"""
from __future__ import annotations

import pytest

from tests._harness import crowd as C
from tests._harness import impl

pytestmark = pytest.mark.unit


class TestEventReactions:
    def test_goal_and_tackle_produce_different_intensity(self):
        """CROWD-001: distinct events -> distinct response profiles."""
        g = C.CrowdEvent("goal", intensity=1.0, match_minute=0)
        t = C.CrowdEvent("tackle", intensity=0.3, match_minute=0)
        seg = C.Segment("kop", baseline_noise=0.2, reaction_delay_s=0.4, animation_bias=0.8)
        assert seg.react(g, now=2.0) > seg.react(t, now=2.0)

    def test_reaction_latency_respected(self):
        ev = C.CrowdEvent("goal", 1.0, match_minute=10.0)
        fast = C.Segment("kop", 0.1, 0.3, 0.5)
        slow = C.Segment("main", 0.05, 2.0, 0.2)
        # 0.5 s after the event the fast stand reacts, the slow stand hasn't.
        assert fast.react(ev, now=10.5) > 0.3
        assert slow.react(ev, now=10.5) < 0.3

    def test_invalid_event_rejected(self):
        with pytest.raises(AssertionError):
            C.intensity_profiles_match(C.CrowdEvent("alien_invasion", 1.0, 0.0))


class TestCommunityCrowdVariety:
    def test_community_crowd_has_vendor_drummer_kids(self):
        crowd = C.build_game_crowd(seed=9, environment="suburban", base_attendance=400)
        roles = {v.role for v in crowd}
        assert {"vendor", "drummer", "kid_on_fence"} <= roles

    def test_stadium_has_no_fence_kids(self):
        """Vendors/kids-on-fences belong to community grounds, not big
        stadiums (authenticity, Spec §38)."""
        crowd = C.build_game_crowd(seed=9, environment="professional", base_attendance=400)
        roles = {v.role for v in crowd}
        assert "kid_on_fence" not in roles
        assert "vendor" not in roles

    def test_rural_and_suburban_differ(self):
        """Rural and suburban crowds share roles but weight them differently
        (more standing locals rurally, more seated families suburb-side)."""
        from collections import Counter

        rural = Counter(v.role for v in C.build_game_crowd(7, "rural", 3000))
        sub = Counter(v.role for v in C.build_game_crowd(7, "suburban", 3000))
        assert rural != sub, "role distributions should differ by location"

    def test_viewers_have_individual_enthusiasm_range(self):
        crowd = C.build_game_crowd(2, "rural", 200)
        enth = [v.enthusiasm for v in crowd]
        assert max(enth) > 0.5 and min(enth) <= 1.0
        assert len(set(round(e, 2) for e in enth)) > 1

    def test_drummer_reacts_to_goal(self):
        v = C.CommunityCrowdViewer("drummer", 0.9)
        assert v.respond(C.CrowdEvent("goal", 1.0, 0.0)) > 0.8


class TestDeterminism:
    def test_same_seed_same_crowd(self):
        a = C.build_game_crowd(42, "rural", 120)
        b = C.build_game_crowd(42, "rural", 120)
        assert [(v.role, round(v.enthusiasm, 9)) for v in a] == [(v.role, round(v.enthusiasm, 9)) for v in b]


class TestCrowdSpecAnchors:
    def test_environment_and_roles_documented(self):
        text = impl.spec_text().lower()
        for token in ("vendors", "drums", "chants", "flags", "banners", "informal seating"):
            assert token in text, f"missing crowd token: {token}"

    @pytest.mark.serving
    def test_crowd_segment_instancing(self):
        impl.require("Crowd.segment_instancing")

    @pytest.mark.serving
    def test_crowd_audio_spatialisation(self):
        impl.require("Audio.crowd_spatialisation")

    @pytest.mark.serving
    def test_derby_and_rivalry_profiles(self):
        impl.require("Crowd.derby_profiles")
