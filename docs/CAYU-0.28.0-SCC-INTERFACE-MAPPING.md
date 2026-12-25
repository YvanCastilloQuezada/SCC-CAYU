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



## 11. Capability-selection architecture clarification — 2026-12-23

The accepted system architecture is now **SCC → CAYU → Capabilities**. SCC remains the governance authority. CAYU is the sole operational engine and must select and coordinate one or more execution capabilities within the SCC-authorized envelope.

The capability package has four composable routes:

1. IK_llama.cpp for local inference.
2. OpenCode for coding, code editing, terminal, MCP and development tools.
3. Specialist agents and frameworks.
4. Other model providers, APIs, services and integrations.

The routes are not four task engines. A route may invoke another capability; for example CAYU → OpenCode → IK_llama.cpp or CAYU → specialist agent → external provider. OpenCode is not mandatory for inference, and IK_llama.cpp is not the only provider.

This document's source mapping of CAYU's resource-access interfaces remains valid, but those interfaces are not a capability registry or multi-route dispatcher. The feature branch now contains a CAYU-owned in-process catalog and deterministic selector that can plan ordered capability sequences within an explicitly supplied authorization projection. This is a planning primitive only: it is not populated from live adapters, is not wired to the authenticated SCC admission boundary, and does not dispatch or execute capabilities. The generated app still registers one default model provider per process; the IK_llama.cpp adapter enables explicit provider selection only. Do not describe dynamic executable routing or SCC-backed admission as operational.

A future selector must be owned by CAYU and use supported public CAYU 0.28.0 APIs. SCC remains authoritative for business authorization; no provider, agent, framework, MCP server or OpenCode process may bypass that boundary. Child executions must be correlated to the parent CAYU operation, and retries must not duplicate side effects.

## 12. Third source verification — 2026-12-24: native exact task-creation operation

A direct inspection of the immutable upstream `v0.28.0` sources confirms an important distinction that was not fully captured in section 10.4.

### 12.1 Native SDK operation and durable receipt

The pinned public contracts include:

- `CayuApp.create_task_operation(request, operation)`.
- `TaskCreate`, which requires a caller-stable `task_id` for exact creation.
- `TaskCreationOperation(operation_id, declaration, replay_source)`.
- `TaskStore.create_task_operation(request, operation)`, whose contract requires atomic create/replay and retention of the exact creation receipt.
- Native Memory, SQLite and PostgreSQL task stores implement the operation contract; a custom store must explicitly advertise and implement it. Unsupported stores must not fall back to ordinary `create_task`.

The operation digest binds the task creation request, declared task type, operation and current resource/access context. A repeated exact operation can return its retained result; reuse with different content conflicts. The retained receipt survives task deletion, in which case replay reports a conflict rather than silently creating a replacement.

The server's declared-task catalog implementation also calls `cayu_app.create_task_operation(...)`, derives a stable task identity from operation ID plus authenticated actor, and marks the invocation origin as server-verified. This is source evidence for CAYU's native exact-creation mechanism; it is not evidence that this SCC-CAYU generated app has mounted that server route or connected its authentication to SCC.

### 12.2 Two distinct server surfaces; do not conflate them

- The scoped resource router's `POST /resources/tasks` surface delegates through `ScopedCayuAccess`. Its presence alone does not prove it carries the declared-task `operation_id` and `TaskCreationOperation` contract.
- The declared task-catalog server route uses the exact operation API. Its authentication and route dependencies are supplied by the host; they are not automatically SCC authentication.
- A trusted in-process SCC adapter can call the public `CayuApp.create_task_operation` API after authenticating and validating the SCC decision, provided the task type is registered, the stable task ID and operation identity are derived deterministically, and the adapter does not accept caller-forged authorization projections.

### 12.3 Updated conclusion

The earlier statement that CAYU's public creation path has no established exact receipt contract is too broad if read as applying to every native API. The exact SDK creation contract is confirmed in CAYU 0.28.0. What remains unproven is whether the current generated application exposes a suitable authenticated SCC admission boundary and whether SCC's one-time authorization can be consumed atomically with this native operation.

Do not build a second dispatch ledger merely to duplicate CAYU's exact task-creation receipt. First bind the SCC authorization identity, approved Snapshot/digest and stable operation identity to the native CAYU operation at one trusted admission boundary. If the SCC permit must be single-use, its consumption must be atomic or otherwise replay-safe across acknowledgement loss; the native CAYU receipt alone cannot consume an SCC-owned permit in a separate governance store.

### 12.4 Evidence inspected

Pinned upstream files:

- `src/cayu/tasks/creation.py` — `TaskCreate` and trusted runtime invocation provenance.
- `src/cayu/tasks/operations.py` — `TaskCreationOperation`, creation digest, replay conflict and receipt verification.
- `src/cayu/tasks/store.py` — `TaskStore.create_task_operation` contract.
- `src/cayu/server/_task_catalog_routes.py` — declared task creation through the native operation API and server-derived actor identity.
- `src/cayu/resource_access.py` and `src/cayu/server/resource_access.py` — separate scoped resource access and host authentication boundary.

All source references above are pinned to upstream tag `v0.28.0`; this is source inspection, not a runtime test.
