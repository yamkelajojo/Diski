"""Goal kicks & behaviour during them (Spec §32, §33; brief: "goal kicks and
player behavior during them per match scenario").

Grounded in the researched goal-kick data (MyGamePlan / The Athletic /
American Soccer Analysis, recorded in this session's research):

  * SHORT GKs create more shots (~5-8% vs 1-2%) and more final-third entries
    (~24-32% vs 23-28%) BUT carry a dangerous-turnover risk near YOUR OWN goal;
  * LONG GKs are territory-safe (their give-away lives near half-way);
  * MID-RANGE is the least efficient band;
  * the modern trend is toward MORE short goal kicks.

So: risk and reward are asymmetric and LOCALISED, and the behaviour during the
kick (defenders split, short receivers show, the press responds via the phase
machine) follows the match scenario (score, minute) — never a fixed teleport.
"""
from __future__ import annotations

from dataclasses import dataclass

from disko.constants import Field
from disko.vec3 import Vec3


def short_goalkick_mean(kind: str = "final_third") -> float:
    """The researched entry-rate for a given outcome after a short GK."""
    table = {
        "shot": 0.065,           # 5-8%
        "final_third": 0.28,     # 24-32%
        "turnover": 0.11,
    }
    return table.get(kind, 0.0)


def short_risk_turnover(distance_from_goal: float) -> float:
    """Turnover probability of a short GK at `distance_from_goal` — the
    danger is concentrated INSIDE/around the box (the researched "dangerous
    turnover near your own goal")."""
    if distance_from_goal > 40.0:
        return 0.01
    if distance_from_goal > 25.0:
        return 0.04
    return 0.16 * (1.0 - distance_from_goal / 25.0) + 0.05


def territory_penalty() -> dict:
    """Where a give-away lands for each strategy (the researched asymmetry)."""
    return {
        "short_danger": 0.16,        # near-own-goal giveaway risk
        "long_hoof_danger": 0.15,    # giveaway lands at half-way (low danger)
        "mid_danger": 0.12,
    }


@dataclass
class GoalKickPlan:
    strategy: str
    efficiency: float = 0.0
    priority: float = 0.0
    ball_pos: "Vec3 | None" = None
    receiver_instructions: "list[str] | None" = None
    receiver_positions: "dict[str, Vec3] | None" = None
    defender_split: bool = False

    _EFFICIENCY = {"short": 0.35, "long": 0.30, "mid": 0.22}

    def __post_init__(self):
        self.efficiency = self._EFFICIENCY.get(self.strategy, self.efficiency)


def _rng(seed: int) -> float:
    x = (int(seed) ^ 0x9E3779B97F4A7C15) & ((1 << 64) - 1) or 1
    x = (x * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
    return (x >> 11) / float(1 << 53)


def take_goal_kick(seed: int = 0, team_attacking_right: bool = True,
                   score_diff: float = 0.0, minute: float = 30.0,
                   strategy: "str | None" = None) -> GoalKickPlan:
    """Plan a goal kick (strategy + ball placement + player behaviour) from
    the match scenario. `strategy` forces a scenario; otherwise the engine's
    draw decides short vs long (mid is the discounted fallback)."""
    r = _rng(seed)
    sign = 1.0 if team_attacking_right else -1.0
    goal_x = -Field.length / 2 if team_attacking_right else Field.length / 2

    if strategy is None:
        # modern bias toward short when playing out is viable; chasing late
        # teams build short for the higher reward
        chase = score_diff < 0.0 and minute >= 70.0
        p_short = 0.62 if chase else 0.45
        strategy = "short" if r < p_short else "long"

    efficiency = {"short": 0.35, "long": 0.30, "mid": 0.22}[strategy]

    if strategy == "short":
        ball_pos = Vec3(goal_x + sign * 6.0, 0.0, 0.0)
        receiver_instructions = ["show_short", "split_wide", "play_out"]
        receiver_positions = {
            "fb": Vec3(goal_x + sign * 14.0, -12.0, 0.0),
            "cb": Vec3(goal_x + sign * 12.0, 4.0, 0.0),
            "dm": Vec3(goal_x + sign * 20.0, 0.0, 0.0),
        }
        defender_split = True
    else:
        ball_pos = Vec3(goal_x + sign * 8.0, 0.0, 0.0)
        receiver_instructions = ["target_deep", "compact_block"]
        receiver_positions = {"tm": Vec3(0.0, 8.0, 0.0), "fw": Vec3(sign * 30.0, -6.0, 0.0)}
        defender_split = False

    priority = round(0.3 + 0.4 * efficiency + 0.3 * r, 3)
    return GoalKickPlan(strategy=strategy, efficiency=efficiency,
                        priority=priority, ball_pos=ball_pos,
                        receiver_instructions=receiver_instructions,
                        receiver_positions=receiver_positions,
                        defender_split=defender_split)
