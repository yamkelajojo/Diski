"""Season & foliage detail tests (user-requested: autumn village, leaves on
pitch, physical leaf litter affecting the ball).

Physical chain (user decision: leaves are physical):
    season -> foliage -> litter -> (rolling decel scale + lateral drift)
and the LeafSystem provides a deterministic falling/settling schedule whose
litter disperses when the ball or players move through it.
"""
from __future__ import annotations

import pytest

from tests._harness import impl, seasons

pytestmark = pytest.mark.physics


class TestSeasonModel:
    def test_all_four_seasons_supported(self):
        for s in seasons.Season.ALL:
            assert seasons.Season.decode(s) == s

    def test_invalid_season_rejected(self):
        with pytest.raises(AssertionError):
            seasons.Season.decode("monsoon")


class TestFoliageRules:
    def test_autumn_has_falling_leaves(self):
        for env in ("rural", "suburban"):
            f = seasons.foliage_for("autumn", env)
            assert f.has_falling_leaves
            assert f.falling_rate > 0

    def test_rural_has_more_leaves_than_professional(self):
        rural = seasons.foliage_for("autumn", "rural")
        pro = seasons.foliage_for("autumn", "professional")
        assert rural.falling_rate > pro.falling_rate
        assert rural.litter_factor > pro.litter_factor

    def test_summer_has_no_falling_leaves(self):
        assert not seasons.foliage_for("summer", "rural").has_falling_leaves

    def test_autumn_has_more_litter_than_winter_spring_summer(self):
        autumn = seasons.foliage_for("autumn", "rural").litter_factor
        for s in ("winter", "spring", "summer"):
            other = seasons.foliage_for(s, "rural").litter_factor
            assert autumn >= other, f"autumn litter must dominate {s}"


class TestLeafLitterIsPhysical:
    def test_litter_reduces_rolling_grip(self):
        """Leaves on the pitch must measurably change ball rolling (physics)."""
        bare = seasons.litter_rolling_modifier(seasons.Foliage(0.0, 0.0, False))
        autumn = seasons.litter_rolling_modifier(
            seasons.foliage_for("autumn", "rural")
        )
        assert bare["rolling_decel_scale"] == 1.0
        assert autumn["rolling_decel_scale"] < 1.0, "litter must reduce grip"

    def test_wet_leaves_reduce_grip_further(self):
        dry = seasons.litter_rolling_modifier(seasons.Foliage(0.0, 0.30, False))
        wet = seasons.litter_rolling_modifier(seasons.Foliage(0.0, 0.30, True))
        assert wet["rolling_decel_scale"] < dry["rolling_decel_scale"]
        assert wet["lateral_drift_magnitude"] >= dry["lateral_drift_magnitude"]


class TestLeafSystemDeterminism:
    def test_same_seed_same_leaf_field(self):
        a = seasons.LeafSystem(seed=11, foliage=seasons.foliage_for("autumn", "rural"))
        b = seasons.LeafSystem(seed=11, foliage=seasons.foliage_for("autumn", "rural"))
        for _ in range(100):
            a.tick(0.1)
            b.tick(0.1)
        assert a.settled_litter() == b.settled_litter()

    def test_different_seed_differs(self):
        a = seasons.LeafSystem(seed=1, foliage=seasons.foliage_for("autumn", "rural"))
        b = seasons.LeafSystem(seed=2, foliage=seasons.foliage_for("autumn", "rural"))
        counts_a = [a.tick(0.1) for _ in range(50)]
        counts_b = [b.tick(0.1) for _ in range(50)]
        assert counts_a != counts_b

    def test_litter_accumulates_monotonically(self):
        s = seasons.LeafSystem(seed=3, foliage=seasons.foliage_for("autumn", "rural"))
        prev = s.settled_litter()
        for _ in range(200):
            s.tick(0.1)
            assert s.settled_litter() >= prev
            prev = s.settled_litter()

    def test_no_leaves_without_foliage(self):
        s = seasons.LeafSystem(seed=4, foliage=seasons.foliage_for("summer", "rural"))
        assert all(s.tick(0.1) == 0.0 for _ in range(20))

    def test_ball_disperses_litter(self):
        s = seasons.LeafSystem(seed=5, foliage=seasons.foliage_for("autumn", "rural"))
        for _ in range(300):
            s.tick(0.1)
        before = s.settled_litter()
        cleared = s.disperse_at(10.0, 40.0)
        assert cleared > 0
        assert s.settled_litter() < before


class TestSeasonSpecAnchors:
    def test_spec_covers_environment_classes(self):
        text = impl.spec_text().lower()
        assert "rural" in text and "suburban" in text and "professional" in text

    @pytest.mark.serving
    def test_autumn_visual_foliage_presentation(self):
        impl.require("Seasons.foliage_materials")

    @pytest.mark.serving
    def test_leaves_audio_layer(self):
        impl.require("Audio.leaves_layer")
