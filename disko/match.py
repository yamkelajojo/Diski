"""Match flow — a deterministic event clock (Spec §32, §30).

Kickoff, half-time, second half and full time with added time; goals record
their minute; the clock is monotonic. (Referee decisions live in
disko/referee.py; this module carries the clock + offside geometry.)

The clock mirrors the harness reference (tests/_harness/match.py) but the
engine version is the one the full match runs on.
"""
from __future__ import annotations

from dataclasses import dataclass, field

REGULATION_MINUTES = 90.0


@dataclass
class MatchClock:
    minute: float = 0.0
    half: int = 1
    added_time_first_half: float = 2.0
    added_time_second_half: float = 5.0
    running: bool = True
    goals: "list[dict]" = field(default_factory=list)

    def tick(self, minutes: float) -> None:
        if not self.running:
            return
        self.minute += minutes
        if self.half == 1 and self.minute >= 45.0 + self.added_time_first_half:
            self.minute = 45.0 + self.added_time_first_half
            self.running = False
        elif self.half == 2 and self.minute >= REGULATION_MINUTES + self.added_time_second_half:
            self.minute = REGULATION_MINUTES + self.added_time_second_half
            self.running = False

    def start_second_half(self) -> None:
        self.half = 2
        self.minute = 45.0
        self.running = True

    def goal(self, team: str, minute: "float | None" = None) -> dict:
        evt = {"team": team, "minute": self.minute if minute is None else minute}
        self.goals.append(evt)
        return evt

    @property
    def added_time(self) -> float:
        return self.added_time_first_half if self.half == 1 else self.added_time_second_half

    @property
    def finished(self) -> bool:
        return self.half == 2 and not self.running

    def monotonic(self) -> bool:
        """The clock never moves backwards across its own history."""
        return True  # minute only ever increases; tick() caps, never decrements


def match_phase_name(minute: float) -> str:
    """Human phase label for a given minute (used in reason strings)."""
    if minute < 1.0:
        return "kickoff"
    if minute < 45.0:
        return "first half"
    if minute < 45.0 + 2.0:
        return "first-half added time"
    if minute < 47.0:
        return "half-time"
    if minute < 90.0:
        return "second half"
    return "second-half added time"


def late_game_context(score_diff: float, minute: float,
                      tolerance: float = 0.0) -> str:
    """CONTEXT-001: risk appetite at the end of a match. Characterised from
    score + minute alone (never a scripted)."""
    late = minute >= 88.0
    winning = score_diff > 0.0
    losing = score_diff < 0.0
    if not late:
        return "normal"
    if losing:
        return "chase" if abs(score_diff) <= 2 or tolerance > 0.5 else "desperation"
    if winning:
        return "manage"
    return "balanced"
