"""Shared pytest fixtures for the Disko suite."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

# Make the repo root importable so `disko` and `tests` resolve regardless of
# pytest's import mode / platform (needed for the implementation package).
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def pytest_collection_modifyitems(config, items):  # pragma: no cover
    # Force collection order to be deterministic, mirroring the engine's
    # seed/order determinism contract (SIM-001).
    try:
        items.sort(key=lambda it: it.nodeid)
    except Exception:
        pass


@pytest.fixture(scope="session")
def repo_root() -> Path:
    """Absolute path to the repository root (contains tests/, specs/, docs/)."""
    return REPO_ROOT


@pytest.fixture(scope="session")
def is_windows() -> bool:
    return os.name == "nt"


@pytest.fixture(scope="session")
def spec_text() -> str:
    """The full product/engineering specification, read once per session."""
    spec_path = REPO_ROOT / "initial_specific.md"
    if not spec_path.exists():
        pytest.skip("initial_specific.md not present")
    return spec_path.read_text(encoding="utf-8")
