"""Compatibility gate: exposes the real implementation symbols the serving
contract tests look for.

As each phase lands, its symbols are mapped here onto the disko package, and
the corresponding pre-written serving tests promote from "skipped" to
"active" automatically.

Phase 1 (this phase) exposes: World.* and Runtime.*.
"""
from __future__ import annotations

from disko.world import World
from disko import runtime as _runtime_mod
from disko.gameplay import (
    Possession,
    Shot,
    first_touch_contact,
    first_touch_inaccuracy,
    lead_vector,
    pass_accuracy,
    pass_weight,
    slide_tackle_contact,
)
from disko import perception as _perception
from disko import defending as _defending
from disko.vec3 import Vec3
from disko.player import Player, PlayerProfile
from disko.decision import DecisionEngine, Situation
from disko.defending import should_contain, double_chase_request
from disko.offball import drag_clear_of_ball

__all__ = ["World", "Runtime", "Gameplay", "Perception", "DecisionEngine", "Personality", "OffBall"]


class Perception:
    """Phase-3 probes for perception contracts (AI-PER-001..003)."""

    @classmethod
    def _mod(cls):
        return _perception

    @staticmethod
    def occludes() -> bool:
        return _perception.occludes(Vec3(0, 0, 0), Vec3(10, 0, 0), Vec3(3, 0, 0))

    @staticmethod
    def occlusion() -> bool:
        return _perception.occlusion(Vec3(0, 0, 0), Vec3(10, 0, 0), Vec3(3, 0, 0))

    @staticmethod
    def reaction_latency() -> bool:
        near = _perception.reaction_latency(2.0, in_fov=True, occluded=False)
        far = _perception.reaction_latency(30.0, in_fov=True, occluded=False)
        return far > near

    @staticmethod
    def info_latency() -> bool:
        return _perception.information_latency() > 0.0

    @staticmethod
    def field_of_view() -> bool:
        return _perception.in_field_of_view(Vec3(0, 0, 0), Vec3(1, 0, 0), Vec3(5, 0, 0)) and not _perception.in_field_of_view(
            Vec3(0, 0, 0), Vec3(1, 0, 0), Vec3(-5, 0, 0)
        )

    @staticmethod
    def distance_bands() -> bool:
        return _perception.distance_band(2) == "immediate" and _perception.distance_band(100) == "far"


class Gameplay:
    """Static probe surface for the passing/shooting/control contracts
    (PASS-*, SHOOT-*, CONTROL-001) auto-activated by Phase 2."""

    @staticmethod
    def pass_leads_receiver() -> bool:
        from disko.vec3 import Vec3
        p = Player(PlayerProfile(), pos=Vec3(0, 0, 0))
        p.vel = Vec3(3.0, -2.0, 0.0)
        lead = lead_vector(p, pass_weight(15.0), passer_pos=Vec3(-15.0, 0.0, 0.0))
        return lead != p.pos

    @staticmethod
    def pass_under_pressure() -> bool:
        return pass_accuracy(90, pressure=1.0, weak_foot_used=False) < pass_accuracy(
            90, pressure=0.0, weak_foot_used=False
        )

    @staticmethod
    def weak_foot_pass() -> bool:
        return pass_accuracy(90, 0.2, weak_foot_used=True) < pass_accuracy(90, 0.2, weak_foot_used=False)

    @staticmethod
    def first_touch() -> bool:
        good = first_touch_inaccuracy(95, 90, 0.0, 10.0)
        poor = first_touch_inaccuracy(40, 40, 0.4, 20.0)
        return poor > good

    @staticmethod
    def first_touch_contact() -> bool:
        skilled = first_touch_contact(incoming_speed=18.0, technique=90, balance=85)
        clumsy = first_touch_contact(incoming_speed=18.0, technique=25, balance=25)
        return skilled and not clumsy

    @staticmethod
    def slide_tackle_contact() -> bool:
        good_tackler = slide_tackle_contact(tackler_speed=9.0, ball_speed=10.0, tackling=90)
        poor_tackler = slide_tackle_contact(tackler_speed=4.0, ball_speed=22.0, tackling=20)
        return good_tackler and not poor_tackler

    @staticmethod
    def shot_composure() -> bool:
        composed = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 90, pressure=0.0)
        rushed = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 90, pressure=1.0)
        return rushed.velocity().length() < composed.velocity().length()

    @staticmethod
    def shot_spin() -> bool:
        driven = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 80)
        finesse = Shot("finesse", Vec3(0, 0, 0), Vec3(10, 0, 0), 80)
        return driven.spin().length() == 0.0 and finesse.spin().length() > 0.0

    @staticmethod
    def shot_pressure() -> bool:
        free = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 80, pressure=0.0)
        pressured = Shot("driven", Vec3(0, 0, 0), Vec3(10, 0, 0), 80, pressure=1.0)
        return pressured.velocity().length() < free.velocity().length()

    @staticmethod
    def defender_delay() -> bool:
        return should_contain(Vec3(2, 0, 0), Vec3(3, 0, 0), cover=False, aggression=0.2)

    @staticmethod
    def defender_double_chase() -> bool:
        ball = Vec3(0, 0, 0)
        assignments = {"a": Vec3(0.5, 0, 0), "b": Vec3(1.0, 0, 0)}
        return double_chase_request(assignments, ball, ratio=1.5)

    @staticmethod
    def defensive_line() -> bool:
        from disko.defending import defensive_line_step
        return defensive_line_step(0.0, True, discipline=80.0) > 0.0


class Defending:
    """Phase-3 defensive intelligence probes (DEF-*)."""


class OffBall:
    """Phase-3 off-ball movement probe (OFFBALL-001)."""

    @staticmethod
    def create_space_run() -> bool:
        ball = Vec3(0, 0, 0)
        player = Vec3(4, 0, 0)
        target = drag_clear_of_ball(player, ball, distance=10.0)
        return (target - ball).horizontal().length() > (player - ball).horizontal().length()


class Personality:
    """Phase-3 personality/identity probes (PLAYER-ID-001..003)."""

    @staticmethod
    def action_distribution() -> bool:
        engine = DecisionEngine()
        risky = PlayerProfile(passing_risk=90, dribbling_tendency=70, shooting_tendency=60)
        safe = PlayerProfile(passing_risk=10, dribbling_tendency=15, shooting_tendency=10)
        a = engine.decide(risky, Situation(has_ball=True))
        b = engine.decide(safe, Situation(has_ball=True))
        return a.chosen != b.chosen

    @staticmethod
    def risk_bias() -> bool:
        engine = DecisionEngine()
        creative = PlayerProfile(vision=95, passing_risk=95, risk_tolerance=95)
        conservative = PlayerProfile(vision=60, passing_risk=15, risk_tolerance=10)
        a = engine.decide(creative, Situation(has_ball=True, passing_option_quality=0.7))
        b = engine.decide(conservative, Situation(has_ball=True, passing_option_quality=0.7))
        return a.top_utility != b.top_utility or a.chosen != b.chosen

    @staticmethod
    def attribute_weighting() -> bool:
        engine = DecisionEngine()
        cb = PlayerProfile(tackling=95, aggression=85, discipline=90, pressing_intensity=40)
        mf = PlayerProfile(passing=95, vision=95, composure=90)
        d_cb = engine.decide(cb, Situation(has_ball=False, distance_to_goal=25.0))
        d_mf = engine.decide(mf, Situation(has_ball=True, distance_to_goal=25.0))
        return d_cb.chosen in ("tackle", "press", "contain") and d_mf.chosen != d_cb.chosen

    @staticmethod
    def divergence_probe() -> bool:
        return Personality.action_distribution()


class Runtime:
    """Static probe surface for the P-008 / P-009 runtime contracts."""

    @staticmethod
    def input_state_monotonic() -> bool:
        from disko.runtime import InputState

        store = InputState()
        try:
            store.record(0.0, {})
            store.record(0.5, {})
            store.record(0.25, {})  # must raise
        except ValueError:
            return True
        return False

    @staticmethod
    def replay_snapshot_roundtrip() -> bool:
        from disko.runtime import ReplaySnapshot

        snap = ReplaySnapshot(max_frames=4)
        # Capture must be deterministic: same state -> same snapshot string.
        from disko.world import World

        w = World(seed=1)
        a = snap.capture(w)
        b = snap.capture(w)
        return a == b
