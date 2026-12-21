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


## 10. Status reconciliation — 2026-12-21

This mapping is specifically about the **upstream CAYU 0.28.0 public HTTP resource-router seam**. It is not a complete description of every integration path now proposed in this repository.

A separate local Unix-domain IPC opportunity path is present in open SCC-CAYU [PR #1](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1), branch `feature/opc-agent-catalog-v1`, not in `main`:
- CAYU application gateway: `cayu-app/integrations/ipc_server.py`.
- Native task contract: `cayu-app/operations/opportunity_tasks.py`.
- Dedicated worker: `cayu-app/operations/workers.py`.
- Five-phase workflow: `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py`.
- Runbook: `docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md`.

The IPC path is a concrete PR implementation candidate for the opportunity-evaluation use case. It is not the generic HTTP resource router described in this document, and does not make the generic router mounted. The PR is open and GitHub reports it not mergeable; no code from it should be described as part of `main`.

The PR #1 gateway uses Unix `SO_PEERCRED` and therefore authenticates the local UID, not a process identity. It does not independently authenticate an SCC human or verify an authorization receipt. SCC must perform that validation before task submission. Do not infer that the existence of the gateway removes the authentication and authorization gaps recorded above for the generic router.

### CI evidence boundary

SCC-CAYU workflow run [50472927251](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/50472927251) was independently inspected. Its `opc_agents` and `cayu-app` jobs completed successfully; the latter included `cayu check`, pytest and ArtifactStore adapter tests. This is CI evidence for the run's tested commit only. It does not prove live host GPU inference, production IPC security, local process recovery or end-to-end SCC deployment. Confirm the run's head SHA before attributing the result to a later PR head.

### Correct reading of this document

- **Still valid:** upstream CAYU 0.28.0 public router, resource grants and policy-hook findings for the exact upstream tag.
- **Still pending:** mounting that router in the generated app, a generic SCC policy adapter using that router, and acceptance of the generic HTTP integration.
- **Separate implementation candidate:** PR #1 local IPC opportunity path and worker.
- **Not established:** one generic production SCC-CAYU adapter covering all workloads, all project types and the transversal Copilot.

Do not delete this mapping. It records a distinct integration seam and its exact source basis. Update it when the pinned CAYU version or router contract changes.
