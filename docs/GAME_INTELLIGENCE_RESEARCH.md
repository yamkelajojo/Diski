# Game-Intelligence & Shot-Knowledge Research Notes

Sourced numbers behind Phase 4 (fatigue, team AI/transitions, shot knowledge,
aerial play). Every constant in `disko/` that carries physical or tactical
meaning is anchored here, so no later phase can quietly retune a magic number.

## 1. Fatigue biology (Spec §28)

- **Second-half decline is consistent**: "a decline in work rate in the second
  half was consistently found irrespective of the level of competition and the
  physical fitness of participants" [1].
- **Transient fatigue is not lactate**: "the accumulation of lactate does not
  cause fatigue"; the rapid depletion / slow replenishment of **ATP-PCr**
  drives the ability to sustain repeated high-intensity bouts [1].
  → model bucket 1 ("acute") = anaerobic/PCr pool, fills fast, recovers in
  seconds-to-minutes at rest.
- **Late-game decline**: "the capacity to perform intense efforts is markedly
  reduced towards the end of the game … reduction in high-intensity running in
  the final 15 minutes in a large number (40%) of players" [1].
  → bucket 2 ("chronic") = glycogen + fluid loss + thermoregulation, slow
  in-match recovery.
- **Magnitudes** (post-match): sprint ≈ **−3%** (p<0.001), vertical jump
  ≈ **−4.4 ± 0.8%** [2]. High-intensity distance ~20% lower in the final 15
  min than the first 15 min; second-half distance ~18% lower in some studies
  [2]. High-intensity running in the 5 min after the most intense period
  drops ~12% [1].
  → our ceilings: acute speed loss ≤ 12%, chronic ≤ 8%, technical ≤ 22%,
  reaction-time stretch up to +30% (stays inside the 0.7–0.9 s keeper response
  band).

[1] Mohr et al. / "Metabolic Limitations of Performance and Fatigue in
    Football", PMC3426724.
[2] "Fatigue and Recovery in Soccer: Evidence and Challenges", Open Sports
    Sciences Journal, 10:52 (2017).

## 2. Shot velocity by technique (Spec §25)

| Technique | Published ball speed | Source |
|---|---|---|
| Instep kick (male) | 27.9 ± 1.3 m/s | 2016 kinetic study, male players [3] |
| Side-foot kick (male) | 26.9 ± 1.3 m/s | same study [3] |
| Inside-foot (university) | ~72 km/h mean (≈20 m/s), max 115.6 km/h | academia study [4] |
| Instep (trained) | 21.7 ± 2.3 m/s | futsal instep, trained athletes [5] |
| Instep (novice) | 15.8 ± 1.9 m/s | " (skill gap) [5] |
| Instep (youth) | 20.9 m/s | youth kinematic analysis [3-adj] |

→ `ShotKnowledge.VELOCITY`: driven 27.9, volley 26.0 (first-time upper
  instep), finesse 21.0 (in-game, less driven than laboratory max), header
  18.0, lofted 17.0 (decelerating parabola). Technique scales 0.72–1.0 of
  archetype; pressure 0.6–1.0 factor.

[3] "Kinetic Analysis of Instep and Side-foot Kick in Female and Male Soccer
    Players" (2016).
[4] "An Investigation of Ball Velocity between the Instep and Inside of the
    Foot Kicks of University Soccer Players".
[5] "Two-dimensional kinematic analysis of futsal instep shot performance in
    trained and novice players", PMC13507201.

## 3. Spin & curve (Spec §25, BALL-PHY-004)

- **Magnus is physical**: lateral acceleration from `ω × v`; below ~2 rev/s
  spin is erratic — a "driven" shot with ~0 rev/s flies straight [6].
- **Asai et al. wind tunnel**: a ball at **26 m/s, 8 rev/s** deflects at about
  **4 m/s laterally** (~2–3 m of total bend over a full shot) [6].
  → `ShotKnowledge.REV`: finesse curl 7 rev/s (≈44 rad/s), lofted backspin
  4 rev/s (≈25 rad/s). `lateral_deviation_estimate` reuses the SAME Magnus law
  as `disko.ball` (`F = 0.5ρv²AC_m·sp`), and reproduces ~3 m over 22 m — the
  correct OoM, cross-checked against the wind-tunnel figure.
- Loft shots carry **backspin** (dip/lift); finesse carries **side-spin**.

[6] Asai et al. 2007 wind-tunnel; Flowthermolab Magnus notes.

## 4. Transitions & pressing (Spec §19, §22)

- **Counterpress window ~5 s**: Guardiola's "five seconds to retrieve the
  ball" rule; data-driven counterpress study scores a regain within **5 s** as
  successful, and shots/goals within 20 s after the turnover credit the
  counterpress [7][8].
- **Counterattack window 8–12 s** (defence reorganises); the first **5 s** are
  the decisive slice — regain → forward pass → runners → early strike [9].
- **Pressing triggers** (coordinated, not random chasing): back pass, heavy/
  bad touch, receiver facing own goal, isolated receiver, slow pass, ball
  forced to the touchline, weak foot [10].
- **Counterpress needs numbers**: when the team out of possession has
  numerical superiority within a **10 m** radius of the ball at the turnover,
  it regains within 5 s in 36.2% of cases vs 30.2% otherwise — the "10 m,
  2 s" spatial scale used in `TransitionOracle.position_advantage` [7].
- **Rest defence**: the deepest 1–2 outfielders + keeper hold position in
  possession to kill the counter; a defensive-transition decision window of
  ~**12 s** (Bauer & Anzer 2021) is standard [11].
- **Compactness geometry**: elite blocks compress to ~**25–35 m** vertical
  (front line to back line) and ~**30–35 m** horizontal (strong side) [12].

[7] "Data-driven detection of counterpressing in professional football",
    Data Mining and Knowledge Discovery (Springer, 2021).
[8] Soccer Coach Weekly — the 5–6 s counterpress rule (Guardiola/Barcelona).
[9] Legion Report / xG football club — 8–12 s counterattack window.
[10] Welling United Fanzine / Sportsessionplanner / allaboutfootball — press
     triggers.
[11] "The Success Factors of Rest Defense in Soccer", PMC10690503.
[12] Kharasportsdaily / The Football Analyst — compactness axes.

## 5. Aerial timing (Spec §23, §24)

- Penalty-ball flight at 11 m: ~**440 ms @ 25 m/s**, ~**365 ms @ 30 m/s**,
  ~**315 ms @ 35 m/s** (no-drag table); annotated datasets show typical flight
  **500–600 ms**; keeper full response ~**0.7–0.9 s** [13].
  → `disko.aerial`: reaction latency ~0.35 s; a first-time strike needs the
  arrival window minus latency to be > ~0.22 s, else the player traps.
- A "controlled first touch" distance is ~1 m of ball travel: the prediction
  horizon for a trap/volley decision is the ball's descent through ~2.5 m
  reach height.

[13] NeuroTracker penalty-flight table; arXiv 2505.24629 "Stop Guessing";
     Daily Mail / Rutgers goalkeeper-dive coverage.

## File map

- `disko/fatigue.py` — two-bucket physiology (§28).
- `disko/phase.py` — §22 phase machine + transition windows (§19 §4).
- `disko/tactics.py` — formation/dynamic shape/compactness/width (§20).
- `disko/goalkeeper.py` — threat-geometry GK (§27).
- `disko/referee.py` — offside + context fouls (§32).
- `disko/match.py` — match clock + late-game context (§30 §32).
- `disko/shot_knowledge.py` — sourced speeds + rev-derived spin (§25).
- `disko/aerial.py` — arrival windows, volley/header timing, duels, crosses.
