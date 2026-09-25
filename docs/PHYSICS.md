# DISKO — BALL / PLAYER / ENVIRONMENT PHYSICS CONTRACT & PROVENANCE

> The ball is the centre of the simulation. Everything in this document is
> enforced by executable tests (`tests/test_physics_validation.py`,
> `tests/test_ball.py`, `tests/test_playability.py`, `tests/test_weather.py`).
> Every parameter is either traced to a published source or flagged as an
> engineering estimate with a named owner test.

## 1. Ball construction (Size 5, Laws of the Game)

| Parameter | Value | Source |
|---|---|---|
| mass | 0.43 kg | IFAB Law 2 (410–450 g at match start) |
| radius | 0.11 m | IFAB Law 2 (circumference 68–70 cm) |
| cross-section | 0.038 m² | π R²; consistent with published A ≃ 0.033–0.038 m² |

## 2. Aerodynamics

Forces (per unit of state) are:

```
F_drag = -0.5 ρ v² A Cd(v) · v̂                      (opposes motion)
F_mag  =  0.5 ρ v² A C_MAGNUS · Sp · (ω̂ × v̂)       (side force)
F_net  = F_drag + F_mag + (0, 0, -m g)
```

with spin parameter `Sp = |ω| R / v`.

### Drag crisis Cd(v)
| Speed | Cd | Source |
|---|---|---|
| < 14 m/s | 0.45 | wind-tunnel Cd ≈ 0.45–0.5 below Re ≈ 2×10⁵ (Asai et al. 2007) |
| > 20 m/s | 0.20 | Cd = 0.2 reproduced a real 21.9 m shot range (Goff & Carré) |
| 14–20 m/s | linear blend | smoothed transition across the drag crisis |

### Magnus coefficient (C_MAGNUS)
Anchored so that **at 26 m/s, 8 rev/s the lateral acceleration ≈ 7–8 m/s²**
(≈ 4 m/s lateral deflection over the flight), matching Asai et al. (2007)
"Fundamental aerodynamics of the soccer ball".

- The side force is **exactly zero** when velocity or spin is zero, so a
  spinning stationary ball cannot self-accelerate (energy conservation,
  BALL-PHY-006 / P-001).
- `CS_MAX = 0.4` saturates the spin parameter so pathological spin rates do
  not produce non-physical lift.

## 3. Ground interaction

Surface presets (rolling deceleration = effective rolling counter-force in
m/s² while in ground contact; restitution = normal bounce factor):

| Surface | rolling decel (m/s²) | restitution | roughness | Behaviour anchor |
|---|---|---|---|---|
| dry_professional | 3.92 | 0.62 | 0.02 | 14 m/s pass rolls ~16 m |
| worn_grass | 4.90 | 0.56 | 0.28 | 14 m/s pass rolls ~14 m |
| wet_pitch | 2.74 | 0.66 | 0.05 | 14 m/s pass rolls ~21 m |
| rough_rural | 5.88 | 0.45 | 0.45 | 14 m/s pass rolls ~12 m |

Anchors:

- Driven ground passes roll **10–40 m** on grass (real matches ~15–30 m).
- Wet pitches roll further than dry (WEATHER-001).
- 2 m drop rebounds to ≈ e²·h₀ on each surface (IAW grass rebound 1.2–1.4 m
  ⇒ e ≈ 0.55–0.7).
- Bounces become inelastic below |vz| = 0.4 m/s (no perpetual micro-bounce).

## 4. Playability statistics (why it's "real football", not just physics)

The statistical acceptance test (`test_playability.py`) runs thousands of
seeded shots from real shooting positions (≈22.5 m out, open play pace and
loft) with **no goalkeeper** and **no scripted saves**:

- Physics + geometry alone yield an open-net conversion in the real amateur
  band.
- Laying the documented professional save rate (~60–70%) on top predicts
  goals in the published ~10–35% match window.

This is the anti-"FIFA fake" proof: goal likelihood emerges from physics and
geometry, not from a hidden success probability (Spec §39, §65).

## 5. Weather (Spec §24/§39–§42)

- **Wetness** is a continuous state (0–1) mapped onto surface presets; rain
  ⇒ wet pitch ⇒ different ball roll/bounce (physics link, WEATHER-001).
- **Wind** is a deterministic vector field seeded per match; it enters the
  ball's drag term via *relative* wind (`v_ball - v_wind`), the same form
  used in trajectory-broadcast research (Kelley et al.). Tailwind reduces
  drag; headwind increases it. Same seed ⇒ identical wind history (SIM-001).
- Crowd/audio/vendor/lighting reactions to weather are presentation side and
  remain *serving* until Phase 6.

## 6. Player locomotion

`tests/test_player.py` + `tests/_harness/player_physics.py` encode:

- acceleration bound `v ≤ a·t` from rest (PLAYER-LOC-001);
- braking distance `v²/(2a)` (PLAYER-LOC-002);
- speed/agility/balance-dependent turn rate that tightens at speed
  (PLAYER-LOC-003);
- distinct profiles ⇒ distinct movement (PLAYER-LOC-004);
- hard speed ceiling regardless of requested input (PLAYER-LOC-005).

Locomotion constants are engineering estimates (validated by the
PLAYER-LOC-* bounds, not by wind-tunnel data); they are flagged as such and
owned by these tests until the player-physics phase calibrates them against
measured athlete kinematics.

## 7. What is explicitly NOT done yet (honesty ledger)

| Area | Status |
|---|---|
| Magnus negative-force regime near the drag crisis | not modelled (research shows it exists); tracked, will matter for knuckle/free-kick fidelity |
| Ball-panel/seam orientation wobble (knuckleball) | not modelled (requires per-orientation Cd/Cl tables; Phase 2+) |
| Spin decay magnitude vs Magnus coupling | single decay constant; refinement in Phase 2 |
| Crossbar/post collision response | represented only as goal classification (is_in_goal), not torque/rebound |
| Player-ball soft-contact (foot meets ball) | not modelled yet — owned by ANIM-* / gameplay phases |
| Air temperature/pressure effect on ρ | not modelled (minor; constant ρ = 1.225) |

Each gap above maps to a future phase and exists *deliberately* under the
test-first policy: the acceptance test must land before the implementation.
