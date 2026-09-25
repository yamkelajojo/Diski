"""Phase 6 — substitutions (Spec §52 "substitutions where implemented", §30
match context "substitutions", §36).

Test-first contract for disko/substitutions.py. From the researched scoping
review + practitioner studies (recorded in session research):

  * substitutes show GREATER relative high-speed/high-intensity running and
    passing accuracy (fresh legs are real, not cosmetic)
  * trailing teams substitute EARLIER and more offensively
  * the 60-80' window is the most impactful tactically

So the system models behaviour (fresh legs), biology (a rested player's
fatigue/energy state), and mentality (a sub who knows the game state), with
*timing* driven by the match state (score, minute) and tactical intent — not
a scripted minute table.
"""
from __future__ import annotations

import pytest

from disko.fatigue import FatigueModel
from disko.substitutions import (
    FRESH_LEGS_WINDOW,
    BenchManager,
    SubstituteFitness,
    SubstituteIntent,
    fresh_legs_decay,
    fresh_legs_multiplier,
    selection_priority,
    substitution_timing,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# Biology: a substitute brings fresh legs
# ---------------------------------------------------------------------------
class TestFreshLegs:
    def test_substitute_starts_with_fresh_legs(self):
        """A player entering at minute 60 has an energy premium over the
        tiring outfielders they replace."""
        for _ in range(50):
            f = SubstituteFitness(minute=60.0, workload=None)
            assert f.energy_score >= 0.8, "a fresh sub is not tired"

    def test_fresh_legs_multiplier_above_one_and_bounded(self):
        for minute in (0.0, 60.0, 75.0):
            m = fresh_legs_multiplier(minute)
            assert 1.0 <= m <= 1.35, "fresh legs give a real-but-bounded edge"

    def test_fresh_legs_decay_over_match(self):
        """The premium fades as the substitute accumulates real work —
        fresh legs are a finite biological resource."""
        early = fresh_legs_decay(1.0)
        late = fresh_legs_decay(20.0)
        assert late <= early, "the fresh-legs bonus must decline with minutes played"
        assert fresh_legs_decay(45.0) >= 1.0, "the premium never goes negative"

    def test_fresh_legs_apply_to_fatigue_model(self):
        """A substitute is wired into the existing FatigueModel, not a
        parallel 'energy' stat that the physics ignores."""
        fat = FatigueModel(stamina=70.0, recovery=70.0)
        fat.chronic = 0.5
        rested = SubstituteFitness(minute=60.0)
        current = rested.apply_to(fat)
        assert 0.0 <= current <= 1.0


# ---------------------------------------------------------------------------
# Mentality + timing: driven by match state
# ---------------------------------------------------------------------------
class TestTimingAndIntent:
    def test_trailing_team_substitutes_earlier(self):
        """Researched: losing sides chase with earlier, more attacking subs."""
        losing = substitution_timing(score_diff=-1.0, minute=55.0)
        winning = substitution_timing(score_diff=+1.0, minute=55.0)
        assert losing["urgency"] >= winning["urgency"]

    def test_substitution_intents_are_distinct(self):
        intents = {SubstituteIntent.ATTACK, SubstituteIntent.FRESHEN,
                   SubstituteIntent.HOLD, SubstituteIntent.INJURY}
        assert len(intents) == 4

    def test_intent_matches_game_state(self):
        """Holding a lead -> shoring intent; chasing -> attacking intent."""
        assert selection_priority(score_diff=+2, minute=75).intent == SubstituteIntent.HOLD
        assert selection_priority(score_diff=-2, minute=75).intent == SubstituteIntent.ATTACK

    def test_no_subs_before_a_sensible_minute(self):
        """Managers reserve subs: no one burns all three at the 10th minute
        (barring injury, which is a separate intent)."""
        for minute in (5.0, 15.0, 30.0):
            t = substitution_timing(score_diff=0.0, minute=minute)
            assert t["urgency"] < 0.5, "subbing is for later or for necessity"


# ---------------------------------------------------------------------------
# Selection: who gets replaced
# ---------------------------------------------------------------------------
class TestSelectionPriority:
    def test_tiredest_player_is_preferred_for_replacement(self):
        fresh = {"slot": 4, "fatigue": 0.2, "importance": 0.5}
        spent = {"slot": 7, "fatigue": 0.85, "importance": 0.5}
        assert selection_priority.most_replaceable([fresh, spent])["slot"] == 7

    def test_never_sub_off_the_keeper_for_fitness(self):
        """Fitness rotation never touches the keeper (slot 0)."""
        cands = [{"slot": 0, "fatigue": 0.9, "importance": 0.9},
                 {"slot": 3, "fatigue": 0.6, "importance": 0.4}]
        assert selection_priority.most_replaceable(cands)["slot"] == 3


# ---------------------------------------------------------------------------
# The bench manager as a whole
# ---------------------------------------------------------------------------
class TestBenchManager:
    def test_bench_respects_max_subs(self):
        bm = BenchManager()
        assert bm.remaining == bm.MAX_SUBS

    def test_bench_uses_only_bench_players(self):
        bm = BenchManager()
        for _ in range(bm.MAX_SUBS):
            assert bm.use_sub() is True
        assert bm.use_sub() is False

    def test_fresh_legs_window_is_the_researched_band(self):
        assert FRESH_LEGS_WINDOW[0] < FRESH_LEGS_WINDOW[1]
        assert 55.0 <= FRESH_LEGS_WINDOW[0] and FRESH_LEGS_WINDOW[1] <= 90.0
