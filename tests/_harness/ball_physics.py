"""Deterministic reference ball-physics model used by the ball test suite.

This is NOT the engine implementation. It is the numerical *contract* the
engine's ball simulation must match within tolerance:

* stratified (RK4) integration of the coupled translational/rotational state
* aerodynamic drag that depends on the spin-carved Magnus force
** (drag resolved along the ball's velocity direction so spinning with no
**        forward motion cannot create speed -> satisfies BALL-PHY-006)
* ground contact via the Surface parameters (roll friction, restitution,
**        deterministic roughness perturbation)
* goal-line / crossbar boundaries for shot-outcome classification

The exact algorithms here are documented in docs/TEST_PLAN.md; an engine
implementation using a different integration scheme must still satisfy the
same tolerances for these fixtures.
"""

from __future__ import annotations

import math

from tests._harness.constants import (
    AIR_DENSITY,
    BALL_DRAG_COEF,
    BALL_MASS,
    BALL_RADIUS,
    DEFAULT_SURFACE,
    Field,
    GRAVITY,
    MAGNUS_COEF,
    SURFACES,
)
from tests._harness.vec import Vec3


class BallState:
    """Position (m), velocity (m/s) and angular velocity (rad/s)."""

    def __init__(self, pos: Vec3, vel: Vec3, angular: Vec3 | None = None):
        self.pos = pos
        self.vel = vel
        self.angular = angular if angular is not None else Vec3(0.0, 0.0, 0.0)

    def clone(self) -> "BallState":
        return BallState(self.pos, self.vel, self.angular)

    # -- core S.E. terms -----------------------------------------------------
    @staticmethod
    def cross_section() -> float:
        return math.pi * BALL_RADIUS * BALL_RADIUS

    def velocity_heading(self) -> Vec3:
        speed = self.vel.length()
        if speed == 0.0:
            return Vec3(0.0, 0.0, 0.0)
        return self.vel / speed

    def magnus_force(self) -> Vec3:
        """F = k * (omega x v) with a direction-safe scale.

        Angular velocity only produces force when combined with velocity,
        which guarantees a stationary spinning ball experiences no net
        external force (no self-acceleration from spin alone).
        """
        if self.angular.length() == 0.0 or self.vel.length() == 0.0:
            return Vec3(0.0, 0.0, 0.0)
        return self.angular.cross(self.vel) * MAGNUS_COEF

    def forces(self) -> Vec3:
        """Total external force excluding ground contact (already projected
        onto the drag/magnus axes)."""
        heading = self.velocity_heading()
        speed = self.vel.length()
        area = self.cross_section()
        drag = heading * (-0.5 * AIR_DENSITY * BALL_DRAG_COEF * area * speed * speed)
        return drag + self.magnus_force()

    def _derivatives(self):
        acceleration = self.forces() / BALL_MASS + Vec3(0.0, 0.0, -GRAVITY)
        return self.vel, acceleration

    def integrate(self, dt: float, surface_name: str = DEFAULT_SURFACE) -> "BallState":
        """Stratified RK4 integration for dt seconds, then ground response."""
        dt = float(dt)
        if dt <= 0.0:
            raise ValueError("timestep must be positive")

        # -- RK4 -------------------------------------------------------------
        def deriv(state: BallState):
            return state._derivatives()

        k1v, k1a = deriv(self)
        s2 = self.clone()
        s2.pos = self.pos + k1v * (dt / 2.0)
        s2.vel = self.vel + k1a * (dt / 2.0)
        k2v, k2a = deriv(s2)
        s3 = self.clone()
        s3.pos = self.pos + k2v * (dt / 2.0)
        s3.vel = self.vel + k2a * (dt / 2.0)
        k3v, k3a = deriv(s3)
        s4 = self.clone()
        s4.pos = self.pos + k3v * dt
        s4.vel = self.vel + k3a * dt
        k4v, k4a = deriv(s4)

        new_pos = self.pos + (k1v + k2v * 2.0 + k3v * 2.0 + k4v) * (dt / 6.0)
        new_vel = self.vel + (k1a + k2a * 2.0 + k3a * 2.0 + k4a) * (dt / 6.0)

        # -- angular velocity damping (spin decay in air) --------------------
        spin_decay = 0.15  # fraction/sec
        new_angular = self.angular * (1.0 - spin_decay * dt)

        result = BallState(new_pos, new_vel, new_angular)
        return result._ground_response(surface_name)

    def _ground_response(self, surface_name: str) -> "BallState":
        """Handle contact with, and rolling on, the pitch plane z == radius."""
        surface = SURFACES[surface_name]
        pos = self.pos
        vel = self.vel

        if pos.z <= BALL_RADIUS and vel.z <= 0.0:
            # Deterministic roughness perturbation (scaled by impact speed).
            impact_speed = vel.length()
            bounce_vz = -vel.z * surface.restitution
            roughness_jitter = surface.roughness * impact_speed * 0.02
            bounce_vz += roughness_jitter
            # Below a small impact threshold the contact is inelastic and the
            # ball settles (no perpetual micro-bouncing).
            if abs(vel.z) < 0.4:
                bounce_vz = 0.0
            rebound_vz = max(bounce_vz, 0.0)  # no downward re-entry impulse

            # Rolling friction decelerates horizontal motion proportionally.
            horizontal = Vec3(vel.x, vel.y, 0.0)
            hspeed = horizontal.length()
            if hspeed > 0.0:
                new_hspeed = max(hspeed * (1.0 - surface.friction * 0.18), 0.0)
                horizontal = horizontal / hspeed * new_hspeed
            pos = Vec3(pos.x, pos.y, BALL_RADIUS)
            vel = Vec3(horizontal.x, horizontal.y, rebound_vz)
        return BallState(pos, vel, self.angular)

    def is_in_goal(self) -> bool:
        """True if the ball is inside a goal mouth (used for outcome text)."""
        p = self.pos
        return (
            (abs(p.x) >= Field.length / 2.0)
            and abs(p.y) <= Field.goal_width / 2.0
            and p.z <= Field.goal_height
        )


def default_ball(pos: "Vec3 | None" = None) -> BallState:
    """Ball at rest on the centre spot (or given position), on the ground."""
    p = pos if pos is not None else Vec3(0.0, 0.0, BALL_RADIUS)
    return BallState(p, Vec3(0.0, 0.0, 0.0))
