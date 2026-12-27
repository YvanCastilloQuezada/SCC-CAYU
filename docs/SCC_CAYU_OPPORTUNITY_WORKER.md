# SCC-CAYU opportunity worker

## Authority boundary

- SCC is the only authority for project identity, authorization, dispatch intents, token reservations, approvals, lifecycle decisions and acceptance.
- CAYU 0.28.0 is the only execution engine. It owns native durable tasks, worker leases, workflow sessions, recovery and ArtifactStore.
- CAYU's adapter is a client of SCC. It cannot create, renew, revoke or approve SCC authorizations.
- No IPC gateway or parallel task engine is part of this integration. SCC submits through one authenticated CAYU HTTP machine route.

## Dispatch and authorization

CAYU exposes the machine-to-machine route:

`POST /app/internal/scc/opportunity-evaluations`

The route requires `Authorization: Bearer $CAYU_SCC_DISPATCH_TOKEN`. It is not an operator/browser identity route.

The submission adapter uses SCC's fenced dispatch-intent lifecycle. SCC reserves the deterministic CAYU task identity before the task becomes visible to the worker. Retries recover the same task ID and verify immutable input; a different payload for the same intent is rejected.

Before model execution, the worker's read-only `SCCAuthorizationAdapter` fetches the canonical authorization and dispatch intent from SCC:

- `GET /v1/execution-authorizations/{authorization_id}`
- `GET /v1/execution-dispatch-intents/{intent_id}`

It recomputes the canonical request digest and checks authorization decision, expiry, revocation, project/plan/task scope, policy version, token limit, submitted intent state, runtime name and exact CAYU task ID. Any missing, stale, mismatched or unreachable SCC record blocks execution. The workflow repeats authorization verification at phase boundaries.

## One worker

The only worker implementation is `cayu-app/operations/opportunity_worker.py`.

It uses CAYU's native `run_task_worker()` and claims only `scc.opportunity.evaluate`. The old duplicate worker implementation and Unix IPC dispatch path are removed. CAYU's required `operations/workers.py` scaffold path remains only as a compatibility shim that re-exports the single implementation.

Operational guarantees retained from the previous worker:

- Checks all five required agents and both configured GPU model endpoints before claiming tasks.
- Uses CAYU's native 300-second task lease.
- Runs one opportunity at a time.
- Uses a one-hour handler timeout.
- Reconciles abandoned work after 120 seconds and allows at most two restarts.
- Uses a stable workflow-session ID derived from the deterministic CAYU task ID.
- Completes the task through `complete_managed_task()` only after `workflow.completed`.
- Persists authorization, intent, runtime, project, plan, SCC task, digest and policy-version correlation in the CAYU result.

The worker is not started implicitly by `build_app()` or the HTTP server. It is registered as the named native CAYU worker `opportunity` in `[tool.cayu.workers]`, with one process in `[tool.cayu.worker_processes]`. Start it through CAYU's worker CLI so CAYU owns application construction, signal handling and bounded cooperative shutdown. The worker now emits flushed JSONL diagnostics to stderr for startup, runtime preflight, task claim, authorization, completion, stop and fatal failure. The diagnostics never print bearer tokens or secret values:

~~~bash
cd SCC-CAYU/cayu-app
uv run --no-sync cayu worker opportunity
~~~

The CAYU server and worker must use the same durable CAYU database and artifact store.

## Required configuration

CAYU server:

- `CAYU_SCC_DISPATCH_TOKEN`: machine-to-machine secret accepted by the dispatch route.
- `CAYU_OPERATOR_USERNAME` and `CAYU_OPERATOR_PASSWORD`: required by the non-development CAYU server.
- `SCC_API_BASE_URL`: SCC API base URL.
- `SCC_API_BEARER_TOKEN`: CAYU service credential for read-only authorization verification.
- `SCC_API_TIMEOUT_SECONDS`: optional positive HTTP timeout.
- `SCC_API_ALLOW_INTERNAL_HTTP=true`: explicit opt-in only when using non-loopback internal HTTP.

SCC server:

- `CAYU_SCC_DISPATCH_URL`: complete CAYU machine route URL.
- `CAYU_SCC_DISPATCH_TOKEN`: same shared dispatch secret.

Keep secrets in the deployment secret manager or protected environment. Never commit them.

## Dual-GPU assignment

| Agent | GPU | Endpoint |
|---|---|---|
| `opc.strategy` | RTX 3060 12 GB | `http://127.0.0.1:11810/v1` |
| `sdlc.financial_feasibility` | RTX 3060 12 GB | `http://127.0.0.1:11810/v1` |
| `sdlc.committee_moderator` | RTX 3060 12 GB | `http://127.0.0.1:11810/v1` |
| `sdlc.technical_feasibility` | RTX A400 4 GB | `http://127.0.0.1:11811/v1` |
| `sdlc.red_team` | RTX A400 4 GB | `http://127.0.0.1:11811/v1` |

The two model servers remain independent. No VRAM aggregation or multi-GPU model loading is configured. The worker verifies both exact model IDs from each endpoint's `/v1/models` response before claiming work.

See [Dual-GPU Opportunity Runbook](DUAL_GPU_OPPORTUNITY_RUNBOOK.md) for deployment commands.

## Workflow and acceptance

The five phases are three independent assessments, Red Team challenge, integrator synthesis, deterministic dossier verification and ArtifactStore publication/readback. SCC retains the final governance decision. A CAYU workflow result is not investment approval, funding authorization or permission for external side effects.

CAYU applies the SCC token ceiling through native per-step `RunLimits` with session scope. SCC must reconcile actual usage from durable CAYU execution evidence before settling its token reservation. Missing or incomplete usage must not be treated as zero.

## Validation boundary

GitHub Actions unit/contract tests do not prove live Gemma inference, GPU throughput, production credentials, recovery under a real process kill or the complete SCC-to-CAYU transaction. Those require a controlled end-to-end run with both local model servers and the SCC API available.


## SCC readback contract

The same machine credential protects two read-only routes used after dispatch:

- `GET /app/internal/scc/opportunity-evaluations/{cayu_task_id}`
  - Returns the durable task identity, status, immutable input, SCC metadata and result.
- `GET /app/internal/scc/opportunity-evaluations/{cayu_task_id}/artifacts/{artifact_id}`
  - Reads only the artifact named by the task's published receipt.
  - Checks the CAYU task ID, project, plan, SCC task, request, authorization, dispatch intent, digest, ArtifactStore ID, filename, content type and SHA-256 before returning bytes.
  - The response is bounded to 512 KiB and carries the exact artifact bytes as base64.

The completed task result exposes the receipt and measured usage as top-level result fields. Usage is read from CAYU's durable session accounting for all five model sessions. If any session has missing or unmeasured model usage, the workflow blocks the SCC handoff before publishing the dossier. It never substitutes zero for unknown usage.

SCC's readback transport decodes the artifact bytes and independently verifies their content digest. The complete reconciliation and budget settlement remain SCC responsibilities; these HTTP routes do not settle a reservation or accept the dossier.


## Editable SCC dependency and frozen environment validation

The generated `cayu-app` declares the local `scc-governance` package as an editable dependency. Keep that declaration synchronized with `cayu-app/uv.lock`; otherwise a frozen sync can omit `scc_core` and imports from `operations.scc_task_worker` fail even though the source package exists in the monorepo.

Reproducible setup from the repository root:

~~~bash
cd cayu-app
uv lock --python 3.14.4
uv lock --check
uv sync --frozen --python 3.14.4 --group dev

uv run --frozen --no-sync python -c "import scc_core; print(scc_core.__file__)"
uv run --frozen --no-sync python -c "import operations.scc_task_worker; print('SCC native worker import OK')"
~~~

Do not use a manually expanded `PYTHONPATH` to compensate for a missing editable dependency. The OPC test invocation below adds its source path only because the suite is launched from the CAYU app environment:

~~~bash
uv run --frozen --no-sync pytest -q -rs
PYTHONPATH=../packages/opc_agents/src uv run --frozen --no-sync pytest -q -rs ../packages/opc_agents/tests
~~~

The SCC governance package has its own test extra and can be validated independently:

~~~bash
cd ../packages/scc_governance
uv run --python 3.14.4 --extra test python -m pytest -q -rs
~~~

Local validation evidence recorded on 2026-12-25:
- CAYU app: **47 passed**.
- OPC Agents: **261 passed**.
- SCC Governance: **559 passed, 34 subtests passed**.
- The CAYU app test run emitted one Starlette/httpx deprecation warning; it did not fail a test.

These are local package-suite results, not authenticated end-to-end proof of SCC dispatch through a deployed CAYU 0.28.0 worker, and they do not establish authenticated CAYU executor identity. No production worker was enabled as part of this validation.


## SCC readback HTTP transport hardening — 2026-12-25

The SCC CayuOpportunityHTTPTransport read-only client now applies stricter input and network-boundary validation:

- Rejects base URLs containing user information, query strings, fragments, control characters, malformed ports or invalid absolute HTTP(S) structure.
- Preserves the existing HTTPS requirement for non-loopback hosts unless the explicit internal-HTTP opt-in is enabled.
- Rejects bearer tokens containing whitespace/control characters that could alter HTTP header framing.
- Requires a finite positive numeric timeout (booleans are not accepted as numbers) and a positive integer response-byte limit (booleans and fractional values are rejected).
- Refuses HTTP redirects rather than forwarding the SCC bearer token to a redirect target.
- Retains bounded response reads and JSON-object validation.

Adversarial regression coverage is in packages/scc_governance/tests/test_cayu_opportunity_http_transport_security.py: URL ambiguity, token/limit validation, redirect refusal (including proving the redirect target is not requested), and response-size enforcement.

**Validation status:** tests have been added; execution against the updated branch HEAD is pending. Do not claim this hardening validated until the focused test module and complete SCC Governance suite pass on the exact reported SHA. These checks do not establish CAYU executor identity or live SCC-to-CAYU E2E execution.


## Ajuste de compatibilidad de pruebas tras introducir rechazo de redirecciones — 2026-12-25

La validación del nuevo transporte confirmó 13 pruebas de seguridad y 58 pruebas focalizadas aprobadas. La suite completa encontró tres pruebas de transporte existentes que seguían simulando la antigua llamada directa a urlopen. El transporte ahora usa un opener con handler que rechaza redirecciones, por lo que esos mocks ya no interceptaban la llamada.

Se actualizaron los tres tests en test_cayu_opportunity_http_transport.py para simular urllib.request.build_opener().open(), manteniendo las comprobaciones de cabecera Bearer, ruta de lectura de tarea, bytes de artefacto y rechazo de digest incorrecto.

Commit: 3b6de74c63e24b94536b621fac87f53d98df1376.

**Validación pendiente:** repetir el módulo HTTP completo y la suite completa SCC Governance en el HEAD que incluya esta corrección. No declarar suite verde hasta disponer de ese resultado.


## Worker diagnostics and SQLite configuration — 2026-12-27

The worker emits structured JSON Lines to stderr:
- `worker_starting`: PID-derived worker ID, task type, cwd and recovery mode.
- `runtime_preflight_started` / `runtime_preflight_passed`: registered agents and GPU preflight outcome.
- `worker_polling_started`: concurrency, native CAYU lease and polling interval.
- `task_claimed`, `authorization_verified`, `task_completed`.
- `worker_start_failed` and `worker_failed`: error type and message before re-raising.

The worker does not print credentials, bearer tokens or secret values. Redirect stderr/stdout from the CAYU worker process to the deployment log and preserve the process exit code.

Observation writes no longer create an implicit database at `/tmp/scc-phase-d/scc.sqlite3`. They use `SCC_DATABASE_PATH` (preferred) or the legacy `SCC_DB_PATH`. If neither is configured, the optional observation is explicitly skipped and a diagnostic event is emitted. Configure the path to the same durable SCC SQLite file used by the SCC service; do not point it to a separate ephemeral database.

The worker's native task lease is 1800 seconds in this branch. This is distinct from the SCC dispatch-intent submission claim lease. Tests and runbooks must not silently substitute the old 300-second value.


## Corrección de diagnóstico y arranque — 2026-12-27

El entry point configurado en `cayu-app/pyproject.toml` es `operations.opportunity_worker:run_opportunity_worker`; se debe iniciar con `uv run --no-sync cayu worker opportunity` desde `cayu-app`. No basta con ejecutar `build_app()` ni con iniciar el servidor HTTP. El HTTP server crea la app y almacena tareas, pero no arranca el worker.

El worker ahora emite eventos JSONL con flush explícito a stderr. Diagnóstico mínimo:
1. Confirmar proceso CLI `cayu worker opportunity`.
2. Confirmar evento `worker_starting`.
3. Confirmar `runtime_preflight_passed`.
4. Confirmar `worker_polling_started`.
5. Después del dispatch, confirmar `task_claimed`, `authorization_verified` y `task_completed` o `worker_failed`.

Si el task queda PENDING y no aparece `task_claimed`, investigar primero que el worker CLI esté realmente activo y que server/worker compartan la misma base SQLite CAYU y cwd/configuración. Un `202` de dispatch acredita aceptación de la solicitud, no claim ni ejecución.

No se debe atribuir el fallo a buffering sin comprobar los eventos. El worker anterior no emitía mensajes de startup, por lo que un log vacío no distinguía entre no-arranque y polling inactivo.

### SQLite y dependencias

La configuración de sesión CAYU es SQLite (`data/cayu.db`). SCC también debe usar un archivo SQLite persistente único, configurado de forma coherente. No crear otra base de observaciones temporal. El worker usa `SCC_DATABASE_PATH` preferentemente y mantiene `SCC_DB_PATH` como compatibilidad. Si ambas faltan, la observación opcional se omite con diagnóstico.

El `pyproject.toml` actual todavía declara `cayu[otel,postgres,server]`. Aunque no implica que el runtime use PostgreSQL, instala el extra de PostgreSQL y contradice la decisión SQLite-only. Debe retirarse junto con regeneración y comprobación de `uv.lock`; no editar el lock a mano ni instalar `psycopg` como requisito operativo.

El worker nativo usa lease de tarea CAYU de 1800 segundos. No confundir con el lease del intent SCC.
