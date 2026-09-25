# ENGINE DECISION — Disko

> **Status:** Evaluation gate ahead of implementation (Spec §4).
> The decision below must be confirmed by the Phase-0 technical spike before
> any football code is written. Disko is **test-first**: the requirements in
> this repository are encoded as executable tests, and the engine is selected
> to make *those tests pass* (E-001 … E-007, PERF-001 … PERF-004).

---

## 1. Context

| Item | Value |
|---|---|
| Product | Disko — simulation-first 3D football simulator |
| Primary target | Windows 10/11 x64 desktop (native packaged build) |
| Recorded target machine | DOJO — Windows 11 Pro, Build 26200, x64, 8 GB RAM, Acer Aspire A315-57G, VMware + Hyper-V enabled |
| Repo state | Test-first foundation stage (no game code yet) |
| Spec sections | §4 engine selection gate, §62 Phase 0, §73 budgets |

The default candidate named in the specification is **Unreal Engine 5.x**
(latest stable at development start), with Unity and Godot required as
comparison baselines.

---

## 2. Candidate comparison (to be completed by the spike with measured data)

| Capability | UE 5.x | Unity | Godot |
|---|---|---|---|
| 22-player 3D simulation (E-001) | Chaos physics; MassEntity for data-oriented scale | DOTS/ECS, Physics | GDScript/C#; Physics servers |
| Rigid-body control (E-002) | Chaos rigid body, sub-stepping, custom forces | PhysX/Built-in | Godot Physics / Jolt |
| Character locomotion + Motion Matching (E-003) | Strongest: Motion Matching, Control Rig, IK | Animation Rigging, fewer motion-matching 1st-party tools | Manual animation blend trees |
| AI scaling / LOD (E-004) | MassEntity, Timers, Gameplay Tasks | DOTS, Burst Jobs | Node budget management |
| Automated testing (E-005) | Automation Framework, Functional Tests, Gauntlet | Test Framework, Test Runner | GUT / headless |
| Packaged Windows build (E-006) | Full pipeline, AutomationTool | Strong | Export templates |
| Simulation lab headless (E-007) | Dedicated-server/NULL-RHI commandlets | Headless builds | Headless server |
| Footprint / 8 GB RAM dev machine | Large (editor-heavy) | Medium | Small |
| Windows-native toolchain | Native C++/BP | C# | C++/C#/GDScript |

**Measured results** (fill in during spike — frame times, AI tick cost with 22
agents + ball, packaged-build launch on DOJO, headless scenario throughput):

```text
Candidate: __________
E-001  22-player headless: ___ ms/tick
E-002  ball control fidelity: PASS/FAIL notes
E-003  locomotion/IK demo: PASS/FAIL notes
E-004  AI LOD tiers: PASS/FAIL notes
E-005  automation run: PASS/FAIL notes
E-006  packaged build launch on DOJO: PASS/FAIL
E-007  scenario loop 10,000 iters: ___ iters/sec
Build size / memory: ___
```

---

## 3. Recommendation

The **default recommendation is Unreal Engine 5.x**, on the basis of:

1. **Chaos physics** provides controllable rigid-body, sub-stepping,
   custom-force access (E-002) — required for a *physical* football, not a
   scripted one (BALL-PHY-*).
2. **MassEntity** addresses the Spec's explicit requirement for data-oriented
   scaling of 22+ independently deciding players and crowds (§54, §55) without
   heavyweight per-frame actor logic.
3. **Motion Matching + Control Rig + IK** give the strongest path to the
   Spec's animation acceptance tests (ANIM-001 … ANIM-003) with procedural
   foot-planting (feet meet the ball convincingly).
4. **Automation Framework + Functional Tests + Gauntlet** are first-party
   infrastructure for the Spec's required test pyramid (§68–§71), including
   packaged-build tests run *outside* the editor (E-005, E-006, §71).
5. **Replay system** supports time navigation and speed change (§45).

**Risk to revisit in spike:** 8 GB RAM on DOJO is tight for UE5 editor
sessions. Mitigation: keep the *simulation* deterministic and editor
independent (headless NULL-RHI), use the game only for presentation, and
document low-end fallbacks. If the spike shows the editor workflow is not
viable on the target machine, the fallback order is:

1. UE 5.x with headless-heavy workflow, or
2. Godot 4 (Jolt physics) as lightweight alternative.

---

## 4. Decision parameters the tests enforce

| Requirement | Enforced by |
|---|---|
| E-001 … E-007 engine capabilities | `tests/test_engine_gate.py` (docs pseudo-tests until the spike writes the real tooling hooks), `tests/test_performance.py` |
| Engine tooling presence | `tests/test_environment.py::test_unreal_engine_environment_present` (Windows-only) |
| No game code before decision | `tests/test_environment.py::TestRepositoryStructure::test_no_game_source_yet` |

## 5. Rejected alternatives

- *Unity* — rejected pending spike if Motion Matching and data-oriented AI
  LOD cannot meet ANIM-* / PERF-* without significant third-party assembly.
- *Godot* — viable lightweight fallback; rejected as *default* because
  first-party motion matching / automation maturity is lower.
- *Custom engine* — rejected: rebuilds physics/animation/testing that UE5
  provides, violating the "don't rebuild working systems" constraint.

*(Section 5 is updated with spike measurements before the build phase begins.)*
