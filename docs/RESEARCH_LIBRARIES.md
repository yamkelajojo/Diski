# DISKO — Research: open-source libraries & prior art (Phase 7)

> Why research third-party libraries, prior games, and Chinese/Japanese
> open-source work *before* building? The Spec §83 says: "Do not rebuild an
> existing strong solution merely for the sake of writing it yourself."
> This file is the honest record of what exists, what we borrowed, and what
> we deliberately did NOT import into the sim-core.

---

## 1. What we use (and why)

| Library / project | Origin | What ML it solves | Our use |
|---|---|---|---|
| **socceraction** (SPADL / VAEP / xT) | KU Leuven (Tom Decroos et al.) | Standardising event streams to SPADL and valuing on-ball actions (VAEP, Expected Threat) | **Cross-validation oracle** for `disko/analytics.py`. Our dependency-free port speaks the same SPADL action taxonomy and xG/xT scales; `tests/test_phase7_cross_validation.py` proves it against the real library. |
| **kloppy** | community (PySport) | Normalising tracking/event data across Opta/StatsBomb/Wyscout coordinate systems | Methodological template for `standardise_events()` (one canonical normal form). |
| **statsbombpy / soccerdata / databallpy / mplsoccer** | community | Fetching/viz of open event data | Analytics/reporting layer (future), **not** the deterministic sim-core. |
| **RoboCup 2D (RCSS) + HELIOS-base** | Japanese RoboCup community (Akiyama & Nakashima) | Action-semantic behaviours, expected-possession-value (EPV) reward shaping, interception/positioning patterns | Pattern reference for our action semantics, interception reads, pressure/positioning (already mirrored in Phase 3–6). |
| **Tianshou** (天授) | Tsinghua University | Pure-PyTorch RL platform | Future: training emergent team/player policies against the SimLab (offline, not in the shipped exe). |
| **PaddlePaddle + PaddleVideo** | Baidu (Beijing) | Industrial DL platform, sports-video understanding | Future: broadcast-style highlights / auto-camera via video models. |
| **MuJoCo** | DeepMind | High-fidelity physics | Renderer-layer reference for the UE5 active-ragdoll/contact swap (Phase 6b). |

---

## 2. The Chinese / Japanese angle (what the user asked)

* **China – automation & robotics:**
  * **Tsinghua + Booster Robotics**: a vision-driven humanoid soccer
    controller trained in MuJoCo with deep RL (AMP + encoder–decoder),
    deployed zero-shot to grass/slabstone/soil/asphalt — won RoboCup 2025/2026
    humanoid leagues. *What we borrow: sim-to-real discipline — the control
    policy is trained against a deterministic sim first, exactly our
    "SimLab-first" principle.*
  * **Tianshou (Tsinghua)** and **PaddlePaddle (Baidu)**: production RL/DL
    tooling; PaddleVideo does sports-video understanding.
* **Japan – gaming & football-sim culture:**
  * **HELIOS-base / agent2d** (multi-time RoboCup 2D champion stack): the
    reference for *action-semantic* AI — players choose "intercept / pass /
    dribble / clear" intents with computed arguments, not raw motor torques.
    We already mirror this in `decision.py`/`match_engine.py`.
  * **R2D-RL**: connects RCSS2D + HELIOS to a Python MARL interface with
    EPV-based reward shaping and scenario restoration — the template for our
    eventual RL-over-SimLab layer.

> Honest note: none of these are drop-in for Disko. They are *methodology* and
> *validation*. Disko's sim-core stays pure-Python, deterministic and
> dependency-light; the heavy frameworks belong in the offline training and
> renderer/analytics layers.

---

## 3. The "sophisticated library" decision (sports-science / geo / neuro / bio)

| Domain | Representative tool | Fit for Disko? | Verdict |
|---|---|---|---|
| **Sports analytics** | socceraction, kloppy, statsbombpy, mplsoccer, soccer_xg | High | ✅ Methodology ported + cross-validated (gated, optional extras) |
| **Biomechanics / physics** | MuJoCo, Opensim (musculo-skeletal) | Medium | Renderer-layer physical-anim reference (Phase 6b), not sim-core |
| **Geography / terrain** | rasterio, geopandas, noise | Low | Only for the stadium/village foliage *rendering* (terrain mesh); the sim-surface already models roughness/rolling analytically |
| **Neuroscience** | — (reaction-time lit: NeuroTracker etc.) | N/A | Already applied: reaction latency 0.7–0.9 s, decision-speed stretch, `body.reaction_seconds()` |
| **Biology / physiology** | — (fatigue lit: glycogen/PCr) | N/A | Already applied: two-bucket `FatigueModel` (transient ATP-PCr + chronic glycogen) |

**The rule we follow:** the deterministic sim-core imports *nothing* heavier
than the stdlib. Any sophisticated library is either
1. a **cross-validation oracle** behind an `importorskip` gate
   (`tests/test_phase7_cross_validation.py`), or
2. an **offline/rendering** concern documented here.

This is not purity for its own sake: the Windows DOJO build must be shippable,
deterministic and testable anywhere, and a transient `pandera`/`multimethod`
break (which we hit live while validating socceraction) must never be able to
break the match simulation.

---

## 4. Live evidence of why the gate exists

`socceraction==1.5.3` failed to import on Python 3.11 until
`multimethod<2` was pinned (a `pandera`↔`multimethod` `overload` conflict).
That happened *inside this session* — had the sim-core depended on it, the
whole engine would have failed to boot. The fix is recorded in
`requirements-dev.txt` under *optional extras*, and the sim-core is untouched
by it.

---

## 5. What each new module borrows (and that it is test-first)

| Module | Borrowed idea | Tests |
|---|---|---|
| `disko/analytics.py` | SPADL normal form + xG/xT/VAEP (socceraction) | `test_phase7_analytics.py`, `test_phase7_cross_validation.py` |
| `disko/body.py` | biomechanics: height/jump/reach/COM asymmetry | `test_phase7_body.py` |
| `disko/footedness.py` | foot-choice under time pressure (pass/shoot lit) | `test_phase7_footedness.py` |
| `disko/traits.py` | archetype/trait derivation (football-manager role modelling) | `test_phase7_traits.py` |
| `disko/coordination.py` | formation reform / counter adjustments (tactical-periodisation) | `test_phase7_coordination.py` |
| `disko/replays.py` | broadcast/auto-camera shot grammar + speed ramping | `test_phase7_replays.py` |
