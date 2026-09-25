# DISKO — MASTER TEST PLAN (STLC)

> Test-first. Nothing is built until its requirement is encoded as a test.
> This document is the single source of truth linking
> **requirement → acceptance criterion → test(s) → current status**.

---

## 1. Document control

| Field | Value |
|---|---|
| Product | Disko — simulation-first 3D football simulator |
| Target platform | Windows 10/11 x64 (packaged build) |
| Spec sources | `initial_specific.md` (authoritative), `intial.md` (original brief) |
| Test runner | Python 3 + pytest (portable; identical on Windows target & Linux CI) |
| Test location | `tests/` (pure test code + dependency-free `_harness`) |
| Version | 0.1.0 (Phase 0 — test-first foundation) |
| Date | 2026-09-25 |

## 2. Strategy

1. **Requirements → tests.** Every Spec requirement ID is mapped to one or
   more executable tests. No requirement may be "done" without a test.
2. **Deterministic first.** All simulation inputs carry seeds; all fixtures
   are reproducible (`SIM-001`). Physics/AI checks use the reference harness
   in `tests/_harness/` which models the *numerical contracts*, not the game.
3. **Portable.** Tests run on Windows 10/11 x64 (the build machine) and on
   Linux CI equally; Windows-specific checks are skipped (not failed)
   elsewhere.
4. **Phase-appropriate.** Today the repo is Phase 0: schema, determinism,
   contracts, platform, tooling, engine-gate, performance and packaged-build
   *contracts* are executable. Gameplay/AI/audio tests become enabled as each
   phase's implementation lands. Tests that require an implementation are
   written **now** as spec-tests and marked `@pytest.mark.serving`, so the
   build phases have a pre-agreed definition of done already locked in.

## 3. Test pyramid & stages (Spec §68)

```text
                 FULL MATCH (slow, CI gate)
              /                            \
      SCENARIO TESTS                  PERFORMANCE / SOAK
         /                                     \
   INTEGRATION TESTS                       PACKAGED BUILD
         \                                     /
             UNIT TESTS  (fast, every change)
```

| Gate | When | Command |
|---|---|---|
| Smoke / Unit | every change | `python -m pytest -m "unit or smoke or db or determinism or architecture"` |
| Physics | subsystem change | `python -m pytest -m "physics or ball"` |
| AI / Tactics | AI change | `python -m pytest -m "ai or tactics or player"` |
| Simulation | milestone | `python -m pytest -m simulation` |
| Performance / soak | milestone / CI | `python -m pytest -m perf` |
| Packaged build | release | `python -m pytest -m packaging` + Gauntlet/editor |
| Full regression | release gate | `python -m pytest` |

## 4. Requirement traceability matrix

### 4.1 Foundation, determinism & platform (Phase 0)

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| §5 bootstrap structure | domain separation, no giant game class | `test_environment.py::TestRepositoryStructure` | ✅ |
| §4.2 engine decision | `/docs/ENGINE_DECISION.md` exists | `test_environment.py::TestRepositoryStructure::test_engine_decision_doc_exists` | ✅ |
| §4.1 E-001..E-007 | engine capability gate | `test_engine_gate.py` + `test_performance.py::TestEngineCapabilities` | ⏳ docs-contract (serving) |
| §9 / SIM-001 | identical seed/inputs ⇒ identical state | `test_determinism.py::TestSimFloorDeterminism`, `test_environment.py::TestDeterminism` | ✅ |
| §9 P-007 | time never backwards | `test_environment.py::TestDeterminism::test_time_never_moves_backwards` | ✅ |
| §9 five time domains | sim/render/anim/audio/input separated | `test_determinism.py::TestSpecAnchor::test_simulation_time_separate_from_render_time` | ✅ |
| §44/§59/§60 data-driven | schema + content pipeline | `test_database.py` (all classes) | ✅ (schema contract) |
| §54/§9 fixed timestep | fixed dt, sim≠render | `test_determinism.py` | ✅ |

### 4.2 Ball physics

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| BALL-PHY-001 | ball never teleports | `test_ball.py::TestBallPhysics::test_no_teleport` | ✅ (contract) |
| BALL-PHY-002 | bounce from surface params (not canned) | `test_ball.py::test_bounce_uses_restitution` | ✅ |
| BALL-PHY-003 | surface variation → different behaviour | `test_ball.py::test_surface_variation` | ✅ |
| BALL-PHY-004 | spin ⇒ trajectory deviation (Magnus) | `test_ball.py::TestBallPhysics::test_spin_deviation` | ✅ |
| BALL-PHY-005 | deflection = physical, not canned | `test_ball.py::TestBallPhysics::test_deflection_is_physical` | ✅ |
| BALL-PHY-006 | no unexplained energy gain | `test_ball.py::TestBallPhysics::test_no_self_acceleration_from_spin`, `test_determinism.py` | ✅ |

### 4.2b Ball-physics research anchors & playability (added in critique pass)

| Concern | Acceptance | Test(s) | Status |
|---|---|---|---|
| Magnus magnitude | ~7–8 m/s² at 26 m/s, 8 rev/s (Asai 2007) | `test_physics_validation.py::TestMagnusAgainstAsai2007` | ✅ |
| Drag crisis Cd(v) | 0.45 low-speed → 0.20 high-speed | `test_physics_validation.py::TestDragAgainstLiterature` | ✅ |
| Rolling realism | 14 m/s pass rolls 10–40 m; wet > dry > rural | `test_physics_validation.py::TestRollingAnchors` | ✅ |
| Bounce realism | 2 m drop rebounds ≈ e²·h₀ | `test_physics_validation.py::TestBounceAnchors` | ✅ |
| Playability stats | physics-only open-net rate realistic; +pro save ⇒ real match goals | `test_playability.py` | ✅ |
| No hidden success probability | harness contains no outcome RNG | `test_playability.py::TestNoHiddenProbabilityManipulation` | ✅ |
| Weather–physics link | rain→surface; wind→relative drag; deterministic | `test_weather.py` | ✅ |
| Whole-trajectory fidelity | penalty ≤0.6 s; clearance 30–60 m; corner 25–55 m | `test_trajectories.py` | ✅ |
| Pitch geometry (Law 1) | goal/penalty/centre/corner dimensions exact | `test_pitch.py` | ✅ |
| Simulation lab runner | seeded scenario runner + fixtures + batch statistics | `test_lab.py` | ✅ |
| Career foundation | 11-slot formations, squads, cross-team trigger | `test_database_followups.py` | ✅ |

### 4.2c Environment & presentation detail (added in user-detail pass)

| Concern | Acceptance | Test(s) | Status |
|---|---|---|---|
| Seasons & foliage | autumn village: falling leaves; rural > suburban > pro | `test_seasons.py` | ✅ |
| Physical leaf litter | litter reduces grip; wet leaves slicker; ball disperses litter | `test_seasons.py` | ✅ |
| Time-of-day | accelerated sunset→night; floodlights fade in; colour ramp | `test_time_of_day.py` | ✅ |
| Pitch deformation | slides/foot/ball leave divots; deterministic; zoned | `test_pitch_contact.py` | ✅ |
| Contact physics | player-player momentum conserved, no energy gain, no interpenetration | `test_pitch_contact.py` | ✅ |
| Crowd detail | event-driven; segment latency; vendors/drummers/kids per location | `test_crowd_detail.py` | ✅ |
| Rendering tiers | 4 tiers; hardware RT Ultra-only; sim identical across tiers | `test_rendering.py` | ✅ |
| AI behavioural detail | perception regions, utility+reason, identity divergence, phase probes | `test_ai_detail.py` | ✅ (contracts) |
| More scenarios | clearance + rebound added to lab registry & fixtures | `test_lab.py`, `tests/fixtures/` | ✅ |
| Goal-frame physics | post/crossbar deflection + net never tunnels + keeper parry | `test_match_rules.py` | ✅ |
| Offside & match rules | offside geometry + match clock (halves, added time, monotonic) | `test_match_rules.py` | ✅ |
| Passing detail | distance-weighted pass, pressure accuracy, weak foot, through balls | `test_match_rules.py::TestPassingDetail` | ✅ |
| Shadows & lighting | shadow length tracks sun; night has no sun shadows | `test_shadows.py` | ✅ |
| Integration | pass→through→shot→post→keeper chain; mini-match pace/build-up | `test_integration.py` | ✅ |
| Player attributes (full §13) | sprint_speed restored; 8 physical + qualitative behavioural JSON | `test_database.py`, schema | ✅ |

### 4.3 Player locomotion & identity

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| PLAYER-LOC-001 | no instant sprint speed | `test_player.py::TestLocomotion::test_acceleration_bound` | ✅ |
| PLAYER-LOC-002 | measurable braking distance | `test_player.py::TestLocomotion::test_braking_distance_positive` | ✅ |
| PLAYER-LOC-003 | turn radius depends on speed/agility/balance | `test_player.py::TestLocomotion::test_turn_rate_speed_dependent` | ✅ |
| PLAYER-LOC-004 | different profiles ⇒ different movement | `test_player.py::TestIdentity::test_different_players_different_run` | ✅ |
| PLAYER-LOC-005 | never exceed physical limits | `test_player.py::TestLocomotion::test_no_overspeed` | ✅ |
| PLAYER-ID-001/002/003 | personalities diverge | `test_personality.py` | ⏳ serving |
| §13 attributes | complete attribute groups | `test_database.py::TestSchemaEntities` | ✅ |

### 4.4 AI — perception & decision

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| AI-PER-001 | occlusion limits perception | `test_ai.py::TestPerceptionContract` | ⏳ serving |
| AI-PER-002 | closer ⇒ faster reaction | `test_ai.py::TestPerceptionContract` | ⏳ serving |
| AI-PER-003 | information delay exists | `test_ai.py::TestPerceptionContract` | ⏳ serving |
| AI-DEC-001 | target receiver's *future* position | `test_ai.py::TestDecisionContract` | ⏳ serving |
| AI-DEC-002 | pressure alters decisions | `test_ai.py::TestDecisionContract` | ⏳ serving |
| AI-DEC-003 | risk emerges from context (no cheat) | `test_ai.py::TestDecisionContract` | ⏳ serving |

### 4.5 Team AI & tactics

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| TEAM-TAC-001 | formation integrity | `test_tactics.py` | ⏳ serving |
| TEAM-TAC-002 | possession shape change | `test_tactics.py` | ⏳ serving |
| TEAM-TAC-003 | defensive compactness | `test_tactics.py` | ⏳ serving |
| TEAM-TAC-004 | width maintained | `test_tactics.py` | ⏳ serving |
| OFFBALL-001 | striker creates space away from ball | `test_tactics.py` | ⏳ serving |
| §20 formations list | all seven seeded | `test_database.py::TestSeeds::test_all_seven_formations_seeded` | ✅ |

### 4.6 Gameplay (passing / control / shooting / defending)

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| PASS-001 | lead a moving receiver | `test_ball.py` + future `test_gameplay.py` | partial ⏳ |
| PASS-002 | pressure degrades accuracy | future `test_gameplay.py` | ⏳ serving |
| PASS-003 | weak foot matters | future `test_gameplay.py` | ⏳ serving |
| CONTROL-001 | first touch varies by profile | future `test_gameplay.py` | ⏳ serving |
| SHOOT-001/002/003 | composed vs rushed + spin + pressure | future `test_shooting.py` | ⏳ serving |
| DEF-001/002/003 | delay not dive-in; no double-chase; line discipline | future `test_defending.py` | ⏳ serving |

### 4.7 Referee / laws / set pieces / goalkeeper / match context

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| OFFSIDE-001 | deterministic offside fixtures | future `test_match_rules.py` | ⏳ serving |
| FOUL-001 | context → decision (advantage, cards) | future `test_match_rules.py` | ⏳ serving |
| MATCH-OFF-001 | officials interpret events by context | future `test_match_rules.py` | ⏳ serving |
| GK-001/002/003 | threat-geometry positioning, no wandering, rebound re-decision | future `test_goalkeeper.py` | ⏳ serving |
| CONTEXT-001/002 | score/time alters risk; physics unchanged | future `test_match_rules.py`; `test_performance.py::TestNoFakeDifficulty` | partial ⏳ |
| DIFFICULTY-001 | physics identical across difficulty | future `test_difficulty.py` | ⏳ serving |

### 4.8 Fatigue / momentum / crowd / audio / weather / animation / rendering / input / camera / replay

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| FAT-001/002 | fatigue changes execution; progressive | future `test_fatigue.py` | ⏳ serving |
| §29 momentum | emergent (no hidden variable) | future `test_momentum.py` | ⏳ serving |
| CROWD-001 | intensity differs (no shot/save/post/goal) | future `test_crowd.py` | ⏳ serving |
| WEATHER-001 | wet vs dry surface behaviour | `test_ball.py::test_surface_variation` (physics side) | partial ✅ |
| ANIM-001/002/003 | foot-ball contact, move consistency, no skating | future `test_animation.py` | ⏳ serving |
| §42/§43 rendering/input | quality tiers; abstracted input | future `test_rendering.py` / `test_input.py` | ⏳ serving |
| §44/§45 camera/replay | cameras + replay state | `test_determinism.py` (state capture) + future | partial ✅ |

### 4.9 Performance, soak, packaging

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| PERF-001 | no simulation starvation on 22-player match | `test_performance.py` | ⏳ serving (budgets) |
| PERF-002 | subsystem budget caps | `test_performance.py` | ⏳ serving |
| PERF-003 | AI cost bounded vs crowd/objects | `test_performance.py` | ⏳ serving |
| PERF-004 | scalable quality tiers, sim unaffected | `test_performance.py` | ⏳ serving |
| §53 soak | memory growth bounded | future `test_soak.py` | ⏳ serving |
| §71 packaged build test | launch→match→pause→exit | `test_packaging.py` + setup/build scripts | ⏳ serving |
| §72 clean-machine test | no editor deps | `test_packaging.py` | ⏳ serving |
| §42/§73 budgets | explicit budgets | `test_performance.py::TestBudgets` | ✅ (budget table) |

### 4.10 Simulation lab / pathology / properties

| Requirement | Acceptance | Test(s) | Status |
|---|---|---|---|
| §46/§47 lab scenarios | seeded scenarios, 10k iterations | DB seeds ✅ + future lab runner | partial ✅ |
| §48 pathology detection | defenders bunching etc. | `tests/_harness/` + future lab | ⏳ serving |
| P-001..P-009 property tests | invariants hold | `test_ball.py::TestPhysicalInvariants` | ✅ (ball side) |

## 5. Determinism contract (how the harness guarantees flake-free runs)

- **Seeds:** every scenario test derives its RNG from an explicit `seed`;
  tests never read wall-clock time for randomness.
- **Ordering:** collection order is pinned (`conftest.py`).
- **Platform:** physical constants are S.I.-unit, stored once in
  `tests/_harness/constants.py` (single source of truth).
- **Tolerance policy:** equality checks use `pytest.approx` with explicit
  `rel/abs` where physics is involved; bit-identical where reproducibility is
  the requirement.

## 6. Definition of Done for a test (Spec §80)

A requirement test is "done" when it is:

1. traceable to a Spec requirement ID;
2. deterministic (seed + fixed dt);
3. pass/fail with a concrete measurement;
4. fast enough for its stage gate;
5. present in this matrix with a status.

A *phase* is "done" only when every test in its group is **enabled and
green**, not skipped.

## 7. Status key

| Symbol | Meaning |
|---|---|
| ✅ | Executable now and passing |
| ⏳ serving | Test written as a contract/spec-test; requires implementation (marked `serving`) |
| partial | Enforced at the physics/data contract level now; full gameplay test lands in its build phase |

## 8. How a build phase proceeds (agent loop, Spec §78)

```text
pick requirement -> ensure test exists & failing -> implement -> build
-> run test -> run scenario -> observe -> profile -> critique
-> fix root cause -> add regression test -> update this matrix
```
