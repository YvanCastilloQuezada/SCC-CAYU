# SCC-CAYU — E2E acceptance and integration evidence (2026-12-23)

## Purpose and status

This document records a source-level integration review of the current SCC-CAYU draft line. It is an evidence ledger, not a declaration that the complete system has passed end-to-end acceptance.

The project owner's consolidated implementation matrix is treated as implemented. In particular, Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director and the nine lifecycle stages are not reopened as implementation tasks. This review concerns cross-branch compatibility, authenticated worker dispatch and proof of operational acceptance only.

No PR was merged, no branch was closed, no production service was enabled, and no runtime secret was provisioned during this review.

## Canonical responsibility boundary

- SCC is the governance and administration authority.
- CAYU 0.28.0 is the operational execution engine.
- SCC-CAYU Cockpit is the unified operating interface; it does not collapse the governance/operations boundary.
- One governed operation must consume one previously approved authorization. Dispatch must not mint a second independent approval.
- The authoritative dispatch chain is the current `ExecutionAuthorization` → `DispatchIntent` → fenced worker lifecycle → CAYU task identity → reconciled evidence/receipt.
- The older `dispatch_permit_id` / `motor_id` contract from the legacy integration line must not be reintroduced into the current intent protocol without a deliberate, evidence-backed migration.

## Source evidence reviewed

### SCC-CAYU current line (#23 → #24 → #25 → #26 → #27)

Current reviewed head for PR #27:
- Repository: `YvanCastilloQuezada/SCC-CAYU`
- Branch: `feat/scc-governance-resource-revisions-20261223`
- Head: `a46c2c79d5a5acf0de1913037c2e63190311768b`
- PR #27 remains draft/open/unmerged.

Relevant source files inspected:
- `packages/scc_governance/src/scc_core/api.py`
- `packages/scc_governance/src/scc_core/identity.py`
- `packages/scc_governance/src/scc_core/execution_governance.py`
- `packages/opc_agents/src/opc_agents/scc_dispatch.py`
- `cayu-app/operations/opportunity_dispatch.py`
- `packages/scc_governance/tests/test_scc_api.py`
- `docs/SCC-GOVERNANCE-RESOURCE-REVISIONS.md`

Positive evidence:
1. The current intent lifecycle uses claims and fencing tokens. The CAYU adapter reads the exact intent, claims it, marks submission started, records the exact runtime identity, and only then creates/recovers the deterministic CAYU task.
2. CAYU task identity is deterministic from the SCC intent. A retry recovers the same task ID; it does not invent a replacement task.
3. The current API contract does not require the old `dispatch_permit_id` or caller-provided `motor_id` fields.
4. PR #23's reconciliation implementation validates the opportunity receipt contract, authorization reference, dossier digest, artifact byte digest and dossier digest binding. Preserve this evidence path.
5. The API's lifecycle test covers claim, stale worker/fencing rejection, submission-started, runtime submission and bearer rejection.

Demonstrated gap in this current line:
- In PR #27's `api.py`, the top-level `create_app` signature has `principal_resolver`, but the lifecycle mutation handlers for `/claim`, `/claim-submission-recovery`, `/submission-started` and `/runtime-submission` route directly into `_route` without resolving an authenticated workload principal.
- The lifecycle test supplies only the shared service bearer and a body `worker_id`. It does not supply `X-SCC-Workload-Token`, nor test a signed worker identity.
- The current `AuthenticatedPrincipal` in `identity.py` has exactly three fields: `principal_id`, `permissions`, `issuer`. It has no `motor_id`.

Interpretation:
- Fencing prevents a different worker from continuing a claim after a legitimate claim exists. It does not authenticate who obtained the initial claim.
- The service bearer is a coarse client/service boundary, not proof of the individual workload identity.
- Therefore workload authentication is not yet proven in this SCC-CAYU branch line.

### Paired workload-authentication changes (#13 and SCC #15)

Client PR:
- [SCC-CAYU PR #13](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/13)
- Branch: `integration/scc-cayu-workload-identity-20261220`
- Head: `8485aac80118a0d5575c9966bc1f556390db9b88`
- Draft/open/unmerged.
- Adds per-request HMAC-SHA256 workload tokens to `X-SCC-Workload-Token`, plus configured issuer, subject, motor and key ID. The client creates fresh tokens and fails closed when credentials are absent.

Server verifier PR:
- [SCC PR #15](https://github.com/YvanCastilloQuezada/SCC/pull/15)
- Repository: `YvanCastilloQuezada/SCC`
- Branch: `fix/scc-authenticated-workload-verifier-20261220`
- Head: `0f84ed41e4871bd28f341303b2c80ef5647a652`
- Draft/open/unmerged.
- Adds `WorkloadTokenVerifier`, server-side key/identity/permission configuration, audience and lifetime checks, HMAC signature verification, one-time `jti` consumption in SQLite, and Motor Registry binding checks.
- The SCC PR comment explicitly pairs this server-side change with SCC-CAYU PR #13.

Important compatibility finding — do not blindly cherry-pick:
- SCC PR #15's verifier constructs `AuthenticatedPrincipal(principal_id, permissions, issuer, motor_id)`.
- SCC-CAYU PR #27's current `AuthenticatedPrincipal` dataclass has only three fields and no `motor_id`.
- SCC PR #15's API integration also assumes `MotorRegistry` and a route implementation that passes the principal and registry into lifecycle handling. Those exact assumptions are not present in the inspected SCC-CAYU #27 API contract.
- Thus #13 and SCC #15 are conceptually complementary, but the verifier cannot be copied verbatim into the #23–#27 line. The principal contract, motor binding source and route-level enforcement must be reconciled deliberately. Otherwise the integration will fail at construction or bypass the current intent/motor scope.

The server verifier design reviewed in SCC PR #15:
- HMAC-SHA256 with a key ID and server-side secret.
- Token claims include issuer, subject, motor ID, audience, issued-at, expiry and random token ID.
- Server-side configuration, not token claims, supplies the authoritative identity, motor and permissions.
- A one-time token ID is persisted to reject replay.
- Motor Registry validates that the workload is bound to an active motor.
- Protected lifecycle operations require the worker permission.
- No production secret or running deployment is provisioned by the PR.

## PR #7 / #13 versus current #23–#27 line

The old #7/#13 chain and the newer #23–#27 chain are not interchangeable implementations:
- #7/#13 uses the older dispatch-permit and motor contract.
- #23–#27 uses the current execution authorization, dispatch intent and fencing protocol.
- The old client/server pair must not be merged wholesale into the newer line.
- Reconcile only the workload-authentication mechanism and any proven security controls, preserving the current single authorization and intent lifecycle.
- Keep both chains unmerged until the authoritative integration line and migration disposition are documented.

## PR #27 resource revision registry — disposition not yet established

PR #27 adds `GovernanceResourceStore` for immutable `project_profile_revision` and `preparation_bundle_revision` records. It uses the canonical SCC SQLite database, canonical JSON digests, append-only triggers and audit events.

This review does not establish that this registry is required. The project owner states that the consolidated implementation matrix is already implemented. Therefore:
- Treat PR #27 as a candidate implementation, not an automatically accepted missing capability.
- Compare its resource revision/decision behavior against the already implemented canonical mechanisms and data model.
- If equivalent functionality already exists, do not retain a duplicate registry merely because this PR is complete.
- If it provides a genuinely missing binding or integrity guarantee, document the precise gap and migration path before integration.
- Do not merge PR #27 solely because its CI passed.

## Acceptance work remaining (evidence gates, not a reimplementation plan)

### Gate A — reconcile workload authentication
1. Choose one canonical principal contract for the current #23–#27 line. It must carry the authenticated workload subject, issuer, motor binding and server-granted permissions, without trusting request-body identity fields.
2. Adapt the HMAC verifier to that contract; do not copy the four-argument principal constructor into the current three-field dataclass.
3. Enforce verified workload identity and active motor binding on every lifecycle mutation: claim, recovery claim, submission-started and runtime-submission.
4. Derive the effective worker identity from the verified principal, or require exact equality between authenticated subject and request `worker_id`; never accept the body value as identity proof.
5. Verify key ID, signature, issuer, subject, audience, motor binding, expiry, maximum lifetime, clock skew and one-time `jti` consumption. Keep permissions server-side.
6. Preserve the existing dispatch-intent authorization, digest, idempotency and fencing semantics. Do not create a second authorization.

### Gate B — negative and positive HTTP tests
- Missing workload token → deny.
- Invalid signature / unknown key → deny.
- Expired or not-yet-valid token → deny.
- Wrong issuer, audience, subject or motor → deny.
- Inactive/revoked motor binding → deny.
- Missing worker permission → deny.
- Body `worker_id` differs from authenticated subject → deny.
- Replayed `jti` → deny.
- Valid workload can claim the correct intent and complete its fenced lifecycle.
- A stale fencing token remains rejected after workload authentication succeeds.
- Ensure token replay prevention does not break legitimate retries: each HTTP retry receives a fresh token while the business operation retains the same idempotency key and intent.

### Gate C — complete dispatch/recovery/receipt proof
For one controlled test operation, retain evidence for:
1. authenticated user and authorization decision;
2. exact immutable plan/task/request digest;
3. one `ExecutionAuthorization`;
4. one idempotent `DispatchIntent`;
5. authenticated worker identity and active motor binding;
6. claim owner and fencing token;
7. deterministic CAYU task ID;
8. restart/timeout recovery using the same task ID;
9. CAYU receipt linked to intent, authorization, request/dossier digest and executor identity;
10. SCC reconciliation and independent QCID/acceptance result.

A CAYU task status alone is not acceptance. A successful unit test is not a live end-to-end run. Record test status as PASS, FAIL or NOT_RUN with the exact run/commit and evidence reference.

### Gate D — review PR #27 for duplication
Compare the new resource revision registry with the already implemented project-profile/preparation governance mechanism. Record one of:
- KEEP — unique required capability, no equivalent existing store;
- ADAPT — useful invariant, but merge into the canonical existing mechanism;
- DROP — duplicate or unnecessary implementation.

Do not make that disposition from naming similarity alone; compare schema, revision identity, digest binding, approval resolution, audit and consumers.

## Operational and security boundary

- No HMAC secret, service bearer, token or private credential belongs in Git.
- Provision workload secrets independently for SCC and each worker/motor through protected runtime configuration.
- Do not enable remote HTTP without TLS or an explicitly controlled internal transport.
- Do not enable productive execution until the identity and dispatch gates above pass.
- Do not merge or close the existing draft PRs without explicit approval.
- Keep CAYU 0.27.0 quarantined; do not reintroduce its runtime or integration contract into the CAYU 0.28.0 path.

## Current evidence status

| Item | Status | Evidence |
|---|---|---|
| Current intent + fencing lifecycle | SOURCE_REVIEWED | SCC-CAYU PR #27 API, execution governance, CAYU adapter and tests |
| Deterministic CAYU task recovery | SOURCE_REVIEWED | `opportunity_dispatch.py` |
| Receipt/digest reconciliation | SOURCE_REVIEWED | SCC-CAYU PR #23 reconciliation code |
| Workload HMAC client | IMPLEMENTED_IN_SEPARATE_DRAFT | SCC-CAYU PR #13 |
| Workload HMAC verifier | IMPLEMENTED_IN_SEPARATE_DRAFT | SCC PR #15 |
| Verifier compatible with current #23–#27 principal/API contract | NOT_PROVEN; CONTRACT MISMATCH IDENTIFIED | 3-field vs 4-field principal; different route assumptions |
| Current #23–#27 lifecycle endpoints enforce workload authentication | NOT_PRESENT IN REVIEWED SOURCE | API handlers and tests |
| Live SCC↔CAYU HTTP integration | NOT_RUN | No live runtime access in this review |
| Restart/recovery E2E with authenticated worker | NOT_RUN | No execution evidence supplied |
| Production secrets/motor provisioning | NOT_RUN | Requires protected deployment environment |
| PR #27 resource registry is non-duplicative | NOT_ESTABLISHED | Requires comparison with already implemented canonical mechanism |
| Full system acceptance / QCID | NOT_RUN IN THIS REVIEW | Requires controlled E2E evidence |

## Pull request state

At the time of review:
- SCC-CAYU #7, #13 and #23–#27 remain separate draft/open/unmerged lines.
- SCC #15 remains draft/open/unmerged.
- This document does not change their state.

## Decision summary

The next technical change should be a compatibility adaptation of the paired workload-authentication design into the current intent/fencing architecture, not a parallel dispatch system and not a wholesale merge of the older permit contract. First reconcile the principal/motor identity contract; then protect lifecycle endpoints and prove it with HTTP negative/positive tests and one controlled E2E dispatch/recovery/receipt run.

The implementation matrix remains treated as implemented. The remaining work recorded here is integration reconciliation and acceptance evidence, not reimplementation of the user's completed components.

## Supplemental E2E circuit review — 2026-12-23 (source inspection)

This supplement records a deeper inspection of the #27 head. It does not change runtime code and does not claim a live E2E pass.

### Additional implementation confirmed

1. `packages/scc_governance/src/scc_core/cayu_evidence_verifier.py` contains `verify_cayu_opportunity_evidence`. It checks the persisted SCC operation context against the task/result identity, validates the receipt contract `scc.opportunity.dossier.receipt.v1`, checks authorization and request identity fields, requires read-back/verification and publication flags, enforces the governance boundary (human decision required; no funding authorization; no external side effects), validates usage consistency and usage digest, reads the artifact, hashes exact artifact bytes, and independently recomputes the dossier digest.
2. `packages/scc_governance/src/scc_core/reconciliation.py` contains `CayuReconciliationAdapter`. It verifies persisted runtime identity, obtains a reconciliation claim and fencing token, inspects the exact runtime task, defers non-terminal status, reconstructs trusted SCC authority context, invokes the evidence verifier, validates SHA-256 evidence digests, and settles budget/intent through the fenced reconciliation call.
3. `packages/scc_governance/src/scc_core/cayu_ipc.py` exposes a local IPC transport with task submission, task inspection, identity resolution and artifact reading; artifact bytes are checked against their content digest.
4. `cayu-app/operations/opportunity_worker.py` verifies SCC authorization before starting the opportunity workflow, requires an active CAYU task lease, and writes a durable result containing authorization, dispatch intent and request digest references.

These are implemented source capabilities and must be reused. Do not create a second receipt verifier or a parallel reconciliation implementation.

### What the existing tests actually prove

- `cayu-app/tests/test_opportunity_dispatch.py` uses a fake SCC dispatch client and fake task store. It tests deterministic task creation, recovery, payload mismatch rejection and claim recovery. It is not an HTTP integration test against a running SCC server.
- `cayu-app/tests/test_opportunity_worker.py` uses a fake authorization adapter and mocked workflow/completion functions. It tests authorization denial and result correlation at the worker-handler boundary, not a live model/runtime execution.
- `packages/scc_governance/tests/test_cayu_opportunity_http_transport.py` patches `urlopen`. It tests request construction, bearer header, artifact byte hashing, digest mismatch and remote HTTP restrictions. It does not contact a running CAYU server.
- The GitHub Actions workflow `.github/workflows/test.yml` runs three separate jobs (`opc-agents`, `cayu-app`, `scc-governance`). The workflow installs package dependencies and runs package test suites; the inspected workflow does not start an SCC server and a CAYU server together, nor run a single cross-process scenario through dispatch, worker restart, receipt retrieval and SCC reconciliation.

Therefore these tests provide meaningful component-level evidence, but they do not establish the requested full SCC↔CAYU E2E circuit.

### Refined critical gap: worker identity on lifecycle mutations

In the current #27 `api.py`, the outer shared bearer check runs before routing. Dispatch and reconcile routes additionally call `principal_resolver` and enforce permissions. The worker lifecycle paths (`claim`, `claim-submission-recovery`, `submission-started`, `runtime-submission`) do not pass through that principal-resolution branch; they fall through to `_route` under the shared service bearer. The OPC dispatch client sends `worker_id` in JSON and a shared `SCC_API_BEARER_TOKEN` header.

This leaves a precise distinction:
- service-to-service bearer authentication exists;
- fencing and lease ownership exist;
- authenticated per-worker identity and server-side motor binding are not demonstrated on those four mutation routes in this branch.

The fix must be integrated with the current principal and intent model. The effective worker identity must come from verified server-side authentication, not merely from the JSON `worker_id`. Preserve fencing as a separate concurrency/recovery control.

### Acceptance sequence to execute after the identity contract is reconciled

1. Start isolated SCC and CAYU 0.28.0 services against temporary databases and test-only credentials.
2. Create one project, immutable plan/task snapshot and canonical request digest.
3. Record one SCC execution authorization; assert exactly one authorization record exists for the operation.
4. Create one dispatch intent bound to that authorization and digest.
5. Call the real HTTP lifecycle endpoints with a valid workload token; verify subject, issuer, audience, permission and motor binding are derived server-side.
6. Submit through the real SCC→CAYU transport; verify one deterministic native CAYU task and exact immutable input.
7. Simulate response loss/restart at the submission boundary; retry with a fresh authentication token but the same intent/idempotency key; assert the same CAYU task ID and no duplicate task or authorization.
8. Run the native worker against a deterministic test capability; verify its authenticated executor identity is carried into durable evidence.
9. Produce and read back the receipt/artifact; verify authorization reference, intent reference, request digest, dossier digest and exact artifact-byte digest.
10. Reconcile through SCC using the real runtime adapter and evidence verifier; assert the intent/budget reaches the expected terminal state only after verification.
11. Run negative cases: wrong worker, wrong motor, missing/expired/replayed token, stale fence, altered task input, altered artifact bytes, mismatched receipt, duplicate retry and non-terminal runtime.
12. Export a machine-readable evidence bundle with commit SHAs, test run IDs, authorization/intent/task IDs, digests, executor identity and QCID result. Do not include secrets.

### Updated evidence ledger

| Item | Status | Evidence |
|---|---|---|
| SCC opportunity receipt verifier | SOURCE_REVIEWED | `cayu_evidence_verifier.py` |
| Exact artifact-byte and dossier digest checks | SOURCE_REVIEWED | `cayu_evidence_verifier.py`, `cayu_ipc.py` |
| Fenced SCC reconciliation and budget settlement | SOURCE_REVIEWED | `reconciliation.py` |
| CAYU worker checks SCC authorization before workflow | SOURCE_REVIEWED | `opportunity_worker.py` |
| Dispatch bridge deterministic create/recover | UNIT_TESTED_WITH_FAKES | `test_opportunity_dispatch.py` |
| Worker result/denial behavior | UNIT_TESTED_WITH_FAKES | `test_opportunity_worker.py` |
| HTTP transport and artifact digest | UNIT_TESTED_WITH_MOCKED_URLLIB | `test_cayu_opportunity_http_transport.py` |
| Real SCC HTTP lifecycle with authenticated worker | NOT_PROVEN | Current lifecycle routes use shared bearer; no worker principal resolver |
| Real SCC↔CAYU cross-process dispatch | NOT_RUN | CI workflow has separate package jobs; no joint services |
| Restart/retry across real service boundary | NOT_RUN | Only fake-client recovery tests inspected |
| Native worker + receipt + SCC reconciliation in one run | NOT_RUN | No integrated run evidence |
| Full E2E / QCID acceptance | NOT_RUN | Requires controlled integrated test run |

### Review conclusion

The implementation contains most of the domain mechanisms needed for the circuit: single authorization/intent, deterministic CAYU task recovery, authorization-gated worker, receipt/artifact verifier and fenced reconciliation. The remaining acceptance blocker is not the absence of these mechanisms; it is the missing authenticated worker identity on lifecycle mutations and the absence of a joint, real-transport E2E run proving that all mechanisms operate together.

No runtime change, PR merge, branch closure, secret provisioning or production activation was performed by this supplement.

## Follow-up identity compatibility review — 2026-12-23

### SCC PR #15 must not be imported as a unit

A changed-file inventory of SCC PR #15 shows that, in addition to:
- `src/scc_core/workload_auth.py`
- `src/scc_core/api.py`
- `tests/test_scc_workload_auth.py`

the same PR modifies a very large `vendor/cayu/0.27.0/` tree. This directly conflicts with the explicit project decision to keep CAYU 0.27.0 quarantined. Therefore PR #15 is not a safe cherry-pick or merge unit for SCC-CAYU 0.28.0. Only the provider-neutral HMAC verification design and its security tests may be adapted after isolating them from the legacy vendor changes.

### Refined identity contract

The current SCC-CAYU `AuthenticatedPrincipal` is intentionally provider-neutral and has three fields: `principal_id`, `permissions`, `issuer`. Preserve that contract unless a demonstrated consumer requires a change. Do not add a positional fourth field merely to satisfy SCC PR #15.

For the current lifecycle protocol, the safe adapter boundary is:
1. A trusted workload verifier validates the signed token and resolves its subject, issuer and server-granted permissions.
2. The authenticated subject must equal the lifecycle request's `worker_id`; otherwise deny before invoking `_route`.
3. The principal must carry `execution:worker`.
4. The motor/runtime binding must be resolved from server-side configuration or a canonical registry, not trusted from a body field or token claim alone.
5. The existing fencing token remains the concurrency/recovery control after identity verification. It is not a substitute for authentication.
6. Every lifecycle mutation is protected consistently: `claim`, `claim-submission-recovery`, `submission-started`, and `runtime-submission`.

The current SCC-CAYU branch has no `scc_core.motor_registry` module at the inspected path. SCC PR #15's API expects `MotorRegistry` and a principal with motor binding. Those dependencies must not be assumed to exist in the current line. Before adding motor enforcement, establish the authoritative motor-binding data source in the current SCC-CAYU architecture and test its revocation/active-state behavior. Do not invent a parallel registry if the canonical motor registry is already present elsewhere in the repository or deployed SCC service.

### Client-side behavior from SCC-CAYU PR #13

PR #13's client already creates a fresh short-lived HMAC token for each lifecycle mutation and sends `X-SCC-Workload-Token`. It also keeps the shared bearer as a separate service boundary. However:
- its client is based on the older #7 dispatch-permit integration branch;
- it must be ported selectively to the current #23–#27 client, not merged wholesale;
- token freshness must coexist with business idempotency: a retry uses a new `jti` while retaining the same intent and deterministic CAYU task identity;
- the current #23–#27 client does not yet send a workload token.

### Implementation decision

Do not modify runtime code until the canonical server-side motor binding source and current worker identity contract have been located and compared with the deployed SCC registry. This is a necessary dependency for a correct security change, not a reason to weaken the requirement.

The next code change should be a minimal, isolated adaptation on top of the current #27 line:
- workload verifier isolated from CAYU 0.27.0 vendor code;
- authenticated principal resolution on all four lifecycle mutation routes;
- exact principal subject ↔ `worker_id` match;
- server-side worker permission and motor binding enforcement;
- negative and positive HTTP tests, including token replay and stale fencing;
- client token generation adapted to current SCC-CAYU intent endpoints;
- no changes to authorization count, intent identity, CAYU task ID, receipt format or reconciliation algorithm.

Until that change and its tests exist, lifecycle worker identity remains an acceptance blocker.



## Repository continuation audit — 2026-12-23 (latest remote state)

This section records the follow-up inspection against the current GitHub PR graph and exact current branch heads. It supersedes no prior evidence and does not imply runtime acceptance.

### Current draft dependency chain

The current governance/lifecycle work is a sequential PR chain, not a set of independent branches:

| PR | Head branch | Base branch | Head commit | State |
|---|---|---|---|---|
| #23 | `feat/d3-lifecycle-preparation-binding-20261223` | `feat/scc-lifecycle-context-assembler-20261223` | `c942a0208b4a31e010d900104bb7fc2d84b9e244` | Draft/open |
| #24 | `feat/scc-development-identity-provider-20261223` | PR #23 head | `d8a811667c3e9a315b42a4d03d506bf6d1209906` | Draft/open |
| #25 | `feat/scc-resource-decisions-foundation-20261223` | PR #24 head | `51551e212a537db5d85a6b261e395a253b07797d` | Draft/open |
| #26 | `feat/scc-governance-decision-service-20261223` | PR #25 head | `4232b94b71de0ccce59934657a369d3d605d2175` | Draft/open |
| #27 | `feat/scc-governance-resource-revisions-20261223` | PR #26 head | `a46c2c79d5a5acf0de1913037c2e63190311768b` | Draft/open |
| #28 | `docs/e2e-acceptance-evidence-20261223` | PR #27 head | `aec737c6a899d0fc149f87a5ccdce7f134b4b403` | Draft/open |

All six PRs remain open, draft and unmerged in the latest metadata read. They are mergeable according to GitHub metadata, but that is not equivalent to architectural acceptance or CI success. Do not retarget or merge one branch independently without preserving this dependency order.

### CI evidence clarified

PR #24's head commit `d8a811667c3e9a315b42a4d03d506bf6d1209906` has three successful pull-request workflow jobs:
- CAYU tests/checks and ArtifactStore adapter;
- OPC Agents unit tests;
- SCC Governance tests.

This proves the development-only user identity provider change passed those CI jobs. It does **not** prove that CAYU workload identity is authenticated on the current lifecycle mutation endpoints, and it is not a live SCC↔CAYU E2E run.

### Current lifecycle API source finding reconfirmed

At PR #27's exact head:
- `create_app` accepts a host-injected `principal_resolver`.
- Copilot, execution dispatch and reconciliation routes resolve a principal and enforce their corresponding permissions.
- The `claim`, `claim-submission-recovery`, `submission-started` and `runtime-submission` branches do not resolve a workload principal before invoking the execution-governance store.
- Those branches pass `body["worker_id"]` directly to the store.
- `AuthenticatedPrincipal` remains the three-field provider-neutral contract: `principal_id`, `permissions`, `issuer`.

Therefore the worker-identity gap remains confirmed. A fencing token only constrains subsequent ownership transitions; it does not authenticate the actor obtaining the initial claim.

### Motor-binding dependency status

The exact PR #27 source files inspected include `api.py`, `identity.py`, `execution_governance.py`, `governance_resources.py` and `governed_dispatch.py`. No canonical Motor Registry implementation or import was found in those inspected files, and repository code search for `MotorRegistry` / `SCC_WORKLOAD_TOKEN_KEYS` returned no indexed matches.

This is a bounded source finding, not proof that no deployed external registry exists. Before implementing motor-bound workload authorization, identify the actual canonical binding store/service and its active/revoked semantics. Do not create a second motor registry or treat the signed `motor_id` claim as authoritative by itself.

### Integration decision

1. Keep PR #13 and SCC #15 as reference implementations only; do not merge either wholesale.
2. Keep CAYU 0.27.0 quarantined. SCC #15 changes a large `vendor/cayu/0.27.0/` tree and is not an acceptable integration unit.
3. Preserve the three-field `AuthenticatedPrincipal` contract unless a concrete current consumer requires a separately versioned extension.
4. Do not weaken the acceptance gate by implementing only HMAC signature checks while omitting canonical motor binding.
5. Do not alter the current single-authorization → dispatch-intent → fencing → deterministic CAYU task → receipt/reconciliation chain.
6. The next safe engineering action is to locate and verify the canonical motor-binding authority in the deployed/current SCC architecture. Once identified, adapt the HMAC verifier and client token generation into the current intent branch, protect all four lifecycle mutations, and add real HTTP tests for identity, permission, binding, expiry, replay and fencing.

### Updated status

| Requirement | Latest status |
|---|---|
| Development user identity provider | CI_PASS on PR #24 |
| Workload HMAC client design | Implemented only on legacy PR #13; not ported to current client |
| Workload HMAC verifier design | Exists on SCC PR #15, but includes quarantined CAYU 0.27.0 vendor changes |
| Compatible current-line worker verifier | NOT_IMPLEMENTED |
| Authenticated identity on all four lifecycle mutation routes | NOT_IMPLEMENTED |
| Canonical motor-binding authority in current PR #27 line | NOT_LOCATED |
| Real cross-process SCC↔CAYU HTTP E2E | NOT_RUN |
| Production activation | DISABLED |

No runtime code, secrets, production services, PR merge state or branch topology was changed by this audit.


### Candidate canonical motor-binding implementation located

The follow-up search located a concrete candidate in the separate legacy SCC repository's draft PR #15:
- File: `src/scc_core/motor_registry.py`
- Branch: `fix/scc-authenticated-workload-verifier-20261220`
- The module contains SCC-owned `execution_motors` and `motor_workload_bindings` tables, unique active issuer/subject binding, active/revoked states, append-only registry events, motor suspension/revocation, and `resolve()` / `assert_principal_binding()` checks.
- Its same module also contains `motor_dispatch_permits` and permit issue/consume operations. Those permit operations belong to the older dispatch-permit contract and must **not** be ported into the current intent/fencing protocol.

Revised disposition:
- Motor workload binding is no longer an unspecified design problem: there is an existing SCC implementation candidate to adapt.
- It is not yet canonical in SCC-CAYU PR #27 because the module and API wiring are absent from that branch.
- **ADAPT** the motor identity/binding lifecycle only (motor registration, workload binding, resolution, revocation/status and append-only audit), after removing all dispatch-permit behavior and integrating it with current SCC permissions and API conventions.
- Keep the current `AuthenticatedPrincipal` source contract backward-compatible. If motor binding must travel with verified principal context, add `motor_id: str | None = None` as a backward-compatible optional field, then require a non-empty verified binding for worker routes. The persisted registry remains authoritative; a token claim alone is never sufficient.
- Port the workload verifier separately, and adapt it to the current three-field-plus-optional-motor principal shape. Keep server-granted permissions in key configuration and retain durable one-time `jti` consumption.
- Add tests against the current `ExecutionAuthorization` / `DispatchIntent` store, not the legacy permit API.

This resolves the prior discovery question sufficiently to start a controlled port. It does **not** prove that the old SCC implementation can be copied without adaptation, nor that the current runtime is already provisioned with motor records.

## Follow-up: canonical motor registry located in SCC-CAYU PR #31 — 2026-12-23

This section supersedes the earlier statement that the only located motor-registry candidate was in the separate SCC PR #15. A current SCC-CAYU implementation was found in the parallel deployment/bootstrap line:

- Repository: `YvanCastilloQuezada/SCC-CAYU`
- PR: #31 — `feat(scc): add one-time governed motor bootstrap`
- Branch: `feat/scc-governed-motor-bootstrap-20261223`
- Head at inspection: `281b43ebaaa83c25730308bb380cce2ae257b802`
- File: `packages/scc_governance/src/scc_core/motor_registry.py`
- File blob inspected: `9aff43a44345b9c344d95ff4b6ed36519f4fd824`
- PR #31 is open/draft/unmerged and based on the SCC service-deployment branch, not on PR #27.

### What PR #31 contains

The inspected module provides:
- SCC-owned `execution_motors` and `motor_workload_bindings` tables;
- unique active issuer/subject binding;
- active, suspended and revoked motor states;
- binding resolution requiring both an active binding and active motor;
- binding revocation and motor status changes;
- append-only motor registry events;
- one-time transactional `bootstrap_motor_binding()`, guarded by an immutable singleton record.

The inspected PR #31 version does **not** contain `motor_dispatch_permits`, permit issue/consume methods, or an alternate dispatch authorization path. This is materially safer for the current single-authorization → DispatchIntent → fencing architecture than the older SCC PR #15 implementation.

### Important branch integration distinction

The motor registry exists in the repository, but it is not present in the PR #27 source branch inspected for this lifecycle line:
- `packages/scc_governance/src/scc_core/motor_registry.py` is absent at PR #27's branch head.
- `AuthenticatedPrincipal` in PR #27 still has only `principal_id`, `permissions`, and `issuer`.
- The four worker lifecycle mutations still pass body `worker_id` directly to the execution-governance store.
- The current OPC dispatch client still sends `worker_id` in JSON and does not send a workload HMAC token.

Therefore PR #31 resolves the discovery of an existing SCC-owned registry implementation, but it does not by itself close the worker-authentication gap in PR #27. It is a separate draft branch and must not be treated as already integrated into the #23–#28 dependency chain.

### Updated integration disposition

1. Treat PR #31's `MotorRegistry` as the canonical implementation candidate; do not recreate a second motor registry.
2. Do not copy the older SCC PR #15 registry or its permit code into SCC-CAYU.
3. Reconcile PR #31's motor-registry schema and lifecycle with the PR #29–#32 workload-identity/bootstrap line before porting anything into #23–#27.
4. Preserve the current provider-neutral three-field principal contract unless the integrated verifier requires a backward-compatible optional motor binding. The persisted registry, not a token claim, remains authoritative.
5. Adapt the workload verifier and client token generation to the current DispatchIntent endpoints; protect claim, recovery claim, submission-started and runtime-submission.
6. Keep one authorization and one intent. Do not add permits or a second approval/authorization record.
7. Prove missing/invalid/expired/replayed token denial, wrong subject/motor denial, inactive binding denial, valid worker lifecycle, stale-fence denial and fresh-token retry with stable intent/task identity.

### Current status after this discovery

| Requirement | Status |
|---|---|
| SCC-owned motor registry implementation | IMPLEMENTED IN PR #31 DRAFT |
| Registry present in PR #27 lifecycle branch | NOT INTEGRATED |
| Workload identity enforced on four PR #27 lifecycle mutations | NOT IMPLEMENTED |
| Current OPC client sends workload token on those mutations | NOT IMPLEMENTED |
| Joint SCC↔CAYU dispatch/recovery/receipt/reconciliation E2E | NOT RUN |
| Production activation | DISABLED |

No code was changed in PR #27 or PR #31 during this follow-up. The only change in this section is the evidence record, to prevent the team from rebuilding a registry that already exists in the repository.

## Follow-up: workload identity integrated into current intent branch by PR #29 — 2026-12-23

This section supersedes the earlier status rows that marked the current worker verifier, lifecycle authentication and client token transport as not implemented. Those findings were accurate for PR #27 alone. PR #29 extends PR #27 directly and implements the missing source integration.

### Exact implementation inspected

- PR: #29 — `feat(scc): add workload identity registry`
- Branch: `feat/scc-workload-identity-registry-20261223`
- Head: `532adfdbf638cb1fba3ca67a9c509f8064ef23ec`
- Base: `feat/scc-governance-resource-revisions-20261223` (PR #27 head)
- PR state: open/draft/unmerged.
- CI run: `51381733697`; all three jobs completed successfully:
  - `scc_governance`
  - `cayu-app`
  - `opc_agents`

Files inspected:
- `packages/scc_governance/src/scc_core/api.py`
- `packages/scc_governance/src/scc_core/identity.py`
- `packages/scc_governance/src/scc_core/motor_registry.py`
- `packages/scc_governance/src/scc_core/workload_auth.py`
- `packages/opc_agents/src/opc_agents/scc_dispatch.py`
- `packages/scc_governance/tests/test_scc_workload_api.py`
- `packages/opc_agents/tests/test_scc_dispatch_workload_identity.py`
- `docs/SCC-WORKLOAD-IDENTITY.md`

### What PR #29 closes at source and test level

1. The provider-neutral `AuthenticatedPrincipal` remains backward-compatible and adds optional `motor_id`.
2. `WorkloadTokenVerifier` validates HMAC-SHA256 tokens, configured key ID, issuer, subject, audience, motor claim, issued/expiry times and maximum lifetime; it consumes `jti` once in the canonical SCC SQLite database.
3. Workload key configuration supplies identity and permissions server-side; token claims cannot grant permissions.
4. The API selects a dedicated workload resolver for exactly the four worker lifecycle mutation routes. It does not replace the human/service principal resolver used for dispatch authorization and reconciliation.
5. Each worker route verifies the active issuer/subject-to-motor binding through the SCC `MotorRegistry`, then requires `execution:worker`.
6. SCC derives the fencing owner from the verified issuer + principal ID. The four worker request bodies no longer accept `worker_id`.
7. The OPC client signs a fresh short-lived token for every worker mutation, sends `X-SCC-Workload-Token`, retains the separate service bearer, and omits caller-provided `worker_id`.
8. The current registry does not introduce `motor_dispatch_permits` or a second authorization mechanism.

### What the tests prove — and do not prove

The new HTTP-boundary tests prove:
- missing workload credentials are denied on all four worker routes;
- a configured development resolver cannot bypass the HMAC verifier;
- valid credentials pass authentication and reach the missing-intent lookup (404);
- body-supplied `worker_id` is rejected;
- replay of the same `jti` is denied;
- workload keys do not replace the human execution resolver.

The client tests prove:
- fresh tokens are generated for each worker mutation;
- the workload header is sent alongside the service bearer;
- the request body omits `worker_id`;
- missing or partial workload configuration fails closed.

Important limitation: the positive HTTP test uses a deliberately nonexistent intent and expects 404. It proves the authenticated route boundary is reached, but it does not yet prove a successful claim, recovery, submission transition or runtime-submission against an existing intent. The test runtime is also a no-op that rejects submission/inspection. Thus PR #29 closes the previously identified source-level authentication gap, but it does not constitute a live SCC↔CAYU E2E acceptance run.

### Motor registry relationship to PR #31

PR #29 also adds `motor_registry.py` directly to the #23–#27 branch chain. This is the registry implementation required by the current lifecycle integration. PR #31 is a separate bootstrap/deployment branch that also contains a Motor Registry and one-time bootstrap. Do not create or retain two registries.

The next reconciliation must compare the PR #29 registry with PR #31's bootstrap version and retain one canonical implementation. Preserve the useful invariant from PR #31 — one-time atomic bootstrap — only if it is not already represented by the current canonical bootstrap path. Do not transplant duplicate schema, registry tables or audit streams.

### Updated evidence status

| Requirement | Status after PR #29 |
|---|---|
| HMAC workload verifier in current intent branch | IMPLEMENTED; CI_PASS |
| Active motor binding enforcement on four worker routes | IMPLEMENTED; CI_PASS |
| Worker permission enforcement | IMPLEMENTED; CI_PASS |
| Server-derived worker identity; body worker_id rejected | IMPLEMENTED; CI_PASS |
| One-time JTI replay protection | IMPLEMENTED; CI_PASS |
| Current OPC client workload-token transport | IMPLEMENTED; CI_PASS |
| Successful claim on an existing intent using HMAC identity | NOT YET PROVEN BY THE NEW TEST |
| Successful fenced submission and runtime-submission | NOT YET PROVEN BY THE NEW TEST |
| Real cross-process SCC↔CAYU dispatch/recovery/receipt/reconciliation | NOT RUN |
| Production launcher, protected secrets and motor provisioning | NOT QUALIFIED |

### Next engineering action

Do not reopen or reimplement workload identity. Continue from PR #29's current implementation:
1. Reconcile its MotorRegistry with PR #31's one-time bootstrap implementation and select one canonical code path.
2. Add positive HTTP tests using a real, existing dispatch intent and a correctly authenticated workload, proving claim and fenced lifecycle transitions; retain negative identity, permission, binding, expiry and replay tests.
3. Confirm fresh-token retries preserve the same intent and deterministic CAYU task identity without duplicating authorization.
4. Then run the controlled cross-process SCC↔CAYU 0.28.0 dispatch, restart/recovery, receipt and reconciliation acceptance scenario.

No PR was merged, no production launcher was enabled and no secrets were provisioned by this follow-up.


## Phase 2 — technical reconciliation of PR #23–#28 (2026-12-23)

This supplement records a live GitHub comparison of the six draft PRs. It does not merge, close, retarget or rewrite any branch.

### Verified PR graph and CI

| PR | Head | Base | CI at inspected head |
|---|---|---|---|
| #23 | `c942a0208b4a31e010d900104bb7fc2d84b9e244` | `feat/scc-lifecycle-context-assembler-20261223` | SUCCESS |
| #24 | `d8a811667c3e9a315b42a4d03d506bf6d1209906` | PR #23 branch | SUCCESS |
| #25 | `51551e212a537db5d85a6b261e395a253b07797d` | PR #24 branch | SUCCESS |
| #26 | `13bf1a2efb5c7a4eff3aabd7fc143970464ea8db` | PR #25 branch | SUCCESS |
| #27 | `a46c2c79d5a5acf0de1913037c2e63190311768b` | PR #26 branch | SUCCESS |
| #28 | `228d2626a7f6e5602677d338b7f7abd197b4acc4` | PR #27 branch | SUCCESS |

All six PRs were open, draft and unmerged when inspected. Their CI runs completed successfully at the exact head commits above. CI success is component/branch qualification only; it is not live cross-process SCC↔CAYU acceptance.

### Confirmed dependency drift: PR #27 versus PR #26

A live branch-to-branch comparison of:
- base: `feat/scc-governance-decision-service-20261223` at `13bf1a2efb5c7a4eff3aabd7fc143970464ea8db`;
- head: `feat/scc-governance-resource-revisions-20261223` at `a46c2c79d5a5acf0de1913037c2e63190311768b`;

returned `status=diverged`, `ahead_by=3`, `behind_by=7`, with merge base `4232b94b71de0ccce59934657a369d3d605d2175`.

The seven commits on the current PR #26 branch after that merge base harden governance-decision retry semantics and duplicate-revocation handling. PR #27's three commits add the resource revision registry. The PR #27 head therefore does not contain those seven later PR #26 commits. GitHub's `mergeable=true` metadata does not remove this dependency drift.

**Disposition:** PR #27 must be synchronized onto the current PR #26 head before the stack is considered coherent. Preserve all seven PR #26 commits and all three unique PR #27 commits. Rerun the complete PR #27 CI after synchronization. PR #28 must continue to target the synchronized PR #27 head. Do not merge or close any PR as part of this synchronization.

### File-overlap and responsibility assessment

- PR #23 changes the existing SCC lifecycle/API and audit-store path to bind OPC preparation evidence to the canonical lifecycle context. It explicitly reuses the existing Agent Selector, Prompt Director and SQLite audit store; do not create parallel components.
- PR #24 adds a development-only identity adapter. It is not a production identity provider and must remain explicitly gated to development.
- PR #25 adds the append-only governance-decision persistence primitive to the existing `SQLiteStore`.
- PR #26 extends that same store and adds an application service with injected resource and authorization resolvers. Its overlap with PR #25 in `store.py` and the decision-store tests is sequential extension, not by itself evidence of duplicate databases or duplicate decision stores.
- PR #27 adds a separate immutable resource-revision module using the same canonical SCC SQLite database. It is distinct from decision persistence by responsibility, but its necessity/consumer integration still requires a comparison against the already implemented canonical project-profile and preparation-governance mechanisms. Do not retain it solely because its tests pass.
- PR #28 is an evidence document, not a runtime implementation.

### Phase 2 disposition

| PR | Disposition |
|---|---|
| #23 | RETAIN AS GOVERNED PREPARATION EXTENSION; verify its adapter/provider boundary and controlled-host integration later. |
| #24 | RETAIN AS DEVELOPMENT-ONLY ADAPTER; never treat as production identity. |
| #25 | RETAIN AS APPEND-ONLY DECISION PERSISTENCE FOUNDATION, subject to the canonical-store check. |
| #26 | RETAIN; preserve the later retry/idempotency and duplicate-revocation fixes. |
| #27 | HOLD FOR STACK SYNCHRONIZATION AND DUPLICATION REVIEW; do not merge in its current diverged state. |
| #28 | RETAIN AS EVIDENCE LEDGER; keep status claims scoped to their exact source, commit and test evidence. |

No evidence in this review authorizes a second database, approval endpoint, permission grant, identity provider for production, second execution authorization, alternate dispatch path or productive activation. The user's already-implemented lifecycle components and consolidated implementation matrix are not reopened as implementation tasks.

### Next safe engineering operation

Create a synchronized successor to PR #27 from the current PR #26 head, replaying only PR #27's three unique resource-registry commits (or applying their exact three-file change set), then run all governance tests and the full repository CI. Keep the original PR #27 branch intact until the successor is verified. After that, compare the resource registry against the canonical mechanisms and decide KEEP, ADAPT or DROP based on actual schema, digest, revision, approval, audit and consumer equivalence.

## Phase 2 follow-up — synchronized resource foundation hardening (2026-12-23)

### PR #34 CI and code review findings

The initial synchronized PR #34 commit `3d87419d038126164e27af0bb03f4a8efc79764b` completed the repository Tests workflow successfully. All three jobs passed:
- `opc_agents`: unit and adapter tests;
- `cayu-app`: tests, `cayu check`, and OPC ArtifactStore adapter tests on CAYU 0.28.0;
- `scc_governance`: complete SCC governance test suite.

Code review of `GovernanceResourceStore` found that it opened a fresh SQLite connection for each operation but did not reject `:memory:`. Plain SQLite in-memory databases are connection-local, so this configuration could initialize one empty database and then fail to find the canonical `projects` table on the next connection. The store now explicitly requires a file-backed canonical database.

The resource-store tests were strengthened to verify:
- rejection of the unsupported in-memory configuration;
- correlation of the immutable revision with its audit event and exact digest;
- read-back detection of a persisted digest mismatch.

Commits added to the PR #34 branch after its initial CI pass:
- `5581f734a37027a75260ff13927f9c6f4a5fd9af` — reject in-memory resource registry;
- `f9aec66c2c430d76645bf054e13e93f599ab13c7` — add storage, audit-correlation and integrity tests;
- `9a99fe83b2d85fe88e6ccd9d5881e2fac992b0ce` — update D3-D status against the implemented service/store foundations.

The above commits change the PR head; the initial CI result does not validate this later head. A fresh CI run on the final PR #34 head is required.

### Canonical responsibility reconciliation

The repository has four distinct records, not four competing stores:
1. `GovernanceResourceStore`: immutable profile/bundle content revisions.
2. `SQLiteStore.governance_decisions` + `GovernanceDecisionService`: authenticated, policy-injected decisions over exact resource revision/digest.
3. `record_lifecycle_preparation` / `get_lifecycle_preparation`: idempotent evidence for one lifecycle preparation attempt, initially pending SCC approval.
4. Existing execution authorization: separate authority over one exact governed execution.

The lifecycle preparation evidence is not a profile registry. The resource registry is not an approval store. Approval is not execution authorization. Do not merge these responsibilities or create parallel copies.

### Corrected status of D3-D

The earlier D3-D audit correctly identified missing decision/approval capability at its audit point in time. The current PR #26/#34 stack now implements the internal append-only decision persistence, policy-injected application service and resource-revision persistence. The D3-D contract has been updated to distinguish that implementation from what remains unimplemented.

Still not present/verified:
- a production trusted issuer/verifier and reviewed claim-to-permission mapping;
- an authenticated HTTP approval route composed with `GovernanceDecisionService`;
- complete domain schemas and field provenance for project profiles and preparation bundles;
- the read-only OPC provider that verifies exact approved revisions, revocation, expiry and every referenced artifact;
- controlled-host read-back and end-to-end acceptance.

No approval endpoint or production path is enabled by this follow-up.

### Additional audit-stream isolation correction

A further code review found that the resource revision audit event originally used only `resource_id` as its aggregate ID. Because resource IDs are only unique within project and resource type, two distinct resources could be mixed into the same audit aggregate. The event aggregate key is now the unambiguous canonical JSON tuple:

`[project_id, resource_type, resource_id]`

A regression test verifies the exact aggregate key. This does not create a new audit subsystem; it uses the existing SCC `audit_events` table.

Additional PR #34 commits:
- `7841e8f3ba908c99bdc2935c7d466d31fd67b597` — scope resource audit streams by project and type;
- `6270da86b107b15bb551cda75122a643430570df` — encode the aggregate key unambiguously;
- `ab84c1887e4b62b110ed67ab205dbb11cd53093c` — cover project-scoped aggregate key in tests;
- `01d460ae3baae4e5c854b5e781ef24370aeba5c8` — assert the unambiguous JSON aggregate key.

The latest PR #34 head at this evidence update is `01d460ae3baae4e5c854b5e781ef24370aeba5c8`. The initial CI pass applies only to the initial synchronized commit. No CI result has yet been observed for this latest head; acceptance remains blocked until a fresh run completes successfully.

## Phase 2 — dependency graph closure and evidence-ledger successor

A fresh GitHub compare of each adjacent branch confirms the active dependency chain is now linear, with zero commits behind at every edge:

| Parent | Successor | Compare |
|---|---|---|
| PR #23 — lifecycle preparation binding | PR #24 — development identity provider | 22 ahead / 0 behind |
| PR #24 — development identity provider | PR #25 — resource decision persistence | 5 ahead / 0 behind |
| PR #25 — resource decision persistence | PR #26 — governance decision service | 11 ahead / 0 behind |
| PR #26 — governance decision service | PR #34 — synchronized resource revisions | 9 ahead / 0 behind |
| PR #34 — synchronized resource revisions | PR #35 — E2E evidence ledger | Fast-forward only; 0 behind |

The original PR #27 is preserved as historical evidence and remains open/draft; its head is still seven commits behind the current PR #26 branch and must not be merged. PR #34 is its synchronized successor and retains the three unique resource-revision files while preserving the complete current PR #26 history.

The original PR #28 is also preserved as historical evidence. Its evidence ledger has been carried forward to PR #35, which is based directly on PR #34 and changes only the E2E evidence document. PR #35 has a clean linear comparison: fast-forward only, zero commits behind, and one file changed.

### Current CI status

Workflow run #755 (`Tests`) completed with `success` for code/test commit `01d460ae3baae4e5c854b5e781ef24370aeba5c8`. All three jobs passed:
- `opc_agents`;
- `cayu-app`, including `cayu check`, pytest and OPC ArtifactStore adapter tests;
- `scc_governance`, including the complete governance suite.

The only PR #34 commit after that tested code commit is the D3-D documentation correction `a16c1711c0a70751e7d58273ad3a2685f66fcddc`; no runtime code changed after the tested commit. PR #34 remains open and draft.

PR #35 is documentation-only, open and draft. No PR was merged, no branch was deleted, no productive approval endpoint was exposed, and no production execution was enabled.

## Phase 3 readiness — cross-process SCC/CAYU acceptance boundary

A source-level inspection of the governed dispatch and worker paths confirms that the implementation contains the required control primitives:

- SCC `ExecutionGovernanceStore`: one authorization bound to project, published plan, task, principal, request digest, limits and expiry; one idempotent dispatch intent; worker claims, leases and fencing tokens; explicit ambiguous-submission and reconciliation states.
- SCC `GovernedDispatchCoordinator`: durable link between SCC operation, dispatch intent, project, idempotency key and request digest; recovery reuses the same operation identity and checks CAYU's receipt.
- CAYU `opportunity_worker.py`: the native CAYU task worker verifies SCC authorization before workflow execution and writes the verified authorization, dispatch intent, runtime task ID, project, plan, SCC task, request digest and policy version into the durable task result.
- CAYU worker contract: artifact readback checks task/project/plan/SCC task/request/authorization/dispatch-intent/digest/ArtifactStore identity, filename, content type and SHA-256; SCC independently verifies the returned artifact digest.
- `SCCAuthorizationAdapter`: read-only HTTP client verifies the exact authorization and submitted dispatch intent, including scope, digest, runtime identity and fail-closed behavior.

### Test evidence limitation

The existing tests establish important unit and adapter properties, but the inspected tests are not a true cross-process acceptance run:
- `test_scc_governed_dispatch.py` uses in-process `CountingRuntime` and `LostAcknowledgementRuntime` fakes.
- `test_opportunity_worker.py` uses `FakeAuthorizationAdapter` and `FakeWorkflow`.
- `test_scc_authorization.py` tests the HTTP client through mocked `urlopen`.
- The governance/reconciliation worker tests exercise the in-process stores and adapters.

Therefore the green CI does not prove that separately running SCC API, SCC dispatch worker, CAYU API, and native CAYU worker complete the full handshake against durable databases and real HTTP boundaries. This is the next acceptance gap, not a reason to rebuild the existing primitives.

### Phase 3 acceptance run required

Run one isolated, non-production integration environment with:
1. A file-backed canonical SCC database and a separate file-backed CAYU database.
2. SCC API and its governed dispatch/reconciliation workers as independent processes.
3. CAYU 0.28.0 API and its native task worker as independent processes.
4. A single published plan/task and one exact approved execution authorization; the dispatch must consume that authorization, not mint a second one.
5. One idempotency key and one request digest carried unchanged through the SCC operation, dispatch intent, CAYU task input and durable CAYU result.
6. Readback of the exact CAYU receipt/artifact and independent SHA-256 verification by SCC.
7. Forced failure cases: lost dispatch acknowledgement, worker restart, expired claim/fencing-token replacement, SCC unavailable before execution, CAYU unavailable during submission, stale/revoked authorization and altered digest.
8. Database readback proving one authorization, one dispatch intent, one CAYU task identity, exact executor identity, and complete terminal/reconciliation evidence.

The run must capture process IDs/roles, HTTP request correlation, database row counts, event sequence, authorization ID, intent ID, CAYU task ID, request/snapshot digest, executor identity, fencing token and final receipt digest. Secrets must be redacted. It must not use production credentials or enable external side effects.

**Current disposition:** the code architecture is ready for a controlled cross-process test harness, but end-to-end acceptance remains NOT PROVEN until that run and its failure injections pass. Preserve the existing implementation; do not introduce a second worker, queue, dispatcher, authorization, database or audit store.

### Phase 3 correction — active CAYU HTTP dispatcher confirmed

A follow-up comparison against the canonical E2E route document and the active CAYU tree narrows the gap further. The dispatcher and HTTP entrypoint already exist; they must not be recreated.

Verified implementation:
- `cayu-app/integrations/http/__init__.py`: active POST `/app/internal/scc/opportunity-evaluations` authenticates the machine token and invokes `submit_opportunity_evaluation()` using the real `SCCDispatchClient`.
- The same router exposes task readback and artifact readback endpoints with receipt, task identity, authorization, intent, digest and SHA-256 checks.
- `cayu-app/operations/opportunity_dispatch.py`: deterministic task ID `scc-opportunity-{intent_id}`; registers the runtime identity with SCC before publishing the task to CAYU workers; recovers the same task instead of creating another.
- `cayu-app/operations/opportunity_worker.py`: native CAYU worker verifies the submitted intent through the read-only SCC authorization adapter and persists the correlated result/receipt.
- The historical `run_cayu_http_server.py` remains excluded and must not be revived.

Existing test coverage is still not the complete E2E:
- `cayu-app/tests/test_opportunity_dispatch.py`: five tests, using fake dispatch client/app/task store.
- `cayu-app/tests/test_opportunity_worker.py`: fake authorization adapter and workflow.
- `cayu-app/tests/test_web_app.py`: real FastAPI router with TestClient for GET readback/artifact checks, but in-memory task store and simulated task; no POST dispatch through real SCC.
- No inspected test invokes the active CAYU POST route against an independent SCC HTTP process and then runs the native CAYU worker against persistent temporary stores.

The remaining test task is therefore precisely bounded: two independent processes, real SCC deployment API, real CAYU 0.28.0 router and task store, real `SCCDispatchClient`, real `submit_opportunity_evaluation`, real native worker, real `SCCAuthorizationAdapter`, durable receipt and artifact readback. Only external model inference may be deterministic/stubbed.

### Snapshot-binding question to verify, not assume

The active execution-governance, governed-dispatch and CAYU opportunity files inspected in this pass contain `request_digest`, project/plan/task IDs, authorization ID and dispatch-intent ID, but no explicit `snapshot_id` or `snapshot_digest` field. The canonical E2E acceptance contract describes authorization for one operation/Snapshot. The harness must determine whether the exact Snapshot is already represented by an immutable request/plan artifact and its digest, or whether the canonical dispatch contract needs an explicit Snapshot reference. Do not silently equate a plan ID or generic request digest with a Snapshot identity without proving that equivalence.

This is a contract-verification gate, not permission to create a second authorization or an alternate dispatch path.

## Phase 3 follow-up — workload identity/deployment stack synchronized

The PR #29–#32 chain was also based on the obsolete PR #27 branch. Its branches were compared:
- PR #29 → PR #30: diverged; PR #30 was 8 commits behind the current PR #29 head.
- PR #30 → PR #31: linear, 7 commits ahead / 0 behind.
- PR #31 → PR #32: linear, 11 commits ahead / 0 behind.

The bootstrap implementation had already been partially ported from PR #31 into PR #29. The final PR #32 source tree contains the remaining bootstrap/deployment updates; the synchronized successor carries that final implementation once, rather than adding a second MotorRegistry or bootstrap service.

### PR #36 — synchronized successor

[PR #36](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/36) was created on top of PR #34:
- branch: feat/scc-workload-identity-stack-sync-20261223;
- source snapshot: PR #32 head c2c074ec6a0e898d0ff60eb5457513e7145121a5;
- head code commit: bb0601d116f6ac862697e7616e80dd2eff58cbdc;
- 23 files carried forward from the PR #29–#32 line;
- Fast-forward only / 0 commits behind PR #34;
- resource-revision source, tests and D3-D contract were verified byte-identical to PR #34 after the transfer.

The original PR #29–#32 remain open/draft and unchanged as historical records. They must not be merged on top of the old PR #27 ancestry.

### PR #36 CI

Workflow Tests #766 completed with SUCCESS for commit bb0601d116f6ac862697e7616e80dd2eff58cbdc. All four jobs passed:
- CAYU app: cayu check, pytest and OPC ArtifactStore adapter tests;
- SCC governance: complete suite;
- SCC container: image build and isolated liveness smoke;
- OPC agents: unit and adapter tests.

The only later PR #36 commit is documentation-only: accc31eaf09fe49acd5407a1960e2adf389ec388.

### Exact boundary of the E2E proof

The PR #32 cross-process test proves SCC HTTP/HMAC workload authentication in a separate SCC process, including invalid-token and JTI replay rejection. It does not execute the CAYU POST dispatcher, native worker, durable receipt or cross-service recovery. The new PR #36 synchronizes this capability but does not change that proof boundary.

The source files inspected for execution governance and CAYU opportunity dispatch contain request_digest, project/plan/task IDs, authorization ID and dispatch-intent ID, but no explicit snapshot_id or snapshot_digest. The exact immutable Snapshot represented by the request must be identified and cryptographically bound before claiming the one-authorization-for-one-Snapshot requirement is satisfied. Do not assume plan ID or a generic request digest is an equivalent Snapshot identifier.

**Current phase 3 status:** infrastructure and CI are synchronized/green; full SCC HTTP → CAYU HTTP → native worker → receipt/readback cross-process execution remains NOT PROVEN. The next implementation must add only the missing test harness and any narrowly demonstrated Snapshot binding, using the active entrypoints and stores already present.
