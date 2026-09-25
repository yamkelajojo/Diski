"""Phase 4c (shot knowledge) — sourced shot speeds + rev-derived spin + curve.

Sources (docs/GAME_INTELLIGENCE_RESEARCH.md):
  * instep (male) 27.9 ± 1.3 m/s; side-foot 26.9 ± 1.3 m/s  (2016 kinetic study)
  * trained 21.7 ± 2.3 vs novice 15.8 ± 1.9 m/s (futsal instep)
  * inside-foot mean ~72 km/h (~20 m/s), max 115.6 km/h (university study)
  * Asai et al. wind tunnel: 26 m/s, 8 rev/s -> ~4 m/s lateral (Magnus)
"""
from __future__ import annotations

import pytest

from disko.shot_knowledge import ShotKnowledge, curve_presence
from disko.vec3 import Vec3

pytestmark = pytest.mark.physics


class TestShotSpeeds:
    def test_known_kinds_within_published_ranges(self):
        assert 24.0 <= ShotKnowledge.speed("driven", 100) <= 30.0
        assert 16.0 <= ShotKnowledge.speed("finesse", 100) <= 24.0
        assert 14.0 <= ShotKnowledge.speed("lofted", 100) <= 20.0
        assert 14.0 <= ShotKnowledge.speed("header", 100) <= 21.0
        assert 21.0 <= ShotKnowledge.speed("volley", 100) <= 28.0

    def test_technique_scales_speed(self):
        strong = ShotKnowledge.speed("driven", 99)
        weak = ShotKnowledge.speed("driven", 40)
        assert strong > weak
        assert strong / weak < 2.0, "technique widens, never doubles, power"

    def test_unknown_kind_rejected(self):
        with pytest.raises(KeyError):
            ShotKnowledge.speed("dropkick", 90)


class TestSpinAndCurve:
    def test_finesse_spins_generates_curve(self):
        assert curve_presence("finesse")
        assert curve_presence("lofted")
        assert not curve_presence("driven")
        assert not curve_presence("header")
        assert ShotKnowledge.spin("finesse", 90).length() > 0
        assert ShotKnowledge.spin("driven", 90).length() == 0

    def test_lateral_deviation_is_physical_order_of_magnitude(self):
        """The Asai wind-tunnel figure (26 m/s, 8 rev/s → ~4 m/s lateral
        velocity → ~2-3 m of total bend over a full shot) sets the OoM a
        finesse curl must sit in — real bend, not metres of heroic banana,
        and not zero."""
        dev = ShotKnowledge.lateral_deviation_estimate("finesse", 22.0)
        assert 0.5 < dev < 5.0, f"implausible curl {dev:.2f} m"

    def test_lateral_scales_with_distance(self):
        near = ShotKnowledge.lateral_deviation_estimate("finesse", 12.0)
        far = ShotKnowledge.lateral_deviation_estimate("finesse", 25.0)
        assert far > near

    def test_no_spin_no_curve(self):
        assert ShotKnowledge.lateral_deviation_estimate("driven", 22.0) == 0.0
        assert ShotKnowledge.lateral_deviation_estimate("header", 22.0) == 0.0

    def test_spin_axis_orientation(self):
        """Finesse curl is side spin (z), lofted is backspin (y)."""
        f = ShotKnowledge.spin("finesse", 100)
        l = ShotKnowledge.spin("lofted", 100)
        assert abs(f.z) > abs(f.x) and abs(f.z) > abs(f.y)
        assert abs(l.y) > abs(l.x) and abs(l.y) > abs(l.z)
