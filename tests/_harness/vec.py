"""Minimal immutable 3-vector with the operations the harness needs."""

from __future__ import annotations

import math


class Vec3:
    """Immutable 3D vector. Coordinates follow the engine convention:

    x : length direction along the pitch from the centre (home->away positive)
    y : width direction across the pitch (centre line positive to the right)
    z : height above the pitch surface (up positive)
    """

    __slots__ = ("_x", "_y", "_z")

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0):
        object.__setattr__(self, "_x", float(x))
        object.__setattr__(self, "_y", float(y))
        object.__setattr__(self, "_z", float(z))

    @property
    def x(self) -> float:
        return self._x

    @property
    def y(self) -> float:
        return self._y

    @property
    def z(self) -> float:
        return self._z

    # -- arithmetic ----------------------------------------------------------
    def __add__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> "Vec3":
        return Vec3(self.x * scalar, self.y * scalar, self.z * scalar)

    __rmul__ = __mul__

    def __truediv__(self, scalar: float) -> "Vec3":
        return Vec3(self.x / scalar, self.y / scalar, self.z / scalar)

    def __neg__(self) -> "Vec3":
        return Vec3(-self.x, -self.y, -self.z)

    # -- products ------------------------------------------------------------
    def dot(self, other: "Vec3") -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: "Vec3") -> "Vec3":
        return Vec3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    # -- norms ---------------------------------------------------------------
    def length_sq(self) -> float:
        return self.dot(self)

    def length(self) -> float:
        return math.sqrt(self.length_sq())

    def distance(self, other: "Vec3") -> float:
        return (self - other).length()

    def normalized(self) -> "Vec3":
        length = self.length()
        if length == 0.0:
            return Vec3(0.0, 0.0, 0.0)
        return self / length

    # -- helpers -------------------------------------------------------------
    def horizontal(self) -> "Vec3":
        """Project onto the pitch plane (drop height)."""
        return Vec3(self.x, self.y, 0.0)

    def horizontal_speed(self) -> float:
        return math.hypot(self.x, self.y)

    def tuple(self) -> tuple:
        return (self.x, self.y, self.z)

    # -- value semantics -----------------------------------------------------
    def __eq__(self, other) -> bool:
        if isinstance(other, Vec3):
            return self.x == other.x and self.y == other.y and self.z == other.z
        return NotImplemented

    def __hash__(self) -> int:
        return hash((self.x, self.y, self.z))

    def __repr__(self) -> str:  # pragma: no cover - debug only
        return f"Vec3({self.x!r}, {self.y!r}, {self.z!r})"
