#!/bin/sh

if ! cd /opt/cayu; then
  echo "Cannot enter /opt/cayu" >&2
  false
fi

case "${1:-serve}" in
  serve)
    shift
    exec uv run --no-sync cayu serve "$@"
    ;;
  worker)
    shift
    exec uv run --no-sync cayu worker "$@"
    ;;
  app-check)
    exec uv run --no-sync cayu check --fail-on warning --json
    ;;
  inspect)
    exec uv run --no-sync cayu inspect --json
    ;;
  *)
    echo "Unsupported command: $1" >&2
    echo "Allowed: serve, worker, app-check, inspect" >&2
    false
    ;;
esac
