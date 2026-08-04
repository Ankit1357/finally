#!/usr/bin/env bash
# FinAlly — stop the app (macOS / Linux).
# Idempotent: safe to run even if the container isn't running.
# Does NOT remove the ./db bind mount, so your data persists.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

echo "Stopping FinAlly..."
docker compose down

echo "FinAlly stopped. Your data in ./db is preserved."
