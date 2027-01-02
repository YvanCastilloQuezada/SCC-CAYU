# D3 — SCC lifecycle context to OPC preparation binding

Date: 2026-12-23

## Branch dependency finding

PR #20 and PR #22 are divergent, not a linear stack:
- PR #20 head: `3f5bf1f962a90992609caa1a59d579217f884cd6`, based on `integration/scc-cayu-workload-identity-20261220`.
- PR #22 head: `3116efe10ff57af1f14950d8a637ddfa437d1a25`, based on `architecture/scc-governance-consolidation-20261219`.
- Git compare: `diverged`; 66 commits unique to PR #20 and 111 unique to PR #22.

A wholesale merge/cherry-pick would import unrelated worker, transport, governance and application changes. D3 is therefore developed on a branch based on PR #22, porting only the OPC governed-preparation seam required for this integration.

## Implemented D3-A boundary

1. Ported the existing `GovernedAgentPreparation` module from PR #20. It composes the existing `AgentNeedAnalyzer` and `AgentDirector`; no parallel selector or prompt director was introduced.
2. Extended OPC `ProjectContext` with optional validated lifecycle evidence and the authoritative SCC context digest.
3. Prompt compilation includes the complete SCC context payload as explicitly untrusted source data, including project memory provenance and principal-scoped Copilot history. The authoritative D2 digest is included in the prompt manifest layers; the OPC assignment context digest covers the lifecycle-enriched context.
4. Added `lifecycle_preparation.py` to:
   - recompute and verify the canonical D2 context digest;
   - validate project, objective, PUBLISHED plan revision, task membership, principal, request and stage references;
   - reject mismatched OPC project/request identity;
   - pass one lifecycle-enriched `ProjectContext` to both AgentDirector selection and prompt compilation;
   - verify assignment context digests and prompt-manifest linkage to the SCC context digest;
   - return an immutable, digest-protected preparation evidence envelope with plan/task/revision, agent selection, manifest digests, model/policy/tool references and prompt-test outcomes.
5. The result remains `PREPARED_PENDING_SCC_APPROVAL`. This adapter does not authorize, consume permits, enqueue, start workers, advance lifecycle state or dispatch CAYU work.
6. Added focused tests for selector/prompt digest continuity, context tampering, cross-project rejection and the no-authorization/no-dispatch boundary.
7. Updated CI branch filters to include `feat/**`, so stacked feature PRs targeting a feature branch are actually tested.

## Deliberate limitation

The evidence envelope is currently immutable and digest-protected in memory. It is not yet persisted in the canonical SCC lifecycle dossier/evidence store. No parallel database is introduced. The next phase must inspect the existing canonical dossier write/read-back contract and add only a narrow persistence adapter. Until that passes read-back and tamper tests, D3 is not complete end-to-end.

## Commit ledger

- `ffeaddbfd9a769a115a5b688f8ca372fbbca01f7` — port existing governed preparation seam.
- `96524f18378e9a1579a5c94df7e400a5bc70b931` — include lifecycle context evidence/digest in prompt compilation.
- `9fc03bc31b1a1a459b04655dd5fa7874b241e360` — immutable evidence collections.
- `550b03aeecd39e3508e602cdbaf355cd048f5083` — export lifecycle preparation adapter.
- `ea276d2396963c1e46009a4a938e3ce6592bb088` — digest-bound lifecycle preparation adapter.
- `54f01e6a3daffe64206713bfb016c525c8645a72` — focused lifecycle preparation tests.
- `99549c93c68fc5710df6d23b7fc63e0bba43196e` — CI support for stacked feature branches.

CI run, final head SHA, and test count must be appended after GitHub reports the completed workflow. No PR merge or productive execution enablement is authorized by this change.


## D3-B — canonical persistence added

The in-memory envelope is now persisted through the existing SCC `SQLiteStore.audit_events` stream; no new database was introduced.

- `LifecyclePreparationEvidence` exposes `to_dict()` and a deterministic `preparation_id` derived from the complete evidence payload, including selected agents, manifest digests and policy/model/tool references.
- `SQLiteStore.record_lifecycle_preparation()` validates the evidence digest, typed plan revision, all manifest/assignment digest collections, prompt-test results, exact preparation stage and pending-approval state. It writes one append-only `lifecycle.preparation.recorded` event under a transaction.
- Exact replay returns the original event. A different payload cannot be rebound to the same preparation ID.
- `SQLiteStore.get_lifecycle_preparation()` reads back the event and independently checks the evidence digest and aggregate identity.
- The preparation adapter rejects lifecycle payloads larger than 64 KiB rather than silently truncating project memory or Copilot history. The caller must assemble a new, intentionally bounded context and digest.

### Final automated qualification for the implementation

Workflow run `51265772579`, PR event, head `0e0a5c6d295174353de7d552af94e9e913a636f0`, conclusion **SUCCESS**:

- `opc_agents`: **255 passed, 1 skipped** (includes digest continuity, tampering, cross-project, preparation-stage and oversized-context tests).
- `scc_governance`: **444 passed, 1 skipped, 31 subtests passed** (includes persistence, exact read-back, idempotent replay, identity rebinding rejection, stage/authority restrictions and tamper detection).
- `cayu-app`: **45 passed, 1 warning**.
- CAYU `check --fail-on warning --json`: passed.
- CAYU 0.28.0 OPC ArtifactStore adapter: **4 passed**.

The CAYU warning is a Starlette TestClient/httpx deprecation warning; it did not fail the run. GitHub Actions also emitted Node.js 20 deprecation notices for its setup actions.

### Current qualification boundary

D3-A + D3-B are automated-test green on the recorded branch head. This proves the context-to-preparation contract and canonical SCC evidence persistence in tests. It does not prove the production API invokes this adapter, a deployed SCC database read-back on the target host, or full lifecycle-to-CAYU dispatch/receipt E2E. Keep execution disabled until those separate gates pass.


## D3-C — authenticated SCC API orchestration boundary

Commit `88fb2f18dceb811a98b4def48dd190e4664cb0be` adds `POST /v1/lifecycle/preparations` to the existing SCC WSGI API.

### Request and authority boundary

- Requires a trusted `principal_resolver` and an `AuthenticatedPrincipal` carrying `lifecycle:prepare`.
- Request body accepts only request/stage/project/objective/plan/task identifiers and bounded optional Copilot/memory selectors. It does not accept principal identity, agent selection, policy, tools, authorization or dispatch instructions.
- Constructs `LifecycleContextAssembler` from the existing SCC SQLite database, Project Director store, ProjectMemoryStore and CopilotMemoryStore.
- Assembles the context with the authenticated principal and the exact requested project/objective/published plan/task.
- Invokes the server-configured `lifecycle_preparation_adapter` with that assembled context.
- Validates the returned evidence against the authenticated principal, request, exact project/objective/plan/revision/task, context digest, `PREPARACION_ENCARGO`, and mandatory pending SCC approval.
- Persists via `SQLiteStore.record_lifecycle_preparation()`, then performs a canonical read-back and compares it with the adapter result.
- Returns only preparation/event references and digests, readiness and idempotency result. It does not authorize, enqueue, call CAYU, or advance the lifecycle.
- If the trusted adapter is not configured, the route returns `503 runtime_unavailable`. There is no fallback to user-supplied classifications or an untrusted model.

### Tests added

`packages/scc_governance/tests/test_lifecycle_preparation_api.py` covers:
- authenticated API request, real SCC context assembly, persistence and read-back;
- absent principal rejected before adapter invocation;
- adapter evidence cannot substitute a forged principal;
- invalid lifecycle stage rejected before adapter invocation;
- missing server adapter fails closed.

### Important integration limit

The API now invokes a **server-injected adapter port**. This preserves package boundaries because SCC Governance and OPC Agents are independently installable packages with no declared package dependency. The deployment composition root must inject a trusted adapter that builds the typed OPC `AgentIntake`, `ProjectContext`, overlays and model/policy/tools references from authoritative sources, then calls `prepare_lifecycle_work()`. The test fake validates the API boundary; it is not proof that production classification/configuration is wired. D3-C is therefore not fully accepted until the real composition root injects the OPC adapter and an integration test proves the real selector and prompt compiler execute through this endpoint.

CI run `51266494609` was triggered by implementation/test commits and must be recorded after completion. Do not treat a queued or in-progress run as qualification.


### D3-C first CI feedback and correction

The first API-boundary run `51266494609` found one failing test (448 passed, 1 skipped, 31 subtests passed). The test exposed a real boundary omission: the assembler correctly accepts all nine lifecycle stages, while the API endpoint is specifically a preparation endpoint. The endpoint initially delegated the stage restriction to the downstream OPC adapter, meaning an invalid stage could reach the injected adapter.

Corrected by rejecting any API request whose `stage_id` is not exactly `PREPARACION_ENCARGO` **before context assembly and before adapter invocation**. The test now asserts that exact API-level guard. The failure was not waived; a new CI run for the correction is required.


### D3-C hardening — request idempotency and context immutability

- `SQLiteStore.find_lifecycle_preparation_request()` now resolves a preparation by the authenticated `(principal_id, request_id)` pair and verifies the canonical evidence on read-back.
- The API checks this key before invoking OPC. An exact replay returns the original preparation/event reference and does not rerun Agent Selector or Prompt Director. Reusing the same request ID with a changed project/plan/task/revision/context returns a conflict; a materially new request must carry a new request ID.
- After the trusted adapter returns, the API recomputes the D2 context digest. This detects mutation of nested mappings inside the frozen context DTO across the extension boundary.
- Added tests for exact request replay without adapter reinvocation and for adapter mutation of nested context data.

### CI feedback retained

Run `51266636671` validated the API-stage guard correction: OPC 257 passed; SCC governance 449 passed, 1 skipped, 31 subtests passed. The CAYU app job was still in progress when this record was authored. This run predates the context-mutation and request-idempotency hardening, so it does not qualify those later commits.

Run `51266714392` and the workflow for the current head must complete before D3-C hardening is marked green.


- The API normalizes dataclass tuple collections to their canonical JSON-array representation before persistence/read-back comparison. The endpoint tests now use tuple-backed evidence, matching the actual frozen OPC evidence dataclass rather than only list-based test doubles.


### D3-C — composition-root adapter wiring

The existing SCC Copilot HTTP composition factory was identified as the canonical WSGI app composition root: `create_copilot_http_app()` and `create_copilot_http_app_from_env()` in `copilot_http.py`. Both now accept and forward the optional trusted lifecycle adapter into `create_app()`. No OPC dependency was added to the SCC Governance package.

In OPC, `build_lifecycle_preparation_adapter()` and typed `LifecyclePreparationInputs` now provide the matching server-side adapter factory. The configured input provider must supply existing typed `AgentIntake`, `ProjectContext`, project overlays, model profile, policy and tool references from authoritative server-side sources. It cannot accept those classifications or policy references from the HTTP request. The factory delegates to the existing `prepare_lifecycle_work()`; it does not create another selector or prompt director.

This closes the software composition seam while preserving independent package installation. **It does not mean a real domain input provider has been configured in a deployment.** The repository has no authoritative source yet identified for all OPC domain classification fields and overlays. Until one is explicitly wired by the deployment composition root, the API must remain unavailable for productive preparation.

### Final safeguards in this iteration

- API-level stage check happens before context assembly and adapter invocation.
- Authenticated `(principal_id, request_id)` is the idempotency key. Exact retries return the original persisted evidence without re-running OPC; reuse with a changed plan/context conflicts and requires a new request ID.
- Context digest is recomputed after the adapter returns to detect nested mutation.
- Dataclass tuple evidence is normalized to canonical JSON arrays before store/read-back comparison.
- No new queue, database, authorization record, CAYU task, or worker side effect is created.


The SCC API composition now initializes the project-memory and Copilot-memory stores once at application startup, reusing the existing Copilot session memory when it is bound to the canonical SCC database. It rejects in-memory SQLite for this multi-store boundary and rejects a Copilot memory store pointing at another database. This avoids opening/initializing two new stores on every preparation request and prevents accidental cross-database context assembly.


### CI feedback — OPC adapter factory import

Workflow `51267180215` caught a syntax error in the newly added OPC adapter-factory test import (a literal escaped newline was committed). The production adapter module and SCC suite passed collection; OPC test collection stopped at that import. Corrected the import to a normal source newline in commit `b68149f700582adc4f44230dc8ba66f1389e194c`. A fresh full workflow is required; the failed run is retained as evidence, not ignored.


The first import correction retained the literal escape sequence because the file contained a backslash-n rather than a newline. This was detected by rereading the committed source; commit `91d9a5aba77b2fc71fac925da1ce7d0941475afe` replaces the literal sequence with a real multiline import. Require a clean collection run before accepting the adapter factory.


### CI feedback — adapter protocol test

Workflow `51267406847` collected the corrected OPC tests and reported 258 passed, 1 skipped, but one new adapter-factory test failed because its lightweight context fixture exposes the protocol through `to_dict()`, not a direct `context_digest` attribute. The production assembler exposes both, but the adapter contract intentionally requires only `to_dict()`. Corrected the test to use that protocol in commit `a9ed96f0832eaa00d714af68e552349837bb94a3`. New full CI is required.


### D3-C qualification — full workflow green

Implementation head `a9ed96f0832eaa00d714af68e552349837bb94a3` passed workflow `51267494769` with all three jobs successful:

- OPC Agents: **259 passed, 1 skipped**. Includes the trusted adapter factory composition tests.
- SCC Governance: **451 passed, 1 skipped, 31 subtests passed**. Includes API authentication, real SCC context assembly, evidence scope checks, mutation detection, idempotent replay and canonical read-back.
- CAYU app: **45 passed, 1 warning**.
- CAYU 0.28.0 OPC ArtifactStore adapter: **4 passed**.
- CAYU check: passed.

The sole CAYU warning remains the existing Starlette TestClient/httpx deprecation warning. The final PR head after this run is a documentation-only commit; no implementation code changed after the qualified head.

### Acceptance boundary — what is and is not proven

**Proven in automated tests:** the authenticated SCC endpoint assembles canonical SCC context; checks exact scope and preparation stage; invokes a configured server-side adapter; rejects adapter mutation and forged scope; persists immutable evidence; exact retries do not invoke OPC twice; and evidence is read back and verified. The OPC adapter factory invokes the existing AgentNeedAnalyzer, AgentDirector and Prompt Director seam using typed server-provided inputs.

**Not yet proven/configured:** no production deployment currently supplies the real domain input provider for `LifecyclePreparationInputs`. That provider must obtain OPC domain classification, overlay, model-profile, policy and tools references from authoritative project/configuration sources. The repository does not establish all of those fields in the current SCC project records; do not synthesize them from memory or ask the model to invent them. Also not yet proven is a deployed-host endpoint call against the target SCC database.

Accordingly, D3-C code is test-qualified, but productive lifecycle preparation remains disabled until the actual provider is configured and a controlled-host integration test is recorded. Dispatch/receipt E2E remains a later independent gate.


## D3-C commit ledger

| Commit | Change |
|---|---|
| `88fb2f18dceb811a98b4def48dd190e4664cb0be` | Authenticated lifecycle preparation API route |
| `a1a7e62260852643dfa0237d06fe90f5a26d2d5b` | Enforce preparation stage at API boundary |
| `9478e2fbcae0a535720331b6abd7f0f30286bd50` | Revalidate context digest after adapter callback |
| `68abb1e7f1ec5c9c6a89091344dea2aa50953b89` | Principal-scoped request idempotency lookup |
| `bfb2c45b52292baeb3276fca2f657cc1842593db` | API exact replay and changed-context conflict |
| `fbfb16a80ff48d8bc7409ccab23df8e6f1f0ec9a` | Normalize tuple-backed evidence to canonical JSON |
| `5add3f6cdecdc2ed2d06311d1f5292488b4004bd` | Initial composition-factory adapter plumbing |
| `844d795dc529b0484b3bada287e9bb6785593034` | Correct adapter forwarding at HTTP composition boundary |
| `96eb5334dd4922da3fd008b6bdf0054cefbc3414` | Trusted OPC adapter factory and typed inputs |
| `02c45ab61f7d690c4a25f572a45b8b25cd7d36d8` | Export trusted OPC adapter factory |
| `5b5706decf5b7b44dd09db02d49916980e3ca6f6` | Reuse canonical memory stores at app startup |
| `4add5bd6e96e9265d07dd5ef6f6a5b19afe52fc0` | Validate composition ports before store initialization |
| `867555e09e8f1a85e850f09b520944ea4da4f7a9` | Adapter-factory composition tests |
| `91d9a5aba77b2fc71fac925da1ce7d0941475afe` | Correct OPC test import syntax |
| `a9ed96f0832eaa00d714af68e552349837bb94a3` | Correct adapter test to use the documented context protocol; CI-qualified implementation head |
| `075d2d73d023bd2dcc8b363023f0dcaf12129c36` | Final D3-C qualification documentation |

PR #23 remains a draft and is not merged.


Additional API boundary tests now verify that a valid authenticated principal without `lifecycle:prepare` is denied before adapter invocation, and that reusing a request ID after project memory changes returns `409 Conflict` without invoking OPC a second time. These tests strengthen the least-privilege and stale-context guarantees.


### D3-C final regression qualification — permission and stale-context tests included

Workflow `51267860357`, head `2e4f502836676567921c020fdd6fc0df5d48b8c4`, all jobs **SUCCESS**:

- OPC Agents: **259 passed, 1 skipped**.
- SCC Governance: **453 passed, 1 skipped, 31 subtests passed**.
- CAYU app: **45 passed, 1 warning**.
- CAYU 0.28.0 ArtifactStore adapter: **4 passed**.
- CAYU check: passed.

This run includes the added tests that deny an authenticated principal lacking `lifecycle:prepare` and reject reuse of a request ID after project memory changes, without invoking OPC again. The one CAYU warning remains the existing Starlette TestClient/httpx deprecation warning.

Additional commit ledger:
- `9cfcbd77f86e00c9b3fb813d38326c8d5a4e5da5` — least-privilege and changed-context idempotency tests.
- `2e4f502836676567921c020fdd6fc0df5d48b8c4` — documentation update accompanying the qualified regression run.


## D3-D — authoritative project profile discovery

The follow-on source audit confirmed the missing authority data is not available in the current canonical records:

- SCC `Project` persists only ID, name, description, status and creation time.
- Project Director persists objective title/description, published plan revisions and task membership, not OPC classification.
- OPC `ProjectContext` requires domain, software kind, product typology, industry, jurisdiction, phase and objectives.
- OPC `AgentIntake` requires problem/outcome, request origin, knowledge/integration/data domains, constraints, exclusions and measurable success metrics.
- `GovernedAgentPreparation` requires an explicit `ContextOverlay` for every selected agent and model/policy/tools references.
- OPC catalog keyword matches are candidate discovery only. They are not an SCC-approved project classification or source of legal jurisdiction.

No current SCC project-profile approval path was identified in the inspected API/service contracts. The existing `lifecycle:prepare` permission cannot be repurposed as permission to approve project classification or policy bundles.

A design contract has therefore been added at `docs/D3-D-AUTHORITATIVE-PROJECT-PROFILE-CONTRACT.md`. It specifies an immutable, versioned, provenance-bound SCC project profile and a separately governed preparation bundle. It reuses the existing SCC database and authority boundary; it does not introduce a second DB, runtime, selector, prompt director or approval system.

**D3-D remains a design gate, not an implemented provider.** The next code change must reuse or extend the canonical SCC decision/approval mechanism after its exact contract and permissions are verified. No provider is configured and no productive preparation is enabled.



## D3-E — route identity source discovery and phase-resolution boundary

The source audit for transversal lifecycle-event production found an existing authoritative route-selection record that must be reused:

- `packages/opc_agents/src/opc_agents/project_intake.py` defines the selected `lifecycle_route` (A/B/C), the route's ordered `lifecycle_phases`, and the intake's project/request identity.
- `packages/opc_agents/src/opc_agents/project_intake_store.py` persists that record in the append-only `scc_project_intakes` table, uniquely scoped by `(project_id, request_id)`. Its `get_by_scope` read verifies the stored content digest through `get`.
- The store is file-backed and can share the SCC SQLite database, but the SCC deployment composition root does not currently construct or inject this OPC store into `LifecycleContextAssembler`.
- `LifecycleContextAssembler` currently resolves project, objective, published plan, task, project memory and Copilot history. Its typed result has no project route, route phase, or enterprise-stage field.
- `create_deployment_app` currently injects only the existing lifecycle preparation adapter; it does not inject a trusted route resolver or transversal event coordinator.

This closes the question of where the selected route is persisted. It does **not** establish the current accepted route phase. The intake's `lifecycle_phases` is a catalog, not progression evidence. The historical `lifecycle_transitions` ledger retains its own route-contract semantics and must not be reinterpreted as the canonical 12-phase Route A progression or as a universal current-phase pointer.

For the preparation endpoint, the requested general lifecycle stage is constrained to `PREPARACION_ENCARGO`, corresponding to enterprise stage 8. The normative mapping associates stage-8 baseline preparation with Route A A10, Route B B4, and Route C C10. This mapping may be used only after the project/request's persisted intake route has been read and digest-verified; it must not be used to claim that a route phase was accepted or advanced.

### Required integration sequence

1. Inject a trusted resolver at the SCC deployment composition boundary. It must read `SQLiteProjectIntakeStore.get_by_scope(project_id, request_id)` from the same canonical database and reject missing, undecided, ambiguous, or mismatched scope.
2. Resolve the stage-8 preparation phase from the verified selected route using the normative mapping: A → `ESPECIFICACION_LINEA_BASE` (A10), B → `ARQUITECTURA_PLAN_OBJETIVO` (B4), C → `DESIGN_PACKAGE_BASELINE_INTEGRADA` (C10). Preserve the exact route phase identifiers defined by the route contracts; do not substitute enterprise-stage numbers or general lifecycle IDs.
3. Add the resolved route identity to the trusted assembled context and its digest. Do not accept caller-supplied route or phase values.
4. Only after lifecycle-preparation evidence is durably recorded and read back, enqueue a transversal event using a stable idempotency key derived from the persisted preparation identity. Exact replay must not enqueue another event.
5. Keep enqueue separate from dispatch. The HTTP request must never execute transversal handlers; the independently supervised worker consumes the existing event store.
6. Keep authorization, dispatch, CAYU execution, receipt and acceptance outside this preparation event. Preparation is not authorization and must not create a second authorization.

**Implementation update (2026-12-28):** the SCC lifecycle context now includes a read-only resolver for the existing `scc_project_intakes` record. It reads from the same canonical SQLite database, requires exactly one project/request match, verifies the canonical content digest, checks the persisted route columns against the digest-bound JSON, requires `ROUTE_SELECTED`, and confirms the mapped stage-8 phase exists in the stored route catalog. The deployment composition root injects this resolver when lifecycle preparation is configured. The resolved `route_id`, `route_phase_id` and enterprise stage 8 are included in the assembled context and therefore in its context digest. Unit tests cover successful resolution, tampered digest rejection and digest sensitivity to route context.

**Still pending:** durable transversal event production after preparation read-back, idempotent enqueue/replay behavior, composition of real OPC/Copilot handlers in a separate worker process, and a controlled-host integration test. This code does not claim that the route phase has been accepted or advanced. Preparation remains pending SCC approval; no authorization, dispatch or productive execution is created. No new route-phase ledger or second database is introduced.


### D3-E implementation update — durable transversal preparation event

The preparation API now accepts an injected transversal coordinator only when the trusted route resolver is also configured. Deployment composition creates the event store against the same canonical SCC SQLite file and injects the coordinator without registering handlers or starting a worker.

After lifecycle-preparation evidence is persisted and read back exactly, SCC enqueues `LIFECYCLE_PREPARATION_READY`. The event contains the digest-bound route/phase, enterprise stage 8, general lifecycle ID `PREPARACION_ENCARGO`, authenticated principal, request correlation, context digest and preparation evidence reference. It carries no Snapshot digest and no authorization ID.

The event identity is deterministic from `preparation_id`. Exact preparation replay revalidates the existing context/evidence and repeats the same enqueue operation; the event store's unique idempotency key prevents duplicate event creation. This also allows a retry to repair the gap if preparation persistence succeeded but the first enqueue failed. Three deliveries remain PENDING for `PROJECT_DIRECTOR`, `MEMORY_MANAGER` and `QCID`; the API does not dispatch them. `AGENT_SELECTOR` and `PROMPT_DIRECTOR` are already represented by the OPC preparation evidence, while `COPILOT` is interactive and is not invoked by a background preparation event.

**Remaining gates:** register real handler adapters in a separate worker composition root, provide a supervised worker entrypoint with explicit recovery policy, and prove the cross-process lifecycle on a controlled host. The current deployment composition deliberately does not start the worker or register empty/simulated successful handlers. CI qualification for the latest implementation head is pending.


**Recipient routing update (2026-12-28):** `recipient_roles` is now part of the persisted event envelope and semantic idempotency digest. `LIFECYCLE_PREPARATION_READY` fans out only to Project Director, Memory Manager and QCID. Event types without a routing rule retain the legacy six-role fan-out for compatibility. Exact replay of an older envelope without `recipient_roles` is accepted without rewriting its historical delivery rows; a changed event still conflicts. This compatibility path does not migrate historical six-delivery records retroactively.


## Contratos relacionados — 2026-12-28

El contrato de sobre transversal, seis agentes, cuatro event types registrados, destinatarios, payloads, salidas, límites de autoridad y criterios de aceptación está consolidado en [`contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md`](contracts/SCC-TRANSVERSAL-AGENT-EVENT-CONTRACTS.md). La relación entre doce etapas empresariales, nueve lifecycle IDs y fases A/B/C permanece en [`contracts/SCC-12-STAGE-LIFECYCLE-MAPPING.md`](contracts/SCC-12-STAGE-LIFECYCLE-MAPPING.md). No se debe interpretar `LIFECYCLE_PREPARATION_READY` como aceptación, autorización ni dispatch.
