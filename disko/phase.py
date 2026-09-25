"""Football phase model (Spec §22) — the team state machine that makes
transitions *explicit* instead of emergent guesswork.

Phases: BUILD-UP, PROGRESSION, FINAL_THIRD, LOSS_OF_POSSESSION,
COUNTERPRESS, DEFENSIVE_TRANSITION, LOW_BLOCK, HIGH_PRESS, COUNTERATTACK,
SET_PIECE — exactly the Spec §22 enumeration.

A phase is a *policy object*: it configures line height, width, compactness,
tempo, risk, and pressing so positioning, decisions, movement and defensive
priorities all change when the phase changes (Spec §22 "the active phase
influences …"). Transitions are bonus-free and hazard-consistent — the engine
never manufactures match results.

Grounding (recorded in docs/GAME_INTELLIGENCE_RESEARCH.md):
  * counterpress window      ~5 s  (Guardiola 5s rule; regained-in-5s studies)
  * counterattack window     8-12 s (focus on first 5 s: regain -> forward
    pass -> runners -> early strike)
  * defensive transition     ~12 s window to decide press-vs-recover
  * compactness              25-35 m horizontal, ~10-15 m vertical line gaps
"""
from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Phase enumeration + policies
# ---------------------------------------------------------------------------
BUILD_UP = "build-up"
PROGRESSION = "progression"
FINAL_THIRD = "final third"
LOSS_OF_POSSESSION = "loss of possession"
COUNTERPRESS = "counterpress"
DEFENSIVE_TRANSITION = "defensive transition"
LOW_BLOCK = "low block"
HIGH_PRESS = "high press"
COUNTERATTACK = "counterattack"
SET_PIECE = "set piece"

PHASES = (BUILD_UP, PROGRESSION, FINAL_THIRD, LOSS_OF_POSSESSION,
          COUNTERPRESS, DEFENSIVE_TRANSITION, LOW_BLOCK, HIGH_PRESS,
          COUNTERATTACK, SET_PIECE)

# possession/half/urgency entering any phase (context, not a boost)
_PHASE_POLICY_DEF = dict(
    risk=(0.0, 1.0), tempo=(0.0, 1.0), width=(0.0, 1.0),
    depth=(0.0, 1.0), pressing=(0.0, 1.0), line_height=(0.0, 1.0),
    posture="neutral",
)

PHASE_POLICIES: "dict[str, dict]" = {
    BUILD_UP:       dict(_PHASE_POLICY_DEF, risk=0.15, tempo=0.30, width=0.80,
                         depth=0.55, pressing=0.25, line_height=0.45,
                         posture="settled"),
    PROGRESSION:    dict(_PHASE_POLICY_DEF, risk=0.45, tempo=0.55, width=0.70,
                         depth=0.60, pressing=0.30, line_height=0.55,
                         posture="settled"),
    FINAL_THIRD:    dict(_PHASE_POLICY_DEF, risk=0.70, tempo=0.60, width=0.75,
                         depth=0.70, pressing=0.40, line_height=0.70,
                         posture="settled"),
    LOSS_OF_POSSESSION: dict(_PHASE_POLICY_DEF, risk=0.30, tempo=0.75,
                         width=0.55, depth=0.45, pressing=0.75,
                         line_height=0.60, posture="neg-transition"),
    COUNTERPRESS:   dict(_PHASE_POLICY_DEF, risk=0.60, tempo=0.90, width=0.45,
                         depth=0.40, pressing=0.95, line_height=0.80,
                         posture="neg-transition"),
    DEFENSIVE_TRANSITION: dict(_PHASE_POLICY_DEF, risk=0.20, tempo=0.80,
                         width=0.45, depth=0.45, pressing=0.55,
                         line_height=0.55, posture="neg-transition"),
    LOW_BLOCK:      dict(_PHASE_POLICY_DEF, risk=0.10, tempo=0.20, width=0.35,
                         depth=0.30, pressing=0.15, line_height=0.28,
                         posture="defensive"),
    HIGH_PRESS:     dict(_PHASE_POLICY_DEF, risk=0.50, tempo=0.85, width=0.55,
                         depth=0.50, pressing=0.90, line_height=0.85,
                         posture="defensive"),
    COUNTERATTACK:  dict(_PHASE_POLICY_DEF, risk=0.85, tempo=1.00, width=0.90,
                         depth=0.75, pressing=0.20, line_height=0.55,
                         posture="positive-transition"),
    SET_PIECE:      dict(_PHASE_POLICY_DEF, risk=0.55, tempo=0.60, width=0.70,
                         depth=0.65, pressing=0.40, line_height=0.65,
                         posture="settled"),
}


# ---------------------------------------------------------------------------
# Optional transition triggers discovered from observation (bad touch, back
# pass, receiver facing own goal, sideways pass, isolated receiver, slow pass)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class TransitionOracle:
    """Immutable piece of evidence about the last action / ball state."""

    possession_team: str             # who has the ball: 'home' | 'away' | None
    ball_x: float = 0.0             # ball x (attacking half > 0 for home)
    back_pass: bool = False         # pass travelled toward the passer's own goal
    sideways_pass: bool = False     # pass travelled across, little forward gain
    bad_touch: bool = False         # receiver's touch got away from them
    facing_own_goal: bool = False   # receiver is facing the wrong way
    isolated: bool = False          # carrier has no near passing option
    slow_pass: bool = False         # pass was under-hit
    press_intensity: float = 0.6    # team's configured pressing intensity


# ---------------------------------------------------------------------------
# The machine
# ---------------------------------------------------------------------------
class PhaseMachine:
    """Tracks team phase and decays transition windows by the sim clock."""

    WINDOWS = {
        COUNTERPRESS: 5.0,
        DEFENSIVE_TRANSITION: 12.0,
        COUNTERATTACK: 12.0,   # 8-12 s window; first 5 s are the critical slice
        LOSS_OF_POSSESSION: 3.0,
    }

    def __init__(self) -> None:
        self._phase = BUILD_UP
        self.window_remaining: "dict[str, float]" = {}
        self._possession: "str | None" = None

    # -- state ----------------------------------------------------------
    @property
    def phase(self) -> str:
        return self._phase

    @property
    def possession(self) -> "str | None":
        return self._possession

    def set_phase(self, phase: str, window: "float | None" = None) -> None:
        if phase not in PHASES:
            raise ValueError(f"unknown phase {phase!r}")
        self._phase = phase
        if window is not None:
            self.window_remaining[phase] = window
        elif phase in self.WINDOWS:
            self.window_remaining[phase] = self.WINDOWS[phase]

    def tick(self, dt: float) -> None:
        """Count down active transition windows; expired windows leave no
        residue (the machine cannot cling to a dead counter-press)."""
        for k in list(self.window_remaining):
            self.window_remaining[k] -= dt
            if self.window_remaining[k] <= 0.0:
                del self.window_remaining[k]
                if self._phase == k:
                    # window closed: settle into a longer-run policy
                    if k in (COUNTERPRESS, LOSS_OF_POSSESSION, DEFENSIVE_TRANSITION):
                        self._phase = BUILD_UP if self._possession else LOW_BLOCK
                    elif k == COUNTERATTACK:
                        self._phase = FINAL_THIRD if self._possession else BUILD_UP

    def evaluate(self, ball_x: float, attacking_right: bool) -> str:
        """Choose the phase from ball position alone (no hidden momentum).

        This is the *positional* core the Tactics layer layers on top of.
        """
        rel = ball_x if attacking_right else -ball_x
        third_off = 52.5 * 0.55          # ~29 m into our half
        if rel > 30.0:
            return FINAL_THIRD
        if rel > 8.0:
            return PROGRESSION
        if rel < -third_off:
            return LOW_BLOCK
        return BUILD_UP

    # -- transitions ----------------------------------------------------
    def on_possession_change(self, new_team: "str | None", oracle: "TransitionOracle | None",
                             position_advantage: float = 0.5) -> None:
        """React to a turnover: set loss-of-possession + press-or-recover.

        position_advantage is recomputed 2 s after regain from the real
        speed & 10 m-outnumbers the losing team had (Bundesliga counterpress
        study features); it is never a fixed table.
        """
        losing = self._possession
        self._possession = new_team
        if new_team is None:
            self.set_phase(BUILD_UP)
            return
        if losing is not None and losing != new_team:
            self.set_phase(LOSS_OF_POSSESSION)
            if self._counterpress(new_team, oracle, position_advantage):
                self.set_phase(COUNTERPRESS)
            else:
                self.set_phase(DEFENSIVE_TRANSITION, window=12.0)

    @staticmethod
    def _counterpress(candidate_team: str, oracle: "TransitionOracle | None",
                      position_advantage: float) -> bool:
        """Counterpress only when a trigger fires AND the team is set up for
        it (numbers near the ball + configured intensity)."""
        if oracle is None:
            return False
        trigger = (oracle.back_pass or oracle.bad_touch
                   or oracle.facing_own_goal or oracle.sideways_pass
                   or oracle.isolated or oracle.slow_pass)
        numbers = position_advantage >= 0.6
        return bool(trigger and oracle.press_intensity >= 0.5 and numbers)

    def on_ball_carried(self, distance_from_own_goal: float) -> str:
        """A fast rebuild after an in-possession win: if the carrier is
        already beyond halfway with runners ahead, this IS a counterattack
        (8-12 s window), not a patient build-up."""
        if distance_from_own_goal > 60.0:  # already near the front of midfield
            self.set_phase(COUNTERATTACK)
        return self._phase

    # -- probes ---------------------------------------------------------
    def policy(self, phase: "str | None" = None) -> dict:
        return PHASE_POLICIES[phase or self._phase]

    def has_phase(self, phase: str) -> bool:
        return phase in PHASES

    def distinct_policies(self) -> bool:
        keys = ("risk", "tempo", "width", "depth", "pressing")
        pairs = [(a, b) for a in (LOW_BLOCK, HIGH_PRESS, FINAL_THIRD)
                 for b in (LOW_BLOCK, HIGH_PRESS, FINAL_THIRD) if a < b]
        return all(any(PHASE_POLICIES[a][k] != PHASE_POLICIES[b][k] for k in keys)
                   for a, b in pairs)

    def transition_via_turnover(self, back_pass=True, press_intensity=0.8,
                                advantage=0.8) -> str:
        """Probe: a back-pass turnover under a high-intensity setup must land
        in COUNTERPRESS (Tactics.counterpress_trigger)."""
        self._possession = "home"
        oracle = TransitionOracle(possession_team="home", back_pass=back_pass,
                                  press_intensity=press_intensity)
        self.on_possession_change("away", oracle, advantage)
        return self._phase

    def expire_windows(self, seconds: float) -> None:
        for _ in range(int(seconds * 10)):
            self.tick(0.1)
