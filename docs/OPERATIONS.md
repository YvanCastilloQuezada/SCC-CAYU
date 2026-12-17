# Operations runbook

## Bootstrap

`bash scripts/bootstrap.sh`

This downloads the exact Cayu release CLI with uvx and creates `cayu-app/` using the `agent` preset, no generated CI, neutral provider, and no custom execution backend. This is intentional: a general autonomous core must not be initialized as a coding-only application. The preset includes first-party approvals, artifacts, evals, human input, knowledge, memory, observability, recovery, tasks, and team web app as defined by the 0.28.0 scaffold.

The script stops rather than overwriting an existing `cayu-app/`.

## Validate

`bash scripts/validate.sh`

Runs locked dependency consistency, installed version check, project inspection, project check, test suite, and generated evaluations. It reports each command and stops at first failure.

## Configure provider

Use the generated `cayu-app/configuration/settings.py` and provider-specific instructions emitted by the official scaffold. The neutral provider is credential-free composition, not live inference. Do not invent provider environment variable names; inspect generated configuration first.

## Start for local development

`cd cayu-app && uv run cayu serve --dev`

Development mode is only for loopback and trusted local use.

## Start authenticated

Configure the generated operator auth variables. Run `uv run cayu serve` without `--dev`. Confirm the exact bind address and auth behavior from `cayu serve --help` and generated configuration before exposing it.

## Docker

`docker compose config` must succeed before build. The service listens on loopback by default. The persistent volume must be backed up before upgrades. Do not enable privileged mode or mount host Docker socket.

## Recovery

Before restarting a stuck worker or process, inspect Cayu's task/session state using native CLI commands. Do not delete SQLite files, runtime directories, or session data to resolve errors. Capture diagnostics first.
