# ============================================================================
# Disko — build + test pipeline entry point (Spec §70)
#
# Phase 0 (current): runs the full portable test pyramid.
# Later phases extend this to compile the engine, run its native Automation
# Framework tests via UnrealEditor-Cmd, and package the Windows build.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build.ps1 -Group physics
# ============================================================================

param(
    [string]$Group = ""   # one of: unit|physics|ai|tactics|simulation|perf|packaging|all
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Host "Virtual env missing. Running setup.ps1 first ..."
    & (Join-Path $Root "scripts\setup.ps1")
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

# ---------------------------------------------------------------------------
# STAGE 1 — format / static checks (Spec §70 first stage)
# ---------------------------------------------------------------------------
# The portable suite is dependency-free and deterministic; formatting is a
# later-phase concern once engine code exists. This stage is kept deliberately
# explicit so the pipeline shape is visible from day one.

# ---------------------------------------------------------------------------
# TEST PYRAMID
# ---------------------------------------------------------------------------
function Invoke-Tests([string]$Marker) {
    Write-Host "`n== Running tests [$Marker] ==" -ForegroundColor Cyan
    & $Python -m pytest (Join-Path $Root "tests") -q -m $Marker
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

switch ($Group) {
    ""       { Invoke-Tests "unit or smoke or db or determinism or architecture" }
    "unit"   { Invoke-Tests "unit or smoke or db or determinism or architecture" }
    "physics"{ Invoke-Tests "physics or ball or player" }
    "ai"     { Invoke-Tests "ai or tactics" }
    "simulation" { Invoke-Tests "simulation" }
    "perf"   { Invoke-Tests "perf" }
    "packaging" { Invoke-Tests "packaging" }
    "all"    {
        & $Python -m pytest (Join-Path $Root "tests") -q
        if ($LASTEXITCODE -ne 0) { exit 1 }
    }
    default {
        Write-Error "Unknown -Group '$Group'. Use unit|physics|ai|simulation|perf|packaging|all"
        exit 1
    }
}

Write-Host "`n== Pipeline stage complete. ==" -ForegroundColor Green

# STAGE (later phase) — PACKAGE WINDOWS BUILD + PACKAGED BUILD TEST
# Documented contract; enabled once the engine implementation exists:
#   & UnrealEditor-Cmd.exe ... -run=Gauntlet -test=Disko ...
