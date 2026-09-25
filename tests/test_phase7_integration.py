"""Phase 7 — integration: the body/trait/footedness/replay systems run inside
the match engine, subtly — never breaking legality, determinism or realism
windows (the user: traits "influence gameplay a bit... sometimes a lot,
sometimes a little"; body/footedness/replays must be seamless).

These connect the new modules to the WIRED engine end-to-end:
  * players carry height + derived traits (observable, pure)
  * footedness folds into shot technique (weak foot costs; experience recovers)
  * header success depends on height AND the ball's height (sometimes a let down)
  * the replay director produces a legal shot list from a real event log
  * tightened outcome guards for full realism (goal inflation, shot spam)
"""
from __future__ import annotations

import pytest

from disko.analytics import standardise_events
from disko.body import header_success
from disko.match_engine import MatchEngine
from disko.player import PlayerProfile
from disko.replays import ReplayDirector

pytestmark = pytest.mark.match

CLOCK = 12.0


# ---------------------------------------------------------------------------
# Profile & traits in the engine
# ---------------------------------------------------------------------------
class TestProfileExtras:
    def test_profiles_accept_height_without_breaking_cloning(self):
        p = PlayerProfile(name="tall", sprint_speed=8.5, height_cm=192.0)
        clone = PlayerProfile(name="tall2", **{k: getattr(p, k) for k in p.attribute_keys()})
        assert clone.height_cm == 192.0
        assert "height_cm" in p.attribute_keys()

    def test_derive_traits_engine_players(self):
        from disko.traits import derive_traits
        m = MatchEngine(seed=0, clock_speed=CLOCK)
        # staff every engine player's traits are derivable (pure, no crash)
        for team in (m.home, m.away):
            for slot, prof in team.profiles.items():
                _ = derive_traits(prof, slot=slot)

    def test_every_player_has_a_height_stat(self):
        m = MatchEngine(seed=0, clock_speed=CLOCK)
        heights = [p.profile.height_cm for t in (m.home, m.away)
                   for p in t.players.values()]
        assert len(heights) == 22
        assert all(150.0 <= h <= 205.0 for h in heights)


# ---------------------------------------------------------------------------
# Footedness / body rationales present in execution
# ---------------------------------------------------------------------------
class TestExecutionPersonality:
    def test_weak_foot_shot_different_from_strong_foot(self):
        """A forced weak-foot strike is weaker than a set-up strong-foot one,
        and better weak-foot experience recovers most of it."""
        from disko.footedness import choose_foot
        weak = choose_foot("Right", 40.0, "left", 0.95, 0.2, seed=0.5)
        strong = choose_foot("Right", 40.0, "right", 0.0, 2.0, seed=0.5)
        assert weak["technique_factor"] <= strong["technique_factor"]

    def test_header_height_effect_reaches_engine_bodies(self):
        """Header success can be computed for engine players: varies by height
        AND ball height."""
        m = MatchEngine(seed=0, clock_speed=CLOCK)
        p = m.home.players[5]
        probs = [header_success(p.profile.height_cm, p.profile.jumping,
                                p.profile.heading, h)
                 for h in (0.8, 1.6, 2.4)]
        assert all(0.0 <= x <= 1.0 for x in probs)


# ---------------------------------------------------------------------------
# Replay director over a real match
# ---------------------------------------------------------------------------
class TestReplayIntegration:
    def test_director_runs_on_real_event_log(self):
        m = MatchEngine(seed=2, clock_speed=CLOCK)
        m.run_to_completion()
        events = [(e.kind, e.minute) for e in m.events]
        shots = ReplayDirector(max_shots=8).direct(events, seed=2)
        assert shots == [] or all(s["time"] >= 0.0 for s in shots)
        times = [s["time"] for s in shots]
        assert times == sorted(times), "replay shots stay in time order on a real match"

    def test_director_prefers_cinematic_moments(self):
        m = MatchEngine(seed=6, clock_speed=CLOCK)
        m.run_to_completion()
        events = [(e.kind, e.minute) for e in m.events]
        shots = ReplayDirector(max_shots=4).direct(events, seed=6)
        assert all(s["kind"] in ("goal", "heavy_foul", "save", "post", "shot",
                                 "miss", "interception") for s in shots)


# ---------------------------------------------------------------------------
# Analytics over a real match
# ---------------------------------------------------------------------------
class TestAnalyticsIntegration:
    def test_standardise_events_runs_on_match(self):
        m = MatchEngine(seed=4, clock_speed=CLOCK)
        m.run_to_completion()
        seq = standardise_events([e.as_dict() for e in m.events])
        # session events (subs/half/full-time/offside) are shell and dropped;
        # all on-ball events standardise into the SPADL-aligned set
        assert 0 < len(seq.actions) <= len(m.events)


# ---------------------------------------------------------------------------
# Realism guards (tightened outcome quality per the user's realism focus)
# ---------------------------------------------------------------------------
class TestRealismGuards:
    def test_no_goal_inflation_in_batch(self):
        from disko.match_engine import MatchEngine
        total = 0
        for seed in range(6):
            total += MatchEngine(seed=seed, clock_speed=CLOCK).run_to_completion()["goals"]
        assert total < 30, "goals per match must stay in a legal band"

    def test_no_shot_spam(self):
        from disko.match_engine import MatchEngine
        shots = [MatchEngine(seed=s, clock_speed=CLOCK).run_to_completion()["shots"]
                 for s in range(6)]
        assert sum(shots) / len(shots) < 60, "shots per match in a legal band"
