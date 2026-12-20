#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ECC_DIR="$ROOT/vendor/ECC"
OPENCODE_DIR="$ROOT/.opencode"

if ! command -v git >/dev/null 2>&1; then
  echo "ERROR: git is required." >&2
  exit 1
fi
if ! command -v rsync >/dev/null 2>&1; then
  echo "ERROR: rsync is required." >&2
  exit 1
fi

git -C "$ROOT" submodule sync -- vendor/ECC
git -C "$ROOT" submodule update --init --recursive vendor/ECC

if [ ! -f "$ECC_DIR/.opencode/opencode.json" ]; then
  echo "ERROR: pinned ECC OpenCode configuration not found at $ECC_DIR/.opencode/opencode.json" >&2
  exit 1
fi

mkdir -p "$OPENCODE_DIR" "$ROOT/.agents/skills"

# Install the complete OpenCode-specific ECC payload, including its agents,
# commands, plugins, tools, prompts, instructions, and supporting assets.
# Keep the upstream source separately and pinned under vendor/ECC.
rsync -a "$ECC_DIR/.opencode/" "$OPENCODE_DIR/"

# Install the full shared skill library, not only the default 11 skills.
if [ -d "$ECC_DIR/.agents/skills" ]; then
  rsync -a "$ECC_DIR/.agents/skills/" "$ROOT/.agents/skills/"
fi

# Preserve the upstream license and version evidence alongside the vendor tree.
printf 'ECC source commit: %s\n' "$(git -C "$ECC_DIR" rev-parse HEAD)"
printf 'ECC version: '
node -p "require('$OPENCODE_DIR/package.json').version" 2>/dev/null || true

cat <<'NOTICE'
ECC source is pinned in vendor/ECC. OpenCode payload and the full shared
skills library have been synchronized into this repository.

Before enabling autonomous execution, review OpenCode native permissions,
MCP credentials, shell access, and ECC hook profile. ECC hooks are not a
security boundary; native OpenCode permissions remain authoritative.

Build the ECC OpenCode plugin from .opencode when Node.js/npm are available:
  cd .opencode && npm install && npm run build

Then start OpenCode from the repository root.
NOTICE
