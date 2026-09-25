"""Tiny statistics helpers used by scenario / pathology tests."""

from __future__ import annotations

import math


def mean(values) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def rms(values) -> float:
    """Root mean square of an iterable."""
    if not values:
        return 0.0
    return math.sqrt(sum(v * v for v in values) / len(values))


def mu_sigma(values) -> tuple:
    """Return (mean, standard_deviation) of an iterable."""
    m = mean(values)
    if len(values) < 2:
        return m, 0.0
    var = sum((v - m) ** 2 for v in values) / (len(values) - 1)
    return m, math.sqrt(var)
