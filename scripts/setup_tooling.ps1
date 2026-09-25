# ============================================================================
# Disko — optional deep toolchain setup (Phase 0 / Spec §77)
#
# The core test harness is pure Python and needs NOTHING from this file.
# This script installs the *optional* heavy toolchain used in later phases:
#   - Unreal Engine 5.x  (engine gate E-001..E-007, Spec §4)
#   - 7-Zip              (UE distribution archives)
#   - Git for Windows    (always present on a dev machine)
#
# Everything is installed for the CURRENT USER only (no admin prompt) where
# possible, and every step is idempotent. Run this only when Phase-0 engine
# evaluation begins; it is intentionally kept separate from the lightweight
# setup.ps1 so the test suite is never blocked by a large download.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup_tooling.ps1
# ============================================================================

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

Write-Host "== Disko tooling setup (optional, heavy) ==" -ForegroundColor Cyan

function Test-Command($name) {
    return $null -ne (Get-Command $name -ErrorAction SilentlyContinue)
}

# ---------------------------------------------------------------------------
# 1. Winget (preferred package manager on Windows 10/11)
# ---------------------------------------------------------------------------
$winget = "winget"
if (-not (Test-Command $winget)) {
    Write-Warning "winget not found (older Windows 10). Falling back to manual URLs."
} else {
    Write-Host "Ensuring Git for Windows ..."
    if (-not (Test-Command "git")) {
        winget install --id Git.Git -e --source winget --silent --accept-source-agreements --accept-package-agreements
    }

    Write-Host "Ensuring 7-Zip (for UE archive extraction) ..."
    if (-not (Test-Command "7z")) {
        winget install --id 7zip.7zip -e --source winget --silent --accept-source-agreements --accept-package-agreements
    }
}

# ---------------------------------------------------------------------------
# 2. Unreal Engine 5.x — detection + guidance (download is manual & licensed)
# ---------------------------------------------------------------------------
Write-Host "`nChecking for Unreal Engine ..." -ForegroundColor Cyan
$found = $null
$searchRoots = @(
    (Join-Path $env:ProgramFiles "Epic Games"),
    (Join-Path ${env:ProgramFiles} "Epic Games")
)
foreach ($root in $searchRoots) {
    if (Test-Path $root) {
        Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like "UE_*" } |
            ForEach-Object {
                $bin = Join-Path (Join-Path (Join-Path $_.FullName "Engine") "Binaries\Win64") "UnrealEditor-Cmd.exe"
                if (Test-Path $bin) { $found = $bin }
            }
    }
}

if ($found) {
    Write-Host "UnrealEditor-Cmd.exe detected: $found" -ForegroundColor Green
} else {
    Write-Host "Unreal Engine 5 not detected." -ForegroundColor Yellow
    Write-Host "Install it from the Epic Games Launcher (UE 5.x latest stable), then" -ForegroundColor Yellow
    Write-Host "settings -> 'Editor symbols for debugging' ON, then re-run this script." -ForegroundColor Yellow
    Write-Host "The engine gate tests (E-001..E-007) will remain 'serving' until then."
}

Write-Host "`n== Tooling check complete. ==" -ForegroundColor Green
