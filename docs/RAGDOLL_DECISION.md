# ANIMATION / CHARACTER-PHYSICS DECISION — active ragdoll (user-directed)

> User instruction: *"if you don't have a better alternative to ragdoll
> physics for player movement and lashing and stuff, use it unless your plan
> is already better."*

**Decision: the plan is better where it matters, and ragdoll — used
correctly — is central to it too.** The two are not in opposition.

## 1. The three-body-fidelity problem

Characters in a football match need three different physical regimes, and a
single technique covers exactly one of them:

| Regime | Requirement | Right technique |
|---|---|---|
| Normal locomotion, dribbling, turning | weight, inertia, momentum, technique, *control* | **Motion Matching + procedural IK + foot-planting** (kinematic, pose-driven) |
| Feints, lashing/burst change of direction | snap-but-controlled torque about legs/hips | **Kinematic overlay + physical lower body** (UE5 Physical Animation on legs only) |
| Tackles, clashes, falls, hits, recovery | a body that realistically *loses* control under a real impulse | **Active ragdoll** (physics-simulated skeleton with motors toward a pose) |

A blanket ragdoll for *all* movement fails the spec's own quality bar: pure
ragdolls cannot reliably produce acceleration curves, stride, first-touch
technique or foot-planting — the "drunk puppet" problem — and are unplayable
at 120 Hz deterministic control.

## 2. The policy (what gets built)

1. **Locomotion/ball-play** — kinematic: motion matching + IK and foot
   planting, velocity/acceleration constrained exactly as Phase 1 encodes
   (PLAYER-LOC-*, no over-acceleration).
2. **Contact/pass impulse exceeds a configured threshold** (a real tackle or
   clash impulse) — the affected limbs go **active ragdoll** (physics +
   motors), so impact and fall are *simulated, not canned*.
3. **Recovery** — motors blend the ragdoll back into the locomotion pose over
   a recovery window (shorter for agile/balanced players).
4. **Invariants always hold**: no energy gain beyond the incoming impulse,
   no ground interpenetration, no return to kinematic control mid-air
   without a valid recovery state.

This is *your instruction plus the spec's standards*: falling, lashing and
clashes are simulated; running/dribbling stays controllable.

## 3. Enforcement

- `disko/ragdoll.py` — the deterministic decision/policy model + phase-2
  energy/ground invariants (portable Python).
- `tests/test_ragdoll.py` — trigger threshold, physics-fall on trigger,
  energy bound, ground clamp, recovery blend.
- **Phase 6** wires the same policy into UE5 Physical Animation (Control Rig
  + Physical Animation Component); those tests upgrade to engine tests via
  `UnrealEditor-Cmd` (E-003, E-005).

## 4. Sources
- Spec §19 (animation must reflect simulation state, feet meet ball, no
  skating), §11 (player physics/balance/inertia), Unreal Engine Physical
  Animation docs (active-ragdoll with motors), industry practice in modern
  sports games (FIFA/eFootball use blended active ragdolls for impacts).
