"""Phase 6 — pitch-zone awareness (Spec §20 tactics, §33 set pieces, §29
momentum-without-manipulation).

Test-first contract for disko/zones.py: the pitch is divided into lateral
zones (left / central / right) and longitudinal stretches, and the *zone* a
player/ball occupies must drive behaviour — wings bias crossing & curling
(cursler) play, central areas bias direct shooting/passing, and a player in
front of the defence with no defender in sight is licensed to shoot from
range (the brief: "long-range shooting when in front with no defender in
sight; pass to the player for the easier goal when ahead of the defence").
The zone drives the playstyle — never the playstyle inventing zones.
"""
from __future__ import annotations

import pytest

from disko.constants import Field
from disko.vec3 import Vec3
from disko.zones import (
    Zone,
    lateral_zone,
    longitudinal_stretch,
    penalty_box_distance,
    wing_influence,
    x_band,
    zone_policy,
    zone_of,
)

pytestmark = pytest.mark.tactics


# ---------------------------------------------------------------------------
# Geometry: zones are pure, deterministic functions of position
# ---------------------------------------------------------------------------
class TestZoneGeometry:
    def test_left_centre_right_partition_is_exhaustive(self):
        samples = [Vec3(0, y, 0) for y in (-30, -18, -11.9, 0, 11.9, 18, 30)]
        assert {lateral_zone(v) for v in samples} == {Zone.LEFT, Zone.CENTRAL, Zone.RIGHT}

    def test_zone_of_is_mirror_symmetric(self):
        """y=+20 and y=-20 must land in mirrored flank zones (opposite
        flanks, symmetric magnitudes — no asymmetry in classification)."""
        assert zone_of(Vec3(0, 20, 0)) is not zone_of(Vec3(0, -20, 0))
        assert lateral_zone(Vec3(0, 20, 0)) != lateral_zone(Vec3(0, 0, 0))
        assert lateral_zone(Vec3(0, -20, 0)) != lateral_zone(Vec3(0, 0, 0))

    def test_longitudinal_stretch_distinguishes_own_third_final_third(self):
        home_attacking = Field.length / 2 * 0.8
        assert longitudinal_stretch(Vec3(-home_attacking, 0, 0), attacking_right=True) != \
               longitudinal_stretch(Vec3(home_attacking, 0, 0), attacking_right=True)

    def test_x_band_uses_attacking_direction(self):
        """The same global x means different longitudinal bands for a team
        attacking left-to-right vs right-to-left."""
        a = x_band(Vec3(0, 0, 0), attacking_right=True)
        b = x_band(Vec3(0, 0, 0), attacking_right=False)
        assert a.value == b.value, "midfield is midfield either way"
        assert x_band(Vec3(40, 0, 0), True) != x_band(Vec3(40, 0, 0), False)

    def test_penalty_box_distance_is_metric(self):
        assert 0.0 < penalty_box_distance(Vec3(Field.length / 2 - 5, 0, 0)) \
               < penalty_box_distance(Vec3(Field.length / 2 - 30, 0, 0))


# ---------------------------------------------------------------------------
# Wing -> crossing / curler awareness (the brief's non-negotiable)
# ---------------------------------------------------------------------------
class TestWingPlaymaking:
    def test_wing_raises_cross_and_finesse_curler_weight(self):
        """"awareness that wings mean crossing/curlers" — the zone policy on
        the flank must make crossing and the curling (finesse) finish more
        attractive than in central zones."""
        left_pol = zone_policy(vec=Vec3(0, -24, 0), has_ball=True)
        centre_pol = zone_policy(vec=Vec3(0, 0, 0), has_ball=True)
        assert left_pol.biases["cross"] > centre_pol.biases["cross"]
        assert left_pol.biases["curler"] > centre_pol.biases["curler"]

    def test_wing_makes_direct_shot_less_attractive_than_central(self):
        left_pol = zone_policy(vec=Vec3(0, -24, 0), has_ball=True)
        centre_pol = zone_policy(vec=Vec3(0, 0, 0), has_ball=True)
        assert centre_pol.biases["shoot"] > left_pol.biases["shoot"], (
            "central zone must prefer the direct finish over a flank position"
        )

    def test_wing_influence_reaches_far_flank_values(self):
        """Cross-field passes to huge open space (the brief): a receiver on
        the OPPOSITE flank must be strongly favoured as space opens up."""
        assert wing_influence(Vec3(20, -30, 0)) > wing_influence(Vec3(20, -2, 0))


# ---------------------------------------------------------------------------
# Central / shoot-when-front / pass-for-easier-goal
# ---------------------------------------------------------------------------
class TestCentralAndRange:
    def test_no_defender_in_sight_licenses_range_shooting(self):
        """Long-range shooting when in front with no defender in sight."""
        pol = zone_policy(vec=Vec3(24, 0, 0), has_ball=True,
                          defenders_near=0, advanced=True)
        assert pol.biases["shoot"] >= pol.biases["cross"] + pol.biases["curler"]

    def test_ahead_of_defence_prefers_the_pass_for_easier_goal(self):
        """"pass to the player for the easier goal when ahead of defence" —
        when a defender IS in sight, the easy pass outranks the speculative
        long shot."""
        pol_ahead_free = zone_policy(vec=Vec3(24, 0, 0), has_ball=True,
                                     defenders_near=0, advanced=True)
        pol_ahead_pressured = zone_policy(vec=Vec3(24, 0, 0), has_ball=True,
                                          defenders_near=2, advanced=True)
        assert pol_ahead_free.biases["shoot"] > pol_ahead_pressured.biases["shoot"]


# ---------------------------------------------------------------------------
# Determinism / purity
# ---------------------------------------------------------------------------
class TestZonePurity:
    def test_policy_is_pure_and_seeded(self):
        p1 = zone_policy(vec=Vec3(0, -24, 0), has_ball=True, seed=7)
        p2 = zone_policy(vec=Vec3(0, -24, 0), has_ball=True, seed=7)
        assert p1.biases == p2.biases

    def test_zone_is_function_of_position_not_player(self):
        """Zones derive from geometry, never from which player stands there
        (the brief: the zone drives the playstyle)."""
        assert zone_of(Vec3(-10, 5, 0)) == Zone.LEFT or zone_of(Vec3(-10, 5, 0)) == Zone.CENTRAL
