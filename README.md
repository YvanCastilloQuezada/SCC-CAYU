# SCC-CAYU

**CAYU 0.28.0 is the operational engine. SCC is the governance layer.**

This repository starts a clean implementation. It does not copy the former SCC execution engine. It uses the upstream Cayu scaffold and runtime, and adds only deployment, configuration, acceptance, and future governance integration around documented Cayu interfaces.

## Architectural boundary

- **CAYU** owns agents, model providers, tasks, sessions, tools, workers, knowledge, memory, approvals, recovery, evaluations, and execution.
- **SCC** (future integration) owns business/project governance: portfolio, lifecycle stages, budgets, decisions, approvals, acceptance, and oversight.
- SCC must not reimplement CAYU runtime capabilities or access Cayu's internal database directly.
- CAYU remains operable if SCC is unavailable. SCC retains governance records if CAYU is unavailable.

## Version policy

- Cayu is pinned to `0.28.0`.
- Do not upgrade without an explicit change, review of release notes, dependency lock update, tests, and storage/profile compatibility assessment.
- Python 3.14 is the preferred host runtime for this deployment. The project declares Python >=3.11 to match upstream.
- The generated app is built by the installed 0.28.0 CLI, not by hand-copying framework internals.

## Quick start (Ubuntu)

Requirements: Python 3.14, `uv`, Git, Docker Engine and Docker Compose plugin for the container route.

```bash
git clone https://github.com/YvanCastilloQuezada/SCC-CAYU.git
cd SCC-CAYU
bash scripts/bootstrap.sh
```

Configure a provider in `app/configuration/settings.py` or via the environment according to the generated Cayu project. Set the appropriate provider key in `.env` (never commit it).

Run local validation:

```bash
bash scripts/validate.sh
```

Run locally after configuration:

```bash
uv run cayu serve --dev
```

The development server is for trusted local use only. Do not expose it to a network. For an authenticated deployment, configure the operator credentials and run `cayu serve` without `--dev`.

## Docker

```bash
cp .env.example .env
# Edit .env and set a strong CAYU operator password and provider credentials.
docker compose build
docker compose run --rm cayu app-check
docker compose up -d
```

The container listens on loopback by default. Configure provider credentials in `.env`; do not bake them into images. Persistent state is stored in the named volume `cayu_data`. Docker coding execution is a separate, no-network sandbox; see the security docs before mounting any repository into it.

## Initial acceptance

A green scaffold check is not proof of a live model call. Acceptance is divided into:
1. generated application structure and dependency consistency;
2. Cayu checks, unit tests, and packaged evaluations;
3. provider configuration and an actual inference smoke test;
4. restart/persistence and authorization tests;
5. Docker runtime and network-isolation verification.

Never report a stage as passed unless its evidence exists. Provider smoke tests are intentionally blocked until a provider has been configured.

## Repository layout

- `cayu-app/`: generated application from the official Cayu 0.28.0 scaffold.
- `scripts/`: repeatable bootstrap, validation, provider smoke, and operations helpers.
- `deploy/`: Docker entrypoint and healthcheck.
- `docs/`: architecture, operations, security, and acceptance contracts.

## Scope exclusions

This first iteration does not add an SCC API, a second agent framework, a custom model router, a custom memory store, a custom task engine, or a privileged host executor. Those would duplicate or bypass Cayu before its native capabilities have been demonstrated.
