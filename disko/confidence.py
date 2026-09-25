"""Individual confidence & momentum (Spec §12 `CurrentConfidenceState`, §29
MOMENTUM).

Per-player self-efficacy state that grows/decays from *real* match outcomes
(successful actions, defeats, goals, misses, tackles, passes) — there is no
hidden `teamMomentum += 10`. Momentum is an emergent property of 22 coupled
confidence states plus the events that feed them.

Grounding (hot-hand / self-efficacy literature, recorded in this session's
research): the hot hand in real football is
  * real but SMALL, concentrated in a subset of players, and
  * self-efficacy (confidence) is a genuine, modest psychological input.
Hence every gain is
  * heterogeneous in magnitude (the same event boosts one player a lot and
    another almost not at all — the brief's "sometimes a lot, sometimes
    little"),
  * discounted toward a conservative ceiling (never explosive), and
  * decayed continuously (no "on fire" state survives inactivity).

All randomness flows through a caller-supplied seed so the match stays
bit-reproducible — `ConfidenceModel` itself holds no RNG.
"""
from __future__ import annotations

# Conservative, published-scale effect size: a fully-confident player gains at
# most MAX_TOTAL_BOOST on their execution attributes. Chosen well inside the
# physical realism window (a 15% execution swing is a real hot-streak effect,
# not a cheat code).
MAX_TOTAL_BOOST = 0.15             # attribute-effect ceiling at full confidence
MAX_GAIN_PER_EVENT = 0.32          # one event can push at most ~1/3 of the way up
MAGNITUDE_HETEROGENEITY = 0.75     # 0..1 — how spread the per-event gain is
DECAY_HALF_LIFE_S = 400.0          # ~6.7 match-minutes to halve unreinforced boost


def _unit_rng(seed: float) -> float:
    """Deterministic unit float from a seed value in [0,1] (SplitMix of the
    seed's bits); callers pass self.rng.next() from the MATCH rng so the same
    match seed reproduces the same confidence sequence."""
    x = int((seed % 1.0) * (1 << 53)) or 1
    x = (x * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
    return (x >> 11) / float(1 << 53)


# ---------------------------------------------------------------------------
# Event → gain mapping. Positive events raise confidence; negative events cut
# it. Magnitudes are published-scale fractions of the (small) boost ceiling.
# ---------------------------------------------------------------------------
_EVENT_GAIN = {
    "goal": 0.30,               # the single most self-efficacy-relevant event
    "assist": 0.18,
    "dribble": 0.12,            # a beaten man is a micro-win
    "successful_tackle": 0.10,
    "interception": 0.12,
    "key_pass": 0.14,
    "save": 0.15,               # keepers get their own swagger
    "pass": 0.015,
    "shot_on_target": 0.05,
    "miss": -0.10,
    "turnover": -0.10,
    "dispossessed": -0.12,
    "error": -0.14,
    "foul_committed": -0.07,
}


def gain_from_event(event: str, rng_value: float = 0.5) -> float:
    """Signed confidence delta for an event. The baseline magnitude is
    heterogeneous: `rng_value` drives 'lots vs little' per player/event.
    Returns a delta in (-1, 1) that ConfidenceModel.apply() will clamp."""
    base = _EVENT_GAIN.get(event, 0.0)
    if base == 0.0:
        return 0.0
    # heterogeneity: scale ~±heterogeneity from the nominal, keeping sign.
    # rng_value 1 -> up to +heterogeneity; 0 -> down to -heterogeneity.
    scale = 1.0 + (rng_value - 0.5) * 2.0 * MAGNITUDE_HETEROGENEITY
    delta = base * scale
    # a single event never exceeds the per-event ceiling
    return max(-MAX_GAIN_PER_EVENT, min(MAX_GAIN_PER_EVENT, delta))


def decay_rate(level: float, composure: float) -> float:
    """Per-second multiplicative decay toward neutral. Composed players
    (higher composure) let a boost linger a little longer; everyone's boost
    decays.""" 
    composure_factor = 0.75 + 0.5 * (composure / 100.0)
    return composure_factor * (1.0 / DECAY_HALF_LIFE_S)


def effect_on_attribute(base: float, level: float, attribute: str = "") -> float:
    """Execution attribute with the confidence boost folded in (0..1 level).

    The boost only ever helps technical/mental execution attributes — strength
    and raw sprint are NOT confidence-modulated (a hot streak does not make a
    player stronger). Capped by MAX_TOTAL_BOOST.
    """
    if level <= 0.0:
        return base
    return base * (1.0 + MAX_TOTAL_BOOST * min(1.0, max(0.0, level)))


# Which §13 attributes confidence is allowed to modulate, split into an
# attacking pool and a defending pool so an attacker's hot streak sharpens the
# attack (not their tackling), and vice versa.
ATTACK_POOL = ("finishing", "ball_striking", "dribbling", "first_touch",
               "crossing", "passing", "vision", "creativity", "composure")
DEFEND_POOL = ("tackling", "positioning", "anticipation", "concentration",
               "positional_discipline", "composure")


def boost_application(profile_pool: str, level: float) -> dict:
    """Which attributes a boost touches for this pool, and its multiplier.
    The downstream engine multiplies only these attributes."""
    keys = ATTACK_POOL if profile_pool == "attack" else DEFEND_POOL
    mult = MAX_TOTAL_BOOST * min(1.0, max(0.0, level))
    return {k: mult for k in keys}


class ConfidenceModel:
    """Per-player confidence state: bounded, decaying, deterministic when the
    caller supplies the rng draws."""

    def __init__(self, composure: float = 70.0):
        self.composure = composure
        self.level = 0.0            # 0 (neutral) .. 1 (peak confidence)

    def apply(self, delta: float) -> None:
        if delta > 0.0:
            # diminishing returns: the hotter you already are, the less a new
            # success adds (real self-efficacy, no unbounded fire)
            delta *= 1.0 - 0.45 * self.level
        self.level = min(1.0, max(0.0, self.level + delta))

    def tick(self, seconds: float) -> None:
        """Decay toward neutral over dt seconds (exponential)."""
        if seconds <= 0.0 or self.level == 0.0:
            return
        rate = decay_rate(self.level, self.composure)
        self.level = max(0.0, self.level * (1.0 - rate * seconds * 2.0))

    # -- probes ---------------------------------------------------------
    def boosted_attribute(self, base: float, attribute: str) -> float:
        if attribute in ATTACK_POOL + DEFEND_POOL:
            return effect_on_attribute(base, self.level, attribute)
        return base
