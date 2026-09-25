"""Windows-packaging & clean-machine contract tests (Spec §62 Phase 0, §70,
§71 packaged-build test, §72 clean-machine test, §77 tooling).

These tests validate the packaging *workflow contract*: the required tooling,
build scripts and directories must exist, and (on Windows) the actual packaged
launch sequence is driven by the Step-Runner task. The launch flow itself is
serving until the game build is produced.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests._harness import impl

pytestmark = pytest.mark.packaging

ROOT = impl.ROOT


class TestPackagingLayout:
    def test_build_scripts_exist(self):
        """Phase-0 requires Windows packaging scripts."""
        assert (ROOT / "scripts" / "setup.ps1").exists(), "scripts/setup.ps1 missing"
        assert (ROOT / "scripts" / "build.ps1").exists(), "scripts/build.ps1 missing"

    def test_tooling_script_exists(self):
        assert (ROOT / "scripts" / "setup_tooling.ps1").exists(), "scripts/setup_tooling.ps1 missing"

    def test_requirements_dev_file_exists(self):
        assert (ROOT / "requirements-dev.txt").exists(), "requirements-dev.txt missing"

    def test_readme_documents_test_commands(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        assert "pytest" in readme, "README must document how to run the test suite"

    def test_gitignore_protects_artifacts(self):
        """Build artifacts, venvs and engine content must never be committed."""
        gi = ROOT / ".gitignore"
        assert gi.exists(), ".gitignore missing"
        text = gi.read_text(encoding="utf-8")
        for token in ("Build", "Binaries", "Intermediate", ".venv", "DerivedDataCache"):
            assert token in text, f".gitignore missing token: {token}"


class TestPackagedBuildContract:
    @pytest.mark.serving
    def test_packaged_build_launches(self):
        impl.assert_spec_mentions("Launch", "start match", "pause", "resume", "exit cleanly")
        impl.require("Packaging.launch_flow")

    @pytest.mark.serving
    def test_clean_machine_has_no_editor_deps(self):
        impl.assert_spec_mentions("editor dependencies", "clean-machine")
        impl.require("Packaging.clean_machine")

    def test_packaging_pipeline_in_spec(self):
        text = impl.spec_text().lower()
        for stage in ("format", "compile", "unit tests", "integration tests", "simulation tests", "smoke test", "package windows build", "packaged build test"):
            assert stage in text, f"pipeline stage missing: {stage}"
