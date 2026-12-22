# SCC-CAYU

**CAYU 0.28.0 is the operational engine. SCC is the governance layer.**

This repository starts a clean implementation. It does not copy the former SCC execution engine. It uses the upstream Cayu scaffold and runtime, and adds only deployment, configuration, acceptance, and future governance integration around documented Cayu interfaces.

## Architectural boundary

- **CAYU** owns agents, model providers, tasks, sessions, tools, workers, knowledge, memory, approvals, recovery, evaluations, and execution.
- **SCC** (future integration) owns business/project governance: portfolio, lifecycle stages, budgets, decisions, approvals, acceptance, and oversight.
- SCC must not reimplement CAYU runtime capabilities or access Cayu's internal database directly.
- CAYU remains operable if SCC is unavailable. SCC retains governance records if CAYU is unavailable.
- The target **Project Director** is a project-level direction capability, not a second runtime or scheduler. It maintains the project baseline and coordinates the lifecycle through SCC governance and CAYU's native execution interfaces. Its implementation is not yet demonstrated on `main`.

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

## Project records

- [MASTER-PROJECT-HANDOFF.md](MASTER-PROJECT-HANDOFF.md) — master handoff dossier: project objective, architecture, investigation findings, exact repository map, PR/evidence status, risks and implementation plan. **Read this first when resuming work.**

- [Documentation and evidence index](docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md) — cross-repository navigation, branch/PR status, verified CI evidence, stale-document register and next audit targets. Read this first to avoid repeating searches.

- [Project direction, lifecycle, and durable memory architecture](docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md) — project continuity, six transversal capabilities and governed request-to-acceptance lifecycle.\n- [AI Software Factory Operating Standard](docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md) — normative software-company operating model, departments, quality gates, QCID, metrics, calculator acceptance and implementation sequence. Design baseline; not an implementation claim.
- [Strategic foundation and product roadmap](https://github.com/YvanCastilloQuezada/SCC-CAYU/blob/docs/strategic-foundation-operating-model-20261221/docs/strategy/README.md) — vision, product portfolio, maturity levels, runtime/capability strategy, risks and strategic roadmap (PR #17; strategic planning, not implementation evidence).
- [24-product installation register](docs/INSTALLATION-REGISTER-24-PRODUCTS.md) — inventory and evidence status for the centralized external components. The register currently distinguishes 23 identified products from one unresolved inventory slot.
- [ADR-0003: Governed external components](docs/adr/ADR-0003-governed-external-components.md) — rules for integrating external capabilities without duplicating SCC or CAYU responsibilities.
- [SCC–CAYU Integration Contract](docs/SCC-CAYU-INTEGRATION-CONTRACT.md) — proposed governance/runtime boundary, authorization envelope, lifecycle projection, idempotency, evidence, and acceptance criteria. The contract is not implemented.
- [CAYU 0.28.0 interface mapping](docs/CAYU-0.28.0-SCC-INTERFACE-MAPPING.md) — source-inspected scoped resource router, policy hook, task operations, and unresolved implementation gaps.

## Repository layout

- `cayu-app/`: generated application from the official Cayu 0.28.0 scaffold.
- `scripts/`: repeatable bootstrap, validation, provider smoke, and operations helpers.
- `deploy/`: Docker entrypoint and healthcheck.
- `docs/`: architecture, operations, security, and acceptance contracts.

## Scope exclusions

This first iteration does not add an SCC API, a second agent framework, a custom model router, a custom memory store, a custom task engine, or a privileged host executor. Those would duplicate or bypass Cayu before its native capabilities have been demonstrated.

## Arquitectura (CAYU / SCC)

- **CAYU 0.28.0** = motor operativo.
- **SCC** = gobierno (autorizacion, correlacion, verificacion, liquidacion).

La dirección integral de proyectos y su modelo de memoria se especifican en [PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE](docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md).

Ver docs/adr/ADR-0001-cayu-motor-scc-gobierno.md y
docs/adr/ADR-0002-e2e-acceptance.md.

### Como correr los checks

    cd cayu-app
    uv run --no-sync cayu inspect --json
    uv run --no-sync cayu check --fail-on warning --json
    uv run --no-sync pytest
    uv run --no-sync cayu eval run
    uv run --no-sync cayu serve --dev
    # abrir http://127.0.0.1:8000/cayu/
