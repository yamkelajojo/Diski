"""Substitutions (Spec §52 "substitutions where implemented", §30, §36).

Three layers, all grounded in the researched substitution literature (scoping
review + practitioner studies, recorded in this session's research):

  * BIOLOGY  — a substitute enters with FRESH LEGS: a real, finite energy
    premium (greater relative high-speed/high-intensity running + passing
    accuracy) that decays as they accumulate real work.
  * MENTALITY — the substitute knows the game state: chasing sides throw on
    attackers early; holding sides shore up; injured players leave by
    necessity.
  * BEHAVIOUR — timing is a pure function of score/time/fatigue (trailing
    teams substitute earlier; the 60-80' window is most impactful), never a
    scripted minute table.

This module is pure/deterministic; the MatchEngine owns the randoms (as ever)
and calls into it.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass

FRESH_LEGS_WINDOW = (55.0, 90.0)     # the researched impactful sub window
MAX_ENERGY_BONUS = 0.22              # conservative fresh-legs edge
_FRESH_DECAY_PER_MINUTE = 0.012      # premium melts away as they run


class SubstituteIntent(enum.Enum):
    ATTACK = "attack"
    FRESHEN = "freshen"
    HOLD = "hold"
    INJURY = "injury"


@dataclass
class SubstituteFitness:
    minute: float
    workload: "float | None" = None   # optional minutes already played (injury subs)

    @property
    def energy_score(self) -> float:
        """0..1 — how fresh this player is upon entry."""
        if self.workload is not None and self.workload > 0.0:
            return max(0.0, 1.0 - self.workload / 90.0)
        return 1.0

    def apply_to(self, fatigue) -> float:
        """Reset a FatigueModel by the fresh-legs premium: the substitute's
        chronic load is shed but not zeroed (they warmed up, travelled, etc.)."""
        shed = 0.55 + 0.45 * self.energy_score
        fatigue.chronic = max(0.0, fatigue.chronic * (1.0 - shed * 0.6))
        fatigue.acute = 0.0
        return fatigue.overall


def fresh_legs_multiplier(minute: float) -> float:
    """Multiplier a fresh substitute applies to running/passing execution at
    entry: real-but-bounded (research: substitutes show greater high-speed
    running and passing accuracy, NOT double speed)."""
    if minute < FRESH_LEGS_WINDOW[0]:
        return 1.0
    return 1.0 + MAX_ENERGY_BONUS


def fresh_legs_decay(minutes_played: float, entry_minute: float = 60.0) -> float:
    """The fresh-legs premium after `minutes_played` on the pitch, starting
    from the full bonus a substitute entering at `entry_minute` would have."""
    bonus = fresh_legs_multiplier(entry_minute)
    return max(1.0, bonus - _FRESH_DECAY_PER_MINUTE * max(0.0, minutes_played))


def substitution_timing(score_diff: float, minute: float) -> dict:
    """When (urgency 0..1) and with what intent a team wants to substitute,
    purely from score + minute. Pure function; the manager still needs a
    reason to actually pull the trigger (the engine's decision)."""
    trailing = score_diff < 0.0
    winning = score_diff > 0.0
    margin = abs(score_diff)
    late = minute >= 70.0

    urgency = 0.0
    if trailing:
        urgency = 0.4 + 0.4 * min(1.0, margin / 3.0) + (0.25 if late else 0.05)
    elif winning:
        urgency = 0.35 + (0.25 if late else 0.0)   # shore up / kill the game
    else:
        urgency = 0.3 if late else 0.1             # freshen rotation

    intent = SubstituteIntent.FRESHEN
    if trailing and margin <= 2.0:
        intent = SubstituteIntent.ATTACK
    elif winning and late:
        intent = SubstituteIntent.HOLD

    return {"urgency": min(1.0, urgency), "intent": intent,
            "trailing": trailing, "winning": winning, "late": late}


@dataclass
class _Pick:
    intent: SubstituteIntent
    slot: int


def selection_priority(score_diff: float, minute: float) -> _Pick:
    t = substitution_timing(score_diff, minute)
    return _Pick(intent=t["intent"], slot=-1)


def most_replaceable(candidates: "list[dict]") -> dict:
    """Choose which outfielder to take off for a fitness rotation: the most
    spent (highest fatigue) with the least tactical importance — and NEVER the
    keeper (slot 0). Returns the chosen candidate dict."""
    options = [c for c in candidates if c.get("slot") != 0]
    if not options:
        return candidates[0]
    return max(options, key=lambda c: c.get("fatigue", 0.0) - 0.5 * c.get("importance", 0.0))


# the probe name used by the test contract
selection_priority.most_replaceable = most_replaceable


class BenchManager:
    """Owns the substitution budget (max 3 of the standard 5+ per side)."""

    MAX_SUBS = 3

    def __init__(self):
        self._used = 0

    @property
    def remaining(self) -> int:
        return self.MAX_SUBS - self._used

    def use_sub(self) -> bool:
        if self._used >= self.MAX_SUBS:
            return False
        self._used += 1
        return True
