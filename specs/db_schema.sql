-- ============================================================================
-- Disko — reference SQL schema (SQLite dialect)
--
-- This is the *database architecture contract* for the data-driven layer the
-- Spec requires (§44 data-driven architecture, §59 data-driven design,
-- §60 content pipeline). The engine implementation must reproduce (or
-- supersede, while satisfying) these tables, constraints and seed invariants.
--
-- Domain convention:
--   * all player attribute ratings are integer 0..100 (worst -> best)
--   * preferred_foot  : 'Left' | 'Right' | 'Both'
--   * categories      : 'GOALKEEPER' | 'DEFENDER' | 'MIDFIELDER' | 'FORWARD'
--   * all geometry    : metres, using the Field constants in
--                       tests/_harness/constants.py
--
-- The schema is deliberately forward-complete: content-pipeline tables are
-- seeded and validated now; match-simulation tables (matches, match_events)
-- exist so Phase 5 can populate them without a schema migration.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- SURFACES & PITCHES  (Spec §20 stadiums, §26/§37 pitch simulation)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS surface_types (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL UNIQUE,
    roll_friction REAL    NOT NULL CHECK (roll_friction >= 0.0),
    restitution   REAL    NOT NULL CHECK (restitution   >= 0.0 AND restitution <= 1.0),
    roughness     REAL    NOT NULL CHECK (roughness     >= 0.0 AND roughness <= 1.0)
);

CREATE TABLE IF NOT EXISTS pitches (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL UNIQUE,
    length          REAL    NOT NULL CHECK (length > 0.0),
    width           REAL    NOT NULL CHECK (width  > 0.0),
    goal_width      REAL    NOT NULL CHECK (goal_width  > 0.0),
    goal_height     REAL    NOT NULL CHECK (goal_height > 0.0),
    surface_type_id INTEGER NOT NULL REFERENCES surface_types(id)
);

-- ---------------------------------------------------------------------------
-- POSITIONS & ARCHETYPES  (Spec §15 player archetypes)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS positions (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT    NOT NULL UNIQUE,
    category TEXT    NOT NULL CHECK (category IN ('GOALKEEPER','DEFENDER','MIDFIELDER','FORWARD'))
);

CREATE TABLE IF NOT EXISTS player_archetypes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    position_id INTEGER NOT NULL REFERENCES positions(id),
    description TEXT    NOT NULL DEFAULT ''
);

-- ---------------------------------------------------------------------------
-- TEAMS & PLAYERS  (Spec §12 player model, §13 attributes, §44 data model)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS teams (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL UNIQUE,
    short_code      TEXT    NOT NULL UNIQUE CHECK (length(short_code) BETWEEN 1 AND 4),
    primary_color   TEXT    NOT NULL DEFAULT '',
    secondary_color TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS players (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id       INTEGER NOT NULL REFERENCES teams(id),
    archetype_id  INTEGER REFERENCES player_archetypes(id),
    name          TEXT    NOT NULL,
    shirt_number  INTEGER NOT NULL CHECK (shirt_number BETWEEN 1 AND 99),
    preferred_foot TEXT   NOT NULL CHECK (preferred_foot IN ('Left','Right','Both')),
    position_id   INTEGER NOT NULL REFERENCES positions(id),

    -- physical (Spec §13 — all 8 ratings, 0..100)
    acceleration  INTEGER NOT NULL CHECK (acceleration BETWEEN 0 AND 100),
    sprint_speed  INTEGER NOT NULL CHECK (sprint_speed BETWEEN 0 AND 100),
    agility       INTEGER NOT NULL CHECK (agility      BETWEEN 0 AND 100),
    balance       INTEGER NOT NULL CHECK (balance      BETWEEN 0 AND 100),
    strength      INTEGER NOT NULL CHECK (strength     BETWEEN 0 AND 100),
    stamina       INTEGER NOT NULL CHECK (stamina      BETWEEN 0 AND 100),
    jumping       INTEGER NOT NULL CHECK (jumping      BETWEEN 0 AND 100),
    recovery      INTEGER NOT NULL CHECK (recovery     BETWEEN 0 AND 100),

    -- technical
    first_touch   INTEGER NOT NULL CHECK (first_touch  BETWEEN 0 AND 100),
    passing       INTEGER NOT NULL CHECK (passing      BETWEEN 0 AND 100),
    crossing      INTEGER NOT NULL CHECK (crossing     BETWEEN 0 AND 100),
    finishing     INTEGER NOT NULL CHECK (finishing    BETWEEN 0 AND 100),
    ball_striking INTEGER NOT NULL CHECK (ball_striking BETWEEN 0 AND 100),
    dribbling     INTEGER NOT NULL CHECK (dribbling    BETWEEN 0 AND 100),
    weak_foot     INTEGER NOT NULL CHECK (weak_foot    BETWEEN 0 AND 100),
    tackling      INTEGER NOT NULL CHECK (tackling     BETWEEN 0 AND 100),
    heading       INTEGER NOT NULL CHECK (heading      BETWEEN 0 AND 100),

    -- mental
    composure       INTEGER NOT NULL CHECK (composure      BETWEEN 0 AND 100),
    anticipation    INTEGER NOT NULL CHECK (anticipation   BETWEEN 0 AND 100),
    positioning     INTEGER NOT NULL CHECK (positioning    BETWEEN 0 AND 100),
    vision          INTEGER NOT NULL CHECK (vision         BETWEEN 0 AND 100),
    decision_speed  INTEGER NOT NULL CHECK (decision_speed BETWEEN 0 AND 100),
    risk_tolerance  INTEGER NOT NULL CHECK (risk_tolerance BETWEEN 0 AND 100),
    concentration   INTEGER NOT NULL CHECK (concentration  BETWEEN 0 AND 100),
    aggression      INTEGER NOT NULL CHECK (aggression     BETWEEN 0 AND 100),
    creativity      INTEGER NOT NULL CHECK (creativity     BETWEEN 0 AND 100),
    discipline      INTEGER NOT NULL CHECK (discipline     BETWEEN 0 AND 100),

    -- behavioural tendencies
    passing_risk          INTEGER NOT NULL CHECK (passing_risk BETWEEN 0 AND 100),
    dribbling_tendency    INTEGER NOT NULL CHECK (dribbling_tendency BETWEEN 0 AND 100),
    shooting_tendency     INTEGER NOT NULL CHECK (shooting_tendency BETWEEN 0 AND 100),
    pressing_intensity    INTEGER NOT NULL CHECK (pressing_intensity BETWEEN 0 AND 100),
    defensive_aggression  INTEGER NOT NULL CHECK (defensive_aggression BETWEEN 0 AND 100),
    positional_discipline INTEGER NOT NULL CHECK (positional_discipline BETWEEN 0 AND 100),
    -- qualitative behavioural profile stored as JSON (data-driven, Spec §13):
    -- {"preferred_shooting_zones": [...], "preferred_movement_patterns": [...]}
    preferred_shooting_zones      TEXT NOT NULL DEFAULT '[]',
    preferred_movement_patterns   TEXT NOT NULL DEFAULT '[]',

    UNIQUE (team_id, shirt_number)
);

-- ---------------------------------------------------------------------------
-- MANAGERS  (Spec §33 substitutions, §61 career foundation)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS managers (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id       INTEGER NOT NULL UNIQUE REFERENCES teams(id),
    name          TEXT    NOT NULL,
    pressing_style  TEXT  NOT NULL CHECK (pressing_style IN ('High','Mid','Low','Balanced')),
    build_up_style  TEXT  NOT NULL CHECK (build_up_style IN ('Direct','Short','Mixed'))
);

-- ---------------------------------------------------------------------------
-- SQUADS  (Spec §61 career foundation: squads, fixtures, season selection)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS squads (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id       INTEGER NOT NULL REFERENCES teams(id),
    player_id     INTEGER NOT NULL REFERENCES players(id),
    formation_id  INTEGER NOT NULL REFERENCES formations(id),
    match_id      INTEGER REFERENCES matches(id),   -- NULL = default/career squad
    UNIQUE (team_id, player_id, match_id)
);

-- Cross-team guard: a squad may only register players who belong to the
-- squad's team (data-integrity trigger; Spec §61 squads without corruption).
CREATE TRIGGER IF NOT EXISTS trg_squads_team_guard
BEFORE INSERT ON squads
FOR EACH ROW
WHEN NEW.match_id IS NULL
BEGIN
    SELECT CASE
        WHEN (SELECT team_id FROM players WHERE id = NEW.player_id) <> NEW.team_id
        THEN RAISE(ABORT, 'squad player must belong to the squad team')
    END;
END;

-- ---------------------------------------------------------------------------
-- FORMATIONS & TACTICS  (Spec §10 tactics, §20 tactical system)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS formations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL UNIQUE,
    base_shape TEXT    NOT NULL UNIQUE   -- e.g. '4-3-3'
);

CREATE TABLE IF NOT EXISTS formation_slots (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    formation_id  INTEGER NOT NULL REFERENCES formations(id),
    position_id   INTEGER NOT NULL REFERENCES positions(id),
    role_name     TEXT    NOT NULL,          -- e.g. 'LW', 'DM', 'CB' (may repeat: two CBs)
    slot_number   INTEGER NOT NULL CHECK (slot_number BETWEEN 1 AND 11),
    x_offset      REAL    NOT NULL DEFAULT 0.0,
    y_offset      REAL    NOT NULL DEFAULT 0.0,
    UNIQUE (formation_id, slot_number)
);

CREATE TABLE IF NOT EXISTS tactics (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT    NOT NULL UNIQUE,
    team_id          INTEGER NOT NULL UNIQUE REFERENCES teams(id),
    formation_id     INTEGER NOT NULL REFERENCES formations(id),
    defensive_line   TEXT    NOT NULL CHECK (defensive_line IN ('High','Mid','Low')),
    pressing_trigger TEXT    NOT NULL CHECK (pressing_trigger IN ('Aggressive','Balanced','Conservative')),
    attacking_width  TEXT    NOT NULL CHECK (attacking_width IN ('Narrow','Balanced','Wide')),
    tempo            TEXT    NOT NULL CHECK (tempo IN ('Slow','Balanced','Fast'))
);

-- ---------------------------------------------------------------------------
-- MATCH / CAREER FOUNDATION  (Spec §32 match context, §61 career)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS matches (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    home_team_id  INTEGER NOT NULL REFERENCES teams(id),
    away_team_id  INTEGER NOT NULL REFERENCES teams(id),
    competition   TEXT    NOT NULL DEFAULT 'Friendly',
    status        TEXT    NOT NULL DEFAULT 'Scheduled'
                  CHECK (status IN ('Scheduled','InProgress','Finished')),
    started_at    TEXT,
    CHECK (home_team_id <> away_team_id)
);

CREATE TABLE IF NOT EXISTS match_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id   INTEGER NOT NULL REFERENCES matches(id),
    minute     REAL    NOT NULL CHECK (minute >= 0.0),
    event_type TEXT    NOT NULL CHECK (event_type IN
                  ('KickOff','Pass','Shot','Goal','Foul','Card','Offside',
                   'Corner','FreeKick','Penalty','ThrowIn','Substitution','Whistle')),
    team_id    INTEGER REFERENCES teams(id),
    player_id  INTEGER REFERENCES players(id),
    x          REAL,
    y          REAL
);

-- ---------------------------------------------------------------------------
-- ENVIRONMENTS & SEASONS  (Spec §20/§36/§38 environments, seasons detail)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS environments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,   -- 'professional' | 'suburban' | 'rural'
    environment_class TEXT NOT NULL CHECK (environment_class IN ('professional','suburban','rural')),
    surround_trees REAL NOT NULL DEFAULT 0.0 CHECK (surround_trees BETWEEN 0.0 AND 1.0),
    crowd_model TEXT NOT NULL CHECK (crowd_model IN ('mass_segments','individuals')),
    pitch_id    INTEGER REFERENCES pitches(id)
);

CREATE TABLE IF NOT EXISTS weather_states (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,   -- 'clear','overcast','rain','heavy rain','evening','night'
    wetness     REAL    NOT NULL CHECK (wetness BETWEEN 0.0 AND 1.0),
    wind_x      REAL    NOT NULL DEFAULT 0.0,
    wind_y      REAL    NOT NULL DEFAULT 0.0
);

-- ---------------------------------------------------------------------------
-- SIMULATION LAB  (Spec §46 simulation test lab, §47 large-scale simulation)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sim_scenarios (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL UNIQUE,   -- '2v1 attack', 'high press', ...
    seed          INTEGER NOT NULL,
    participants  INTEGER NOT NULL CHECK (participants BETWEEN 1 AND 22),
    phase         TEXT    NOT NULL,
    description   TEXT    NOT NULL DEFAULT ''
);

-- ---------------------------------------------------------------------------
-- SEEDS  (idempotent: safe to re-run via INSERT OR IGNORE)
-- ---------------------------------------------------------------------------
INSERT OR IGNORE INTO surface_types (name, roll_friction, restitution, roughness) VALUES
    ('dry_professional', 0.35, 0.62, 0.02),
    ('worn_grass',       0.28, 0.58, 0.25),
    ('wet_pitch',        0.16, 0.66, 0.05),
    ('rough_rural',      0.42, 0.45, 0.45);

INSERT OR IGNORE INTO positions (name, category) VALUES
    ('Goalkeeper', 'GOALKEEPER'),
    ('Defender',   'DEFENDER'),
    ('Midfielder', 'MIDFIELDER'),
    ('Forward',    'FORWARD');

INSERT OR IGNORE INTO formations (name, base_shape) VALUES
    ('Four-Three-Three',  '4-3-3'),
    ('Four-Four-Two',     '4-4-2'),
    ('Four-Two-Three-One','4-2-3-1'),
    ('Three-Five-Two',    '3-5-2'),
    ('Three-Four-Three',  '3-4-3'),
    ('Four-One-Four-One', '4-1-4-1'),
    ('Five-Three-Two',    '5-3-2');

INSERT OR IGNORE INTO player_archetypes (name, position_id, description) VALUES
    ('Creative playmaker',   3, 'Always seeks the progressive pass and drifts into space'),
    ('Direct winger',        4, 'Exploits space wide and takes defenders on'),
    ('Inverted winger',      4, 'Cuts inside onto the stronger foot'),
    ('Target striker',       4, 'Holds up play and attacks crosses'),
    ('Pressing striker',     4, 'Leads the press from the front'),
    ('Deep playmaker',       3, 'Dictates tempo from deep positions'),
    ('Ball-winning midfielder', 3, 'Wins the ball and covers ground'),
    ('Roaming midfielder',   3, 'Moves box-to-box and joins attacks'),
    ('Overlapping fullback', 2, 'Bombs forward outside the winger'),
    ('Defensive fullback',   2, 'Defends first and stays compact'),
    ('Ball-playing centre-back', 2, 'Builds attacks from the back line'),
    ('Physical centre-back', 2, 'Dominates duels and aerial play'),
    ('Sweeper goalkeeper',   1, 'Sweeps behind a high defensive line');

INSERT OR IGNORE INTO teams (name, short_code, primary_color, secondary_color) VALUES
    ('Kaizer Chiefs', 'KC', '#f2c500', '#000000'),
    ('Orlando Pirates', 'OP', '#000000', '#ffffff'),
    ('Mamelodi Sundowns', 'MS', '#fdb913', '#0072ce');

INSERT OR IGNORE INTO environments (name, environment_class, surround_trees, crowd_model) VALUES
    ('professional_stadium', 'professional', 0.08, 'mass_segments'),
    ('suburban_ground',      'suburban',     0.55, 'individuals'),
    ('rural_village',        'rural',        1.00, 'individuals');

INSERT OR IGNORE INTO weather_states (name, wetness, wind_x, wind_y) VALUES
    ('clear',      0.00, 0.0, 0.0),
    ('overcast',   0.00, 0.0, 0.0),
    ('rain',       0.60, 0.0, 0.0),
    ('heavy rain', 1.00, 0.0, 0.0),
    ('evening',    0.00, 0.0, 0.0),
    ('night',      0.00, 0.0, 0.0);

INSERT OR IGNORE INTO sim_scenarios (name, seed, participants, phase, description) VALUES
    ('2v1 attack',          1,  3, 'attacking', 'Two attackers vs one defender'),
    ('3v2 counterattack',   2,  5, 'transition', 'Counter with numeric advantage'),
    ('high press',          3,  4, 'defending', 'Coordinated aggressive pressing'),
    ('low block',           4,  6, 'defending', 'Compact deep defensive block'),
    ('corner',              5,  14,'set piece', 'Corner routine with marking'),
    ('penalty',             6,  2, 'set piece', 'Penalty kick and goalkeeper'),
    ('counterpress',        7,  6, 'transition', 'Immediate press after losing possession'),
    ('switch of play',      8,  8, 'attacking', 'Switching the point of attack'),
    ('wet pitch',           9,  8, 'environment','Wet surface conditions');

-- ---------------------------------------------------------------------------
-- FORMATION SLOTS — reference 4-3-3 starting XI (positions: 1 GK, 2 DEF,
-- 3 MID, 4 FWD). Every other formation is added through the content pipeline
-- (verified by tests/test_database_followups.py).
-- ---------------------------------------------------------------------------
INSERT OR IGNORE INTO formation_slots (formation_id, position_id, role_name, slot_number, x_offset, y_offset) VALUES
    (1, 1, 'GK', 1, -2.5,  0.0),
    (1, 2, 'LB', 2,  1.0,  6.0),
    (1, 2, 'CB', 3,  0.5,  1.5),
    (1, 2, 'CB', 4,  0.5, -1.5),
    (1, 2, 'RB', 5,  1.0, -6.0),
    (1, 3, 'DM', 6,  3.5,  0.0),
    (1, 3, 'CM', 7,  4.5,  3.0),
    (1, 3, 'CM', 8,  4.5, -3.0),
    (1, 4, 'LW', 9,  5.5,  5.0),
    (1, 4, 'ST', 10, 6.5,  0.0),
    (1, 4, 'RW', 11, 5.5, -5.0);
