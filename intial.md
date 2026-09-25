# BUILD: A TRUE FOOTBALL SIMULATOR

I want you to build an **extremely deep, realistic, playable football/soccer simulator**.

Do not approach this as a basic arcade football game, a FIFA clone with simplified mechanics, or a visual demo.

Approach it as a **simulation-first football engine** where the player can actually play a complete match and where football emerges naturally from:

- physics
- player attributes
- player personalities
- body mechanics
- spatial awareness
- tactical systems
- team instructions
- individual decision-making
- ball dynamics
- momentum
- fatigue
- positioning
- anticipation
- pressure
- defensive structure
- attacking patterns
- passing
- shooting
- movement
- animation
- crowd/environmental atmosphere

The objective is:

> **If someone watches the simulation without knowing how it was implemented, it should look and behave like an actual football match rather than a collection of scripted game mechanics.**

You have broad access to tools, libraries, open-source projects, public resources, research, existing implementations and web resources. Use them intelligently where they materially improve the result.

You may also reuse/adapt existing code in the repository where appropriate. **Do not unnecessarily rebuild working systems from scratch.**

Take your time. Do not rush toward a superficial playable prototype.

---

# 1. FIRST: UNDERSTAND THE EXISTING PROJECT

Before implementing anything:

1. Inspect the entire repository.
2. Identify the current architecture.
3. Identify the rendering/game engine.
4. Identify existing physics, animation, input, audio, UI and networking systems.
5. Identify anything reusable.
6. Identify technical limitations.
7. Determine whether an existing engine/framework should remain or whether a subsystem should be replaced.
8. Read the relevant source/documentation available to you.
9. If external libraries or open-source implementations would materially improve the simulation, investigate them before reinventing equivalent functionality.

Do not blindly rewrite existing systems.

Create a mental architecture of:

```text
INPUT
  ↓
PLAYER INTENT
  ↓
PLAYER MOVEMENT / BODY STATE
  ↓
PHYSICS
  ↓
BALL
  ↓
PERCEPTION
  ↓
DECISION MAKING
  ↓
TACTICS
  ↓
TEAM BEHAVIOUR
  ↓
ANIMATION
  ↓
AUDIO / CROWD
  ↓
RENDERING
```

But critically, this should not be a one-way pipeline.

The simulation should be **continuous and interconnected**.

---

# 2. MOBILE PLAYABILITY IS NON-NEGOTIABLE

This must be genuinely playable on mobile.

Not merely responsive.

Not a desktop game squeezed onto a phone.

Design the interaction model specifically for touchscreen football.

The player must be able to comfortably:

- move
- sprint
- change direction
- pass
- through-ball
- cross
- shoot
- finesse/curl
- lob
- tackle
- contain
- press
- switch player
- call for runs
- trigger tactical actions
- perform skill moves where appropriate

Touch controls should feel deliberate rather than overloaded.

Consider:

- contextual controls
- gesture input
- virtual joystick
- assisted/manual passing
- contextual shooting
- swipe-based shooting direction
- pressure-sensitive-feeling timing through gesture velocity
- intelligent player switching
- optional simplified controls
- advanced control mode

Make the control system configurable.

A new player should be able to play.

An experienced player should have enough control to express actual football decisions.

---

# 3. THE BALL MUST BE A REAL PHYSICAL OBJECT

This is one of the most important systems.

Do not fake the ball with animation paths.

Build a proper ball simulation.

The ball should have:

- mass
- velocity
- acceleration
- angular velocity
- spin
- friction
- air resistance
- bounce
- ground interaction
- surface interaction
- collision response
- rolling
- sliding
- deflection
- rebound
- drag
- flight trajectory

Support different ball behaviours for:

### Ground passes

- short
- driven
- weighted
- slow
- fast

### Lofted passes

- chips
- lobbed passes
- clipped passes
- crosses

### Shots

- driven
- finesse
- curling
- dipping
- rising
- knuckling
- volleys
- half-volleys
- headers

### Deflections

A shot should not simply become:

```text
shot → goal/miss
```

It should potentially become:

```text
shot
 ↓
defender contact
 ↓
changed velocity
 ↓
spin alteration
 ↓
deflection
 ↓
new trajectory
```

Implement believable Magnus-effect-style behaviour for spinning balls.

Curve should emerge from physics rather than a canned animation.

---

# 4. PLAYER PHYSICS

Players must not move like sliding chess pieces.

Each player should have a physical state.

Consider:

- mass
- acceleration
- maximum speed
- deceleration
- turning radius
- balance
- inertia
- stride
- body orientation
- centre of mass
- momentum
- foot planting
- reaction time
- agility
- strength
- jumping ability
- fatigue

Players should need time to:

```text
run
→ brake
→ turn
→ orient body
→ control ball
→ accelerate again
```

Do not allow impossible instantaneous direction changes.

A fast winger should feel different from a strong centre-back.

A technical midfielder should feel different from a physical striker.

---

# 5. PLAYER IDENTITY

Every player must feel different.

Do not create 22 identical AI agents with different speed values.

Build a rich player model.

Potential attributes:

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

### Behavioural

- preferred passing risk
- preferred shooting locations
- tendency to dribble
- tendency to recycle possession
- pressing intensity
- defensive aggression
- preferred foot
- preferred movement patterns

But don't reduce everything to numbers.

Create **player archetypes and behavioural tendencies**.

Examples:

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
- sweeper keeper

Then allow individual players to deviate from those archetypes.

---

# 6. THE AI MUST ACTUALLY UNDERSTAND FOOTBALL

This is arguably the most important part of the entire project.

Do not build AI around:

```text
if ball_near:
    chase_ball()
```

That produces robotic football.

Build a hierarchical football intelligence system.

Each player should continuously evaluate:

- Where is the ball?
- Where is my team-mate?
- Where are opponents?
- Where is space?
- Where is danger?
- What phase of play are we in?
- What is my tactical role?
- What are my current responsibilities?
- What is the safest/best available action?
- What happens if I move?
- What happens if my teammate moves?
- What happens if I lose possession?
- What happens if the opponent intercepts?

Players should have **situational awareness**.

---

# 7. PERCEPTION SYSTEM

Give every AI player a world model.

They should have access to imperfect but useful information about:

- ball position
- ball velocity
- nearby teammates
- nearby opponents
- open space
- dangerous space
- passing lanes
- pressure
- defensive lines
- offside line
- goal position
- tactical shape

Do not give every player magical omniscience if that would produce unrealistic behaviour.

Model perception appropriately.

A player should react faster when something is in their immediate field of awareness.

---

# 8. DECISION MAKING

Build a layered decision architecture.

Something along the lines of:

```text
MATCH CONTEXT
      ↓
GAME PHASE
      ↓
TEAM TACTICAL OBJECTIVE
      ↓
PLAYER ROLE
      ↓
CURRENT SITUATION
      ↓
AVAILABLE ACTIONS
      ↓
ACTION EVALUATION
      ↓
DECISION
      ↓
EXECUTION
```

Possible decisions:

- pass
- carry
- dribble
- shoot
- cross
- hold
- recycle
- switch play
- overlap
- underlap
- make run
- press
- contain
- cover
- intercept
- track runner
- drop
- step up
- tackle
- clear
- shield
- reposition

Decisions should consider **future consequences**, not only the current frame.

---

# 9. TEAM AI

Individual intelligence is not enough.

The team must behave as a coordinated organism.

Implement:

- team shape
- compactness
- defensive lines
- spacing
- support distances
- passing triangles
- overloads
- rotations
- pressing triggers
- counterpressing
- defensive transitions
- attacking transitions
- rest defence
- width
- depth

The AI should understand concepts such as:

```text
create space
occupy space
attack space
deny space
close passing lanes
create passing lanes
overload
isolate
switch play
stretch the defence
compress the pitch
```

---

# 10. TACTICS

Create a proper tactical framework.

Support formations such as:

- 4-3-3
- 4-4-2
- 4-2-3-1
- 3-5-2
- 3-4-3
- 4-1-4-1
- 5-3-2

But formations should be **starting structures**, not rigid coordinates.

Players should dynamically adjust.

For example:

A 4-3-3 might become:

```text
            ST

LW                    RW

       CM       CM

            DM

LB    CB      CB     RB
```

but in possession:

```text
             ST

       LW          RW

           AM

      CM       DM

LB      CB     CB       RB
```

and during defensive transition:

```text
LW   CM   ST   CM   RW
       DM

LB    CB   CB    RB
```

Allow tactical instructions to transform the structure.

---

# 11. REAL FOOTBALL PHASES

Explicitly model:

### Build-up

- goalkeeper distribution
- centre-back positioning
- midfield dropping
- fullback positioning
- third-man combinations

### Progression

- carrying
- passing
- positional rotations
- switches

### Final third

- combinations
- crosses
- cutbacks
- through balls
- isolation
- runs behind

### Defensive transition

- counterpress
- retreat
- tactical foul decisions
- defensive recovery

### Low block

- compactness
- zone protection
- passing-lane denial

### High press

- pressing triggers
- cover shadows
- coordinated pressure

### Counterattack

- immediate forward movement
- risk-taking
- numerical advantage exploitation

---

# 12. MOMENTUM

Implement genuine match momentum.

Not a hidden:

```text
teamMomentum += 10
```

variable.

Momentum should emerge from the simulation.

Examples:

- sustained possession
- repeated attacks
- crowd reaction
- confidence
- fatigue
- tactical adaptation
- successful tackles
- missed chances
- dangerous chances
- turnovers
- psychological pressure

A team that has been under pressure should visibly behave differently.

But never rig the result.

---

# 13. FATIGUE

Fatigue must matter.

Players should gradually experience:

- reduced acceleration
- reduced sprint ability
- slower reactions
- poorer execution
- worse decision making
- reduced pressing ability
- slower recovery

Fatigue should depend on:

- sprinting
- distance
- repeated accelerations
- pressing
- collisions
- match time
- player fitness

This should influence tactics naturally.

---

# 14. DEFENDING

Defending should be far more sophisticated than:

```text
run toward ball
```

Implement:

- zonal marking
- man marking
- cover
- tracking
- pressing
- containing
- jockeying
- interception
- blocking
- tackling
- shoulder challenges
- defensive body orientation
- passing-lane protection
- defensive line management

Defenders should sometimes **not tackle**.

They should understand that delaying an attacker may be better than diving in.

---

# 15. ATTACKING

Attackers should understand:

- space
- timing
- defender positioning
- runs
- overloads
- isolation
- third-man movement
- wall passes
- through balls
- cutbacks
- crosses
- switches

A striker should sometimes move away from the ball specifically to create space for another player.

That is essential.

---

# 16. OFF-BALL MOVEMENT

This needs major attention.

Players should continuously evaluate:

```text
Where should I be?
```

not merely:

```text
Where is the ball?
```

Implement:

- supporting runs
- diagonal runs
- overlap
- underlap
- checking toward ball
- running behind
- dragging defenders
- occupying half spaces
- creating width
- creating depth
- defensive recovery
- pressing runs

---

# 17. SHOOTING SYSTEM

Shooting should be expressive.

Consider:

- foot placement
- body orientation
- approach angle
- shot power
- contact point
- spin
- ball position
- player balance
- pressure
- weak foot
- fatigue

A rushed shot under pressure should feel different from a composed shot.

---

# 18. PASSING SYSTEM

Passing should account for:

- passer orientation
- passing technique
- receiver movement
- distance
- pressure
- ball speed
- surface
- intended trajectory
- foot
- player vision
- player technique

The AI should select **where the teammate will be**, not simply where they currently are.

---

# 19. ANIMATION

Do not rely exclusively on canned animations.

Blend animation based on physical state.

Players should have believable:

- acceleration
- deceleration
- turns
- body orientation
- planting
- kicking
- trapping
- heading
- jumping
- falling
- collisions
- recovery

Use procedural animation/IK where beneficial.

Feet should meet the ball convincingly.

Body orientation should correspond to movement.

---

# 20. STADIUMS

Build a substantial stadium/environment system.

I specifically want South African football environments.

Not just polished professional arenas.

Include environments inspired by:

### Professional

Large professional stadiums.

### Suburban

- school grounds
- community fields
- suburban pitches
- local football grounds

### Rural

- farm football fields
- informal grounds
- dusty/rough pitches
- rural community grounds
- improvised spectator areas

The environmental progression should feel authentic.

Different pitches should have:

- different grass quality
- dimensions
- markings
- lighting
- weathering
- surface friction
- bounce characteristics

---

# 21. SOUTH AFRICAN ATMOSPHERE

The South African environments should feel culturally alive.

Use appropriate environmental details:

- local architecture
- community spectators
- school sidelines
- informal seating
- fences
- parking areas
- local vendors
- flags
- banners
- drums
- chants
- whistles
- ambient neighbourhood sound
- distant traffic
- birds
- wind
- crowd reactions

Professional stadiums should feel completely different from a rural field.

---

# 22. CROWD SIMULATION

Crowds should react to the match.

They should respond to:

- goals
- near misses
- tackles
- controversial moments
- attacks
- saves
- corners
- free kicks
- late-game pressure

Build crowd intensity from match state.

The atmosphere should rise and fall naturally.

Avoid looping the same cheer every few seconds.

---

# 23. AUDIO

Build a layered audio system.

Layers:

```text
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
player communication
+
ball impacts
+
boots
+
net
+
post
+
grass
+
weather
+
environment
```

Use generated audio where appropriate and available public/open resources where useful.

Create variation and spatialisation.

A shot hitting the post should sound different from a normal pass.

A rural pitch should sound completely different from a major stadium.

---

# 24. WEATHER

Support:

- clear
- overcast
- rain
- heavy rain
- wet pitch
- evening
- night
- changing light

Weather should affect gameplay.

For example:

```text
wet pitch
→ altered friction
→ different ball speed
→ different stopping distance
→ different tackling behaviour
```

---

# 25. LIGHTING / RENDERING

Push the visual quality as far as the target platform allows.

Use:

- physically plausible lighting
- shadows
- ambient occlusion
- reflections where practical
- high-quality materials
- atmospheric effects
- volumetric-looking lighting
- realistic grass
- stadium lighting
- dynamic time of day

Where the target environment supports hardware ray tracing or equivalent rendering techniques, investigate using it.

Do not add expensive rendering purely because it sounds impressive.

Every graphical feature must justify its performance cost.

---

# 26. GRASS AND PITCH

The pitch should not be a flat green rectangle.

Implement visual and physical variation.

Consider:

- grass blades/material
- mowing patterns
- dirt
- worn areas
- wetness
- puddles where appropriate
- pitch degradation
- boundary lines
- realistic markings

The surface should also affect ball behaviour.

---

# 27. PLAYER VISUAL VARIETY

Players must not look cloned.

Generate meaningful variation in:

- height
- build
- skin tone
- hairstyle
- facial structure
- facial hair
- body proportions
- running style
- posture
- movement

Do not just randomise cosmetic properties.

Tie some visual/animation characteristics to player archetypes.

---

# 28. PLAYER PERSONALITY

This is important.

Players should have behavioural identities.

For example:

One midfielder might:

- always look for the progressive pass
- attempt difficult passes
- drift into space

Another might:

- recycle possession
- rarely lose the ball
- stay positionally disciplined

Another might:

- aggressively press
- make risky tackles
- constantly chase turnovers

These differences should emerge during gameplay.

---

# 29. GOALKEEPERS

Build goalkeeper AI as its own sophisticated system.

They should evaluate:

- shot trajectory
- ball speed
- attacker position
- defensive blocks
- positioning
- crosses
- through balls
- one-on-ones
- corners
- rebounds

Support:

- positioning
- anticipation
- diving
- catching
- parrying
- punching
- rushing
- distribution
- sweeping

Do not make goalkeepers omniscient.

---

# 30. MATCH OFFICIALS

Include referees and match logic.

Consider:

- fouls
- advantage
- cards
- free kicks
- penalties
- offside
- throw-ins
- corners
- goal kicks

The referee should interpret events based on context rather than simply reacting to collisions.

---

# 31. SET PIECES

Build real set-piece systems.

### Corners

- near post
- far post
- short corner
- edge-of-box
- blockers
- zonal/man marking

### Free kicks

- direct
- indirect
- cross
- short routine

### Penalties

- placement
- power
- goalkeeper anticipation

### Throw-ins

- short
- long
- movement patterns

---

# 32. MATCH CONTEXT

The AI must understand the score and time.

A team losing 1–0 in the 88th minute should not behave identically to a team winning 1–0.

Consider:

- score
- match time
- fatigue
- tactical risk
- cards
- substitutions
- opponent threat
- importance of possession

Late-match behaviour should emerge naturally.

---

# 33. SUBSTITUTIONS

Managers should be able to respond to the match.

AI managers can consider:

- fatigue
- tactical weaknesses
- cards
- injuries
- score
- opponent behaviour
- formation changes

---

# 34. GAME MODES

Build the architecture so it can support:

### Quick Match

Immediately playable.

### Exhibition

Choose teams/settings.

### Career/Season architecture

Even if the complete career system comes later, ensure the simulation architecture does not prevent it.

### Training

Specific drills for:

- passing
- shooting
- defending
- set pieces
- dribbling

---

# 35. CAMERA SYSTEM

Create multiple useful cameras:

- broadcast
- tactical
- player-follow
- close action
- replay
- free camera if appropriate

The default camera must make football readable.

Do not sacrifice gameplay clarity for cinematic presentation.

---

# 36. REPLAY SYSTEM

Record enough simulation state to allow replays.

Potentially capture:

- player positions
- ball state
- camera state
- events
- important timestamps

Allow slow-motion replay.

---

# 37. PERFORMANCE ARCHITECTURE

This is going to be computationally expensive.

Design accordingly.

Use:

- fixed timestep simulation where appropriate
- interpolation
- spatial partitioning
- level-of-detail AI
- AI update frequencies
- batched calculations
- object pooling
- efficient collision detection
- animation LOD
- rendering LOD
- culling

Do not run every expensive AI calculation every render frame if unnecessary.

Separate:

```text
simulation tick
render frame
animation update
audio update
```

where appropriate.

---

# 38. AI COMPUTATIONAL BUDGET

Create different levels of intelligence depending on relevance.

For example:

### Immediate interaction zone

Very high-frequency reasoning.

### Nearby players

High-frequency tactical reasoning.

### Distant players

Lower-frequency tactical updates.

But maintain continuity.

The goal is:

> **high intelligence where it matters, efficient simulation everywhere else.**

---

# 39. NO FAKE DIFFICULTY

Do not cheat.

Do not secretly:

- increase opponent speed
- decrease player control
- manipulate ball physics
- change shot probability
- teleport defenders
- magically improve AI

Difficulty should come from actual football intelligence.

---

# 40. EMERGENT FOOTBALL

This is the ultimate objective.

I want sequences like:

```text
CB receives ball
↓
press arrives
↓
DM drops
↓
CB passes into DM
↓
DM turns under pressure
↓
RW comes inside
↓
RB overlaps
↓
DM switches play
↓
RB receives
↓
LB opposition shifts
↓
RW attacks space
↓
RB crosses
↓
CB clears
↓
midfielder wins second ball
↓
counterattack
```

Nobody should have to script this exact sequence.

It should emerge from the systems.

---

# 41. TESTING

Do not stop at "the game launches."

Create automated and simulation tests for:

### Physics

- ball trajectory
- bounce
- spin
- collision
- friction

### AI

- player positioning
- passing decisions
- defensive behaviour
- formation integrity
- transitions
- marking
- pressing

### Gameplay

- shooting
- passing
- tackling
- set pieces
- goalkeepers
- offside
- fouls

### Performance

- 22-player match
- crowd
- stadium
- audio
- AI load
- mobile performance

### Mobile

Test:

- touch input
- different aspect ratios
- orientation
- safe areas
- memory
- thermal/performance degradation
- low-end fallback

---

# 42. BUILD A SIMULATION TEST LAB

This is strongly encouraged.

Create a developer-only environment where you can run scenarios such as:

```text
2v1 attack
3v2 counterattack
high press
low block
corner
penalty
one-on-one
cross
through ball
long shot
defensive transition
late-game chase
wet pitch
fatigued team
```

Allow the simulation to run thousands of iterations.

Collect statistics.

Look for pathological behaviour.

Examples:

- defenders always chase ball
- attackers bunch together
- midfield disappears
- excessive long balls
- unrealistic pass completion
- unrealistic shooting
- players occupying same space
- goalkeeper leaving goal constantly
- excessive tackling
- no pressing
- excessive pressing

Fix systemic problems rather than patching individual examples.

---

# 43. DEBUG VISUALISATION

Create developer overlays for:

- player perception
- passing lanes
- target positions
- tactical zones
- marking assignments
- pressure
- predicted ball trajectory
- AI decisions
- player state
- team shape
- fatigue
- velocity
- acceleration

This will make the simulation dramatically easier to develop.

---

# 44. DATA-DRIVEN ARCHITECTURE

Do not hardcode player behaviour.

Create data structures for:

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
```

Make the simulation extensible.

---

# 45. CODE QUALITY

Treat this as serious engineering.

Use:

- strong typing where available
- clear domain boundaries
- deterministic simulation where practical
- reproducible bugs
- unit tests
- integration tests
- simulation tests
- performance profiling
- meaningful logging

Avoid giant monolithic game files.

Avoid magic numbers.

Avoid hidden global state.

Avoid duplicated logic.

---

# 46. ITERATIVE DEVELOPMENT

Do not attempt to build every feature simultaneously.

Build in vertical slices.

Suggested order:

### Phase 1

Core simulation:

```text
pitch
+
players
+
ball
+
physics
+
basic movement
```

### Phase 2

```text
passing
+
shooting
+
ball control
+
player collision
```

### Phase 3

```text
individual AI
+
perception
+
decision making
```

### Phase 4

```text
team AI
+
tactics
+
formations
```

### Phase 5

```text
advanced football behaviour
+
transitions
+
pressing
+
off-ball movement
```

### Phase 6

```text
animation
+
stadiums
+
crowds
+
audio
```

### Phase 7

```text
mobile controls
+
optimization
+
polish
```

But adapt this order to the existing architecture if the repository already has substantial functionality.

---

# 47. USE SPECIALIST AGENTS WHEN BENEFICIAL

You have access to powerful agentic tooling.

Use parallel/specialist agents where it genuinely improves the result.

Potential specialists:

### Physics specialist

Ball/player physics and collision.

### Football AI specialist

Decision-making, tactics, positioning.

### Gameplay specialist

Controls, passing, shooting, defending.

### Rendering specialist

Lighting, materials, stadiums, performance.

### Animation specialist

IK, locomotion, transitions.

### Audio specialist

Crowd, stadium and environmental audio.

### QA specialist

Simulation testing and regression testing.

### Mobile optimization specialist

Touch input, memory, FPS and thermal behaviour.

Do not spawn agents simply for the sake of spawning agents.

Use them when the work can be meaningfully parallelised or requires specialised investigation.

---

# 48. SELF-CRITIQUE LOOP

After each major subsystem:

1. Implement.
2. Test.
3. Observe.
4. Stress test.
5. Find unrealistic behaviour.
6. Identify the underlying systemic cause.
7. Fix it.
8. Test again.

Do not accept:

> "It works."

Ask:

> "Does it behave like football?"

That is the actual quality bar.

---

# 49. REALISM AUDIT

Once the major systems are working, perform a dedicated realism audit.

Watch complete matches.

Do not just test isolated features.

Look for:

- robotic movement
- unrealistic spacing
- repetitive decisions
- excessive perfect passes
- impossible acceleration
- unrealistic ball physics
- predictable attacks
- defenders behaving like magnets
- attackers ignoring space
- goalkeepers behaving unnaturally
- unrealistic transitions
- unnatural animations
- repetitive crowd audio
- unrealistic match tempo

Then fix the underlying systems.

---

# 50. FINAL QUALITY BAR

I don't want:

> "a game that technically contains football mechanics."

I want:

> **a football simulation where the mechanics produce football.**

When I watch a match, I should be able to see:

- tactical ideas
- individual player personalities
- mistakes
- improvisation
- pressure
- momentum
- space creation
- defensive organisation
- beautiful passing
- intelligent movement
- unpredictable rebounds
- curved shots
- physical duels
- fatigue
- changing match states
- crowd reactions
- atmosphere

And when I take control of a player, I should feel that I am controlling an actual footballer with:

- weight
- inertia
- momentum
- technique
- limitations
- intelligence
- physicality

rather than moving a videogame avatar around a pitch.

---

# MOST IMPORTANT INSTRUCTION

**Do not rush.**

Before coding, understand the architecture.

Before replacing something, determine whether it needs replacing.

Before declaring something finished, test it.

Before accepting AI behaviour, watch it under many different situations.

Before adding visual polish, make sure the underlying football simulation is sound.

Use the resources available to you aggressively and intelligently.

Search documentation, inspect existing implementations, study relevant open-source approaches, reuse strong existing code where appropriate, and build upon the repository rather than unnecessarily starting over.

You are not constrained to the simplest implementation.

You are expected to find the **best technically reasonable implementation available within the project's actual platform and performance constraints.**

If something can be substantially improved, improve it.

If an architectural decision will prevent the simulator from reaching the desired level of realism, address it early rather than building more systems on top of a weak foundation.

And critically:

**Do not just tell me what you would do. Actually inspect the codebase, implement the systems, run the tests, run the simulator, diagnose failures, iterate, and leave the repository in a working state.**

The final result should be a **playable, mobile-first, simulation-driven football game**, not a concept, mockup, prototype screen, or technical demonstration.
