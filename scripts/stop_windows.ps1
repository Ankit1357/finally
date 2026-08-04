# FinAlly - stop the app (Windows PowerShell).
# Idempotent: safe to run even if the container isn't running.
# Does NOT remove the .\db bind mount, so your data persists.
$ErrorActionPreference = "Stop"

# Resolve project root (this script lives in scripts/)
$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir

Write-Host "Stopping FinAlly..."
docker compose down

Write-Host "FinAlly stopped. Your data in .\db is preserved."
