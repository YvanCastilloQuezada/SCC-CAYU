#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="$ROOT/cayu-app"

if [[ ! -d "$APP" ]]; then
  echo "Missing generated app. Run scripts/bootstrap.sh first."
  exit 2
fi

cd "$APP"
echo "===== VERSION ====="
uv run cayu version
echo "===== LOCK CONSISTENCY ====="
uv lock --check
echo "===== INSPECT ====="
uv run cayu inspect --json
echo "===== CHECK ====="
uv run cayu check --fail-on warning --json
echo "===== PYTEST ====="
uv run pytest -q
echo "===== EVALUATIONS ====="
uv run cayu eval run
echo "===== VALIDATION COMPLETE ====="
