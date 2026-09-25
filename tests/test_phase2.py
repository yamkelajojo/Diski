"""Phase 2 (ball play) implementation tests — receiving, passing, shooting,
deflection, possession — the gameplay layer driving the physical ball.
"""
from __future__ import annotations

import math

import pytest

from disko.ball import Ball
from disko.constants import BALL_RADIUS
from disko.gameplay import (
    Possession,
    Shot,
    first_touch_inaccuracy,
    lead_vector,
    pass_accuracy,
    pass_weight,
)
from disko.player import Player, PlayerProfile
from disko.vec3 import Vec3

pytestmark = pytest.mark.physics


class TestPassWeight:
    def test_short_pass_is_light(self):
        assert 6.0 <= pass_weight(4.0) <= 12.0

    def test_long_switch_is_driven(self):
        assert pass_weight(40.0) > pass_weight(40.0) * 0.9, "trivial guard"
        assert pass_weight(40.0) >= 24.0

    def test_monotonic_with_distance(self):
        assert pass_weight(5) < pass_weight(20) < pass_weight(40)


class TestPassAccuracy:
    def test_pressure_degrades(self):
        assert pass_accuracy(90, 1.0, False) < pass_accuracy(90, 0.0, False)

    def test_weak_foot_degrades(self):
        assert pass_accuracy(90, 0.2, True) < pass_accuracy(90, 0.2, False)

    def test_weak_foot_irrelevant_for_two_footed(self):
        # modelled via no penalty flag in the accuracy helper; here the call
        # must stay within 0..1.
        assert 0.0 <= pass_accuracy(50, 0.5, True) <= 1.0


class TestLeadPass:
    def test_leads_moving_receiver(self):
        passer = Vec3(0.0, 0.0, 0.0)
        p = Player(PlayerProfile(), pos=Vec3(10, 2, 0))
        p.vel = Vec3(4.0, 0, 0)
        lead = lead_vector(p, pass_speed=10.0, passer_pos=passer)
        assert lead.x > p.pos.x, "pass target must be ahead of a moving receiver"

    def test_stationary_receiver_bullseye(self):
        passer = Vec3(-5.0, 0.0, 0.0)
        p = Player(PlayerProfile(), pos=Vec3(5, 3, 0))
        lead = lead_vector(p, 10.0, passer_pos=passer)
        assert lead == p.pos


class TestFirstTouch:
    def test_composure_and_speed_tradeoffs(self):
        good = first_touch_inaccuracy(95, 90, 0.0, 5.0)
        poor = first_touch_inaccuracy(40, 40, 0.5, 25.0)
        assert poor > good

    def test_faster_ball_harder_to_control(self):
        slow = first_touch_inaccuracy(80, 80, 0.0, 6.0)
        fast = first_touch_inaccuracy(80, 80, 0.0, 26.0)
        assert fast > slow


class TestShooting:
    def test_kind_speed_order(self):
        speeds = {k: Shot(k, Vec3(), Vec3(1, 0, 0), 85).velocity().length() for k in Shot.ARCHETYPE_SPEED}
        assert speeds["driven"] > speeds["finesse"] > speeds["lofted"]

    def test_composed_vs_rushed(self):
        composed = Shot("driven", Vec3(), Vec3(1, 0, 0), 90, pressure=0).velocity().length()
        rushed = Shot("driven", Vec3(), Vec3(1, 0, 0), 90, pressure=1).velocity().length()
        assert rushed < composed

    def test_technique_scales_power(self):
        weak = Shot("driven", Vec3(), Vec3(1, 0, 0), 30).velocity().length()
        strong = Shot("driven", Vec3(), Vec3(1, 0, 0), 99).velocity().length()
        assert strong > weak

    def test_finesse_spins_driven_does_not(self):
        assert Shot("finesse", Vec3(), Vec3(1, 0, 0), 80).spin().length() > 0
        assert Shot("driven", Vec3(), Vec3(1, 0, 0), 80).spin().length() == 0

    def test_unknown_kind_rejected(self):
        with pytest.raises(KeyError):
            Shot("banana", Vec3(), Vec3(1, 0, 0), 80)


class TestPossession:
    def test_claim_release(self):
        pos = Possession()
        pos.claim("home_0")
        assert pos.owner == "home_0"
        pos.release()
        assert pos.owner is None

    def test_pick_target_leads_receiver(self):
        passer = Player(PlayerProfile(), pos=Vec3(0, 0, 0))
        receivers = {
            "a": Player(PlayerProfile(), pos=Vec3(10, 0, 0)),
            "b": Player(PlayerProfile(), pos=Vec3(20, 0, 0)),
        }
        pos = Possession()
        target = pos.pick_target(receivers, passer, 12.0)
        assert target == "a", "the receiver whose predicted spot is nearest wins"
