# D3-D — SCC decision and approval contract audit

Date: 2026-12-23  
Repository ref inspected: `dcb5c959678137e0a3119851f77f489b90e404f0`  
Scope: complete `packages/scc_governance/src/scc_core` source/test inventory on the PR #23 branch, with targeted inspection of identity, API, service, execution governance, operation authority, recovery approvals, project memory review, Project Director and policy modules.

## 1. Result

**No general-purpose SCC business decision/approval service or authenticated approval command was found in the inspected SCC governance package.** Several narrow mechanisms exist, but each has a different resource type and authority boundary. None can safely approve an authoritative project profile or a preparation bundle.

This is a bounded source audit, not a claim about uninspected deployment code or external identity-provider configuration.

## 2. Mechanisms found and why they do not satisfy D3-D

| Existing mechanism | Actual scope / behavior | Why it cannot approve profile or bundle |
|---|---|---|
| `AuthenticatedPrincipal` in `identity.py` | Immutable principal ID, issuer and permission strings; validation only. | It does not authenticate, resolve roles, grant permissions, or persist decisions. |
| `principal_resolver` in `api.py` | Trusted callback injected by the host; API checks the returned principal and exact permission string. | The repository does not define the canonical issuer/role-to-permission mapping or a general approval permission. `lifecycle:prepare` only permits preparation. |
| `ExecutionGovernanceStore` / `ExecutionAuthorization` | Authorization bound to one project, published plan, task, principal, request digest, execution limits and expiry; revocable. | It is explicitly execution admission. Reusing it would require a dummy task or execution permit and conflate profile governance with execution. |
| `governance_events` | Append-only execution-governance events for authorization, dispatch and recovery operations. | It is an evidence stream, not a generic decision command or current-decision resolver. No resource-scoped profile/bundle approval schema or authenticated API exists. |
| `RecoveryApprovalStore` | Immutable, time-bounded, single-use approvals for exact eligible recovery intent IDs and plan digest; consumption/revocation is recovery-specific. | The resource is a recovery plan/intent set, not a project profile or preparation bundle. |
| `OpportunityEvaluationPolicy` | Checks an `authorization_ref` against a valid execution authorization for one bounded CAYU action. | It consumes execution authority; it does not create or adjudicate business decisions. |
| Project memory contradiction review queue | Human labels (`CONFLICT`, `NO_CONFLICT`, `ABSTAIN`) on exact statement pairs for evaluation. | It is a dataset annotation workflow; its own module states it does not alter project memory or accept candidates. It is not business approval. |
| Project Director plan publication | Publishes an immutable plan revision and records a publication event. | Publication is a plan lifecycle transition, not a human approval decision. The inspected method has no authenticated approver or policy decision contract. |
| `SQLiteStore.audit_events` | Generic append-only-style audit records used by SCC core and D3 preparation evidence. | A log row alone does not establish who had authority, what resource revision was approved, under which policy, or whether that decision remains valid/revoked. |

## 3. Source inventory inspected

The recursive Git tree at the inspected commit was enumerated for all files under:
- `packages/scc_governance/src/scc_core/`
- `packages/scc_governance/tests/`

Targeted full-source inspection covered:
- `identity.py`, `api.py`, `service.py`, `store.py`
- `execution_governance.py`, `execution_policy.py`, `governed_dispatch.py`, `operation_authority.py`
- `recovery_approvals.py`, `recovery_orchestrator.py`, `recovery_service.py`
- `cayu_opportunity_policy.py`
- `project_director.py`, `project_memory.py`
- `project_memory_contradiction_review.py`, `project_memory_contradiction_staging.py`
- Corresponding execution-governance, operation-authority, recovery-approval, Project Director, project-memory and lifecycle-preparation tests.

The recursive inventory also confirms the SCC package has no separate `approvals.py`, `decisions.py`, `governance_decisions.py` or equivalent general decision service. This absence is supported by the complete package path inventory at the inspected commit, not just a keyword search.

## 4. Architectural decision

D3-D requires a **narrow SCC-owned business-decision capability**, not a second policy engine and not reuse of runtime/recovery approvals.

Before implementing it, two upstream authority contracts must be fixed:
1. The deployment's trusted identity issuer must provide a verifiable principal and a canonical, least-privilege permission set. SCC must not accept caller-supplied approver IDs or permissions.
2. SCC must define who may approve which resource types and scopes. At minimum, approval must be a distinct capability from `lifecycle:prepare`, `execution:dispatch` and recovery execution. Do not invent role mappings or grant permissions by default.

The minimum extension should live inside the existing SCC governance package and canonical SCC SQLite database:
- One immutable decision record contract with resource type, resource ID, exact revision, exact content digest, decision, authenticated approver principal, policy reference/version, reason, timestamp and optional expiry.
- Resource types initially limited to `project_profile_revision` and `preparation_bundle_revision`.
- Decision values explicitly bounded (at least APPROVE/REJECT); revocation/supersession represented by new append-only decisions/events, never mutation of the original approval.
- One append-only audit event per decision, transactionally committed with the decision record.
- Idempotency bound to principal, resource revision/digest and request ID; a replay with changed scope must conflict.
- Read-only resolver that returns APPROVED only when the exact revision/digest has a valid current decision and no later revocation/supersession.
- API commands must derive principal only from the trusted resolver, enforce a dedicated approval permission and validate resource scope server-side.
- No model output, Copilot text, HTTP authority fields, project descriptions, memory labels, plan publication or CAYU runtime approval can create a business approval.

Do not create a second policy engine, new database, independent identity system, or parallel audit subsystem. Reuse SCC's canonical database and existing audit/evidence conventions. Do not alter the semantics or schema of execution authorizations.

## 5. Required tests before profile/provider activation

- Missing principal, unknown issuer, missing dedicated approval permission and wrong resource scope deny before persistence.
- `lifecycle:prepare`, `execution:dispatch` and recovery approval permissions do not imply profile/bundle approval.
- Approval binds exact resource type, project, revision and digest; cross-project and stale-revision attempts fail.
- Exact idempotent replay returns the original decision; changed digest or resource under the same request ID conflicts.
- Rejection and revocation remain append-only and invalidate the resolver result.
- Expired, superseded, revoked, missing and malformed decisions fail closed.
- Approval records and event read-back are transactionally consistent and digest-verifiable.
- Profile approval does not grant bundle approval, preparation permission or execution permission; bundle approval does not grant profile approval.
- No test invokes CAYU dispatch, creates an execution authorization, or enables productive execution.

## 6. Current D3-D status

- Discovery audit: complete for the SCC governance package at the inspected commit.
- General SCC business decision/approval path: not found.
- Existing narrow approval mechanisms: identified and ruled out for this resource.
- Generic SCC decision extension: design required; not implemented.
- Authoritative project profile store/provider: not implemented.
- Preparation bundle store/provider: not implemented.
- Production preparation, dispatch and productive execution: remain disabled.

**Next action:** define the trusted principal/permission contract with the deployment identity provider, then implement the minimal SCC decision record and resolver under the exact constraints above. Only after its tests pass should profile and bundle revisions be added.
