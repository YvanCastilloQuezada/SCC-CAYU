#!/usr/bin/env bash

main() {
  ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" || return 1
  ECC_DIR="$ROOT/vendor/ECC"

  fail() {
    printf 'ERROR: %s\n' "$1" >&2
    return 1
  }

  command -v git >/dev/null 2>&1 || { fail "git is required."; return 1; }
  command -v python3 >/dev/null 2>&1 || { fail "python3 is required."; return 1; }

  git -C "$ROOT" submodule sync -- vendor/ECC || { fail "could not synchronize the ECC submodule."; return 1; }
  git -C "$ROOT" submodule update --init --recursive vendor/ECC || { fail "could not initialize the pinned ECC submodule."; return 1; }

  [ -f "$ECC_DIR/.opencode/opencode.json" ] || { fail "ECC OpenCode configuration is missing."; return 1; }
  [ -d "$ECC_DIR/skills" ] || { fail "ECC full skills catalog is missing."; return 1; }

  python3 "$ROOT/scripts/ecc_library_manager.py" install --root "$ROOT" || {
    fail "ECC synchronization stopped. Review the collision report; no conflicting file was overwritten."
    return 1
  }

  printf 'ECC source commit: %s\n' "$(git -C "$ECC_DIR" rev-parse HEAD)"
  printf 'ECC package version: '
  node -p "require('$ECC_DIR/.opencode/package.json').version" 2>/dev/null || printf 'not resolved (Node.js may be unavailable)\n'

  cat <<'NOTICE'
ECC source and OpenCode library synchronized.

Generated inventory:
  reports/ecc-capability-inventory.json

Review native OpenCode permissions before enabling shell, write, network,
MCP, plugins, or hooks. Inventory does not mean activation or authorization.
Build only after dependency and permission review:
  cd .opencode
  npm install
  npm run build
NOTICE
}

main "$@"
