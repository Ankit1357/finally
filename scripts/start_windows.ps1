# FinAlly - start the app (Windows PowerShell).
# Idempotent: safe to run repeatedly. Builds the image if needed and (re)starts
# the container. Pass -Build to force a rebuild.
param(
    [switch]$Build
)
$ErrorActionPreference = "Stop"

# Resolve project root (this script lives in scripts/)
$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir

# Ensure .env exists (compose reads it via env_file)
if (-not (Test-Path ".env")) {
    Write-Host "No .env found - creating one from .env.example."
    Write-Host "  -> Edit .env and add your OPENROUTER_API_KEY before using the AI chat."
    Copy-Item ".env.example" ".env"
}

# Ensure the bind-mount target exists on the host
if (-not (Test-Path "db")) {
    New-Item -ItemType Directory -Path "db" | Out-Null
}

Write-Host "Starting FinAlly..."
if ($Build) {
    docker compose up -d --build
} else {
    docker compose up -d
}

Write-Host ""
Write-Host "FinAlly is starting up."
Write-Host "  Open:  http://localhost:8000"
Write-Host "  Logs:  docker compose logs -f"
Write-Host "  Stop:  .\scripts\stop_windows.ps1"
