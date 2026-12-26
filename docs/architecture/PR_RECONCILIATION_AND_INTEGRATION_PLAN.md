# Pull request reconciliation and integration plan

**Status:** repository-level integration plan; no branch has been merged by this plan.
**Canonical repository:** `YvanCastilloQuezada/SCC-CAYU`

## 1. Verified GitHub state (2026-12-20)

| PR | Head branch | Head SHA | Base | Commits | State |
|---|---|---|---|---:|---|
| #7 | `integration/scc-cayu-governed-dispatch-20261219` | `73a5e46d864a3314f72ec2b9d2092e32e5ad7c97` | `main` | 397 | Open, not mergeable |
| #8 | `integration/opencode-ecc-library` | `5b6becaa0aeb3bee2fca7c2fba89f81f98405a2e` | `main` | 44 | Open, mergeable, draft |
| #9 | `architecture/enterprise-operating-model-20261220` | `86147396e7f089f0cde57f4d42044d486577bf0a` | `main` | 3 | Open, mergeable, draft |

GitHub compare against `main` reports PR #7 as 397 commits ahead and 19 behind; PR #8 as 44 ahead and 0 behind; PR #9 as 3 ahead and 0 behind. The comparison between PR #7 and PR #8 reports divergent histories (63 commits ahead on the ECC branch relative to the selected merge base and 397 on the CAYU branch). Do not infer that a direct merge is safe from a PR's `mergeable` field alone.

## 2. Integration decision

Do not merge PR #7, #8 or #9 into one another as-is. Do not rebase or force-push contributor branches. Preserve all three heads as source-of-truth evidence until a tested integration candidate exists.

The target integration must retain:
- CAYU 0.28.x as the operational task/worker/workflow runtime for Motor 1;
- OpenCode + ECC as the shared harness/capability layer for both motors;
- SCC as the sole governance and enterprise authority, outside both motors;
- distinct workload identities for Motor 1 and Motor 2;
- separate operational-work and ECC-sandbox-test authorization domains.

## 5. Detailed workflow and authorization compatibility findings

### Opportunity workflow

The PR #7 workflow blob (`018f46ebc801fc8faacd9d2ceb4265055daae7a8`) and current-main/PR #8 workflow blob (`479102e302a716bd69f73c903cdb4cb3779aafe8`) are different.

The current-main version is the correct base because it carries the expanded dossier contract (`plan_id` and `scc_task_id`), measured model-usage reporting, and explicit task-worker lease parameters. It also avoids binding the same CAYU task lease to each durable child session; CAYU's task lease remains owned by the worker and workflow replay remains owned by the workflow journal.

The PR #7 variant predates those refinements and emits older event names/payloads and a smaller completion/receipt contract. Do not copy its workflow over current main. Port only a narrowly justified change after comparing the relevant tests and public CAYU 0.28.0 behavior.

### Request digest

The PR #7 digest blob (`37375fa41d207c3313895436b0842436acd55981`) and current-main/PR #8 digest blob (`300d6487eeb16af07eb0ca9723b2d895ec079970`) serialize the same six authorized fields: `project_id`, `plan_id`, `scc_task_id`, `request_id`, `idea`, and `context`. Both use UTF-8 JSON with sorted keys, compact separators, non-ASCII preservation and NaN rejection. Their intended digest bytes are compatible for valid inputs. The PR #7 version adds an explicit conversion of serialization errors to `ValueError`; this is a small safe hardening candidate, but should be applied with its tests rather than by replacing the current module wholesale.

### SCC authorization adapter

PR #7 adds `scc_authorization.py` and focused tests. The adapter is read-only and fail-closed: it checks a request digest, ALLOW decision, project/plan/task scope, revocation, expiry, policy version, token limits, submitted dispatch intent and CAYU runtime execution ID. It currently uses a bearer token over HTTP(S), not the signed workload-identity/lease protocol proposed by the ECC test contract. It is an operational-dispatch adapter, not an ECC sandbox-test authorization client.

Before porting it, reconcile its request fields with the current workflow and CAYU task input. Confirm the SCC endpoint response contract and test that the worker cannot claim or run work before verification. Preserve its tests, then add negative tests for malformed records, missing limits, timezone-naive expiry, endpoint identity and any replay/fencing semantics required by the real SCC API. Do not claim cryptographic workload identity or one-time nonce consumption from this adapter.

### Governance gate ownership

PR #7's `governance_gate.py` contains an injected `PrincipalResolver` and an append-only SQLite decision/transition store. This is a useful governance-domain implementation candidate, but its deployment owner and process boundary must be explicit. The database and decision authority must be operated as SCC-owned governance state, not as CAYU's database or a Motor 1 local permission store. The resolver protocol alone is not an identity provider. Keep the component only if SCC owns its runtime, storage, credentials and lifecycle; otherwise move its implementation into the SCC repository and expose an authenticated contract to CAYU.

## 5.1 Cross-repository SCC API verification (2026-12-20)

The SCC repository now has relevant open implementation PRs that must be treated as explicit dependencies, not assumed to exist on `main`:

- SCC PR #12: canonical execution-authorization read API.
- SCC PR #13: authorization and fenced dispatch-intent APIs; open and mergeable at review.
- SCC PR #14: expanded governed-dispatch API and threading fix; open but not mergeable at review.

The latest inspected SCC PR #14 head was `77a222bcd01214ed6ae7c3b579755cf0fd5ae9de`. Its API implements the read routes consumed by the CAYU authorization adapter and the claim/fencing/runtime-submission lifecycle. Its source and docs also confirm a critical integration gap: mutating execution routes require both the SCC service bearer token and a trusted `principal_resolver` returning an `AuthenticatedPrincipal` with `execution:dispatch`. The current CAYU worker configuration supplies only the bearer token. The mutation path is therefore not deployable/proven until SCC workload identity is bound through trusted middleware. Do not remove the principal check or trust task-supplied identity.

Detailed field/route mapping, digest compatibility, lifecycle ordering, security gap and acceptance tests are documented in `docs/architecture/SCC_CAYU_OPERATIONAL_DISPATCH_CONTRACT_REVIEW.md`.

PR #14 also vendors CAYU 0.27.0 while the target runtime is CAYU 0.28.0. Qualify the adapter against the actual 0.28.0 API; do not infer compatibility from the SCC vendor tree.

## 6. Required integration sequence

### Phase A — freeze and inventory
1. Record immutable head SHAs of PR #7, #8 and #9 before any integration operation.
2. Generate full changed-file inventories and identify overlapping paths, deleted/renamed files, submodules and dependency/lockfile changes.
3. For every overlapping path, compare base, PR #7, PR #8 and PR #9 versions. Resolve semantically; do not choose a side solely by timestamp or file size.
4. Identify which PR #7 commits are already represented in main or in PR #6/#5 dependencies. Avoid replaying duplicate commits.

### Phase B — build an integration candidate
1. Create a new integration branch from the latest `main` only after inventory is complete.
2. Bring in the CAYU operational changes as a reviewed, minimal set of commits or patches. Do not transplant the full 397-commit history blindly.
3. Add the ECC submodule pinned to the recorded upstream commit and its OpenCode installer/evaluator.
4. Apply the enterprise operating model from PR #9 without creating a second governance authority or duplicating its canonical policies.
5. Keep deployment scripts and service-unit changes out of the first integration candidate unless their host assumptions and rollback behavior are separately reviewed.

### Phase C — reconcile contracts
1. Preserve the existing PR #7 `PrincipalResolver`, governance ledger and CAYU read-only authorization adapter where they are compatible; do not replace them with a second authorization service.
2. Add the principal and model provenance contracts from PR #8 as target contracts, then map them to the real SCC principal fields and authenticated API boundary.
3. Keep operational execution authorization distinct from ECC test authorization. A CAYU opportunity authorization must never authorize an ECC sandbox test.
4. Specify the ECC runner identity and exact runner-to-SCC API operations. Model endpoints can submit assessments/proposals as untrusted data, not authorize execution.
5. Do not claim Ed25519, mTLS, nonce replay protection, key rotation or signed runner attestation until those mechanisms are implemented and tested end-to-end.

### Phase D — qualification gates
Run locally, not through GitHub Actions:
- Python unit tests for the CAYU worker, governance gate, SCC authorization adapter and ECC evaluator/plan manager;
- schema meta-validation (Draft 2020-12) plus positive and negative fixtures;
- OpenCode/ECC inventory and install dry-run in a disposable workspace;
- static security review of copied ECC hooks/tools/plugins and OpenCode permission configuration;
- dual-endpoint preflight and model-provenance capture without executing ECC tests;
- sandbox escape, network-deny, mount, resource-limit, expiry, revocation and replay tests before any test runner executes untrusted code.

No installation or execution on the production Ubuntu host is implied by these repository changes.

## 7. Stop conditions

Stop integration and report a conflict if:
- an existing CAYU worker/lease/recovery capability would be duplicated;
- an ECC file collides with a local OpenCode configuration or user-owned file;
- SCC authorization fields cannot be mapped without weakening scope binding;
- a required test depends on host credentials, unrestricted network, host mounts or GPU passthrough;
- a source SHA, model identity, sandbox image digest or runner identity cannot be verified;
- a change requires force-pushing or deleting an existing PR branch.

## 8. Current evidence limitations

The GitHub compare metadata establishes branch divergence and file-level changes, not a successful local merge, build, test run or runtime compatibility. No local repository checkout, Python test suite, OpenCode install, ECC execution or Ubuntu host operation has been performed as part of this plan.

The next safe deliverable is a file-by-file conflict matrix and a clean integration candidate branch. Only after that candidate passes local tests should PRs be retargeted, closed as superseded, or merged with explicit approval.

## 5.2 Workload identity and motor binding review (2026-12-20)

A focused source comparison of SCC PR #12 and #13 refines the earlier authentication finding:

- PR #12 head `2bed8246b5a5572e7b7d825df681cbb90ab7416a` exposes the canonical authorization/intent APIs but does not apply the later PR #13 execution-principal gate to its dispatch route. It is not the preferred security baseline.
- PR #13 head `228a9d3155cb0841551dd15b3494f295f4934890` adds an injected `principal_resolver`, requires a trusted `AuthenticatedPrincipal` with `execution:dispatch` for operational dispatch, and requires `execution:reconcile` for reconciliation.
- PR #13's `AuthenticatedPrincipal` is an immutable identity/permission value object, not a credential verifier. Its docs explicitly require trusted middleware and forbid trusting raw request headers. The tests use injected test resolvers; they do not establish a production identity provider or deployment wiring.
- The PR #13 WSGI principal gate does not include the mutating dispatch-intent lifecycle routes `claim`, `claim-submission-recovery`, `submission-started`, and `runtime-submission`. Those remain behind the shared service bearer boundary. The supplied `worker_id` is not proof of caller identity. This is an additional route-level gap that must be closed before production.
- The stronger target is therefore PR #13's principal-gated dispatch/reconciliation pattern, extended to lifecycle mutations and bound to distinct workload principals for Motor 1, Motor 2 and the ECC sandbox runner. PR #12 must not be treated as semantically equivalent.

The new contract `docs/architecture/SCC_WORKLOAD_IDENTITY_AND_MOTOR_BINDING.md` specifies the trusted-verifier flow, server-side motor binding, route coverage, credential lifecycle, separate operational/ECC authorization domains, and negative acceptance tests. It is a proposal only: no production verifier, middleware, workload registry or credential rotation is claimed to exist.

**Integration rule:** SCC owns identity mapping, permissions, revocation and audit. SCC-CAYU contains only the narrow client/adapter. The shared bearer token may remain a coarse service gate during controlled internal operation, but must not stand in for a motor-specific principal. Fencing protects lifecycle ordering; it does not authenticate the caller. Operational dispatch permissions must never authorize ECC sandbox execution.

## 5.3 SCC PR #13 lifecycle mutation defect (2026-12-20)

A line-level source/test review confirms the remaining issue is an implemented authorization gap, not only a future identity-provider task.

In SCC PR #13, `create_app` requires `principal_resolver` for dispatch and reconciliation, but its `_route` branch processes the four intent lifecycle mutation routes without a principal. The body supplies `worker_id`; the governance store then checks that string against the claim owner and checks lease/fencing state. That protects against stale or mismatched worker labels but does not authenticate the caller.

The current PR #13 test `test_dispatch_intent_read_and_fenced_submission_lifecycle` uses the default app without a resolver and successfully performs claim, submission-started and runtime-submission using `worker_id="cayu-bridge-1"`. It only proves that a different worker string is rejected. This is not workload authentication. The invalid-bearer test proves only that a wrong service token is rejected.

**Required correction in SCC (not yet implemented):**
1. Require a trusted principal on `claim`, `claim-submission-recovery`, `submission-started` and `runtime-submission`.
2. Enforce route-specific permission and motor/intent scope before any governance-store mutation.
3. Resolve effective worker identity from verified principal (issuer + principal ID) through SCC-owned server-side mapping. Never use a request-body worker ID as identity.
4. If the wire contract temporarily retains `worker_id`, require exact equality with the server-derived worker ID and treat it only as a consistency assertion.
5. Add tests for missing/invalid principal, insufficient permission, cross-motor claim, forged worker ID, a different authenticated principal replaying a valid fencing token, and no governance mutation on denial.
6. Preserve existing stale-fencing, lease-expiry, recovery and idempotency tests.

The API docs on PR #13 also state that a production server entrypoint/supervisor is not included. Thus production readiness requires both route-level enforcement and a trusted deployment composition that verifies workload credentials and injects the principal. The design and test contract are in `docs/architecture/SCC_WORKLOAD_IDENTITY_AND_MOTOR_BINDING.md` §10.

This is a stop condition: do not connect CAYU's bearer-only lifecycle client to a production SCC API until both gaps are resolved and tested. No SCC source code or PR #13 branch was modified as part of this documentation review.
