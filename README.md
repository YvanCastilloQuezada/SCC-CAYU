## Estado de integración vigente — 2026-12-27

Las quince capacidades transversales y de plataforma están declaradas **implementadas e integradas** en la línea canónica. La matriz y los límites de aceptación están centralizados en [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), sección “Estado consolidado de capacidades”. No se deben reabrir como diseños pendientes ni duplicar sus motores.

**Distinción obligatoria:** integración de código no equivale a E2E aceptada. La ejecución integral SCC HTTP → CAYU HTTP → worker nativo → ArtifactStore/recibo v2 → readback/reconciliación y recovery continúa como gate de aceptación. No declarar E2E PASS ni producción habilitada hasta ejecutar esa corrida en el mismo SHA y conservar evidencia.

# SCC-CAYU

**Documento rector canónico:** [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md). Define arquitectura, ciclo general, rutas A/B/C, Design Package y programa de ocho líneas E2E. Esta rama de integración incorpora la revisión 1.6.0.

**CAYU 0.28.0 is the operational engine. SCC is the governance layer.**

This repository integrates SCC Governance with the upstream CAYU 0.28.0 runtime. SCC is the governance authority; CAYU is the sole operational engine. The transversal capabilities and their integration status are summarized above and specified in the canonical root documents.

## Architectural boundary

- **CAYU** owns agents, model providers, tasks, sessions, tools, workers, knowledge, memory, recovery, evaluations, and execution.
- **SCC** owns business/project governance: portfolio, lifecycle stages, budgets, decisions, approvals, acceptance, and oversight. The native integration uses one authenticated CAYU HTTP adapter; SCC remains the sole governance authority.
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

For the six-contribution SCC opportunity workflow, configure the two local inference endpoints and exact model IDs as documented in [Dual-GPU Opportunity Runbook](docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md). The worker checks both `/v1/models` endpoints before it claims a task. Do not put credentials or local environment files in Git.

Run local validation:

```bash
bash scripts/validate.sh
```

Run locally after configuration:

```bash
uv run cayu serve --dev
```

The development server is for trusted local use only. Do not expose it to a network. For an authenticated deployment, configure the operator credentials and run `cayu serve` without `--dev`.

## Flujo de ingreso y evaluación de encargos

El usuario presenta el pedido al Copiloto. SCC lo registra administrativamente sin aprobarlo. Memory Manager recupera contexto; Project Director dirige la clasificación y los estudios de Discovery, prefactibilidad y factibilidad. SCC toma la decisión de inversión/intervención antes de formalizar objetivos y alcance. Después siguen definición, diseño, revisión, Snapshot, autorización exacta, ejecución CAYU y aceptación SCC/QCID. Registro, decisión de inversión y autorización de ejecución son actos distintos.

La secuencia normativa y los criterios de transición están en [00-SCC-CAYU-REFINAL.md, sección 7](00-SCC-CAYU-REFINAL.md#7-flujo-operativo-integrado--secuencia-de-ingreso-evaluación-y-ejecución).

## SCC native opportunity execution

The integration uses CAYU 0.28.0 native tasks, one recoverable worker and ArtifactStore behind one authenticated HTTP machine route. It does not add a second task engine or governance database.

- [Opportunity worker and authority boundary](docs/SCC_CAYU_OPPORTUNITY_WORKER.md)
- [Governed reconciliation, QCID event evidence and executor-identity boundary](docs/governance/SCC_OPPORTUNITY_RECONCILIATION_WORKER.md)
- [Project intake and agent routing](docs/PROJECT_INTAKE_AND_AGENT_ROUTING.md)
- [Project Director monitoring, schedule and optimization contracts](docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md)
- [Master schedule governance and standards alignment](docs/PROJECT_MASTER_SCHEDULE_GOVERNANCE.md)
- [Project Director system master handoff](MASTER-PROJECT-HANDOFF.md)
- [Executable design standard enforcement](docs/DESIGN_STANDARD_ENFORCEMENT.md)
- [Dual-GPU six-agent runbook](docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md)
- Task type: `scc.opportunity.evaluate`
- Six model-backed contributions: Strategy, Technical Feasibility, Financial Feasibility, Red Team, Integrator and independent SCC Reviewer.
- RTX 3060 / Gemma 4 12B: Strategy, Financial Feasibility and Integrator.
- RTX A400 / Gemma 4 E2B: Technical Feasibility, Red Team and independent SCC Reviewer.
- The worker verifies both live model IDs before claiming tasks.

SCC remains responsible for authorization, token budget, dispatch, evidence verification, reconciliation and final acceptance. CAYU cannot approve funding or external side effects. The dossier remains pending SCC human review.

The current GitHub Actions workflow passes the OPC-agent and CAYU-app jobs, including authorization-adapter, dispatch and dual-GPU preflight contract tests. This does not prove live inference or throughput on a deployment host; a local end-to-end run is still required.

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

## SCC Governance service

The repository now contains a separately deployable SCC Governance API service. It is not embedded in the CAYU process and uses its own persistent `scc_data` volume and loopback port 8001. CAYU remains on port 8000 and retains its own `cayu_data` volume.

The SCC service startup requires:

- `SCC_DATABASE_PATH`: absolute persistent SQLite path;
- `SCC_API_BEARER_TOKEN`: independent service-boundary secret (minimum 32 bytes);
- `SCC_WORKLOAD_TOKEN_KEYS`: protected JSON key configuration for short-lived HMAC-SHA256 workload tokens.
- `CAYU_SCC_DISPATCH_TOKEN`: an independent bearer secret protecting the inbound SCC-to-CAYU opportunity dispatch route. It must not be reused as the SCC API token or workload HMAC key.

Worker lifecycle routes additionally verify issuer, subject, audience, motor, permissions, expiry and one-time JTI consumption, then check the active SCC Motor Registry binding. The offline `scc-admin bootstrap-motor` command creates the initial motor/binding exactly once; its operator label is an audit assertion, not proof of human identity.

The service's current deployment runtime is deliberately unavailable for productive dispatch. Human approval routes and Route C C11 remain fail-closed until a trusted human identity provider, ledger credential resolver and contextual SCC policy are composed. CAYU HTTP Basic authenticates only the CAYU Developer Dashboard operator; it is not SCC human or worker identity.

Build and start the isolated services only after replacing every placeholder in `.env` with separately generated secrets:

```bash
cp .env.example .env
# Replace all placeholders; never commit .env.
docker compose build
docker compose up -d
curl --fail http://127.0.0.1:8001/healthz
```

Do not treat `/healthz` as readiness or authorization proof. Bootstrap and live worker lifecycle tests must be performed against a disposable test database before any production use.

### D3 — preparación gobernada del encargo

The optional `POST /v1/lifecycle/preparations` route is available when the host injects the OPC `build_lifecycle_preparation_adapter()`. It assembles project/plan/task scope with Project Director, Project Memory and Copilot Memory from the same canonical SQLite database. Preparation evidence is digest-bound and appended to the existing SCC `audit_events`; exact retries are idempotent. The result remains `PREPARED_PENDING_SCC_APPROVAL`: preparation does not approve, authorize, dispatch or execute work.

### Resource-scoped governance decisions

`GovernanceResourceStore` persists immutable project-profile and preparation-bundle revisions in the canonical SCC SQLite file. `GovernanceDecisionService` binds APPROVE/REJECT/REVOKE decisions to an exact resource revision and digest, with append-only records and revocation checks. Its authorization resolver is mandatory and host-injected; it does not create default role grants or an HTTP approval endpoint. The composition factory returns both services over the same `SQLiteStore`.

### Development identity only

The local `scc-dev-idp` CLI and resolver are disabled by default. They require `SCC_ENVIRONMENT=development` and `SCC_DEV_IDP_ENABLED=true`. They are for local tests only, not production identity. CAYU BasicAuth, service bearer tokens and workload HMAC remain separate identities.

## Model provider and capability integration

IK_llama.cpp is available as an **optional, explicitly selected CAYU 0.28.0 model provider** through its OpenAI-compatible `/v1` API. Configure `CAYU_PROVIDER=ik-llama`, `IK_LLAMA_BASE_URL`, and an exact `CAYU_MODEL` identifier exposed by the selected server. This is a provider capability, not a second runtime or a dynamic multi-capability router.

The repository also contains a 23-capability connection matrix and an integration plan for OpenCode phases 1–5. Those documents are a planned integration map, not evidence that all 23 capabilities are already implemented or operational. Capability selection must continue to use CAYU's public interfaces and SCC's authorization boundary.

## Scope exclusions

The repository does not add a second agent framework, custom task engine, second dispatch ledger, custom memory store, or privileged host executor. SCC is the governance API and CAYU 0.28.0 remains the only operational engine. No production human IdP, secrets, productive runtime adapter or automatic lifecycle advancement is claimed.

## Ruta A — Producto nuevo

La definición rectora vigente de Ruta A tiene **12 fases A1–A12**, desde recepción, discovery, prefactibilidad y factibilidad hasta autorización SCC, ejecución CAYU, verificación, aceptación y operación. La definición canónica y sus entregables están en [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), sección 6.2.

`docs/ROUTE_A_STAGES_05_10.md` conserva contratos especializados de las actividades A5–A10 del diseño anterior como especificación detallada de entregables y controles donde siguen siendo aplicables. No sustituye ni reduce las doce fases canónicas. Los contratos son registros de gobierno, no un motor de ejecución: no autentican por sí mismos a los revisores, no autorizan gasto ni ejecutan despliegues.

## Ruta B — Producto existente

La definición rectora vigente de Ruta B tiene **12 fases B1–B12**, desde identificación e inventario de solo lectura hasta intervención autorizada, verificación, aceptación y operación. La secuencia canónica está en el documento rector, sección 6.3.

`docs/ROUTE_B_EXISTING_PRODUCT.md` conserva siete agrupaciones funcionales especializadas de diagnóstico, evaluación, estrategia, arquitectura, ejecución, validación y operación. Esas agrupaciones se mapean sobre las doce fases canónicas; no constituyen una ruta competidora ni deben renumerarse como si fueran doce etapas independientes. Los contratos están en `packages/opc_agents/src/opc_agents/route_b.py` y sus pruebas en `packages/opc_agents/tests/test_route_b.py`.


## Ruta C — Iniciativa híbrida

La Ruta C combina una capacidad nueva con intervención o dependencia de activos existentes. Se organiza en workstreams nuevo, existente y compartido/interfaz, con una línea base as-is, arquitectura integrada to-be, contratos, seguridad, migración, pruebas y aceptación diferenciada. Su secuencia de doce fases está definida en el documento rector. No crea un tercer motor operativo.

## Programa E2E y estado de evidencia

El documento rector establece ocho líneas de trabajo: consolidación, continuidad Project Director–CAYU–QCID, conexiones empresariales, pruebas, reconciliación documental y corridas E2E de Ruta A, B y C. Las pruebas escritas no se consideran ejecutadas. Los resultados históricos de distintos commits no se agregan. Cada corrida requiere Snapshot/digest, autorización SCC, Dispatch Intent, identidad de ejecutor verificable, recibos, artefactos, pruebas, QCID y aceptación SCC. El puente de despacho de oportunidad utiliza `CayuApp.create_task_operation()` y `TaskCreationOperation` para crear/recuperar la tarea mediante la operación nativa. La integración de ese mecanismo no sustituye la aceptación E2E: siguen pendientes la corrida multiproceso completa, readback autenticado, reconciliación y recuperación ante interrupciones.
