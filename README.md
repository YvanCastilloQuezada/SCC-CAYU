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

Configure a provider in `cayu-app/configuration/settings.py` using the generated Cayu 0.28.0 settings interface. The initial provider-neutral scaffold does not perform live inference. Set only the provider variables actually read by the generated code in `.env` (never commit it).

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

The container listens on host loopback by default and requires `CAYU_OPERATOR_USERNAME` and `CAYU_OPERATOR_PASSWORD` for the generated operator BasicAuth. Configure the model provider separately; do not bake credentials into images. The named volume `cayu_data` persists the generated agent preset's `data/cayu.db`. Docker coding execution is a separate, no-network sandbox; see the security docs before mounting any repository into it.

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

## Route A lifecycle contracts

The OPC package contains the first four Route A stage contracts (preliminary study, pre-investment, product blueprint, and feasibility) plus sequential delivery contracts for stages 5-10. Stages 5-10 require the immediately preceding dossier and its SCC review to be valid and explicitly ACCEPTED. See `docs/ROUTE_A_STAGES_05_10.md`.

These contracts are governance records, not execution engines. They do not authenticate reviewers, verify external evidence, execute development or deployment, authorize spending, or perform commercial actions. Tests authored for the new stages must be run in the target Python 3.14.4 environment before claiming validation.


## Route B — existing product intervention

The OPC agent package defines Route B as a separate seven-stage governance lifecycle for diagnosing and intervening in existing products. It is distinct from Route A (new product creation). Route B contracts are documented in `docs/ROUTE_B_EXISTING_PRODUCT.md` and implemented in `packages/opc_agents/src/opc_agents/route_b.py`. The contracts require evidence mapped to every deliverable, sequential SCC acceptance, and keep funding/external actions disabled. They do not scan repositories or execute changes; runtime orchestration remains a CAYU integration task.
