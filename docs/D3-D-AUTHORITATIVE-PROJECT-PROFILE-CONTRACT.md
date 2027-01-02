# D3-D — Authoritative OPC project profile contract

Date: 2026-12-23
Status: design contract; implementation intentionally gated on an SCC-owned approval path.

## 1. Evidence-based gap

The current SCC canonical project record contains only:
- `project_id`
- `name`
- `description`
- `status`
- `created_at`

The Project Director records objective title/description, plan/task structure and publication state. They do not persist OPC classification fields.

OPC `ProjectContext` requires non-empty `domain`, `software_kind`, `product_typology`, `industry`, `jurisdiction`, `project_phase`, and at least one objective. It also accepts scale, criticality, constraints, risks, assumptions, unknowns and authoritative source references.

OPC additionally requires a typed `AgentIntake` with problem, expected outcome, request origin, required knowledge/integrations/data domains, constraints, out-of-scope and measurable success metrics. Prompt preparation requires an explicit `ContextOverlay` for every selected agent and model/policy/tools references.

The OPC catalog contains domain specialist keywords. Those keywords are a discovery aid, not a verified project classification or an SCC decision. Project/task/objective descriptions and Copilot messages are user-originated or contextual evidence; they must not silently become approved profile attributes.

## 2. Required canonical profile record

Introduce a versioned project profile in the existing SCC canonical database, not a second database.

Minimum immutable revision:
- identity: `profile_id`, `project_id`, positive `revision`, `status`;
- OPC classification: `domain`, `software_kind`, `product_typology`, `industry`, `jurisdiction`, `project_phase`;
- scope: `objectives`, `user_groups`, `scale`, `criticality`, `constraints`, `risks`, `assumptions`, `unknowns`;
- provenance: per-field source references, source digests where available, source type, author/principal, recorded time;
- governance: approval decision reference, approving principal, policy reference, approval time, profile digest;
- lifecycle: supersedes revision, revocation/suspension reason and event reference when applicable.

Permitted states: `DRAFT`, `PENDING_APPROVAL`, `APPROVED`, `SUPERSEDED`, `REVOKED`. Only an immutable `APPROVED` revision can be consumed by the production OPC provider. Unknown values must be represented explicitly in `unknowns`; do not disguise missing data as a valid jurisdiction, industry or phase.

## 3. Separate project classification from preparation controls

Do not store agent overlays or runtime policy references as free-form project facts.

A separately versioned preparation policy bundle must bind:
- agent ID and catalog version;
- overlay version and source references;
- model profile reference;
- SCC policy reference;
- CAYU tool capability reference;
- prompt validation policy/version;
- effective interval and revocation state.

The bundle must be approved by SCC and its exact revision/digest recorded in preparation evidence. A project profile approval must not imply approval of a model, tools, agent, prompt or execution.

## 4. Trusted OPC input provider contract

The deployment provider must:
1. Load the exact approved project profile revision from SCC.
2. Verify project scope, profile digest, approval event and current non-revoked state.
3. Load the exact approved preparation bundle and verify every agent/overlay/model/policy/tools reference.
4. Build `AgentIntake` from the authenticated request and persisted SCC request/task evidence, preserving provenance and marking user-originated content as untrusted data.
5. Build `ProjectContext` only from approved profile fields and include explicit unknowns.
6. Build overlays only from the approved preparation bundle.
7. Bind the exact SCC request ID and project ID.
8. Fail closed if any required field, source, approval, digest, catalog version or reference is absent/stale.
9. Return typed `LifecyclePreparationInputs`; never accept authority-bearing fields from the HTTP request or model output.

## 5. Governance/API work required before provider activation

The current API has a trusted principal resolver and permission checks for lifecycle preparation, but no verified project-profile approval command/path was found in the inspected contracts. Do not invent an approval permission or treat `lifecycle:prepare` as authority to approve project profiles.

Before implementation, identify or establish the canonical SCC decision/approval contract for profile and preparation-bundle revisions. The write path must be authenticated, least-privilege, append-only/audited, idempotent and support explicit revocation. Read access for the OPC provider must be read-only.

## 6. Acceptance tests

- Missing profile, DRAFT, PENDING_APPROVAL, SUPERSEDED or REVOKED profile is rejected.
- Wrong project, stale revision, changed digest or missing approval decision is rejected.
- Every required classification field has provenance or is explicitly recorded as unknown; required OPC fields cannot be filled by guessing.
- Missing or revoked preparation bundle, overlay, model, policy or tool reference is rejected.
- Agent ID not present in the exact catalog version is rejected.
- Profile approval does not grant preparation, authorization or execution permissions.
- User text and Copilot history cannot override profile, overlay, policy or tools.
- Same approved profile/bundle revisions and same SCC context produce deterministic typed inputs.
- Any profile/bundle revision change requires a new preparation request/context digest.
- No test path enqueues CAYU work or creates an authorization.

## 7. Implementation sequence

1. Confirm the existing SCC approval/decision contract and principal permissions; reuse it.
2. Add append-only profile revisions and audit events to the existing SCC database only if no equivalent store is found.
3. Add the separately versioned preparation bundle under SCC governance.
4. Add read-only resolver and typed provider implementation.
5. Add API composition wiring through the existing `build_lifecycle_preparation_adapter()`.
6. Test against a temporary canonical SCC DB, then run controlled-host read-back against the target SCC DB.
7. Keep preparation/dispatch disabled until all above gates pass.

## 8. Non-goals

- No model-generated project classification as authority.
- No new selector, Prompt Director, runtime, queue or database.
- No second approval system.
- No implicit approval from project creation, plan publication, Copilot, or `lifecycle:prepare`.
- No CAYU dispatch in D3-D.


## 9. Existing execution governance is not a substitute for profile approval

The repository does contain `ExecutionGovernanceStore`, `ExecutionAuthorization` and `DispatchIntent`. Their authorization contract is explicitly bound to one project, published plan, task, principal, request digest, execution limits and expiry. It is an execution authorization primitive, not a general project-profile or preparation-bundle approval record.

Do not attach project classification approval to an execution authorization, create a dummy task authorization, or issue an execution permit merely to approve metadata. That would conflate preparation governance with execution authority and violate the single-authorization boundary.

The next inspection must determine whether another SCC decision/approval service exists outside the inspected API/service modules. If none exists, SCC needs a narrowly scoped profile/bundle approval capability under its existing governance authority, with its own permission and append-only decision event, but still no second policy engine. This is a separate governance design decision and must be tested before any provider is activated.


## 10. SCC decision/approval audit result

A recursive inventory of the SCC governance source and test directories at the D3-D audit commit found no general-purpose SCC business decision/approval service or authenticated approval command.

Narrow mechanisms were inspected and excluded:
- `ExecutionGovernanceStore` authorizes an exact project/plan/task/principal/request for execution; it is not profile approval.
- `RecoveryApprovalStore` approves a bounded set of recovery intent IDs against a recovery-plan digest and is single-use.
- `OpportunityEvaluationPolicy` validates a pre-existing execution authorization for one CAYU action.
- Project-memory contradiction review records human evaluation labels for statement pairs; it is not business approval.
- Project Director plan publication records a plan state transition, not an authenticated approval.
- `AuthenticatedPrincipal` validates an already trusted identity DTO; `principal_resolver` is host-injected. The inspected SCC package does not define the canonical identity-provider role/permission mapping or a dedicated profile/bundle approval permission.

Detailed source inventory, scope analysis, architectural decision and acceptance tests are recorded in `docs/D3-D-SCC-DECISION-APPROVAL-AUDIT.md`.

**Decision:** implement a narrow SCC-owned, resource-scoped decision record/resolver only after the trusted issuer and permission contract are explicitly defined. Keep it inside the existing SCC governance package and canonical SQLite database; use append-only decisions/events, exact revision+digest binding, dedicated least-privilege approval permissions and read-only resolution. Do not create a second policy engine, database, identity system or audit subsystem. Do not change execution-authorization semantics.

The decision capability must distinguish `project_profile_revision` from `preparation_bundle_revision`; approval of one never implies approval of the other, preparation, dispatch or execution. No profile store/provider or productive path may be activated before these controls and tests pass.

## 11. Deployment identity trust is an upstream blocker

A follow-up audit of docs/SECURITY.md, docs/governance/SCC_HTTP_API.md, .env.example, compose.yaml, deploy configuration and scc_core/identity.py confirms that the repository does not ship or configure an SCC end-user identity provider/verifier. AuthenticatedPrincipal is a DTO created only after trusted verification; principal_resolver is an injected deployment callback. The shared SCC bearer token is service-to-service authentication, not an approver identity.

Therefore the profile/bundle approval API remains blocked until the deployment identifies and configures its trusted issuer/verifier, verifies issuer/audience/signature/expiry/key rotation, and supplies an allow-listed claim-to-permission mapping with human-vs-service separation and project/resource scope. Proposed permission names are not grants. Caller-supplied principal, issuer, role or permission fields are forbidden.

Detailed findings and the required integration contract are in docs/D3-D-SCC-DECISION-APPROVAL-AUDIT.md, section 7.

## 12. Superseding implementation status — PR #26 and synchronized PR #34

Date: 2026-12-23. This section supersedes the implementation-status statements in sections 5, 7, 10 and 11 where they describe what code exists. The trust and activation restrictions remain in force.

### 12.1 SCC decision capability now exists as an internal foundation

The synchronized PR #26/#34 stack contains:
- `SQLiteStore` append-only `governance_decisions` persistence and audit events;
- `GovernanceDecisionService`, which requires a trusted `AuthenticatedPrincipal`, a server-side canonical-resource resolver and an injected authorization resolver;
- exact project/resource/revision/content-digest binding;
- `APPROVE`, `REJECT` and `REVOKE` decisions, idempotency by principal/request ID, revocation-target scope checks and decision digest verification;
- `resolve_governance_approval`, which resolves only the latest exact-revision decision and returns only a non-expired `APPROVE`.

Therefore the old statement that SCC still needs the decision persistence/service foundation is historical. It has been implemented in the governance package. The remaining gap is deployment trust and API composition, not a need to create another decision store or policy engine.

### 12.2 Immutable resource-revision storage now exists

The synchronized PR #34 contains `GovernanceResourceStore`, which:
- uses the same file-backed canonical SCC SQLite database and existing project table;
- supports `project_profile_revision` and `preparation_bundle_revision`;
- stores canonical JSON, SHA-256 digest, revision number and timestamp;
- prevents UPDATE and DELETE through database triggers;
- appends a correlated audit event in the same transaction;
- returns the current revision binding for use by the decision service.

The registry is a persistence foundation only. It does not yet implement the complete domain schema, field-level provenance, authoring workflow, provider, or production read path. Each revision audit event is grouped by an unambiguous canonical JSON aggregate key `[project_id, resource_type, resource_id]`, so equal resource IDs in different projects or resource types do not share one audit stream. Integrity tests cover the key, audit correlation, persisted digest tampering and rejection of unsupported in-memory SQLite configuration. A preparation-bundle resource type is not proof that all bundle fields and referenced artifacts have been validated.

The registry requires a file-backed database. It explicitly rejects `:memory:`, because it opens separate SQLite connections and a plain in-memory database would not be shared across them.

### 12.3 Existing lifecycle-preparation evidence is not a duplicate profile registry

The existing `record_lifecycle_preparation` / `get_lifecycle_preparation` path stores idempotent preparation evidence and its digest, with readiness `PREPARED_PENDING_SCC_APPROVAL`. It is an audit record of a preparation attempt, not the authoritative versioned project-profile or preparation-bundle store described here.

Do not replace that evidence path with the resource registry, and do not create another preparation-evidence store. The intended relation is:
- project profile revision: approved project classification and scope;
- preparation bundle revision: approved agent/overlay/model/policy/tools preparation controls;
- lifecycle preparation evidence: immutable record of one assembled preparation attempt, bound to its exact context;
- governance decision: approval/rejection/revocation for one exact resource revision and digest;
- execution authorization: separate authority for one governed execution, never implied by any of the above.

### 12.4 API and production trust remain blocked

The inspected `api.py` exposes lifecycle preparation under `/v1/lifecycle/preparations`, but does not compose `GovernanceDecisionService` into an authenticated profile/bundle approval route. The service module itself deliberately contains no HTTP endpoint, default grant, issuer mapping or production policy.

The deployment must still provide:
- a cryptographically verified principal resolver with issuer, audience, signature, expiry and key-rotation checks;
- explicit human-versus-service separation;
- a reviewed, least-privilege authorization resolver with project/resource scope and dedicated approval permissions;
- server-side wiring to the canonical resource resolver and decision service;
- read-only provider composition that verifies approval, exact digest, expiry, revocation and all required references.

The bearer token is service-to-service authentication; it is not proof of an individual approver's identity. The development identity adapter is not a production substitute. Do not expose an approval route, activate an OPC provider, or enable productive preparation based on the internal service foundation alone.

### 12.5 Current disposition

- Keep the existing SCC decision store/service and resource revision registry as the single internal foundations.
- Keep lifecycle preparation evidence separate and canonical.
- Do not add a second decision service, resource database, identity provider, approval API or audit subsystem.
- Complete domain schemas and provenance policy before accepting profile/bundle content as authoritative.
- Complete deployment identity and permission mapping before exposing approval.
- Complete the read-only OPC provider and negative acceptance tests before activation.
- Preserve the separate execution-authorization and single-authorization boundary.


> **Status correction — 2026-12-28:** Sections 5, 7, 10 and 11 below describe the earlier design/audit state and are superseded where they claim the SCC decision foundation is absent. Section 12 records the current implementation. The active blockers are deployment identity trust and permission mapping, authenticated API composition, complete profile/bundle domain schema and provenance, and the read-only OPC provider. The historical `/v1/human-decisions` endpoint is not an acceptable substitute for resource-scoped D3-D approval.


## 13. Verificación de identidad — precisión del estado (2026-12-28)

El repositorio sí incluye `DevelopmentIdentityProvider`, pero únicamente para `SCC_ENVIRONMENT=development` y con `SCC_DEV_IDP_ENABLED=true`. El servidor puede inyectar ese resolver mediante `create_deployment_app()`; la configuración de ejemplo lo deja desactivado. Este componente permite pruebas locales explícitas, no satisface el trust contract productivo ni acredita un proveedor externo de identidad humana.

La identidad de workload HMAC permanece separada y no equivale a una identidad humana. No se concederán permisos de aprobación a workloads por analogía. La API de decisiones D3-D seguirá cerrada hasta recibir un resolver humano de deployment y un callback de autorización por acción, proyecto y recurso. La composición futura debe usar exclusivamente `build_governance_decision_service()` y el SQLiteStore canónico.
