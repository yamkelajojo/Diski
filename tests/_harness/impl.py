"""Helpers for the test-first "serving" contract tests.

Disko is developed test-first: every requirement is encoded as an executable
test BEFORE the implementation exists. Tests in that state are marked
``@pytest.mark.serving`` and call :func:`require` with the symbol the future
implementation must provide.

As soon as the engine implementation package (``tests/_impl``) is created and
exposes the named symbol, these tests light up automatically — no test edits
needed to promote them from "serving" to "active".
"""
from __future__ import annotations

import importlib
from pathlib import Path

import pytest

# The package the engine implementation will live in during the vertical-slice
# build phases. Keeping it under ``tests/_impl`` lets the implementation be
# developed and exercised through the same portable pytest harness on Windows.
IMPLEMENTATION_PACKAGE = "tests._impl"

ROOT = Path(__file__).resolve().parents[2]


def spec_text() -> str:
    """Return the combined product spec (initial_specific.md + intial.md)."""
    parts = []
    for name in ("initial_specific.md", "intial.md"):
        path = ROOT / name
        if path.exists():
            parts.append(path.read_text(encoding="utf-8"))
    return "\n".join(parts)


def require(symbol: str | None = None):
    """Skip the test (serving status) until the implementation exposes
    ``symbol`` inside ``tests._impl``. Returns the implementation package."""
    try:
        mod = importlib.import_module(IMPLEMENTATION_PACKAGE)
    except ImportError:
        pytest.skip(
            f"serving: package {IMPLEMENTATION_PACKAGE!r} not implemented yet "
            "(test-first contract)"
        )
    if symbol:
        obj = mod
        for part in symbol.split("."):
            try:
                obj = getattr(obj, part)
            except AttributeError:
                pytest.skip(f"serving: {IMPLEMENTATION_PACKAGE}.{symbol} not implemented yet")
    return mod


def assert_spec_mentions(*needles: str) -> None:
    """Fail if the product spec no longer documents the requirement a serving
    test encodes — keeps contract tests honest against the docs."""
    text = spec_text().lower()
    for needle in needles:
        assert needle.lower() in text, (
            f"spec no longer documents requirement token: {needle!r}"
        )
