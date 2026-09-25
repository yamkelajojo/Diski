"""Celebration control flow + highlight capture (Spec §15, §52; brief:
"skip-celebration UI: goal triggers celebration then match resumes, no crash;
highlight capture/replay of goals AND misses, post hits with continuing play,
heavy fouls, nice shots, keeper saves, quick build-up assists").

* CelebrationTimeline is the HEADLESS half of the skip-celebration UI: goal ->
  timeline (celebrating -> finishing -> resume); `skip()` jumps straight to
  `resume`. The renderer buttons call this; the match engine only ever sees
  'celebrating' or 'resume', and resume is always reachable, so skipping
  cannot crash the match.
* HighlightReel indexes moments from the event log with their context; a post
  hit is captured with `ball_live=True` (play continues) — a renderer can
  replay it without the sim swallowing the moment.
"""
from __future__ import annotations

from dataclasses import dataclass

# The full palette of capturable moments (they brief enumerates exactly these)
HIGHLIGHT_KINDS = frozenset({
    "goal", "miss", "post", "heavy_foul", "shot", "save",
    "assist_build_up", "interception", "one_touch_sequence",
})

_CELEBRATION_SECONDS = 3.0


class CelebrationTimeline:
    """Goal celebration as a stateful, skippable control flow."""

    STATES = ("celebrating", "finishing", "resume")

    def __init__(self, minute: float = 0.0):
        self.minute = minute
        self.elapsed = 0.0
        self.state = "celebrating"

    def advance(self, dt: float) -> None:
        if self.state == "celebrating":
            self.elapsed += dt
            if self.elapsed >= _CELEBRATION_SECONDS:
                self.state = "finishing"
        elif self.state == "finishing":
            self.state = "resume"

    def skip(self) -> None:
        """Skip-celebration: jump straight to resume (never raises)."""
        self.state = "resume"

    @property
    def still_celebrating(self) -> bool:
        return self.state != "resume"


@dataclass
class CapturedMoment:
    kind: str
    minute: float
    ball_live: bool = True
    sequence: "list[str] | None" = None
    detail: str = ""

    def __post_init__(self):
        if self.kind not in HIGHLIGHT_KINDS:
            raise KeyError(f"unknown highlight kind {self.kind!r}")


def moment_kind(name: str) -> str:
    """Normalise an event kind into a capturable moment name."""
    alias = {"goal": "goal", "miss": "miss", "post": "post",
             "foul": "heavy_foul", "shot": "shot", "save": "save",
             "assist": "assist_build_up", "interception": "interception"}
    return alias.get(name, name)


def is_goal_moment(name: str) -> bool:
    return moment_kind(name) == "goal"


class HighlightReel:
    """Ordered, bounded capture stream over the event log."""

    def __init__(self, max_len: int = 40):
        self.max_len = max_len
        self.moments: "list[CapturedMoment]" = []

    def feed(self, moment: "CapturedMoment | str", minute: float = 0.0):
        m = moment if isinstance(moment, CapturedMoment) \
            else CapturedMoment(kind=moment_kind(moment), minute=minute)
        self.moments.append(m)
        if len(self.moments) > self.max_len:
            self.moments = self.moments[-self.max_len:]
        return self
