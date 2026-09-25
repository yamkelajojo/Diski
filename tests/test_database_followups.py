"""Database follow-up contracts (critique-pass backlog): career foundation,
formation-slot integrity, and manager/tactic/squad revalidation.

Spec §61 (career foundation) requires the data model to permit squads,
managers, player progression, seasons, fixtures, tactical changes and
transfers *without a schema rewrite*. These tests prove that property against
the reference schema: formation slots must total exactly 11 (11 players on
the pitch), a formation must expose at least one goalkeeper slot, and
manager/tactic/player data must revalidate when reassigned.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

pytestmark = pytest.mark.db

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "specs" / "db_schema.sql"


@pytest.fixture()
def db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    yield conn
    conn.close()


class TestFormationSlots:
    def test_formation_must_have_exactly_eleven_slots(self, db):
        """A starting XI is exactly 11 players (one of them a goalkeeper)."""
        rows = db.execute(
            "SELECT formation_id, COUNT(*) c FROM formation_slots GROUP BY formation_id"
        ).fetchall()
        assert rows, "no formation slots seeded"
        for row in rows:
            assert row["c"] == 11, f"formation {row['formation_id']} has {row['c']} slots"

    def test_formation_has_goalkeeper_slot(self, db):
        rows = db.execute(
            "SELECT DISTINCT fs.formation_id AS f, p.category AS cat "
            "FROM formation_slots fs JOIN positions p ON p.id = fs.position_id"
        ).fetchall()
        cats_by_formation = {}
        for r in rows:
            cats_by_formation.setdefault(r["f"], set()).add(r["cat"])
        for f, cats in cats_by_formation.items():
            assert "GOALKEEPER" in cats, f"formation {f} has no goalkeeper slot"

    def test_slot_numbers_are_one_to_eleven(self, db):
        slots = {r["slot_number"] for r in db.execute("SELECT slot_number FROM formation_slots")}
        assert slots == set(range(1, 12))

    def test_duplicate_role_names_allowed_for_pair_positions(self, db):
        """Football correctness: two centre-backs is normal, not an error."""
        cbs = db.execute(
            "SELECT COUNT(*) c FROM formation_slots WHERE role_name='CB'"
        ).fetchone()["c"]
        assert cbs >= 2, "4-3-3 must have two centre-backs"


class TestRevalidation:
    def test_player_must_belong_to_squad_team(self, db):
        """A squad row referencing a player from a different team must be
        rejected by the schema trigger (cross-team squads are corruption)."""
        attrs = ", ".join(str(50) for _ in range(33))
        db.execute(
            f"INSERT INTO players (team_id, name, shirt_number, preferred_foot, position_id,"
            f" acceleration, sprint_speed, agility, balance, strength, stamina, jumping, recovery,"
            f" first_touch, passing, crossing, finishing, ball_striking, dribbling, weak_foot,"
            f" tackling, heading, composure, anticipation, positioning, vision, decision_speed,"
            f" risk_tolerance, concentration, aggression, creativity, discipline, passing_risk,"
            f" dribbling_tendency, shooting_tendency, pressing_intensity, defensive_aggression,"
            f" positional_discipline) VALUES (2, 'P2', 9, 'Right', 2, {attrs})"
        )
        p2 = db.execute("SELECT id FROM players WHERE name='P2'").fetchone()["id"]

        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO squads (team_id, player_id, formation_id) VALUES (1, ?, 1)",
                (p2,),
            )

    def test_manager_pressing_style_is_constrained(self, db):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO managers (team_id, name, pressing_style, build_up_style) "
                "VALUES (1, 'M', 'Extreme', 'Direct')"
            )

    def test_tactic_reassign_keeps_formation_required(self, db):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO tactics (name, team_id, formation_id, defensive_line, pressing_trigger, attacking_width, tempo) "
                "VALUES ('T2', 1, 999, 'Mid', 'Balanced', 'Balanced', 'Balanced')"
            )


class TestCareerFoundation:
    """Spec §61: the model must not prevent squads/fixtures/progression later."""

    def test_squad_table_accepts_default_squads(self, db):
        attrs = ", ".join(str(50) for _ in range(33))
        db.execute(
            f"INSERT INTO players (team_id, name, shirt_number, preferred_foot, position_id,"
            f" acceleration, sprint_speed, agility, balance, strength, stamina, jumping, recovery,"
            f" first_touch, passing, crossing, finishing, ball_striking, dribbling, weak_foot,"
            f" tackling, heading, composure, anticipation, positioning, vision, decision_speed,"
            f" risk_tolerance, concentration, aggression, creativity, discipline, passing_risk,"
            f" dribbling_tendency, shooting_tendency, pressing_intensity, defensive_aggression,"
            f" positional_discipline) VALUES (1, 'P3', 8, 'Both', 2, {attrs})"
        )
        p = db.execute("SELECT id FROM players WHERE name='P3'").fetchone()["id"]
        db.execute(
            "INSERT INTO squads (team_id, player_id, formation_id) VALUES (1, ?, 1)", (p,)
        )
        row = db.execute("SELECT * FROM squads WHERE player_id=?", (p,)).fetchone()
        assert row is not None

    def test_fixture_tables_exist_for_season_play(self, db):
        """matches/match_events are present so fixtures can be scheduled."""
        rows = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        names = {r["name"] for r in rows}
        assert "matches" in names and "match_events" in names
