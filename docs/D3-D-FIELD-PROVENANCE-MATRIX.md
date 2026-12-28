# D3-D — Field authority and provenance matrix

Date: 2026-12-28
Status: implementation boundary; no productive provider or approval endpoint is enabled.

## Purpose

This matrix connects the existing SCC resource-revision foundation to the already-existing OPC typed contracts. It does not create a second source of truth. It records which existing component owns each field, whether that component currently persists it, and what must be true before a value may be consumed as authoritative input.

## 1. Project profile

Resource binding: `project_profile_revision` in the existing `GovernanceResourceStore`.
Approval binding: `GovernanceDecisionService` over the exact project, resource type, resource ID, revision and SHA-256 digest.
The resource revision is immutable; approval is separate and must not be embedded as mutable status in its content.

| Profile field | OPC consumer | Existing canonical source | Authority / provenance rule | Current status |
|---|---|---|---|---|
| project_id | ProjectContext.project_id, AgentIntake.project_id | SCC Project / assembled lifecycle context | Exact project scope; never model supplied | Exists |
| domain | ProjectContext.domain | None identified in SCC Project or Project Director records | Approved profile field with field-level source reference | Missing source |
| software_kind | ProjectContext.software_kind | None identified | Approved profile field with field-level source reference | Missing source |
| product_typology | ProjectContext.product_typology | None identified | Approved profile field with field-level source reference | Missing source |
| industry | ProjectContext.industry | None identified | Approved profile field with field-level source reference | Missing source |
| jurisdiction | ProjectContext.jurisdiction | None identified | Explicit authoritative source and source digest; never infer from user location | Missing source |
| project_phase | ProjectContext.project_phase | Route/intake and lifecycle contracts provide process phase, not necessarily domain project phase | Must distinguish domain project phase from Route A/B/C stage | Missing semantic owner |
| objectives | ProjectContext.objectives | Project Director objective records | Bind exact project/objective IDs and published objective/plan revision; retain source references | Partial |
| user_groups | ProjectContext.user_groups | None identified | Approved profile assertion with provenance | Missing source |
| scale | ProjectContext.scale | None identified | Explicit value or explicit unknown | Missing source |
| criticality | ProjectContext.criticality | None identified | Explicit value; OPC accepts LOW/NORMAL/HIGH/SAFETY_CRITICAL | Missing source |
| constraints | ProjectContext.constraints | Project Director plan/context may contain task-level constraints | Preserve source and distinguish project-wide from plan/task constraints | Partial |
| risks | ProjectContext.risks | No canonical profile source identified | Approved profile assertion with provenance | Missing source |
| assumptions | ProjectContext.assumptions | No canonical profile source identified | Approved profile assertion; never silently promote contextual statements | Missing source |
| unknowns | ProjectContext.unknowns | Derived during profile authoring/review | Explicitly list unresolved required facts; cannot substitute for required typed values | Required mechanism |
| authoritative_sources | ProjectContext.authoritative_sources | Per-field source references in profile | Every authoritative claim must point to an immutable source/version/digest | Missing schema |

### Profile validation

A profile revision must be a strict versioned object, not arbitrary JSON. It must:
- bind `project_id`, `profile_id`, positive schema version and profile revision identity;
- validate all ProjectContext required strings and enum constraints;
- contain at least one objective bound to the same project;
- carry a provenance entry for every authority-bearing field, including source type, stable source reference, source revision/version, source digest when available, author/principal and recorded time;
- represent unresolved claims in `unknowns` and reject them as substitutes for required OPC fields;
- reject unknown keys, duplicate list values, non-finite numbers, invalid digests and cross-project references;
- never infer jurisdiction, industry, domain or classification from project prose, Copilot, model output, catalog keyword matches or device location.

## 2. Preparation bundle

Resource binding: `preparation_bundle_revision` in the same `GovernanceResourceStore`.
Approval binding: a separate exact-revision decision. Project profile approval does not approve this bundle.

| Bundle field | Existing consumer | Existing canonical source | Authority / provenance rule | Current status |
|---|---|---|---|---|
| project_id | LifecyclePreparationInputs scope | SCC Project / assembled lifecycle context | Exact project scope | Exists |
| agent_id | AgentDefinition / AgentDirector | OPC agent catalog and approved project specialist definition | Must resolve in exact catalog version and project scope | Existing catalog; binding pending |
| catalog_version | AgentProfile / prompt manifest | OPC registry/catalog version | Exact immutable version | Existing contract |
| overlay_version | ContextOverlay.overlay_version | No approved SCC bundle source identified | Must bind overlay digest and source references | Missing approval-backed source |
| priorities | ContextOverlay.priorities | No canonical approved source identified | Approved overlay content, not user document/model generated | Missing |
| mandatory_requirements | ContextOverlay.mandatory_requirements | No canonical approved source identified | Approved overlay content | Missing |
| exclusions | ContextOverlay.exclusions | No canonical approved source identified | Approved overlay content | Missing |
| deliverables | ContextOverlay.deliverables | No canonical approved source identified | Approved overlay content | Missing |
| acceptance_criteria | ContextOverlay.acceptance_criteria | No canonical approved source identified | Approved overlay content | Missing |
| source_refs | ContextOverlay.source_refs | Underlying immutable project/policy sources | Must resolve and digest-check | Missing |
| model_profile_ref | LifecyclePreparationInputs.model_profile_ref | ModelGatewayConfig is environment configuration, not a project-approved profile registry | Resolve an approved named model profile; do not treat environment defaults as project approval | Partial / not authoritative |
| policy_ref | LifecyclePreparationInputs.policy_ref | No profile/bundle approval-backed policy catalog identified | Resolve exact policy revision/digest | Missing |
| tools_ref | LifecyclePreparationInputs.tools_ref | CAYU capability/tool catalog | Resolve exact allowed capability set/version; reference is not a grant | Missing approval binding |
| prompt_validation_policy | GovernedAgentPreparation prompt tests | OPC prompt tests exist | Bind validator/version and required test suite | Partial |
| effective interval / revocation | SCC governance decision/resource resolution | GovernanceDecisionService can expire/revoke exact resource approval | Use decision expiry/revocation; do not add mutable approval state to bundle | Foundation exists |

### Bundle validation

The bundle must be a strict versioned object with:
- exact project scope, bundle ID and schema version;
- one or more agent bindings, each tied to an exact catalog version;
- complete typed overlays for each selected agent, validated using the existing `ContextOverlay` contract;
- exact model profile, policy and tool capability references with immutable versions/digests;
- prompt-validation policy/version;
- source provenance for every overlay directive and policy/capability reference;
- no secret values, credentials, raw API keys or bearer tokens;
- no unknown keys or dangling/cross-project references.

## 3. Existing typed contracts and their limits

- `AgentIntake` already validates requester, request origin, problem, expected outcome, knowledge/integration/data domains, constraints, exclusions and non-empty success metrics. It is request-scoped and must be assembled from authenticated request plus persisted SCC evidence; it is not a project profile.
- `ProjectContext` already validates required classification strings, objectives, criticality enum, semantic context version, explicit unknowns and digest-bound lifecycle evidence. It does not itself prove field provenance or SCC approval.
- `ContextOverlay` already validates the selected agent ID, priorities, mandatory requirements, exclusions, deliverables, acceptance criteria, source refs and semantic overlay version. Its docstring explicitly requires trusted project-specific directives; type validity is not approval.
- `ModelGatewayConfig` reads deployment environment values for base URL, model, optional API key, timeout and token limit. It configures a model transport; it is not a project-level model profile or SCC approval record.
- `LifecyclePreparationInputs` is a typed composition DTO. Its trusted provider is responsible for authoritative resolution; the DTO does not create authority by being typed.

## 4. Canonical source and provenance decision

No second store is required. Use:
1. SCC Project and existing Project Director objective/plan records for their current, limited domains.
2. Existing route/intake store only for selected Route A/B/C identity and route-phase catalog, not domain classification.
3. Existing OPC catalog for agent definitions and exact catalog versions.
4. Existing CAYU capability catalog for tool capability identity, without granting use.
5. Existing environment ModelGatewayConfig only for transport configuration; a separate approved model-profile reference must resolve to a governed profile before preparation.
6. Existing GovernanceResourceStore for immutable profile and bundle revisions.
7. Existing GovernanceDecisionService for exact revision approval/rejection/revocation.
8. Existing lifecycle-preparation evidence store for the immutable result of one preparation attempt.

No current canonical source was identified for project classification fields, approved overlay content, project-scoped model profile, policy revision or approved tool capability set. Those are explicit blockers, not permission to synthesize values.

## 5. Read-only provider contract

The OPC provider may return `LifecyclePreparationInputs` only after it:
1. resolves exact immutable profile and bundle revisions by project/resource/revision;
2. recomputes both canonical digests and resolves current non-expired, non-revoked approval for each exact binding;
3. validates strict domain schemas and every field-level provenance reference;
4. resolves objective/plan/task membership from canonical SCC context and verifies scope;
5. builds `AgentIntake` from the authenticated request and persisted request/task evidence;
6. builds `ProjectContext` only from approved profile fields and binds the exact request ID;
7. resolves each `ContextOverlay` and its agent/catalog version from the approved bundle;
8. resolves model/policy/tools references by immutable identifier/version/digest;
9. rejects any missing, stale, revoked, ambiguous or cross-project reference;
10. performs no writes, approvals, authorization, dispatch, event enqueue or CAYU side effect.

The provider must be read-only. It must not create resource revisions on demand or approve them.

## 6. Test matrix required before activation

- Strict schema: missing/extra fields, wrong types, empty required values, duplicate list values, malformed digests, oversized content and non-finite numbers.
- Provenance: missing source, wrong source revision/digest, mismatched field binding, untrusted source class and cross-project source.
- Governance: no revision, DRAFT, no approval, REJECT, expired approval, REVOKE, superseding revision, changed digest and decision bound to another resource type.
- Bundle: missing agent, wrong catalog version, missing overlay, incomplete overlay, wrong agent overlay, dangling model/policy/tools refs and revoked referenced artifact.
- Scope: wrong project/request/objective/plan/task; stale request context; user/Copilot text attempting to override approved fields.
- Determinism: identical approved revisions and identical canonical request context produce identical typed inputs and context digest.
- Read-only: provider leaves resource revisions, decisions, lifecycle evidence, authorization and dispatch records unchanged.
- Integration: API + provider + canonical SQLite readback; no worker or CAYU task creation.

## 7. Activation gates

The following remain disabled until evidence exists:
- resource approval HTTP command;
- production principal/issuer and human approver mapping;
- read-only provider composition;
- productive lifecycle preparation using these resources;
- Snapshot, execution authorization and dispatch as a consequence of this preparation.

The resource store and decision service are persistence foundations only. This matrix does not claim domain schemas, identity trust, approval API, provider, host integration or E2E are implemented.

## 8. Implementation increment — strict validators (2026-12-28)

Added `scc_core.governance_resource_schemas` with strict v1.0.0 validators for project profiles and preparation bundles. The validators reject missing/extra keys, invalid types, duplicate collection entries, cross-project scope, unsupported criticality, missing per-field provenance, malformed source digests, incomplete overlays and duplicate agent bindings. They validate domain structure only; they do not approve, resolve external references, authenticate the author, or grant capabilities.

`GovernanceResourceStore.validate_revision()` now performs immutable revision readback/digest verification and then applies the matching domain validator. The generic `create_revision()` remains backward-compatible and may store drafts or historical generic JSON; this is intentional because persistence is not approval and old revisions must remain readable. Only the validated read path is suitable for a future provider.

Tests added in `tests/test_governance_resource_schemas.py` cover valid v1 payloads and negative cases for missing provenance, cross-project scope, extra fields, duplicate agents, incomplete overlays and unsupported resource types.

### Remaining gates after this increment

- Tests have been authored but have not yet been executed by CI on this commit.
- The validators do not yet resolve source references against canonical repositories or verify their source digests against those repositories.
- The provider does not yet consume `validate_revision()`; it remains uncomposed.
- Exact approval resolution, issuer trust, permission mapping and authenticated approval API remain separate gates.
- No production preparation, Snapshot, authorization or dispatch is enabled.

## 9. Implementation increment — approved resource resolver (2026-12-28)

Added `scc_core.approved_governance_resource_resolver.ApprovedGovernanceResourceResolver`. It requires the canonical `SQLiteStore`, the matching `GovernanceResourceStore` and an explicitly injected trusted source resolver. It does not contain a source registry, identity provider, approver roster or policy defaults.

For a requested resource, it:
1. resolves the current immutable revision;
2. optionally rejects a caller-requested revision that is no longer current;
3. reads the exact revision back, verifies its stored canonical digest and validates its v1 domain schema;
4. resolves every field/overlay provenance tuple against the injected source resolver and compares type, stable reference, version and declared digest;
5. checks that declared `source_refs` do not omit provenance source references when that list is supplied;
6. re-reads the current binding to detect a concurrent superseding revision;
7. asks the existing `SQLiteStore.resolve_governance_approval()` for a live decision bound to the exact project/type/resource/revision/digest;
8. returns the resource and approval evidence as a read-only resolution.

A newer revision invalidates a request to resolve an older revision, even if the old revision once had an approval. The resolver does not mutate data, approve resources, create lifecycle evidence, authorize execution or dispatch CAYU.

Tests in `tests/test_approved_governance_resource_resolver.py` cover approved resolution, missing approval, superseded revision, unresolved provenance and mismatched source digest.

### Known integration boundary

No canonical deployment source resolver has yet been identified for all profile fields and preparation-bundle overlay sources. Therefore the resolver is implemented as a strict injectable boundary, not wired into the lifecycle preparation adapter. The next step is to map each source type to its actual owning SCC/OPC repository and provide a deployment-owned resolver; references must not be treated as verified merely because they are syntactically valid.

CI has not yet reported runs for the current commit. No deployment or productive lifecycle preparation is enabled.

## 10. Source-owner inspection — actual repository findings (2026-12-28)

The source-owner inspection distinguishes existing implementations from identifiers that are only passed through:

| Data / reference | Actual owner found | What the code proves | What it does not prove |
|---|---|---|---|
| Agent identity and catalog version | `opc_agents.registry.AgentRegistry`, loaded from packaged `catalog.json` | Read-only catalog; exposes `ids()`, `group()` and `version`; AgentDirector resolves profiles against it | No SCC approval of a project-specific agent binding; catalog version is not a policy grant |
| Agent selection | `opc_agents.agent_director.AgentDirector` | Uses the catalog and returns a recommendation requiring human review | Keyword match is not proof of domain suitability or authority |
| ProjectContext | `ProjectContext` dataclass in AgentDirector | Enforces non-empty classification strings, objectives, enum criticality and explicit unknowns | No persistence, field provenance, project-profile approval or source digest verification |
| ContextOverlay | `ContextOverlay` dataclass in AgentDirector | Enforces agent binding, non-empty priorities/deliverables/acceptance criteria and stores `source_refs` | No persistent approved overlay registry or source resolver |
| Prompt model profile | `PromptManifest.model_profile_ref` and `AgentAssignment` | A string reference is carried into manifests/assignments | No immutable model-profile registry or resolver was found in the inspected OPC contract |
| Policy/tools | `policy_ref` and `tools_ref` on assignment/compile interfaces | Non-empty strings are carried into the prompt/assignment contract | No policy revision resolver or capability-grant resolver was found in this OPC path |
| Model transport | SCC `ModelGatewayConfig` | Environment-backed endpoint/model/credentials and transport configuration | Not a project-approved immutable model profile |
| Project objectives/plans/tasks | SCC Project Director and lifecycle context | Canonical project records and published plan/task scope are assembled into lifecycle context | Not a complete authoritative source for all domain classification fields |

### Consequence for implementation

The packaged OPC catalog can be resolved deterministically by exact catalog version and agent ID; it should not be copied into a second governance registry. A preparation bundle may bind to that packaged catalog version, but a provider must reject a mismatch between the approved bundle's version and the loaded catalog version.

The current `ProjectContext` and `ContextOverlay` classes are validation DTOs, not repositories. The repository inspection did not identify a canonical persisted source for all domain profile values or project-specific overlays. Similarly, `model_profile_ref`, `policy_ref` and `tools_ref` are references passed through the OPC preparation path, not resolvable approvals. Do not implement a provider that simply accepts these strings.

Accordingly, the source resolver can be implemented now for existing SCC-owned source types only where a stable read API and version/digest contract are verified. For fields with no source owner, the correct state remains unresolved and the provider must fail closed. The next integration work is to expose narrow read-only adapters from existing owning stores and pin the packaged OPC catalog version; no duplicate registry is justified.

## 11. OPC input provider — approved resource mapping (2026-12-28)

Added `packages/opc_agents/src/opc_agents/approved_lifecycle_inputs.py` and tests in `packages/opc_agents/tests/test_approved_lifecycle_inputs.py`.

The provider maps the exact approved Project Profile into the existing `ProjectContext` DTO and the exact approved Preparation Bundle into existing `ContextOverlay` DTOs. It verifies:
- the project and request IDs come from the assembled SCC context;
- the bundle is inside its timezone-aware effective interval;
- each agent ID exists in the installed read-only OPC catalog;
- each bundle `catalog_version` equals the installed catalog version;
- a trusted intake resolver returns the existing `AgentIntake` for the exact project/request;
- a mandatory injected capability resolver resolves model profile, policy and tools to exact references in APPROVED state with SHA-256 content digests.

The provider returns the existing `LifecyclePreparationInputs`; it does not call the lifecycle adapter, persist a preparation, approve a result, authorize, dispatch or create CAYU work.

**Important remaining gate:** no concrete canonical capability resolver for model profile, policy and tools has been identified. The provider therefore requires this dependency explicitly and fails closed when absent or incomplete. Likewise, a deployment must inject an intake resolver backed by the existing trusted intake owner. This is a typed mapping seam, not proof that the deployment can yet produce valid inputs.

Tests are authored but not executed locally in this workflow. CI status must be checked against the final branch HEAD before declaring validation.

## 12. Capability-owner audit — model, policy and tool references (2026-12-28)

A targeted repository search and source inspection found no canonical `ModelProfileStore`, `PolicyStore`, `ToolRegistry`, `model_profiles`, `policy_versions` or `tool_capabilities` implementation in the inspected SCC-CAYU code.

What exists:
- `scc_core.model_gateway_config.ModelGatewayConfig` reads `SCC_MODEL_BASE_URL`, `SCC_MODEL_NAME`, timeout, token limit and optional API key from environment. It builds an OpenAI-compatible transport and can check provider availability. This is deployment transport configuration, not a project-scoped immutable model profile and not an approval record.
- OPC `AgentDirector.compile_prompt()` and `AgentAssignment` carry non-empty `model_profile_ref`, `policy_ref` and `tools_ref` strings. They do not resolve those references or prove grants.
- `SpecialistAssignmentStore` persists policy/tools references alongside an already existing live execution authorization, but does not resolve policy versions or tool capabilities. It is downstream assignment evidence, not a capability registry.
- `ProjectContextSnapshotBuilder` resolves accepted project memory, baseline, prompt package and their source digests. It does not resolve model profiles, policies or tool grants.

No new registry was created. The correct conclusion is that the capability owners are absent from the inspected repository path; a synthetic in-repo resolver would only disguise that gap.

### Hardened OPC capability resolver contract

The existing injected `capability_resolver(kind, ref, project_id)` now must return:
- exact `ref` and exact `project_id`;
- non-empty immutable `version`;
- `status == APPROVED`;
- non-empty `approval_ref`;
- lowercase SHA-256 `content_digest`.

The provider rejects missing, cross-project, unapproved or incompletely bound capability results. These are interface checks only; trust still depends on the injected resolver being backed by the actual authoritative owner and verifying the approval record and content digest.

Tests added for cross-project capability scope and missing approval binding. No local execution or successful CI run is claimed. Model/policy/tool resolution remains a deployment blocker until real owners and read APIs are supplied.

## 13. Correction and reconciliation — existing SCC Model Registry (2026-12-28)

The previous source-owner note saying no model registry was identified was too broad. The repository does contain the SCC-owned Model Registry:
- `scc_core.model_registry.ModelRegistry`;
- `scc_core.model_registry_models.RegisteredModel` and `ModelCapability`;
- `scc_core.model_registry_store.ModelRegistryStore`;
- `scc_core.model_registry_selection`;
- `scc_core.model_registry_api`.

It supports register/get/list/resolve, declared/inferred/verified capability metadata and deterministic model selection based on verified capabilities and optional observed TPS/context constraints. The API exposes model listing/detail, registration, capability verification, selection and ranking.

**What it does not currently establish for this D3-D provider:**
- project-scoped immutable model profile revisions;
- append-only content-digest history for model records (the store updates an existing model row on conflict);
- a project approval record bound to a model profile version and digest;
- a trusted resolver binding a bundle's `model_profile_ref` to that exact approved profile;
- equivalently verified immutable policy revisions or tool capability grants.

`ModelGatewayConfig` remains separate: it configures endpoint/model transport from environment variables. It must not be treated as a model profile or approval.

The contract `docs/contracts/SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md` defines interoperability for 15 capabilities and explicitly distinguishes a contract from proven integration. `docs/strategy/CAPABILITY_ECOSYSTEM.md` describes a target capability declaration; it does not implement a general tool registry. SCC Model Registry must not be duplicated by a new model catalog.

**Decision:** preserve and reuse ModelRegistry as the canonical model inventory and capability-evidence source. Do not treat its mutable row as an approved profile revision. The bundle approval binds a reference string only; until that reference is resolved and digest/version pinned by a governed immutable profile, the model portion of the preparation bundle remains blocked. Policy and tools remain separately unresolved. No synthetic registries or default approvals are added.

## 14. Reconciliation of policy, tools and prompt-validation references (2026-12-28)

Further source inspection narrows the previous broad statement that policy and tool owners were absent.

### Model inventory versus approved model profile
The SCC Model Registry is the canonical model inventory and capability-evidence source. It is mutable and not project-approval-bound, so it cannot alone satisfy the preparation bundle's approved, immutable `model_profile_ref`. No parallel model registry is to be created.

### CAYU capability catalog
`cayu-app/capabilities/catalog.py` implements `CapabilityCatalog`, `CapabilityDescriptor`, `AuthorizationScope` and `CapabilitySelector`. It selects descriptors by operation, availability, enabled state, capability ID and operations in an already verified SCC authorization scope. This is a CAYU-owned in-memory planning primitive. Its module explicitly says it does not execute tools, authenticate SCC decisions or grant permissions; persistence/discovery is an adapter concern. The integration contract also records that it is not wired to authenticated SCC admission or dispatch. Therefore it is not yet a durable, project-approved toolset resolver for `tools_ref`.

### SCC policy
`scc_core.cayu_opportunity_policy.OpportunityEvaluationPolicy` is a real, fail-closed SCC policy for the bounded `opportunity.evaluate` action. It verifies an exact execution authorization through an injected verifier, including project/plan/task/principal, digest, expiry, revocation, action and token ceiling. It is not a general preparation policy registry and cannot resolve arbitrary bundle `policy_ref` values. Governance decision services also require server-owned authorization resolvers, but their existence does not imply a generic policy-version repository.

### Prompt validation policy
The preparation bundle schema requires `prompt_validation_policy_ref`, but repository search found no `PromptValidationPolicy`, `prompt_validation_policy_ref` consumer, or versioned policy evaluator in OPC. `AgentDirector.compile_prompt()` runs a fixed set of structural checks and returns `PromptTestResult`; it does not accept or resolve a policy reference. `LifecyclePreparationInputs` and `LifecyclePreparationEvidence` currently omit the bundle's prompt-validation policy reference.

**Required disposition:** do not silently ignore this field or claim that the existing structural checks implement a separately approved validation policy. Keep preparation blocked until the project decides and implements a concrete owner/evaluator contract. If the reference is intended only as a future declaration, change the bundle contract/schema explicitly through a versioned decision rather than treating it as consumed.

### Capability resolver status
The provider's strict `capability_resolver` interface is a fail-closed contract, not an implemented owner adapter. A valid response must be backed by the authoritative owner and return exact project/ref, immutable version, approval reference, status and content digest. Current owners found:
- model inventory: SCC Model Registry (does not yet provide approved immutable project profile);
- action-specific policy: SCC OpportunityEvaluationPolicy (not generic preparation policy);
- capability planning: CAYU CapabilityCatalog (in-memory, not authenticated/persisted approved bundle resolver);
- prompt validation policy: no implementation found.

No adapters are fabricated and no lifecycle preparation activation is permitted.

## 15. Prompt-validation policy — implementation contract and gate (2026-12-28)

The source audit confirms that `prompt_validation_policy_ref` is mandatory in the v1 preparation bundle but is not consumed by the current provider, lifecycle adapter, `GovernedAgentPreparation` or `AgentDirector.compile_prompt()`. Existing `PromptTestResult` checks are fixed structural checks; they are not an evaluator for a separately approved policy.

### Required separation of responsibilities

1. **Resolve policy:** SCC's approved-resource resolver must resolve the exact project-scoped resource revision, content digest, approval and revocation/effective state. The bundle reference alone is not proof of approval.
2. **Evaluate policy:** a policy-owned evaluator must evaluate the exact generated prompt manifest(s) and their bound project/request/agent/catalog/overlay/context digests. It must return a typed result; an LLM-produced self-assessment cannot be the sole pass authority.
3. **Record evidence:** preparation evidence must bind the exact policy resource ID, revision, digest, approval reference, evaluator identity/version, evaluated manifest IDs/digests and per-check results. Any change in policy or manifest creates a different preparation evidence digest.
4. **Gate readiness:** preparation may be marked ready for SCC review only when both existing structural checks and all required policy checks pass. Missing evaluator, unsupported policy version, incomplete result, mismatch or evaluator error must fail closed.
5. **Preserve authority:** evaluator PASS means only that the declared prompt checks passed. It does not approve the prompt, agent, profile, bundle, tools, execution or dispatch. SCC retains the human/governance decision.

### Required evaluator contract before code integration

A future adapter must expose a narrow typed operation equivalent to:

- input: exact policy content and binding; immutable prompt manifest content/digest; project/request/agent identity; catalog, overlay and context digests;
- output: policy reference/revision/digest; evaluator ID/version; manifest ID/digest; deterministic check identifiers and boolean outcomes; structured findings; canonical result digest;
- invariants: reject cross-project or cross-request scope, unknown checks, missing mandatory checks, duplicate check IDs, stale policy, changed manifest digest, untrusted policy content, and partial/ambiguous results.

The adapter must be supplied by the owner of the policy implementation and invoked by the preparation composition root. Do not put arbitrary policy code from a JSON resource through `eval`, dynamic imports or shell execution. A declarative policy schema with a closed set of versioned checks is preferable; each check must have a deterministic implementation and explicit version.

### Current decision

No policy owner/evaluator was found in the inspected repository. The existing competence evaluation runner is for agent/model competence fixtures and is not a prompt-policy evaluator; reusing it would conflate distinct contracts. No generic policy engine or second registry is justified by current evidence.

**Implementation remains blocked.** Do not add a guessed evaluator, do not silently drop `prompt_validation_policy_ref`, and do not mark preparation ready from the existing structural checks alone. The next implementation must begin only after the policy's owner, supported schema/check vocabulary and deterministic evaluator contract are accepted. The provider omission is recorded as a defect to fix together with that integration, not by adding a metadata-only field.



## 16. Auditoría de la frontera de persistencia y aprobación para Prompt Validation Policy — 2026-12-28

Se inspeccionaron directamente los contratos implementados en:

- `scc_core/governance_resources.py`;
- `scc_core/governance_decision_service.py`;
- `scc_core/approved_governance_resource_resolver.py`;
- `scc_core/governance_resource_schemas.py`;
- `opc_agents/approved_lifecycle_inputs.py`;
- `opc_agents/lifecycle_preparation.py`.

### Hallazgo de implementación

La infraestructura reutilizable existe, pero su vocabulario está cerrado actualmente a dos tipos de recurso: `project_profile_revision` y `preparation_bundle_revision`. La restricción aparece en más de una frontera y no basta con añadir un validador:

1. `GovernanceResourceStore._RESOURCE_TYPES` y el CHECK SQL de `governance_resource_revisions.resource_type` admiten sólo esos dos tipos.
2. `GovernanceDecisionService._RESOURCE_TYPES` admite sólo esos dos tipos para decisiones APPROVE/REJECT/REVOKE.
3. `validate_governance_resource()` no reconoce un recurso de política de validación de prompts.
4. `ApprovedGovernanceResourceResolver._verify_provenance()` sólo tiene verificación de procedencia específica para perfil y bundle; otros tipos pasan al validador genérico, que actualmente los rechaza.
5. `LifecyclePreparationInputs` y `LifecyclePreparationEvidence` no transportan la revisión/digest/aprobación de `prompt_validation_policy_ref`; el provider tampoco resuelve esa referencia.

Por tanto, la infraestructura de revisiones/aprobaciones no soporta todavía una tercera clase de recurso. No se debe intentar almacenar la política bajo `policy_ref` ni bajo `preparation_bundle_revision`: esos campos representan contratos distintos y producirían una aprobación ambigua.

### Reutilización obligatoria y cambios coordinados futuros

No se requiere un nuevo store ni un ledger adicional. Si se acepta SCC Governance como owner del recurso de política, la integración debe extender coordinadamente el mismo mecanismo existente:

- añadir un tipo explícito `prompt_validation_policy_revision` a la allowlist y al CHECK SQL, con migración compatible y prueba de apertura de bases existentes;
- permitir ese tipo en el servicio de decisiones sólo después de definir la acción/policy authorization exacta para aprobarlo;
- definir un schema cerrado, versionado y con vocabulario finito de checks; rechazar checks desconocidos, duplicados, parámetros no soportados y campos extra;
- validar procedencia con el mismo source resolver confiable y aprobación exacta revision+digest;
- incorporar al resultado OPC el binding exacto de la política y la evidencia por manifest/evaluator;
- probar revocación, expiración, supersession, scope incorrecto, digest cambiado y compatibilidad SQLite.

### Separación de owner y evaluator

SCC Governance puede ser owner del contrato, la persistencia y la aprobación del recurso. Eso no demuestra que exista un evaluador. El evaluador debe ser una implementación determinista, versionada y explícita de los checks permitidos, no un intérprete de código ni una autoevaluación del modelo. Su ubicación de ejecución y responsabilidad de mantenimiento todavía requieren una decisión técnica registrada; no se presume que `AgentDirector`, `PromptTestResult`, el evaluador de competencia o `OpportunityEvaluationPolicy` puedan asumir ese rol.

### Decisión de esta auditoría

No se modificó el código de runtime ni se añadió un tercer tipo sin tener definido el schema/check vocabulary y el evaluator contract. Se confirma un defecto concreto: el bundle v1.0.0 exige `prompt_validation_policy_ref`, pero no existe una ruta implementada para resolverlo como recurso aprobado ni para evaluarlo. La preparación debe permanecer fail-closed y no puede declararse lista para revisión SCC basándose sólo en checks estructurales.

**Siguiente incremento:** definir y aprobar el contrato v1 de `prompt_validation_policy_revision` (campos, checks permitidos, semantics y evaluator ownership); después implementar en un único cambio coordinado la migración/allowlists, validación, decisión, resolución, evaluación, evidence binding y pruebas negativas. No activar lifecycle preparation, worker, Snapshot, autorización ni dispatch productivo.


### Contrato técnico v1 redactado — 2026-12-28

Se creó `docs/contracts/PROMPT-VALIDATION-POLICY-V1.md`. El contrato deriva sus nueve check IDs de las condiciones existentes en `AgentDirector.compile_prompt()` y exige que el evaluator los recalcule sobre el manifest, no que confíe en `PromptTestResult`. Define schema cerrado, binding exacto de aprobación SCC, entrada/salida tipada, digest determinista, gate fail-closed y pruebas negativas. Es una propuesta técnica, no una aprobación de gobierno ni una implementación. No se cambió runtime.


## 17. Implementación parcial del contrato Prompt Validation Policy v1 — 2026-12-28

Se implementó en `governance_resource_schemas.py` el validador cerrado `validate_prompt_validation_policy()` y su dispatch desde `validate_governance_resource()`. Se validan schema version, project scope, evaluator ID/version, timestamps timezone-aware, intervalo, checks permitidos/únicos/obligatorios, parámetros vacíos y provenance. Se amplió `GovernanceResourceStore` con el tipo `prompt_validation_policy_revision` y migración SQLite transaccional que reconstruye únicamente la tabla de revisiones para ampliar su CHECK, preservando filas, secuencia y restricciones de inmutabilidad. `GovernanceDecisionService` acepta ese tipo bajo el authorization_resolver ya inyectado; `ApprovedGovernanceResourceResolver` verifica su provenance exacta con el source_resolver confiable. Se añadieron pruebas de schema y persistencia. No hay ejecución local de pruebas ni CI concluido en este momento. El evaluator OPC y LifecyclePreparationInputs/Evidence aún no consumen esta política; el recurso no habilita readiness por sí solo.


## 18. Evaluador OPC y cierre de persistencia de aprobación — 2026-12-28

Se añadió `packages/opc_agents/src/opc_agents/prompt_validation.py` con `PromptManifestValidator` v1.0.0. El evaluador consume una vinculación read-only de `ApprovedGovernanceResourceResolver`, exige recurso `prompt_validation_policy_revision`, revisión/digest, resolución `APPROVED_CURRENT_REVISION_READ_ONLY`, decisión exacta `APPROVE`, vigencia temporal, evaluator ID/versión y cobertura exacta de los nueve checks. Recalcula cada condición y el digest del manifest; no confía en `PromptTestResult`, no aprueba ni despacha.

La inspección del camino de persistencia reveló que ampliar sólo `GovernanceDecisionService` era insuficiente: `SQLiteStore` conservaba su propio CHECK SQL y allowlist de dos tipos. Se amplió el CHECK del ledger `governance_resource_decisions` mediante migración transaccional preservando filas, índice, triggers append-only y referencias de revocación; también se amplió `resolve_governance_approval`. Se añadió prueba de aprobación exacta para el nuevo tipo. El validador de policy ahora exige el conjunto completo de nueve checks, no un subconjunto.

Estado pendiente: el evaluador aún no está conectado a `GovernedAgentPreparation`/`LifecyclePreparationInputs`/`LifecyclePreparationEvidence`; por tanto no cambia readiness. CI de estos commits aún debe concluir.


## 19. Integración del evaluador al lifecycle OPC — 2026-12-28

`GovernedAgentPreparation.prepare()` acepta ahora una vinculación aprobada de política SCC y ejecuta `PromptManifestValidator` para cada manifest generado. En el camino de lifecycle confiable, `build_lifecycle_preparation_adapter()` exige esa vinculación; si falta, no produce readiness preparado. `build_approved_lifecycle_input_provider()` resuelve el recurso `prompt_validation_policy_revision` mediante `ApprovedGovernanceResourceResolver`, separado de `policy_ref` de ejecución y de `tools_ref` CAYU.

`PreparedAgentWork` conserva resultados tipados por manifest. `LifecyclePreparationEvidence` incluye el binding de política (resource/revision/digest/decision ID), evaluator ID/versión y digest/pass por manifest dentro del digest de evidencia. Las rutas de bajo nivel de preparación conservan compatibilidad explícita sin aprobación sólo para pruebas/composición no productiva; el adapter de lifecycle autenticado fija el gate como obligatorio.

Se reforzó el evaluador para verificar que la decisión APPROVE coincida exactamente con proyecto, resource type, resource ID, revisión y content digest, y para rechazar expiración. CI anterior mostró fallos reales: outcomes serializados como dicts en vez de objetos tipados y fixtures de provenance incompletos. Se corrigió el primer caso y se actualizaron los fixtures del resolver para reflejar el contrato exacto. La ejecución de CI del HEAD más reciente aún debe confirmarse.
