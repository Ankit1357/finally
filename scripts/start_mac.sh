#!/usr/bin/env bash
# FinAlly — start the app (macOS / Linux).
# Idempotent: safe to run repeatedly. Builds the image if needed and (re)starts
# the container. Pass --build to force a rebuild.
set -euo pipefail

# Resolve project root (this script lives in scripts/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

# Ensure .env exists (compose reads it via env_file)
if [ ! -f .env ]; then
  echo "No .env found — creating one from .env.example."
  echo "  -> Edit .env and add your OPENROUTER_API_KEY before using the AI chat."
  cp .env.example .env
fi

# Ensure the bind-mount target exists on the host
mkdir -p db

BUILD_FLAG=""
if [ "${1:-}" = "--build" ]; then
  BUILD_FLAG="--build"
fi

echo "Starting FinAlly..."
docker compose up -d $BUILD_FLAG

echo ""
echo "FinAlly is starting up."
echo "  Open:  http://localhost:8000"
echo "  Logs:  docker compose logs -f"
echo "  Stop:  ./scripts/stop_mac.sh"
