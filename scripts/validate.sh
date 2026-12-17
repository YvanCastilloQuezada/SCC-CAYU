#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="$ROOT/cayu-app"

if [[ ! -d "$APP" ]]; then
  echo "Missing generated application. Run scripts/bootstrap.sh first."
  exit 2
fi

cd "$APP"
echo "===== CAYU VERSION ====="
VERSION="$(uv run --no-sync cayu version)"
printf '%s\n' "$VERSION"
if [[ "$VERSION" != *"0.28.0"* ]]; then
  echo "ERROR: expected Cayu 0.28.0; refusing validation on another version."
  exit 3
fi

echo "===== LOCK CONSISTENCY ====="
uv lock --check
echo "===== PROJECT INSPECTION ====="
uv run --no-sync cayu inspect --json
echo "===== PROJECT CHECK ====="
uv run --no-sync cayu check --fail-on warning --json
echo "===== UNIT TESTS ====="
uv run --no-sync pytest -q
echo "===== CAYU EVALUATIONS ====="
uv run --no-sync cayu eval run
echo "===== VALIDATION COMPLETE ====="
