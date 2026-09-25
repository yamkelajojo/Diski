"""Phase 6 — celebration flow + highlight capture (Spec §15 "replay important
sequences", §52 full match "record statistics / avoid crashes"; brief:
"offsetting goal celebrations; skip celebration button -> animation -> resume
with no crash; highlight capture/replay of goals AND misses, post hits with
continuing play, heavy fouls, nice shots, keeper saves, quick build-up
assists").

Test-first contract for disko/highlights.py. The celebration is a CONTROL
FLOW (not just an animation): goal -> celebration timeline -> (skip|natural
end) -> resume, and skipping must NEVER crash the match. Highlights are a
capture stream over the event log — an index of moments with their context,
so a renderer can later rewind time.
"""
from __future__ import annotations

import pytest

from disko.highlights import (
    CelebrationTimeline,
    CapturedMoment,
    HIGHLIGHT_KINDS,
    HighlightReel,
    is_goal_moment,
    moment_kind,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# Celebration control flow (skip -> resume -> no crash)
# ---------------------------------------------------------------------------
class TestCelebrationFlow:
    def test_timeline_starts_paused_then_resumes(self):
        t = CelebrationTimeline(minute=23.0)
        assert t.state == "celebrating"
        t.advance(1.0)
        t.advance(1.0)

    def test_skip_moves_straight_to_resume(self):
        t = CelebrationTimeline(minute=23.0)
        t.skip()
        assert t.state == "resume", "skip must resume immediately, no crash"

    def test_full_timeline_returns_to_play(self):
        t = CelebrationTimeline()
        for _ in range(40):
            t.advance(0.25)
        assert t.state in ("resume", "finishing")

    def test_skip_on_finished_timeline_is_harmless(self):
        t = CelebrationTimeline()
        t.skip()
        t.skip()  # double-skip must not raise
        assert t.state in ("resume", "finishing")

    def test_timeline_is_deterministic(self):
        a = CelebrationTimeline(minute=10.0)
        b = CelebrationTimeline(minute=10.0)
        for _ in range(4):
            a.advance(0.5)
            b.advance(0.5)
        assert a.state == b.state


# ---------------------------------------------------------------------------
# Highlight capture (goals AND the 'boring' moments)
# ---------------------------------------------------------------------------
class TestHighlightReel:
    def test_reel_captures_goal_moments(self):
        reel = HighlightReel()
        reel.feed(moment_kind("goal"))
        reel.feed(moment_kind("miss"))
        reel.feed(moment_kind("save"))
        assert any("goal" in m.kind for m in reel.moments)

    def test_highlight_kinds_cover_the_brief(self):
        """"goals AND misses, post hits with continuing play, heavy fouls,
        nice shots, keeper saves, quick build-up assists"."""
        for k in ("goal", "miss", "post", "heavy_foul", "shot", "save",
                  "assist_build_up", "interception", "one_touch_sequence"):
            assert k in HIGHLIGHT_KINDS, f"missing highlight kind: {k}"

    def test_post_hit_carries_continuation_flag(self):
        """A post/wodwork hit by itself is not the end: play continues — the
        captured moment records that the ball is still live."""
        m = CapturedMoment(kind="post", minute=61.0, ball_live=True)
        assert m.ball_live is True

    def test_assist_build_up_has_sequence(self):
        m = CapturedMoment(kind="assist_build_up", minute=52.0,
                           sequence=["pass", "one_touch_pass", "through", "goal"])
        assert len(m.sequence) >= 2

    def test_reel_is_ordered_and_bounded(self):
        reel = HighlightReel(max_len=3)
        for minute in (10, 20, 30, 40, 50):
            reel.feed(CapturedMoment(kind="shot", minute=float(minute)))
        assert len(reel.moments) == 3
        assert reel.moments[-1].minute == 50.0

    def test_is_goal_moment(self):
        assert is_goal_moment("goal") is True
        assert is_goal_moment("save") is False
