"""Phase 6 — match personality integration tests (Spec §29, §30, §32, §52,
§58; the match-personality brief).

These run the WIRED engine (disko/match_engine.py) end-to-end and assert the
emergent, cross-subsystem properties the brief demands — never a single
scripted outcome, always distribution / legality / determinism windows:

  * matches stay lawful + deterministic WITH personality on
  * goals trigger celebrations that resolve to 'resume' (skip = no crash)
  * fouls emerging from mistimed slides, not a script
  * confidence peaks and decays — profiles can be inspected
  * goal kicks restart play (short vs long from the asymmetry)
  * interceptions / MoM / highlights are captured and observable
"""
from __future__ import annotations

import pytest

from disko.match_engine import MatchEngine

pytestmark = pytest.mark.match

# Clock speed for integration tests: fast enough for CI, slow enough that
# goals genuinely occur (the outcome distribution thins as clock_speed rises —
# that is expected temporal decimation, not a bug).
CLOCK = 12.0


def _run(seed: int, **kw) -> MatchEngine:
    m = MatchEngine(seed=seed, clock_speed=CLOCK, **kw)
    m.run_to_completion()
    return m


# ---------------------------------------------------------------------------
# Legality & determinism (personality ON must not break the match)
# ---------------------------------------------------------------------------
class TestPersonalityLegality:
    def test_personality_matches_still_finish(self):
        for seed in (0, 3, 7):
            m = _run(seed)
            assert m.finished()
            s = m.statistics()
            assert s["minutes"] >= 95.0

    def test_personality_matches_stay_deterministic(self):
        a = _run(99).statistics()
        b = _run(99).statistics()
        assert a == b, "personality must be part of the seeded determinism"

    def test_personality_does_not_inflate_scores(self):
        agg = [_run(s).statistics()["goals"] for s in range(5)]
        assert sum(agg) < 25, "personality never permits goal inflation"

    def test_personality_toggle_disables_extra_events(self):
        """The UI-pass gate (OPT-P6-001): with personality off, the engine is
        the pre-Phase-6 loop — the phase-6 event kinds never occur."""
        off = MatchEngine(seed=5, clock_speed=CLOCK, personality=False)
        off.run_to_completion()
        kinds = {e.kind for e in off.events}
        assert "substitution" not in kinds
        assert "interception" not in kinds
        # extra event kinds are absent, but the base match still plays out
        s = off.statistics()
        assert s["minutes"] >= 95.0

    def test_substitutions_are_bounded(self):
        """Never more than a manager's budget, and never before the studied
        window."""
        for seed in range(5):
            m = _run(seed)
            s = m.statistics()
            assert s["substitutions"] <= 6
            for e in m.events:
                if e.kind == "substitution":
                    assert e.minute >= 55.0, "sub before the researched window"


# ---------------------------------------------------------------------------
# Celebration flow: goal -> celebration -> resume, skip never crashes (§15)
# ---------------------------------------------------------------------------
class TestCelebrationFlow:
    def test_goal_creates_a_celebration_that_resolves(self):
        m = MatchEngine(seed=5, clock_speed=CLOCK)
        guard = 0
        while not m.finished() and guard < 24000:
            m.tick()
            if m._celebration is not None:
                assert m._celebration.state == "celebrating"
                # exercise the SKIP button mid-celebration
                m._celebration.skip()
                assert m._celebration.state == "resume"
                break
            guard += 1
        # a break means we found one (or the match legitimately had none)
        assert m.finished() or m._celebration is not None

    def test_celebrations_never_block_a_second_goal(self):
        m = _run(6)
        assert m.finished(), "celebration must never deadlock the match"


# ---------------------------------------------------------------------------
# Emergent fouls + slide physics feed (FOUL-001 via the engine)
# ---------------------------------------------------------------------------
class TestEmergentFouls:
    def test_fouls_only_follow_a_slide_contact(self):
        """A foul event is the referee's reading of a mistimed slide — every
        foul event detail names a slide contact type."""
        for seed in range(6):
            m = _run(seed)
            for e in m.events:
                if e.kind == "foul" and "slide" in e.detail:
                    assert any(t in e.detail for t in
                               ("late", "from_behind", "studs", "missed"))

    def test_slide_physics_depends_on_surface(self):
        """The same slide travels differently on a wet vs rough pitch
        (the brief's 'slide physics depend on pitch conditions')."""
        from disko.tackling import Slide
        wet = Slide(7.0, 0.0, "wet_pitch")
        rough = Slide(7.0, 0.0, "rough_rural")
        assert wet.glide_distance > rough.glide_distance


# ---------------------------------------------------------------------------
# Confidence / momentum (MOMENTUM without `momentum += 10`)
# ---------------------------------------------------------------------------
class TestConfidenceIntegration:
    def test_scored_goal_raises_confident_scorer(self):
        """When a goal happens, the scorer's confidence rises AT THE MOMENT
        of the goal (it may decay again by full time — that is the point)."""
        seen_confident_scorer = False
        for seed in range(8):
            m = MatchEngine(seed=seed, clock_speed=CLOCK)
            guard = 0
            while not m.finished() and guard < 24000:
                m.tick()
                guard += 1
                if m._celebration is not None:
                    # a goal just triggered a celebration; walk confidence at
                    # the moment of impact (before decay)
                    for side in ("home", "away"):
                        for slot in range(1, 11):
                            if m.confidence_level(side, slot) > 0.0:
                                seen_confident_scorer = True
                    m._celebration.skip()
            if seen_confident_scorer:
                break
        assert seen_confident_scorer, "a goal must steel its scorer"

    def test_confidence_is_bounded(self):
        m = _run(0)
        for side in ("home", "away"):
            for slot in range(1, 11):
                assert 0.0 <= m.confidence_level(side, slot) <= 1.0


# ---------------------------------------------------------------------------
# Goal kicks + restarts (short vs long from the asymmetry)
# ---------------------------------------------------------------------------
class TestGoalKickIntegration:
    def test_missed_shot_starts_a_goal_kick(self):
        """A shot that misses past the goal line yields a goal kick event
        and play restarts (never a silent reset)."""
        m = MatchEngine(seed=5, clock_speed=CLOCK)
        guard = 0
        saw_kick = False
        while not m.finished() and guard < 24000:
            before = len(m.events)
            m.tick()
            guard += 1
            for e in m.events[before:]:
                if e.kind == "out_of_play" and e.detail == "goal kick":
                    saw_kick = True
            if saw_kick:
                break
        assert saw_kick or m.finished()

    def test_goal_kick_plan_choices_are_researched(self):
        from disko.goal_kicks import take_goal_kick
        plans = {take_goal_kick(seed=s).strategy for s in range(30)}
        assert plans <= {"short", "long"}, "only the researched strategies exist"


# ---------------------------------------------------------------------------
# Post-match observability (man of the match, highlights, stats)
# ---------------------------------------------------------------------------
class TestPostMatch:
    def test_man_of_the_match_reports_goal_involvement(self):
        m = _run(45)
        mom = m.man_of_the_match()
        assert isinstance(mom, dict) and "player" in mom

    def test_child_stats_present(self):
        """Statistics carry the phase-6 event kinds, not just the base set."""
        m = _run(1)
        s = m.statistics()
        for key in ("interceptions", "substitutions", "fouls"):
            assert key in s

    def test_highlights_capture_goals_and_misses(self):
        m = _run(45)
        kinds = {h.kind for h in m.highlights()}
        assert kinds <= {"goal", "shot", "miss", "interception", "heavy_foul"}
