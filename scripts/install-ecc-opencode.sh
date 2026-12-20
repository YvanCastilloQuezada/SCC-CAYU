#!/usr/bin/env bash

main() {
  ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" || return 1
  ECC_DIR="$ROOT/vendor/ECC"
  OPENCODE_DIR="$ROOT/.opencode"

  fail() {
    printf 'ERROR: %s\n' "$1" >&2
    return 1
  }

  command -v git >/dev/null 2>&1 || { fail "git is required."; return 1; }
  command -v rsync >/dev/null 2>&1 || { fail "rsync is required."; return 1; }

  git -C "$ROOT" submodule sync -- vendor/ECC || { fail "could not synchronize the ECC submodule."; return 1; }
  git -C "$ROOT" submodule update --init --recursive vendor/ECC || { fail "could not initialize the pinned ECC submodule."; return 1; }

  [ -f "$ECC_DIR/.opencode/opencode.json" ] || { fail "ECC OpenCode configuration is missing."; return 1; }
  [ -d "$ECC_DIR/skills" ] || { fail "ECC full skills catalog is missing."; return 1; }

  mkdir -p "$OPENCODE_DIR" "$ROOT/skills" "$ROOT/.agents/skills" || { fail "could not create installation directories."; return 1; }

  # ECC OpenCode config declares ../skills relative to .opencode/opencode.json.
  rsync -a "$ECC_DIR/skills/" "$ROOT/skills/" || { fail "could not synchronize the complete ECC skills catalog."; return 1; }

  # Preserve the separate shared-agent skill surface too.
  if [ -d "$ECC_DIR/.agents/skills" ]; then
    rsync -a "$ECC_DIR/.agents/skills/" "$ROOT/.agents/skills/" || { fail "could not synchronize ECC shared agent skills."; return 1; }
  fi

  # Install the complete OpenCode-specific harness payload.
  rsync -a "$ECC_DIR/.opencode/" "$OPENCODE_DIR/" || { fail "could not synchronize ECC OpenCode payload."; return 1; }

  printf 'ECC source commit: %s\n' "$(git -C "$ECC_DIR" rev-parse HEAD)"
  printf 'ECC package version: '
  node -p "require('$OPENCODE_DIR/package.json').version" 2>/dev/null || printf 'not resolved (Node.js may be unavailable)\n'

  cat <<'NOTICE'
ECC library synchronization completed.

Installed surfaces:
- full ECC skills/ catalog at repository_root/skills
- shared .agents/skills catalog at repository_root/.agents/skills
- complete OpenCode payload at repository_root/.opencode
- complete upstream source retained at vendor/ECC

Build the OpenCode plugin:
  cd .opencode
  npm install
  npm run build

ECC hooks are not a security boundary. Keep OpenCode native permissions
restrictive and review shell, write, network, and MCP access before execution.
NOTICE
}

main "$@"
