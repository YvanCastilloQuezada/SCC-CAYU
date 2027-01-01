# P4–P10 implementation reconciliation

**Branch:** `feat/p1-p10-world-class-foundation`  
**Baseline reviewed:** PR #82 head `493fe2301d4dec2d5baef9f061393b1f6057befc` (2026-12-31)  
**Purpose:** record implementation-level disposition of P4–P10 before claiming completion.  
**Authority:** SCC. **Execution engine:** CAYU 0.28.0. **Persistence:** existing canonical SQLite stores.

This document is an engineering status record, not a certification or a claim that the listed capabilities are complete.

## Executive status

| Workstream | Status | Evidence in this branch | Blocking gap |
|---|---|---|---|
| P4 — Active execution recovery | BLOCKED / PARTIAL | Existing CAYU worker lease/reconcile calls and SCC dispatch/receipt correlation | CAYU 0.28.x creation contract does not provide restartable declared tasks with exact operation identity and durable fencing. Do not enable `restart_abandoned` as a substitute. |
| P5 — Zero Trust security | PARTIAL / NOT ACCEPTABLE FOR PRODUCTION | SCC workload HMAC dispatch client, authorization contracts, security guard, fail-closed Vault client, typed secret accessors and focused Vault tests | Secret fallback is now opt-in and development-only; embedded defaults were removed. Still missing verified call-site adoption, rotation/revocation and real HTTP/process negative tests. |
| P6 — Five GitHub-derived capabilities | PARTIAL ADVANCED | Native CAYU specialist tasks/worker, Director plan coordinator, durable ArtifactStore publication/readback, baseline-bound analysis, planned verification and SCC artifact readback; route adapter gate now fails closed | Same-HEAD CI/E2E evidence is still pending; clarify loop and full runtime proof for all five references remain incomplete. Sandbox material is a contract/reference, not an operational sandbox. |
| P7 — End-to-end observability | PARTIAL | Instrumented Intake/Resolver, OpenTelemetry setup, structlog wrapper and Prometheus metric definitions | The new telemetry helpers are not proven to instrument the complete SCC → CAYU → worker → receipt → SCC reconciliation path. Metric endpoint/exporter wiring and trace propagation across process boundaries need verification. |
| P8 — Continuous quality engineering | PARTIAL | Existing GitHub Actions test workflow, pytest suites, pre-commit configuration, prompt fixture and SBOM artifacts | CI does not yet establish all security, resilience, prompt-evaluation, SBOM-validation and same-SHA evidence gates. No evidence that all new tools are installed and executed in CI. |
| P9 — Professional operator experience | NOT IMPLEMENTED (prototype only) | `cockpit/` browser-only prototype and lifecycle views | No authenticated backend integration; displayed source states explicitly say SCC/CAYU are not connected. No governed action or live operational data path. |
| P10 — Independent maturity evaluation | NOT STARTED | P10 objectives and reference frameworks in the program document | No independent assessor, evidence sampling, control register or reproducible maturity report exists. |

## P4 — Active recovery

The worker code calls CAYU's native `run_task_worker` with lease, abandoned-task reconciliation and restart options. That is not sufficient evidence of safe active recovery.

The existing upstream constraint is material: declared task creation rejects `restartable=True`, while the restart path requires restartable tasks. Do not mutate task state after creation, create a replacement task, bypass the native operation receipt, or invent a parallel worker/store.

**Disposition:** keep active recovery blocked until CAYU provides a versioned native contract that preserves the same task ID, operation digest, journal, receipt, claim generation and fencing semantics while permitting durable restart. Then prove crash/restart, stale-worker rejection, lease expiry, replay and exactly-one-logical-effect in a three-process E2E test.

## P5 — Zero Trust security

The Vault client and typed secret manager have received an initial fail-closed correction:
- Environment-variable fallback is disabled by default and requires explicit opt-in in development.
- A configured Vault authentication or read failure raises an error and does not downgrade to environment variables.
- Embedded development credentials/defaults were removed from the typed secret manager.
- Secret write failures raise a sanitized VaultClientError; path traversal is rejected.
- Focused Vault tests were added, but their execution on the current HEAD must be confirmed by CI.

Remaining P5 work: inspect and reconcile all production call sites so the typed secret manager is actually used where required; declare Vault dependencies consistently with the lockfile; add rotation/revocation and negative issuer/subject/audience, expiry, replay/JTI, scope/digest mismatch and cross-project tests against real HTTP/process boundaries.

The SCC workload identity and exact Snapshot/authorization binding remain the authoritative control plane. The OPC SecurityGuard must not be treated as a replacement for SCC authorization. Do not claim Zero Trust complete until the remaining tests exercise those real boundaries.

## P6 — Five capability references

Use the five references as methods and contracts, not as five installed platforms:

1. Spec Kit — SDD, templates, presets and consistency analysis.
2. Spec Kitty — work packages, traceability, isolation and review.
3. Docker Sandbox Kit Spec — sandbox capability/security/conformance contracts.
4. Spec Kit Agent Skills — specify, baseline, clarify, analyze, checklist and converge.
5. Spec Kit Extensions — impact, compatibility, regression, migration, rollback and change-type workflows.

Existing specification components cover portions of these capabilities. The capability matrix must map each capability to its existing owner, contract, input/output, persisted evidence and conformance test. A reference document or a test fixture alone is not implementation. No new orchestration engine, registry or sandbox runtime is authorized by P6.

## P7 — Observability

The telemetry modules currently provide helper setup and metric definitions. The existence of those modules does not prove complete instrumentation.

Required trace context across process boundaries:
`request_id → project_id → snapshot_digest → authorization_id → operation_id → task_id → claim_generation → worker_id → receipt_id → reconciliation_id`.

Required checks:
- Propagate and validate trace/correlation context at SCC/CAYU HTTP boundaries.
- Instrument real operations, including failures, retries, lease loss and reconciliation.
- Expose metrics from the actual service process, with bounded-cardinality labels.
- Ensure logs redact bearer tokens, workload secrets, prompt contents and sensitive payloads.
- Demonstrate one cross-process trace and one failed/recovered operation with matching identifiers.

## P8 — Continuous quality engineering

The current workflow runs package test suites and a container liveness check. The presence of pre-commit hooks is not evidence that CI executes them. Prompt evaluation and SBOM generation must be deterministic, fail on invalid output and be bound to the tested commit/artifact.

Required gates:
- Ruff, formatting and type checks on the relevant packages.
- Unit, contract, integration and targeted multi-process E2E tests.
- Security negative tests and resilience/fault-injection tests.
- Prompt evaluation using the exact registered prompt version and digest; no simulated judge result.
- SPDX and CycloneDX schema validation against the exact build artifact and dependency lockfiles.
- Publish a test/evidence manifest containing commit SHA, tool versions, commands, exit codes and artifact digests.
- Treat skipped/xfail tests as non-passing for critical gates.

## P9 — Operator cockpit

The existing cockpit is explicitly a browser-only prototype. It must remain read-only until server-side adapters expose canonical SCC/CAYU data under authenticated identities.

Required increments:
- Read-only API integration for projects, routes, governance decisions, tasks, workers, receipts, artifacts and audit events.
- Clear freshness and source indicators; distinguish unavailable from empty.
- RBAC/ABAC and server-side authorization for every action.
- Governed action confirmation and immutable audit trail.
- Accessibility, responsive behavior, error states and operational diagnostics.

Do not add mock data that looks like live production data.

## P10 — Independent maturity assessment

P10 is an assessment deliverable, not a self-awarded badge. Use ISO/IEC 25010, ISO/IEC 27001, ISO/IEC 42001 and NIST SSDF as reference frameworks only; do not imply certification or compliance.

The assessment register must include control ID, criterion, applicability, owner, evidence reference/digest, assessor, result (`DEMONSTRATED`, `PARTIAL`, `NOT_DEMONSTRATED`, `NOT_APPLICABLE`), risk, remediation and reassessment date. Independent review and evidence sampling are required before any maturity claim.

## Immediate execution order

1. P5: remove unsafe default-secret behavior and make fallback explicit and development-only; add negative tests.
2. P6: complete the capability-to-existing-component traceability matrix and conformance checks.
3. P7: wire telemetry to real process boundaries and verify correlation without secret leakage.
4. P8: make CI execute the quality/security/prompt/SBOM gates and bind results to the exact SHA.
5. P9: define and implement authenticated read-only cockpit adapters before governed actions.
6. P10: prepare the evidence register only after P4–P9 have objective artifacts.
7. P4 remains blocked on the upstream CAYU native restartability/fencing contract; continue the contract request and integration design without bypassing it.

## Non-negotiable acceptance rules

- No parallel engine, worker runtime, governance store or authorization authority.
- No production enablement.
- No claims of completion based only on filenames, docs, fixtures or historical CI.
- No reuse of CI results from a different commit SHA.
- All changes require focused positive and negative tests, readback where persistence applies, and updated documentation.

## 10. Revisión adicional P5/P7 — 2026-12-31

### P5 — límite de integración de secretos

Se inspeccionaron `packages/opc_agents/src/opc_agents/security/vault_client.py`, `secret_manager.py`, `cayu-app/configuration/settings.py` y `cayu-app/configuration/providers.py`.

Hallazgo: el VaultClient de OPC es fail-closed, pero CAYU resuelve actualmente sus credenciales de proveedor a través de sus funciones de configuración nativas (`configured_chat_api_key`, `configured_openai_api_key`, `configured_anthropic_api_key`, `configured_gateway_api_key`, `configured_ik_llama_api_key`, etc.). No se encontró evidencia de que `SecretManager` sea el proveedor de esas funciones. Por tanto, la corrección del VaultClient no demuestra que los secretos usados por el runtime CAYU estén gobernados por Vault.

Decisión: no acoplar por suposición ni cambiar el contrato de proveedores CAYU. Antes de integrar, se necesita un contrato explícito de resolución de secretos que preserve precedencia, compatibilidad de desarrollo y fail-closed en despliegue, seguido de pruebas de configuración y de proveedor. Hasta entonces P5 sigue parcial.

### P7 — telemetría existente y brecha de propagación

Se inspeccionaron `packages/opc_agents/src/opc_agents/telemetry/tracer.py`, `logging.py`, `metrics.py` y `tests/test_telemetry.py`.

Capacidades existentes: proveedor OpenTelemetry con exportador de consola o OTLP; logging estructurado con inclusión condicional de trace_id/span_id; contadores e histogramas Prometheus para intake y resolución.

Brecha: los tests existentes ejercitan IntakeAnalyzer y GlobalResolver, no la cadena empresarial SCC → CAYU → worker → receipt → reconciliación. El módulo de métricas expone etiquetas recommendation, anomaly_type y severity; no se ha demostrado un control de cardinalidad para valores de esas etiquetas. Tampoco se ha verificado propagación de contexto W3C a través de las llamadas HTTP entre procesos.

Decisión: P7 permanece parcial. No añadir otro runtime de observabilidad. El siguiente incremento debe instrumentar los límites HTTP y operaciones ya existentes, propagar trace context y correlacionar los identificadores de negocio sin convertir project_id, request_id, task_id o receipt_id en etiquetas Prometheus de alta cardinalidad.

### Estado de validación

Los cambios P6 y sus pruebas se encuentran en la rama de la PR #82. La ejecución de CI asociada al HEAD anterior estaba pendiente; no se debe presentar como verde. Esta revisión P5/P7 es análisis estático de los archivos citados y no sustituye ejecución de pruebas.

## 11. CI evidence update — 2026-12-31

PR #82 HEAD `527bd64933eae430ad62f4f0484de4e24ef6de57` was evaluated by
workflow run `52920409699` (attempt/run 4997). The run completed with failure:

| Job | Result | Evidence |
|---|---|---|
| `cayu-app (tests + check + OPC ArtifactStore)` | FAILURE | `cayu check` passed; pytest: 2 failed, 175 passed |
| `opc_agents (unit tests; adapter tests in cayu-app)` | SUCCESS | test step passed |
| `scc-container (build + isolated liveness smoke)` | SUCCESS | compose validation, image build and liveness passed |
| `scc_governance (imported SCC core tests)` | SUCCESS | complete governance suite passed |

The two failing tests were:
- `test_specification_worker_executes_task_in_independent_process_and_reopens_sqlite`
- `test_project_director_specification_is_published_and_read_back_from_real_scc_process`

Both reached native CAYU worker completion and failed when the coordinator
applied the full Route A adapter to a two-contribution phase specification.
The adapter rejected the missing eight-section dossier. Neither test reached
SCC artifact publication/readback. Therefore this run does **not** demonstrate
the enterprise publication E2E.

The corrective contract is recorded in
`docs/SPECIFICATION_VALIDATION_SCOPE_CONTRACT.md`. It separates
phase-scoped specification validation from complete-route dossier validation,
preserves the strict eight-section Route A gate, and permits two distinct
specialists to cover multiple sections only through typed per-requirement
section identity. Implementation and same-HEAD CI remain pending.

The stale coordinator docstring was corrected in commit
`0ad2556cc17ed685d9fe8943d03e90461bf14a2c`. The validation-scope contract
was added in commit `db933c365b5bd26366a4bc09509211e3f664ef97`.
These commits are newer than the failed run and have not yet been validated
by CI. Do not reuse the earlier run as evidence for the newer HEAD.


## 12. P8–P10 implementation increment — 2026-12-31

### P8 — Continuous quality engineering

Added `.github/workflows/p8-quality.yml` with two isolated gates:
- Static quality: Ruff lint and format checks over SCC governance, OPC Agents and CAYU; prompt policy/registry contract tests run from the locked OPC environment.
- Supply-chain evidence: CycloneDX SBOM generation from the checked-out source and validation against the official CycloneDX 1.6 JSON schema; the SBOM is retained as a SHA-named workflow artifact.

The first run exposed an invalid third-party validation action reference during job setup. That was a workflow integration defect, not a source vulnerability. The action was replaced with schema validation using the official CycloneDX JSON schema. The corrected workflow has not yet produced a successful exact-HEAD run. Ruff lint/format are new gates and may expose existing debt; their result must be inspected and remediated rather than bypassed.

The existing `scripts/evaluate_prompts.py` is explicitly unsuitable as an acceptance gate: its own implementation states that the analyzer response is simulated and does not inject the registered prompt into a live model. It must not be treated as real prompt evaluation. P8 therefore gates prompt contract tests only; real provider evaluation remains separate until a live provider and reproducible evaluator are configured.

**Status: PARTIAL.** New gates are committed; exact-HEAD successful execution, secret scanning, coverage baseline and evidence manifest remain outstanding.

### P9 — Operator cockpit

Added `docs/P9_COCKPIT_AUTHENTICATED_READ_ONLY_CONTRACT.md`. It defines canonical SCC/CAYU resource projections, freshness semantics, service identity, project-scope authorization, redaction, bounded pagination and negative tests. The existing browser-only cockpit remains disconnected. No unauthenticated adapter or mock live data was introduced.

**Status: CONTRACT PREPARED / IMPLEMENTATION NOT DEMONSTRATED.** Server-side authenticated adapters, canonical readback, UI freshness/error states and authorization tests remain outstanding. P9 is not complete.

### P10 — Independent maturity assessment

Added `docs/P10_INDEPENDENT_MATURITY_ASSESSMENT_REGISTER.md` with control IDs, criteria, framework references, owners, evidence/digest slots, assessor, disposition, risk, remediation and reassessment date. It explicitly prohibits self-assessment claims and unsupported certification/compliance statements.

**Status: PREPARED / NOT ASSESSED.** No independent assessor is appointed and evidence sampling has not started. A signed independent report remains required.

### Exact-head evidence checkpoint

Implementation commit: `c4493d4d090ce297c703774d506ba8f74a2dfac3`; workflow correction commit: `80957a091e98c7f45b624b54153e1919e4198fb2`.
The initial P8 run `52998223221` failed during SBOM job setup because the referenced validation action could not be resolved. The workflow was corrected afterward. The corrected exact-head P8 and full test/security workflows must complete before any P8 pass is claimed. No full P1–P10 run has been executed or certified.

## 13. P7 W3C boundary increment — 2026-12-31

### Implemented in this increment

- Added `scc_core.trace_context` with strict validation of W3C Trace Context version `00` traceparent values. Invalid, zero trace/span IDs, unsupported versions and malformed values are ignored.
- SCC extracts `traceparent` from the inbound WSGI request and forwards only the validated value to its already-authorized CAYU dispatch request.
- CAYU extracts W3C context at the authenticated machine dispatch boundary and attaches it for the duration of dispatch submission. Existing `SCCDispatchClient` uses the OpenTelemetry propagator to inject the active context into its SCC lifecycle callbacks.
- Trace context remains correlation metadata. It does not authenticate workloads, grant permissions, bind authorization, or replace SCC's identity controls.
- Added focused tests for valid, absent and malformed SCC traceparent input.

### Evidence boundary / remaining work

This increment establishes HTTP-boundary propagation for the synchronous dispatch and callback portion. It does **not** yet prove that the same trace continues after the native CAYU task is durably created and later claimed by an independent worker process. The parent context must be durably carried through the native task lifecycle using a supported CAYU 0.28.0 contract; do not add a parallel trace store or smuggle unvalidated headers into business payloads.

The CAYU `OpenTelemetryEventSink` is configured only when its environment exporter endpoint is present. A successful CI test does not prove an OTLP collector is reachable or receiving spans. Prometheus metric definitions are not proof of a live scrape endpoint. Metrics endpoint/exporter wiring, bounded-cardinality review, cross-process worker continuation, and an observed exported trace remain open acceptance items.

**Status: P7 PARTIAL.** Same-HEAD CI must validate this increment. No full distributed trace, metrics export, or real-host E2E acceptance is claimed.

## 14. Dispatch adapter compatibility and durable trace continuation

**Change:** the SCC dispatch call now preserves the original one-argument adapter invocation when no validated inbound W3C `traceparent` exists. It forwards the keyword only when a real trace context is present. This avoids imposing a new optional keyword on injected transports that do not participate in tracing.

**Evidence:** the exact-head CI run for predecessor SHA `39d8aea0aee225511e63a9e458b2ce3ab85b7c49` completed with:
- CAYU app: success.
- SCC container: success.
- OPC Agents: success.
- SCC governance: 982 passed, 48 subtests passed, 3 failed.
- Security checks: success.
- P8 quality gates: success.

The three SCC failures returned HTTP 500 where the existing adapter tests expected 202 or 503. Their adapter callbacks accepted only the historical `payload` argument, while the dispatch path passed `traceparent=None` as a keyword. Commit `2433a511ef0fc7ca90dd6ec05209d8566f10ed58` changes the call to forward the keyword only when a traceparent is present. The fix is **pending exact-head CI verification**; it is not yet claimed as green.

**Durable worker trace limitation:** the authenticated CAYU HTTP boundary extracts and attaches W3C context during synchronous task submission and callbacks. Independent workers execute later, after that request context has ended. Although native CAYU tasks carry metadata, inserting the incoming traceparent directly into the native creation request is not yet safe: exact task-creation replay must remain byte/contract stable across retries, while a retry may arrive under a different parent span. No new metadata field or side store is introduced until the original trace context can be durably and deterministically recovered without weakening CAYU's native creation-receipt contract.

**Acceptance remains open:** worker-side trace continuation across process boundaries, end-to-end span correlation, OTLP export/readback, and multiprocess verification against a real collector have not been demonstrated. Existing metric definitions alone do not establish an exposed Prometheus endpoint or exported delivery metrics.

## 15. CI acceptance of dispatch adapter compatibility

The exact-head CI for `e71d26975ca35049995f7a1043c84229a5e7fc0f` completed successfully:
- Tests workflow: all four jobs passed (CAYU app, SCC governance, OPC Agents, SCC container).
- Security checks: SAST and locked dependency audit passed.
- P8 Continuous Quality Gates: SBOM generation/schema validation and static quality/prompt-contract tests passed.

This closes the regression recorded as pending in section 14. It validates the adapter-compatibility correction at this SHA; it does **not** validate independent-worker W3C trace continuation, real OTLP export, or a full multiprocess E2E with an external collector.

The CAYU task-creation contract remains a hard constraint: the exact native creation receipt binds the request's immutable task content, including metadata. Therefore a traceparent captured on a later retry cannot simply overwrite metadata without risking a content conflict. The original context must be recovered from the durable first submission or a stable causal identifier, then validated and attached by the worker. No such recovery mechanism is claimed in this change set.


## 16. P7 durable worker continuation increment — 2026-12-31

### Implemented on PR #82

The following changes extend the prior SCC HTTP-boundary work without changing the CAYU task-creation contract or introducing a second trace store:

- Commit `40001ce1b888ebb6edddb1443cf5f7faf7a381f4` adds `test_scc_trace_context_cross_process.py`. It creates the governed intent and validated W3C parent in the canonical SCC SQLite store, starts an independent threaded SCC HTTP process, verifies that a request with only the service bearer is rejected, and verifies that the authenticated workload can read back the exact persisted `traceparent`.
- Commit `e5efc130f971842933bf2a28d36e69be943f3a97` changes the native CAYU opportunity worker to create a named OpenTelemetry worker span while the recovered SCC parent context is attached. The span records bounded-schema execution attributes (task type and claim generation) plus trace attributes for the dispatch intent and authorization. It does not use those identifiers as Prometheus labels.
- Commit `848937eee1755736096aec28df404eacf8177c63` updates the opportunity-worker regression test to supply a valid W3C parent and assert that the workflow executes under the same trace ID.

### Evidence and limits

The exact-head CI run for predecessor commit `40001ce1b888ebb6edddb1443cf5f7faf7a381f4` was superseded before the CAYU application pytest job completed: its CAYU pytest step was cancelled and the ArtifactStore adapter step was skipped. SCC governance, OPC Agents and SCC container jobs passed; P8 and Security checks passed. Those results do not validate the later worker-span and test changes at `848937eee1755736096aec28df404eacf8177c63`.

The new worker test is a focused regression assertion. It does not yet prove that an OTLP collector receives the worker span, that the parent/child relationship is visible in a trace backend, or that all business identifiers are correlated through receipt and SCC reconciliation. No metrics scrape endpoint or operational metric export is claimed by this increment.

### Next acceptance steps

1. Run the complete test workflow on the exact current PR HEAD, including the CAYU pytest and ArtifactStore adapter jobs.
2. Add/execute a three-process E2E that observes SCC HTTP → CAYU HTTP → native worker spans under one trace ID and verifies parent/child relationships from an OTLP collector.
3. Wire bounded-cardinality operational counters and histograms to actual worker success/failure/retry/reconciliation events and expose them through an authenticated scrape boundary in the existing CAYU router.
4. Test the metrics endpoint from a running independent CAYU process and verify representative failure/retry counters; do not treat helper definitions or generated exposition text as live collection evidence.

**Status: P7 PARTIAL.** Durable SCC context readback and worker-side child-span creation are implemented in code; exact-head CI and exported three-process trace evidence remain required.


## 17. P7 worker-local metrics increment — 2026-12-31

### Implemented

- The existing OPC Prometheus registry now includes bounded CAYU opportunity-worker attempt counters and handler-duration histograms. The only worker counter label is the fixed outcome enum emitted by the handler (`completed` or `failed`); task, project, intent, authorization and receipt identifiers are not metric labels.
- The native CAYU opportunity worker records one attempt outcome and duration for each handler invocation, including failures raised by authorization, security checks, workflow execution or durable task completion.
- When `CAYU_WORKER_METRICS_PORT` is configured, the worker process starts its own Prometheus exposition server bound exclusively to `127.0.0.1`; it shuts the server down and joins its thread when the worker exits. The default is disabled when the variable is absent.
- A focused metrics contract test checks bounded dimensions and exposition. The worker lifecycle test checks that the scrape server starts on loopback and is closed on worker shutdown.

### Architecture correction

The metrics endpoint must live in the process that owns the instruments. A route hosted by the separate CAYU HTTP process cannot expose in-memory counters incremented by the independent worker process. The initially added HTTP-process route was therefore removed. The worker-local scrape server avoids falsely presenting process-local metrics as cross-process data and does not introduce a second worker/runtime.

### Configuration and remaining acceptance

Set `CAYU_WORKER_METRICS_PORT` to an available port in the worker process environment and scrape it from a local Prometheus agent/sidecar. The listener is loopback-only by design; do not change it to a public bind. If deployment topology cannot scrape loopback from the same host/container namespace, define an authenticated proxy/sidecar boundary before exposing it externally.

The metrics implementation has not yet been observed from a running independent worker process or collected by Prometheus. No scrape evidence, metric baseline, SLO or production readiness is claimed. Exact-head CI must include the worker metrics tests and all CAYU ArtifactStore tests.

**Status: P7 PARTIAL.** Worker-side metric instrumentation and a loopback scrape seam are implemented; real process scrape, collector readback, cross-process trace observation and lifecycle-wide failure/retry/reconciliation metrics remain open.


## 18. P7 live worker scrape added to the existing three-process E2E — 2027-01-01

The existing governed E2E in `cayu-app/tests/test_opportunity_e2e_support.py` now allocates a per-run loopback metrics port, passes it as `CAYU_WORKER_METRICS_PORT` to the independent native worker, and scrapes `http://127.0.0.1:<port>/metrics` after the governed dispatch has completed. The test asserts the worker's bounded `completed` attempt counter and histogram observation count. This uses the existing `ThreeProcessHarness` and worker-local Prometheus server; it creates no second harness, metrics registry, HTTP-process proxy, or runtime.

The recovery half of the test deliberately does not expect another completed-handler observation: exact replay of an already completed task must not execute the task a second time. The first process's scrape is the evidence target for the nominal execution.

**Validation status:** the test change is committed, but it has not yet been executed locally or by a completed CI run at its resulting HEAD. Do not report live scrape acceptance until the CAYU test job passes on the exact HEAD and the assertion is confirmed. This test covers the successful handler outcome only; a real independent-worker failure scrape and retry/reconciliation metrics remain open.

**OTLP remains separate:** `OpenTelemetryEventSink.from_environment()` is the existing CAYU export path. This change does not configure an OTLP receiver or assert collector readback, trace parent-child continuity, or receipt-to-reconciliation span correlation. P7 remains PARTIAL.


## 18. P7 live worker scrape added to the existing three-process E2E — 2027-01-01

The existing governed E2E in `cayu-app/tests/test_opportunity_e2e_support.py` now allocates a per-run loopback metrics port, passes it as `CAYU_WORKER_METRICS_PORT` to the independent native worker, and scrapes `http://127.0.0.1:<port>/metrics` after the governed dispatch has completed. The test asserts the worker's bounded `completed` attempt counter and histogram observation count. This uses the existing `ThreeProcessHarness` and worker-local Prometheus server; it creates no second harness, metrics registry, HTTP-process proxy, or runtime.

The recovery half of the test deliberately does not expect another completed-handler observation: exact replay of an already completed task must not execute the task a second time. The first process's scrape is the evidence target for the nominal execution.

**Validation status:** the test change is committed, but it has not yet been executed locally or by a completed CI run at its resulting HEAD. Do not report live scrape acceptance until the CAYU test job passes on the exact HEAD and the assertion is confirmed. This test covers the successful handler outcome only; a real independent-worker failure scrape and retry/reconciliation metrics remain open.

**OTLP remains separate:** `OpenTelemetryEventSink.from_environment()` is the existing CAYU export path. This change does not configure an OTLP receiver or assert collector readback, trace parent-child continuity, or receipt-to-reconciliation span correlation. P7 remains PARTIAL.


## 19. P7 OTLP export/readback and exact-HEAD CI acceptance — 2027-01-01

**Validated commit:** `b8d515d8ea96318bc306e9c795e38bc7005c764d` (PR #82 head; still open and Draft).

The existing three-process governed opportunity E2E now runs a loopback OTLP HTTP/protobuf receiver and configures the existing CAYU `OpenTelemetryEventSink.from_environment()` path through standard OTEL environment variables. After the native worker process shuts down, the test reads the exported OTLP `ExportTraceServiceRequest` and asserts both the expected W3C trace ID and the expected parent span ID. The test uses the existing `ThreeProcessHarness`; it does not introduce a second worker, provider, or runtime.

The exact-HEAD GitHub Actions runs completed successfully:
- Tests: run `53091168101`; jobs `scc_governance`, `cayu-app`, `scc-container`, and `opc_agents`: success.
- Security checks: run `53091168082`; SAST and locked dependency audit: success.
- P8 Continuous Quality Gates: run `53091168114`; static quality/prompt-contract tests and SBOM generation/schema validation: success.

**Accepted evidence:** CI executed the existing three-process test with an in-process loopback OTLP receiver and verified the exported trace ID and parent span ID. The same E2E includes the worker-local Prometheus scrape assertions documented in section 18.

**Remaining limits:** this is not a deployment test against an independently operated OTLP Collector/Prometheus server; it does not establish production collector availability, network policy, retention, alerting, service-level objectives, full receipt-to-reconciliation span coverage, or all lifecycle failure/retry metric coverage. P7 is therefore **CI-validated for the implemented cross-process trace/export and successful worker scrape path, but operational acceptance remains partial** until external collector/deployment topology and lifecycle coverage are exercised. No production enablement or PR merge is authorized.


## 20. Exact current-HEAD CI checkpoint — 2027-01-01

**Validated PR #82 head:** `907712d3e79e7b29d2c664e06ef08a110c689b6b` (branch `feat/p1-p10-world-class-foundation`; PR remains open and Draft).

All three required workflow runs for this exact SHA completed successfully:
- Tests — run `53093400432`: `scc-container`, `cayu-app`, `scc_governance`, and `opc_agents` jobs all completed with success. The CAYU job completed both the full pytest step and OPC ArtifactStore adapter tests.
- P8 Continuous Quality Gates — run `53093400436`: success.
- Security checks — run `53093400425`: success.

This closes the previously documented exact-HEAD CI gap for the documentation commits through this SHA. It does not close the substantive P8 gaps: package-scoped coverage reports/baselines and explicit secret scanning remain absent. It also does not change P9's blocked browser identity boundary or P10's NOT ASSESSED disposition. P7's CI-hosted OTLP readback and worker-local Prometheus scrape remain distinct from production collector/monitoring acceptance.

**Decision:** accept this SHA as CI-green only. Do not infer production readiness, certification, coverage percentage, secret-scan coverage, P9 browser integration, or P10 assessment.

## 21. P8 coverage measurement and secret scanning implementation — 2027-01-01

The existing test workflow now installs `pytest-cov` in the three existing package test environments and emits package-scoped XML/terminal coverage reports:
- `opc_agents`: `--cov=opc_agents`, retained as `coverage-opc-agents-<sha>`.
- SCC governance: `--cov=scc_core`, retained as `coverage-scc-governance-<sha>`.
- CAYU app: `--cov=operations --cov=integrations --cov=app`, retained as `coverage-cayu-app-<sha>`.

Reports are uploaded with 30-day retention, including after a failed test step when the report exists. No threshold has been introduced: the first exact-HEAD report is measurement evidence, not a preselected quality target. The package scopes, exclusions and baseline must be reviewed before regression thresholds are adopted.

The security workflow now adds a full-history Gitleaks scan using the maintained v3 action and a full checkout. PR comments are disabled; the job has read-only repository contents permission. This is a newly configured gate, not yet evidence of a clean scan until its first exact-HEAD run succeeds. Any finding must be triaged; a confirmed credential exposure requires rotation/revocation, not merely an allowlist entry.

**Exact-HEAD validation:** PR #82 head `88cb7711122db9588384d1a93bea302fc85020fa` passed all three workflows:
- Tests run `53104314135`: all four jobs passed, including full CAYU pytest and OPC ArtifactStore adapter tests; all three package coverage artifacts were retained.
- P8 Quality run `53104314136`: static/prompt-contract tests and CycloneDX SBOM generation/schema validation passed.
- Security run `53104314140`: full-history Gitleaks, Bandit and locked dependency audit passed.

Retained package coverage artifacts (all tied to the exact HEAD above):
- OPC Agents: `coverage-opc-agents-856c4fb9e08b94a59965190744cb82b9ff466b29`, SHA-256 `fc0bf761aa643d7b8b94c42113f472b982ca9afc516b361bdc6bbc1dc8a06f86`.
- SCC governance: `coverage-scc-governance-856c4fb9e08b94a59965190744cb82b9ff466b29`, SHA-256 `a60e604041842e6b1a198f564dff9775e864b5eb2a2d0225c5f08087ff549782`.
- CAYU: `coverage-cayu-app-856c4fb9e08b94a59965190744cb82b9ff466b29`, SHA-256 `309193452879434ac2d2a5aa2f8355074d6b36fd0843aad88b9a930cf02fe9bc`.

The workflow results prove report generation and retention, not a reviewed coverage baseline or approved threshold. The report contents, package exclusions and baseline values still require analysis. Gitleaks passed on this SHA; this is evidence that the configured scan found no blocking issue in this run, not a guarantee that secrets were never exposed outside the scanned repository history. P8 remains PARTIAL pending coverage review and documented exception policy.


## 22. P8 first coverage baseline measured from exact-HEAD artifacts — 2027-01-01

**Source commit:** `2cb935bd124728b9d7a4bd25d414fdc653073477` (PR #82, open/Draft/unmerged). Tests workflow run `53105805199` completed successfully; all four jobs succeeded. P8 quality run `53105805189` and Security run `53105805230` also completed successfully with all jobs successful.

The three retained XML artifacts were downloaded and parsed. Their artifact digests and aggregate line coverage are:

| Package scope | Lines covered / valid | Line coverage | Artifact SHA-256 |
|---|---:|---:|---|
| OPC Agents (`opc_agents`) | 8,804 / 11,364 | 77.47% | `06e7f2870430e6814cfe7eaa68a8c47bb7bb2dc0de474d5a179a92241f212c76` |
| SCC governance (`scc_core`) | 11,689 / 14,628 | 79.91% | `896890ca5467a0b9822136175b8a46f0535b0686ab78a218329596d0f85d543e` |
| CAYU app (`operations`, `integrations`, `app`) | 1,967 / 2,574 | 76.42% | `d7c33db251c981c659587a81e8c554d38a2431e0780a040df1efd8816df03ce0` |

CAYU package breakdown: `integrations.http` 78.19% (233/298), `integrations.http.generated` 83.58% (555/664), and `operations` 72.44% (1,138/1,571). OPC notable package results: `agent_director` 91.19%, `mlops` 86.21%, `protection` 49.75%, `security` 62.79%, `telemetry` 88.89%, and `resilience` 99.01%.

**Interpretation limits:** these are line-coverage measurements from the configured test suites, not branch coverage. All three XML reports show zero measured branches; therefore branch coverage is unavailable, not 0% in the sense of tested branch paths. Aggregate package coverage is a first observed baseline, not a quality target. It must not be used to imply uniform module quality. In particular, OPC `protection` and `security`, and CAYU `operations`, warrant targeted review before selecting thresholds. No exclusions or threshold policy are inferred from the aggregate numbers.

**Decision:** coverage artifact generation, retention, retrieval and initial line-baseline calculation are complete for this SHA. P8 remains PARTIAL until package/module scope and exclusions are reviewed, a justified regression policy is documented, and secret-scan exception governance is recorded. The Gitleaks job passed on this same SHA; that is evidence of a successful configured scan, not proof that no credential was ever exposed elsewhere.



## 23. Security coverage risk review — 2027-01-01

The initial coverage report identifies OPC Agents `protection` at 49.75% and `security` at 62.79%. Source inspection of the exact validated PR head found that this is not merely a missing-test-count issue:

- `protection/security_guard.py` implements an in-memory rate limiter and agent block list; its violation log is appended to a JSON file without an inter-process lock or atomic replacement. The command-pattern check examines the `operation` string, not a command payload. This class must not be treated as a complete command-execution sandbox.
- `protection/security_orchestrator.py` generates an ephemeral secret key when one is not supplied, records decisions in a JSON file without cross-process coordination, and catches broad execution exceptions while returning their text. It is not a substitute for SCC authorization or workload identity.
- `protected_resurrection_workflow.py` describes its rollback as real, but `_rollback` only detects changed files and appends their paths to a result; it does not restore file contents. Its repository validation method currently returns `True` unconditionally. This is a correctness/claim mismatch, not a coverage-only gap.
- The current Vault client is separately fail-closed by default and allows environment fallback/defaults only when explicitly enabled in development. This is the safer existing secret boundary; do not reintroduce permissive defaults.

**Disposition:** do not raise a coverage threshold to make these legacy paths appear mature. Keep the current P8 line baseline as a measurement, not an acceptance target. Mark the legacy protection/resurrection implementation as not suitable to claim production-grade protection or rollback until its contract is corrected and negative tests prove the behavior. The immediate next technical decision is to determine whether this legacy workflow has any supported caller in the canonical lifecycle. If it is not part of an approved execution path, quarantine/deprecate it and remove unsupported claims rather than building a parallel security subsystem. If it is retained, harden the existing implementation in place, add process/concurrency/path/command boundary tests, and implement actual recoverable rollback before claiming completion. No second security authority is to be introduced; SCC remains governance authority.



## 24. Exact-head CI closure after coverage and risk documentation — 2027-01-01

PR #82 head `3d856adab4d65b30ab4d7d4d27ffafd4a52c6397` passed:
- Tests run `53106298252`: all four jobs success (OPC Agents, SCC governance, CAYU pytest + ArtifactStore, SCC container build/liveness).
- P8 Quality run `53106298177`: both jobs success (static/prompt contracts and SBOM schema).
- Security run `53106298199`: both jobs success (Gitleaks and SAST/dependency audit).

This validates the documented baseline and risk review on that exact head. It does not validate any code fix to the legacy protection/resurrection paths; none was made in this increment. PR remains open and Draft. The next head created by this documentation entry requires its own exact-head CI.


## 25. Disposition of the legacy protected-resurrection workflow — 2027-01-01

The caller check is now resolved at the canonical CAYU composition boundary. The exact PR branch source was inspected:

- `cayu-app/app.py` imports and registers the supported agent and task types (including opportunity evaluation, specification contribution, specification verification and verified-work completion). It does not import or register `ProtectedResurrectionWorkflow` or `SecurityOrchestrator`.
- `ARCHITECTURE.md` explicitly identifies the protection/resurrection code as OPC agent-package components, not CAYU Runtime internals, and states that the protected-workflow region is separately integrated until a registration/dispatch path and executable integration test exist.
- The PR patch contains no added registration or dispatch caller for `ProtectedResurrectionWorkflow`; the only direct Python import found in the changed-file patch is the import-only smoke test `test_protection_and_inference_presets.py`. That test proves importability only, not execution or integration.
- The class is not exported from `opc_agents.protection.__init__`; it remains directly importable by its module path. No canonical lifecycle caller is evidenced by the inspected composition path.

**Decision:** classify `ProtectedResurrectionWorkflow` and its coupled `SecurityOrchestrator` as **legacy, non-runtime, not approved for governed execution**. Do not build a new rollback engine or security subsystem around them. Do not describe them as active CAYU protections, SCC authorization, a sandbox, or real rollback. Preserve the source for now to avoid an unreviewed compatibility break, but treat it as quarantined from the supported execution path. Any future adoption requires a new, explicit SCC-governed capability contract, an approved registration/dispatch route, actual recoverable snapshot semantics, and process/path/command-boundary tests before use. The current false-positive rollback success behavior remains a known defect in this isolated legacy module; it is not fixed by this disposition.

**Exact-head CI:** PR #82 commit `043041d936672ddc19364ef05385d816b8c02669` completed all required workflows successfully:
- Tests run `53107092236`: all four jobs successful, including OPC Agents, SCC governance, CAYU tests plus OPC ArtifactStore adapter tests, and SCC container build/liveness.
- P8 Continuous Quality run `53107092088`: both SBOM/schema and static/prompt-contract jobs successful.
- Security run `53107092082`: Gitleaks history scan and Bandit/locked dependency audit jobs successful.

This establishes CI success for this exact commit only. P8 remains PARTIAL pending coverage-scope/exclusion review, a justified regression policy and documented secret-scan exception governance. P9 remains blocked on the deployment human-identity/session trust boundary. P10 remains PREPARED / NOT ASSESSED. P7 external collector/monitoring acceptance and full failure/retry/receipt trace correlation remain unproven. PR #82 remains open and Draft; no merge or production enablement.


## 26. P8 branch-coverage measurement enabled — 2027-01-01

The initial coverage artifacts documented in section 22 measured line coverage only; their XML reports contained no branch measurements. To remove that observability gap, the existing package test workflow was updated in commit `220cfad8318cee66f6b20b9dbbd4201293c504cd` to enable pytest-cov branch measurement for the same three existing package scopes:

- OPC Agents: `--cov=opc_agents --cov-branch`.
- SCC governance: `--cov=scc_core --cov-branch`.
- CAYU app: `--cov=operations --cov=integrations --cov=app --cov-branch`.

No package scope, test suite, runtime, worker, data store or coverage threshold was changed. The change only enables branch instrumentation in the existing CI test jobs. The next exact-HEAD XML artifacts must be parsed to establish branch totals and covered branches; until then, branch coverage remains **measurement pending** for the new configuration. The historical line-only baseline in section 22 remains valid for its source SHA and must not be retroactively described as branch coverage.

**Coverage policy decision:** do not set a numeric regression threshold from aggregate percentages alone. First retain and review line and branch counts at file/module level, identify generated code and intentional exclusions explicitly (none are assumed here), and compare risk-bearing modules against their own exact-SHA baseline. Any future threshold must be introduced only after the report scope is reproducible and the team has approved a policy that prevents tests from being excluded or source files from being silently omitted to improve the percentage.

The branch-instrumented workflow is awaiting exact-HEAD test completion. P8 remains PARTIAL until the new artifacts are available and reviewed, coverage scope/exclusions are documented, a defensible regression policy is approved, and Gitleaks exception governance is documented.



## 27. P7 worker coverage review — 2027-01-01

A source review was performed against the current PR branch after the P8 branch-instrumented CI was started. It compared the existing opportunity worker instrumentation with both native specification workers and their task contracts.

**Verified implementation boundary:**

- `operations/opportunity_worker.py` imports OpenTelemetry context/propagation/tracing APIs and the existing shared Prometheus instruments. Its task handler records bounded outcome and duration metrics and starts the opportunity workflow span using trace context obtained through its SCC authorization adapter.
- `operations/specification_worker.py` currently validates and executes one native contribution task, persists its result, and emits JSONL lifecycle/error records. It does not import or invoke OpenTelemetry propagation/tracing APIs and does not record the shared worker metrics.
- `operations/specification_verification_worker.py` similarly executes one trusted verification runner, persists/readbacks evidence and emits JSONL records, but has no explicit OpenTelemetry propagation/tracing or worker metrics instrumentation.
- The task input contracts in `operations/specification_tasks.py` and `operations/specification_verification_tasks.py` use `additionalProperties: false`; neither contract currently declares a W3C `traceparent` field. The task creation functions shown in those modules do not add trace context.
- Existing `test_traceability_in_receipt.py` proves deterministic bundle traceability construction and digest behavior. It does not prove W3C distributed trace continuity across SCC HTTP, independent CAYU worker processes, verification execution and receipt publication.
- Existing `test_p7_metrics_contract.py` proves the bounded labels and exposition of the two shared instruments, but does not establish that both specification worker types increment them or that metrics are aggregated across worker processes.

**Decision:** P7 is PARTIAL. The opportunity-worker path must not be generalized into a claim that every CAYU worker has trace and metrics coverage. Do not add a caller-supplied `traceparent` field to a task contract without first tracing the trusted SCC HTTP boundary and the existing task-enqueue/authorization path. The next implementation increment must establish the authoritative extraction point, propagate a validated W3C context through the existing task metadata or an explicitly versioned internal contract, and test the parent/child span relationship in independent processes. Add bounded outcome/duration instrumentation to the two specification workers using the existing shared metric definitions; do not add project, request, task, worker or receipt identifiers as metric labels and do not introduce a second metrics registry/service.

**Required evidence before P7 closure:** multiprocess tests covering SCC HTTP extraction, contribution worker continuity, verification worker continuity, parent/child span correlation, successful and failed task outcomes, scrape/export behavior, and trace correlation through the resulting evidence/receipt. Deployment-level collector availability, retention, alerting and SLO acceptance remain separate operational evidence and cannot be inferred from loopback tests.


## 28. P7 native specification-worker trace and metrics increment — 2027-01-01

An implementation increment has been committed to the PR branch after the section-27 gap review:

- Added `operations/worker_observability.py` with W3C traceparent validation, extraction of a remote parent context, capture of the current trusted context at task creation, and an optional loopback-only Prometheus server using the existing default registry.
- Added W3C extraction to the authenticated CAYU machine-to-machine HTTP handlers for specification contribution and specification verification. Extraction occurs only after the existing bearer-token check. Trace metadata is explicitly correlation-only and does not alter authorization.
- Extended the two native specification task input schemas with an optional W3C traceparent field. The task creation functions capture the current context rather than accepting a caller-provided traceparent argument.
- Wrapped both specification worker handlers in named OpenTelemetry spans and instrumented completed/failed outcomes and handler duration using the existing shared bounded-label Prometheus instruments.
- Added optional loopback metrics ports: `CAYU_SPECIFICATION_WORKER_METRICS_PORT` and `CAYU_SPECIFICATION_VERIFICATION_WORKER_METRICS_PORT`. No port is opened unless its variable is configured.
- Excluded traceparent from deterministic task identity comparisons, so a repeated enqueue of the same logical task under a different trace does not create a false idempotency conflict. The first persisted task retains its original trace parent.
- The contribution worker removes traceparent from the specialist workflow request so correlation metadata is not passed into specialist prompt content.

A focused helper test was added to verify capture/extraction and the parent trace/span relationship using an in-memory OpenTelemetry exporter. This is a unit-level contract test, not yet multiprocess evidence.

**Current limitation:** this increment establishes the HTTP-to-task-to-worker propagation path for the two specification workers and adds optional per-process metrics exposition, but it does not yet prove distributed trace continuity in a real multi-process SCC/CAYU run, OTLP export/readback for these worker spans, or trace correlation embedded in specification evidence/receipts. Those tests remain required before P7 closure. CI for the evolving branch head is running; no success claim is made here.


## 29. P7 implementation review and P8 exact-head branch coverage — 2027-01-01

### Exact-head CI

PR #82 head `30c80f5b74ec693c16b3304bd43318c87557d66f` completed all required workflows successfully:

- Tests run `53108650581`: all four jobs passed, including CAYU pytest, CAYU `cayu check`, OPC ArtifactStore adapter tests, OPC Agents, SCC governance and SCC container build/liveness.
- P8 quality run `53108650568`: both jobs passed, including static quality/prompt-contract tests and CycloneDX SBOM schema validation.
- Security run `53108650621`: both jobs passed, including Bandit, locked dependency audit and full-history Gitleaks scan.

### Branch-coverage report values

The three retained XML coverage artifacts from the exact-head test run were downloaded and parsed. These are package-scoped measurements, not quality thresholds:

| Scope | Lines covered / valid | Line coverage | Branches covered / valid | Branch coverage |
|---|---:|---:|---:|---:|
| OPC Agents | 8,804 / 11,364 | 77.47% | 2,743 / 4,428 | 61.95% |
| SCC governance | 11,689 / 14,628 | 79.91% | 3,866 / 5,966 | 64.80% |
| CAYU app | 2,058 / 2,683 | 76.71% | 527 / 916 | 57.53% |

The previous CAYU line baseline was 76.42% at a different source SHA and scope snapshot; the current exact-head value is 76.71%. Do not compare the values as a regression without confirming identical source/test scope. No exclusions or thresholds are inferred from aggregate data. P8 remains PARTIAL pending module-level review, explicit generated-code/exclusion policy, regression governance and secret-scan exception ownership.

### P7 implementation review

The code now establishes the intended correlation path at the implementation level:

1. Authenticated CAYU specification HTTP handlers extract W3C context only after bearer-token validation.
2. Task creation captures the active context into optional internal task metadata.
3. Both native specification workers attach the remote context and create child spans.
4. Both workers update the existing bounded outcome counter and duration histogram.
5. Optional worker-local Prometheus endpoints bind to loopback only and use the existing default registry.
6. Trace metadata is excluded from task idempotency identity; the contribution worker removes it from specialist request content.

A source review found one narrow consistency issue: the verification worker builds its case from a typed allowlist of fields, so the extra traceparent key is not passed to the runner or persisted as case data. This is safe for the current case builder; a future cleanup may remove it from the temporary request mapping for symmetry, but no contract change is required for that reason.

**P7 remains PARTIAL.** The current unit test verifies parent/child trace IDs and parent span ID in one process. Existing SCC multiprocess tests prove independent SCC HTTP process behavior and durable trace-context readback, but they do not run the two CAYU specification workers as independent processes with exported spans and scraped worker metrics. Still required: multiprocess SCC→CAYU contribution and verification tests, OTLP export/readback, worker-local scrape assertions, failure/retry metric assertions, and trace correlation through durable evidence/receipt/reconciliation. Deployment collector, retention, alerting and SLO acceptance remain separate operational evidence.

No claim of P7 closure, production telemetry readiness, or end-to-end receipt traceability is made. PR #82 remains open and Draft; no merge or production enablement.


## 30. P7 trace-contract regression tests and metrics exposition — 2027-01-01

The existing three-process E2E harness was inspected before extending coverage. It already starts the native specification-contribution worker as a separate OS process and uses file-backed CAYU stores. The existing multiprocess tests demonstrate task execution, persistence and process restart, but do not yet export and inspect OpenTelemetry spans. No parallel harness was introduced.

This increment adds focused regressions:

- Contribution task creation captures the current trusted W3C traceparent. A repeated deterministic enqueue under a different current span returns the original task and does not change its first persisted trace context.
- Verification task creation has the same capture and idempotency behavior.
- The worker observability helper now has a loopback scrape test that starts the configured Prometheus endpoint, reads `/metrics`, and verifies that both existing shared worker instruments are exposed.
- Shared Prometheus metric descriptions now refer to native CAYU workers generally, not only the opportunity worker.

These tests prove task-contract behavior and scrape exposition in a test process. They do **not** prove that a real independent worker process exports spans to an OTLP collector, that a collector can read them back, or that contribution and verification worker outcomes are scraped from separate process registries. The current default Prometheus registry is process-local; independent worker processes require their own configured loopback scrape endpoints or a supported multiprocess collector topology. Do not aggregate process-local registries by assumption.

**P7 remains PARTIAL.** Next implementation work is to extend the existing E2E process harness for verification-worker lifecycle and add a real OTLP receiver/export/readback test for both worker types, followed by durable evidence/receipt correlation. Keep exporter endpoints and test secrets loopback-scoped and test-only. Do not add a second registry or telemetry backend.

The new tests and metric-description correction require exact-head CI. No test pass is claimed for these new commits until that run completes.



## 31. P7 independent verification-worker execution and exact-head CI — 2027-01-01

### Exact-head CI

PR #82 head `b700818f67a3ea405b9b78a0691a27607092fe0e` completed all required workflows successfully:

- Tests run `53109968979`: all four jobs succeeded, including OPC Agents, SCC governance, CAYU pytest plus OPC ArtifactStore adapter tests, and SCC container build/liveness.
- P8 Continuous Quality Gates run `53109968971`: success.
- Security checks run `53109969026`: success.

This is exact-SHA CI evidence. It does not constitute production acceptance or close P7 operational controls.

### Independent verification-worker evidence

The existing ThreeProcessHarness was extended to start the native specification-verification worker as an independent OS process. The new multiprocess test:

- Starts a local HTTPS probe with a test-only certificate and trusted process configuration.
- Uses the existing file-backed CAYU SQLite and ArtifactStore paths shared across independently constructed processes.
- Enqueues a typed specification verification task and waits for the independent worker to complete it.
- Asserts a PASS result, durable verification link, artifact-store identity and evidence digest.
- Scrapes the worker-local loopback Prometheus endpoint and checks the completed outcome counter and handler-duration histogram.
- Reopens the CAYU application and verifies durable task state and artifact bytes by SHA-256 readback.

This is executable evidence for independent verification-worker execution, persistence, ArtifactStore readback and worker-local metric exposition. The existing unit-level W3C test verifies trace ID and parent span ID propagation in a single process. The new multiprocess test does **not** yet prove that a parent span created by the producer is exported by the independent worker to an OTLP receiver and read back from that receiver.

### P7 status and remaining acceptance

P7 remains **PARTIAL**. Verified now: contribution/verification task-context capture code, worker child-span code, independent verification-worker process execution, evidence persistence/readback and local worker metrics scrape. Still required:

1. An independent-process producer-parent / worker-child trace test.
2. Real OTLP export and receiver readback for the worker span, validating trace ID and parent span ID.
3. Trace correlation carried through durable verification evidence, reconciliation and receipt without turning correlation metadata into authorization.
4. Equivalent multiprocess evidence for the contribution worker and explicit failure/retry outcome assertions.
5. Deployment-level collector availability, retention, alerting and SLO acceptance.

Do not infer process aggregation of the default Prometheus registry. Each worker's endpoint remains process-local and must be scraped accordingly. No second telemetry backend or registry is introduced.

PR #82 remains open and Draft. No merge, production enablement or certification claim is made.


## 32. Reconciliación de evidencia OTLP multiproceso existente — 2027-01-01

La revisión del código actual corrige una omisión del apartado 31: **ya existe** una prueba real de exportación OTLP y readback protobuf en un ciclo multiproceso SCC → CAYU → worker. Está en `cayu-app/tests/test_opportunity_e2e_support.py::test_three_process_governed_dispatch_executes_worker_and_reconciles`.

La prueba:

- Levanta un receptor OTLP HTTP de prueba en loopback y configura el proceso CAYU con `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf`, `OTEL_TRACES_EXPORTER=otlp` y el endpoint temporal.
- Ejecuta SCC HTTP, CAYU HTTP y el worker en procesos independientes mediante `ThreeProcessHarness`.
- Inyecta un traceparent W3C conocido en el ciclo gobernado.
- Decodifica el payload real `ExportTraceServiceRequest` recibido y comprueba que existe un span exportado con el trace ID esperado y el parent span ID esperado.
- Comprueba además el resultado de dispatch/reconciliación y el endpoint de métricas del worker.

Por tanto, no corresponde volver a implementar un receptor OTLP genérico ni duplicar esta prueba. La limitación es de **alcance**: esa evidencia cubre el worker del flujo de oportunidad gobernada; no demuestra por sí sola que el nuevo worker independiente de verificación de especificaciones exporte su propio span OTLP, ni que la contribución de especificaciones tenga paridad multiproceso equivalente.

### Estado P7 reconciliado

- **Demostrado:** continuidad de trace ID y parent span ID a través de un worker real independiente del flujo de oportunidad; exportación OTLP HTTP/protobuf y readback del payload; métricas locales del worker.
- **Demostrado en otro flujo:** worker independiente de verificación de especificaciones, persistencia de evidencia, readback de ArtifactStore y scrape de métricas locales.
- **Pendiente:** prueba OTLP específica del worker de verificación; prueba multiproceso equivalente para el worker de contribución; correlación durable explícita del trace ID/span ID con evidencia, reconciliación y receipt; assertions de métricas de fallo/reintento; aceptación operativa de collector, retención, alertas y SLO.

La prueba OTLP ya existente debe conservarse como evidencia canónica. Cualquier ampliación debe reutilizar su patrón y el harness existente, sin crear un segundo backend, registry ni proceso de prueba paralelo. El estado P7 continúa **PARTIAL** hasta cerrar los puntos pendientes.


## 33. Paridad multiproceso OTLP del worker de contribución — 2027-01-01

Se añadió una prueba al archivo existente `cayu-app/tests/test_specification_contribution_worker.py`; no se creó un segundo harness. La prueba construye una asignación nativa de especialista con el proveedor determinista de E2E, captura un traceparent W3C conocido en el productor, persiste la tarea en SQLite compartido y arranca `cayu-specification-worker` como proceso independiente mediante `ThreeProcessHarness.start_specification_worker()`.

La prueba configura un receptor OTLP HTTP/protobuf local, espera la finalización durable de la contribución, comprueba el contrato `scc.specification.contribution.v1`, raspa el endpoint Prometheus local del proceso worker y decodifica el payload OTLP para verificar trace ID y parent span ID. Esto complementa la prueba equivalente del worker de verificación y la evidencia previa del worker de oportunidad.

**Estado de evidencia:** implementación de prueba incorporada en el commit `47bf659329010531815977c03b2f006a08820baf`; CI de ese SHA todavía debe completar antes de declarar la prueba verde. No afirmar paridad demostrada hasta que el job `cayu-app` termine con éxito.

Una vez verde, los tres tipos de worker tendrán evidencia de exportación OTLP y continuidad padre/hijo en procesos independientes: oportunidad gobernada (prueba preexistente), verificación de especificaciones (prueba añadida en el incremento anterior) y contribución de especificaciones (esta prueba). Esto no cierra por sí solo la correlación durable de trace/span IDs con el evidence envelope, reconciliation y receipt, ni los escenarios de fallo/reintento, ni la aceptación operacional del collector/retención/alertas/SLO. P7 continúa PARTIAL hasta demostrar y aceptar esos puntos.


## 34. Corrección de cierre del ciclo de vida CAYU y flush OTLP — 2027-01-01

La ejecución CI del HEAD `071d44104d47080b9cde643d33bc16c905417737` detectó dos fallos en los nuevos tests multiproceso OTLP: los workers de contribución y verificación completaban sus tareas y exponían métricas Prometheus, pero no se recibían spans OTLP antes de terminar la prueba.

La inspección identificó una causa común en `cayu-app/e2e_support/process.py`: los tres entrypoints nativos intentaban cerrar la aplicación con `app.close()`, aunque la aplicación CAYU gestiona sus recursos propios mediante `aclose()`. Por tanto, el cierre no esperaba el ciclo de vida asíncrono ni garantizaba el flush de los EventSink/BatchSpanProcessor que exporta OTLP. El test del worker de oportunidad podía pasar por la duración de su flujo, pero los dos flujos nativos cortos exponían la omisión.

Se incorporó `_close_app()` que prioriza `aclose()` y conserva `close()` como fallback compatible; los tres entrypoints nativos usan ahora el helper y esperan su finalización. No se añadió otro exporter, proveedor, registry ni backend de telemetría. El cambio está en el commit `44f88f37002a6d2712acc6ac4257c7a8555dea40`.

**Estado de validación:** corrección implementada; pendiente de CI en el HEAD posterior. No se considera resuelto hasta que los dos tests OTLP y el job completo `cayu-app` terminen en verde. Si falla, inspeccionar el log de worker y el lifecycle del EventSink antes de modificar contratos o añadir instrumentación.


## 35. Corrección de propiedad del tracer OTLP en workers nativos — 2027-01-01

La ejecución anterior mostró que el problema no era únicamente el flush. `OpenTelemetryEventSink.from_environment()` crea y conserva un `TracerProvider` propio, sin instalarlo como proveedor global. Los workers, en cambio, creaban spans mediante `opentelemetry.trace.get_tracer()`, que consultaba el proveedor global (no-op en esta configuración). Por eso los spans de los workers no pertenecían al provider que el EventSink exportaba; esperar `aclose()` no podía exportar spans que nunca se habían creado en ese provider.

Se corrigió la composición sin cambiar el provider global ni crear un segundo exporter:

- `RuntimeOptions` expone el tracer del EventSink configurado como colaborador interno `worker_tracer`.
- `app.py` registra ese tracer para la instancia CAYU construida.
- `worker_observability.py` mantiene el vínculo por instancia en `WeakKeyDictionary`, evitando un registro global de OpenTelemetry y evitando retener aplicaciones cerradas.
- Los workers de contribución y verificación solicitan el tracer asociado a su instancia de app; si no hay sink OTLP configurado, conservan el fallback no-op de OpenTelemetry.
- El traceparent W3C extraído se adjunta al contexto antes de abrir el span, de modo que el span del worker use el mismo provider/exporter que posee el EventSink.

El acceso a `OpenTelemetryEventSink._tracer` queda encapsulado en `configuration/runtime.py` porque el upstream no expone un accessor público. No se modifica el contrato de tareas ni se persiste información de correlación como autorización.

**Commit de implementación:** `c06309dd4361bf093752527bd28ac39763f58595` (HEAD de PR #82 al registrar esta corrección). **Validación:** CI exacto de este HEAD aún pendiente; no declarar resuelta la exportación hasta que ambos tests OTLP multiproceso y el job CAYU pasen. Si la suite falla por la clave/hash/weak-reference de `CayuApp`, sustituir el registro por un mecanismo app-scoped compatible, sin recurrir al provider global.

P7 permanece **PARTIAL**. Aún faltan correlación durable con evidence/reconciliation/receipt, assertions de fallos/reintentos y aceptación operativa de collector, retención, alertas y SLO.


## 36. Corrección de import-safety del registro app-scoped — 2027-01-01

El CI exacto de `35689d8b9743d83497d5cf8006f86df43331dad9` ejecutó correctamente los jobs OPC Agents, SCC governance, SCC container, P8 y Security, pero el job CAYU falló antes de pytest. `cayu check --fail-on warning` reportó `SCAFFOLD_IMPORT_SIDE_EFFECT` en `operations/worker_observability.py`: la construcción de `WeakKeyDictionary()` al importar el módulo no forma parte de las expresiones declarativas revisadas por CAYU.

Se corrigió inicializando el registro de forma lazy dentro de `register_app_worker_tracer()`. A nivel de módulo queda únicamente una referencia opcional inicializada a `None`; no se crea el diccionario durante el import. El lookup mantiene fallback al tracer no-op de OpenTelemetry cuando no hay EventSink configurado. Esto conserva el aislamiento por instancia y evita efectos secundarios de importación.

Commit: `3ed9d78072f62a32caaed5aaaa4e310a777c00b9`. El siguiente CI debe confirmar que `cayu check` supera este bloqueo y que después se ejecutan pytest y los dos tests OTLP multiproceso. P7 sigue PARTIAL.


## 37. CI regression triage — 2027-01-01

The exact-head CI run for `07dfcd3ad65b4003ec09c76029b8680fa524799d` exposed two independent pre-existing integration issues after the durable trace metadata changes:

- OPC Agents test collection failed because `tests/test_lifecycle_integration.py` imports Pydantic while the package test extra did not declare it. Pydantic was added to the test extra and the package lock was updated; it is not a runtime dependency.
- CAYU `cayu check` rejected eager `McpServerSpec` construction in `integrations/generated_capabilities.py` and eager probe setup in three root-level Mem0 probe scripts. The declarations were moved into callable entry points so importing the scaffold stays side-effect-free.

A hard-coded Mem0 authorization token was also found in the generated capability skeleton and removed. Treat that credential as compromised and revoke/rotate it at the Mem0 provider; removing it from the current tree does not erase Git history. The generated capability now references a vault-backed `SecretRef`, without embedding a token.

The CI run also showed SCC governance and the SCC container passing, while OPC Agents and CAYU failed at collection/import-safety gates. Fixes are committed on the PR branch; they are not considered validated until the new exact-head CI completes. No production readiness or P7 completion claim is made.


## 38. Integridad de lockfiles y reconciliación de pruebas OPC — 2027-01-01

La validación exacta del HEAD detectó primero dos problemas de dependencias: el lockfile de OPC Agents contenía referencias ambiguas a `cryptography` y el lockfile de CAYU no correspondía al manifiesto vigente. No se editaron entradas a mano. Se regeneraron los lockfiles desde los tres `pyproject.toml` con uv 0.13.1 y se verificaron con `uv lock --check`. SCC Governance ya estaba sincronizado; se actualizaron OPC Agents y CAYU. La regeneración quedó en el commit `752fd09f0a8c3495b57c6063b60c80137ad15a4f`.

La siguiente ejecución mostró que el job OPC sincronizaba el entorno con `uv sync --locked`, sin activar el extra `test` declarado por el paquete. Se corrigió a `uv sync --locked --extra test`; los plugins pytest-asyncio y pytest-cov se instalan aparte. No se trasladó Pydantic a las dependencias base: se respeta la declaración actual del extra de pruebas.

Después de activar el extra, la colección encontró que el test nuevo `test_lifecycle_integration.py` importaba `NonFunctionalRequirement`, inexistente en el módulo `srs_contract.py`. La prueba también construía un segundo modelo `SpecificationContributionV1`, ajeno al contrato canónico `SpecificationContribution`, y etiquetaba como E2E A6→A7 una combinación de utilidades sin ejecución real del workflow. La reconciliación de referencias del PR confirmó que esos símbolos solo se utilizaban en ese test. Se retiraron el test obsoleto, el contrato SRS duplicado y dos utilidades no conectadas que solo consumía dicho test (`clean_code_validator.py` y `diagram_generator.py`). Se conserva el contrato común de contribuciones y la herramienta C4 `architecture_diagram_tool.py`.

El gate QCID se cambió a validación incremental: Ruff analiza el paquete, pero el gate rechaza únicamente diagnósticos que recaen en líneas añadidas/modificadas respecto de `origin/main`. Así no se confunde deuda histórica con regresiones introducidas por el incremento. QCID pasó en el HEAD `1ac79b7a46af50436cb5976fe08960c6ff629673`.

**Estado CI de ese HEAD al documentar:** QCID PASS; P8 static quality/prompt-contract tests PASS; generación/validación SBOM en ejecución; suite Tests en cola; Security pendiente. No transferir esos resultados a un SHA posterior ni declarar el HEAD completo validado hasta que terminen los cuatro workflows.

P7 permanece **PARTIAL**. Esta corrección no demuestra exportación OTLP ni correlación durable. Tras cerrar el CI, continuar con los tests multiproceso de contribución/verificación, inspeccionar los payloads OTLP y la relación parent-child, y completar el vínculo durable `trace_id → task_id → evidence_digest → artifact_id → receipt_id → reconciliation_id`, incluyendo fallos y reintentos. No modificar autorización, digest/replay de tareas CAYU ni crear otro store, worker o exporter. PR #82 permanece abierta y Draft, sin merge ni habilitación productiva.


## 39. Reconciliación integral del expediente 82 y CI exacto — 2027-01-01

El expediente 82 documenta la secuencia real desde el checkpoint 5cad850, las pruebas iniciales de persistencia W3C, la instrumentación de los workers, la prueba de oportunidad gobernada en tres procesos, la incorporación de contribución y verificación, los fallos de exportación OTLP, la corrección del lifecycle asíncrono, el problema de propiedad del TracerProvider, la inicialización lazy para import-safety, los fallos de lockfiles y la posterior reconciliación de dependencias y contratos de pruebas. No se debe reabrir como trabajo pendiente una incidencia que ya quedó corregida y validada en un HEAD posterior.

### 39.1 Estado exacto del repositorio

La PR #82 está abierta, en Draft y sin merge. El HEAD consultado es `faf24d125bd7c5719e12f094eb26618ffbdd313c`. En ese SHA terminaron satisfactoriamente los cuatro workflows requeridos:

| Workflow | Run | Resultado |
|---|---:|---|
| Tests | 53117292400 | SUCCESS — 5/5 jobs |
| P8 Continuous Quality Gates | 53117292395 | SUCCESS — 2/2 jobs |
| Security checks | 53117292391 | SUCCESS — 2/2 jobs |
| QCID Incremental Clean Code Gate | 53117292409 | SUCCESS — 1/1 job |

En Tests, los jobs SCC Governance, SCC Container, CAYU App, OPC Agents y Project scaffolding safety terminaron en SUCCESS. El job CAYU registró 221 pruebas aprobadas y 49 warnings; el adaptador ArtifactStore registró 4 pruebas aprobadas. El scaffolder registró 4 pruebas unittest aprobadas. Los warnings no se deben ocultar: requieren clasificación y eliminación cuando sean deuda propia, pero no convierten este run en fallo.

### 39.2 Incidencias de lockfiles y contrato OPC cerradas para este HEAD

Los lockfiles se regeneraron desde los manifiestos con uv 0.13.1 y se verificaron con `uv lock --check`. El job OPC activa el extra de test con `uv sync --locked --extra test`. Se retiró el test SRS desconectado que importaba `NonFunctionalRequirement`, inexistente, y que proponía un segundo contrato `SpecificationContributionV1`; también se retiraron el SRS paralelo y dos utilidades sin consumidores. Se conserva `SpecificationContribution` como contrato canónico y la herramienta de diagramas C4 existente. El QCID incremental evita confundir diagnósticos históricos con nuevas infracciones.

La corrección del scaffolder también queda validada en este HEAD: cuatro pruebas verifican creación, ausencia de E2E ficticio, rechazo de traversal, rechazo de symlink externo y rechazo de proyecto existente.

### 39.3 Reconciliación P7: qué queda probado y qué no

El historial del expediente 82 debe leerse por flujos y no como una sola capacidad indiferenciada:

- Oportunidad gobernada: existe una prueba de tres procesos SCC HTTP → CAYU HTTP → worker, receptor OTLP HTTP/protobuf, readback del payload protobuf, continuidad del trace ID/parent span y métricas locales; incluye reconciliación.
- Contribución de especificaciones: se añadió prueba multiproceso del worker nativo, captura confiable de traceparent, exportación OTLP y métricas Prometheus; su ejecución forma parte de la suite CAYU que pasó en el HEAD actual.
- Verificación de especificaciones: existe prueba multiproceso con worker independiente, probe HTTPS local, stores file-backed, resultado durable, ArtifactStore SHA-256 readback, payload OTLP HTTP/protobuf y scrape de métricas del worker; su ejecución forma parte de la suite CAYU que pasó en el HEAD actual.
- La causa de los dos fallos OTLP fue corregida: los entrypoints cerraban con `app.close()` en vez de esperar `app.aclose()`; además, los workers creaban spans con el proveedor global no-op y no con el TracerProvider privado del EventSink. El cierre async y el tracer app-scoped asociado al EventSink quedaron integrados; la inicialización lazy corrigió el import-safety de CAYU.

Esto eleva la evidencia CI de los tres recorridos de worker, pero **P7 sigue PARTIAL**. No se debe inferir por ello correlación durable de extremo a extremo entre `trace_id → task_id → evidence_digest → artifact_id → verification_link → receipt_id → reconciliation_id` para todos los ciclos, ni métricas de fallo/reintento completas. Tampoco existe aceptación operativa de collector externo, retención, alertas o SLO. La telemetría no es autorización y no se debe alterar el digest/replay idempotente de tareas.

### 39.4 Estado P1–P10 y orden de continuidad

- A7: la ruta de ensamblaje/publicación de once tipos está implementada y los tests sintéticos de publisher/readback existen. Sigue pendiente demostrar una ejecución integral con nueve especialistas produciendo contribuciones reales mediante el proveedor/modelos configurados, once artefactos publicados y leídos desde SCC, y revisión independiente. Los providers deterministas prueban contratos y orquestación, no inferencia real.
- P7: parcial, con evidencia CI de los tres flujos nativos; falta correlación durable, fallos/reintentos y aceptación operativa.
- P8: workflows configurados de calidad, contratos, SBOM y seguridad pasaron en el HEAD indicado. La cobertura generada es evidencia de medición; revisar los tres artefactos por módulo, exclusiones y ramas antes de establecer umbrales. No confundir un baseline de líneas con branch coverage si el informe no lo aporta. Mantener política de excepciones de Gitleaks con dueño, razón y expiración.
- P9: bloqueado en el puente de identidad humana/sesión del despliegue. HMAC de workload no autentica operadores ni debe exponerse al navegador.
- P10: PREPARED / NOT ASSESSED; requiere evaluador independiente y muestreo de evidencia.

Siguiente secuencia: (1) inspeccionar los tres informes de cobertura y clasificar los 49 warnings CAYU; (2) cerrar la correlación durable P7 y pruebas de fallo/reintento sin crear stores/exporters; (3) completar y ejecutar el E2E A7 con proveedor/modelos reales y readback SCC; (4) obtener contrato canónico de identidad humana para P9; (5) conservar P10 como no evaluado hasta evaluación independiente. Mantener la PR #82 en Draft, sin merge ni habilitación productiva.

## 25. Exact-head CI verification after regression cleanup — 2027-01-01

**Validated PR #82 HEAD:** `cfc9667ef4fd36da9aa10d7d98f7e6447b124b3a`. PR #82 remains open, Draft and unmerged.

All required workflows for this exact commit completed successfully:

| Workflow | Run | Result |
|---|---:|---|
| Tests | `53118637964` | PASS |
| QCID Incremental Clean Code Gate | `53118637963` | PASS |
| P8 Continuous Quality Gates | `53118637955` | PASS |
| Security checks | `53118638002` | PASS |

The Tests run completed all five jobs:
- CAYU app: `cayu check` passed; pytest **221 passed, 49 warnings**; OPC ArtifactStore adapter tests **4 passed**.
- SCC governance: **989 passed, 852 warnings, 48 subtests passed**.
- OPC Agents: **778 passed, 2 skipped, 30 warnings**; Route A intake persistence regression tests **18 passed**.
- SCC container: Compose graph validation, isolated image build and liveness smoke passed.
- Project scaffolding safety tests passed.

The run retained three package-scoped coverage artifacts tied to this exact SHA:
- SCC governance: artifact `18393093308`, SHA-256 `e012cdaaf96a24024f388aaa47951286de89aeb24edb5384715e457a2927d31b`.
- OPC Agents: artifact `18392629001`, SHA-256 `7e13e9aa0dfc4e5a59993acc48734d2c90eb2b21410391f68b557b4d9966cd1a`.
- CAYU app: artifact `18392184765`, SHA-256 `493666b81092e831a97112605d23d670def18245d399ce68f65464fa6c6ebbd5`.

P8's two jobs passed: CycloneDX SBOM generation/schema validation and static quality/prompt-contract tests. Security's two jobs passed: Bandit plus locked dependency audit, and full-history Gitleaks scan. QCID incremental gate passed.

**Interpretation:** CI is green for this exact SHA. This closes the exact-HEAD CI checkpoint after removal of the stale parallel SRS contract and restoration of the incremental QCID workflow. It does not make P1–P10 complete or production-ready. The warnings and skipped OPC tests remain visible and must not be silently counted as passed tests.

### P7 disposition at this SHA

The current CAYU pytest suite passed, including the existing three-process governed E2E test path that exercises worker-local Prometheus exposition. The source reconciliation sections 16–19 record the implemented SCC durable trace context readback, native worker child-span creation, OTLP export/readback assertions and worker-local metrics scrape test design.

The following acceptance boundaries remain:
- CI-hosted loopback OTLP receiver evidence is not equivalent to an independently operated deployment collector.
- A worker-local loopback scrape assertion is not proof of a deployed Prometheus scrape topology, retention, alerting or SLO.
- Full business correlation through receipt and SCC reconciliation, and representative failure/retry/lease-loss metric coverage, are not established by the successful-path test alone.
- P7 therefore remains **CI-validated for the implemented paths / operationally PARTIAL**.

### Next engineering sequence

1. Review the retained coverage XML by module and exclusions before setting any thresholds; do not raise thresholds mechanically.
2. Close the legacy protection/resurrection contract mismatch already documented in section 23: identify supported callers, then either quarantine/remove unsupported claims or harden the existing path in place with actual rollback and negative tests. Do not add a second security subsystem.
3. Extend P7 only within existing SCC/CAYU telemetry: add failure/retry/reconciliation event coverage and retain bounded labels; preserve the worker-local scrape boundary.
4. Keep P4 blocked on the native CAYU restartability/fencing contract.
5. Keep P5 partial until runtime secret call-site adoption and real boundary negative tests are proven.
6. Keep P9 blocked until the human operator session-to-SCC principal bridge and authenticated read-only adapters exist.
7. Keep P10 NOT ASSESSED until an independent assessor samples the evidence register.

No merge, production enablement, certification or full P1–P10 completion is authorized by this CI result.

## 26. Legacy protection and resurrection workflow disposition — 2027-01-01

### Source-level findings at the reviewed HEAD

The legacy module `packages/opc_agents/src/opc_agents/protected_resurrection_workflow.py` is not a real protected recovery implementation:

- `_validate_repository()` returns `True` unconditionally.
- `_snapshot_workspace()` records file modification timestamps only; it does not preserve file bytes, metadata, deleted-file state or a content digest.
- `_rollback()` only detects changed files and appends their paths to `restored_files`; it does not restore content. It nevertheless returns `success: True`.
- The workflow's phase 4 records a synthetic audit change with literal `old_hash` and `new_hash`; it does not perform the repository update described by the workflow.
- Its security orchestrator creates an ephemeral audit secret when none is provided and writes decision JSON without cross-process locking or atomic replacement.
- The adjacent `SecurityGuard` evaluates blocked command patterns against the operation name, not a structured command payload. It is not a command sandbox, and its in-memory rate/violation state is not a cross-process security control.

### Disposition

These modules are **legacy, non-authoritative and not acceptable as production security or rollback controls**. They must not be called by the SCC authorization path, CAYU dispatch, native worker, or any execution acceptance gate. SCC remains the only governance authority; the legacy classes cannot grant permission or override an SCC decision.

A repository search for the workflow class and its module name did not return a supported runtime caller in the indexed code results. Because GitHub code search indexing is not a complete proof of absence, this is not sufficient grounds to delete the files blindly. Until a complete repository-wide caller inventory is available, preserve the source for compatibility but label it deprecated/unsupported in architecture and operator documentation. Do not add tests that imply the fake rollback is valid, and do not count these modules toward P5 or P4 acceptance.

If the project later elects to retain a rollback capability, it must be implemented as a separate, explicit contract over the canonical repository/worktree and must restore content, deletions, file modes and relevant metadata from a verified content-addressed checkpoint. It must reject path traversal and symlink escapes, verify the repository identity and baseline, and prove restoration after injected partial failure. It must not be represented as SCC authorization or as a second governance engine.

### Acceptance impact

- P5 remains PARTIAL; the legacy orchestrator and guard do not satisfy Zero Trust controls.
- P4 remains BLOCKED/PARTIAL; the legacy resurrection workflow does not satisfy active recovery, durable fencing or rollback.
- No new parallel protection subsystem is introduced.
- Deletion is deferred until a complete caller and import inventory proves it is safe; unsupported behavior is explicitly excluded from acceptance meanwhile.


## 27. P7 — durable worker trace context in native task result (2027-01-01)

The native CAYU opportunity worker now captures the active W3C trace context while its workflow span is current and persists it in the existing durable task result, alongside the explicit CAYU `task_id`. This reuses the native task result; it does not add a telemetry store, receipt ledger, exporter or second authorization.

A focused worker test asserts that the task result retains the task identity and incoming traceparent after the authorized workflow completes.

**Disposition:** implemented in source and covered by a focused test; exact-HEAD CI for the resulting commits is pending. This closes only the worker-result propagation segment. It does not demonstrate that SCC receipt creation or reconciliation persists/validates the trace context, nor does it prove failure/retry/lease-loss lifecycle metrics or external collector deployment. P7 remains PARTIAL.

**Commits:** `3fde2dba47816a7bbd51ef8d502ccb29c9b5657d` and `1700f21442fa7dcf8cdfeea6e9bafb73df8933e2`.


## 28. P7 — SCC validation and evidence binding for worker trace context (2027-01-01)

SCC reconciliation now validates an optional W3C `traceparent` carried by the native CAYU durable task result. A malformed value is rejected before budget settlement. When present, the exact validated value is included in the canonical `scc.cayu.opportunity.evidence.v1` payload and therefore bound by the persisted evidence digest used by the existing atomic reconciliation path.

This deliberately does **not** modify the publication receipt v2 or the immutable ArtifactStore metadata: those describe publication identity and artifact bytes. Trace context is execution telemetry, not authorization evidence, and is bound separately in SCC's reconciliation evidence digest. Existing results without trace context remain compatible; they do not gain a trace-continuity claim.

A negative verifier test rejects all-zero W3C trace and parent IDs. The test and implementation have been committed; exact-HEAD CI is pending.

**Disposition:** SCC-side validation and digest binding implemented; end-to-end persistence/readback of trace linkage through a real multiprocess reconciliation run remains to be demonstrated. P7 remains PARTIAL.

**Commits:** `3255dcf7703ca4bbe9c320e2c923946b769c9e8c`, `3738cb15ee4b1cfe25492a52ae4d089d22d0403f`.


The SCC verifier coverage now includes both a negative case for an all-zero W3C trace/parent ID and a positive binding check: changing a valid worker trace context changes the canonical evidence digest. This confirms the trace context is not merely accepted as an unverified side field; when supplied, it is included in the evidence commitment. The digest remains the existing SCC reconciliation evidence digest, not a new persistence mechanism.

**Additional test commit:** `3ad9e55e952a9957873b2983d260ca1750a45274`.

## 40. P4 — explicit native CAYU restartability and bounded worker-loss recovery — 2027-01-01

Inspection of the pinned upstream CAYU `v0.28.0` implementation exposed a missing declaration in the SCC-governed opportunity task creation contract. The worker already called `run_task_worker(..., restart_abandoned=True, max_abandoned_restarts=OPPORTUNITY_TASK_MAX_RESTARTS)`, and the project constant was set to two, but the `TaskCreate` request did not set `restartable=True`. CAYU's native worker only requeues abandoned tasks that were explicitly created as restartable. Therefore the worker-level setting alone did not establish the intended restart policy for this task.

The dispatch request now declares both fields on the existing native `TaskCreate`:
- `restartable=True`
- `max_restarts=OPPORTUNITY_TASK_MAX_RESTARTS` (currently 2)

A regression assertion verifies that the exact native creation request carries both values. The existing deterministic task ID, native task-creation operation ID, immutable payload comparison and durable creation receipt remain unchanged. No second queue, retry store, recovery ledger or worker has been introduced.

The pinned CAYU worker contract was inspected directly at tag `v0.28.0`: its worker heartbeats the claim lease at approximately one-third of the configured lease interval; claimed mutations use the claim generation; restartable abandoned tasks are returned to pending with an incremented restart count and restart history; tasks that are not restartable are not requeued by this option. CAYU also fences a started task after worker loss rather than assuming that lease expiry proves the old callback stopped. The application must not treat lease expiry alone as proof of quiescence.

**Acceptance boundary:** the declaration and regression test are implemented in this PR branch. They are not considered validated until all required CI workflows pass on the exact resulting HEAD. This is bounded native CAYU worker-loss restart policy, not a general retry-on-exception policy and not proof that every workflow side effect is safe to repeat. P4 remains PARTIAL pending exact-HEAD CI and a real process-loss/restart test that proves the old claim is fenced, the restart count is bounded, the task identity and authorized payload remain unchanged, and duplicate publication/evidence cannot be accepted.


## 41. Corrección de P4 — incompatibilidad real del contrato CAYU 0.28.0 — 2027-01-01

La sección 40 contenía una conclusión incorrecta. La ejecución de CI del HEAD `0f2acb35f98224263d926716a195eee4008416ad` (Tests run `53123493136`) demostró que el contrato nativo de creación de CAYU 0.28.0 rechaza `TaskCreate(restartable=True)` con `ValueError: Declared creation must create a fresh ordinary root task.` Por tanto, la propuesta de declarar `restartable=True` y `max_restarts=2` en esta tarea no es compatible con la creación declarada que usa SCC.

Se revoca expresamente la afirmación de la sección 40 de que la tarea de oportunidad puede declararse restartable mediante ese contrato. La implementación vuelve a crear una tarea raíz ordinaria, sin `restartable=True` ni `max_restarts`; la prueba de contrato verifica esos valores por defecto. No se cambia el contrato upstream, no se muta la tarea después de crearla y no se introduce un worker, store, ledger ni mecanismo de recuperación paralelo.

### Evidencia de CI del HEAD anterior

- QCID Incremental Clean Code Gate: SUCCESS.
- P8 Continuous Quality Gates: SUCCESS.
- Security checks: SUCCESS.
- Tests: FAILURE; 216 passed, 7 failed. Los fallos de dispatch, multiproceso y E2E derivan de la validación de creación que rechaza la declaración restartable; los warnings de conexiones SQLite no se consideran resueltos por esta corrección.

### Disposición

**P4 permanece BLOCKED/PARTIAL.** La recuperación tras pérdida de proceso no puede habilitarse desde la integración SCC mientras CAYU 0.28.0 no exponga un contrato nativo compatible que preserve task ID, operation receipt/digest, claim generation y fencing. La próxima validación debe demostrar el soporte upstream real antes de reintroducir cualquier política de reinicio. La sección 40 debe leerse como antecedente revocado, no como estado implementado.


## 42. P4 — diferencia entre CAYU 0.28.0 y el contrato upstream posterior — 2027-01-01

La investigación posterior identificó una vía nativa que no existía en el contrato fijado por esta integración: en el árbol upstream de CAYU del commit `91812190ec5058a1548cf55b998fc50c682669f3`, `TaskTypeSpec` incorpora `creation: TaskCreationDefaults`, y esos defaults incluyen `restartable` y `max_restarts`. El test upstream `tests/core/test_task_type_creation_defaults.py` demuestra que `create_task_operation(TaskCreate(...), TaskCreationOperation(...))` aplica esos valores desde la declaración, conservando el rechazo de overrides en el request. La documentación upstream `docs/control-plane.md` confirma que los callers no pueden establecer `restartable` directamente: solo la declaración del tipo puede hacerlo.

La comparación directa con el tag fijado en este repositorio es concluyente:

- Dependencia de la aplicación: `cayu[otel,server]==0.28.0` (`cayu-app/pyproject.toml`, blob `afc5e5d614a9ac0e2200b8377b31d24280b83523`).
- En `v0.28.0`, `src/cayu/tasks/types.py` define `TaskTypeSpec` sin `creation` ni `TaskCreationDefaults` (blob upstream `6ebea041fbc0511d08d837bc1aa53bc11017f013`).
- En el árbol upstream posterior `91812190ec5058a1548cf55b998fc50c682669f3`, `src/cayu/tasks/types.py` define `TaskCreationDefaults` con `restartable` y `max_restarts` (blob `415f36fb8a864e8a9f1a92566a4be56875b45de2`); `src/cayu/tasks/operations.py` sigue rechazando esos campos en el request directo y los aplica mediante `apply_creation_defaults` desde la declaración (blob `fd3e434478d108be84db1c7fadfdb29b406fde38`).
- La declaración SCC actual `cayu-app/operations/opportunity_tasks.py` no configura defaults de creación; blob `7242b70afa6100158ea83f7313644eeea909c0cd`.

### Decisión técnica

No se modifica ahora la declaración SCC ni se relaja el contrato. La capacidad detectada pertenece a un árbol upstream posterior, pero esta evidencia por sí sola no demuestra que exista una release estable compatible, ni que actualizar la dependencia sea seguro para los adaptadores, stores y workers de SCC-CAYU. No se debe importar una API que el pin `0.28.0` no contiene.

Siguiente paso aceptable: identificar una release upstream publicada que incluya `TaskCreationDefaults`; revisar sus notas, migraciones y cambios de fencing/restart; actualizar el pin solo en una propuesta controlada; adaptar la declaración `OPPORTUNITY_EVALUATION_TASK` para establecer `TaskCreationDefaults(restartable=True, max_restarts=2)`; y añadir pruebas de contrato que acrediten creación exacta, replay con el mismo operation receipt, persistencia, pérdida real de proceso, fencing del claim anterior y límite de reinicios. Si no hay release estable, mantener P4 bloqueado y no copiar parcialmente el código upstream.

**Disposición:** descubrimiento upstream documentado; no implementado en SCC-CAYU. P4 continúa **BLOCKED/PARTIAL**. La sección 41 permanece válida para la dependencia actualmente fijada en `0.28.0`.


## 43. P4 — adopción de restartability declarada en CAYU 0.30.0 — 2027-01-01

Se identificó y adoptó la primera release estable que contiene el contrato requerido, evitando el salto innecesario a 0.37.0:

- CAYU 0.30.0 fue publicada el 21-12-2026.
- Sus notas de release documentan `TaskTypeSpec(creation=TaskCreationDefaults(...))` para declarar restart settings.
- La release declara que no requiere migración de almacenamiento desde 0.29.0; storage permanece en revision 169 y compatibility floor 161. La actualización desde 0.28.0 pasa primero por el mismo esquema de almacenamiento 169, sujeto a comprobar el estado de la base de datos de la aplicación.
- PyPI publicó wheel y sdist con provenance. SHA-256 del wheel: `a76e5adfc1901ed16155209d7cc820ea26facbfb52da95bd32b078644c23681e`.

Cambios en esta rama:

1. `cayu-app/pyproject.toml` fija `cayu[otel,server]==0.30.0`.
2. `cayu-app/uv.lock` fija el artefacto wheel/sdist de 0.30.0 con sus hashes publicados y actualiza `requires-dist`.
3. `cayu-app/operations/opportunity_tasks.py` declara `TaskCreationDefaults(restartable=True, max_restarts=2)`.
4. `cayu-app/tests/test_opportunity_dispatch.py` comprueba que la política vive en la declaración inmutable del `TaskCreationOperation`, mientras que el `TaskCreate` enviado por SCC continúa siendo una raíz ordinaria sin overrides de restart.

El contrato upstream 0.30.0 conserva la validación de creación exacta: los campos de restart no se admiten en el request directo; `prepare_creation_operation` aplica los defaults de la declaración, y la declaración forma parte del digest de la operación. Por tanto, el cambio no requiere mutar la tarea después de crearla ni debilitar el receipt nativo.

### Límite de aceptación

CAYU 0.30.0 documenta recuperación de tareas restartable después de pérdida del worker mediante fencing y reconciliación de claims abandonados; el worker single-process permite `restart_abandoned=True` y aplica el límite de reinicios declarado por la tarea. Su prueba upstream `tests/core/test_task_restartable.py` incluye continuidad SQLite entre dos procesos tras SIGTERM y verificación de la misma tarea durable. Eso no equivale por sí solo a una prueba SIGKILL del worker de oportunidad en este repositorio.

**Disposición:** compatibilidad del contrato declarativo implementada en esta rama; falta CI exact-HEAD y prueba propia de pérdida abrupta del proceso CAYU de oportunidad, vencimiento del lease, fencing del claim previo, incremento de claim generation, recuperación de la misma task ID y rechazo al superar dos reinicios. P4 queda **IMPLEMENTED / NOT YET VERIFIED**, no VERIFIED. No habilitar ejecución productiva hasta cerrar esa evidencia.

**Referencias upstream:** release `v0.30.0`; `src/cayu/tasks/types.py`; `src/cayu/tasks/operations.py`; `src/cayu/tasks/abandoned.py`; `tests/core/test_task_type_creation_defaults.py`; `tests/core/test_task_restartable.py`.


## 44. P4 — prueba de proceso independiente con SIGKILL — 2027-01-01

Se añadió una prueba de integración propia, no una simulación con mocks:

- `cayu-app/tests/test_opportunity_dispatch.py::test_sigkill_recovery_reuses_exact_native_task_and_fences_old_claim` crea la tarea con `CayuApp.create_task_operation`, su ID determinista y el receipt nativo.
- `cayu-app/tests/opportunity_worker_loss_process.py` ejecuta el worker real de CAYU en un proceso independiente, con SQLite compartido, lease corto de prueba y `restart_abandoned=True`.
- El primer proceso reclama la tarea y queda dentro del handler; el test termina ese proceso con SIGKILL, sin cleanup cooperativo.
- Un segundo proceso abre el mismo SQLite, espera el vencimiento del lease, deja que CAYU aplique fencing/reconciliación y procesa la misma tarea.
- El readback exige una sola tarea, el mismo task ID, estado completed, restart_count=1, claim_generation=2, un registro en restart_history y resultado persistido que identifica la segunda generación.

El límite de reinicios permanece declarado en el tipo (`max_restarts=2`); el worker mantiene `max_abandoned_restarts=2` como fallback del runtime, no como un segundo ledger.

Se actualizó también el nombre del gate de ArtifactStore en `.github/workflows/test.yml` para identificar la versión CAYU 0.30.0.

**Estado de evidencia:** código y test añadidos; CI del HEAD más reciente aún no está disponible en la lectura actual. Hasta que el job `cayu-app` complete en el SHA exacto, P4 permanece **IMPLEMENTED / NOT YET VERIFIED**. La prueba de SIGKILL cubre una recuperación; la aceptación final debe además comprobar que una tercera pérdida después de dos reinicios termina cancelada por el límite, sin crear otra tarea.


## 45. CAYU 0.37.0 — compatibilidad, migración y decisión de adopción — 2027-01-01

### Release verificada

- Versión objetivo: `cayu[otel,server]==0.37.0`.
- Tag/source commit upstream: `91812190ec5058a1548cf55b998fc50c682669f3`.
- Wheel universal: `cayu-0.37.0-py3-none-any.whl`.
- SHA-256 publicado por PyPI: `1d225a6e611258dfae8bb1a4cf981e8feb71337b5107e6dc3254eb05ca29cb90`.
- Provenance de PyPI vincula el artefacto al repositorio `cayu-dev/cayu`, al commit anterior y al workflow de publicación upstream.

### Cambios incompatibles identificados en release notes

1. Migración de almacenamiento obligatoria: revision 183 → 194; compatibility floor 161.
2. SQLite: detener todos los procesos 0.36.x antes de migrar. Un proceso viejo que escriba después de migrar puede perder sus escrituras.
3. PostgreSQL: despliegue escalonado solo bajo las condiciones de drenaje documentadas por upstream; no se debe asumir que cualquier rolling deploy es seguro.
4. Completar sesiones/turnos/closures pendientes y resolver perfiles de ejecución que 0.37.0 ya no acepta sin adopción explícita.
5. Contratos de stores personalizados cambian, incluyendo `TaskStore.release_task(status_reason)`, `SessionStore.retire_continuation(events)`, `NoticeStore.raise_notice(reopen_if_changed)` y métodos de revisión/borrado de `KnowledgeStore`.
6. Cambia el comportamiento de dispatch sin worker elegible: queda `pending` con `status_reason`, no se debe interpretar como fallo terminal.
7. Tareas restartable recuperan `pending` al perder lease. Se debe verificar la semántica del fencing y no confundir reintentos de handler con reinicios por pérdida del worker.
8. Se incorporan recuperaciones automáticas de aprobaciones y sesiones al arrancar; el impacto sobre efectos externos e idempotencia debe revisarse antes de habilitar servicios.

### Alcance de esta rama

La aplicación SCC-CAYU tiene adaptadores y endpoints que consumen contratos CAYU, pero la búsqueda de código no constituye una prueba completa de compatibilidad. El test de worker SIGKILL en esta rama también estaba fallando sin mostrar el traceback del subprocess. Se corrigió el fixture para escribir un archivo `.error` con el traceback y para incluir stdout/stderr en el fallo; esto mejora el diagnóstico, pero no declara el test verde.

### Gate obligatorio antes de fijar 0.37.0

- [ ] Resolver dependencias desde el manifiesto exacto `cayu[otel,server]==0.37.0` con uv y generar lock reproducible; nunca editar hashes manualmente.
- [ ] Revisar todos los imports usados por `cayu-app` contra los exports de 0.37.0.
- [ ] Revisar e implementar los cambios de protocolos en cada store/adapter propio; no basta con que los nombres de métodos coincidan.
- [ ] Ejecutar pruebas unitarias y de contrato de SCC-CAYU, incluido dispatch, receipts, replay, cancellation, fencing y worker-loss.
- [ ] Validar migración 169 → 194 en una copia desechable de SQLite y, si se usa, PostgreSQL de prueba; comprobar integridad y rollback operativo.
- [ ] Ejecutar CI completa en el SHA exacto y conservar logs/artifacts.
- [ ] Mantener PR Draft y no migrar datos operativos ni activar workers productivos durante esta adopción.

### Decisión

Se confirma 0.37.0 como versión objetivo. No se cambia todavía el pin de 0.30.0: la migración de storage y los cambios de API requieren adaptación y lock generado por el resolver. Un pin actualizado con lock viejo o una migración no probada dejarían el repositorio inconsistente. La adopción se considera **IN PROGRESS / NOT VERIFIED** hasta cerrar todos los gates anteriores.

Fuente primaria: release notes upstream de CAYU v0.37.0 y provenance del wheel publicado en PyPI.

## 46. CAYU 0.37.0 — primer CI de compatibilidad y corrección de fencing — 2027-01-01

El primer CI completo posterior a la adopción de 0.37.0 terminó con 224 pruebas aprobadas y un fallo en `test_sigkill_recovery_reuses_exact_native_task_and_fences_old_claim`. El fallo no fue una pérdida de la tarea ni un error de recuperación: el readback observó `claim_generation=4`, mientras la prueba exigía el valor rígido `2`. CAYU 0.37.0 puede avanzar la generación durante las operaciones de supervisión/reclamación de lease; la generación es un token de fencing monotónico, no un contador que deba incrementarse exactamente una vez.

Se corrigió la aserción de la prueba para comprobar el contrato semántico:
- la generación recuperada es estrictamente mayor que la generación reclamada por el primer proceso;
- el resultado durable registra la generación final efectivamente reclamada;
- se mantiene la exigencia de una única tarea, mismo ID, estado `completed`, un reinicio lógico y una entrada de historial.

Commit de corrección: `218d353120b1d26090ef854fa64dcd06ce01d07b`.

En el CI disparado por ese commit:
- QCID Incremental Clean Code Gate: success.
- Static quality and prompt-contract tests: success.
- SBOM generation/schema validation: success.
- SAST + locked dependency audit: success.
- Git history/working-tree secret scan: success.
- SCC governance, scaffolding safety, SCC container y OPC agents: success.
- `cayu-app`: seguía en ejecución al registrar esta actualización; su log aún no estaba disponible.

**Disposición:** la corrección elimina una expectativa de test demasiado estricta, no cambia la lógica de fencing ni debilita el control de concurrencia. P4 permanece **IN PROGRESS / NOT VERIFIED** hasta que el job `cayu-app` termine en este SHA y se inspeccione el resultado. No se habilita ejecución productiva ni se cambia el estado Draft del PR.


## 47. CAYU 0.37.0 — CI completo aprobado y deuda de warnings clasificada — 2027-01-01

### Resultado del SHA documental `5f204a727f0bca327ac07da6ba33a880c7057d84`

El workflow **Tests** (`53128163805`) terminó en `success`. Todos sus jobs finalizaron correctamente:

- `cayu-app (tests + check + OPC ArtifactStore)`: success.
- Project scaffolding safety tests: success.
- OPC agents: success.
- SCC container build + isolated liveness: success.
- SCC governance: success.

En `cayu-app` se ejecutaron **225 pruebas aprobadas**, sin fallos, en 180.22 s. El check de CAYU 0.37.0 se ejecutó con `--fail-on warning` y devolvió `diagnostics: []`. La verificación de OPC ArtifactStore registró **4 pruebas aprobadas**. El artefacto de cobertura XML fue generado y cargado en el run `53128163805` (artifact ID `18397018355`).

Los otros gates del mismo SHA también finalizaron correctamente:
- QCID Incremental Clean Code Gate: success.
- P8 Continuous Quality Gates: success.
- Security checks: success.

### Tratamiento de warnings

El job de `cayu-app` reportó **49 warnings** aunque las 225 pruebas pasaron. El log identifica, entre otros:
- `StarletteDeprecationWarning` por el uso de `httpx` con `starlette.testclient`.
- `ResourceWarning` por conexiones SQLite no cerradas, con trazas en módulos de `cayu` (`_event_watcher_delivery.py`, `_phase_timing.py`, `_sqlite_eval_schema.py`) y fixtures de pytest.
- Avisos de deprecación de Node.js en acciones de GitHub.

No se suprimen ni se convierten en falsos errores. Se clasifican como deuda de mantenimiento observada; antes de atribuir cada fuga a SCC-CAYU hay que aislar si el origen es código propio, dependencia upstream o fixture. El check de CAYU no reportó diagnósticos bloqueantes.

### Corrección de estado

La ejecución anterior del run `53127828113` fue cancelada por una ejecución posterior; no constituye un fallo de pruebas. El run posterior `53128163805` terminó correctamente y aporta la evidencia final para este incremento.

**Disposición:** la suite de CI de la rama queda **GREEN** para el SHA documentado; la prueba de recuperación SIGKILL queda verificada dentro de las 225 pruebas. Esto no equivale a certificar migración de datos operativos ni habilitar producción. La PR #82 permanece abierta y Draft; no se ha realizado merge ni migración sobre el servidor.

## 48. CAYU 0.37.0 — prueba durable del límite de reinicios por pérdida de worker — 2027-01-01

Se añadió `test_native_opportunity_task_cancels_after_two_worker_loss_restarts` en `cayu-app/tests/test_opportunity_dispatch.py`.

### Alcance de la prueba

- Usa `SQLiteTaskStore` real y un reloj controlado para hacer determinista la expiración de leases.
- Crea una tarea nativa con `restartable=True` y `max_restarts=2`.
- Simula tres pérdidas consecutivas de worker sobre la misma tarea, cada una con claim y dispatch-start registrados, y hace reconciliación de abandono con evidencia `quiescent`.
- Verifica que la primera y segunda pérdida reencolan la misma tarea, incrementan `restart_count` y añaden un registro a `restart_history`.
- Verifica que la tercera pérdida no reencola la tarea: CAYU la deja `CANCELLED`, conserva `restart_count=2`, registra evidencia con prefijo `restart-limit-reached:` y no permite un nuevo claim.

Esta prueba ejercita el contrato real de reconciliación y persistencia de CAYU 0.37.0. No se presenta como una tercera prueba SIGKILL de subprocess: la pérdida de worker se simula en el store mediante lease expirado y fencing, mientras que el test existente sigue cubriendo SIGKILL real para la primera recuperación.

Commit: `0b4f9b1f7e25a8700ce6f0ab72eb70d06a3c4449`.

**Estado:** implementación añadida; pendiente de CI en el SHA exacto. No se declara aprobado hasta que el job `cayu-app` y el resto de gates terminen correctamente.

---

## 2027-01-01 — CI follow-up: restart-limit regression and SQLite resource warnings

**Commit under validation:** `344f7e907914f29bb9bdfff414a709ead5b8847a`  
**PR:** #82, still open and Draft; no merge and no production enablement.

### 1. Restart-limit test import correction

The previous CI run failed in `test_native_opportunity_task_cancels_after_two_worker_loss_restarts` because the test referenced `TaskQuery` without importing it. The correction adds the missing import from `cayu.tasks`. It changes no runtime code, task declaration, authorization, operation receipt, retry policy or worker behavior.

The exact-SHA CI rerun has four workflows associated with the commit. QCID, P8 and Security have completed successfully. The Tests workflow is still running; the `cayu-app` pytest step has not yet produced a final result. Therefore this correction is **COMMITTED / CI PENDING**, not VERIFIED.

### 2. ResourceWarning investigation

The prior failed pytest run emitted 49 warnings. The extracted log identified 48 ResourceWarning entries across these reported locations: CAYU memory-evidence schema validation, CAYU validation, event-watcher delivery, phase timing, test fixtures and Pydantic. A warning's reported source location does not, by itself, establish ownership of the connection or prove which caller failed to close it.

The current tests exercise real SQLite task stores, task-reader connections, application lifecycles and process-loss recovery. The next diagnostic step is to capture allocation tracebacks for unclosed SQLite connections and map each allocation to its owner and close path. Do not silence warnings, add speculative duplicate closes, or patch upstream CAYU without reproducing the ownership defect.

### 3. P4 acceptance boundary

The two-restart test now explicitly checks two successful reconciled restarts followed by cancellation on the third worker loss, with no further claim permitted. This is the intended durable cap. P4 remains **PARTIAL / CI PENDING** until the exact-SHA test suite passes and the test evidence is retained. The SIGKILL recovery test and this restart-limit test must both remain part of the required evidence.

### 4. Next actions

1. Obtain the final exact-SHA result for Tests, including `cayu-app` pytest and OPC ArtifactStore adapter tests.
2. If pytest fails, inspect the failing assertion and traceback, then make the smallest contract-preserving correction.
3. Re-run the complete CI on the new SHA; do not reuse results from a previous commit.
4. Capture and attribute SQLite ResourceWarning allocation tracebacks; fix only proven ownership defects.
5. Retain exact-SHA test evidence and update P4 status only after the above acceptance conditions pass.
6. Continue P7 by instrumenting authoritative lease/retry/reconciliation events and proving cross-process trace continuity; do not infer lease-loss metrics from handler exceptions.

No production behavior or governance boundary is changed by this follow-up.


## 2027-01-01 — exact-SHA CI result after generated-capabilities syntax repair

**Validated commit:** `eab2948fd4d47b7ec4684fccae92f42694dc91d6`  
**PR:** #82, open and Draft; not merged.

### CI evidence

The previous run was blocked at `cayu check` because `cayu-app/integrations/generated_capabilities.py` contained an `IndentationError` in `build_mcp_servers()`. The repair reconstructed the MCP declaration dictionary and preserved the nine declared entries, including the Mem0 `SecretRef`. It did not implement the placeholder tools or claim that those integrations are operational.

The exact-SHA run `53187911341` completed successfully:
- `cayu check --fail-on warning --json`: success.
- `cayu-app` pytest: **226 passed**.
- OPC ArtifactStore adapter tests against CAYU 0.37.0: **4 passed**.
- SCC governance: success.
- OPC Agents: success.
- SCC container build and isolated liveness: success.
- Project scaffolding safety tests: success.

The companion exact-SHA gates also completed successfully:
- QCID Incremental Clean Code Gate: success.
- P8 Continuous Quality Gates: success.
- Security checks: success.

### Restart-limit evidence

The test `test_native_opportunity_task_cancels_after_two_worker_loss_restarts` is included in the successful `cayu-app` suite. This closes the previous CI-pending status for that test. Its scope remains the persisted lease-expiry/reconciliation and fencing scenario described above; it is not evidence of every possible process-crash topology.

### SQLite warnings remain open

Despite the green test job, pytest reported **49 warnings**, including unclosed SQLite connection ResourceWarnings. Reported locations include CAYU memory-evidence schema code, CAYU validation and phase-timing code, pytest fixtures, and Pydantic context management.

The warning locations do not identify the allocating owner. No suppression, speculative close, or upstream patch is accepted as a fix. Root-cause attribution still requires allocation tracebacks and a demonstrated owner/close lifecycle.

### Disposition

- TaskQuery import correction: **CI VERIFIED**.
- Generated-capabilities syntax repair: **CI VERIFIED**.
- Two-restart cap regression: **CI VERIFIED within the exact-SHA suite**.
- SQLite ResourceWarnings: **OPEN — root cause not yet established**.
- P7 distributed trace/metrics acceptance: **PARTIAL / OPEN**.
- Production: **not enabled**; PR #82 remains Draft and unmerged.


## 2027-01-01 — exact-HEAD CI consolidation after SQLite test correction

**Validated PR head:** `ae07174bf0a5f687f3b01f2eeb21b49089c44e92`  
**PR #82:** open, Draft, not merged. No production enablement.

### Exact-SHA workflow results

All four workflows associated with this exact commit completed successfully:

| Workflow | Run | Result |
|---|---:|---|
| Tests | 53195922914 | SUCCESS — all 5 jobs |
| P8 Continuous Quality Gates | 53195922925 | SUCCESS — both jobs |
| Security checks | 53195923455 | SUCCESS — both jobs |
| QCID Incremental Clean Code Gate | 53195922961 | SUCCESS |

The relevant test outputs are:

- SCC Governance: **993 passed**, 48 subtests passed, **848 warnings**, 37.14 s; branch coverage 76%.
- CAYU app: **226 passed**, **49 warnings**, 164.33 s; branch coverage 72%.
- OPC Agents: **778 passed, 2 skipped**, 30 warnings, 8.89 s; branch coverage 73%.
- OPC Agent route-intake regression suite: **18 passed**.
- OPC ArtifactStore adapter tests against CAYU 0.37.0: **4 passed**.
- Project scaffolding safety job: success.
- SCC container build and isolated liveness: success.
- QCID: no new Ruff violations on changed source lines; 11,591 added/changed lines scanned.
- P8: static quality and prompt-contract tests passed; CycloneDX SBOM conformed to official schema 1.6 and was retained as an artifact.
- Security: SAST and locked dependency audit passed; pip-audit reported no known vulnerabilities for the three audited dependency sets; secret-history scan completed successfully.

### SQLite connection regression correction

The exact-SHA failure in the prior commit was caused by one remaining `Mock` reference in the second SQLite connection-close test. It was replaced with `MagicMock` in commit `ae07174bf0a5f687f3b01f2eeb21b49089c44e92`. Both SQLite connection-close regression tests are now included in the successful 993-test SCC Governance run. This verifies the test correction and the exercised close assertions; it does **not** prove that all 848 warnings are resolved.

### Warnings and exclusions

Warnings remain material and open: SCC Governance reported 848; CAYU app 49; OPC Agents 30. The current CI is green despite these warnings. Do not claim warning-free execution or infer that every warning is an SQLite leak. Allocation ownership and lifecycle still require attribution before modifying upstream or fixture code.

Two OPC Agents tests were skipped; they are not counted as passed. The successful CI does not, by itself, establish a complete independent multi-process SCC → CAYU → SCC enterprise acceptance run, full A7 publication of eleven real artifacts, P9 authenticated human operator identity, or P10 independent assessment.

### Disposition

- Exact-SHA CI suite: **GREEN**.
- SQLite regression test correction: **CI VERIFIED**.
- P4 worker-loss/restart tests: **included in green suite**, with previously documented scenario boundaries; not a blanket guarantee for all crash topologies.
- P7: **PARTIAL**; durable cross-process trace/receipt/reconciliation and complete lease/retry event metrics remain open.
- P8 configured CI gates: **PASS** on this SHA; warnings and skipped tests remain visible.
- P9: **PARTIAL/BLOCKED** on canonical human identity and full canonical projections.
- P10: **PREPARED / NOT ASSESSED**; independent assessor not assigned.
- PR #82 remains Draft and unmerged; production remains disabled.

## 2027-01-01 — SQLite result-store read-path ownership correction

**Implementation commits:** `033bcbe8053a66aedb29c686cbe719bdcb1e5d54` and `52a7008cb6517f8675e8362202c3cc119c66f2a7`.

### Finding

Inspection of the current SCC result store found that `save_execution()` used the managed connection context, but `get_execution()` still used `with _connect() as db`. The sqlite3 connection context manager commits or rolls back a transaction; it does not close the connection. This left a concrete SCC-owned read-path resource leak.

### Correction

- Changed `get_execution()` to use the existing `_managed_connection()` context manager.
- Added `test_cayu_result_store_closes_connection_after_successful_read`, asserting both returned persisted values and explicit connection closure.
- Reused the existing connection lifecycle helper; no new store, pool, or connection abstraction was introduced.

### Validation boundary

The change is committed to the PR #82 branch. CI for the new exact HEAD must complete before this correction is marked CI-verified. This finding establishes one SCC-owned leak; it does not attribute or resolve the remaining warnings from CAYU, fixtures, Pydantic, or other packages.

### Next diagnostic step

After exact-SHA CI, capture allocation tracebacks for remaining ResourceWarnings and classify each by allocating component and owner lifecycle. Fix only proven leaks, retaining warning visibility.


## 25. Specification worker failure metrics — 2027-01-01

The native specification-contribution worker records failed handler attempts in the shared bounded failure counter. Input/type validation failures are classified as `validation_error`; other uncategorized exceptions remain `execution_or_persistence_error`. Exceptions continue to propagate so CAYU retains its existing task failure and retry semantics. No authorization or security categories are attributed to this worker because its current handler does not own those checks.

A focused regression test asserts both the terminal failed-attempt counter and the validation failure-class counter for an unsupported task type. This code-level change does not by itself prove end-to-end retry, lease-loss, external collector, or production telemetry acceptance. Exact-HEAD CI is required before this increment is considered validated.
