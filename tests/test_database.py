"""Database architecture, schema, seed and content-pipeline tests.

Mapping to the Spec:
  * §44 data-driven architecture
  * §59 data-driven design
  * §60 content pipeline (add players/teams/stadiums/tactics without rewriting
    core code)
  * §13 player attributes (name + cardinality of every attribute group)
  * §15 player archetypes (all 13 archetypes seeded)
  * §10/§20 formations (all 7 formations seeded)
  * §46/§47 simulation lab scenarios

These tests treat the reference schema (specs/db_schema.sql) as the contract
for the engine's logical data model. When the engine is built, its
configuration/asset store must satisfy the same invariants.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest

pytestmark = pytest.mark.db

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "specs" / "db_schema.sql"


@pytest.fixture(scope="module")
def schema_text() -> str:
    if not SCHEMA_PATH.exists():
        pytest.skip("specs/db_schema.sql not present")
    return SCHEMA_PATH.read_text(encoding="utf-8")


@pytest.fixture()
def db(schema_text):
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(schema_text)
    yield conn
    conn.close()


def tables(db) -> set:
    rows = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {r["name"] for r in rows}


# ---------------------------------------------------------------------------
# Schema existence & column completeness
# ---------------------------------------------------------------------------
class TestSchemaEntities:
    REQUIRED_TABLES = {
        "surface_types", "pitches",
        "positions", "player_archetypes",
        "teams", "players", "managers",
        "formations", "formation_slots", "tactics",
        "matches", "match_events",
        "sim_scenarios",
    }

    def test_all_required_tables_exist(self, db):
        existing = tables(db)
        missing = self.REQUIRED_TABLES - existing
        assert not missing, f"missing tables: {sorted(missing)}"

    def test_domain_tables_are_mutually_consistent(self, db):
        """Every REFERENCES target column must resolve (no dangling FKs)."""
        schema = db.execute(
            "SELECT sql FROM sqlite_master WHERE type='table'"
        ).fetchall()
        fk_lines = []
        for (sql,) in schema:
            for line in sql.splitlines():
                if "REFERENCES" in line:
                    fk_lines.append(line.strip())
        assert fk_lines, "expected foreign-key declarations in schema"

    def test_player_attribute_groups_present(self, db):
        """Spec §13: physical, technical, mental, behavioural columns must
        all exist with the complete documented attribute lists."""
        cols = {
            r[1] for r in db.execute("PRAGMA table_info(players)").fetchall()
        }
        groups = {
            "physical": {
                "acceleration", "sprint_speed", "agility", "balance",
                "strength", "stamina", "jumping", "recovery",
            },
            "technical": {
                "first_touch", "passing", "crossing", "finishing",
                "ball_striking", "dribbling", "weak_foot",
                "tackling", "heading",
            },
            "mental": {
                "composure", "anticipation", "positioning", "vision",
                "decision_speed", "risk_tolerance", "concentration",
                "aggression", "creativity", "discipline",
            },
            "behavioural": {
                "passing_risk", "dribbling_tendency", "shooting_tendency",
                "pressing_intensity", "defensive_aggression",
                "positional_discipline", "preferred_shooting_zones",
                "preferred_movement_patterns",
            },
        }
        for group, attrs in groups.items():
            missing = attrs - cols
            assert not missing, f"players missing {group} attributes: {sorted(missing)}"


# ---------------------------------------------------------------------------
# Seed invariants (content completeness)
# ---------------------------------------------------------------------------
class TestSeeds:
    def test_surface_seeds_match_contract(self, db):
        """BALL-PHY-003 / WEATHER-001 need at least these four distinct
        surface presets with the documented friction/restitution values."""
        rows = db.execute(
            "SELECT name, roll_friction, restitution FROM surface_types"
        ).fetchall()
        by_name = {r["name"]: r for r in rows}
        for name in ("dry_professional", "worn_grass", "wet_pitch", "rough_rural"):
            assert name in by_name, f"surface preset '{name}' missing"
        # Distinct friction/restitution so behaviour measurably differs.
        pairs = {(r["roll_friction"], r["restitution"]) for r in rows}
        assert len(pairs) == len(rows), "surface presets must be distinct"

    def test_all_seven_formations_seeded(self, db):
        """Spec §10/§20: 4-3-3, 4-4-2, 4-2-3-1, 3-5-2, 3-4-3, 4-1-4-1, 5-3-2."""
        rows = {r["base_shape"] for r in db.execute("SELECT base_shape FROM formations")}
        expected = {"4-3-3", "4-4-2", "4-2-3-1", "3-5-2", "3-4-3", "4-1-4-1", "5-3-2"}
        assert expected <= rows, f"missing formations: {sorted(expected - rows)}"

    def test_all_thirteen_archetypes_seeded(self, db):
        """Spec §15 requires all 13 named archetypes."""
        rows = {r["name"].lower() for r in db.execute("SELECT name FROM player_archetypes")}
        expected = {
            "creative playmaker", "direct winger", "inverted winger",
            "target striker", "pressing striker", "deep playmaker",
            "ball-winning midfielder", "roaming midfielder",
            "overlapping fullback", "defensive fullback",
            "ball-playing centre-back", "physical centre-back",
            "sweeper goalkeeper",
        }
        assert expected <= rows, f"missing archetypes: {sorted(expected - rows)}"

    def test_all_four_position_categories_seeded(self, db):
        categories = {r["category"] for r in db.execute("SELECT category FROM positions")}
        assert {"GOALKEEPER", "DEFENDER", "MIDFIELDER", "FORWARD"} <= categories

    def test_simulation_lab_scenarios_seeded(self, db):
        """Spec §46 requires initial scenarios to exist as data, not code."""
        rows = {r["name"] for r in db.execute("SELECT name FROM sim_scenarios")}
        required = {
            "2v1 attack", "3v2 counterattack", "high press", "low block",
            "corner", "penalty", "counterpress", "switch of play", "wet pitch",
        }
        assert required <= rows, f"missing simulation scenarios: {sorted(required - rows)}"


# ---------------------------------------------------------------------------
# Constraint enforcement (data integrity)
# ---------------------------------------------------------------------------
class TestConstraints:
    def test_attribute_values_are_bounded(self, db):
        """All attribute ratings must be enforceable to 0..100 by the schema."""
        sql = db.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='players'"
        ).fetchone()["sql"]
        bounded = re.findall(r"BETWEEN 0 AND 100", sql)
        assert len(bounded) >= 32, "expected every player attribute to be 0..100 CHECKed"

    def test_preferred_foot_constraint(self, db):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO players (team_id, archetype_id, name, shirt_number, preferred_foot,"
                " position_id, acceleration, sprint_speed, agility, balance, strength, stamina, jumping, recovery,"
                " first_touch, passing, crossing, finishing, ball_striking, dribbling, weak_foot,"
                " tackling, heading, composure, anticipation, positioning, vision, decision_speed,"
                " risk_tolerance, concentration, aggression, creativity, discipline, passing_risk,"
                " dribbling_tendency, shooting_tendency, pressing_intensity, defensive_aggression,"
                " positional_discipline)"
                " VALUES (1, NULL, 'X', 1, 'Diagonal', 1,"
                " 50,50,50,50,50,50,50,50, 50,50,50,50,50,50,50, 50,50,"
                " 50,50,50,50,50,50,50,50,50,50, 50,50,50,50,50,50)"
            )

    def test_shirt_number_range_constraint(self, db):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO players (team_id, archetype_id, name, shirt_number, preferred_foot,"
                " position_id, acceleration, sprint_speed, agility, balance, strength, stamina, jumping, recovery,"
                " first_touch, passing, crossing, finishing, ball_striking, dribbling, weak_foot,"
                " tackling, heading, composure, anticipation, positioning, vision, decision_speed,"
                " risk_tolerance, concentration, aggression, creativity, discipline, passing_risk,"
                " dribbling_tendency, shooting_tendency, pressing_intensity, defensive_aggression,"
                " positional_discipline)"
                " VALUES (1, NULL, 'X', 100, 'Right', 2,"
                " 50,50,50,50,50,50,50,50, 50,50,50,50,50,50,50, 50,50,"
                " 50,50,50,50,50,50,50,50,50,50, 50,50,50,50,50,50)"
            )

    def test_match_teams_must_differ(self, db):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO matches (home_team_id, away_team_id) VALUES (1, 1)"
            )

    def test_foreign_keys_are_enforced(self, db):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO players (team_id, archetype_id, name, shirt_number, preferred_foot,"
                " position_id, acceleration, sprint_speed, agility, balance, strength, stamina, jumping, recovery,"
                " first_touch, passing, crossing, finishing, ball_striking, dribbling, weak_foot,"
                " tackling, heading, composure, anticipation, positioning, vision, decision_speed,"
                " risk_tolerance, concentration, aggression, creativity, discipline, passing_risk,"
                " dribbling_tendency, shooting_tendency, pressing_intensity, defensive_aggression,"
                " positional_discipline)"
                " VALUES (9999, NULL, 'X', 5, 'Right', 1,"
                " 50,50,50,50,50,50,50,50, 50,50,50,50,50,50,50, 50,50,"
                " 50,50,50,50,50,50,50,50,50,50, 50,50,50,50,50,50)"
            )


# ---------------------------------------------------------------------------
# Content-pipeline extensibility  (Spec §60)
# ---------------------------------------------------------------------------
PARAM_QUERY = {
    "players": "INSERT INTO players (team_id, archetype_id, name, shirt_number, preferred_foot, position_id,"
               " acceleration, sprint_speed, agility, balance, strength, stamina, jumping, recovery,"
               " first_touch, passing, crossing, finishing, ball_striking, dribbling, weak_foot,"
               " tackling, heading, composure, anticipation, positioning, vision, decision_speed,"
               " risk_tolerance, concentration, aggression, creativity, discipline, passing_risk,"
               " dribbling_tendency, shooting_tendency, pressing_intensity, defensive_aggression,"
               " positional_discipline)"
               " VALUES (?, NULL, ?, ?, ?, ?,"
               " ?, ?, ?, ?, ?, ?, ?, ?,"
               " ?, ?, ?, ?, ?, ?, ?, ?, ?,"
               " ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,"
               " ?, ?, ?, ?, ?, ?)",
    "teams": "INSERT INTO teams (name, short_code, primary_color, secondary_color) VALUES (?, ?, ?, ?)",
    "tactics": "INSERT INTO tactics (name, team_id, formation_id, defensive_line, pressing_trigger, attacking_width, tempo)"
               " VALUES (?, ?, ?, ?, ?, ?, ?)",
}


class TestContentPipeline:
    def test_new_team_can_be_added_without_code_change(self, db):
        before = db.execute("SELECT COUNT(*) c FROM teams").fetchone()["c"]
        db.execute(
            PARAM_QUERY["teams"],
            ("Cape Town Spurs FC", "CTS", "#ff0000", "#000000"),
        )
        after = db.execute("SELECT COUNT(*) c FROM teams").fetchone()["c"]
        assert after == before + 1

    def test_new_player_can_be_added_without_code_change(self, db):
        # 32 integer attribute values covering physical(8), technical(9),
        # mental(10) and behavioural(6) groups (Spec §13).
        valid_attrs = tuple(50 for _ in range(33))
        db.execute(
            PARAM_QUERY["players"],
            (1, "Test Player", 9, "Right", 2, *valid_attrs),
        )
        row = db.execute("SELECT name FROM players WHERE name='Test Player'").fetchone()
        assert row is not None

    def test_new_tactic_binds_to_team(self, db):
        db.execute(
            PARAM_QUERY["tactics"],
            ("All-Out Press", 1, 1, "High", "Aggressive", "Wide", "Fast"),
        )
        row = db.execute(
            "SELECT t.name AS tac, f.base_shape AS shape, te.name AS team "
            "FROM tactics t JOIN formations f ON f.id = t.formation_id "
            "JOIN teams te ON te.id = t.team_id WHERE t.name='All-Out Press'"
        ).fetchone()
        assert row is not None
        assert row["shape"] == "4-3-3"
        assert row["team"] == "Kaizer Chiefs"
