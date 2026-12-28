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

## 7. Deployment and identity-provider contract audit

A second pass inspected deployment and API-boundary artifacts at the same D3-D branch:
- docs/SECURITY.md
- docs/governance/SCC_HTTP_API.md
- deploy/README.md, deploy/entrypoint.sh
- .env.example, compose.yaml
- packages/scc_governance/src/scc_core/identity.py
- packages/opc_agents/src/opc_agents/scc_authorization.py
- repository README.md and consolidation decision.

### Evidence

1. AuthenticatedPrincipal is a provider-neutral immutable DTO with principal_id, issuer and a frozen set of permission strings. Its module docstring explicitly says it does not authenticate credentials and may only be created after trusted verification.
2. SCC API composition accepts an injected principal_resolver. The API documentation explicitly calls this an integration contract, not an included identity provider; it forbids trusting a raw request header.
3. The API documentation says deployment wiring and live integration tests remain pending. It also describes the current bearer token as a shared service boundary, not end-user authentication or multi-tenant identity.
4. docs/SECURITY.md requires TLS/reverse-proxy authentication and lists project/resource authorization as a production checklist item.
5. .env.example configures CAYU operator BasicAuth credentials only. It does not configure an SCC user identity issuer, token verifier, OIDC/JWKS trust, role mapping or permission grant source.
6. compose.yaml deploys the CAYU service on loopback and has no SCC authentication middleware/service composition. No identity-provider container or verifier configuration was found in the inspected deployment files.
7. The existing OPC SCC authorization adapter is a read-only machine client using the SCC service bearer token to verify execution authorization and dispatch-intent records. It is not a human identity provider or approval credential verifier.

### Determination

The repository defines the shape of an authenticated principal but does not implement or configure the trusted issuer/verifier that creates it, nor the canonical mapping from issuer claims/roles to SCC permissions. The external principal_resolver is an extension point only.

This is stronger than merely lacking an approval permission: the upstream identity trust root and permission-granting authority are deployment responsibilities not yet connected to SCC in this branch. Therefore an SCC approval endpoint must not be implemented by accepting principal_id, issuer, permissions, approver labels or role claims from JSON, query parameters or unverified headers.

### Required integration contract before approval API

The deployment must provide a trusted verifier/resolver with these properties:
- Verify credentials cryptographically against an explicitly configured trusted issuer and accepted audience; enforce expiry, not-before, signature algorithm and key rotation rules.
- Resolve a stable subject identifier and issuer from verified claims only.
- Map verified issuer claims to an explicit allow-listed SCC permission set using deployment-controlled configuration/policy; never accept permission strings from the caller.
- Reject unknown issuers, audiences, subjects, malformed claims, missing required claims and ambiguous/multiple identity mappings.
- Distinguish service identities from human approvers. A machine service principal must not receive human approval authority by default.
- Provide project/resource scope checks for the exact profile or bundle being approved. A global permission string alone is not enough if approval is project-scoped.
- Expose a resolver callback that creates AuthenticatedPrincipal only after successful verification, with immutable permissions and a stable issuer/subject.
- Keep the shared SCC service bearer token as service-to-service authentication only; do not interpret it as an individual approver identity.

### Permission model to be proposed, not silently granted

Candidate permission names for a future explicit policy decision (not active permissions):
- project-profile:approve
- preparation-bundle:approve
- corresponding read/revoke capabilities only if the workflow requires them.

These names are proposals for a reviewed permission contract, not current grants. They must be bound to resource scope and remain distinct from lifecycle:prepare, execution:dispatch, execution:reconcile and recovery approval permissions. The actual grant source and eligible approver classes must be decided by the system owner/deployment authority before code enables them.

### Updated implementation gate

1. Select and configure the deployment's trusted identity provider/verifier (or document the already-operated trusted middleware and its trust configuration).
2. Add contract tests proving forged headers/body claims cannot create a principal and that unknown issuer/audience/expired credentials fail closed.
3. Define a reviewed issuer-claim-to-SCC-permission mapping, including human-vs-service principal restrictions and project scope.
4. Only then implement the narrow SCC decision record/API and its authorization tests.
5. Only after the decision API is qualified implement project profile and preparation bundle revision stores/providers.

No identity provider, role mapping, approval permission, profile provider or productive preparation path was activated by this audit.

> **Status correction — 2026-12-28:** This audit records the earlier pre-PR #26/#34 discovery state. Its statements that no SCC decision service or resource decision persistence exists are superseded by the implementation described in `docs/SCC-RESOURCE-DECISIONS-FOUNDATION.md` and D3-D contract section 12. The still-valid findings are the absence of deployment-owned human identity trust/claim mapping, the absence of a composed authenticated profile/bundle approval HTTP route, and the need for complete domain schemas/provenance and a read-only OPC provider. The existing `GovernanceDecisionService`, `GovernanceResourceStore`, and `SQLiteStore.resolve_governance_approval()` are the single foundations; do not implement replacements. The legacy `/v1/human-decisions` route is not a substitute because its `signed_by` value comes from request JSON and is not linked to an exact resource revision/digest.


## 12. Verificación complementaria — proveedor de identidad de desarrollo y límite productivo (2026-12-28)

Se inspeccionaron directamente `scc_core/server.py`, `scc_core/dev_identity.py`, `scc_core/identity.py`, `scc_core/workload_auth.py`, `.env.example` y `docs/DEVELOPMENT-IDENTITY-PROVIDER.md`.

- Sí existe `DevelopmentIdentityProvider`: valida contraseñas PBKDF2-SHA256, emite tokens HMAC de vida limitada, aplica bloqueo temporal de intentos y construye `AuthenticatedPrincipal` a partir de usuarios configurados.
- Su constructor desde entorno exige simultáneamente `SCC_ENVIRONMENT=development` y `SCC_DEV_IDP_ENABLED=true`. No es un proveedor de identidad productivo ni demuestra un issuer externo operado, rotación de claves externa o ciclo de vida de cuentas humanas.
- `create_deployment_app()` puede conectar ese resolver solo bajo la bandera explícita de desarrollo. La configuración de ejemplo mantiene el proveedor desactivado y el usuario de ejemplo solo tiene `copilot:use`.
- `WorkloadTokenVerifier` autentica workloads HMAC y sus permisos configurados; no es identidad humana y no debe recibir permisos de aprobación humana.
- El contrato `AuthenticatedPrincipal` sigue siendo un DTO. El callback de autorización de `GovernanceDecisionService` es obligatorio y no hay mapping productivo verificado para los tipos de recurso D3-D.

**Resultado actualizado:** existe identidad local de desarrollo, por lo que no debe documentarse como ausencia absoluta de cualquier proveedor. Sigue sin existir una raíz de confianza humana productiva demostrada ni mapping aprobado de claims/roles a permisos SCC. La ruta HTTP de decisiones tampoco está compuesta. No se habilita una ruta de aprobación hasta que deployment aporte el resolver y policy callback confiables; la factory existente se reutilizará sin crear otro proveedor ni policy engine.
