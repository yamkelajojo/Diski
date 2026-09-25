# ============================================================================
# Disko — Windows development environment bootstrap
# Target: Windows 10/11 x64 (tested premise: Windows 11 Pro Build 26200)
#
# What this script does (Phase 0 / Spec §62):
#   1. Verify/enable a local Python 3.8+ interpreter.
#   2. Create a project-local virtual environment (.venv).
#   3. Install the test toolchain from requirements-dev.txt.
#   4. Smoke-run the test suite.
#
# Usage  (PowerShell):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup.ps1
#
# This script NEVER installs system-wide packages (admin-free), and never
# touches the Unreal Engine toolchain — that is handled by setup_tooling.ps1.
# ============================================================================

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$Root = Split-Path -Parent $PSScriptRoot   # repository root
Write-Host "== Disko bootstrap ==" -ForegroundColor Cyan
Write-Host "Repository root: $Root"

# ---------------------------------------------------------------------------
# 1. Locate a suitable Python (3.8+)
# ---------------------------------------------------------------------------
function Get-Python {
    foreach ($candidate in @("py", "python", "python3")) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($null -ne $cmd) { return $candidate }
    }
    return $null
}

$Python = Get-Python
if ($null -eq $Python) {
    Write-Error "Python was not found. Install Python 3.8+ from https://www.python.org/downloads/ (tick 'Add python.exe to PATH')."
    exit 1
}
Write-Host "Using Python launcher: $Python"

# Verify version
$versionOut = & $Python --version 2>&1
Write-Host "Python: $versionOut"
if ($LASTEXITCODE -ne 0 -or $versionOut -notmatch "3\.(\d+)") {
    Write-Error "Python 3.8+ is required."
    exit 1
}

# ---------------------------------------------------------------------------
# 2. Create the project-local virtual environment
# ---------------------------------------------------------------------------
$Venv = Join-Path $Root ".venv"
if (-not (Test-Path $Venv)) {
    Write-Host "Creating virtual environment at $Venv ..."
    & $Python -m venv $Venv
    if ($LASTEXITCODE -ne 0) { Write-Error "venv creation failed"; exit 1 }
} else {
    Write-Host "Virtual environment already exists; reusing."
}

$VenvPython = Join-Path $Venv "Scripts\python.exe"

# ---------------------------------------------------------------------------
# 3. Install test dependencies (no system-wide changes)
# ---------------------------------------------------------------------------
Write-Host "Installing test toolchain (pytest) ..."
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r (Join-Path $Root "requirements-dev.txt")

# ---------------------------------------------------------------------------
# 4. Smoke-run the test suite
# ---------------------------------------------------------------------------
Write-Host "`nRunning the Disko test suite ..." -ForegroundColor Cyan
& $VenvPython -m pytest (Join-Path $Root "tests") -q

if ($LASTEXITCODE -ne 0) {
    Write-Warning "Some tests failed. Read the output above; the suite is the contract."
    exit 1
}

Write-Host "`n== Disko environment ready. ==" -ForegroundColor Green
Write-Host "Run tests anytime with: .venv\Scripts\python -m pytest"
