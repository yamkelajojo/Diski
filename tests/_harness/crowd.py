"""Deterministic layered-crowd behavioural model (user decision: layered).

Encodes the two crowd scales the engine must support:

* STADIUM — instanced Mass crowd (tens of thousands) treated as behavioural
  *segments* (the Kop, the main stand, the away end) with segment-level
  reaction delays and intensity envelopes. Per-agent detail is LOD'd away.
* COMMUNITY — suburban/rural grounds with a small number of hand-placed,
  individually varied spectators (vendors, kids on fences, drummers).

Reactions are *event-driven* (goal, save, tackle, near miss, card, corner),
never a timed "play cheer.wav" loop (Spec §39/CROWD-001).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


class Environment:
    STADIUM = "professional"
    SUBURBAN = "suburban"
    RURAL = "rural"


@dataclass
class CrowdEvent:
    kind: str            # 'goal','save','tackle','near_miss','card','corner','foul'
    intensity: float     # 0..1 raw event importance
    match_minute: float


VALID_EVENTS = {"goal", "save", "tackle", "near_miss", "card", "corner", "foul"}


@dataclass
class Segment:
    """A stadium stand/die-hard/away block with its own reaction profile."""
    label: str
    baseline_noise: float       # resting chant/volume floor
    reaction_delay_s: float     # latency before responding to events
    animation_bias: float       # propensity for flags/jumping etc.

    def react(self, event: CrowdEvent, now: float) -> float:
        """Segment response intensity, delayed by its reaction latency."""
        if now < event.match_minute + self.reaction_delay_s:
            return self.baseline_noise
        return min(self.baseline_noise + event.intensity, 1.0)


@dataclass
class CommunityCrowdViewer:
    """A single hand-placed spectator with individual variety."""
    role: str                 # 'vendor','drummer','kid_on_fence','standing','seated'
    enthusiasm: float         # 0..1
    reacts_to: tuple = ("goal", "near_miss", "tackle")

    def respond(self, event: CrowdEvent) -> float:
        if event.kind not in self.reacts_to:
            return 0.0
        return min(self.enthusiasm * event.intensity, 1.0)


def build_game_crowd(seed: int, environment: str, base_attendance: int) -> "list[CommunityCrowdViewer]":
    """Deterministic small-venue crowd (suburban/rural): roles drawn from a
    location-appropriate mix, king-of-the-fence kids only at community
    grounds, vendors present."""
    rng = random.Random(seed)
    roles = {
        "suburban": ["vendor", "drummer", "kid_on_fence", "standing", "seated", "seated"],
        "rural": ["vendor", "drummer", "standing", "standing", "kid_on_fence", "seated"],
        "professional": ["seated"] * 4 + ["standing"],
    }[environment]
    viewers = []
    for _ in range(base_attendance):
        role = rng.choice(roles)
        viewers.append(
            CommunityCrowdViewer(
                role=role,
                enthusiasm=rng.uniform(0.35, 1.0),
                reacts_to=("goal", "near_miss", "tackle", "foul") if role != "vendor" else ("goal",),
            )
        )
    return viewers


def intensity_profiles_match(event: CrowdEvent) -> bool:
    """Validate a crowd event: known kind + bounded intensity.

    Returns True for a valid event and raises for unknown kinds / out-of-range
    intensity (the contract the engine's event feed must uphold).
    """
    if event.kind not in VALID_EVENTS:
        raise AssertionError(f"unknown crowd event kind: {event.kind!r}")
    if not 0.0 <= event.intensity <= 1.0:
        raise AssertionError(f"crowd intensity out of range: {event.intensity}")
    return True
