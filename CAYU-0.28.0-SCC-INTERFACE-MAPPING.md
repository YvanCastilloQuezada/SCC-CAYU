# CAYU 0.28.0 — concrete public-interface mapping for SCC

**Status:** Source-inspected mapping; no SCC adapter implemented  
**CAYU pin:** `v0.28.0`  
**Inspection date:** 2026-12-21  
**Contract basis:** [SCC–CAYU Integration Contract](SCC-CAYU-INTEGRATION-CONTRACT.md)

## 1. Scope and evidence

This document maps the logical SCC–CAYU contract to source files in the immutable CAYU `v0.28.0` tag. It is a source inspection, not a runtime test. The SCC-CAYU generated application has not yet been shown to mount these interfaces or configure the required policy/authentication callbacks.

Inspected upstream sources:

| Source | Relevant evidence |
|---|---|
| [`src/cayu/server/resource_access.py`](https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/server/resource_access.py) | `create_resource_router`, host authentication callback, scoped task/session/artifact endpoints |
| [`src/cayu/resource_access.py`](https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/resource_access.py) | `ResourceAccessPolicy`, `ResourceAccessDecision`, `ResourceAccessGrant`, `ScopedCayuAccess` |
| [`src/cayu/tasks/creation.py`](https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/tasks/creation.py) | `TaskCreate` request model and task creation fields |
| [`src/cayu/server/_task_controls_routes.py`](https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/server/_task_controls_routes.py) | Operator control-plane cancellation and task controls |
| [`src/cayu/server/service.py`](https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/server/service.py) | Separate product-service composition and product identity/result reconciliation mechanisms |

The repository's current default branch is not used as evidence here; the inspection is pinned to `v0.28.0`.

## 2. Confirmed integration seam: scoped resource router

CAYU 0.28.0 exposes a factory:

`cayu.server.resource_access.create_resource_router(...)`

It creates a resource router with a configurable prefix, defaulting to `/resources`. The host application must explicitly mount it. Its required `authenticate` callback is trusted host code and receives the HTTP request. It returns either an authenticated subject string or a `ProductPrincipal`.

When a `ProductPrincipal` is returned, the host must also provide `principal_subject` to produce a subject unique across tenants. The router then calls `await app.access(subject)` and uses `ScopedCayuAccess` for resource operations.

**Implication for SCC:** the integration point is the host application's authentication and resource-access policy composition. Do not send an SCC-supplied subject in a request body and do not accept caller-provided serialized grants as authority.

### Confirmed route surface (relative to configured prefix)

| Method | Path | Purpose |
|---|---|---|
| POST | `/sessions/query` | Query sessions within the authenticated subject's scope |
| GET | `/sessions/{session_id}` | Read a scoped session |
| POST | `/tasks/query` | Query scoped tasks |
| GET | `/tasks/{task_id}` | Read a scoped task |
| POST | `/tasks` | Create a task using `TaskCreate` plus labels |
| POST | `/tasks/{task_id}/cancel` | Cancel a scoped task |
| POST | `/tasks/{task_id}/pause` | Pause a scoped task |
| POST | `/tasks/{task_id}/resume` | Resume a scoped task |
| GET/POST/DELETE | `/artifacts...` | List, create, read and delete artifacts in configured stores |
| POST | `/events/query` | Query scoped session events |
| POST | `/usage/query` | Query scoped usage |
| POST | `/supervision-events/query` | Query scoped supervision events |

These are real route declarations in the pinned source. They are **not confirmed as mounted** in the SCC-CAYU deployment. The actual URL is the host's mount path plus the configured router prefix.

The scoped router is preferable to exposing CAYU's raw operator control plane to SCC. The operator task-control routes are a distinct surface and must not be treated as the product integration contract.

## 3. Authorization model: CAYU already provides a policy hook

CAYU defines:

- `ResourceAccessPolicy.resolve(subject)` — trusted application policy resolution.
- `ResourceAccessDecision` — a grant, monotonically comparable policy revision, and optional expiry.
- `ResourceAccessGrant` — separate bounded scopes for sessions, tasks, artifacts, and knowledge.
- `ScopedCayuAccess` — subject-bound access created by `await CayuApp.access(subject)`.

CAYU re-resolves policy at resource/execution boundaries and rejects a decision whose revision is below the stored admission revision or whose expiry has passed. The stored admission scope and current scope are intersected; a later policy change does not silently widen previously admitted work.

### Candidate SCC mapping

| SCC concept | CAYU hook | Status |
|---|---|---|
| Authenticated service/human subject | Host `authenticate(request)` callback | Interface exists; SCC identity mapping not implemented |
| Tenant-qualified subject | `ProductPrincipal` + `principal_subject` | Interface exists; canonical subject format undecided |
| Current policy decision | `ResourceAccessPolicy.resolve(subject)` | Interface exists; SCC-backed implementation not designed |
| Policy revision | `ResourceAccessDecision.revision` | Interface exists; SCC revision source/mapping undecided |
| Decision expiry | `ResourceAccessDecision.valid_until` | Interface exists; expiry policy undecided |
| Resource/action scopes | `ResourceAccessGrant` and `SessionAccessScope` | Interface exists; SCC policy-to-scope mapping not defined |
| Runtime enforcement | `ScopedCayuAccess` | Native CAYU mechanism; not wired into this deployment |

A viable design to investigate is a host-owned CAYU `ResourceAccessPolicy` adapter that resolves a subject's current bounded grant from SCC. This is a design candidate, not an implementation decision. Its latency, outage behavior, trust boundary, and availability implications must be specified before coding. Do not create a local shadow policy database in CAYU.

## 4. Task operations and payload mapping

### Create

The scoped router accepts a wrapper containing:
- `task`: CAYU's `TaskCreate` model;
- `labels`: a label map.

The pinned `TaskCreate` schema includes fields such as `type`, `title`, `description`, `session_id`, `parent_task_id`, `assigned_agent_name`, `input`, `metadata`, `retry_policy`, `event_id`, `retry_key`, `retry_budget`, `concurrency_key`, and scheduling/restart fields. The schema is strict about extra fields and validates multiple combinations.

**Do not send SCC's entire governance request as an unfiltered CAYU task payload.** Define an explicit translation layer and only map fields supported by the selected CAYU task type/handler.

### Read and query

Use the scoped task query and task read operations. The subject's grant controls which tasks are visible. A missing or foreign resource is intentionally reported as unavailable rather than disclosing its existence.

### Cancel, pause and resume

Use the scoped task operations, not an operator credential or direct task-store call. A successful HTTP response must be interpreted using the returned CAYU task state; the request itself is not proof that a task reached a terminal cancelled state.

## 5. Idempotency: unresolved requirement

The `TaskCreate` model has `event_id`, `retry_key`, and retry-budget fields, but this inspection does **not** establish that the scoped `POST /tasks` endpoint accepts a generic HTTP idempotency key or guarantees exactly-once creation for arbitrary requests.

Therefore:
- Do not claim generic idempotent submission is already supported.
- Do not retry a timed-out create request with a new task identifier.
- Before adapter implementation, inspect the exact semantics of `ScopedTaskAccess.create`, task-store deduplication, and the chosen task type's event/retry contract.
- If CAYU cannot provide the required deduplication semantics for the selected operation, build a durable dispatch ledger in the adapter/SCC boundary or block that operation. The ledger must not become a second task engine.

## 6. Authentication and deployment requirements

The resource router does not prescribe a universal SCC authentication protocol. The host supplies the callback. CAYU's server also has a separate operator control plane; operator authentication must not be repurposed as an unrestricted SCC service identity.

Before implementation, decide and document:
1. the service-to-service credential or trust mechanism;
2. the authenticated subject namespace and tenant uniqueness rule;
3. credential rotation and revocation;
4. transport protection for any non-loopback deployment;
5. the policy adapter's fail-closed behavior when SCC is unavailable;
6. whether a bounded, previously issued decision may continue existing work, and how expiry is enforced.

No specific BasicAuth, API-key, OAuth, or mTLS choice is made by this mapping.

## 7. What is not yet mapped

| Requirement | Finding |
|---|---|
| SCC identity model and service principals | Not inspected in this repository task |
| SCC policy decision API/schema | Not inspected |
| SCC approval record and policy revision semantics | Not inspected |
| Concrete host mount location and router wiring | Not verified in generated app |
| CAYU `ScopedTaskAccess.create` deduplication semantics | Not yet inspected |
| Exact task status enum and terminal-state mapping | Not yet mapped |
| Runtime approval vs SCC business approval workflow | Logical distinction documented; implementation mapping pending |
| Artifact store names and configuration in this deployment | Not verified |
| End-to-end adapter behavior | Not implemented or tested |

## 8. Recommended implementation order

1. Inspect the generated `cayu-app` in this repository and confirm whether `create_resource_router` is imported or mounted. Do not assume it is.
2. Inspect SCC's real identity, policy, approval, and audit interfaces. Reuse existing contracts.
3. Inspect `ScopedTaskAccess.create` and the selected task handler's idempotency semantics.
4. Produce a field-by-field mapping for one low-risk task type (a read-only/calculation request with no external side effects).
5. Implement the policy/authentication adapter only after subject and grant semantics are agreed.
6. Wire read-only task/session status and evidence retrieval first.
7. Add task submission and cancellation only after authorization, idempotency, and reconciliation requirements are met.
8. Run acceptance and failure tests only in the authorized validation phase.

## 9. Status

- Upstream source inspection at CAYU `v0.28.0`: **completed for the files listed above**.
- Public scoped resource-router seam: **confirmed in source**.
- SCC identity/policy mapping: **pending**.
- Generated-app route mounting: **not verified**.
- Idempotency guarantee for scoped task creation: **not established**.
- SCC adapter: **not implemented**.
- Runtime integration: **not tested**.

This document is a source-grounded technical mapping, not a claim of deployment readiness.

## 10. Additional source verification — 2026-12-23

A second inspection of the pinned CAYU 0.28.0 source and this repository's generated application confirms the following implementation constraints.

### 10.1 The resource router is not mounted by this application

The current `cayu-app/app.py` composition root constructs `CayuApp`, registers the provider, environment, agents and verified-work handlers, but does not construct or mount `create_resource_router`.

The configured `[tool.cayu.serve].routers` entry points to `integrations.http:build_router`. That router is the Agent's operator-facing `/app` UI and obtains its person identity from CAYU operator sign-in. It is not the SCC service-to-service resource API.

Therefore, the existence of the upstream resource-router factory must not be described as a deployed SCC integration. A separate authenticated host router composition is still required.

### 10.2 Do not share CAYU storage with SCC governance

The SCC–CAYU boundary must use CAYU's public authenticated resource interfaces and SCC's own governance API. SCC must not open, mutate, or share CAYU's SQLite database, task store, session store, or private runtime modules. Likewise, a CAYU process must not open SCC's SQLite governance database.

A MotorRegistry record or permit remains SCC-owned governance data. It cannot be consumed by direct cross-process SQLite access from CAYU. Any runtime enforcement must be mediated by an authenticated public boundary and the CAYU host's trusted policy callback.

### 10.3 Resource policy is subject-scoped, not a task-specific permit callback

In the pinned source, `ResourceAccessPolicy.resolve(subject)` receives the authenticated subject and returns a versioned `ResourceAccessDecision` / grant. The resource router then creates `ScopedCayuAccess`; task creation is checked against the task grant and access labels.

This is a suitable native enforcement point for subject, resource, action, policy revision and expiry. It is not, by itself, a callback that receives SCC's `intent_id`, `authorization_id`, request digest or one-time MotorRegistry permit at the instant of task creation.

Do not claim that a single-use SCC permit is consumed by CAYU merely because a permit reference is present in task metadata or labels. If the final design requires single-use consumption, it must be explicitly mediated at an authenticated admission boundary and proven atomic with native task creation/replay. Otherwise use the native CAYU admission/recovery contract and a bounded, versioned resource grant without inventing a second task engine.

### 10.4 Task creation idempotency remains a separate proof obligation

The pinned `TaskCreate` model exposes `task_id`, `event_id`, and `retry_key` fields with specific validation semantics. The `TaskStore` interface also exposes `create_task_operation(request, operation)` and a durable creation receipt contract. However, the scoped resource-router `POST /tasks` handler calls `handle.tasks.create(...)`; this inspection does not prove that the public endpoint maps a caller-stable SCC operation identifier to `create_task_operation` or provides the required replay semantics.

Before any submission retry is enabled, inspect and test the exact native creation path used by the deployed host. A timeout followed by an unverified second `POST /tasks` is not acceptable.

### 10.5 Updated verified state

| Item | Verified state |
|---|---|
| Pinned CAYU 0.28.0 public resource router | Present in upstream source |
| Resource router mounted in this generated app | Not mounted |
| SCC-specific authenticate callback | Not implemented |
| SCC-backed CAYU ResourceAccessPolicy | Not implemented |
| Cross-database sharing | Prohibited |
| Single-use permit consumed atomically with native task creation | Not established |
| Public task-create replay contract for SCC idempotency | Not established |
| End-to-end SCC → CAYU → durable evidence | Not implemented / not tested |

These findings supersede any interpretation that the presence of an SCC-side MotorRegistry permit or a generic task-create endpoint already establishes native CAYU admission. The implementation must use the pinned public CAYU contract and preserve SCC/CAYU storage and authority separation.

## 11. Exact native task-creation boundary — 2026-12-23

A focused inspection of the pinned CAYU v0.28.0 implementation and its conformance tests resolves part of the idempotency question. It also identifies a concrete gap between the native durable operation contract and the public scoped HTTP route.

### 11.1 What is natively durable

The pinned source contains:

- TaskCreationOperation in src/cayu/tasks/operations.py, pairing a caller-stable operation_id with a declared task type and optional replay source.
- TaskStore.create_task_operation(request, operation), whose contract requires atomic create/replay and an exact retained creation receipt.
- The SQLite implementation in src/cayu/storage/tasks_sqlite.py, which computes a creation digest and writes the task plus cayu_task_creation_operations receipt inside the same verified transaction.
- Conformance tests in tests/core/test_task_creation_operations.py covering repeat submission, conflicting content, restart persistence, post-commit cancellation/retry, and receipt-write rollback.

This is real native CAYU evidence for the explicit create_task_operation API. It is not generic exactly-once behavior for every task creation path or every backend without checking that backend's support.

### 11.2 What the public scoped HTTP route actually invokes

The pinned src/cayu/server/resource_access.py declares:

    @router.post("/tasks", status_code=201)
    async def create_task(body: _TaskCreation, handle: ScopedCayuAccess = access_dependency):
        return await _checked(handle.tasks.create(body.task, labels=body.labels))

The pinned src/cayu/tasks/access.py implementation of ScopedTaskAccess.create calls self.__store.create_task(request), not self.__store.create_task_operation(request, operation).

Consequently, the public scoped POST /tasks route does not expose the durable TaskCreationOperation receipt/replay contract. Supplying task_id, event_id, or retry_key does not make that route equivalent to create_task_operation.

### 11.3 Integration consequence

The SCC adapter must not treat the current public POST /tasks endpoint as safe for ambiguous timeout retries. Nor should it reach into CAYU private attributes or open CAYU storage directly.

Before enabling governed submission, the integration needs one supported CAYU host boundary that:

1. authenticates the SCC service identity independently of operator sign-in;
2. obtains the subject-scoped CAYU admission and current resource grant;
3. validates the SCC operation/authorization binding and immutable request digest;
4. invokes the native TaskCreationOperation path with the same stable operation identity;
5. atomically retains/replays the native creation receipt with the task, using the selected backend's supported implementation;
6. returns the durable task identity and receipt for SCC correlation.

The exact mechanism must be selected with the CAYU public API owners/contracts. If the existing public scoped access API cannot perform this operation, extend that API or provide a supported host composition seam; do not bypass it through private store access. Do not add a second queue, task engine, or independent dispatch ledger in CAYU.

### 11.4 Corrected evidence matrix

| Claim | Verified state |
|---|---|
| Native CAYU TaskCreationOperation contract exists | Confirmed in pinned source |
| SQLite native implementation stores task and receipt transactionally | Confirmed in pinned source |
| Native conformance tests cover replay, conflict, restart and rollback | Confirmed in pinned tests |
| Public scoped POST /tasks invokes that operation contract | False; it invokes ScopedTaskAccess.create → TaskStore.create_task |
| Public scoped route provides SCC operation-key replay | Not provided by the inspected route |
| SCC host adapter can safely retry ambiguous submissions today | Not established |
| SCC → CAYU → native durable receipt E2E | Not implemented / not tested |

This section supersedes any broader reading of the earlier statement that the task-store operation contract might be available through the public scoped route. The durable contract exists, but the route does not currently expose it.

## 12. SCC authorization now pins the approved execution motor — 2026-12-23

The SCC governed-dispatch branch now requires the OWNER approval request to name an explicit registered, ACTIVE `motor_id`. SCC persists that selection in the existing authorization record under `limits.allowed_motor_ids`; it does not create a second authorization or infer the target from a later workload binding.

At dispatch and on stable retry/recovery, SCC checks the authenticated workload's current MotorRegistry binding against the motor recorded in that original authorization. A mismatch fails closed before runtime submission. Legacy Snapshot authorizations without `allowed_motor_ids` are not accepted for Snapshot dispatch.

Implications for the CAYU 0.28.0 host boundary:

- The trusted CAYU admission policy must receive and enforce the SCC-approved motor as part of the operation scope; a client-supplied motor field is not authoritative.
- A changed SCC workload-to-motor binding must not silently redirect an already-approved Snapshot operation.
- The host must validate the SCC authorization/intent/digest and the approved motor in the same supported admission boundary that invokes native durable task creation.
- This does not change the existing finding that public scoped `POST /tasks` currently uses `TaskStore.create_task`, not the native `TaskCreationOperation` receipt/replay path.
- No shared SQLite access, private CAYU store access, or second admission ledger is permitted.

This SCC change is CI-validated, but the corresponding CAYU host policy and native task-creation boundary remain unimplemented and require an E2E conformance test.

## 13. Integration audit on the current SCC-CAYU branch — 2026-12-26

The current adapter in `cayu-app/operations/opportunity_dispatch.py` still uses the public `CayuApp.create_task` path. The current HTTP integration and cross-process tests prove that one native CAYU task can be created and that SCC workload transitions can be authenticated; they do **not** prove atomic replay of `TaskCreationOperation` after an ambiguous timeout.

The deterministic task ID and pre-existing-task lookup are useful duplicate guards, but they are not equivalent to the native operation receipt committed atomically with task creation. Therefore:

1. Do not claim exactly-once or safe ambiguous-timeout replay for the SCC→CAYU task submission path.
2. Do not access CAYU private task stores from the SCC adapter.
3. Do not create a second task engine, queue or dispatch ledger.
4. Add or consume a supported public CAYU host boundary that accepts a stable operation ID, invokes `TaskCreationOperation`, and returns its durable creation receipt.
5. Test replay, conflicting content under the same operation ID, process restart, cancellation after commit and receipt-write rollback against the pinned SQLite backend.
6. Keep productive dispatch disabled until the host boundary and the complete SCC authorization/receipt correlation E2E are proven.

This finding supersedes any broad interpretation of the successful one-task HTTP E2E test. That test proves one successful task submission, not durable operation replay.


## 13. Native task operation boundary — current integration status, 2026-12-26

The CAYU 0.28.0 native `TaskCreationOperation` contract is verified in pinned upstream source and its SQLite conformance tests. The current SCC-CAYU adapter still calls `CayuApp.create_task` through the public scoped HTTP route. It does not yet invoke or receive the durable native creation receipt. The E2E test proves a single successful task submission, not safe replay after an ambiguous timeout.

This is a production gate. The supported solution must expose the native operation through a public CAYU host API/route, bind the stable SCC operation identity and request digest, and return the durable receipt. Do not access private CAYU stores, pass directly to private task internals, or create a second queue/ledger. Test same-operation replay, conflicting payload, restart, cancellation after commit and receipt rollback before enabling productive dispatch.
