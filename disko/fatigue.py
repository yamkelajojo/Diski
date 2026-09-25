"""Fatigue — a physiological, two-bucket model (Spec §28, FAT-001/002).

Grounded in match-analysis literature rather than arbitrary thresholds:

  * transient (anaerobic) fatigue  — ATP-PCr / glycolytic stress fills fast
    during high-intensity work and recovers within seconds to minutes at rest;
    drives *immediate* power loss (top speed, acceleration, reaction).
    Ref: high-intensity running in the 5 min after the most intense period
    drops ~12% [1]; lactate accumulation does NOT cause fatigue [1].
  * accumulating (aerobic) fatigue — muscle-glycogen depletion + fluid loss
    + thermoregulatory stress accumulate slowly across the match and barely
    recover in-game; drives *late-game* decline (final-15-min high-intensity
    drops in ~40% of players; post-match sprint ~-3% [1][2]).

Both buckets are continuous integrals of work — there are no load thresholds,
so accumulation is progressive by construction (FAT-002), and the rider
attributes from §13 (stamina, recovery) scale the gains/decays.

[1] PMC3426724 "Metabolic Limitations of Performance and Fatigue in Football"
[2] Open Sports Sciences Journal 10:52 "Fatigue and Recovery in Soccer"
"""
from __future__ import annotations

import math

from disko.player import PlayerProfile

# Output ceilings (fraction of attribute). Conservative, published-scale:
# transient sprint decrement ~12% in the minutes after peak intensity,
# post-match sprint ~ -3%, jump ~ -4.4% => late-game overall ceiling ~8% speed.
ACUTE_SPEED_CEIL = 0.12
CHRONIC_SPEED_CEIL = 0.08
ACUTE_TECH_CEIL = 0.15
CHRONIC_TECH_CEIL = 0.22
REACTION_FACTOR = 0.30   # reaction time stretch at full fatigue (0.7-0.9 s sweet spot)
DECISION_FACTOR = 0.25   # decision-quality erosion at full fatigue


def _clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


class FatigueModel:
    """Per-player fatigue state with a deterministic, smooth integrator."""

    def __init__(self, stamina: float = 70.0, recovery: float = 70.0):
        self.stamina = stamina          # 0..100 — how fast load accumulates
        self.recovery = recovery        # 0..100 — how fast load clears
        self.acute = 0.0                # transient (anaerobic) 0..1
        self.chronic = 0.0              # accumulating (aerobic) 0..1

    # -- gains / decays (per second of match time) ----------------------
    def gain_factor(self) -> float:
        """Athlete quality: lower stamina -> faster accumulation."""
        return 1.6 - self.stamina / 100.0

    def acute_gain(self, intensity: float) -> float:
        """ATP-PCr/glycolytic demand ~ intensity^2 (explosive work is super-
        linear in cost)."""
        return 0.10 * self.gain_factor() * (intensity ** 2)

    def acute_decay(self, rest: float) -> float:
        """PCr resynthesis ~ exponential; recovery attribute scales the rate."""
        return 0.045 * (0.5 + self.recovery / 100.0) * rest

    def chronic_gain(self, intensity: float, speed_frac: float) -> float:
        """Glycogen/fluid cost ~ distance covered at effort (linear in
        distance, weighted by intensity)."""
        return 0.0009 * self.gain_factor() * (0.4 + intensity) * speed_frac

    def chronic_decay(self) -> float:
        """Almost no in-match replenishment (~1%/min at elite recovery)."""
        return 0.00016 * (0.5 + self.recovery / 100.0)

    # -- update ---------------------------------------------------------
    def update(self, dt: float, speed: float, max_speed: float,
               pressing: bool = False, collided: bool = False,
               accelerating: bool = False) -> None:
        """Advance the model by dt seconds of match time.

        speed / max_speed -> intensity in 0..1; pressing and accelerating add
        an anaerobic surcharge; collisions add a burst of transient load.
        """
        speed_frac = _clamp01(speed / max(max_speed, 1e-6))
        intensity = speed_frac
        if accelerating:
            intensity = _clamp01(intensity + 0.25)
        if pressing:
            intensity = _clamp01(intensity + 0.2)
        intensity = _clamp01(intensity)

        rest = 1.0 - speed_frac
        self.acute = _clamp01(self.acute + self.acute_gain(intensity) * dt
                              - self.acute_decay(rest) * dt)
        if collided:
            self.acute = _clamp01(self.acute + 0.02)
        self.chronic = _clamp01(self.chronic + self.chronic_gain(intensity, speed_frac) * dt
                                - self.chronic_decay() * dt)

    # -- cumulative readouts -------------------------------------------
    @property
    def overall(self) -> float:
        """Dominant fatigue signal 0..1."""
        return _clamp01(self.acute + self.chronic)

    @property
    def speed_factor(self) -> float:
        """Multiplier on top speed (0..1)."""
        loss = ACUTE_SPEED_CEIL * self.acute + CHRONIC_SPEED_CEIL * self.chronic
        return 1.0 - loss

    @property
    def tech_factor(self) -> float:
        """Multiplier on technical execution (touch/pass/shoot)."""
        loss = ACUTE_TECH_CEIL * self.acute + CHRONIC_TECH_CEIL * self.chronic
        return 1.0 - loss

    @property
    def reaction_stretch(self) -> float:
        """Multiplier on reaction/info latency (>= 1)."""
        return 1.0 + REACTION_FACTOR * self.overall

    @property
    def decision_penalty(self) -> float:
        """0..1 probability the player picks a *lower-utility* (safer/slower)
        action under cognitive fatigue."""
        return DECISION_FACTOR * self.overall

    def pressing_factor(self) -> float:
        """Multiplier on pressing intensity (>= 0)."""
        return 1.0 - 0.35 * self.overall


def from_profile(profile: PlayerProfile) -> FatigueModel:
    """Build a fresh model from §13 stamina/recovery ratings."""
    return FatigueModel(stamina=profile.stamina, recovery=profile.recovery)


def apply_to_profile(profile: PlayerProfile, fatigue: FatigueModel) -> PlayerProfile:
    """Return the degraded profile used for execution this tick.

    Derived by scaling the sprint_speed / acceleration / decision-speed /
    technical execution attributes using the fatigue factors — never by
    teleporting the player or faking a result.
    """
    p = PlayerProfile(name=profile.name, **{
        k: getattr(profile, k) for k in profile.attribute_keys()
    })
    f = fatigue.speed_factor
    p.sprint_speed = profile.sprint_speed * f
    p.acceleration = profile.acceleration * f
    p.agility = profile.agility * (1.0 - 0.5 * fatigue.overall)
    p.decision_speed = profile.decision_speed * (1.0 - 0.4 * fatigue.overall)
    return p
