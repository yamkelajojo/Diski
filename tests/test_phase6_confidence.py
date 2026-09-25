"""Phase 6 — individual confidence & momentum (Spec §29 MOMENTUM, §12 Player
model `CurrentConfidenceState`).

Test-first contract for disko/confidence.py: confidence is a per-player,
biologically-plausible state that grows/decays off *real* outcomes in the
simulation (successful actions, defeats, goals, misses, tackles, passes) —
never a hidden `teamMomentum += 10`.

Bindings from the match-personality brief:
  * successful dribbles / goals / key actions BOOST a player;
  * the boost magnitude must VARY ("sometimes a lot... sometimes little");
  * effects must include playing better, scoring again, defending more,
    improved matchplay — and must be MEASURABLE, not decorative.

Grounded in the hot-hand literature (recorded in session research): the hot
hand in real football is real-but-small, confined to a subset of players, and
self-efficacy (confidence) is a genuine psychological input. So magnitude is
heterogeneous and heavily discounted — never exponential, never a guaranteed
"on fire" multiplier.
"""
from __future__ import annotations

import pytest

from disko.confidence import (
    ConfidenceModel,
    MAGNITUDE_HETEROGENEITY,
    MAX_GAIN_PER_EVENT,
    MAX_TOTAL_BOOST,
    boost_application,
    decay_rate,
    effect_on_attribute,
    gain_from_event,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# State machine legality
# ---------------------------------------------------------------------------
class TestConfidenceState:
    def test_starts_neutral_and_bounded(self):
        c = ConfidenceModel()
        assert c.level == 0.0
        c.apply(gain_from_event("dribble") * 5.0)
        assert 0.0 <= c.level <= 1.0, "confidence must stay clamped 0..1"

    def test_tick_decays_toward_neutral(self):
        c = ConfidenceModel()
        c.apply(10.0 * gain_from_event("dribble"))
        before = c.level
        c.tick(600.0)  # 10 match-minutes of inaction must melt the boost
        assert 0.0 <= c.level < before, "confidence must decay without reinforcement"

    def test_never_negative(self):
        c = ConfidenceModel()
        for event in ("miss", "turnover", "dispossessed", "error"):
            c.apply(gain_from_event(event))
        assert c.level >= 0.0, "negative events may wound pride, not confidence bounds"


# ---------------------------------------------------------------------------
# Magnitude heterogeneity (the "sometimes a lot, sometimes little" binding)
# ---------------------------------------------------------------------------
class TestHeterogeneousMagnitude:
    def test_same_event_may_boost_a_lot_or_little(self):
        """IDENTICAL event must be able to produce materially different
        gains across players (self-efficacy is heterogeneous, per the
        researched hot-hand literature): the same 'goal' can boost one
        player almost not at all and another one a lot, depending on the
        (deterministic) draw."""
        gains = [gain_from_event("goal", rng_value=s / 400.0) for s in range(400)]
        lo = min(gains)
        hi = max(gains)
        assert hi - lo >= 0.15, (
            f"gain variance too narrow ({hi:.3f}..{lo:.3f}): a goal must be "
            "able to boost one player a lot and another only a little"
        )

    def test_heterogeneity_parameter_exists_and_is_finite(self):
        assert MAGNITUDE_HETEROGENEITY > 0.0

    def test_gain_is_discounted_not_explosive(self):
        """No single event may light a player fully on fire (upper bound is
        a small, published-scale fraction — the hot hand is real but small)."""
        for s in range(400):
            assert gain_from_event("goal", rng_value=s / 400.0) <= MAX_GAIN_PER_EVENT


# ---------------------------------------------------------------------------
# Wind-up is bounded
# ---------------------------------------------------------------------------
class TestNoRunawayMomentum:
    def test_sustained_success_cannot_scale_linearly_forever(self):
        """A striker scoring five in a row cannot have 5x the boost of one —
        diminishing returns cap the multiplier."""
        c = ConfidenceModel()
        for _ in range(5):
            c.apply(gain_from_event("goal"))
        assert c.level < 5 * MAX_GAIN_PER_EVENT, "no unbounded `momentum += 10`"

    def test_ceiling_is_positive_but_conservative(self):
        assert 0.05 <= MAX_TOTAL_BOOST <= 0.35, (
            "boost ceiling must be a real-but-conservative effect size"
        )


# ---------------------------------------------------------------------------
# Downstream effect on attributes / decisions
# ---------------------------------------------------------------------------
class TestEffectsAreMeasurable:
    def test_confident_player_plays_better(self):
        """Confidence must translate into a real (capped) improvement in
        execution-pool attributes, not a decoration."""
        base = 100.0
        boosted = effect_on_attribute(base, level=1.0, attribute="finishing")
        assert boosted >= base, "confidence should not degrade raw technique"
        assert boosted <= base * (1.0 + MAX_TOTAL_BOOST + 0.02)

    def test_flat_player_is_unaffected(self):
        assert effect_on_attribute(88.0, level=0.0, attribute="finishing") == 88.0

    def test_defensive_confidence_lands_on_defensive_attributes(self):
        """'defending more' path: a confident defender's tackling/positioning
        execution rises through the same mechanism."""
        boosted = effect_on_attribute(70.0, level=0.8, attribute="tackling")
        assert boosted > 70.0

    def test_boost_application_segregates_attack_and_defense(self):
        """An attacker scoring must not accidentally become a better tackler
        through the same event (attack vs defensive pools are distinct)."""
        att = boost_application(profile_pool="attack", level=0.9)
        assert all("tackle" not in k for k in att), "attack boost must not buff tackles"
        # (the defensive pool lives on the same hetero/discount laws)
        assert att and all(0.0 < v <= MAX_TOTAL_BOOST for v in att.values())


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------
class TestConfidenceDeterminism:
    def test_seeded_rng_sequence_is_reproducible(self):
        """No hidden global state: same seed -> same gain sequence (SIM-001)."""
        from disko.confidence import _unit_rng
        a = [_unit_rng(seed) for seed in (0.0, 0.25, 0.5, 0.75, 1.0)]
        b = [_unit_rng(seed) for seed in (0.0, 0.25, 0.5, 0.75, 1.0)]
        assert a == b

    def test_decay_rate_is_pure_function(self):
        assert decay_rate(level=0.8, composure=60.0) == decay_rate(level=0.8, composure=60.0)
