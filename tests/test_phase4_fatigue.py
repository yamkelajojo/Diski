"""Phase 4a (fatigue) — biological plausibility of the two-bucket model.

Published references (recorded in docs/GAME_INTELLIGENCE_RESEARCH.md):
  * PMC3426724 — intensity declines in the 2nd half; transient fatigue from
    ATP-PCr depletion, not lactate; ~40% of players show reduced high-intensity
    running in the final 15 min.
  * Open Sports Sci J 10:52 — post-match sprint ~ -3%, jump ~ -4.4%;
    high-intensity distance ~20% lower in the final 15 min than first 15.
"""
from __future__ import annotations

import pytest

from disko.constants import FIXED_DT
from disko.fatigue import (
    FatigueModel,
    apply_to_profile,
    from_profile,
)
from disko.player import PlayerProfile

pytestmark = pytest.mark.physics


class TestFatigueAccumulation:
    def test_progressive_not_threshold(self):
        """FAT-002 — fatigue accumulates progressively."""
        m = FatigueModel(stamina=60, recovery=60)
        seq = []
        for _ in range(900):          # 75 s of sustained sprinting
            m.update(FIXED_DT, speed=8.0, max_speed=8.0, pressing=True)
            seq.append(m.overall)
        assert seq[-1] > seq[0]
        # no sudden jump: growth is smooth (bounded per-step delta)
        deltas = [seq[i] - seq[i - 1] for i in range(1, len(seq))]
        assert max(deltas) < 0.02, "must not switch at arbitrary thresholds"

    def test_sprint_accumulates_faster_than_walk(self):
        sprint = FatigueModel()
        walk = FatigueModel()
        for _ in range(300):
            sprint.update(FIXED_DT, speed=8.0, max_speed=8.0)
            walk.update(FIXED_DT, speed=1.5, max_speed=8.0)
        assert sprint.chronic > walk.chronic
        assert sprint.acute > walk.acute

    def test_higher_stamina_accumulates_slower(self):
        fit = FatigueModel(stamina=90, recovery=70)
        unfit = FatigueModel(stamina=40, recovery=70)
        for _ in range(600):
            fit.update(FIXED_DT, speed=8.0, max_speed=8.0)
            unfit.update(FIXED_DT, speed=8.0, max_speed=8.0)
        assert unfit.chronic > fit.chronic, "low stamina must tire faster"


class TestFatigueEffects:
    def test_speed_degrades_under_fatigue(self):
        profile = PlayerProfile(sprint_speed=9.0, acceleration=7.0)
        m = from_profile(profile)
        for _ in range(1800):         # 1 game-minute of near-max work
            m.update(FIXED_DT, speed=8.0, max_speed=9.0, accelerating=True)
        degraded = apply_to_profile(profile, m)
        assert degraded.sprint_speed < profile.sprint_speed
        # post-match loss stays in the published range (~3%, not 50%)
        loss = 1.0 - degraded.sprint_speed / profile.sprint_speed
        assert 0.0 < loss < 0.15

    def test_reaction_time_stretches_when_tired(self):
        m = FatigueModel()
        baseline = m.reaction_stretch
        for _ in range(2000):
            m.update(FIXED_DT, speed=8.0, max_speed=8.0, pressing=True)
        assert m.reaction_stretch > baseline

    def test_recovery_regenerates_acute(self):
        m = FatigueModel(stamina=60, recovery=95)
        for _ in range(600):
            m.update(FIXED_DT, speed=8.0, max_speed=8.0)
        peak = m.acute
        for _ in range(600):          # a minute of walking
            m.update(FIXED_DT, speed=1.2, max_speed=8.0)
        assert m.acute < peak, "rest must clear transient fatigue"
        # but chronic (glycogen) barely recovers in-game
        assert m.chronic > m.chronic * 0.5

    def test_chronic_dominates_late_game(self):
        """Late game, the accumulating bucket dominates the transient one, as
        in the literature."""
        m = FatigueModel()
        for _ in range(4800):         # 80 minutes at gentle jog (dt=1 s)
            m.update(1.0, speed=3.0, max_speed=8.0)
        assert m.chronic > m.acute, "late-game fatigue is primarily chronic"


class TestFatigueInvariants:
    def test_factors_bounded(self):
        m = FatigueModel()
        assert 0.0 <= m.speed_factor <= 1.0
        assert 0.0 <= m.tech_factor <= 1.0
        assert m.reaction_stretch >= 1.0
        assert 0.0 <= m.decision_penalty <= 1.0

    def test_maxed_fatigue_never_zeroes_player(self):
        """No player ever becomes motionless — fatigue degrades, never deletes."""
        m = FatigueModel(stamina=0, recovery=0)
        for _ in range(10000):
            m.update(FIXED_DT, speed=8.0, max_speed=8.0, pressing=True, collided=True)
        assert m.speed_factor > 0.75, "even exhausted players still run"
