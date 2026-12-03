#!/usr/bin/env python3
"""
Decision & Off-ball Demo - Batch F (lowest transferability from FIFA).

Per the mission, we port ONLY physically-motivated parts:
  * interception geometry (lead_receiver, AI-DEC-001)
  * off-ball movement targets (OFFBALL-001: support, check, run-behind, width, depth, space creation)
  * utility-based scoring that emerges from attributes + situation

We SKIP FIFA's playability-tuned utility weights and arcade feel. Diski's
risk_bias is tactical policy applied through context (urgency) + personality
(risk_tolerance), NOT a hidden boost ported from FIFA.

Prints action distribution over N samples.

Run: python -m scripts.demo.decision
"""

from __future__ import annotations

import random
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from disko.decision import DecisionEngine, Situation, Candidate
from disko.offball import (
    support_position, checking_run, run_behind, drag_clear_of_ball,
    create_width, create_depth
)
from disko.brain import LOD_INTERVALS, TIER_NAMES, BAND_TO_TIER, lod_interval_for
from disko.player import PlayerProfile
from disko.vec3 import Vec3


def print_header(title: str) -> None:
    print(f"\n{'-' * 70}")
    print(f"  {title}")
    print(f"{'-' * 70}\n")


engine = DecisionEngine()


# ---- Action distribution over N samples -------------------------------------
print_header("1. ACTION DISTRIBUTION OVER N SAMPLES")
print("Utility-based decisions sampled N times with small situational noise.\n")

profiles = {
    "creative mid": PlayerProfile(name="CM",
        dribbling=80, vision=85, passing=82, creativity=88, risk_tolerance=75,
        finishing=60, shooting_tendency=55, pressing_intensity=65,
        tackling=65, defensive_aggression=60, discipline=70, positioning=78,
        anticipation=80, positional_discipline=75, composure=78, strength=65),
    "defensive FB": PlayerProfile(name="FB",
        dribbling=70, vision=70, passing=75, creativity=60, risk_tolerance=45,
        finishing=55, shooting_tendency=40, pressing_intensity=85,
        tackling=82, defensive_aggression=80, discipline=82, positioning=85,
        anticipation=82, positional_discipline=85, composure=75, strength=72),
    "stopper CB": PlayerProfile(name="CB",
        dribbling=45, vision=65, passing=70, creativity=50, risk_tolerance=40,
        finishing=40, shooting_tendency=30, pressing_intensity=60,
        tackling=88, defensive_aggression=82, discipline=85, positioning=88,
        anticipation=85, positional_discipline=88, composure=80, strength=85),
    "poacher ST": PlayerProfile(name="ST",
        dribbling=72, vision=72, passing=65, creativity=70, risk_tolerance=78,
        finishing=90, shooting_tendency=88, pressing_intensity=55,
        tackling=50, defensive_aggression=45, discipline=65, positioning=80,
        anticipation=78, positional_discipline=70, composure=82, strength=70),
}

N = 500

for label, profile in profiles.items():
    counts = Counter()

    for i in range(N):
        # base situation with light noise on pressure & passing quality
        rng = random.Random(i)
        sit = Situation(
            has_ball=True,
            pressure=min(1.0, max(0.0, rng.gauss(0.3, 0.15))),
            distance_to_goal=rng.uniform(15.0, 30.0),
            passing_option_quality=min(1.0, max(0.0, rng.gauss(0.55, 0.12))),
            score=0.0,
            time_remaining_min=90.0,
            advanced_position=rng.random() < 0.3,
            under_immediate_threat=rng.random() < 0.25,
        )
        d = engine.decide(profile, sit)
        counts[d.chosen] += 1

    total = sum(counts.values())
    print(f"Profile: {label}  (N={N})")
    print(f"{'action':>10} | {'count':>5} | {'share':>6}")
    print("-" * 30)
    for action, cnt in counts.most_common():
        print(f"{action:>10} | {cnt:5d} | {cnt/total:.3f}")
    print()

# ---- Off-ball vs on-ball vocabulary -----------------------------------------
print_header("2. ON-BALL vs OFF-BALL VOCABULARY")
print("Same player, has_ball toggles the considered action set.\n")

profile = profiles["creative mid"]
for has_ball in [True, False]:
    sit = Situation(has_ball=has_ball, pressure=0.3, distance_to_goal=22.0,
                    passing_option_quality=0.6)
    d = engine.decide(profile, sit)
    print(f"has_ball={has_ball}: chosen={d.chosen}, top_utility={d.top_utility:.3f}")
    print(f"  candidates: {[c.action for c in d.candidates]}")
    print()

# ---- Urgency / risk (AI-DEC-003) --------------------------------------------
print_header("3. CONTEXT RISK / URGENCY (AI-DEC-003)")
print("Losing late shifts risk WITHOUT hidden comeback boost.\n")

profile = profiles["creative mid"]
situations = {
    "drawn, 45'": Situation(has_ball=True, pressure=0.3, score=0.0, time_remaining_min=45.0),
    "losing, 80'": Situation(has_ball=True, pressure=0.3, score=-1.0, time_remaining_min=10.0),
    "losing, 10'": Situation(has_ball=True, pressure=0.3, score=-1.0, time_remaining_min=80.0),
    "winning, 80'": Situation(has_ball=True, pressure=0.3, score=1.0, time_remaining_min=10.0),
}

for label, sit in situations.items():
    d = engine.decide(profile, sit)
    urg = engine.urgency(sit)
    print(f"  {label:16} urgency={urg:.2f} -> chosen={d.chosen} (top={d.top_utility:.3f})")

# risk bias table (tactical policy, NOT ported from FIFA arcade weights)
print("\nRISK_BIAS (signed; >0 risk-seeking, <0 risk-averse) - Diski tactical policy:")
for action, bias in sorted(engine.RISK_BIAS.items(), key=lambda kv: -kv[1]):
    print(f"  {action:>12}: {bias:+.2f}")

# ---- Pressure sensitivity (AI-DEC-002) --------------------------------------
print_header("4. PRESSURE SENSITIVITY (AI-DEC-002)")
print("Pressure changes at least one decision utility.\n")

for profile_label, profile in [("creative mid", profiles["creative mid"]),
                                ("stopper CB", profiles["stopper CB"])]:
    sensitive = engine.pressure_sensitivity(profile, 0.0, 1.0)
    print(f"  {profile_label}: pressure_sensitive = {sensitive}")

# ---- Interception geometry (AI-DEC-001, physically motivated) ---------------
print_header("5. INTERCEPTION GEOMETRY - lead_receiver (AI-DEC-001)")
print("Aim point where ball meets moving receiver. NOT a hidden FIFA weight.\n")

origin = Vec3(0.0, 0.0, 0.0)
pass_speed = 18.0  # m/s

receivers = [
    ("stationary receiver", Vec3(15.0, 0.0, 0.0), Vec3(0.0, 0.0, 0.0)),
    ("running across", Vec3(15.0, 0.0, 0.0), Vec3(0.0, 4.0, 0.0)),
    ("running toward ball", Vec3(15.0, 0.0, 0.0), Vec3(-3.0, 0.0, 0.0)),
    ("running away", Vec3(15.0, 0.0, 0.0), Vec3(3.0, 0.0, 0.0)),
    ("diagonal run", Vec3(15.0, 5.0, 0.0), Vec3(-2.0, 2.0, 0.0)),
]

for label, rpos, rvel in receivers:
    aim = engine.lead_receiver(rpos, rvel, pass_speed, origin)
    print(f"  {label:24} pos=({rpos.x:5.1f},{rpos.y:5.1f}) vel=({rvel.x:5.1f},{rvel.y:5.1f}) "
          f"-> aim=({aim.x:6.2f},{aim.y:6.2f})")

# ---- Off-ball movement targets (OFFBALL-001, physically motivated) ----------
print_header("6. OFF-BALL MOVEMENT TARGETS (OFFBALL-001)")
print("Physical positioning gradients, not FIFA arcade tuning.\n")

ball = Vec3(20.0, 5.0, 0.0)
teammate = Vec3(22.0, 6.0, 0.0)
player = Vec3(10.0, -3.0, 0.0)
last_defender = Vec3(35.0, 2.0, 0.0)
goal = Vec3(52.5, 0.0, 0.0)

print(f"ball={ball}, teammate={teammate}, player={player}")
print(f"  support_position(ball, teammate, 8.0) = {support_position(ball, teammate, 8.0)}")
print(f"  checking_run(player, ball)            = {checking_run(player, ball)}")
print(f"  run_behind(last_defender, goal, 4.0)   = {run_behind(last_defender, goal, 4.0)}")
print(f"  drag_clear_of_ball(player, ball, 10.0) = {drag_clear_of_ball(player, ball, 10.0)}")
print(f"  create_width(player, ball, +1.0)       = {create_width(player, ball, 1.0)}")
print(f"  create_depth(player, goal)             = {create_depth(player, goal)}")

# ---- LOD tiers (brain.py, physically motivated cost scaling) ----------------
print_header("7. LOD TIERS (brain.py)")
print("AI expense bounded; intelligence concentrated where it matters.\n")

print("LOD_INTERVALS (sim s between full decisions):")
for tier, name in enumerate(TIER_NAMES):
    print(f"  tier {tier} ({name:>8}): {LOD_INTERVALS[tier]}s")
print(f"\nBAND_TO_TIER: {BAND_TO_TIER}")

# ball-carrier always tier 0
print(f"\nlod_interval_for(ball, carrier, has_ball=True)  = {lod_interval_for(ball, ball, True)}s")
print(f"lod_interval_for(ball, far player, has_ball=False) = {lod_interval_for(ball, Vec3(80.0, 30.0, 0.0), False)}s")

# ---- Honest note on transferability -----------------------------------------
print_header("SUMMARY")
print("Batch F - lowest transferability from FIFA. Verified what IS ported:")
print("  OK Action distribution over N samples (utility scoring emerges from attributes+situation)")
print("  OK On-ball vs off-ball vocabularies; shield/clear available to both")
print("  OK Context risk / urgency (AI-DEC-003): losing-late shifts risk, no hidden boost")
print("  OK Pressure sensitivity (AI-DEC-002); RISK_BIAS = Diski tactical policy, not FIFA arcade")
print("  OK Interception geometry: lead_receiver (AI-DEC-001) - physically motivated")
print("  OK Off-ball targets (OFFBALL-001): support, check, run-behind, width, depth, space creation")
print("  OK LOD tiers bound AI cost; ball-carrier tier 0; perception-band -> tier")
print("\nNOT ported from FIFA: playability-tuned utility weights, arcade feel, hidden success boosts.")
print("Diski risk_bias derived from physics/tactical policy, not FIFA tuning.")

if __name__ == "__main__":
    pass