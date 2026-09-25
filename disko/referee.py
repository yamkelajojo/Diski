"""Referee & match law (Spec §32, OFFSIDE-001, FOUL-001).

Offside is pure geometry off the real positions (the second-last opponent
line, the receiver position, and whether they are involved and ahead at the
moment of the pass).

Fouls are *context/event classification*, not collision magnitude alone:
the same contact is a clean tackle, a foul, or a card depending on what
happened (studs vs. ball-first, reckless/late, the area of the pitch, the
attacker relationship).
"""
from __future__ import annotations

from disko.constants import Field
from disko.vec3 import Vec3


# ---------------------------------------------------------------------------
# Offside geometry
# ---------------------------------------------------------------------------
def second_last_defender_x(defenders: "list[Vec3]", goal_x: float,
                           attacking_right: bool) -> float:
    """The offside line = the second-last opponent (keeper usually the last).
    The x of the second-deepest defender measured from the goal line."""
    if not defenders:
        return -Field.length  # nobody at all: the line is the goal line
    # depth toward the goal the attacker is attacking (higher = deeper)
    key = (lambda p: p.x) if attacking_right else (lambda p: -p.x)
    ordered = sorted(defenders, key=key, reverse=True)
    if len(ordered) < 2:
        return key(ordered[0])
    return key(ordered[1])


def between(offender: Vec3, line_x: float, attacking_right: bool) -> bool:
    """Is the player beyond (closer to goal than) the offside line?"""
    rel = offender.x if attacking_right else -offender.x
    return rel > line_x


def is_offside(attacker: Vec3, defenders: "list[Vec3]", goal_x: float,
               attacking_right: bool, ball_x: float, involved: bool = True) -> bool:
    """OFFSIDE-001: attacker is ahead of the second-last defender AND ahead
    of the ball, and involved in play. A player level or behind is onside."""
    line = second_last_defender_x(defenders, goal_x, attacking_right)
    ahead_of_line = between(attacker, line, attacking_right)
    ball_rel = ball_x if attacking_right else -ball_x
    attacker_rel = attacker.x if attacking_right else -attacker.x
    return bool(involved and ahead_of_line and attacker_rel > ball_rel + 0.01)


def offside_result(home_positions: "dict[str, Vec3]", away_positions: "dict[str, Vec3]",
                   ball: Vec3, passer_team: str, receiver_id: str) -> bool:
    """Fixture-driven result: build the two teams' position maps, point at
    the passer and receiver, and get the ruling."""
    if passer_team == "home":
        attacker = home_positions[receiver_id]
        defenders = list(away_positions.values())
        goal_x, right = -Field.length / 2, True
    else:
        attacker = away_positions[receiver_id]
        defenders = list(home_positions.values())
        goal_x, right = Field.length / 2, False
    return is_offside(attacker, defenders, goal_x, right, ball.x, involved=True)


# ---------------------------------------------------------------------------
# Foul classification (context, not impulse magnitude)
# ---------------------------------------------------------------------------
FOUL_CLEAN = "clean"
FOUL_WIN = "foul"
FOUL_CARD = "yellow_card"
FOUL_RED = "red_card"
FOUL_NONE = "no_foul"

OUTCOMES = (FOUL_NONE, FOUL_WIN, FOUL_CARD, FOUL_RED, FOUL_CLEAN)


def classify_contact(ball_first: bool, studs_up: bool, reckless: bool,
                     from_behind: bool, denier: bool, area: str,
                     ball_won: bool = False) -> str:
    """FOUL-001: referee decision depends on event classification, not
    collision alone. The same force can be clean or punished."""
    # a legitimate challenge that wins the ball first and is under control
    if ball_first and not studs_up and not reckless and not from_behind:
        return FOUL_CLEAN if ball_won else FOUL_WIN
    if studs_up and (reckless or from_behind):
        return FOUL_RED
    if from_behind or reckless:
        return FOUL_CARD
    if denier and area == "penalty_area":
        return FOUL_RED  # denial of obvious goal-scoring opportunity
    if denier:
        return FOUL_CARD
    return FOUL_WIN  # barely a foul, no card


def contact_event(force: float, ball_won: bool, context: "dict | None" = None) -> str:
    """A full referee ruling from a collision + context. Two identical forces
    must be able to diverge purely from context (FOUL-001)."""
    ctx = context or {}
    ball_first = bool(ctx.get("ball_first", ball_won))
    studs_up = bool(ctx.get("studs_up", False))
    reckless = bool(ctx.get("reckless", False) or force > 900.0)
    from_behind = bool(ctx.get("from_behind", False))
    denier = bool(ctx.get("denier", False))
    area = ctx.get("area", "midfield")
    return classify_contact(ball_first, studs_up, reckless, from_behind,
                            denier, area, ball_won=ball_won)
