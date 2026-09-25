"""Pitch geometry & pitch-simulation contract tests (Spec §20, §26, §37,
§41, §43, §44).

The pitch is the physical container every other system is measured against,
so its geometry must match the Laws of the Game exactly and its surface
parameters must remain data-driven (not hardcoded in gameplay code).
"""
from __future__ import annotations

import pytest

from tests._harness import impl
from tests._harness.constants import Field

pytestmark = pytest.mark.physics


class TestPitchGeometry:
    """IFAB Law 1: pitch of play dimensions."""

    def test_field_dimensions_are_regulation(self):
        assert Field.length == 105.0
        assert Field.width == 68.0
        assert Field.goal_width == 7.32
        assert Field.goal_height == 2.44

    def test_penalty_area_dimensions(self):
        assert Field.penalty_area_length == 16.5
        assert Field.penalty_area_width == 40.32
        assert Field.goal_area_length == 5.5
        assert Field.goal_area_width == 18.32

    def test_penalty_spot_distance(self):
        assert Field.penalty_spot_distance == 11.0  # 12 yards

    def test_centre_and_corner_geometry(self):
        assert Field.centre_circle_radius == 9.15  # 10 yards
        assert Field.corner_arc_radius == 1.0

    def test_goal_area_sits_inside_penalty_area(self):
        assert Field.goal_area_length <= Field.penalty_area_length
        assert Field.goal_area_width < Field.penalty_area_width

    def test_goal_fits_within_pitch(self):
        assert Field.goal_width < Field.width
        assert Field.goal_height < 100.0


class TestGoalGeometry:
    def test_goal_area_is_ball_scale_sane(self):
        from tests._harness.constants import BALL_RADIUS
        # A goal mouth is ~33 ball-diameters wide, ~11 tall.
        assert 30 <= Field.goal_width / (2 * BALL_RADIUS) <= 40
        assert 8 <= Field.goal_height / (2 * BALL_RADIUS) <= 14


class TestSurfaceDataDriven:
    def test_surface_catalog_is_data_not_code(self):
        """Surface behaviour must come from data parameters (Spec §44)."""
        from tests._harness.constants import SURFACES
        names = set(SURFACES)
        assert {
            "dry_professional", "worn_grass", "wet_pitch", "rough_rural",
        } <= names
        # Each surface exposes friction/restitution/roughness as data.
        for surf in SURFACES.values():
            assert hasattr(surf, "rolling_decel")
            assert hasattr(surf, "restitution")
            assert hasattr(surf, "roughness")

    def test_pitch_marks_and_wear_are_represented(self):
        """Spec §26 requires visual+physical variation (mowing, dirt, worn
        regions, puddles). DB has surface presets; presentation details stay
        serving until Phase 6."""
        text = impl.spec_text().lower()
        for token in ("mowing", "dirt", "worn", "puddles", "degradation"):
            assert token in text, f"pitch-detail token missing: {token}"


class TestPitchPresentationServing:
    @pytest.mark.serving
    def test_mowing_pattern_material(self):
        impl.assert_spec_mentions("mowing patterns")
        impl.require("Pitch.mowing_variation")

    @pytest.mark.serving
    def test_worn_areas_match_play_heat(self):
        impl.assert_spec_mentions("worn areas")
        impl.require("Pitch.degradation_map")

    @pytest.mark.serving
    def test_puddle_accumulation_in_rain(self):
        impl.assert_spec_mentions("puddles")
        impl.require("Pitch.water_accumulation")
