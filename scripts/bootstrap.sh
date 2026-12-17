#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="$ROOT/cayu-app"

echo "===== SCC-CAYU BOOTSTRAP ====="
echo "Target: $APP"
echo "Cayu release: 0.28.0"

if [[ -e "$APP" ]]; then
  echo "BLOCKED: $APP already exists. No files will be overwritten."
  exit 2
fi

command -v uvx >/dev/null || { echo "ERROR: uvx is required."; exit 10; }
command -v git >/dev/null || { echo "ERROR: git is required."; exit 11; }

cd "$ROOT"
uvx --from "cayu==0.28.0" cayu version

# Cayu 0.28.0: general-purpose agent, native approvals, artifacts, evals,
# human input, knowledge, memory, observability, recovery, tasks, and web UI.
uvx --from "cayu==0.28.0" cayu new SCC-CAYU-APP \
  --dir "$ROOT" \
  --preset agent \
  --provider neutral \
  --ci none

if [[ ! -d "$APP" ]]; then
  echo "ERROR: official scaffold did not create $APP."
  exit 12
fi

cd "$APP"
uv lock
uv sync

VERSION="$(uv run cayu version)"
printf '%s\n' "$VERSION"
if [[ "$VERSION" != *"0.28.0"* ]]; then
  echo "ERROR: installed Cayu version is not 0.28.0."
  exit 13
fi

echo "===== INSPECT ====="
uv run cayu inspect --json
echo "===== CHECK ====="
uv run cayu check --fail-on warning --json
echo "===== PYTEST ====="
uv run pytest -q
echo "===== EVALUATIONS ====="
uv run cayu eval run

echo "===== BOOTSTRAP COMPLETED ====="
echo "The generated app is provider-neutral. Live inference is not configured."
echo "Next: select a provider in configuration/settings.py and follow the generated provider guide."
