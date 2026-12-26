# SCC–CAYU operational dispatch contract review

**Review date:** 2026-12-20  
**Purpose:** Verify the operational dispatch boundary against the current SCC pull-request implementation and the CAYU adapter on PR #7.  
**Scope:** Read-only source review; no live service calls, tests, deployment, or branch merges.

## 1. Source revisions reviewed

| Repository | Source | Revision / status |
|---|---|---|
| `YvanCastilloQuezada/SCC` | PR #14, `src/scc_core/api.py` | `77a222bcd01214ed6ae7c3b579755cf0fd5ae9de`; open, not mergeable at review |
| SCC | PR #14, `src/scc_core/execution_governance.py` | `b319e1015789d6780cbe8fbfb6440338db7886a3` |
| SCC | PR #14, `src/scc_core/governed_dispatch.py` | `ada740b790ca64e0a2d6b12032559d44a5d1fc08` |
| SCC | PR #14, `docs/SCC_HTTP_API.md` | `d06c70beef59be96976185814c19f193a01c557e` |
| SCC | PR #13 | Open, mergeable; exposes authorization and fenced dispatch-intent APIs |
| `YvanCastilloQuezada/SCC-CAYU` | PR #7, CAYU dispatch adapter | branch `integration/scc-cayu-governed-dispatch-20261219` |
| SCC-CAYU | PR #7, `opportunity_dispatch.py` | `72edea5641423464c6e91f3c68026cb6afc5ce33` |
| SCC-CAYU | PR #7, `opportunity_worker.py` | `8e4d1a27ac098fbf8351d48d9ba6aeec2ea4d780` |
| SCC-CAYU | PR #7, `scc_authorization.py` | `2a6dba7a2d072eb0125156a928c76556bd704239` |

PR #14 is the most recent inspected SCC implementation, but its branch is not mergeable. PR #13 is mergeable but must be checked for semantic parity before treating it as the deployable API. Neither PR is merged. PR #14 includes broad changes and a vendored CAYU 0.27.0 tree; that is not evidence of compatibility with the target CAYU 0.28.0 deployment.

## 2. Confirmed route and payload compatibility

The SCC PR #14 API implements these routes:

| Method | Route | Consumer |
|---|---|---|
| GET | `/v1/execution-authorizations/{authorization_id}` | CAYU read-only authorization adapter |
| GET | `/v1/execution-dispatch-intents/{intent_id}` | CAYU read-only authorization adapter |
| POST | `/v1/execution-dispatch-intents/{intent_id}/claim` | SCC dispatch coordinator / trusted CAYU submission client |
| POST | `/v1/execution-dispatch-intents/{intent_id}/claim-submission-recovery` | recovery client |
| POST | `/v1/execution-dispatch-intents/{intent_id}/submission-started` | submission client |
| POST | `/v1/execution-dispatch-intents/{intent_id}/runtime-submission` | submission client |
| POST | `/v1/execution-dispatch-intents/{intent_id}/dispatch` | SCC-to-CAYU adapter |

The read projections expose the fields consumed by PR #7's `SCCAuthorizationAdapter`: authorization ID, project/plan/task scope, ALLOW decision, policy version, limits, request digest, expiry/revocation; and intent ID, authorization ID, scope, digest, state, runtime name and runtime execution ID.

The CAYU request digest uses the same six business fields as SCC's `opportunity_request_digest`: `project_id`, `plan_id`, `scc_task_id`, `request_id`, `idea`, `context`. Transport and runtime identity fields are excluded. Both implementations use sorted compact UTF-8 JSON, preserve Unicode and reject non-finite numbers.

The SCC dispatch route accepts exactly the eight documented business/authorization fields and supplies the path intent ID as `dispatch_intent_ref`. It expects CAYU to return the same intent reference, a non-empty runtime task ID and status `SUBMITTED`.

## 3. Critical authentication integration gap

The API source has two different authentication paths:

- Every request first requires the shared SCC service bearer token.
- Mutating execution/dispatch routes additionally pass through `_requires_execution_principal`. They require a configured `principal_resolver` to return an `AuthenticatedPrincipal` carrying `execution:dispatch`.

The read-only GET routes used by `SCCAuthorizationAdapter` are service-bearer-only. The mutating claim/recovery/submission routes are not.

The current CAYU adapter configuration documents `SCC_API_BASE_URL`, `SCC_API_BEARER_TOKEN`, timeout and optional internal HTTP. Those settings satisfy the bearer-token layer but do not, by themselves, provide the SCC API's trusted principal resolver or the `execution:dispatch` permission. Therefore the read-only verification path is contract-compatible, but the CAYU-to-SCC mutation path is not proven deployable from the current configuration.

**Required resolution before integration:** define how the CAYU workload is authenticated into SCC's trusted principal boundary. Preferred direction: a workload identity verified by SCC middleware, mapped to a narrowly scoped principal with `execution:dispatch` only for the intended motor/operations. Do not solve this by trusting a request header, task field, caller-supplied principal ID, or by removing the principal check. If a short-term shared-token machine identity is retained, SCC must explicitly bind that credential to a server-side principal through trusted middleware and document rotation/revocation; the token alone must not imply a human identity.

## 4. Dispatch lifecycle and idempotency

The SCC store persists authorization and dispatch intent, including claim owner, expiry, fencing token, attempt count, runtime identity and state. The state machine includes PREPARED, CLAIMED, SUBMISSION_STARTED, SUBMITTED, UNKNOWN, RECONCILING and terminal states.

CAYU's dispatch adapter follows the intended order:

1. Recompute and compare the business request digest.
2. Read and validate SCC intent scope.
3. Claim the intent or claim submission recovery using SCC's lease/fencing protocol.
4. Mark submission started.
5. Persist the deterministic CAYU task identity in SCC as SUBMITTED.
6. Only then create or recover the exact same CAYU task ID and immutable input.

This ordering prevents CAYU workers from seeing a newly created task before SCC records the runtime identity. On ambiguous creation, recovery must inspect the same deterministic task ID and reject any type/input mismatch. A different task ID must never be generated for the same intent.

The read-only workflow adapter then verifies that the task's request digest, authorization and submitted intent match before model inference. SCC remains the authority; CAYU stores and executes its native task.

## 5. Additional correctness issues to close

1. **Limits enforcement:** the adapter returns SCC limits, but the reviewed workflow's run options must be checked to prove `max_tokens`, concurrency, wall-time and other granted limits actually constrain CAYU/model execution. Merely returning limits is not enforcement.
2. **Dispatch endpoint idempotency:** SCC's dispatch endpoint must preserve the same intent and runtime identity across client retries and lost HTTP responses. Test the case where CAYU submitted successfully but SCC's HTTP response was lost.
3. **State reconciliation:** a SUBMITTED intent with a missing task must be treated as an integrity/recovery condition, not silently recreated unless the documented exact-ID recovery protocol permits it. SUCCEEDED with a missing CAYU task must fail closed.
4. **Credential boundary:** the CAYU worker must not obtain SCC credentials from task input, model output, ECC files, or workspace files. Credentials must be injected by the process supervisor/secret provider.
5. **API branch qualification:** PR #14 is not mergeable. Do not base deployment on it until its conflicts are resolved and the relevant PR #13/14 behavior is reconciled and tested.
6. **Version compatibility:** SCC PR #14 vendors CAYU 0.27.0 in its tree. The target runtime is CAYU 0.28.0. The API transport may be version-independent, but the runtime adapter must be qualified against the actual 0.28.0 public task API.

## 6. Required acceptance tests

- Read authorization and intent with the service credential; verify exact field projection and 404 behavior.
- Reject missing/invalid workload principal on every mutating execution route.
- Accept only the intended SCC workload principal with `execution:dispatch`; reject a principal lacking the scope.
- Reject wrong project, plan, task, authorization, intent, digest, runtime name and runtime execution ID.
- Reject revoked, expired, DENY and REQUIRES_APPROVAL authorizations.
- Reject stale worker IDs, stale fencing tokens, expired claims and replayed transitions.
- Simulate a crash after SUBMISSION_STARTED, after SCC records runtime identity, and after CAYU task creation but before the HTTP response.
- Verify retries use the exact deterministic task ID and immutable input.
- Prove SCC execution limits are enforced by CAYU and the model invocation layer.
- Prove a failed SCC lookup blocks model inference.
- Verify CAYU publishes the immutable dossier/artifact reference and SCC independently verifies the digest before acceptance.

## 7. Integration decision

Do not copy SCC authorization or dispatch stores into SCC-CAYU. SCC owns authorization, intent, policy, identity mapping, budget and acceptance. CAYU owns its native task queue, worker lease, workflow journal and execution state. SCC-CAYU should contain only the narrow transport/client and CAYU adapter required to connect those systems.

Do not merge PR #7, #8, #9 or SCC PR #12/#13/#14 as-is. Resolve the authentication integration gap and qualify the real SCC API branch first. The ECC sandbox-test authorization remains a separate authorization domain and must not be routed through opportunity execution permissions.

## 8. Evidence boundary

This review is based on GitHub source contents at the revisions listed above. It does not establish that any SCC endpoint is running, that the CAYU service route is deployed, that credentials are configured, or that end-to-end requests succeed. No tests or live service calls were executed.

## 9. Follow-up comparison: SCC PR #12 vs #13 (2026-12-20)

A direct source inspection of the two mergeable candidate branches changes the earlier comparison:

- PR #12 `src/scc_core/api.py` at head `2bed8246b5a5572e7b7d825df681cbb90ab7416a` exposes the canonical API but does not apply the later trusted-principal gate to the opportunity dispatch route. Do not treat it as security-equivalent to PR #13.
- PR #13 `src/scc_core/api.py` at head `228a9d3155cb0841551dd15b3494f295f4934890` requires the injected `principal_resolver` to return `AuthenticatedPrincipal` with `execution:dispatch` for dispatch and `execution:reconcile` for reconciliation.
- PR #13 `identity.py` blob `26f38cc57c60325f562abd365c6e5bca06f63dcc` explicitly says the type does not authenticate credentials. Its `principal_resolver` is an integration hook; the trusted verifier/middleware and production composition are not implemented by this abstraction.
- PR #13's API gate does not cover the mutating intent lifecycle routes `claim`, `claim-submission-recovery`, `submission-started` and `runtime-submission`. These remain protected only by the shared bearer check in the reviewed branch. The request's `worker_id` must not be treated as authenticated identity.

Accordingly, PR #13 is the stronger reference for principal-gated dispatch/reconciliation, but it still requires production identity middleware and route-level protection for lifecycle mutations. This does not invalidate the earlier PR #14 finding; it adds a more precise comparison of the candidate branches. Do not weaken PR #13's dispatch principal gate to accommodate the current CAYU bearer-only client.

The required target is motor-specific workload identity:
- Motor 1 CAYU/OpenCode/ECC;
- Motor 2 OpenCode/ECC;
- ECC sandbox runner, in a separate authorization domain.

SCC must derive these principals from verified credentials and a server-side registration/mapping. Separate credentials, permissions, revocation and audit subjects are required. Operational dispatch permission must not authorize ECC sandbox execution.

The detailed target flow and acceptance tests are in `docs/architecture/SCC_WORKLOAD_IDENTITY_AND_MOTOR_BINDING.md`. This remains a design contract; no production identity provider, middleware, credential rotation or runtime tests are claimed.

## 10. Confirmed lifecycle authorization defect in SCC PR #13

A line-level inspection of PR #13 `src/scc_core/api.py` (blob `145066bcc74e9e34e79c9fe18fdc25d7fb564957`) and `tests/test_scc_api.py` (blob `830bf8b29d7ed8da2cd8a61f0b5d759d16cc679a`) confirms a concrete defect beyond the missing production verifier:

- The WSGI principal gate applies to dispatch/reconcile, but not to `claim`, `claim-submission-recovery`, `submission-started` or `runtime-submission`.
- These routes mutate the durable dispatch-intent state using `worker_id` and fencing data supplied in the request body.
- The governance store checks claim-owner equality, fencing and lease state, but those checks do not authenticate the HTTP caller.
- The existing lifecycle test uses the default app without a principal resolver and successfully claims, starts and records a submission using the caller-supplied `cayu-bridge-1` worker ID. It only rejects a different worker string. This demonstrates that the current tests do not prove workload identity for these mutations.
- The existing invalid-bearer test checks only a bad bearer token; it does not test impersonation by a bearer-authenticated client.

Required SCC correction: require a trusted principal and route-specific permission on all four mutation routes; resolve the effective worker ID from the verified principal or a server-side principal-to-worker mapping; reject any body worker ID that does not match that server-derived value; enforce motor/intent binding before the governance store mutation. Add negative tests proving the store is not invoked when identity or scope is invalid.

The SCC PR #13 API docs also state that a production deployment entrypoint/server supervisor is not included and show the trusted resolver as an integration example. Therefore there are two separate blockers: (1) route-level lifecycle authorization defect; (2) missing production verifier/middleware composition. Fixing only one does not make dispatch production-ready.

Detailed implementation requirements and test cases are now in `docs/architecture/SCC_WORKLOAD_IDENTITY_AND_MOTOR_BINDING.md` §10. No SCC code was modified by this review, and no tests were executed.
