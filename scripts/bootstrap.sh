#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="$ROOT/cayu-app"

echo "===== SCC-CAYU BOOTSTRAP ====="
echo "Target: $APP"
echo "Cayu release: 0.28.0"

# The repository tracks this empty directory with .gitkeep. Remove only that
# placeholder. If any other content exists, stop without modifying it.
if [[ -d "$APP" ]]; then
  OTHER_CONTENT="$(find "$APP" -mindepth 1 -maxdepth 1 ! -name '.gitkeep' -print -quit)"
  if [[ -f "$APP/.gitkeep" && -z "$OTHER_CONTENT" ]]; then
    rm -- "$APP/.gitkeep"
    rmdir -- "$APP"
    echo "Removed the repository's empty .gitkeep placeholder."
  else
    echo "BLOCKED: $APP contains existing content. No files were changed."
    find "$APP" -mindepth 1 -maxdepth 2 -print
    exit 2
  fi
elif [[ -e "$APP" ]]; then
  echo "BLOCKED: $APP exists and is not a directory. No files were changed."
  exit 2
fi

command -v uvx >/dev/null || { echo "ERROR: uvx is required."; exit 10; }
command -v git >/dev/null || { echo "ERROR: git is required."; exit 11; }

cd "$ROOT"
uvx --from "cayu==0.28.0" cayu version

# Generate directly into the expected cayu-app/ directory.
uvx --from "cayu==0.28.0" cayu new cayu-app \
  --dir "$ROOT" \
  --preset agent \
  --provider neutral \
  --ci none

if [[ ! -d "$APP" ]]; then
  echo "ERROR: official scaffold did not create $APP."
  echo "Inspect the generated directory before retrying; do not delete it blindly."
  find "$ROOT" -mindepth 1 -maxdepth 2 -type d -print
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
