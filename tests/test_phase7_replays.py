"""Phase 7 — cinematic replay direction (the user directive: replays must be
cinematic, movie-like, perfectly timed, cohesive and seamless; slow motion
sometimes when a player strikes the ball, then speed up again — slight
things, all flowing).

Test-first contract for disko/replays.py. The replay DIRECTOR is the headless
half of the UE5 camera: it receives the event log and produces a DETERMINISTIC
shot list with timing, angles and speed-ramps. The timing is always legal
(shots never overlap, never out-of-range, always monotonically ordered), and
the speed ramp follows a real slow-mo envelope: slow into the strike, snap
back after it (no discontinuities, no negative time).
"""
from __future__ import annotations

import pytest

from disko.replays import (
    CINEMATIC_ANGLES,
    ReplayDirector,
    build_shot_list,
    is_ramped,
    speed_at,
)

pytestmark = pytest.mark.match


# ---------------------------------------------------------------------------
# Timing legality & seamlessness (the core contract)
# ---------------------------------------------------------------------------
class TestTimingLegality:
    def test_shot_list_is_monotonically_ordered(self):
        events = [("shot", 12.0), ("goal", 12.4), ("save", 30.1), ("goal", 61.0)]
        shots = build_shot_list(events, seed=0)
        times = [s["time"] for s in shots]
        assert times == sorted(times), "replay shots must run in time order"

    def test_shots_never_overlap(self):
        events = [("goal", 10.0), ("goal", 10.2), ("goal", 10.4), ("goal", 60.0)]
        shots = build_shot_list(events, seed=0)
        for a, b in zip(shots, shots[1:]):
            assert a["time"] + a["window_s"] <= b["time"] + 1e-6, \
                "replay windows must not overlap (seamlessness)"

    def test_shot_windows_bounded(self):
        shots = build_shot_list([("goal", 45.0)], seed=0)
        assert 2.0 <= shots[0]["window_s"] <= 9.0

    def test_shot_time_is_parent_event_time(self):
        """'perfectly timed': a replay of a goal is anchored to the goal's own
        minute, not resampled."""
        shots = build_shot_list([("goal", 73.5)], seed=0)
        assert abs(shots[0]["time"] - 73.5) < 1e-6


# ---------------------------------------------------------------------------
# Slow-motion envelope (strike -> slow -> snap back)
# ---------------------------------------------------------------------------
class TestSpeedRamp:
    def test_speed_ramp_slows_at_the_strike(self):
        """"slow mo when the player is kicking" — minimum playback speed at
        the moment of contact."""
        for t in (0.3, 0.5, 0.7):
            assert speed_at(t, strike_t=0.5) < 1.0

    def test_speed_recovers_after_strike(self):
        assert speed_at(0.95, strike_t=0.5) > speed_at(0.5, strike_t=0.5)

    def test_speed_is_continuousand_bounded(self):
        """No jumps: the ramp is continuous (smooth), and never below a floor
        or above 1.0 normal speed."""
        prev = None
        for i in range(101):
            s = speed_at(i / 100, strike_t=0.5)
            assert 0.15 <= s <= 1.0
            if prev is not None:
                assert abs(s - prev) < 0.35, "speed ramp must be smooth"
            prev = s

    def test_is_ramped_flags_the_slow_mo_moment(self):
        assert is_ramped("shot") is True
        assert is_ramped("goal") is True
        assert is_ramped("heavy_foul") is True


# ---------------------------------------------------------------------------
# Cinematic direction (angles, moods)
# ---------------------------------------------------------------------------
class TestCinematicAngles:
    def test_angle_palette_nonempty(self):
        assert len(CINEMATIC_ANGLES) >= 5
        for name in CINEMATIC_ANGLES:
            assert CINEMATIC_ANGLES[name]["yaw"] is not None
            assert CINEMATIC_ANGLES[name]["pitch"] is not None

    def test_goal_gets_closeup_or_wide(self):
        """A goal replay must look like a movie: dramatic angles, not the
        broadcast default."""
        events = [("goal", 50.0)]
        shots = build_shot_list(events, seed=1)
        assert shots[0]["angle"] != "broadcast"

    def test_director_is_deterministic(self):
        events = [("shot", 12.0), ("goal", 12.4), ("save", 30.1)]
        a = build_shot_list(events, seed=5)
        b = build_shot_list(events, seed=5)
        assert a == b

    def test_director_handles_empty_event_log(self):
        assert build_shot_list([], seed=0) == []

    def test_director_prioritises_important_moments(self):
        events = [("pass", 10.0), ("pass", 10.5), ("goal", 11.0)]
        shots = ReplayDirector(max_shots=1).direct(events, seed=0)
        assert shots and shots[0]["kind"] in ("goal", "shot", "heavy_foul", "save")
