# SCC Opportunity Reconciliation Worker

## Purpose

Run the SCC-owned periodic readback and settlement loop as a separately
supervised process. It does not execute tasks and does not replace CAYU's
TaskStore, workers, or ArtifactStore. It polls SCC's durable dispatch-intent
records and delegates every eligible item to
`SCCOpportunityReconciliationAdapter`.

Run one or more instances only when they share the same SCC database and CAYU
readback endpoint. SQLite claims and fencing tokens coordinate competing
instances; use a persistent database on storage that supports SQLite locking.
Do not place the database on an unreliable network filesystem.

## Required configuration

Set these variables in the process environment or a protected environment file:

- `SCC_DATABASE_PATH`: exact SQLite database path used by the running SCC API.
  Do not create a second database for the worker.
- `CAYU_SCC_READBACK_BASE_URL`: CAYU internal application base URL ending in
  `/app`, as required by the SCC-CAYU readback routes.
- `CAYU_SCC_DISPATCH_TOKEN`: same machine credential configured for the
  authenticated CAYU readback endpoints.

Optional settings:

- `SCC_RECONCILIATION_INTERVAL_SECONDS`: polling interval; default 15.
- `SCC_RECONCILIATION_BATCH_SIZE`: maximum candidate count per pass; default 20.
- `SCC_RECONCILIATION_LEASE_SECONDS`: reconciliation claim lease; default 60.
- `CAYU_SCC_READBACK_TIMEOUT_SECONDS`: HTTP timeout; default 15.
- `CAYU_SCC_READBACK_ALLOW_HTTP_INTERNAL`: set to `true` only for a trusted
  internal network; otherwise use HTTPS or loopback HTTP.
- `SCC_RECONCILIATION_LOG_LEVEL`: default INFO.

Never commit credentials or put the bearer token in command-line arguments.

## Run

From the SCC repository root, using the same Python environment as SCC:

```bash
PYTHONPATH=src python scripts/run_scc_reconciliation.py
```

Run it under the host's process supervisor (for example systemd or a container
restart policy). The process handles SIGTERM/SIGINT and exits cleanly. The
supervisor should restart it after an unexpected process failure.

## Safety and behavior

- The candidate query is bounded and deterministic.
- Submission recovery states without a persisted CAYU task identity are skipped;
  this process never resubmits an ambiguous task.
- The adapter obtains the authoritative reconciliation lease and fencing token.
- A nonterminal CAYU task is deferred; its claim expires before another attempt.
- A terminal success is settled only after SCC verifies the authorization,
  five-session measured usage, dossier structure, artifact metadata and bytes.
- Failed/cancelled executions or unverifiable evidence remain held as UNKNOWN
  for governed exception handling; they are not silently settled as zero.
- One candidate failure is logged and does not prevent later candidates from
  being processed.
- The worker does not expose a new public HTTP endpoint.

## Operational acceptance still required

Unit tests and CI do not prove the worker is running against the production
SQLite database or that CAYU readback credentials are correct. Before enabling
it as an unattended service, verify on the target host:

1. The API and worker use the identical `SCC_DATABASE_PATH`.
2. The worker can reach the CAYU readback endpoint using the machine credential.
3. A real submitted CAYU task is observed as nonterminal, then later reconciled.
4. Duplicate worker instances cannot settle the same intent twice.
5. Restarting the worker during readback does not bypass lease/fencing checks.
6. The resulting budget reservation and dispatch intent are both terminal and
   the evidence digest is persisted.

GPU inference qualification remains a separate acceptance activity.


### Snapshot correlation contract — 2026-12-25

The CAYU opportunity workflow consumes `snapshot_id` and `snapshot_digest` from the SCC-provided `context` object. Both values are required to build the five-phase dossier, included in its canonical digest, copied into ArtifactStore metadata, returned in the published receipt, and echoed in the completed task result. CAYU does not create or approve a Snapshot; SCC remains the source of the immutable Snapshot and authorization. The SCC reconciler must independently compare these fields with its persisted Snapshot before settlement. The updated contract and tests are present in this PR; no runtime E2E result is claimed.


### Snapshot-bound artifact readback — 2026-12-25

The machine-only CAYU artifact readback route enforces the same Snapshot identity across the persisted task input context, completed task result, publication receipt, and ArtifactStore metadata. It returns `snapshot_id` and `snapshot_digest` with the verified artifact projection. The HTTP readback fixture asserts both values. The SCC-side immutable Snapshot verifier is now present in the integration branch described below; neither Python execution nor cross-process E2E is claimed for that branch.


### QCID and Copilot integration — 2026-12-25

The SCC governance package now carries the canonical QCID evidence store and
its project-scoped read-only Copilot query:

- `packages/scc_governance/src/scc_core/quality_director.py` stores append-only
  assessments, findings, independent verifications, mitigation evidence,
  gate recommendations and improvement proposals in the SCC SQLite database.
- `SCCCopilot` obtains the QCID store from the same canonical database unless
  an explicit store is injected. The `scc.qcid_assess_gate` tool is exposed
  only to project-bound Copilot sessions; unbound sessions cannot query it,
  and cross-project arguments are rejected by the existing scope guard.
- QCID remains a recommendation/evidence function. It does not authorize
  dispatch, settle budget, change policy or accept a deliverable.
- The nine-stage identifier contract is reused from
  `lifecycle_stages.py`; QCID retains exact legacy-label lookup for historical
  records and uses canonical IDs for new lifecycle evidence.

The tests ported with this integration cover QCID persistence, independent
verification, gate recommendations, canonical stage IDs, unbound Copilot
rejection and cross-project isolation. They are authored but have not been
executed against this branch.

This integration does **not** yet establish automatic continuous invocation
of Copilot, Project Director and QCID for every CAYU event. Project Director
continues to own objectives and immutable plans; CAYU continues to own task
execution and runtime events. The next integration boundary must consume
CAYU's persisted task/result evidence and map it to SCC lifecycle transitions
without adding a second scheduler, event store or task engine. Until that
bridge and its cross-process tests are implemented, the three transversal
functions must not be described as runtime-verified end-to-end.

### Persisted Snapshot reconciliation integration — 2026-12-25

The integration branch now contains the SCC-side Snapshot verification path:

- `project_access.py`: explicit project ACL used by Snapshot construction.
- `project_context_snapshot.py`: deterministic Snapshot builder, canonical digest and digest verifier.
- `project_context_snapshot_store.py`: immutable, project/principal-scoped Snapshot persistence.
- `opportunity_reconciliation.py`: requires an injected `PersistedSnapshotResolver`; rehydrates the exact persisted `OperationRequest` through `dispatch_operation_links`, verifies its payload digest through the existing store, loads the immutable Snapshot and compares its canonical content with the embedded Snapshot.
- The evidence verifier compares Snapshot ID/digest across task input context, task result, publication receipt, artifact metadata and dossier. A request digest is not accepted as a substitute for Snapshot identity.
- `execution_governance.py` now supports renewal of a live reconciliation lease under the same worker ID and fencing token. The adapter renews before artifact readback.

This reuses the existing `governed_dispatch.py` durable operation↔intent link and `store.py` OperationRequest persistence. It does not create another dispatch-link registry.

The corresponding Snapshot, ACL, dispatch and reconciliation tests are present in
`packages/scc_governance/tests/`. They have not been executed in this integration branch. Run from `packages/scc_governance`:

```bash
python -m pytest -q tests/test_project_access.py tests/test_project_context_snapshot.py tests/test_project_context_snapshot_store.py tests/test_scc_governed_dispatch.py tests/test_scc_opportunity_reconciliation.py
```

Do not mark this integration PASS until the command exits zero and its output,
Python version, environment and commit SHA are recorded. A live SCC↔CAYU 0.28.0
execution remains a separate acceptance test.

### Durable dispatch-link verification hardening — 2026-12-25

`PersistedSnapshotResolver` now validates the complete durable correlation before loading the immutable Snapshot:

- It reads the linked operation ID, project ID, idempotency key and dispatch request digest from `dispatch_operation_links`.
- It compares project/task/action, authorization ID, dispatch intent ID, plan ID and idempotency key with the persisted `OperationRequest` and `DispatchIntent`.
- It recomputes the dispatch-level request digest using the same canonical fields as `GovernedDispatchCoordinator.dispatch` (`principal_id`, `project_id`, `plan_id`, `task_id`, `action`, and `payload`) and requires equality with both the durable link and intent digest.
- This digest is intentionally distinct from `OperationRequest.payload_digest`: the latter protects the persisted operation payload with a different canonical field set. The resolver verifies both through their respective existing contracts.

Focused tests have been added for the valid resolver path, link digest tampering, link idempotency tampering, intent digest mismatch and actor/payload integrity failure. They are authored but have not been executed. The full command remains:

```bash
cd packages/scc_governance
python -m pytest -q tests/test_project_access.py tests/test_project_context_snapshot.py tests/test_project_context_snapshot_store.py tests/test_scc_governed_dispatch.py tests/test_scc_opportunity_reconciliation.py tests/test_quality_director.py tests/test_qcid_copilot_integration.py
```

Do not mark the resolver hardening PASS until the tests run successfully and the output, environment, Python version and exact commit SHA are recorded.

### Runtime lifecycle event boundary — 2026-12-25

Inspection of the pinned CAYU 0.28.0 source confirms that its scoped resource router exposes `POST /events/query` and `POST /supervision-events/query`. `EventQuery` supports `session_id`, `task_id`, event-type filters, `after_sequence`, `before_sequence`, bounded `limit` and sequence ordering; each `EventRecord` contains a per-session sequence and the event. The CAYU opportunity workflow emits phase-completion and dossier-ready custom events. This establishes a native read/query seam in CAYU source; it does not establish that the generated SCC-CAYU host mounts the router or authenticates SCC to it.

Inspection of this branch's `cayu-app/app.py` confirms that `build_app` constructs `CayuApp` and registers the task types but does not call `create_resource_router`. The configured `integrations.http:build_router` entry is a separate router and is not evidence that the scoped resource router or its trusted `authenticate` callback is mounted. No SCC service identity or resource-access policy callback is wired here. Therefore the upstream query API is not currently a usable SCC integration endpoint in this generated application.

The current SCC `RuntimeAdapter` protocol exposes `submit` and `inspect`; the opportunity-specific transport exposes task inspection and artifact readback, but does not yet consume CAYU's scoped event-query route. The source query uses per-session sequence numbers, not a single global cursor. A consumer querying multiple task sessions therefore cannot safely advance one shared `after_sequence` value; it must discover and track each relevant session's sequence independently, or use a separately proven task-scoped projection contract.

This branch does not invent a second event bus or claim continuous Project Director/QCID invocation. The next lifecycle bridge must verify host mounting/authentication, discover the exact workflow session(s), and implement per-session durable checkpoints plus idempotent SCC projection. Existing `audit_events` is append-only but `record_event` generates a fresh event ID on every call; it cannot serve as an idempotent consumer without a stable source-event identity or deterministic deduplication key.

### Runtime boundary terminology

The runtime module's stale version-specific transport description has been removed. Its task API is now explicitly documented as an expected deployment contract that must be verified against the configured CAYU 0.28.0 deployment before enablement; this documentation change is not a compatibility test.

### Authenticated CAYU event readback and idempotent SCC projection — 2026-12-25

The existing machine-to-machine `/app/internal/scc/opportunity-evaluations/{task_id}` surface now has two read-only event endpoints:

- `GET .../{task_id}/event-sessions?cursor=&limit=` discovers sessions whose CAYU session metadata is associated with the exact task, using CAYU's native `SessionQuery(task_id=...)` and its opaque page cursor.
- `GET .../{task_id}/events?session_id=&after_sequence=&limit=` reads a bounded event page for one discovered session. It applies both the exact task ID and session ID to CAYU's native `EventQuery`, with a 1 MiB response budget and a maximum page size of 500.

Both endpoints reuse `CAYU_SCC_DISPATCH_TOKEN`, revalidate the persisted opportunity task's dispatch/authorization/digest identity, and do not expose general session access. Event sequence cursors are per session and must never be merged into one task-global cursor.

SCC's `CayuOpportunityHTTPTransport` validates the returned task/session identities and monotonic sequence. `CayuEventReconciler` discovers all task sessions, reads from each session's own durable checkpoint, and projects source events into the existing SCC SQLite governance store. The additive `cayu_event_projection` table is a consumer deduplication/checkpoint ledger, not a second event bus. Projection and the corresponding `audit_events` append occur in one SQLite transaction. Exact replay is a no-op; replay of the same source key with different content is rejected.

Each projected audit event is scoped to the SCC project and carries the CAYU runtime task, SCC task, source session, source sequence, source event ID, type and original event payload. This makes the evidence available through the existing project audit stream. It does not yet auto-create QCID assessments or mutate Project Director plan state; those are governed decisions and must remain explicit, evidence-bound operations rather than side effects of arbitrary event ingestion.

New tests cover authenticated event session discovery, per-session event readback, invalid cursors, projection deduplication, conflicting replay and repeat reconciliation. They are authored but remain unexecuted in this environment. No live CAYU host or SCC deployment was contacted.

Focused test command (from `packages/scc_governance`):

```bash
python -m pytest -q tests/test_scc_governed_dispatch.py tests/test_scc_opportunity_reconciliation.py
```

CAYU app tests (from `cayu-app`):

```bash
python -m pytest -q tests/test_web_app.py
```

Operational limitation: `CayuEventReconciler.reconcile_task` is an explicit pull/reconcile operation. It is not a background daemon, scheduler, or always-on event consumer. It can be called by the existing reconciliation worker; automatic cadence/trigger wiring is intentionally not claimed until that worker's lifecycle is verified.

### Event contract hardening — 2026-12-25

A source inspection of the public CAYU repository's current `main` branch confirms that its public `Event` model carries `id`, `session_id`, `type` and object-valued `payload`; `EventRecord` carries the per-session `sequence` and the `event`. The event consumer now rejects malformed event identity/type/payload before attempting SQLite projection, rather than allowing missing fields to surface as an unclassified `KeyError`.

The reconciler also rejects a repeated, blank or non-advancing session-list cursor. This prevents a malformed transport response from trapping a reconciliation call in an unbounded pagination loop.

**Version qualification:** the upstream GitHub repository did not resolve a `0.28.0` tag/ref during this inspection. The source-shape observation above is therefore evidence from upstream `main`, not proof against the deployed/pinned CAYU 0.28.0 artifact. Exact version compatibility remains unverified and must be checked against the actual pinned source/package before production enablement.

The hardening is code-reviewed at the repository level only. No Python tests, integration tests or cross-process E2E were executed in this environment.

### Project Director and QCID evidence consumption — 2026-12-25

The durable CAYU event projection now has two explicit, read-only consumers. Both query the existing `cayu_event_projection` ledger by exact `project_id` and SCC `task_id`; neither scans global audit history or changes CAYU execution state.

**Project Director**
- `ProjectDirectorStore.list_execution_observations(project_id, task_id, limit)` returns the projected event envelope, runtime execution ID, session ID, per-session sequence, event ID, payload digest and projection timestamp.
- This is an observation/read path only. It does not rewrite objectives, plan revisions, task dependencies, task status or progress percentages. The published plan remains immutable.

**QCID**
- `QualityDirectorStore.execution_evidence_bundle(project_id, task_id, gate, limit)` returns task-scoped execution observations alongside the existing QCID gate recommendation.
- It explicitly returns `assessment_created: false`; reading runtime events does not create an assessment, finding, independent verification or mitigation.
- Gate evidence still has to be assessed against an identified lifecycle gate and artifact by the existing QCID assessment workflow. Runtime event presence alone is not a quality PASS.

**Copilot**
- Project-bound Copilot now exposes `scc.list_execution_observations` and `scc.qcid_execution_evidence` in addition to the existing `scc.qcid_assess_gate`.
- The project scope guard applies to both new tools. Unbound sessions cannot call the QCID evidence tool, and a caller cannot override the bound project ID.
- Copilot can inspect the same durable evidence that Project Director and QCID read; it does not gain authority to alter plans, authorize dispatch or accept deliverables.

**Verification added (not executed):**
- `test_scc_project_director.py`: exact project/task scoping and read-only observation retrieval.
- `test_quality_director.py`: QCID evidence bundle, existing gate recommendation and no automatic assessment creation.

**Remaining boundary:** this is a read-side integration, not automatic lifecycle progression. There is no event-type-to-stage transition map, no implicit plan mutation, and no automatic QCID assessment. Those require a governed decision/evidence contract, not heuristics over arbitrary CAYU events. The reconciler remains explicitly invoked; this change does not add a daemon or scheduler.

**Copilot verification coverage added (not executed):** `test_qcid_copilot_integration.py` now exercises project-bound access to the QCID execution evidence tool, verifies the returned evidence and read-only gate status, and confirms an unbound session is rejected. The test uses the existing Project Director and QCID stores on the same SCC database; no parallel data store is introduced.


### Explicit lifecycle-stage classification of CAYU observations — 2026-12-25

QCID's read-only execution evidence bundle now classifies each projected event using only an explicit `payload.lifecycle_stage_id` field. The value must match one of the nine canonical identifiers in `lifecycle_stages.py`. Events without that field are returned as `UNMAPPED`; their event type, task status or wording is never used to infer a lifecycle stage. An explicitly supplied but unknown identifier raises validation failure rather than being silently accepted or treated as unmapped.

This is an evidence classification only. It does not advance the lifecycle, update Project Director plans, create QCID assessments, authorize dispatch or accept deliverables. A canonical stage ID alone does not prove Snapshot, authorization, artifact or executor correlation; those identities still require explicit verified evidence before any governed transition can be considered. Tests have been authored for unmapped, explicit-valid and invalid-stage observations; they have not been executed in this environment.

### Governed correlation audit: projected events versus reconciled execution — 2026-12-25

A follow-up source audit traced the durable execution-governance records and the opportunity evidence verifier. The result is deliberately split into what SCC can prove today and what remains absent from the event envelope.

**Authoritative records inspected**

- `ExecutionGovernanceStore.get_intent(intent_id)` returns the durable dispatch intent, including authorization, project, plan, SCC task, request digest, runtime name and runtime execution ID.
- `get_authorization(authorization_id)` returns the corresponding durable authorization and principal identity.
- `record_runtime_submission(...)` persists the runtime name and runtime execution ID only while the caller owns the active submission claim and fencing token. It does not record the identity of a CAYU worker or agent that later executes individual workflow steps.
- `complete_reconciliation(...)` persists the terminal state and non-empty `reconciliation_evidence_digest` only under the active reconciliation claim/fencing token. The opportunity adapter reaches the atomic budget/intent settlement path through `BudgetLedger.reconcile_execution(...)` after `verify_cayu_opportunity_evidence()` succeeds.
- `verify_cayu_opportunity_evidence()` verifies the persisted authorization and intent against the task, Snapshot, receipt, dossier, ArtifactStore metadata and exact artifact bytes. Its evidence digest binds authorization ID, intent ID, project/plan/SCC task, runtime execution ID, request digest, Snapshot ID/digest, artifact ID/content digest, dossier digest and usage digest.

**What this establishes**

The durable dispatch intent is the authoritative join point between SCC authorization and the submitted CAYU runtime execution. A projected event can be associated with that execution only when its `runtime_execution_id`, `project_id` and `task_id` match the exact persisted intent and the intent has reached a terminal reconciled state with a valid persisted reconciliation evidence digest. The event projection itself remains an observation ledger; it is not a substitute for the reconciliation verifier.

**Identity limitation — do not overstate executor authentication**

The inspected `DispatchIntent` schema and `record_runtime_submission()` persist the SCC submission worker's claim identity only as part of the governance event/claim lifecycle; the durable intent does not expose a separately authenticated CAYU executor principal. The current projected CAYU event envelope validates event ID/type/payload and runtime/session/task sequencing, but does not establish a cryptographically or otherwise trusted actor identity for the worker/agent that emitted the event. The authorization's `principal_id` identifies the authorizing SCC principal, not the CAYU executor. These identities must not be conflated.

Accordingly, a future correlation read model must distinguish at least:

- `PROJECTED_ONLY`: event exists in the SCC projection, but no matching terminal reconciled intent/evidence digest has been proven.
- `RECONCILIATION_VERIFIED`: exact runtime execution, project and SCC task match a terminal intent whose reconciliation evidence digest is persisted. This proves execution-level governance correlation, not the individual event emitter's authenticated identity.
- `EXECUTOR_IDENTITY_UNVERIFIED`: execution-level governance correlation exists, but no trusted CAYU executor identity is bound to the event.
- `CORRELATION_CONFLICT`: an identity field conflicts with the authoritative intent; fail closed rather than downgrade the conflict to an unmapped observation.

No code currently promotes an event to a fully executor-authenticated evidence status. No lifecycle transition or stage acceptance may rely on a claim that the current event envelope proves the executor identity. A future implementation must first define and verify a CAYU-side trusted actor contract (not infer it from task ownership, event type, session metadata or SCC's submission worker ID), then add focused tests for matching/mismatching runtime IDs, project/task mismatch, absent reconciliation digest, terminal state, digest shape and missing/untrusted executor identity.

**Scope and validation**

This update records a source-level contract audit only. It does not add a second authority table, Snapshot store, event bus, scheduler or executor identity. No code was changed in this audit step; no tests were run. The branch's previously authored tests remain unexecuted, and no CI, E2E, production enablement or merge is claimed.


### Dispatch/Snapshot digest separation audit — 2026-12-25

Una revisión del flujo real `GovernedDispatchCoordinator.dispatch()` frente a `PersistedSnapshotResolver.__call__()` encontró una brecha no cubierta por los tests unitarios existentes.

**Hallazgo 1 — digest conflado.** En la ruta preaprobada, `dispatch()` asigna `digest = authorization_request_digest`. Ese mismo valor se persiste como `DispatchIntent.request_digest` y `dispatch_operation_links.request_digest`. En cambio, `PersistedSnapshotResolver` recomputa el digest de despacho a partir de `principal_id`, `project_id`, `plan_id`, `task_id`, `action` y el payload persistido, y exige que coincida con ambos registros. El digest de Snapshot y el digest de despacho son contratos distintos y no deben reutilizarse como si fueran equivalentes.

**Hallazgo 2 — referencias de correlación.** El resolver exige que el `OperationRequest.payload` incluya `authorization_id` y `dispatch_intent_ref`, además de `plan_id` y el Snapshot embebido. `dispatch()` no demuestra en su construcción que esos vínculos se incorporen de forma canónica antes de calcular y persistir el digest. Las pruebas `test_dispatch_consumes_exact_preapproved_authorization_without_policy_or_second_auth` y pruebas de motor/reintento verifican reutilización de autorización y ausencia de segunda evaluación, pero no invocan el `PersistedSnapshotResolver` con la operación resultante.

**Estado:** brecha de integración confirmada por inspección estática; no es un fallo observado en la suite 540/540. No modificar el código mediante una sustitución superficial: `dispatch_intent_ref` depende del intent que se crea y el digest debe cubrir la forma final exacta del payload. El siguiente cambio debe definir un orden de construcción sin circularidad: reservar/generar identidad del intent, ensamblar payload final con `authorization_id`, `dispatch_intent_ref`, Snapshot inmutable y contexto, calcular un digest de despacho canónico, persistirlo en intent y link, y persistir la misma solicitud. Mantener el digest del Snapshot separado y verificar que coincide con `authorization.request_digest` y el Snapshot embebido.

**Pruebas requeridas antes de cerrar:** (1) preaprobación con Snapshot real persistido; (2) resolver exitoso sobre la `OperationRequest` creada por `dispatch()`; (3) alteración individual de Snapshot ID/digest, autorización, intent ID, principal, plan, task, action, payload e idempotency key debe fallar; (4) retry exacto idempotente sin nueva autorización; (5) payload cambiado con la misma idempotency key debe fallar; (6) prueba de que el digest de Snapshot nunca se copia como digest de despacho. La suite actual no demuestra estos casos.

**Identidad del executor:** permanece como límite independiente. `principal_id` prueba el principal SCC que autorizó; `worker_id` prueba el worker SCC que presentó/reconcilió; ninguno autentica al worker/agent CAYU que ejecutó. No elevar estado de evidencia a executor-authenticated hasta existir contrato CAYU confiable y prueba de extremo a extremo.


### Separación de digest aprobado y digest de despacho — implementación inicial 2026-12-25

Se implementó una separación aditiva en el código de governance:
- `ExecutionAuthorization.request_digest` conserva el digest del contenido aprobado.
- `DispatchIntent.request_digest` representa el digest de la solicitud de despacho.
- `DispatchIntent.approved_snapshot_digest` conserva por separado el digest aprobado.
- La migración de esquema incrementa `SCHEMA_VERSION` a 4 y agrega `approved_snapshot_digest` con default vacío para registros históricos; no reescribe evidencia previa.
- `GovernedDispatchCoordinator` incorpora `authorization_id` y `plan_id` al payload canónico, calcula el digest de despacho por separado y agrega `dispatch_intent_ref` después de crear el intent.
- `PersistedSnapshotResolver` excluye únicamente `dispatch_intent_ref` del recálculo del digest para evitar circularidad y compara el Snapshot persistido con `approved_snapshot_digest`.
- Los reintentos de `create_intent` ahora comparan digest de despacho, digest aprobado e ID de autorización.

**Validación:** se añadió una aserción para diferenciar los dos digests en el test de preaprobación. Estos cambios aún no han sido ejecutados por pytest ni por compileall en esta etapa. No declarar PASS hasta correr al menos `tests/test_scc_governed_dispatch.py`, `tests/test_scc_opportunity_reconciliation.py` y luego la suite completa `packages/scc_governance`. La integración real con CAYU 0.28.0 y la identidad autenticada del executor siguen sin demostrarse.

### Validación local Dispatch → Snapshot Resolver — 2026-12-25

Se ejecutó la validación focalizada en el worktree aislado `/tmp/SCC-CAYU-PR51-validation`, con Python 3.14.4, sobre el commit `b6b74d026001048c1ca5d0bb27191c1bfb8df2f6`.

Comandos:

```bash
python3.14 -m compileall -q src tests
uv run --no-project --python 3.14.4 --with pytest --with pypdf \
  python -m pytest -q \
  tests/test_scc_governed_dispatch.py \
  tests/test_scc_opportunity_reconciliation.py
```

Resultado informado por el entorno local: **24 passed in 0.41s**, sin fallos; compilación correcta.

La prueba `test_real_governed_dispatch_resolves_exact_persisted_snapshot` crea un Snapshot persistido, registra una autorización preaprobada ligada al digest exacto, ejecuta `GovernedDispatchCoordinator.dispatch()`, recupera el intent mediante `get_intent_for_operation()` y resuelve el Snapshot mediante `PersistedSnapshotResolver`. Verifica igualdad exacta del Snapshot, digest aprobado y una única llamada de submit al runtime simulado. No construye manualmente el vínculo durable de dispatch.

Esta evidencia valida el flujo integrado SCC Coordinator → OperationRequest persistida → DispatchIntent → PersistedSnapshotResolver bajo runtime simulado. **No es E2E contra CAYU 0.28.0**, no verifica identidad autenticada del executor CAYU y no habilita ejecución productiva. Las pruebas de otros módulos/paquetes del PR no quedan cubiertas por este resultado focalizado. PR #51 continúa Draft y abierto, sin merge ni CI/Actions.


### Validación completa de SCC Governance y contrato bootstrap CAYU 0.28.0 — 2026-12-25

La prueba de bootstrap heredada que dependía de importar CAYU 0.27.0 y quedaba omitida por `skipif` fue sustituida por una prueba del contrato vigente del adaptador CAYU 0.28.0. La prueba construye `build_cayu_scc_integration()` con configuración de entorno, comprueba el runtime `cayu`, verifica que el transporte está configurado y confirma que el dispatch permanece deshabilitado bajo `DenyByDefaultExecutionPolicy`. La construcción no inicia workers ni realiza llamadas de red. No se reintrodujo código ni dependencia operativa de CAYU 0.27.0.

La primera ejecución reveló una aserción de prueba inválida: intentaba leer `integration.runtime.transport`, atributo que no forma parte de `CayuRuntimeAdapter`. Se corrigió la prueba para inspeccionar el atributo de transporte realmente mantenido por el adaptador (`_transport`); no se modificó el runtime para acomodar la prueba.

**Validación local confirmada por el usuario:** rama `integration/qcid-copilot-lifecycle-20261225`, commit `c5e5c1f4a63f836539f6fae56364fea77aa3c44e`, Python 3.14.4.

Comandos ejecutados desde `packages/scc_governance`:

```bash
python3.14 -m compileall -q src tests

uv run --no-project \\
  --python 3.14.4 \\
  --with pytest \\
  --with pypdf \\
  python -m pytest -q -rs
```

Resultado: **542 passed, 34 subtests passed in 6.50s; 0 failed y 0 skipped**. La compilación terminó correctamente. La sustitución del test elimina el skip legado y el contrato actual de bootstrap queda cubierto por una prueba ejecutada.

Alcance: validación completa del paquete `scc_governance` en ese commit. No es una ejecución E2E contra un despliegue CAYU 0.28.0; no valida conectividad real, workers productivos ni identidad autenticada del executor CAYU. La identidad del principal SCC que autoriza y el worker SCC que despacha/reconcilia no prueban la identidad del executor CAYU. PR #51 permanece abierto y Draft, sin merge, sin activar CI/Actions ni habilitar producción.

### Correlación explícita de autorización persistida — 2026-12-25

Se endureció `SCCOpportunityReconciliationAdapter.reconcile()` para no aceptar una autorización únicamente porque su ID coincide:

- Compara `authorization_id` recuperado con el intent previo y el intent reclamado.
- Compara `project_id`, `plan_id` y `task_id` de la autorización persistida con el `DispatchIntent`.
- Compara `ExecutionAuthorization.request_digest` con `DispatchIntent.approved_snapshot_digest`; no con el digest operativo del dispatch.
- Tras resolver el Snapshot inmutable, compara `ExecutionAuthorization.principal_id` con `snapshot.request.principal_id`.
- Ante cualquier discrepancia lanza `ConflictError` antes de la verificación final de evidencia y antes de liquidar la reserva. La reserva permanece en estado UNKNOWN para tratamiento gobernado.

Se añadieron pruebas negativas parametrizadas para sustitución de autorización, proyecto, plan, tarea, principal y digest aprobado, además de una prueba específica de discrepancia entre principal autorizado y principal del Snapshot.

**Estado de validación:** código y pruebas añadidos en la rama `integration/qcid-copilot-lifecycle-20261225`; la suite aún no se ha ejecutado sobre estos commits. No declarar PASS hasta recibir compileall, pruebas focalizadas y suite completa. La comprobación del principal vincula el principal SCC autorizado al Snapshot; no acredita la identidad autenticada del executor CAYU. PR #51 sigue abierto/Draft, sin merge, CI/Actions ni habilitación productiva.


### Validación de alcance de autorización persistida — 2026-12-25

La validación se ejecutó en el worktree aislado `/tmp/SCC-CAYU-PR51-validation`, sobre el commit `a3d5c0e36d62ddc17b8c30d841c95371c31d012e`, con Python 3.14.4:

- `python3.14 -m compileall -q src tests`: correcto.
- `pytest -q tests/test_scc_opportunity_reconciliation.py tests/test_scc_governed_dispatch.py`: **39 passed** en 0.51 s.
- Suite completa del paquete `packages/scc_governance`: **557 passed, 34 subtests passed** en 6.45 s; cero fallos y cero skips.

La cobertura incluye sustitución de campos de alcance de autorización y discrepancia entre el principal autorizado y el principal del Snapshot inmutable. Esta evidencia valida la suite del paquete en el commit indicado; no equivale a una prueba E2E contra un CAYU 0.28.0 desplegado ni acredita identidad autenticada del ejecutor CAYU.


### Integridad de la referencia OperationRequest — 2026-12-25

El resolver ahora convierte en conflicto fail-closed los casos en que un vínculo durable apunta a una operación inexistente o cuya solicitud persistida no supera su validación estructural/digest. Se añadieron dos pruebas adversariales: sustitución de `dispatch_operation_links.operation_id` por una operación inexistente y modificación del payload de la operación acompañada de un recálculo válido de su propio `payload_digest`, pero sin modificar el digest canónico de despacho. Así se comprueba que validar solo el digest interno de OperationRequest no basta: también debe coincidir el digest del despacho enlazado.

Estas dos pruebas y el ajuste del resolver están escritos en la rama. **Todavía no ejecutados** al registrar esta nota. Ejecutar primero las pruebas focalizadas y después la suite completa antes de declarar validado este incremento.


### Ajuste de expectativa fail-closed en prueba de resolver — 2026-12-25

La primera ejecución de las pruebas focalizadas después del hardening encontró una única discrepancia de expectativa: la prueba histórica `test_persisted_snapshot_resolver_rejects_snapshot_actor_scope_mismatch` esperaba `ValidationError` directamente, pero el resolver ahora encapsula los errores de integridad/ausencia de la OperationRequest enlazada como `ConflictError` fail-closed. El comportamiento del resolver es intencional; se actualizó la prueba para exigir ese contrato público estable. No se modificó la lógica de validación. Cambio de prueba: commit `90eb826f25cb20e2a5d79c11c5405aef7d01847f`. La suite focalizada debe repetirse; el incremento aún no se declara PASS.

### Auditoría de frontera del worker y procedencia de eventos — 2026-12-25

Se inspeccionó el código del HEAD `d77404d24ca283b546d87786acdbeb39d5e20a91` y el artefacto instalado CAYU `0.28.0`, sin modificar el contrato de eventos.

**Hallazgos verificables en el repositorio:**

- `cayu-app/operations/opportunity_worker.py` construye `worker_id` como `{hostname}-{pid}-scc-opportunity`. El valor se pasa a `run_task_worker`, y el handler lo entrega a `OpportunityEvaluationWorkflow` como `task_worker_id`. Esto identifica operativamente el worker que reclama la tarea, pero hostname/PID/sufijo no son una credencial ni una atestación criptográfica.
- `cayu-app/operations/scc_task_worker.py` recibe el `worker_id` que entrega el runtime y lo copia a `RunRequest.task_worker_id`; no obtiene ni valida una identidad de proceso autenticada independiente. El handler extrae eventos de `app.run()` y los serializa para guardarlos en SCC. La presencia de este módulo y sus pruebas no demuestra por sí sola que sea el worker activo de la aplicación.
- En este HEAD, `cayu-app/pyproject.toml` registra `operations.opportunity_worker:run_opportunity_worker` en `[tool.cayu.workers]`. `cayu-app/app.py:build_app()` registra proveedores, entorno, agentes y tipos de tarea, pero no registra `handle_scc_task`. Por tanto, no se debe presentar ese handler SCC como worker activado por la configuración actual.
- El modelo CAYU `Event` inspeccionado en la distribución instalada 0.28.0 contiene tipo, sesión, interacción, ID, timestamp, nombres de agente/entorno/workflow/tool y payload; no expone un campo estructurado de identidad autenticada del workload/emisor.
- Las interfaces de persistencia examinadas reciben eventos y contexto de sesión/orden/epoch. La cadena SHA-256 encadena el contenido del evento y metadatos, pero no autentica al productor que entregó el evento. Un valor falso puede quedar íntegramente encadenado si entra por una frontera que lo admite.

**Conclusión:** hay fencing y control de concurrencia de tareas, y hay integridad de eventos persistidos. No hay evidencia suficiente para afirmar identidad autenticada del proceso CAYU que ejecutó ni del actor que emitió cada evento. `worker_id`, `task_worker_id`, `agent_name`, `environment_name` y el principal SCC no deben promocionarse a esa categoría.

**Decisión fail-closed:** no se añade un campo `executor_id` declarativo al modelo `Event` ni se acepta una identidad enviada dentro del payload como prueba. Antes de cambiar código se requiere definir una frontera de confianza en el proceso worker (por ejemplo, identidad de workload autenticada por el canal/host de ejecución), emitir una atestación vinculada a task ID, session ID, dispatch intent, Snapshot digest, claim generation y lease/fencing token, y verificarla antes de aceptar/proyectar evidencia. La identidad del emisor del evento debe distinguirse de la identidad del ejecutor de la tarea cuando sean actores distintos.

**Validación:** el usuario confirmó sobre el SHA exacto `d77404d24ca283b546d87786acdbeb39d5e20a91` 17 pruebas HTTP/seguridad aprobadas y la suite completa `packages/scc_governance` con **573 passed y 34 subtests passed**, cero fallos. Esta suite no demuestra identidad autenticada ni E2E CAYU. No se ejecutó CI/Actions, no se fusionó el PR ni se habilitó producción.


### Verificación contra el tag fuente CAYU v0.28.0 — 2026-12-25

Se repitió la inspección contra el tag exacto `v0.28.0` del repositorio upstream `cayu-dev/cayu`; esta vez GitHub resolvió el tag y permitió leer el código versionado, por lo que esta evidencia sustituye la limitación anterior que solo permitía inspeccionar `main`.

Archivos y contratos inspeccionados:

- `src/cayu/tasks/worker.py`: `run_task_worker(..., worker_id=...)` invoca el handler como `handler(app, task, worker_id)`, mantiene el lease con heartbeat y documenta el uso de `RunRequest(task_id, task_worker_id, task_lease_expires_at)`. El código de `RunRequest` indica expresamente que los identificadores de worker pueden reutilizarse después de expirar un lease y que no constituyen autoridad por sí solos. La finalización gestionada comprueba worker ID y claim generation contra el Task recibido; esto es fencing/propiedad de tarea, no autenticación criptográfica del proceso.
- `src/cayu/sessions/invocation.py`: separa `InvocationOriginTrust.SERVER_VERIFIED`, `HOST_ASSERTED` y `UNATTRIBUTED`. `InvocationOriginClaim` es una identidad afirmada por la aplicación host de confianza para llamadas SDK directas. No es una credencial del worker. La procedencia de invocación puede conservarse en el árbol de sesiones, pero no identifica automáticamente el proceso que ejecuta una tarea ni el actor productor de cada evento.
- `src/cayu/server/auth.py`: `AuthContext` representa la identidad verificada del caller en el límite HTTP. El propio contrato advierte que `tenant` no aplica aislamiento ni autorización de almacenamiento automáticamente.
- `src/cayu/events.py`: el modelo `Event` versionado contiene tipo, sesión, interacción, ID, timestamp, agente, entorno, workflow, herramienta y payload. No declara un campo estructurado de identidad autenticada del proceso worker o del emisor.

**Conclusión refinada:** CAYU 0.28.0 sí ofrece procedencia de la invocación raíz con niveles explícitos de confianza y fencing de tareas con claim generation. Ninguna de esas dos capacidades equivale a una atestación de identidad del proceso executor. Tampoco el Event actual autentica al emisor. No se debe descartar ni duplicar la procedencia de invocación de CAYU; se debe aprovechar como identidad del caller/origen, manteniéndola separada de la identidad del worker y del emisor.

**Diseño requerido antes de implementar:** la frontera de ejecución debe obtener identidad desde el host/plataforma de ejecución confiable (no desde campos de Task, RunRequest, metadata o payload controlables por el caller); producir una atestación firmada o verificable por canal autenticado que incluya como mínimo task ID, sesión, intent ID, digest del Snapshot aprobado, claim generation y lease/fencing context; y validar vigencia, emisor y correlación antes de proyectar eventos como evidencia atribuible. Si el emisor de un evento es un subagente, herramienta o servicio distinto del worker, registrar esa relación como actor/emisor separado y no atribuirle automáticamente la identidad del worker.

**Estado:** auditoría de código exacto del tag upstream `v0.28.0` completada. No se modificó el modelo CAYU ni se añadió una identidad ficticia. No se ha demostrado todavía que el wheel instalado en el entorno de despliegue sea byte-a-byte el artefacto construido desde ese tag; esa comprobación de procedencia del paquete queda separada de la inspección del código versionado. Sin E2E, CI/Actions, merge ni producción.


### Concordancia del wheel fijado con el artefacto publicado en PyPI — 2026-12-25

Se contrastó el hash SHA-256 del wheel fijado en `cayu-app/uv.lock` con la ficha oficial de PyPI para `cayu==0.28.0`:

- Hash del wheel en el lock del proyecto: `dd86a4c105606fdb05195a3c8a4b24dfc7f3f44f01903c220a976c484ac05e6e`.
- SHA-256 publicado por PyPI para `cayu-0.28.0-py3-none-any.whl`: el mismo valor.
- PyPI muestra atestación de procedencia del wheel mediante Trusted Publishing; el publicador es el repositorio `cayu-dev/cayu` y la procedencia identifica el commit `c170ae4f2f3c44dc1520885873f13407129ac50c`.

Esto confirma que el artefacto declarado por el lock coincide criptográficamente con el wheel publicado por PyPI y respalda la inspección del código fuente versionado. **No demuestra por sí solo que los bytes instalados en una máquina activa sigan intactos**; para eso se debe calcular el hash del wheel/caché usado en la instalación o verificar los archivos instalados frente al wheel extraído en el entorno de ejecución. Fuente consultada: ficha PyPI `cayu 0.28.0`, sección Release files / Provenance.

### Verificación de integridad local de CAYU 0.28.0 — 2026-12-25

El usuario ejecutó la verificación de los archivos de la distribución instalada en:

`/tmp/SCC-CAYU-PR51-hardening/cayu-app/.venv/lib/python3.14/site-packages`

Entorno: Python 3.14.4; distribución `cayu==0.28.0`.

El script leyó `cayu-0.28.0.dist-info/RECORD`, recalculó cada hash registrado y comprobó la existencia de cada archivo:

- Archivos con hash verificados: **2.272**.
- Archivos ausentes: **0**.
- Discrepancias de hash: **0**.
- Archivos sin hash: **1**, identificado como `cayu-0.28.0.dist-info/RECORD` (el propio registro, que no puede contener un hash de sí mismo).

Resultado informado: **PASS**.

Alcance: esto demuestra consistencia de los archivos instalados con el registro local `RECORD`; no es una comparación byte-a-byte con el wheel original ni una prueba de que el registro local no haya sido alterado. El hash del wheel fijado en `uv.lock` coincide por separado con el hash publicado en PyPI y su atestación de procedencia.

### Semántica explícita de worker_id en CAYU v0.28.0

La inspección del archivo upstream `src/cayu/tasks/worker.py` en el tag exacto `v0.28.0` confirma que el propio código documenta `worker_id` como un nombre de slot y no como identidad de ejecución (`worker_id is a slot name, not an execution identity`). Los nombres pueden reutilizarse entre slots/continuaciones; las mutaciones de tarea se protegen con lease, claim generation y fencing, incluyendo vigencia del lease.

Esta semántica confirma que SCC no debe interpretar `worker_id` ni `task_worker_id` como identidad autenticada del proceso. CAYU ya proporciona el control de propiedad/fencing de la tarea; SCC no debe duplicarlo. La autenticación de workload requiere una fuente de identidad confiable fuera de los campos declarados por la propia tarea o worker.

La frontera futura debe mantener separadas:
- principal SCC que autorizó;
- worker SCC que despacha/reconcilia;
- workload CAYU que reclama/ejecuta;
- actor/emisor que produce cada evento.

No se añade `executor_id` al evento ni se acepta metadata/payload declarativo como atestación. Antes de aceptar evidencia atribuida al executor, la atestación debe proceder del host/plataforma confiable y quedar ligada a task ID, session ID, dispatch intent, Snapshot digest, claim generation y contexto de lease/fencing. La identidad del emisor de un evento puede ser distinta y debe conservarse como tal.

**Estado:** inspección fuente CAYU 0.28.0 y verificación local de consistencia de instalación documentadas. No se ha implementado todavía una atestación de workload ni se ha probado un despliegue real. No se declara E2E ni habilitación productiva.

### Contrato de atestación de workload — diseño previo a implementación

La identidad autenticada del executor no se obtiene de `worker_id`, hostname, PID, `task_worker_id`, etiquetas, metadata de Task/RunRequest ni payload de evento. Esos valores pueden formar parte de la correlación, pero no son raíces de confianza.

El contrato mínimo de atestación que deberá verificarse en SCC es:

1. **Issuer confiable:** identidad emitida por el supervisor/plataforma o por un canal autenticado cuya credencial no sea elegida por la tarea.
2. **Workload subject:** identidad estable del servicio/proceso autorizado para ejecutar el worker CAYU.
3. **Execution binding:** task ID CAYU, session ID, SCC task ID, dispatch intent ID y digest del Snapshot aprobado.
4. **Claim binding:** claim generation y contexto de lease/fencing obtenidos del TaskStore CAYU al reclamar la tarea.
5. **Freshness/replay protection:** emisión, expiración, nonce o identificador único y rechazo de atestaciones repetidas fuera de la misma ejecución autorizada.
6. **Integrity:** firma verificable o canal autenticado con protección de integridad; nunca confiar en un objeto JSON que el worker envíe sin autenticación.
7. **Event attribution:** el emisor del evento se registra por separado. Un evento producido por un agente, herramienta o servicio no hereda automáticamente la identidad del proceso worker.
8. **Fail-closed:** falta de identidad, firma inválida, lease vencido, claim generation diferente, Snapshot/intent sustituido o replay deja la evidencia en estado no verificable/UNKNOWN y bloquea la liquidación.

La implementación concreta depende de la topología de ejecución y no se debe seleccionar por intuición:

- **Proceso local bajo systemd:** evaluar identidad de servicio y credenciales entregadas por systemd, con un verificador local protegido; si se usa socket Unix, comprobar credenciales del peer en el servidor y limitar permisos del socket. Un secreto estático compartido dentro de variables de entorno no basta por sí solo para distinguir procesos que pueden leerlo.
- **Contenedor/plataforma:** usar identidad de workload y credenciales de corta duración emitidas por el runtime/plataforma, preferentemente mTLS o un mecanismo equivalente verificable por SCC. No confiar en variables de entorno o labels autodeclarados por el contenedor como prueba.

No se introduce aún una implementación específica, porque la elección incorrecta de la raíz de confianza produciría una atestación circular: el mismo worker que afirma su identidad sería también quien controla la credencial usada para probarla.

**Criterio de entrada a implementación:** documentar el supervisor/plataforma real, el límite de privilegios del worker, quién puede leer/emitir credenciales y cómo SCC verifica su origen. Después implementar un único proveedor de identidad para ese despliegue, con pruebas de falsificación, expiración, replay, sustitución de claim y correlación Snapshot/intent. No crear un segundo sistema de leases ni un bus paralelo de eventos.


### Auditoría de topología de ejecución del worker CAYU — 2026-12-25

Se inspeccionó la configuración efectiva del proyecto en el HEAD de esta rama, sin inferir una topología de despliegue que el repositorio no declara.

**Evidencia inspeccionada:**

- `cayu-app/pyproject.toml` registra un único entry point de worker para oportunidad: `operations.opportunity_worker:run_opportunity_worker`.
- El mismo archivo declara `[tool.cayu.worker_processes]` con `opportunity = 1`. Esto limita el número de procesos configurados por el mecanismo de CAYU; no autentica el proceso, no prueba que esté activo y no acredita que el despliegue use esa configuración.
- `cayu-app/app.py` construye el grafo de `CayuApp`, registra proveedor, entorno, agentes y tipo de tarea. No crea una raíz de confianza del sistema operativo ni configura un emisor de atestaciones de workload.
- `cayu-app/operations/opportunity_worker.py` construye el identificador operativo con hostname, PID y sufijo. El valor se entrega al worker nativo CAYU; por el contrato upstream v0.28.0, sigue siendo un slot name, no una identidad autenticada.
- `cayu-app/README.md` documenta el modo local de desarrollo y un ejemplo de servicio `cayu serve` con autenticación HTTP Basic para el Developer dashboard. También menciona despliegue en Cayu Cloud. Esa documentación no especifica cómo se inicia/supervisa el worker SCC-CAYU en el entorno real ni acredita una identidad de workload verificable por SCC.

**Resultado de la inspección de configuración:**

No se encontró evidencia en los archivos inspeccionados de una unidad systemd, manifiesto Docker/Compose, definición Kubernetes, configuración de supervisor ni un emisor/verificador de credenciales de workload para el worker de oportunidad. Esta conclusión se limita a los archivos y rutas inspeccionados; no afirma que no exista infraestructura externa al repositorio.

**Decisión técnica:**

1. No implementar todavía un proveedor systemd, Docker, Kubernetes ni Cayu Cloud: elegir uno sin conocer el runtime real inventaría la raíz de confianza.
2. Mantener `worker_id` como identificador operativo y los leases/claim generation de CAYU como fencing nativo.
3. Mantener la evidencia de executor como **UNVERIFIED** mientras no exista una atestación validada desde una frontera externa al payload de la tarea.
4. No permitir que un campo declarativo, hostname/PID, variable de entorno o etiqueta del contenedor convierta esa evidencia en autenticada.
5. Antes de habilitar aceptación basada en identidad de executor, el despliegue debe aportar un issuer verificable, un canal de validación y un vínculo fresco con task/session/intent/Snapshot/claim generation/lease. La identidad del productor de cada evento continúa siendo una dimensión separada.

**Próxima prueba de aceptación de despliegue:** identificar en el host/plataforma real el comando/servicio que inicia `cayu worker`, su supervisor, usuario/UID efectivo, namespaces o aislamiento, acceso a credenciales y mecanismo de rotación. A partir de esa evidencia se seleccionará una sola raíz de confianza y se implementarán pruebas negativas de falsificación, expiración, replay y sustitución de claim.

**Estado:** auditoría estática de configuración completada. No se modificó el runtime ni se añadió una atestación ficticia. No se ejecutó una prueba de despliegue, no se verificó un worker activo y no se declara E2E ni habilitación productiva.
