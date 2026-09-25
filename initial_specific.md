# DISKO

## TRUE FOOTBALL SIMULATION — WINDOWS DESKTOP

### Product Requirements Document + Test-Driven Engineering Specification

---

# 0. PRODUCT DEFINITION

## 0.1 Product name

**Disko**

## 0.2 Product type

A **Windows-native, simulation-first 3D football/soccer simulator**.

Disko is not intended to be a simplified arcade football game, a visual technology demonstration, or a collection of football-themed mechanics.

The core product is a **continuous football simulation** in which believable football should emerge from:

- physical simulation
- player attributes
- player individuality
- locomotion
- ball behaviour
- perception
- decision making
- tactical systems
- team coordination
- spatial relationships
- fatigue
- pressure
- match context
- animation
- environment
- crowd behaviour
- audio
- weather
- officiating
- user input

The central product question is:

> **Does the simulation produce football that looks like football?**

Not:

> "Does the game contain passing, shooting, AI and animations?"

---

# 1. PRIMARY TARGET

## 1.1 Platform

The primary target is:

**Windows 10/11 x64 desktop/laptop.**

The application must ultimately produce a normal packaged Windows executable that can be launched outside the editor.

Mobile is **not** a v1 requirement.

Do not design the architecture around mobile limitations.

Do not prioritise:

- touch controls
- phone aspect ratios
- mobile memory budgets
- mobile GPUs
- mobile thermal constraints
- responsive mobile UI

Those concerns belong to a future platform adaptation and must not compromise the desktop simulation.

---

# 2. CORE PRODUCT PROMISE

The final playable build should allow a user to:

1. Launch Disko on Windows.
2. Start a football match.
3. Control a player using keyboard/mouse and/or controller.
4. Play against an AI-controlled team.
5. Observe all 22 players behaving independently.
6. Watch players move according to physical and tactical constraints.
7. Pass, receive, shoot, tackle, defend and reposition.
8. Observe team formations changing dynamically.
9. Observe attacking and defensive transitions.
10. Observe fatigue affecting behaviour.
11. Observe the ball behaving as a physical object.
12. Observe goalkeepers behaving independently.
13. Observe refereeing and match rules.
14. Complete an entire match.
15. Pause, resume and replay important sequences.
16. Run developer simulation scenarios without rendering the complete game.
17. Run large numbers of automated simulations.
18. Inspect why players made decisions.
19. Profile the simulation.
20. Package and run the result as a Windows application.

The final result must not merely _look_ like football.

The underlying simulation must be responsible for what the user sees.

---

# 3. QUALITY BAR

The highest-level acceptance criterion is:

> **A neutral observer watching a complete match should perceive football behaviour rather than a collection of scripted videogame behaviours.**

The simulation should naturally produce things such as:

- mistakes
- bad touches
- pressure
- space creation
- positional rotations
- passing options
- tactical compromises
- defensive recovery
- counterattacks
- delayed decisions
- physical duels
- imperfect execution
- fatigue
- unpredictable rebounds
- different player personalities
- different team identities
- changing match states

No single scripted sequence should be required to create these outcomes.

---

# 4. ENGINE SELECTION GATE

Because the Disko repository is initially empty, do **not** immediately start implementing football systems.

First perform an engine feasibility evaluation.

The default candidate should be:

> **Unreal Engine 5.x — currently evaluate the latest stable version available when development begins.**

Unreal is a strong candidate because its current toolset includes Chaos physics, MassEntity data-oriented processing, Motion Matching/Pose Search, Control Rig and an integrated automation ecosystem including Automation Tests, Functional Tests and Gauntlet.

However:

**Do not choose Unreal merely because this document names it.**

Evaluate at least:

- Unreal Engine
- Unity
- Godot
- another engine/framework if a compelling technical reason exists

The selected engine must be the result of a short technical spike.

## 4.1 Engine selection test

The candidate engine must demonstrate that it can support:

### E-001 — 22-player simulation

**Given**

- 22 football players
- 1 physical ball
- a full pitch
- basic collision
- AI updates

**When**

the simulation runs continuously.

**Then**

the engine must sustain the required simulation frequency without pathological CPU behaviour.

---

### E-002 — Physics control

The engine must permit sufficiently controllable:

- rigid-body physics
- collision
- continuous or sub-stepped simulation
- deterministic-ish replay/debug workflows where practical
- custom forces
- ball spin
- surface interaction

---

### E-003 — Character locomotion

The engine must support:

- responsive locomotion
- animation blending
- procedural adjustment
- IK
- foot placement
- directional changes
- deceleration
- body orientation

---

### E-004 — AI scaling

The architecture must support different AI update frequencies and simulation levels of detail.

---

### E-005 — Automated testing

The engine must permit automated:

- unit tests
- integration tests
- functional tests
- scenario tests
- stress tests
- packaged-build tests
- performance tests

Unreal's current Automation Framework, Functional Testing and Gauntlet systems are viable examples of the infrastructure required.

---

### E-006 — Packaged Windows build

The project must produce a working Windows build independently of the editor.

---

### E-007 — Simulation lab

It must be possible to execute football simulations programmatically without requiring the full rendered game to be visible.

---

## 4.2 Engine decision requirement

Before substantial implementation begins, create:

`/docs/ENGINE_DECISION.md`

It must document:

- candidate engines
- experiment performed
- measured results
- strengths
- weaknesses
- expected development cost
- simulation suitability
- animation suitability
- testing suitability
- Windows packaging
- performance implications
- final selection
- rejected alternatives
- reasons for rejection

Do not spend weeks building the wrong foundation.

---

# 5. REPOSITORY BOOTSTRAP

The Disko repository is initially empty.

Therefore the first development phase is **foundation establishment**, not feature development.

Create a clean architecture.

Suggested structure:

```text
Disko/
│
├── Config/
├── Content/
│   ├── Football/
│   ├── Characters/
│   ├── Animation/
│   ├── Stadiums/
│   ├── Audio/
│   ├── UI/
│   └── TestScenarios/
│
├── Source/
│   ├── DiskoCore/
│   ├── DiskoSimulation/
│   ├── DiskoFootball/
│   ├── DiskoAI/
│   ├── DiskoPhysics/
│   ├── DiskoAnimation/
│   ├── DiskoGameplay/
│   ├── DiskoPresentation/
│   ├── DiskoAudio/
│   ├── DiskoTools/
│   └── DiskoTests/
│
├── Tests/
│   ├── Unit/
│   ├── Integration/
│   ├── Simulation/
│   ├── Scenarios/
│   ├── Performance/
│   └── Regression/
│
├── Tools/
├── Scripts/
├── Docs/
└── README.md
```

Adapt the exact structure to the chosen engine.

The important principle is **domain separation**.

Do not create a giant game class containing:

- player logic
- ball logic
- AI
- UI
- match state
- physics
- input
- audio
- animation

---

# 6. ENGINEERING PHILOSOPHY

Disko is developed **test-first and simulation-first**.

Every subsystem follows:

```text
Requirement
    ↓
Acceptance criterion
    ↓
Test/scenario
    ↓
Minimal implementation
    ↓
Test
    ↓
Simulation
    ↓
Observation
    ↓
Stress test
    ↓
Correction
    ↓
Regression test
```

Never use:

```text
Feature request
↓
Code
↓
"It works"
```

The existing project brief already establishes the desired self-critique loop: implement, test, observe, stress test, identify systemic causes, fix, and test again.

---

# 7. REQUIREMENTS ARE TESTS

Every meaningful requirement must have a unique ID.

Example:

```text
BALL-PHY-001
BALL-PHY-002
PLAYER-LOC-001
AI-PER-001
AI-DEC-001
TEAM-TAC-001
MATCH-OFF-001
GK-001
PERF-001
REPLAY-001
```

Each requirement must state:

```text
ID
Purpose
Given
When
Then
Measurement
Failure condition
Automated test
```

A requirement without a way to verify it is incomplete.

---

# 8. SIMULATION ARCHITECTURE

The conceptual system is:

```text
INPUT
   ↓
PLAYER INTENT
   ↓
PLAYER STATE
   ↓
PERCEPTION
   ↓
DECISION MAKING
   ↓
TACTICAL CONTEXT
   ↓
ACTION
   ↓
MOVEMENT / BODY STATE
   ↓
PHYSICS
   ↓
BALL / WORLD
   ↓
OBSERVATION
   ↓
NEW PERCEPTION
```

This must be cyclic rather than a one-way pipeline.

For example:

```text
player decides to pass
        ↓
body orientation influences pass
        ↓
pass changes ball velocity
        ↓
ball trajectory changes
        ↓
opponents perceive trajectory
        ↓
defenders adjust
        ↓
receiver adjusts run
        ↓
pass outcome changes
        ↓
entire tactical state changes
```

---

# 9. TIME AND SIMULATION

Separate:

```text
SIMULATION TIME
RENDER TIME
ANIMATION TIME
AUDIO TIME
INPUT TIME
```

Use a fixed or controlled simulation timestep where appropriate.

Rendering must not determine the fundamental football physics.

## TEST SIM-001

Run the same simulation twice with:

- identical initial state
- identical random seed
- identical inputs

Expected result:

The simulation produces equivalent state/event output within the defined floating-point tolerance.

This is required for debugging and regression testing.

---

# 10. BALL PHYSICS

The ball must be a genuine simulated object.

It requires:

- mass
- velocity
- acceleration
- angular velocity
- spin
- drag
- air resistance
- friction
- bounce
- surface response
- collision response
- rolling
- sliding
- rebound
- deflection

Ball behaviour must emerge from the physical state plus player contact.

---

## BALL-PHY-001 — Ball does not teleport

**Given**

a ball is in flight.

**When**

simulation advances.

**Then**

its position must derive from physical integration.

Any discontinuous position change above configured tolerance is a failure except for explicit reset events.

---

## BALL-PHY-002 — Bounce

**Given**

the ball strikes a legal pitch surface.

**Then**

the resulting velocity must reflect:

- incoming velocity
- surface normal
- restitution
- friction
- spin
- surface parameters

The result must not be selected from a canned bounce animation.

---

## BALL-PHY-003 — Surface variation

Run identical ball strikes on:

- dry professional pitch
- worn grass
- wet pitch
- rough rural pitch

Expected result:

The resulting trajectories/stopping behaviour differ according to surface parameters.

---

## BALL-PHY-004 — Spin

Apply controlled spin to a moving ball.

Expected:

Trajectory deviates according to the configured aerodynamic model.

Removing spin must remove that component of lateral/vertical deviation.

---

## BALL-PHY-005 — Deflection

Shoot the ball into a defender.

Expected:

The ball's post-contact trajectory is calculated from collision/contact conditions.

It must not simply resolve to "blocked", "goal" or "miss".

---

## BALL-PHY-006 — Ball conservation sanity

No arbitrary energy creation is permitted.

A ball cannot gain unexplained velocity without an external interaction.

---

# 11. PLAYER PHYSICS

Players are physical actors with meaningful state.

Represent:

- mass
- acceleration
- maximum speed
- deceleration
- inertia
- turning ability
- balance
- body orientation
- centre of mass
- stride characteristics
- agility
- strength
- jumping
- fatigue

Players must not behave like velocity-controlled chess pieces.

---

## PLAYER-LOC-001 — Acceleration

A stationary player cannot instantly reach sprint speed.

---

## PLAYER-LOC-002 — Deceleration

A sprinting player requires measurable distance/time to stop.

---

## PLAYER-LOC-003 — Turning

Turning radius depends on:

- velocity
- body orientation
- agility
- balance
- movement state

---

## PLAYER-LOC-004 — Player differentiation

Two players with materially different:

- acceleration
- agility
- strength
- balance

must demonstrate measurably different movement behaviour.

---

## PLAYER-LOC-005 — No impossible movement

Unless explicitly scripted for a special transition:

A player must never exceed the configured physical limits of their current state.

---

# 12. PLAYER MODEL

Each player must consist of more than ratings.

```text
PLAYER
├── PhysicalAttributes
├── TechnicalAttributes
├── MentalAttributes
├── Personality
├── TacticalRole
├── PreferredFoot
├── BehaviouralTendencies
├── FatigueState
├── CurrentConfidenceState
├── CurrentTacticalState
└── AnimationProfile
```

---

# 13. PLAYER ATTRIBUTES

### Physical

- acceleration
- sprint speed
- agility
- balance
- strength
- stamina
- jumping
- recovery

### Technical

- first touch
- passing
- crossing
- finishing
- ball striking
- dribbling
- weak foot
- tackling
- heading

### Mental

- composure
- anticipation
- positioning
- vision
- decision speed
- risk tolerance
- concentration
- aggression
- creativity
- discipline

### Behaviour

- passing risk
- dribbling tendency
- shooting tendency
- preferred shooting zones
- pressing intensity
- defensive aggression
- positional discipline
- preferred movement patterns

---

# 14. PLAYER IDENTITY TESTS

## PLAYER-ID-001

Generate two players with materially different profiles.

Run identical tactical situations.

Expected:

Their decisions and/or execution should diverge in statistically meaningful ways.

---

## PLAYER-ID-002

A high-risk creative midfielder must demonstrably attempt riskier actions than a conservative possession-oriented midfielder under equivalent contexts.

---

## PLAYER-ID-003

A physically dominant centre-back and a technically superior midfielder must not behave identically simply because both receive the same tactical instruction.

---

# 15. PLAYER ARCHETYPES

Support archetypes including:

- creative playmaker
- direct winger
- inverted winger
- target striker
- pressing striker
- deep playmaker
- ball-winning midfielder
- roaming midfielder
- overlapping fullback
- defensive fullback
- ball-playing centre-back
- physical centre-back
- sweeper goalkeeper

Archetypes influence behaviour but do not dictate it.

Individual tendencies must allow deviation.

---

# 16. PERCEPTION

Every AI player requires a world model.

The player should know, with appropriate uncertainty:

- ball position
- ball trajectory
- teammates
- opponents
- open space
- dangerous space
- pressure
- passing lanes
- defensive lines
- goal
- tactical shape
- offside context

AI must not receive perfect omniscience unless the model specifically requires it.

---

## AI-PER-001 — Occlusion

Place an opponent outside the player's effective perception.

Expected:

The player cannot instantly react as if they had perfect knowledge.

---

## AI-PER-002 — Reaction distance

An event occurring directly within a player's awareness should produce faster response than an equivalent event occurring outside the player's immediate awareness.

---

## AI-PER-003 — Information delay

Perception and decision latency must be represented.

---

# 17. DECISION ENGINE

Decision architecture:

```text
MATCH STATE
    ↓
GAME PHASE
    ↓
TEAM OBJECTIVE
    ↓
PLAYER ROLE
    ↓
PLAYER STATE
    ↓
PERCEPTION
    ↓
AVAILABLE ACTIONS
    ↓
ACTION EVALUATION
    ↓
RISK / REWARD
    ↓
DECISION
    ↓
EXECUTION
```

Possible actions:

- pass
- carry
- dribble
- shoot
- cross
- hold
- recycle
- switch
- overlap
- underlap
- run
- press
- contain
- cover
- intercept
- mark
- track
- retreat
- step up
- tackle
- clear
- shield
- reposition

---

# 18. DECISION TESTING

Every important football decision should expose:

```text
candidate actions
+
scores/utility
+
constraints
+
selected action
+
reason/context
```

in developer mode.

Do not expose this necessarily to the normal player.

---

## AI-DEC-001 — Future receiver position

Given:

- moving teammate
- moving defenders
- available passing lane

The AI must evaluate the receiver's predicted position rather than only their current position.

---

## AI-DEC-002 — Pressure

Increasing defensive pressure must alter at least some decision probabilities.

---

## AI-DEC-003 — Risk

A player losing late in a match may rationally accept greater risk.

This should emerge from match context and tactical policy, not a hidden "comeback boost."

---

# 19. TEAM AI

Individual intelligence is insufficient.

Teams require:

- width
- depth
- compactness
- spacing
- support distances
- passing structures
- overloads
- rotations
- pressing triggers
- cover
- counterpressing
- transition behaviour
- rest defence
- defensive lines

The team should behave as a coordinated system without requiring every movement to be hand-authored.

---

# 20. TACTICAL SYSTEM

Support:

- 4-3-3
- 4-4-2
- 4-2-3-1
- 3-5-2
- 3-4-3
- 4-1-4-1
- 5-3-2

Formations are starting structures, not permanent coordinates.

Players dynamically adjust their locations according to:

- possession
- ball location
- tactical instruction
- teammate movement
- opponent shape
- transitions
- pressure
- game state

---

## TEAM-TAC-001 — Formation integrity

Run a team in a defined formation.

Expected:

Players retain their tactical responsibilities while dynamically adjusting their exact coordinates.

---

## TEAM-TAC-002 — Possession transformation

A 4-3-3 may form a materially different shape during build-up.

Expected:

The system permits such transformations without breaking player-role assignments.

---

## TEAM-TAC-003 — Defensive compactness

When defending centrally, the team must reduce exploitable space according to tactical configuration.

---

## TEAM-TAC-004 — Width

When tactically configured to maintain width, appropriate players should occupy wide zones rather than collapsing around the ball.

---

# 21. OFF-BALL INTELLIGENCE

Players must constantly evaluate:

> "Where should I be?"

not merely:

> "Where is the ball?"

Support:

- checking toward ball
- running behind
- diagonal runs
- overlaps
- underlaps
- dragging defenders
- occupying half-spaces
- creating width
- creating depth
- recovery runs
- pressing runs
- third-man movement

---

## OFFBALL-001

A striker may move away from the ball to create space for a teammate.

The system must permit and produce this behaviour under appropriate tactical conditions.

---

# 22. FOOTBALL PHASE MODEL

Explicitly model:

```text
BUILD-UP
PROGRESSION
FINAL THIRD
LOSS OF POSSESSION
COUNTERPRESS
DEFENSIVE TRANSITION
LOW BLOCK
HIGH PRESS
COUNTERATTACK
SET PIECE
```

The active phase influences:

- positioning
- decisions
- tactical objectives
- movement
- risk
- defensive priorities

---

# 23. PASSING

Passing considers:

- passer orientation
- receiver movement
- technique
- distance
- pressure
- intended trajectory
- ball speed
- surface
- preferred foot
- vision
- execution quality

Types:

- short
- driven
- weighted
- lofted
- clipped
- through ball
- cross
- switch
- back pass
- emergency clearance

---

## PASS-001

Given an open moving receiver:

The AI should be capable of leading the pass.

---

## PASS-002

Under pressure:

Pass accuracy and/or selection should appropriately degrade according to player attributes and tactical choices.

---

## PASS-003

A player's weak foot must influence appropriate passing situations.

---

# 24. BALL CONTROL

First touch must depend on:

- incoming ball velocity
- spin
- player technique
- player balance
- body orientation
- pressure
- preferred foot
- fatigue

---

## CONTROL-001

An identical incoming ball should produce different first-touch outcomes for materially different players.

---

# 25. SHOOTING

Shooting depends on:

- body orientation
- foot placement
- approach
- power
- contact location
- spin
- ball position
- balance
- pressure
- technique
- weak foot
- fatigue

Support:

- driven
- finesse
- curling
- dipping
- rising
- knuckle
- volley
- half-volley
- header

---

## SHOOT-001

A composed shot and rushed shot from the same location must not be mechanically identical.

---

## SHOOT-002

Spin must alter appropriate ball trajectories.

---

## SHOOT-003

Pressure must affect execution/decision quality.

---

# 26. DEFENDING

Defenders must understand:

- distance
- angle
- threat
- passing lane
- cover
- danger zone
- timing

Support:

- contain
- jockey
- press
- delay
- tackle
- intercept
- block
- shoulder challenge
- mark
- track
- cover

A defender must sometimes **not tackle**.

---

## DEF-001

A defender facing a dangerous attacker with insufficient cover should be able to delay rather than automatically tackle.

---

## DEF-002

Two defenders should not independently chase the same ball while abandoning critical space unless their tactical state justifies it.

---

## DEF-003

Defensive line behaviour must respond to through-ball threats and offside strategy.

---

# 27. GOALKEEPER SYSTEM

Goalkeepers require their own simulation logic.

Evaluate:

- shot trajectory
- ball velocity
- attacker position
- defensive obstruction
- crosses
- through balls
- rebounds
- one-on-ones
- set pieces
- positioning

Support:

- positioning
- anticipation
- diving
- catching
- parrying
- punching
- rushing
- sweeping
- distribution

---

## GK-001

Goalkeeper movement must be based on goal-threat geometry, not merely ball chasing.

---

## GK-002

A goalkeeper must not move into unreasonable positions simply because the ball is outside the box.

---

## GK-003

Rebounds must create new decision states.

---

# 28. FATIGUE

Fatigue is a real simulation variable.

It should be influenced by:

- sprinting
- distance
- acceleration
- deceleration
- pressing
- collisions
- match time
- player fitness

It should influence:

- acceleration
- top speed
- reaction time
- execution
- decision quality
- pressing ability
- recovery

---

## FAT-001

Run identical scenarios with rested and heavily fatigued players.

Expected:

Behaviour and execution differ.

---

## FAT-002

Fatigue must accumulate progressively rather than suddenly switching at arbitrary thresholds.

---

# 29. MOMENTUM

Do not implement a hidden:

```text
teamMomentum += 10
```

mechanic.

Momentum must emerge from:

- possession
- chances
- pressure
- crowd
- fatigue
- confidence
- tactical changes
- turnovers
- missed opportunities
- successful actions

Never manipulate the result to manufacture drama.

---

# 30. MATCH CONTEXT

AI must understand:

- score
- time
- fatigue
- cards
- tactical risk
- substitutions
- opponent threat
- importance of possession

---

## CONTEXT-001

Run:

```text
TEAM A winning 1-0 at 20'
TEAM A winning 1-0 at 88'
```

Expected:

Risk appetite and tactical behaviour may differ.

The change must emerge from match context.

---

## CONTEXT-002

Difficulty must never modify physical laws.

---

# 31. NO FAKE DIFFICULTY

Difficulty may alter:

- AI reasoning quality
- information uncertainty
- strategic sophistication
- decision latency
- tactical adaptability

Difficulty must NOT secretly:

- increase opponent speed
- reduce user control
- change ball physics
- modify shot physics
- teleport defenders
- alter collision results
- silently manipulate probabilities to force a result

---

## DIFFICULTY-001

Run identical physical scenarios at multiple difficulties.

Expected:

The physics layer remains identical.

Only explicitly configured AI parameters may differ.

---

# 32. REFEREE AND MATCH LAW SYSTEM

Implement:

- fouls
- advantage
- yellow cards
- red cards
- penalties
- offside
- throw-ins
- corners
- goal kicks
- free kicks
- match time
- added time

---

## OFFSIDE-001

Construct deterministic offside fixtures.

Expected:

The result must match the defined rule engine.

---

## FOUL-001

Construct controlled contact scenarios.

Expected:

Referee decision depends on context/event classification rather than collision alone.

---

# 33. SET PIECES

Support:

### Corners

- near post
- far post
- short
- edge of box
- zonal
- man marking
- blocking/runs

### Free kicks

- direct
- indirect
- cross
- short routine

### Penalties

- power
- placement
- goalkeeper anticipation

### Throw-ins

- short
- long
- movement patterns

Every set piece requires deterministic scenario tests.

---

# 34. ANIMATION SYSTEM

Animation must reflect simulation state.

Prioritise:

- locomotion
- turning
- acceleration
- deceleration
- ball approach
- ball contact
- trapping
- shooting
- heading
- jumping
- falling
- collisions
- recovery

Use:

- animation blending
- IK
- procedural adjustments
- motion matching where beneficial
- Control Rig where beneficial

Unreal's current Motion Matching system is specifically designed to select poses based on runtime movement queries, while Control Rig provides in-engine character rigging and animation controls.

---

## ANIM-001 — Foot-to-ball contact

A player performing a controlled kick must visually align the appropriate foot with the ball contact point within configured tolerance.

---

## ANIM-002 — Movement consistency

A player's visible animation direction must remain consistent with simulated movement.

---

## ANIM-003 — No skating

The relationship between:

- foot placement
- velocity
- root motion/body movement

must remain within defined tolerances.

---

# 35. PLAYER VISUAL VARIETY

Players must differ in:

- height
- build
- proportions
- skin tone
- hairstyle
- facial structure
- facial hair
- posture
- running style
- animation profile

Variation must not be meaningless procedural noise.

Player identity should influence visual/animation characteristics where appropriate.

---

# 36. SOUTH AFRICAN ENVIRONMENT SYSTEM

Disko should contain multiple environmental classes.

## PROFESSIONAL

Large modern stadiums.

## SUBURBAN

- school grounds
- community fields
- neighbourhood pitches
- local football grounds

## RURAL

- farm grounds
- rough pitches
- dusty grounds
- informal spectator areas
- improvised infrastructure

These should not simply be the same stadium asset with different textures.

---

# 37. PITCH SIMULATION

Different surfaces should define parameters for:

- friction
- ball rolling
- bounce
- wetness
- degradation
- vegetation
- roughness

Visual properties:

- grass
- mowing
- dirt
- worn regions
- markings
- puddles
- weathering

---

# 38. SOUTH AFRICAN ATMOSPHERE

Environmental systems should support:

- local architecture
- fences
- school sidelines
- informal seating
- community spectators
- flags
- banners
- vendors
- drums
- whistles
- chants
- neighbourhood ambience
- traffic
- birds
- wind

Professional and rural environments should produce clearly different audiovisual signatures.

---

# 39. CROWD SIMULATION

Crowds respond to:

- goals
- attacks
- saves
- tackles
- near misses
- corners
- free kicks
- controversial events
- late pressure

Avoid simple:

```text
every 10 seconds → play cheer.wav
```

Instead use event/context-driven crowd intensity.

---

## CROWD-001

Run an identical attack with:

1. no shot
2. saved shot
3. post
4. goal

Expected:

Crowd intensity profiles differ.

---

# 40. AUDIO

Layer:

```text
environment
+
stadium ambience
+
crowd
+
chants
+
drums
+
whistles
+
players
+
boots
+
ball impacts
+
net
+
post
+
grass
+
weather
```

Audio must vary spatially and contextually.

---

# 41. WEATHER

Support:

- clear
- overcast
- rain
- heavy rain
- wet pitch
- evening
- night
- changing lighting

Weather must affect appropriate simulation parameters.

---

## WEATHER-001

Compare identical passes on dry and wet surfaces.

Expected:

Ball stopping/rolling behaviour differs according to configured surface properties.

---

# 42. RENDERING

Visual quality should be pushed as far as hardware permits.

Potential systems:

- physically plausible lighting
- shadows
- ambient occlusion
- reflections
- high-quality materials
- atmospheric effects
- volumetric lighting
- realistic grass
- stadium lighting
- dynamic time of day
- Nanite
- Lumen
- hardware ray tracing where appropriate

Do not add expensive features merely because they look technically impressive.

Every rendering feature must justify its:

- GPU cost
- VRAM cost
- shader cost
- CPU cost

---

# 43. WINDOWS INPUT

Desktop controls are primary.

Support:

### Keyboard/mouse

- movement
- sprint
- pass
- through ball
- cross
- shoot
- finesse
- lob
- tackle
- contain
- switch player
- tactical actions

### Controller

Support a conventional modern gamepad control layout.

The input layer must be abstracted from gameplay.

```text
INPUT DEVICE
    ↓
INPUT ACTION
    ↓
PLAYER INTENT
    ↓
GAMEPLAY
```

Do not hard-code football behaviour directly into keyboard handlers.

---

# 44. CAMERA SYSTEM

Support:

- broadcast
- tactical
- player-follow
- close action
- replay
- free camera
- developer/debug camera

The default camera must prioritise football readability.

---

# 45. REPLAY SYSTEM

Record sufficient simulation/event state for replay.

Potential data:

- player transforms
- ball state
- simulation state
- events
- camera state
- match time
- tactical state

Support:

- pause
- playback speed
- slow motion
- timeline scrubbing
- camera switching

Unreal's Replay System can record gameplay for later playback and supports time navigation/speed changes, making it a viable foundation if Unreal is selected.

---

# 46. SIMULATION TEST LAB

This is a first-class Disko subsystem.

Create a developer-only **Simulation Lab** capable of launching controlled football situations.

Initial scenarios:

```text
2v1 attack
3v2 counterattack
1v1 dribble
high press
low block
mid block
corner
penalty
free kick
cross
through ball
long shot
defensive transition
attacking transition
late-game chase
wet pitch
fatigued team
goalkeeper one-on-one
overlap
underlap
switch of play
second-ball situation
counterpress
deep build-up
high defensive line
low defensive line
```

Each scenario must have:

- seed
- starting state
- participants
- tactical context
- expected invariants
- measured outputs
- pass/fail criteria

---

# 47. LARGE-SCALE SIMULATION

The Simulation Lab must support thousands of iterations.

Example:

```text
Run:
10,000 × 2v1 scenarios

Collect:
success rate
decision distribution
shot outcomes
turnovers
position violations
collision violations
decision latency
pathological behaviours
```

The objective is to discover systemic problems.

---

# 48. PATHOLOGY DETECTION

The system must detect problems such as:

- defenders always chasing the ball
- players bunching
- midfield disappearing
- excessive long balls
- impossible passing completion
- impossible shooting accuracy
- players occupying identical positions
- goalkeeper wandering
- excessive tackling
- no pressing
- excessive pressing
- excessive sprinting
- frozen players
- repeated identical decisions
- unnatural teleportation
- ball tunnelling
- animation/physics divergence

---

# 49. PROPERTY-BASED TESTING

Where possible, test invariants rather than specific outcomes.

Examples:

### P-001

A valid football action must not produce an impossible ball position.

### P-002

Players cannot occupy the same physical space beyond defined overlap tolerances unless explicitly permitted.

### P-003

A player cannot accelerate beyond their defined physical maximum.

### P-004

A ball cannot cross an impenetrable collision surface without a valid collision/transition event.

### P-005

The goalkeeper cannot simultaneously occupy mutually impossible states.

### P-006

A player cannot execute two mutually exclusive actions simultaneously.

### P-007

Simulation time must never move backwards.

---

# 50. DETERMINISTIC SCENARIO TESTS

Create controlled fixtures such as:

```text
TestOffsideClearlyOnside
TestOffsideClearlyOffside
TestBallBounces
TestBallDeflects
TestDrivenPass
TestThroughBall
TestPressureChangesDecision
TestFatigueChangesExecution
TestGoalkeeperPositioning
TestDefenderContains
TestCounterAttack
TestFormationTransition
TestCornerRoutine
TestPenalty
TestRainSurface
```

These tests must be executable without manually playing the game.

---

# 51. INTEGRATION TESTS

Verify subsystem interactions.

Examples:

```text
PASS + PHYSICS
PHYSICS + ANIMATION
AI + PHYSICS
AI + TACTICS
TACTICS + FATIGUE
FATIGUE + ANIMATION
WEATHER + PHYSICS
PLAYER ATTRIBUTES + AI
MATCH CONTEXT + AI
CROWD + MATCH EVENTS
REPLAY + SIMULATION STATE
```

---

# 52. FULL-MATCH TEST

Create an automated full-match scenario.

Requirements:

- 22 players
- referee
- complete rules
- ball
- tactical systems
- substitutions where implemented
- fatigue
- crowd
- audio
- environmental systems

Run multiple complete matches.

The system must:

- start
- run
- produce legal match states
- record statistics
- terminate normally
- avoid crashes
- avoid unrecoverable AI deadlocks

---

# 53. SOAK TEST

Run long sessions.

Example:

```text
30-minute simulation
1-hour simulation
multiple consecutive matches
```

Track:

- memory growth
- CPU usage
- GPU usage
- actor/entity counts
- simulation tick time
- frame time
- audio resources
- crashes
- state corruption

---

# 54. PERFORMANCE ARCHITECTURE

Use appropriate:

- fixed simulation timestep
- interpolation
- spatial partitioning
- AI LOD
- animation LOD
- rendering LOD
- culling
- batching
- pooling
- efficient collision
- asynchronous work
- data-oriented processing where useful

Unreal's current MassEntity framework is explicitly designed for data-oriented calculations and is worth evaluating for scalable football/world simulation systems rather than automatically making every player a heavyweight actor with expensive per-frame logic.

---

# 55. AI COMPUTATIONAL BUDGET

Create intelligence tiers.

### Tier 0 — immediate interaction

Very high-frequency simulation.

### Tier 1 — nearby players

High-frequency perception/decision updates.

### Tier 2 — tactically relevant players

Moderate-frequency updates.

### Tier 3 — low relevance

Lower-frequency reasoning while preserving continuity.

The goal:

> **High intelligence where it matters. Efficient simulation everywhere else.**

---

# 56. PERFORMANCE ACCEPTANCE TESTS

## PERF-001

A full 22-player match must run continuously without simulation starvation on the defined target machine.

---

## PERF-002

No individual subsystem may consume an uncontrolled percentage of the frame/simulation budget.

---

## PERF-003

AI update cost must remain bounded as additional spectators/environment objects are introduced.

---

## PERF-004

Rendering quality must have scalable quality tiers.

Example:

```text
Low
Medium
High
Ultra
```

Simulation correctness must remain independent of graphical quality.

---

# 57. DEBUG VISUALISATION

Developer mode must expose:

- perception radius
- perception targets
- passing lanes
- pressure
- target positions
- tactical zones
- marking assignments
- predicted ball trajectory
- AI decision
- candidate decisions
- player state
- team shape
- fatigue
- velocity
- acceleration
- current role
- tactical phase
- offside line

A developer should be able to answer:

> "Why did this player do that?"

without guessing.

---

# 58. OBSERVABILITY

Every major subsystem must expose useful diagnostic data.

Examples:

```text
PlayerID
CurrentState
CurrentRole
CurrentIntent
CurrentTarget
DecisionReason
DecisionConfidence
Fatigue
Pressure
BallDistance
NearestThreat
TeamPhase
TacticalObjective
```

Do not spam production logs.

Provide structured debug telemetry.

---

# 59. DATA-DRIVEN DESIGN

Use data assets/configuration for:

```text
Player
Team
Manager
Formation
Tactics
PlayerRole
Attributes
Personality
Stadium
Pitch
Weather
Ball
MatchState
AIState
SurfaceType
```

Avoid hardcoding football behaviour into gameplay classes.

---

# 60. CONTENT PIPELINE

The project must be able to add:

- new players
- new teams
- new stadiums
- new pitch surfaces
- new tactical systems
- new animations
- new weather
- new crowds
- new audio

without rewriting core simulation code.

---

# 61. GAME MODES

Architecture must support:

### Quick Match

Immediate match launch.

### Exhibition

Team/settings selection.

### Training

- passing
- shooting
- defending
- dribbling
- set pieces
- goalkeeper
- tactical drills

### Career/Season foundation

Even if full career progression is deferred, the underlying model must not prevent:

- squads
- managers
- player progression
- seasons
- fixtures
- tactical changes
- transfers

later.

---

# 62. DEVELOPMENT PHASES

Do not build the entire product horizontally.

Build vertical slices.

## PHASE 0 — FOUNDATION

Deliver:

- engine decision
- repository
- build system
- Windows packaging
- test harness
- logging
- telemetry
- deterministic scenario runner
- CI/local test commands
- developer documentation

### Exit condition

Disko builds and automated tests execute from a clean environment.

---

# PHASE 1 — PHYSICAL FOOTBALL CORE

Build:

- pitch
- ball
- physical player representation
- movement
- collision
- basic camera

Tests:

- ball
- movement
- collisions
- timestep
- determinism
- physical invariants

### Exit condition

A minimal physically coherent football scene exists.

---

# PHASE 2 — BALL PLAY

Build:

- receiving
- trapping
- passing
- shooting
- deflection
- possession
- player/ball interaction

### Exit condition

A user can manually play a primitive football sequence and every action is driven by simulation rather than scripted animation paths.

---

# PHASE 3 — INDIVIDUAL AI

Build:

- perception
- decision system
- role
- player personality
- off-ball movement
- defensive intelligence

### Exit condition

AI players can meaningfully play football without following hardcoded choreography.

---

# PHASE 4 — TEAM AI

Build:

- formation
- spacing
- tactics
- pressing
- transitions
- attacking structures
- defensive structures

### Exit condition

Two AI teams can play against each other and exhibit recognizable tactical behaviour.

---

# PHASE 5 — COMPLETE MATCH

Build:

- goalkeeper
- referee
- offside
- fouls
- cards
- set pieces
- substitutions
- fatigue
- score/time context
- match state

### Exit condition

A complete legal football match can occur.

---

# PHASE 6 — ANIMATION AND PRESENTATION

Build:

- motion matching
- IK
- procedural animation
- player diversity
- stadiums
- pitch detail
- crowds
- audio
- weather
- lighting

### Exit condition

The simulation now looks and sounds convincingly like football.

---

# PHASE 7 — OPTIMISATION

Profile:

- CPU
- GPU
- memory
- simulation
- AI
- animation
- rendering
- audio

Apply targeted optimisation.

### Exit condition

Performance budgets are met without reducing simulation quality.

---

# PHASE 8 — REALISM AUDIT

Run complete matches.

Do not inspect isolated features only.

Record:

- strange behaviours
- repeated patterns
- tactical failures
- physics failures
- animation failures
- unrealistic tempo
- crowd issues
- goalkeeper issues
- player identity issues

Then fix the underlying causes.

---

# 63. REALISM AUDIT QUESTIONS

During every major milestone ask:

### Movement

Do players feel heavy enough?

Do they accelerate and turn naturally?

### Ball

Does the ball appear physically independent?

Do rebounds look plausible?

### Passing

Do players choose passes according to football context?

### Defending

Do defenders understand space?

### Attacking

Do attackers create space for each other?

### Tactics

Can you recognise tactical intentions?

### Personality

Do individual players behave differently?

### Fatigue

Does match intensity evolve naturally?

### Goalkeepers

Do they look like football goalkeepers?

### Atmosphere

Does the environment respond to what is happening?

### Emergence

Can the same situation generate different outcomes?

---

# 64. EMERGENT FOOTBALL ACCEPTANCE TEST

Construct a tactical setup where a plausible sequence _could_ occur:

```text
CB receives
↓
press arrives
↓
DM becomes available
↓
DM receives
↓
RW moves inside
↓
RB overlaps
↓
play switches
↓
RB receives
↓
opposition shifts
↓
RW attacks space
↓
cross
↓
defensive clearance
↓
second ball
↓
counterattack
```

Do NOT script these events.

Run thousands of simulations.

The test passes when the simulation is capable of producing meaningful football sequences of this type from its underlying systems.

The exact sequence does not need to occur every time.

What matters is:

> **The systems make such behaviour possible without explicitly scripting it.**

---

# 65. ANTI-SCRIPTING TEST

Search the codebase for football-event logic such as:

```text
if sequence == ...
then force ...
```

or hidden probability manipulation used to manufacture desired match outcomes.

Flag suspicious systems.

Scripts may be used for:

- tutorials
- cinematics
- set-piece setup
- UI
- explicit scenarios

But the core match simulation must not depend on scripted choreography.

---

# 66. DIFFICULTY FAIRNESS TEST

Run the same controlled scenarios across all difficulty settings.

Compare:

- physical parameters
- ball parameters
- collision
- animation
- player speed
- player control

Expected:

The physical simulation remains unchanged.

Difficulty must come from intelligence, decision quality, perception, tactics and behaviour—not cheating.

---

# 67. REGRESSION REQUIREMENT

Every discovered bug must become a permanent test.

Example:

```text
Bug:
CB teleported 3m during tackle.

Fix:
movement interpolation corrected.

Regression:
PLAYER-LOC-017
```

Never rely on memory to prevent regressions.

---

# 68. TEST PYRAMID

Maintain:

```text
                FULL MATCH
             /              \
       SCENARIO TESTS     PERFORMANCE
          /                    \
   INTEGRATION TESTS       SOAK TESTS
          \                    /
             UNIT TESTS
```

Fast tests must run frequently.

Slow tests must run at milestone/CI gates.

---

# 69. TEST GROUPS

Maintain groups:

```text
Smoke
Unit
Physics
Ball
Player
AI
Tactics
Goalkeeper
MatchRules
Animation
Audio
Environment
Simulation
Performance
Regression
Packaging
```

The project should be able to run:

```text
all tests
physics only
AI only
simulation only
fast tests
full regression
performance suite
packaged-build suite
```

Unreal's Automation Framework supports test grouping and command-line execution, while Gauntlet can drive packaged builds and automation sessions.

---

# 70. BUILD PIPELINE

At minimum:

```text
FORMAT / STATIC CHECKS
        ↓
COMPILE
        ↓
UNIT TESTS
        ↓
INTEGRATION TESTS
        ↓
SIMULATION TESTS
        ↓
SMOKE TEST
        ↓
PACKAGE WINDOWS BUILD
        ↓
PACKAGED BUILD TEST
```

A build should not be declared healthy only because it compiles.

---

# 71. PACKAGED BUILD TEST

The final Windows executable must be tested outside the editor.

Minimum automated acceptance:

```text
Launch
↓
load main menu
↓
start match
↓
spawn players
↓
spawn ball
↓
simulation begins
↓
input accepted
↓
match continues
↓
pause
↓
resume
↓
exit cleanly
```

A packaged build crash is a release-blocking defect.

---

# 72. CLEAN-MACHINE TEST

Periodically test the packaged application in an environment without:

- editor dependencies
- source-only assets
- development-only tools
- undocumented plugins
- missing DLLs
- environment variables

The application must be distributable as a Windows application.

---

# 73. PERFORMANCE BUDGETING

Create explicit budgets for:

```text
Simulation
AI
Physics
Animation
Rendering
Audio
Memory
VRAM
Loading
```

Do not wait until the end to discover that all systems consume the available hardware budget.

---

# 74. PROFILING REQUIREMENT

Every major feature must have an answer to:

> "What does this cost?"

Measure before optimising.

Do not optimise based on intuition alone.

Do not sacrifice correctness for an unmeasured performance concern.

---

# 75. ASSET STRATEGY

Use available tools and resources intelligently.

The agent may investigate:

- engine marketplace assets
- open-source libraries
- procedural generation
- public research
- publicly available datasets
- animation resources
- audio resources
- procedural crowds
- procedural stadium generation
- Blender tooling
- external DCC tools

Before implementing expensive systems manually, investigate whether a strong existing solution can be integrated.

Do not blindly copy unknown code.

Evaluate:

- quality
- compatibility
- maintainability
- licence
- security
- performance
- engine version compatibility

---

# 76. TOOLING

The agent has permission to install necessary:

- SDKs
- compilers
- engine plugins
- packages
- command-line tools
- modelling tools
- procedural tools
- profiling tools
- testing frameworks
- asset pipelines

Installation should be documented.

Do not introduce dependencies merely because they are available.

---

# 77. SPECIALIST AGENTS

Use specialist agents when useful.

Potential roles:

```text
ENGINE ARCHITECT
PHYSICS ENGINEER
FOOTBALL AI ENGINEER
TACTICS SPECIALIST
GAMEPLAY ENGINEER
ANIMATION ENGINEER
PROCEDURAL CONTENT ENGINEER
RENDERING ENGINEER
AUDIO ENGINEER
TOOLS ENGINEER
PERFORMANCE ENGINEER
QA / TEST ENGINEER
REALISM AUDITOR
```

Do not parallelise everything indiscriminately.

Parallelise work when:

- boundaries are clear
- merge conflicts are manageable
- independent experiments are valuable
- specialist expertise materially improves the result

---

# 78. AGENT EXECUTION LOOP

The coding agent must repeatedly:

```text
INSPECT
↓
PLAN
↓
WRITE TEST
↓
IMPLEMENT
↓
BUILD
↓
RUN TEST
↓
RUN SCENARIO
↓
OBSERVE
↓
PROFILE
↓
CRITIQUE
↓
FIX ROOT CAUSE
↓
ADD REGRESSION TEST
```

Do not stop at the first green build.

---

# 79. AGENT SELF-CRITIQUE QUESTIONS

After every major subsystem:

### Architecture

Did this create unnecessary coupling?

### Correctness

Are the tests actually testing the requirement?

### Simulation

Does this produce believable behaviour?

### Performance

What does it cost?

### Scalability

Will this still work with the entire match?

### Debuggability

Can we determine why it failed?

### Reproducibility

Can a bug be reproduced from a seed/state?

### Extensibility

Can another team/player/system be added without rewriting the architecture?

---

# 80. DEFINITION OF DONE

A feature is **not done** because:

- it compiles
- the editor launches
- the screen looks good
- one manual test worked
- one AI player behaved correctly

A feature is done only when:

```text
implementation exists
+
automated tests exist
+
integration works
+
failure cases tested
+
performance measured
+
debugging support exists
+
regression protection exists
+
manual realism review passes
```

---

# 81. FINAL RELEASE GATES

Disko cannot be considered a complete playable build until all of the following are true.

## BUILD

- Windows build succeeds.
- Packaged application launches.
- Clean-machine launch succeeds.

## SIMULATION

- 22-player match works.
- Ball physics work.
- Player physics work.
- AI works.
- Team tactics work.
- Match rules work.
- Goalkeepers work.
- Fatigue works.
- Transitions work.

## GAMEPLAY

- User can control players.
- Passing works.
- Shooting works.
- Ball control works.
- Defending works.
- Switching works.
- Match can be completed.

## AI

- Players perceive relevant context.
- Players make contextual decisions.
- Players behave differently.
- Teams preserve tactical structure.
- Difficulty does not cheat.

## PRESENTATION

- Player movement is believable.
- Ball movement is believable.
- Stadium environments are convincing.
- Crowd responds contextually.
- Audio is spatial and varied.
- Weather affects the environment/simulation.

## TESTING

- Unit tests pass.
- Integration tests pass.
- Scenario tests pass.
- Simulation stress tests pass.
- Regression suite passes.
- Packaged-build tests pass.

## PERFORMANCE

- Defined performance budget achieved.
- No severe memory growth.
- No simulation starvation.
- AI scales appropriately.
- Visual quality scales with hardware.

## REALISM

A complete match must pass a dedicated realism audit.

---

# 82. FINAL QUALITY STANDARD

The final question is not:

> "Did we implement all the features?"

The final question is:

> **"Do these systems produce convincing football?"**

When watching a complete match, I should be able to observe:

- tactical intentions
- player personalities
- mistakes
- pressure
- physical limitations
- intelligent movement
- poor decisions
- great decisions
- changing match tempo
- fatigue
- space creation
- defensive organisation
- attacking combinations
- unpredictable rebounds
- curved shots
- physical challenges
- goalkeeper behaviour
- set-piece organisation
- transitions
- crowd reactions
- atmosphere

And when controlling a player, they should feel like a footballer rather than a cursor-controlled avatar.

There should be:

- weight
- inertia
- momentum
- technique
- physical limitation
- body orientation
- anticipation
- imperfect execution

---

# 83. MOST IMPORTANT EXECUTION INSTRUCTION

**Do not rush.**

The repository begins essentially empty.

Use that advantage to establish a strong foundation rather than accumulating technical debt immediately.

Before building the football simulation:

1. Evaluate the engine.
2. Establish the architecture.
3. Establish the build pipeline.
4. Establish automated testing.
5. Establish deterministic simulation/scenario infrastructure.
6. Establish profiling and observability.
7. Establish the Windows packaging path.

Then build the simulator incrementally.

Do not merely tell me what should be implemented.

Actually:

```text
inspect the repository
install the required tooling
create the project
write the tests
implement the systems
compile
run the tests
run the simulation
profile it
run scenario batches
inspect failures
fix systemic causes
add regression tests
package the Windows build
run the packaged build
and repeat
```

Use web research, engine documentation, source code, open-source implementations and available tools aggressively where they materially improve the implementation.

Do not rebuild an existing strong solution merely for the sake of writing it yourself.

Do not choose technology because it is familiar.

Choose it because it helps Disko achieve the product requirements.

Do not optimise for the appearance of progress.

Optimise for:

```text
simulation quality
+
engineering quality
+
testability
+
performance
+
debuggability
+
believable football
```

The target is not:

> **a game containing football mechanics.**

The target is:

> **a football simulation in which football emerges from the mechanics.**

And the final repository must contain a **working, testable, packaged Windows build**, not a concept, mock-up, prototype screen, or technical demonstration.
