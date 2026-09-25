"""Physical body: height, jump, reach, headers, shoulder tussles, pacing
(user directive: height vs jumping vs ball reachability vs header success
'and sometimes a let down when the trajectory is low'; running tussles with
speed/strength/agility/tugging for BOTH attack and defence; pacing; quick
reflexes).

Height is S.I. (cm), sits beside the §13 jumping/heading ratings:
  * reach = height (eye ~head height) + a leg-power spring,
  * a taller player reaches higher, so high balls are his — but his higher
    centre of mass gives him a WORSE first-response to a low skimming ball
    (the 'let down'),
  * header success = reach vs the ball height, modulated by the heading skill,
  * a shoulder-to-shoulder tussle while running is a two-sided duel of speed +
    strength + agility + pacing, with a tug being a ref-callable offence.
"""
from __future__ import annotations

from disko.constants import SURFACES

# reach: standing reach sits fraction of height; low-ball band where the
# shorter-centred player has the edge
EYE_ANCHOR_CM = 8.0          # eye line sits ~8 cm below the crown
LOW_BALL_SWITCH_CM = 130.0   # below this the shorter-centred player has an edge


def spring(jumping: float) -> float:
    """Leg-power jump height (m) from the §13 jumping rating.
    Realistic band: ~25 cm for a non-leaper, ~60 cm for an elite leaper."""
    j = min(100.0, max(0.0, jumping)) / 100.0
    return 0.18 + j * 0.42


def reach_height(height_cm: float, jumping: float) -> float:
    """The height a player can control a ball at (m): standing reach + jump."""
    standing = max(140.0, min(210.0, height_cm)) / 100.0 * 0.96
    return standing + spring(jumping)


def contact_height(ball_z: float) -> float:
    """The controlled contact height the player must meet (m)."""
    return min(3.0, max(0.0, ball_z))


def header_success(height_cm: float, jumping: float, heading: float,
                   ball_height: float) -> float:
    """Probability a header is won/made. Reach dominates on HIGH balls; the
    lower-centre player has an edge on LOW skimming balls (the 'let down').

    ball_height in metres (2.4 m = a high cross; 0.9 m = skimming).
    """
    reach = reach_height(height_cm, jumping)
    h = contact_height(ball_height)

    if h <= LOW_BALL_SWITCH_CM / 100.0 * 1.35:       # low skimming band
        # low centre-of-mass wins: shorter players react lower & sooner
        com_advantage = max(0.0, (185.0 - height_cm) / 100.0)
        reach_term = min(0.85, 0.45 + com_advantage * 0.5)
    else:
        # high ball: taller reach wins up to the ball height
        needed = max(0.0, h - reach)
        reach_term = max(0.05, 1.0 - needed * 1.9)

    skill = max(0.0, min(100.0, heading)) / 100.0
    p = min(1.0, max(0.0, 0.55 * reach_term + 0.45 * skill))
    return round(p, 4)


def _draw(seed: int) -> float:
    x = (int(seed) ^ 0x9E3779B97F4A7C15) & ((1 << 64) - 1) or 1
    x = (x * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
    return (x >> 11) / float(1 << 53)


def tug_offence(tug_intensity: float) -> bool:
    """Whether a running tug is called a foul — deterministic, thresholded on
    the tug's own intensity (shirt-pull strength)."""
    t = min(1.0, max(0.0, tug_intensity))
    if t <= 0.0:
        return False
    if t >= 1.0:
        return True
    return t > 0.5


def shoulder_tussle(attacker_speed: float, attacker_strength: float,
                    attacker_agility: float, attacker_has_ball: bool,
                    defender_speed: float, defender_strength: float,
                    defender_agility: float, surface: str,
                    seed: int = 0) -> str:
    """Winner of a running shoulder-to-shoulder duel: 'attacker' | 'defender'
    | 'foul'. Pacing (attacker_has_ball changes the mechanics: the defender
    gets a marginal bonus for body orientation), and the surface slides/skids
    wet pitches.

    The attacker keeps the ball unless the defender clearly beats his
    speed+strength+agility+tug budget — and even pacing lets a physical
    draw go either way."""
    r = _draw(seed)
    surf = SURFACES[surface] if surface in SURFACES else SURFACES["dry_professional"]
    skid = surf.roughness * 0.4                    # rough/wet surfaces grip/skid

    # tug budget: who can use their arms/body legally
    tug = min(0.4, 0.15 + (defender_strength - attacker_strength) / 200.0)

    att_score = (0.34 * attacker_speed / 10.0
                 + 0.28 * attacker_strength / 100.0
                 + 0.24 * attacker_agility / 100.0
                 + (0.10 if attacker_has_ball else 0.0)
                 + r * 0.16 - skid)
    def_score = (0.30 * defender_speed / 10.0
                 + 0.30 * defender_strength / 100.0
                 + 0.20 * defender_agility / 100.0
                 + tug + (0.06 if not attacker_has_ball else 0.0)
                 + (1.0 - r) * 0.16 + skid * 0.5)

    if abs(att_score - def_score) < 0.06:
        return "foul" if _draw(seed + 991) < max(0.0, tug * 2.0) else \
            ("attacker" if _draw(seed + 7) < 0.5 else "defender")
    return "attacker" if att_score > def_score else "defender"


def reaction_seconds(decision_speed: float) -> float:
    """Perception-to-action latency (s) from the §13 decision_speed rating:
    quick reflexes scale the 0.7-0.9 s lit range down toward ~0.15 s."""
    d = min(100.0, max(0.0, decision_speed)) / 100.0
    return 0.16 + (1.0 - d) * 0.22
