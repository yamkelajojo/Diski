"""Player traits (user directive + Spec §14 PLAYER IDENTITY, §15 archetypes,
§28 personality).

Traits are DERIVED from §13 attributes — never assigned randomly — and each
trait applies a HETEROGENEOUS, bounded effect to execution attributes (the
same 'sometimes a lot, sometimes a little' pattern as confidence). A
captain/leader trait additionally feeds TEAM effects (formation focus,
counters, re-positioning) via the coordination layer.

Pure functions: identical profiles derive identical traits; the magnitude of
each trait's effect is a *draw* the caller supplies.
"""
from __future__ import annotations

from disko.player import PlayerProfile

# name -> (attribute thresholds the trait derives from, affected attributes)
# thresholds are (attr, minimum) pairs, all must hold; effect values are the
# *maximum* multiplier (scaled by the caller's magnitude draw, 0..1).
TRAITS: "dict[str, dict]" = {
    "playmaker":          (("vision", 80), ("passing", 78), ("creativity", 75)),
    "crosser":            (("crossing", 82),),
    "free_kick_specialist": (("ball_striking", 86), ("finishing", 78)),
    "speedster":          (("sprint_speed", 9.2),),
    "runner":             (("stamina", 85),),
    "stopper":            (("tackling", 85), ("positioning", 78)),
    "aerial_threat":      (("heading", 82), ("jumping", 78)),
    "anchor_midfielder":  (("tackling", 78), ("positional_discipline", 75)),
    "precision_passer":   (("passing", 88),),
    "aerial_kicker":      (("ball_striking", 82), ("passing", 78)),
    "slide_leader":       (("tackling", 86), ("aggression", 78)),
    "scoring_fullback":   (("finishing", 80), ("sprint_speed", 8.5)),
    "winger_fullback":    (("crossing", 70), ("sprint_speed", 8.8), ("dribbling_tendency", 60)),
    "dribbler":           (("dribbling", 84), ("dribbling_tendency", 65)),
    "quick_reflexes":     (("decision_speed", 85), ("agility", 80)),
    "keeper_flier":       (("jumping", 80),),
    "keeper_distributor": (("ball_striking", 78),),
    "captain":            (("composure", 82), ("aggression", 70), ("positioning", 78)),
}

# which §13 attributes each trait boosts (bounded multipliers, scaled by draw)
TRAIT_ATTRS: "dict[str, dict[str, float]]" = {
    "playmaker":           {"vision": 0.25, "passing": 0.18, "creativity": 0.20},
    "crosser":             {"crossing": 0.28, "vision": 0.10},
    "free_kick_specialist": {"ball_striking": 0.30, "finishing": 0.12},
    "speedster":           {"sprint_speed": 0.06},            # S.I.; careful & small
    "runner":              {"stamina": 0.14, "recovery": 0.12},
    "stopper":             {"tackling": 0.28, "positioning": 0.15},
    "aerial_threat":       {"heading": 0.30, "jumping": 0.14},
    "anchor_midfielder":   {"tackling": 0.20, "positional_discipline": 0.18},
    "precision_passer":    {"passing": 0.26, "vision": 0.14},
    "aerial_kicker":       {"ball_striking": 0.24, "passing": 0.10},
    "slide_leader":        {"tackling": 0.26, "aggression": 0.12},
    "scoring_fullback":    {"finishing": 0.26, "ball_striking": 0.14},
    "winger_fullback":     {"crossing": 0.26, "dribbling": 0.14},
    "dribbler":            {"dribbling": 0.30, "agility": 0.12},
    "quick_reflexes":      {"decision_speed": 0.28, "agility": 0.12},
    "keeper_flier":        {"jumping": 0.28, "heading": 0.18},
    "keeper_distributor":  {"passing": 0.24, "vision": 0.12},
    "captain":             {},                                  # team effect, not attrs
}

_FULLBACK_SLOTS = (1, 2, 3, 4)
_MIDFIELD_SLOTS = (5, 6, 7, 8)


def derive_traits(profile: PlayerProfile, slot: "int | None" = None) -> "set[str]":
    """Derive the trait set from profile ratings (and role slot, where it
    matters — keepers and fullbacks). Pure: no RNG."""
    out = set()
    for name, thresholds in TRAITS.items():
        # keeper traits only apply to the keeper (slot 0)
        if name.startswith("keeper_"):
            if slot != 0:
                continue
        # fullback-bombing traits only apply to defenders
        if name in ("scoring_fullback", "winger_fullback") \
                and slot not in _FULLBACK_SLOTS:
            continue
        if name == "anchor_midfielder" and slot not in _MIDFIELD_SLOTS:
            continue
        # keeper_flier derives from a jump specialism: high jumping or sweep-
        # command composure (a high-flying keeper reaches high balls)
        if name == "keeper_flier":
            if profile.jumping >= 80 or profile.composure >= 78:
                out.add(name)
            continue
        ok = all(getattr(profile, attr) >= mn for attr, mn in thresholds)
        if ok:
            out.add(name)
    return out


def trait_effect(name: str, magnitude: float) -> dict:
    """Bounded per-attribute boosts for a trait, scaled by `magnitude` (0..1)."""
    attrs = TRAIT_ATTRS.get(name, {})
    m = min(1.0, max(0.0, magnitude))
    return {a: v * m for a, v in attrs.items()}


def apply_trait_effects(profile: PlayerProfile, traits: "set[str]",
                        magnitude: float) -> PlayerProfile:
    """A copy of the profile with trait boosts folded in (never exceeds a
    hard attribute ceiling)."""
    p = PlayerProfile(name=profile.name, **{
        k: getattr(profile, k) for k in profile.attribute_keys()
    })
    for name in traits:
        for attr, boost in trait_effect(name, magnitude).items():
            base = getattr(p, attr)
            setattr(p, attr, min(115.0, base * (1.0 + boost)))
    return p


def leadership_score(profile: PlayerProfile) -> float:
    """0..100 — how much of a leader this player is (calm + aggressive +
    well-positioned)."""
    return (0.4 * profile.composure + 0.3 * profile.aggression
            + 0.3 * profile.positioning)


def captain_effect(trait: "str | None", score_diff: float, minute: float) -> float:
    """0..0.25 — the rally a captain adds to team focus. Bigger when chasing
    late; absent when there is no recognised captain. (Feeds coordination.)"""
    if trait != "captain":
        return 0.0
    chasing = 0.08 if score_diff < 0.0 else 0.0
    late = 0.05 if minute >= 70.0 else 0.0
    return min(0.25, 0.05 + chasing + late)
