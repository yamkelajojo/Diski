# Diski

**Disko (Diski)** — a **simulation-first 3D football/soccer simulator** for
**Windows 10/11 x64 desktop**.

> **Current stage: test-first foundation (Phase 0).**
> The product and engineering specification lives in
> [`initial_specific.md`](initial_specific.md) (authoritative) and
> [`intial.md`](intial.md) (original brief). This repository currently contains
> **requirements encoded as automated tests** — no game code has been written
> yet, by design. The implementation is built *against these tests* in later
> phases.

---

## 1. The contract

The specification defines a football engine where believable football
**emerges** from physics, player identity, perception, decision-making,
tactics, fatigue, momentum, match rules, animation, crowds, audio, weather and
South African environments.

Every meaningful requirement carries a unique ID (`BALL-PHY-001`,
`PLAYER-LOC-001`, `AI-DEC-001`, `TEAM-TAC-001`, `PERF-001`, …) and is encoded
as an executable test. **A requirement without a test is incomplete.**

## 2. Repository layout

```text
Diski/
├── initial_specific.md   # authoritative PRD + TDD engineering spec
├── intial.md             # original build brief
├── specs/
│   └── db_schema.sql     # data-driven DB architecture contract (§44/§59)
├── tests/
│   ├── _harness/         # dependency-free deterministic reference models
│   │                     #   (ball/player physics, LRU, stats, impl guards)
│   ├── conftest.py       # fixtures + deterministic collection order
│   └── test_*.py         # the test pyramid (see below)
├── docs/
│   ├── ENGINE_DECISION.md# engine-selection gate (§4)
│   ├── TEST_PLAN.md      # master test plan + traceability matrix
│   ├── PHYSICS.md        # ball/player/environment physics provenance + anchors
│   └── CRITICAL_REVIEW.md# self-critique: what's real, what's deferred, what broke
├── scripts/
│   ├── setup.ps1         # Windows bootstrap (venv + pytest)
│   ├── setup_tooling.ps1 # optional heavy toolchain (UE5, 7-Zip, Git)
│   ├── build.ps1         # pipeline entry point (test groups)
│   └── tasks/            # agent task runner (Windows)
├── requirements-dev.txt
└── pytest.ini            # test groups / markers
```

## 3. Running the tests

The suite is **pure Python (stdlib) + pytest** and runs identically on the
Windows 10/11 x64 target machine and on Linux CI. Windows-specific checks
auto-skip (never fail) on non-Windows hosts.

### Windows (the build machine)

```powershell
# One-time bootstrap (creates .venv, installs pytest, smoke-runs the suite)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup.ps1

# Run tests any time
.venv\Scripts\python -m pytest

# Test groups (Spec §69)
.venv\Scripts\python -m pytest -m "physics or ball"        # physics only
.venv\Scripts\python -m pytest -m "ai or tactics"          # AI/tactics contracts
.venv\Scripts\python -m pytest -m simulation               # simulation lab
.venv\Scripts\python -m pytest -m perf                     # performance budgets
```

### Linux / CI

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

## 4. Test pyramid (Spec §68)

```text
                 FULL MATCH (slow, CI gate)
              /                            \
      SCENARIO TESTS                  PERFORMANCE / SOAK
         /                                     \
   INTEGRATION TESTS                       PACKAGED BUILD
         \                                     /
             UNIT TESTS  (fast, every change)
```

| Suite | Covers |
|---|---|
| `test_environment.py` | determinism, platform/toolchain, repo structure | 
| `test_database.py` | DB schema, seeds, constraints, content pipeline |
| `test_determinism.py` | fixed timestep, seed reproduction, energy sanity |
| `test_ball.py` | BALL-PHY-001..006 + property invariants |
| `test_physics_validation.py` | quantitative anchors vs published research (Asai, Goff & Carré, IAW) |
| `test_playability.py` | statistical playability: real goal rates emerge from physics+geometry (no scripted saves) |
| `test_trajectories.py` | whole-flight validation: penalty/clearance/corner/pass vs research |
| `test_weather.py` | deterministic weather: rain→surface, wind→relative drag |
| `test_pitch.py` | Laws-of-the-Game pitch geometry + surface data-drivenness |
| `test_lab.py` | deterministic simulation-lab runner + fixtures + batch statistics |
| `test_database_followups.py` | career foundation: 11-slot formations, squads, revalidation |
| `test_seasons.py` | seasons & physical foliage: autumn village, leaf litter affects ball roll |
| `test_time_of_day.py` | accelerated cinematic sunset→night + floodlights + colour ramp |
| `test_pitch_contact.py` | pitch deformation (divots) + player-player/ball contact physics |
| `test_crowd_detail.py` | layered crowds: stadium segments vs community vendors/drummers/kids |
| `test_rendering.py` | quality tiers + ray-tracing (Ultra) + simulation-independence |
| `test_ai_detail.py` | AI perception/decision/personality/phase-behaviour detail contracts |
| `test_player.py` | PLAYER-LOC-001..005 + identity divergence |
| `test_engine_gate.py` | E-001..E-007 engine-selection gate |
| `test_performance.py` | explicit budgets, micro-benchmarks, cache bounds |
| `test_ai.py` / `test_tactics.py` / `test_personality.py` | AI/perception/decision/tactics contracts |
| `test_gameplay.py` / `test_presentation.py` | passing/shooting/defending/GK/rules + presentation |
| `test_simulation_lab.py` | scenarios, pathology detection, stats methodology |
| `test_property_based.py` | P-001..P-009 invariants |
| `test_packaging.py` | packaging workflow + clean-machine contract |

## 4b. Physics provenance

The ball/player/environment constants are not guesses — every value is traced
to a published source or flagged as an engineering estimate, and the
behaviour they produce is regression-locked by numerical anchor tests. See
[`docs/PHYSICS.md`](docs/PHYSICS.md) and the audit in
[`docs/CRITICAL_REVIEW.md`](docs/CRITICAL_REVIEW.md).

Tests whose implementation phase has not started yet are **written now** and
marked `serving` (skipped with an explicit message). They promote to active
automatically the moment the implementation exposes the required symbol — no
test edits needed. See [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md) for the full
traceability matrix and status.

## 5. Definition of done (Spec §80)

A feature is done when: implementation exists **+** automated tests exist **+**
integration works **+** failure cases tested **+** performance measured **+**
debug support exists **+** regression protection exists **+** manual realism
review passes. *"It compiles" is not done.*

## 6. Phase 1 — physical football core ✅

The simulation implementation now lives in the **`disko/`** package (pure
Python, deterministic, importable standalone) and satisfies the Phase-1 exit
condition (§62): *"a minimal physically coherent football scene exists."*

| Module | What it does |
|---|---|
| `disko/vec3.py` | immutable value 3-vector |
| `disko/constants.py` | field geometry, surfaces, drag crisis, simulation dt |
| `disko/ball.py` | physical ball (RK4, drag crisis + Magnus, ground response) |
| `disko/player.py` | §13 profile (physical + behavioural attributes) & locomotion |
| `disko/world.py` | 22-player scene, fixed tick, separation, ball contacts, bounds |
| `disko/camera.py` | broadcast + follow cameras (simulation-independent) |
| `disko/runtime.py` | monotonic input store + bounded replay snapshots |
| `disko/gameplay.py` | first touch, pass/shoot, lead vector, possession (Phase 2) |
| `disko/ragdoll.py` | active-ragdoll policy (impulse threshold + recovery) |
| `disko/perception.py` | FOV, occlusion, reaction/info latency, distance bands (Phase 3) |
| `disko/decision.py` | utility + personality-driven decisions, risk/reason (Phase 3) |
| `disko/offball.py` | support, checking, run-behind, drag-clear, width/depth (Phase 3) |
| `disko/defending.py` | threat angle, contain, double-chase, line-step (Phase 3) |
| `disko/fatigue.py` | two-bucket physiology: transient (ATP-PCr) + chronic (glycogen) (Phase 4) |
| `disko/phase.py` | §22 phase machine — build-up…counterattack + press/recover windows (Phase 4) |
| `disko/tactics.py` | formations, dynamic possession shape, compactness, width (Phase 4) |
| `disko/goalkeeper.py` | threat-geometry positioning, parry saves, rebounds (Phase 4) |
| `disko/referee.py` | offside geometry + context-based foul/sanction classification (Phase 4) |
| `disko/match.py` | match clock, halves + added time, late-game context (Phase 4) |
| `disko/shot_knowledge.py` | source-annotated shot speeds + rev-derived spin/curve (Phase 4) |
| `disko/aerial.py` | arrival windows, volley/header timing, duels, crosses (Phase 4) |
| `disko/brain.py` | team brain: phase→tactics→individual decisions, LOD tiers (§55) (Phase 5) |
| `disko/match_engine.py` | deterministic 22-player match loop (physics + AI + GK + referee + match personality) (Phase 5/6) |
| `disko/simlab.py` | simulation lab — thousands of seeded matches, pathologies, soak (Phase 5) |
| `disko/confidence.py` | per-player confidence/momentum — heterogeneous boosts, no `momentum += 10` (Phase 6) |
| `disko/substitutions.py` | fresh-legs biology + game-state-driven sub timing (55'–90') (Phase 6) |
| `disko/zones.py` | pitch zones → crossing/curler/shoot/switch playstyle policy (Phase 6) |
| `disko/goal_kicks.py` | short-vs-long goal kicks (researched risk/reward) + receiving behaviour (Phase 6) |
| `disko/tackling.py` | slide-tackle physics (surface-dependent glide) + emergent fouls (Phase 6) |
| `disko/passing_receiving.py` | interceptions, trap velocity, one-touch pass divergence, shot precision (Phase 6) |
| `disko/statcast.py` | post-match player ratings + man-of-the-match (dependency-light) (Phase 6) |
| `disko/highlights.py` | skip-celebration control flow + highlight capture/replay index (Phase 6) |
| `disko/footedness.py` | strong-vs-weak foot decision; weak-foot experience recovers penalty (Phase 7) |
| `disko/traits.py` | derived player traits (playmaker, crosser, speedster, captain…) with heterogeneous effects (Phase 7) |
| `disko/body.py` | height/jump/reach/header success + shoulder tussles + reflex latency (Phase 7) |
| `disko/coordination.py` | leader-driven tactical adjustment, reformation, re-positioning (Phase 7) |
| `disko/replays.py` | cinematic replay director — legal shot list + slow-mo speed ramp (Phase 7) |
| `disko/analytics.py` | dependency-light SPADL/xG/xT/VAEP port (cross-validated vs socceraction) (Phase 7) |
| `disko/motion.py` | field/pace feel metrics + sprint physics + per-position distance budgets (Phase 8) |
| `disko/moments.py` | per-player zone-occupancy/distance/sprint accumulation (Phase 8) |

Pre-written serving contracts for `World.*` / `Runtime.*` **auto-activated**
the moment `tests/_impl/__init__.py` exposed them (P-002, P-005, P-006,
P-007, P-008, P-009), exactly as designed.

## 7. Phases

1. ✅ **Phase 0** — foundation + test pyramid (PR #1).
2. ✅ **Phase 1** — physical football core (`disko/`; pitch/ball/players/movement/camera).
3. ✅ **Phase 2** — ball play (`disko/gameplay.py`; receive/trap/pass/shoot/possession).
4. ✅ **Phase 3** — individual AI (`disko/perception.py`, `decision.py`,
   `offball.py`, `defending.py`; full §13 player profile): FOV/occlusion/latency
   perception, utility + personality-driven decisions with risk/reason and
   score/time urgency, off-ball movement, defensive intelligence.
5. ✅ **Phase 4** — team intelligence + sports science (`disko/fatigue.py`,
   `phase.py`, `tactics.py`, `goalkeeper.py`, `referee.py`, `match.py`,
   `shot_knowledge.py`, `aerial.py`): physiological fatigue, the §22 phase
   machine (build-up ↔ counterpress ↔ counterattack) with research-grounded
   transition windows, team formations/compactness/width, goalkeeping,
   match law, and source-annotated shot/bend + aerial timing. Research in
   `docs/GAME_INTELLIGENCE_RESEARCH.md`.
6. ✅ **Phase 5** — complete match (`disko/brain.py`, `disko/match_engine.py`,
   `disko/simlab.py`): a deterministic, legal, 22-player match — LOD-tiered
   team AI, fatigue-degraded execution, physical ball, goalkeeper saves,
   offside geometry, context fouls, match clock with added time, recorded
   statistics, and a Simulation Lab for thousands of seeded matches with
   pathology detection. Exit condition met: *a complete legal football match
   can occur.*
7. ✅ **Phase 6 (match personality)** — the headless-testable personality core
   the brief demands (the full animation/presentation slice stays for UE5).
   `disko/confidence.py` (heterogeneous per-player momentum — sometimes a
   boost, sometimes little, never `momentum += 10`), `substitutions.py`
   (fresh-legs biology; trailing sides sub earlier, 55'–90' window),
   `zones.py` (wings → crossing/curlers, central → shoot, cross-field switch),
   `goal_kicks.py` (short vs long from researched risk/reward + split
   defenders/showing receivers), `tackling.py` (surface-dependent slide
   physics + emergent fouls — never pre-programmed), `passing_receiving.py`
   (interceptions incl. misreads, trap velocity, one-touch divergence, shot
   precision/power), `statcast.py` (ratings + man-of-the-match),
   `highlights.py` (skip-celebration control flow — goal → celebration →
   resume with no crash — plus goal/miss/post/foul/save/assist capture).
   All wired into `MatchEngine(personality=True)` behind a UI-pass gate
   (`personality=False` restores the Phase-5 loop exactly).
8. ✅ **Phase 7 (physical/trait personality)** — `disko/footedness.py`
   (players *choose* their strong vs weak foot; weak-foot experience recovers
   the penalty), `disko/traits.py` (derived traits — playmaker, crosser,
   free-kick specialist, speedster, stopper, aerial threat, anchor
   midfielder, precision passer, scoring/winger fullback, slide leader,
   captain, keeper flier/distributor — with heterogeneous, bounded effects
   and a leader's team rally), `disko/body.py` (height ↔ jump/reach/header
   success, with the documented "low-ball let-down" asymmetry; shoulder-to-
   shoulder running tussles with speed/strength/agility/tug/pacing (attack +
   defence); reflex latency), `disko/coordination.py` (leader-driven reform,
   re-positioning, counters), `disko/replays.py` (cinematic replay director —
   deterministic, timing-legal shot list with a slow-mo strike envelope for
   the UE5 camera), `disko/analytics.py` (dependency-light SPADL/xG/xT/VAEP
   port, **cross-validated against the real `socceraction`** in
   `tests/test_phase7_cross_validation.py`). 647 passed / 40 skipped.
9. ✅ **Phase 8 (field/pace balance + player activity)** — `disko/motion.py`
   (research-grounded pace feel metrics: half-pitch sprint 5–9 s, full
   length 10–18 s, width 6–11 s at elite 8.3–10.3 m/s; two-phase accel→cruise
   sprint physics; per-position distance budgets GK 2–5 / CB 7–9.2 / FB·W
   9–11 / CM 9–12 / ST 8–10 km; ~33 sprints/match at 150–300 m full-sprint),
   `disko/moments.py` (per-player 3×3 zone-occupancy accumulator + distance +
   sprint count, exposed in `MatchEngine.statistics()["player_stats"]` with
   `distance_km` + `dominant_zone` per player). 672 passed / 40 skipped.
10. ⏭️ **Phase 6b** — animation/presentation (crowd, render, audio, weather,
   lighting; motion matching incl. active ragdoll; UE5 camera binding for
   `disko/replays.py`) → optimisation → realism audit. Research map in
   `docs/RESEARCH_LIBRARIES.md`.

### Character physics decision (active ragdoll)

See **`docs/RAGDOLL_DECISION.md`**. Locomotion & ball-play stay kinematic
(motion matching + IK + foot-planting) so movement keeps its weight and
control; tackles/clashes/falls *exceed an impulse threshold* and transition
the body to **active ragdoll** (physics + pose motors), then blend back to
locomotion by a recovery window. The portable policy lives in
`disko/ragdoll.py` (tested in `tests/test_ragdoll.py`); Phase 6 wires it to
UE5 Physical Animation.

The engine-selection gate (`docs/ENGINE_DECISION.md`) names **Unreal Engine
5.x** as the default candidate (Chaos physics, MassEntity, Motion Matching,
Automation Framework/Gauntlet), to be confirmed by the Phase-0 spike against
gates E-001..E-007.
