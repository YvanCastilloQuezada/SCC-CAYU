#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="$ROOT/cayu-app"

echo "===== SCC-CAYU BOOTSTRAP ====="
echo "Target: $APP"
echo "Cayu: 0.28.0"

if [[ -e "$APP" ]]; then
  echo "BLOCKED: $APP already exists; refusing to overwrite."
  exit 2
fi

command -v uvx >/dev/null || { echo "ERROR: uvx is required."; exit 10; }
command -v git >/dev/null || { echo "ERROR: git is required."; exit 11; }

cd "$ROOT"
uvx --from "cayu==0.28.0" cayu version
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
uv run cayu version
uv run cayu inspect --json
uv run cayu check --fail-on warning --json
uv run pytest -q
uv run cayu eval run

echo "===== BOOTSTRAP COMPLETED ====="
echo "Provider-neutral validation completed only if every command above passed."
echo "Live model inference is not configured by this bootstrap."
