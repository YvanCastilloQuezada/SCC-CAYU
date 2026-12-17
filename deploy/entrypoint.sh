#!/bin/sh
set -eu

cd /opt/cayu

case "${1:-serve}" in
  serve)
    shift
    exec uv run --no-sync cayu serve "$@"
    ;;
  app-check)
    exec uv run --no-sync cayu check --fail-on warning --json
    ;;
  inspect)
    exec uv run --no-sync cayu inspect --json
    ;;
  *)
    echo "Unsupported command: $1" >&2
    echo "Allowed: serve, app-check, inspect" >&2
    exit 64
    ;;
esac
