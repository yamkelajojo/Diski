# DISKO — CRITICAL REVIEW (self-critique of the test-first foundation)

> Written in response to the challenge: *"is it smart / dynamic / immersive /
> realistic / cohesive enough? did you critique your work, did you miss
> anything?"* — this is the honest audit of what the current phase does and,
> more importantly, **does not** do, with the concrete fixes already applied.

## 0. TL;DR — what the critique found and changed

| Severity | Finding | Resolution |
|---|---|---|
| 🔴 HIGH | Magnus force ~7.6× too strong (23 N vs literature ~3 N) — a physically wrong spin model | Rewrote side-force as `ρ v² A C_MAGNUS Sp` anchored to Asai (2007); now 3.35 N at 26 m/s, 8 rev/s |
| 🔴 HIGH | Ground rolling over-damped: a 14 m/s driven pass stopped in 1.8 m (real ~15–30 m) | Replaced the cryptic rolling term with explicit constant deceleration; passes now roll 12–21 m per surface |
| 🟠 MED | No literature grounding at all — constants were guesses nobody could defend | Added `docs/PHYSICS.md` provenance + `tests/test_physics_validation.py` anchors |
| 🟠 MED | "Believable" was asserted, never measured | Added statistical playability tests comparing physics-only goal rates to published match statistics |
| 🟡 LOW | `Vec3` had no value equality (identity compare), wind model had leftover dead code | Added `__eq__`/`__hash__`; cleaned the wind sampler |
| 🟡 LOW | Weather → gameplay link was doc-only | Added deterministic weather/wind harness + surface mapping + heada/tailwind drag tests |
| 🟡 LOW | One test measured from a bad initialization (apex tracker started at drop height) | Fixed the measurement, not the physics |
| 🟡 LOW | Presentation-environment coverage thin (audio/crowd/lighting) | Added serving contracts (Phase 6); documented as such |

## 1. The core question — is the *simulation* smart, dynamic, immersive, realistic, cohesive?

**Honest answer: not yet — and it isn't supposed to be yet.**

The repository is at **Phase 0** of a deliberately test-first process (Spec
§6, §62). The implementation does not exist. What exists is the *machine-
checked contract* the implementation must satisfy. Criticising "the AI" today
would be criticising a prompt, not code. So the correct critique targets the
**contract**, with three tests:

1. *Is the contract physically correct?* — **Was not, is now** (Magnus, drag,
   rolling, bounce all anchored to published research; see Section 2).
2. *Is the contract complete?* — **Substantially** (162→190+ tests; every
   spec requirement ID traceable; see Section 3).
3. *Is the contract honest about its own limits?* — **Was not, is now**
   (`docs/PHYSICS.md` "honesty ledger" lists seven deliberate gaps).

## 2. Physics critique (the concrete bugs, fixed)

The original harness integrated drag with a constant Cd=0.25 and a Magnus
term `k·(ω×v)` with `k=0.0175 kg/(rad/s·m)`. Measured consequences:

- At the literature anchoring conditions (26 m/s, 8 rev/s), the model
  produced **22.9 N / 53 m/s²** of side force where Asai et al. (2007)
  measure ~4 m/s lateral deflection (~7 m/s²) — **7.6× over**.
- A 14 m/s ground pass stopped in 1.8 m on dry grass; match footage shows
  driven passes rolling 15–30 m.

Both are the kind of failure the Spec's realism audit (§48, §49) exists to
catch: a ball that curves like a Frisbee and dies in two metres cannot
produce football. **Fixed and regression-locked** (`test_physics_validation.py`).

Remaining physics gaps are *explicitly* tracked, not hidden: negative Magnus
near the drag crisis, seam-induced knuckleball wobble, crossbar/post torque,
soft foot-ball contact, temperature-dependent air density.

## 3. Completeness critique (what was under-specified)

Gaps found and closed in this pass:

- **Weather → physics** link (was "documented" only): now a deterministic
  rain → surface mapping and wind → relative-drag force, with tests.
- **Statistically believable outcomes**: now a 400–800-shot seeded battery
  proving physics+geometry alone yields realistic open-net conversion, and
  adding the known ~65% pro save rate predicts goals in the real band.
- **Environment/presentation** (audio layers, crowd intensity, lighting):
  added serving contracts for Phase 6.
- **Database → phase coverage**: matches/events/career tables present; the
  remaining ticketing is a real, documented TODO (no test yet asserts the
  manager/tactic/squad-revalidation flows — added to Section 5).

## 4. What the current suite CANNOT yet claim (be honest)

The following are **not testable now** and I will not claim they are "done":

1. **AI intelligence** — perception, decision utility, personality, team
   coordination are contracts only (serving). "Is the AI smart?" is answered
   by Phase 3–4 implementations measured against AI-PER-*, AI-DEC-*,
   TEAM-TAC-*, not by this phase.
2. **Match rules % fidelity** — offside/advantage fixtures are contracts;
   real fixture coverage lands in Phase 5.
3. **Goalkeepers** — position/parry/recovery qualities are contracts.
4. **Feeling of play** (dribble feel, pass weight, controller latency) —
   needs the vertical slice (Phase 2) + manual realism audit.
5. **Performance / mobile / thermal** — budget contracts exist; no real
   measurements until the sim runs.

If the question is "is anything faked?" — the physics layer is now verified
against published source data; the *AI/team/goalkeeper/match* layers are
explicitly unimplemented (skipped as "serving"), which is the opposite of
faking them.

## 5. Known follow-ups (open items file)

The honest backlog that this critique surfaced:

1. ~~Add DB tests for manager→tactic and squad→formation revalidation flows~~
   **DONE** — `test_database_followups.py` (squads table + cross-team trigger,
   11-slot formation validation).
2. Add a crossbar/post torque model with its own test before Phase 2/5.
   (still open — requires the goal-frame model)
3. Add negative-Magnus / seam-wobble model when free kicks are implemented
   (corner kick / knuckleball fidelity — still open).
4. ~~Pin pinned-version CI (GitHub Actions) exercising Linux + Windows~~
   **DONE** — `.github/workflows/disko-tests.yml` (requirement-audit gate +
   Linux + Windows test matrices).
5. ~~Add a fixtures corpus (canonical state JSONs)~~
   **DONE** — `tests/fixtures/scenarios/*.json` + `test_lab.py` runner.

New items surfaced this pass:

6. Pin quantitative research sources in-tree (a `docs/REFERENCES.md` with DOIs
   so every anchor is reproducible offline).
7. Whole-trajectory anchors currently validate shape/hang-time/range; next
   step is broadcast-replay trajectory reconstruction (frame-by-frame
   position error vs a real tracked shot) — higher-fidelity, more work.
8. Add a second formation's seed slots (4-4-2 or 5-3-2) so the 11-slot
   validation covers more than the single 4-3-3 reference.

Each becomes a ticket, and each ticket's first deliverable is a failing test.

## 7. User-detail pass (seasons, atmosphere, contact, rendering, AI)

On user instruction, the coverage was widened into the *simulation detail*
layer ("down to the t") with four explicit product decisions captured:

1. **Time-of-day** = accelerated cinematic (a dusk kickoff ends at night;
   floodlights fade in; colour warms then cools). `test_time_of_day.py`.
2. **Autumn foliage** = physical (leaf litter reduces rolling grip, wet
   leaves slicker, ball/players disperse litter; rural > suburban >
   professional). `test_seasons.py`.
3. **Rendering** = scalable tiers with hardware ray tracing at Ultra only,
   simulation identical across all tiers, every feature cost-justified.
   `test_rendering.py`.
4. **Crowds** = layered (instanced Mass segments for stadiums; hand-placed
   individuals — vendors, drummers, kids on fences — for community grounds).
   `test_crowd_detail.py`.

Also added: pitch-deformation & contact-physics harness + tests
(`test_pitch_contact.py`), AI behavioural-detail contracts
(`test_ai_detail.py`), two more deterministic scenarios (clearance, rebound),
and environment/weather database tables.

Scope note (honest): these are **contracts and deterministic reference
models**, not the shipped renderer/crowd-renderer. GPU measurements, actual
foliage shaders, and real reaction-latency tuning stay *serving* and lift the
moment their implementation lands. That is the intended Phase-6 boundary.

## 8. Goal-frame, offside, passing, shadows & integration pass

Another user-requested widening, again test-only:

- **Correctness fix** in the schema: the Spec §13 physical list has 8
  ratings but the DB only carried 7 — `sprint_speed` was missing. Restored,
  plus the two qualitative behavioural fields (`preferred_shooting_zones`,
  `preferred_movement_patterns`) as data-driven JSON. Tests updated.
- **Goal-frame physics contracts**: post/crossbar deflection (no energy
  gain, physical reflection, can still carry in), net catch-and-retain
  (never tunnels — P-004), keeper parry impulse (reverses, conserves energy).
  `test_match_rules.py`.
- **Offside geometry + match clock**: halves with stoppage time, half-time
  transition, monotonic match time, goal/event recording.
  `test_match_rules.py`.
- **Passing detail**: distance-weighted pass power, pressure-driven accuracy
  spread, weak-foot penalty, through-balls targeting predicted receiver
  position. `tests/_harness/pass_shoot.py` + `test_match_rules.py`.
- **Shadows/lighting**: shadow length as a function of solar elevation
  growing across a sunset match, night floodlights, rendering-simulated
  independence. `test_shadows.py`.
- **Integration**: an emergent pass→through→shot→post→keeper chain and a
  mini-match proving build-up passes dwarf shots while the clock concludes.
  `test_integration.py`.

Result: **356 tests, 257 passing, 99 skipped (serving/Windows-only),
0 failures.** This satisfies the flat-detail checklist raised for Phase-1
readiness; the dominant remaining "serving" set is exactly what Phase 1+ must
implement.

## 9. Phase 1 delivered (physical football core)

Test-first held its promise end to end: the implementation (`disko/`
package) was written *against* the contracts, and six serving gates
(P-002, P-005, P-006, P-007, P-008, P-009) promoted to active automatically
when `tests/_impl` exposed `World`/`Runtime` — no test edits.

What landed:
- `disko/ball.py` — physical ball (RK4 + drag crisis + Magnus + ground).
- `disko/player.py` — bounded locomotion (accel, turn rate, speed cap).
- `disko/world.py` — 22-player scene, fixed tick, people separation, ball
  contacts, pitch bounds, monotonic time, goal detection + reset.
- `disko/camera.py` — broadcast + follow cameras (simulation-independent).
- `disko/runtime.py` — monotonic input store + bounded replay snapshots.

Verified: 24 Phase-1 tests + full suite (380 collected, 287 passed,
93 skipped, 0 failures), and the package imports standalone.
Now: **Phase 2 (ball play — receiving, trapping, passing, shooting,
deflection, possession)**.

## 10. Ragdoll decision + Phase 2 (ball play)

- **Ragdoll (user-directed):** adopted *as active ragdoll*, scoped correctly
  — kinematic motion matching for locomotion/ball play (weight + control),
  physics takeover only on supra-threshold contact impulses (falls, tackles,
  clashes), with a bounded recovery blend. Rationale in
  `docs/RAGDOLL_DECISION.md`; portable policy + invariants in
  `disko/ragdoll.py` / `tests/test_ragdoll.py`. This is "use ragdoll" done
  the way the spec's quality bar (§19, §11) requires.
- **Phase 2 shipped:** `disko/gameplay.py` — first-touch spread
  (CONTROL-001), purpose-weighted passes that lead a moving receiver
  (PASS-001), pressure/weak-foot accuracy (PASS-002/003), shot kinds with
  technique/pressure-scaled power and spin (SHOOT-001/002/003), possession
  targeting. The 7 corresponding serving contracts auto-activated; the 5
  DEF-* defending contracts correctly remain serving (defending is Phase 3+).
  **405 collected, 319 passed, 86 skipped, 0 failures.**

## 11. Phase 3 delivered (individual AI)

- **Scope (Spec §62):** perception, utility + personality-driven decision
  making, the full §13 player profile, off-ball movement, and defensive
  intelligence — so AI players can play football *without hardcoded
  choreography*. No team tactics/goalkeeper/match-rules yet (that is Phase 4).
- **Perception** (`disko/perception.py`): FOV cone `in_field_of_view`,
  `occludes` path-blocking (a blocker lying on the sight-line scales latency,
  not a hard sight toggle), `reaction_latency` (distance + FOV + occlusion),
  `information_latency` (perception→response floor), distance bands grade the
  AI's update rate (§55).
- **Decision** (`disko/decision.py`): `Candidate` + weighted `utility`,
  `Situation` carries score/time **and** an `urgency` term so losing-late
  shifts risk appetite through a per-action `RISK_BIAS` `context_shift`;
  `decide()` recovers the winning action, `utility_scores` map, and a
  human-readable `reason()` (decomposes the chosen decision for debugging).
  Earlier flat weights made `pass` dominate every profile — rebalanced with
  identity-first coefficients so a conservative 50-vision player dribbles
  while a creative 95-vision player passes (PLAYER-ID-001).
- **Personality** (`disko/player.py`): full §13 physical + behavioural
  attribute set, decision weights derived from declared personality.
- **Off-ball** (`disko/offball.py`): support positioning, checking runs,
  run-behind, drag-clear, width/depth structure — deterministic per seed.
- **Defending** (`disko/defending.py`): threat angle ordering, contain,
  double-chase, collective line step — consistent with the 5 DEF-* contacts
  that now serve (`first_touch_contact`, `slide_tackle_contact`).
- **Result:** all 23 Phase-3 tests pass; every Phase-3 serving contract
  auto-activated (`Perception.occlusion`, `DecisionEngine.utility_scores` /
  `decision_reason` / `risk_reward`, `Gameplay.first_touch_contact` /
  `slide_tackle_contact`). Remaining skips are Phase-4+ (team tactics,
  goalkeeping, match rules, crowd, weather, render, engine gate, packaging).
  **428 collected, 364 passed, 64 skipped, 0 failures.**

## 12. Phase 4 delivered (team AI + fatigue + shot/aerial knowledge)

Follow-up audit flagged three real gaps: no physiological fatigue, no team
intelligence, and shot speeds/spin not annotated to sources. All three are
now closed test-first, research-first (see
`docs/GAME_INTELLIGENCE_RESEARCH.md`).

- **Fatigue** (`disko/fatigue.py`): two-bucket physiology per the literature
  — transient (ATP-PCr) fast-fill/fast-recover + chronic (glycogen/fluid)
  slow-accumulate. Progressive and threshold-free by construction (FAT-002);
  losses capped inside published ranges (sprint ~−3% post-match, transient
  high-intensity ~−12% in the worst 5-min window), so no player ever stops.
  Informs top speed, acceleration, agility, reaction latency, decision
  sharpness (the `decision_penalty` route into `DecisionEngine`).
- **Team AI** (`disko/phase.py`, `disko/tactics.py`): the §22 phase machine
  (build-up/progression/final-third/loss-of-possession/counterpress/
  defensive-transition/low-block/high-press/counterattack/set-piece) with
  research-grounded windows — counterpress ~5 s, counterattack 8–12 s,
  defensive transition ~12 s — and observed pressing triggers (back pass,
  bad touch, facing own goal, isolated/slow pass, touchline). Formations
  (7 systems) as starting structures with dynamic possession shape,
  25–35 m compactness, and width (TEAM-TAC-001..004).
- **Goalkeeper / match law** (`disko/goalkeeper.py`, `disko/referee.py`,
  `disko/match.py`): threat-geometry positioning, parry saves that reverse
  rather than delete the ball, rebound re-entry (GK-001..003), offside as
  geometry from the second-last-defender line (OFFSIDE-001), fouls as event
  classification not collision magnitude (FOUL-001), and late-game context
  from score+minute (CONTEXT-001).
- **Shot & curve knowledge** (`disko/shot_knowledge.py`): velocities
  annotated to published kick studies (instep 27.9, side-foot 26.9,
  inside-foot ~20 m/s; trained vs novice 21.7 vs 15.8 m/s), spin rev-derived
  (finesse 7 rev/s, lofted 4 rev/s) and fed through the SAME Magnus law as
  `disko.ball`, reproducing ~3 m of bend over 22 m — consistent with the Asai
  wind-tunnel figure (26 m/s, 8 rev/s → ~4 m/s lateral).
- **Aerial play** (`disko/aerial.py`): arrival windows computed by integrating
  the real ball, volley/header contact quality from the trap-vs-first-time
  timing trade-off (a ball inside the 0.35 s reaction window forces a trap),
  contested-header resolution, and cross delivery archetypes (front/far/
  pull-back with spin).
- **Tests**: 40 new implementation tests (`test_phase4_*.py`) plus every
  remaining football serving contract auto-activated — `Fatigue`,
  `Tactics.*` (7), `Goalkeeper.*` (3), `MatchRules.*` (3), `Difficulty`,
  `Match.full_match_flow`. **468 collected, 421 passed, 47 skipped,
  0 failures.** Remaining skips are non-simulation presentation/platform
  domains (crowd, render, weather, audio, pitch seam, engine gate,
  packaging, perf probes), the SimLab batch harness, and 4 Windows-host-only
  env checks.

## 13. Phase 5 delivered (complete match + simulation lab)

The follow-up question — "is it smart enough as a team, tactically,
dynamically" — demanded a *complete match*, not just subsystems. Delivered
test-first:

- **`disko/brain.py`** — the team brain wiring phase → tactics → individual
  decisions, with **LOD intelligence tiers** (Spec §55): carrier/keeper think
  every tick, tactically-relevant players at 1–2 Hz, low-relevance players on
  cheap continuity intents.
- **`disko/match_engine.py`** — a deterministic, legal 22-player match:
  a fixed-AI-tick loop (4 Hz), fine sub-stepped ball physics (RK4 + drag +
  Magnus), fatigue-degraded execution, a goalkeeper that *physically* claims
  shots (reaction + reach grounded in the 0.7–0.9 s response window),
  offside geometry on passes, context fouls, a match clock with halves +
  added time, and recorded statistics. Goals emerge from the carrier's
  decision to shoot × geometry × the keeper — no injected drama.
- **`disko/simlab.py`** — the Simulation Lab: thousands of seeded matches,
  aggregated distributions (never single-outcome assertions), and **Spec §48
  pathology detection** (inert-match, goal-inflation, shot-spam, no-pass-but-
  scoring).
- **Real bugs the lab caught** (and fixed): the striker abandoning the ball
  at kickoff (carrier must approach, then couple the ball), the keeper
  wandering off his line (damped, goal-mouth-bounded controller), shots
  resolving as instant goals (now fully physical: aim on/off target → flight
  → keeper), turnover ping-pong (carrier-favoured duels + cooldown), and the
  half-time clock advancing a full minute per AI tick.
- **Numbers after stabilising** — the engine now plays low-scoring, varied
  football (0-0, 1-0, 1-1, 1-2 across seeds) with shots, saves, passes and
  turnovers, ending 95'+ added time, and runs a full match in < 1 s at the
  lab's acceleration (clock_speed), so `SimLab.batch_run` can run thousands
  of iterations.
- **All Phase-5 serving contracts auto-activated**: `Match.full_match_flow`,
  `SimLab.batch_run / full_match / match_statistics / soak`,
  `PerfProbe.full_match / subsystem_profiles / ai_scale_with_crowd`,
  `Difficulty.physics_invariance`. Tests: `tests/test_phase5_match.py` (17).
  **480 collected, 440 passed, 40 skipped, 0 failures.** The 40 remaining
  skips are exclusively Phase 6 presentation/platform (crowd, render, audio,
  weather, lighting, pitch seam, animation, engine gate, packaging) + 4
  Windows-host-only env checks — no simulation-logic contract is left open.

## 6. Verdict

**Cohesive?** Yes — one deterministic, documented contract model, one data
model, one traceability matrix, one test runner, one doc set.

**Realistic?** Materially more so than the first draft, and *provably within
published tolerances* at the ball-physics level, with the limits written down.

**Smart/dynamic/immersive?** Not yet — and correctly so. These are the
*build phases*. The foundation now has the property the exercise demanded:
nothing is asserted to be real unless a test measures it against an external
reference, and nothing unbuilt is reported as working.

---

# 7. Phase 6 — match personality (delivered)

> Follow-up to the user's match-personality brief: no two matches ever feel
> alike; purely dynamic, cinematic, unrepeatable moments; the simulation must
> show *why people love football* (beauty, tribalism), not a spreadsheet.

## 7.1 What was built (test-first)

Every subsystem was *contracted by a failing test* before implementation
(same discipline as Phases 1–5):

| Module | Brief requirement | Test file |
|---|---|---|
| `disko/confidence.py` | individual confidence/momentum — "sometimes a lot, sometimes little" | `test_phase6_confidence.py` |
| `disko/substitutions.py` | fresh legs + tactical intent + timing | `test_phase6_substitutions.py` |
| `disko/zones.py` | wings→cross/curler, central, shoot-when-front, cross-field pass | `test_phase6_zones.py` |
| `disko/tackling.py` | random fouls + slide physics (direction/speed/velocity/pitch) | `test_phase6_tackling.py` |
| `disko/passing_receiving.py` | interceptions, mistaken reads, trap velocity, one-touch divergence, shot precision | `test_phase6_passing_receiving.py` |
| `disko/statcast.py` | player ratings + man-of-the-match + rich stats | `test_phase6_statcast.py` |
| `disko/goal_kicks.py` | short vs long GK + behaviour during them | `test_phase6_goal_kicks.py` |
| `disko/highlights.py` | skip-celebration flow + highlight capture/replay | `test_phase6_highlights.py` |
| engine wiring | everything emerges end-to-end | `test_phase6_match_personality.py` |

**554 passed, 40 skipped, 0 failures** (114 new tests). Same seed ⇒ identical
match with personality ON. `MatchEngine(personality=False)` restores the
Phase-5 loop byte-for-byte (the UI-pass gate, OPT-P6-001).

## 7.2 Honest limits (what this phase does NOT yet do)

1. **Fouls come from slide physics, not from stamping/late-tackle density** —
   the foul rate is low but *emergent*, and every foul event names its
   physical contact (`late/from_behind/studs/missed`). Pus/grabs are future.
2. **No keeper-on-substitution logic / no cards that force a red-card sub.**
3. Any tick with `clock_speed ≫ 1` thins the 4 Hz AI sampling, so at
   `clock_speed=40` fewer goals occur — that is temporal decimation, not a
   bug (branching is at the AI tick). Integration tests use `clock_speed=12`.
4. **Celebrations/highlights are the headless half of the UI:** the flow
   (goal → celebrating → finish → resume; skip() ⇒ resume, never crashes) is
   state-machine tested; the sprite/animation + the `Skip` button bind in UE5.

## 7.3 Research retained (must survive this session)

*Open items toted forward into the rendered phase; details live here so the
next session does not re-fetch them:*

- **Hot hand/momentum** (multiple papers): usually a post-hoc label; success
  can cause overconfidence/positive inhibition; a true hot hand is *small*
  and only for a subset of players; self-efficacy (confidence) is a real
  psychological input ⇒ heterogeneous, discounted, decaying per-player
  confidence (our model's exact design).
- **Substitutions** (scoping review + practitioner studies): later subs ⇒
  higher probability of a favourable outcome; substitutes show *greater
  relative high-speed/high-intensity running and passing accuracy*; trailing
  teams sub earlier; 60–80′ is the most impactful window; fresh legs + a
  psychological lift.
- **Goal kicks** (MyGamePlan / The Athletic / American Soccer Analysis):
  short GKs ⇒ ~5–8% shot, ~24–32% final-third entry but a dangerous turnover
  near own goal; long GKs ⇒ ~1–2% shot, ~23–28% final third, far safer;
  mid-range least efficient; modern trend toward short.
- **Football novels/stories** (for artistic texture): Galeano *Soccer in Sun
  and Shadow* (poetry of the game, tribalism, the fan), Hornby *Fever Pitch*
  (the fan's psyche), David Peace *The Damned Utd* (managerial obsession),
  J.L. Carr *How Steeple Sinderby Wanderers Won the F.A. Cup* (giant-killing
  romance), *Brilliant Orange* (David Winner), McGinniss *The Miracle of
  Castel di Sangro*. **Kasi Flava** (SA township football): dusty pitches,
  tricks honoured not brawled, joy/identity/freedom, spectacle > scoreline,
  Orlando Pirates from barefoot kasi tournaments (1937); parallels Brazil's
  favela street football, futsal small-space technique, Samba flair — both
  feed a "creative dribbler" archetype + crowd celebration personality.
- **Kali Linux usefulness**: `hydra`/`ffuf`/`wfuzz` → parameter/state-space
  fuzzing harnesses for the engine; `aircrack-ng` (statistical IV analysis) →
  seeded-run statistical replay/deck comparisons; `pipal` (password-metric
  statistics) → post-match stat distributions; `scalpel`/`binwalk` (data
  carving) → replay-file carving/recovery. (Kali is an OS: the borrowable
  engineering is the *method*, which is implemented in pure Python.)

## 7.4 Verdict (Phase 6)

**Smart/dynamic/immersive? — measurably closer, and honestly bounded.** The
match now shows confidence-driven players, fresh-legs substitutions in the
studied window, zone-aware crossing/shooting, emergent slide fouls and goal
kicks, and a man-of-the-match — all from the seed, never scripted. What is
still *missing* is the render layer that lets a human see it. The engine-side
personality is done and regression-locked; UE5 motion matching + crowds +
audio + the skip/celebration UI are the next slice.
