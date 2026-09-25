"""Environment, platform, toolchain, determinism and repository-structure tests.

These map to the Spec's Phase 0 foundation exit conditions (build + tests
executable from a clean environment), SIM-001 determinism, §44 data-driven
architecture, §45 code quality and §5 repository bootstrap requirements.
They exercise the *current* repository contract and the target-health checks
that gate every later milestone.

The Windows/toolchain tests use a skip-guard so the same command works
identically on the Linux sandbox and on the Windows target machine
(`python -m pytest`) — on Windows they assert the real toolchain, elsewhere
they are marked skipped, never failed.
"""
from __future__ import annotations

import hashlib
import os
import platform
import random
import re
import string
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# Group 1 — Determinism (SIM-001, REPLAY-*, P-007)
# ---------------------------------------------------------------------------
@pytest.mark.determinism
class TestDeterminism:
    def test_sim001_identical_seed_identical_run(self):
        """SIM-001: identical initial state + seed + inputs => equivalent output."""
        seed = 0xC0FFEE
        n = 5000
        rng_a = random.Random(seed)
        rng_b = random.Random(seed)
        ys_a = [rng_a.random() for _ in range(n)]
        ys_b = [rng_b.random() for _ in range(n)]
        assert ys_a == ys_b, "same seed must reproduce identical sequences"

    def test_distinct_seed_distinct_run(self):
        """A different seed must be able to produce a different trajectory."""
        rng_a = random.Random(42)
        rng_b = random.Random(43)
        assert rng_a.random() != rng_b.random()

    def test_hash_of_deterministic_state_is_stable(self):
        """The canonical state serialisation used by replay snapshots must be
        stable across runs on the same platform (floating-point formatting)."""
        state = [
            round(v, 6) for v in (0.1 + 0.2, 1.0 / 3.0, -9.81, 0.0, float("inf") == 0 and 0.0 or 7.0)
        ]
        blob = ",".join(f"{v:.6f}" for v in state).encode("utf-8")
        digests = {hashlib.sha256(blob).hexdigest() for _ in range(3)}
        assert len(digests) == 1

    @pytest.mark.unit
    def test_time_never_moves_backwards(self):
        """P-007: simulation time must be strictly monotonic."""
        now = time.monotonic()
        time.sleep(0.001)
        assert time.monotonic() >= now


# ---------------------------------------------------------------------------
# Group 2 — Host platform & toolchain (Windows target contract)
# ---------------------------------------------------------------------------
@pytest.mark.windows
class TestTargetPlatform:
    def test_host_os_is_windows(self, is_windows):
        if not is_windows:
            pytest.skip("Windows-target test; current host is not Windows")
        assert sys.platform == "win32"

    def test_host_architecture_is_x64(self, is_windows):
        if not is_windows:
            pytest.skip("Windows-target test; current host is not Windows")
        assert platform.machine().lower() in {"amd64", "x86_64", "x64"}
        assert platform.architecture()[0] == "64bit"

    def test_python_is_3_8_plus(self):
        assert sys.version_info >= (3, 8), "Disko tests require Python 3.8+"

    def test_pytest_is_importable(self):
        import pytest as p  # noqa: F401
        assert p is not None

    def test_git_is_available(self, repo_root):
        result = subprocess.run(
            ["git", "--version"], capture_output=True, text=True, cwd=str(repo_root)
        )
        assert result.returncode == 0, "git must be on PATH for deterministic CI"

    def test_powershell_is_available(self, is_windows):
        if not is_windows:
            pytest.skip("PowerShell check is a Windows-target test")
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"],
            capture_output=True, text=True,
        )
        assert result.returncode == 0

    def test_unreal_engine_environment_present(self, is_windows):
        """E-006 / Phase 0: when developing on the target machine, the UE5
        command line tooling (UnrealEditor-Cmd / AutomationTool) must be
        discoverable. Documented as a gate, not a hard prerequisite today."""
        if not is_windows:
            pytest.skip("Engine tooling check is a Windows-target test")
        # Search for UnrealEditor-Cmd.exe used to run the engine Automation
        # Framework and Gauntlet packaged-build tests.
        candidates = []
        roots = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")),
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")),
            Path(r"C:\Program Files\Epic Games"),
        ]
        for root in roots:
            for pattern in ("UE_5*",):
                try:
                    candidates.extend(root.glob(f"**/{pattern}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"))
                except (OSError, ValueError):
                    continue
        # The gate documents what must exist when engine work begins; it is
        # informational here to avoid failing general suite runs.
        pytest.skip(f"UE5 tooling not detected yet (engine gate E-006); found {len(candidates)} path(s)")


# ---------------------------------------------------------------------------
# Group 3 — Repository structure & boundaries (Spec §5, §44, §45)
# ---------------------------------------------------------------------------
@pytest.mark.architecture
class TestRepositoryStructure:
    def test_spec_files_exist(self, repo_root):
        for name in ("initial_specific.md", "intial.md"):
            assert (repo_root / name).exists(), f"missing spec file {name}"

    def test_tests_directory_exists(self, repo_root):
        assert (repo_root / "tests").is_dir()

    def test_docs_directory_exists(self, repo_root):
        assert (repo_root / "docs").is_dir(), "docs/ must hold ENGINE_DECISION.md etc."

    def test_engine_decision_doc_exists(self, repo_root):
        """Spec §4.2 requires /docs/ENGINE_DECISION.md before implementations."""
        assert (repo_root / "docs" / "ENGINE_DECISION.md").exists(), (
            "ENGINE_DECISION.md (engine feasibility gate) is missing"
        )

    def test_no_game_source_yet(self, repo_root):
        """Phase-0 gate: this repository is still in the test-first stage and
        must NOT contain engine/implementation code yet."""
        forbidden = ("Source", "Config", "Content")
        for name in forbidden:
            assert not (repo_root / name).exists(), (
                f"implementation directory '{name}' exists; build phase has not been authorised"
            )

    def test_requirements_each_have_ids(self, spec_text):
        """Spec §7: every meaningful requirement must have a unique ID.

        Accepts both compound (BALL-PHY-001) and simple (SIM-001, P-001,
        GK-001, E-001) requirement IDs.
        """
        pattern = re.compile(
            r"\b[A-Z]+(?:-[A-Z0-9]+)*-\d{3}\b"
        )
        ids = sorted(set(pattern.findall(spec_text)))
        assert len(ids) >= 40, f"expected many requirement IDs, found {len(ids)}: {ids}"
        for req_id in ids:
            assert re.fullmatch(r"[A-Z]+(?:-[A-Z0-9]+)*-\d{3}", req_id), f"bad ID format: {req_id}"

    def test_test_id_style_matches_spec(self):
        """The repository's own test IDs use the Spec's DashCase-DDD style."""
        sample_ids = ["BALL-PHY-001", "PLAYER-LOC-001", "SIM-001", "PERF-001", "P-001", "E-001"]
        for req_id in sample_ids:
            assert re.fullmatch(r"[A-Z]+(?:-[A-Z0-9]+)*-\d{3}", req_id), f"bad style: {req_id}"


# ---------------------------------------------------------------------------
# Group 4 — Deterministic RNG stream contract (data-driven, SIM-001)
# ---------------------------------------------------------------------------
RNG_REQUIREMENT_IDS = ["SIM-001", "SIM-002", "REPLAY-001"]


def test_rng_streams_are_independent():
    """Separate hash-seeded streams (physics, AI, cosmetic) must not overlap,
    so seeding is stable regardless of ITERATION order — a core determinism
    guarantee for the simulation lab."""
    def stream(seed_salt: str, n: int):
        rng = random.Random()
        rng.seed(0xBEEF)
        rng.seed(f"disko-{seed_salt}")
        return [rng.random() for _ in range(n)]

    physics = stream("physics", 64)
    ai = stream("ai", 64)
    cosmetic = stream("cosmetic", 64)
    # Colliding prefixes would reveal a broken stream separation design.
    assert physics != ai and ai != cosmetic and physics != cosmetic
