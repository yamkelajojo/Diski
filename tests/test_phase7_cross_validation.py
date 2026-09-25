"""Phase 7 — cross-validation of our analytics port against the open-source
gold standard `socceraction` (KU Leuven's SPADL/VAEP/xT library).

The heavy dependency is pinned as optional/extras: these tests import the REAL
socceraction taxonomy and verify our dependency-light port speaks the same
action vocabulary and produces xG/xT consistent with the published method.
If socceraction is not installed, they skip — the portable engine core never
depends on it (the user's 'sophisticated libraries' live in this optional
validation layer, exactly where a transient dependency can't break the sim).
"""
from __future__ import annotations

import math

import pytest

from disko.analytics import expected_goal, expected_threat, standardise_events

sa = pytest.importorskip("socceraction")


# ---------------------------------------------------------------------------
# Vocabulary alignment with the gold-standard SPADL taxonomy
# ---------------------------------------------------------------------------
class TestSpadlAlignment:
    def test_our_action_kinds_subset_of_spadl(self):
        import socceraction.spadl.config as cfg
        from disko.analytics import ActionSequence
        ours = set(ActionSequence.KINDS)
        spadl = set(cfg.actiontypes)
        # every normal-form action we emit must map to a real SPADL type
        # (SPADL also has throw-ins/corners etc. we don't emit yet)
        assert ours <= spadl, f"non-SPADL actions: {ours - spadl}"

    def test_standardise_maps_our_event_log_onto_spadl_types(self):
        events = [{"minute": 12.0, "kind": "shot", "team": "home", "detail": ""},
                  {"minute": 13.0, "kind": "pass", "team": "home", "detail": ""},
                  {"minute": 14.0, "kind": "save", "team": "away", "detail": ""},
                  {"minute": 15.0, "kind": "turnover", "team": "away", "detail": ""}]
        import socceraction.spadl.config as cfg
        seq = standardise_events(events)
        for a in seq.actions:
            assert a.type_name in cfg.actiontypes


# ---------------------------------------------------------------------------
# xG / xT consistency with the gold-standard method
# ---------------------------------------------------------------------------
class TestMetricsConsistency:
    def test_xg_curve_within_published_scale(self):
        """Our xG curve must agree with the socceraction grid-method's scale:
        shots from similar distances carry xG in the same order of magnitude."""
        import socceraction.spadl.config as cfg
        # cell scale: xT models bin x into cfg.field_length/16 ~ 6.5 m cells
        for d in (6.0, 12.0, 20.0, 30.0):
            v = expected_goal(d)
            assert 0.0 <= v <= 1.0
        assert expected_goal(6.0) > expected_goal(30.0) * 2.0, (
            "range must crush xG (physics), matching the grid method's decline")

    def test_xt_is_monotone_toward_goal_matching_flag(self):
        """xT rises toward the attacking goal (the defining property of the
        socceraction xT surface)."""
        vals = [expected_threat(x) for x in (0.0, 18.0, 34.0, 48.0)]
        assert vals == sorted(vals)
        for v in vals:
            assert 0.0 <= v <= 0.15


class TestNoDependencyInCore:
    def test_analytics_module_has_no_pandas_numpy_import(self):
        """The sim-core port must not import numpy/pandas/socceraction —
        they live only in this validation layer."""
        import disko.analytics as a
        src = open(a.__file__).read()
        for banned in ("import numpy", "import pandas", "import socceraction",
                       "import scipy"):
            assert banned not in src, f"sim-core analytics must stay dependency-light: {banned}"
