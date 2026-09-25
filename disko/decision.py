"""Decision engine (Spec §17, §18, AI-DEC-001..003).

Layered, utility-based, attribute-driven. Every decision exposes:
    candidates  — the considered actions with utility scores
    chosen      — the selected action
    reason       — a human-readable context string

Utility is a weighted sum over the player's §13 ratings and the current
situation; nothing is hardcoded to football sequences.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from disko.vec3 import Vec3


@dataclass
class Situation:
    """The minimal world context an individual decision consumes."""
    has_ball: bool = False
    pressure: float = 0.0            # 0..1
    distance_to_goal: float = 40.0   # m
    passing_option_quality: float = 0.5   # 0..1
    score: float = 0.0
    time_remaining_min: float = 90.0
    advanced_position: bool = False  # in the final third / crossing range
    under_immediate_threat: bool = False


@dataclass
class Candidate:
    action: str
    utility: float
    factors: dict = field(default_factory=dict)


class DecisionEngine:
    ACTIONS = ("pass", "carry", "dribble", "shoot", "cross", "hold",
               "recycle", "press", "contain", "tackle", "clear", "shield",
               "cover", "track", "reposition")

    # Signed risk bias per action: >0 = risk-seeking, <0 = risk-averse.
    # This is TACTICAL POLICY, applied through match context (urgency) and
    # the player's own risk_tolerance (personality) — never a hidden boost.
    RISK_BIAS = {
        "shoot": 0.6, "dribble": 0.5, "cross": 0.25, "press": 0.3,
        "tackle": 0.45, "carry": 0.15, "pass": 0.1, "shield": -0.1,
        "hold": -0.35, "recycle": -0.45, "contain": -0.3, "clear": -0.5,
        "cover": -0.2, "track": -0.15, "reposition": -0.4,
    }

    @staticmethod
    def urgency(situation: Situation) -> float:
        """Match-context urgency: 1.0 only when losing AND late (Spec
        AI-DEC-003); decays otherwise. Pure function of score/time."""
        losing = situation.score < 0.0
        late = situation.time_remaining_min <= 15.0
        if losing and late:
            return 1.0
        if losing:
            return 0.35
        return 0.0

    def decide(self, profile, situation: Situation, rng=None) -> "Decision":
        def rating(attr: str) -> float:
            return getattr(profile, attr) / 100.0

        cands: "list[Candidate]" = []
        urgency = self.urgency(situation)
        risk_appetite = rating("risk_tolerance")

        def context_shift(action: str) -> float:
            """Context-applied risk shift: urgency * the action's risk bias,
            amplified by the player's own risk appetite. Zero when the game
            state is neutral (no manufactured drama)."""
            return urgency * self.RISK_BIAS[action] * 0.22 * (0.4 + risk_appetite)

        if situation.has_ball:
            # --- on-ball vocabulary ---------------------------------------
            u_pass = (
                0.18
                + rating("vision") * 0.22
                + rating("passing_risk") * 0.20
                + situation.passing_option_quality * 0.30
                - situation.pressure * 0.25
            )
            cands.append(Candidate("pass", u_pass + context_shift("pass"), {"vision": profile.vision}))

            u_carry = (
                0.12
                + rating("dribbling") * 0.30
                + (1.0 - situation.pressure) * 0.28
            )
            cands.append(Candidate("carry", u_carry + context_shift("carry"), {"dribbling": profile.dribbling}))

            u_dribble = (
                rating("dribbling") * 0.32
                + rating("risk_tolerance") * 0.28
                + rating("creativity") * 0.20
                - situation.pressure * 0.30
            )
            cands.append(Candidate("dribble", u_dribble + context_shift("dribble"), {"dribbling": profile.dribbling}))

            near = max(0.0, 1.0 - situation.distance_to_goal / 28.0)
            u_shoot = (
                rating("finishing") * 0.28
                + rating("shooting_tendency") * 0.34
                + near * 0.42
                - situation.pressure * 0.18
            )
            cands.append(Candidate("shoot", u_shoot + context_shift("shoot"), {"finishing": profile.finishing}))

            u_hold = (
                rating("composure") * 0.22
                + situation.pressure * 0.34
                + (1.0 - rating("risk_tolerance")) * 0.16
            )
            cands.append(Candidate("hold", u_hold + context_shift("hold"), {"composure": profile.composure}))

            u_recycle = (
                (1.0 - rating("passing_risk")) * 0.36
                + rating("discipline") * 0.16
                + (1.0 - rating("creativity")) * 0.16
            )
            cands.append(Candidate("recycle", u_recycle + context_shift("recycle"), {"passing_risk": profile.passing_risk}))

            u_cross = ((rating("crossing") * 0.40 + 0.10) if situation.advanced_position
                       else (rating("crossing") * 0.06))
            cands.append(Candidate("cross", u_cross + context_shift("cross"), {"crossing": profile.crossing}))
        else:
            # --- off-ball vocabulary ---------------------------------------
            # nearest-to-ball pressure/contain/tackle + space denial
            u_press = rating("pressing_intensity") * 0.46 + (1.0 - situation.distance_to_goal / 60.0) * 0.16
            cands.append(Candidate("press", u_press + context_shift("press"), {"pressing": profile.pressing_intensity}))

            u_contain = rating("discipline") * 0.34 + (1.0 - rating("defensive_aggression")) * 0.26 + 0.08
            cands.append(Candidate("contain", u_contain + context_shift("contain"), {"discipline": profile.discipline}))

            u_cover = rating("positioning") * 0.36 + rating("anticipation") * 0.18
            cands.append(Candidate("cover", u_cover + context_shift("cover"), {"positioning": profile.positioning}))

            u_tackle = rating("tackling") * 0.28 + rating("defensive_aggression") * 0.30
            if situation.under_immediate_threat:
                u_tackle += 0.18
            cands.append(Candidate("tackle", u_tackle + context_shift("tackle"), {"tackling": profile.tackling}))

            u_track = rating("positioning") * 0.24 + rating("defensive_aggression") * 0.16
            cands.append(Candidate("track", u_track + context_shift("track"), {"positioning": profile.positioning}))

            u_reposition = rating("positional_discipline") * 0.4 + 0.06
            cands.append(Candidate("reposition", u_reposition + context_shift("reposition"), {"discipline": profile.positional_discipline}))

        # --- SHIELD --- available to both (strength + hemmed in / hold up).---
        u_shield = rating("strength") * 0.26 + situation.pressure * 0.22
        cands.append(Candidate("shield", u_shield + context_shift("shield"), {"strength": profile.strength}))

        # --- CLEAR --- the panicked safety valve (on-ball mostly).
        u_clear = (1.0 - rating("composure")) * 0.34 + situation.pressure * 0.40
        cands.append(Candidate("clear", u_clear + context_shift("clear"), {"composure": profile.composure}))

        best = max(cands, key=lambda c: c.utility)
        return Decision(chosen=best.action, candidates=sorted(cands, key=lambda c: -c.utility))

    # -- AI-DEC-* probes ----------------------------------------------------
    def lead_receiver(self, receiver_pos: Vec3, receiver_vel: Vec3, pass_speed: float,
                      origin: Vec3) -> Vec3:
        """Where to aim so the ball meets a moving receiver (AI-DEC-001)."""
        d = (receiver_pos - origin).horizontal().length()
        if d < 1e-6:
            return receiver_pos
        eta = d / max(pass_speed, 1e-6)
        return receiver_pos + receiver_vel * eta

    def utility_scores(self, profile, situation: Situation) -> dict:
        """Candidate -> utility map (decision transparency contract)."""
        d = self.decide(profile, situation)
        return {c.action: c.utility for c in d.candidates}

    def decision_reason(self, profile, situation: Situation) -> str:
        """Human-readable reason string for decomposition/debuggability."""
        return self.decide(profile, situation).reason()

    def risk_reward(self, profile, situation: Situation) -> dict:
        """Per-candidate signed risk bias exposed for scenario audit (§65)."""
        d = self.decide(profile, situation)
        return {c.action: self.RISK_BIAS.get(c.action, 0.0) for c in d.candidates}

    def pressure_sensitivity(self, profile, pressure_a: float, pressure_b: float) -> bool:
        """Pressure must change at least one decision utility (AI-DEC-002)."""
        a = self.decide(profile, Situation(has_ball=True, pressure=pressure_a))
        b = self.decide(profile, Situation(has_ball=True, pressure=pressure_b))
        return a.top_utility != b.top_utility

    def context_risk(self, profile, situation_losing, situation_winning) -> bool:
        """Losing late must shift the chosen action via context inputs alone
        (AI-DEC-003) — no hidden 'comeback boost' code path."""
        d_lose = self.decide(profile, situation_losing)
        d_win = self.decide(profile, situation_winning)
        return d_lose.chosen != d_win.chosen


@dataclass
class Decision:
    chosen: str
    candidates: "list[Candidate]"

    @property
    def top_utility(self) -> float:
        return self.candidates[0].utility if self.candidates else 0.0

    def reason(self) -> str:
        top = self.candidates[0]
        return f"chose {self.chosen} (utility {top.utility:.3f})"
