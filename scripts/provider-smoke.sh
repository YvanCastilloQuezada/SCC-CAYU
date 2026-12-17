#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="$ROOT/cayu-app"

if [[ ! -f "$APP/configuration/settings.py" ]]; then
  echo "Generated provider settings not found. Bootstrap first."
  exit 2
fi

echo "Inspect $APP/configuration/settings.py and select a supported provider."
echo "Then inspect the generated run.py --help and provider setup docs."
echo "This script deliberately does not invent a model name or provider credential variable."
echo "After configuring, execute a real task using the exact command and arguments emitted by the generated project."
exit 3
