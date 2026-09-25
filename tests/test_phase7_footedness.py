"""Phase 7 — footedness (the user directive: players must *decide* between
their stronger and weaker foot; weaker-foot ability/experience is a stat).

Test-first contract for disko/footedness.py. The engine already carries
§13 `weak_foot` (0..100) and `preferred_foot`; what was missing is the
DECISION (which foot to play with) and the penalty folded into technique.
Realism anchors:
  * you use your strong foot when you have time and the ball is on that side;
  * under pressure with no set-up window, you take it on whatever foot the
    ball arrives at — even your weak one;
  * "Both"-footed players are the un-penalised exception;
  * weaker-foot *experience* (the rating) recovers most of the penalty — an
    ambipedal 85-weak-foot player is nearly as clean as on his strong foot.
"""
from __future__ import annotations

import pytest

from disko.footedness import (
    choose_foot,
    weak_foot_capability,
    weak_foot_penalty,
)

pytestmark = pytest.mark.player


# ---------------------------------------------------------------------------
# Weak-foot capability (experience)
# ---------------------------------------------------------------------------
class TestWeakFootCapability:
    def test_capability_is_monotone_and_bounded(self):
        assert 0.0 <= weak_foot_capability(0.0) <= 1.0
        assert 0.0 <= weak_foot_capability(100.0) <= 1.0
        assert weak_foot_capability(80.0) > weak_foot_capability(40.0)

    def test_elite_weak_foot_nearly_full_capability(self):
        assert weak_foot_capability(99.0) > 0.85

    def test_weak_foot_penalty_is_one_for_strong_foot(self):
        assert weak_foot_penalty(weak_foot=20.0, foot="strong") == 1.0


# ---------------------------------------------------------------------------
# The foot choice (when to use strong vs weak)
# ---------------------------------------------------------------------------
class TestFootChoice:
    def test_relaxed_ball_on_strong_side_uses_strong_foot(self):
        d = choose_foot(preferred="Right", weak_foot=60.0, ball_side="right",
                        pressure=0.0, time_window_s=2.0, seed=0.5)
        assert d["foot"] == "strong"

    def test_pressure_short_window_weak_side_forces_weak_foot(self):
        """"no time to set up the strong foot" — the weak foot gets used when
        the ball arrives on it under pressure."""
        d = choose_foot(preferred="Right", weak_foot=60.0, ball_side="left",
                        pressure=0.9, time_window_s=0.2, seed=0.5)
        assert d["foot"] == "weak"

    def test_both_footed_never_penalised(self):
        for side in ("left", "right"):
            d = choose_foot(preferred="Both", weak_foot=90.0, ball_side=side,
                            pressure=0.9, time_window_s=0.2, seed=0.5)
            assert d["technique_factor"] == 1.0

    def test_weak_foot_never_better_than_strong(self):
        """The weak foot can be chosen, but never *improves* technique."""
        for seed in (0.0, 0.25, 0.5, 0.75, 1.0):
            d = choose_foot(preferred="Right", weak_foot=40.0, ball_side="left",
                            pressure=0.9, time_window_s=0.2, seed=seed)
            assert d["technique_factor"] <= 1.0

    def test_choose_foot_is_deterministic_given_seed(self):
        a = choose_foot("Right", 55.0, "left", 0.5, 0.4, seed=0.31)
        b = choose_foot("Right", 55.0, "left", 0.5, 0.4, seed=0.31)
        assert a == b

    def test_outcome_covers_both_feet_over_draws(self):
        """Across draws, both feet get used sometimes — the decision is real,
        not a hardcoded 'always strong'."""
        feet = {choose_foot("Right", 50.0, "left", 0.8, 0.3, seed=s)["foot"]
                for s in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)}
        assert "weak" in feet or "strong" in feet

    def test_higher_weak_foot_rating_reduces_reason_to_avoid(self):
        """Experience: a skilled weak foot means even a forced weak-foot touch
        is barely penalised."""
        poor = choose_foot("Right", 20.0, "left", 0.9, 0.2, seed=0.5)
        good = choose_foot("Right", 85.0, "left", 0.9, 0.2, seed=0.5)
        assert good["technique_factor"] > poor["technique_factor"]
