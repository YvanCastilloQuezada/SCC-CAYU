# Specification validation scope contract

**Status:** implementation decision recorded; code migration pending  
**Branch:** `feat/p1-p10-world-class-foundation`  
**Authority:** SCC route/phase contracts  
**Execution:** native CAYU 0.28.0 tasks and worker  
**Persistence:** existing CAYU ArtifactStore and SCC DesignStandardStore

## 1. Incident evidence

At PR #82 HEAD `527bd64933eae430ad62f4f0484de4e24ef6de57`, GitHub Actions run
`52920409699` completed with:

- `cayu-app`: 2 failed, 175 passed.
- `opc_agents`: passed.
- `scc-container`: passed.
- `scc_governance`: passed.

Both CAYU failures were real process-boundary specification tests. Their two
Director assignments produced two contributions, while
`_validate_bundle_for_route()` applied the complete Route A dossier adapter.
The adapter correctly rejected the absence of all eight mandatory Route A
sections. This is not a worker, SQLite, SCC publication or readback failure:
the test never reached publication.

## 2. Root cause

The current model conflates three different scopes:

1. **Phase specification:** the deliverables required by one lifecycle phase
   (for example A6).
2. **Complete route dossier:** the aggregate deliverables required to satisfy
   the full Route A/B/C dossier contract.
3. **Specialist assignment:** the work assigned to one catalog agent.

Current contracts encode a single `section_id` on each
`SpecificationSectionRequest` and `SpecificationPromptEntry`, and a single
`scope` string on each `SpecificationContribution`. The Route A adapter
derives section coverage from that contribution scope. The coordinator then
unconditionally applies the complete route adapter to every plan.

The enterprise E2E uses two specialist roles (business analyst and solution
architect). It is valid to preserve those two distinct specialists; it is not
valid to claim that two single-scope contributions satisfy eight sections.

## 3. Binding design decision

Do not weaken the full-route adapter and do not fabricate contributions.

Introduce an explicit, digest-bound validation scope on the immutable
specification plan:

- `PHASE_SPECIFICATION`: validate only the exact section set authorized by
  the SCC phase contract and recorded in the plan.
- `COMPLETE_ROUTE_DOSSIER`: apply the existing strict Route A/B/C adapter,
  including all mandatory sections.

The scope must be supplied by the trusted SCC lifecycle context. It must not
be inferred from a test name, environment variable, free-form prompt, route
alone, or a caller-controlled boolean.

For a complete Route A dossier, retain the eight required sections:
`functional`, `technical`, `data`, `security`, `ux`, `operations`,
`testing`, and `acceptance`.

For a phase specification, required section IDs must come from the authoritative
SCC phase contract. The current two-section fixture is not itself proof that
those two sections are the correct complete A6 scope. A6 and A7 must remain
distinct phase identities and artifact types.

## 4. Preserve two specialists without losing section traceability

The target model distinguishes:

- distinct specialist identities;
- task assignments;
- contributions;
- section coverage;
- requirement ownership.

A specialist may contribute requirements to more than one section only when
each requirement carries an explicit, validated `section_id`. The aggregate
bundle must prove exact coverage of the required section set, with at least one
typed requirement and acceptance criterion in each required section.

A contribution's broad `scope` must not be overloaded as a multi-section
delimiter. Section identity belongs on each requirement (or an equivalent
typed section record), and must be included in canonical serialization and
digest computation. Existing v1 digest compatibility must be preserved for
legacy records that do not carry the additive field.

Task traceability must bind every contribution to its CAYU task, executor,
claim generation, agent, manifest digest, requirement IDs and section IDs.
No requirement may be counted toward a section merely because its contributor
has a particular role.

## 5. Required implementation sequence

1. Add the typed validation-scope contract to the prompt plan and include it in
   the plan digest.
2. Resolve the allowed phase section set from the trusted SCC phase envelope;
   reject missing, extra, duplicated or mismatched phase identities.
3. Add additive per-requirement section identity with backward-compatible
   canonical serialization.
4. Update bundle validation and traceability to derive section coverage from
   typed requirement records.
5. Keep complete-route validation strict and unchanged in effect.
6. Add negative tests for absent sections, invented phase scope, cross-phase
   section substitution, duplicate section assignments, detached requirement
   identity and digest tampering.
7. Update the two-specialist, independent-process E2E to publish only after
   phase-scope validation succeeds. Preserve the exact two specialist roles
   and count; do not create six synthetic agents or eight fake contributions.
8. Verify SCC artifact persistence and authenticated readback, including
   project/request identity, artifact type, content digest, evidence references
   and `PENDING_SCC_REVIEW`. Keep approval, Snapshot and execution authorization
   false.
9. Add a separate A7 artifact contract and E2E before claiming A7 support.
10. Run CI and report results against the exact resulting HEAD SHA.

## 6. Acceptance criteria

- A phase-scoped bundle is accepted only for the exact phase contract in its
  verified SCC envelope.
- A complete Route A dossier is rejected unless all eight mandatory sections
  have typed requirement coverage.
- Two specialist identities can cover multiple sections without synthetic
  specialist identities or untyped scope strings.
- Every section claim is traceable to actual requirement records and evidence.
- The bundle, plan and published artifact digests are reproducible.
- Publication never grants SCC approval, creates a Snapshot or authorizes
  execution.
- A6 and A7 artifacts cannot be interchanged.
- All critical negative tests fail closed.

## 7. Explicit non-goals

This change does not create another worker, queue, store, registry, runtime,
governance authority or authorization path. It does not change Route A's
eight-section completeness requirement, and it does not turn phase publication
into approval or dispatch.


## 8. Implementation increment — typed section identity

The following code changes are now present on the PR branch:

- `SpecificationRequirement.section_id` added as an additive typed field.
- Empty `section_id` is omitted from canonical payloads, preserving legacy
  contribution v1 digests.
- The structured CAYU contribution output schema accepts the optional field.
- Traceability normalization retains requirement-level section identity.
- Route A/B/C adapter coverage checks now consider explicit requirement
  `section_id`, falling back to the legacy contribution scope only when the
  requirement has no explicit section.
- Route B/C section-specific lookup filters requirements by their effective
  section rather than assuming one section per specialist contribution.
- Unit tests cover multiple section identities in one contribution, invalid
  section identity type and legacy digest compatibility.

This increment does **not** yet implement the trusted SCC phase-scope envelope,
does not yet change the two-specialist E2E fixtures to provide typed section
coverage, and does not prove the enterprise publication/readback path. The
complete-route adapters remain fail-closed. The next required increment is to
bind the exact required section set and phase identity into the immutable
Director plan and its digest, then validate the returned contribution against
that plan before assembly/publication.


## 9. Canonical Route A phase reconciliation — blocking correction

A cross-check against `docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md` and
`packages/opc_agents/src/opc_agents/phase_identity.py` found that the
specification-context implementation's A6/A7 labels do not match the canonical
12-phase route:

- Canonical A6 is `scc_decision` / **Decisión SCC**.
- Canonical A7 is `definition_planning` / **Definición y planificación**.
- The current specification context assembler and service instead label A6
  `DEFINICION_PRODUCTO_REQUISITOS` and A7
  `DISENO_UX_UI_ARQUITECTURA`.

This is a phase-ownership mismatch, not a naming-only discrepancy. A6 is the
human SCC decision gate and must not be used as a CAYU requirements-production
phase. Requirements, scope, UX/UI, architecture, ADRs and planning belong to
the canonical A7 definition/planning package, subject to SCC's existing
predecessor and review gates.

Consequences:

1. Do not implement or accept a phase-scoped A6 specification plan.
2. Reconcile the SCC context envelope, lifecycle phase catalog, service,
   artifact types and tests so the canonical A7 owns definition/planning work.
3. Keep the A6 decision as an SCC-owned decision artifact/gate; CAYU specialist
   output cannot substitute for or approve it.
4. The A7 context contract must bind the canonical identity
   `route_a.canonical.a7.v1` and `route_a.canonical.v1`, not infer phase
   identity from ordinal alone.
5. A7's allowed section set must be supplied by an authoritative SCC phase
   contract. The current envelope does not contain a typed required-section
   contract, so no A7 section set is asserted by this increment.
6. Keep A8 Snapshot/authorization closed until A7's full definition package is
   accepted by SCC.

This finding supersedes the earlier assumption in sections 2–5 that the
requirements specification could be treated as A6. No implementation status
should describe A6 requirements publication as canonical Route A conformance.

**Status:** confirmed source-level mismatch; code reconciliation pending.


## 10. Fail-closed phase ownership guard

The invalid handoff was blocked in code:

- The requirements-only SCC handoff now rejects canonical A6 because A6 is
  the SCC-owned decision gate.
- The same handoff rejects A7 because a requirements-only artifact is not the
  complete canonical definition/planning package.
- Unknown or unsupported phase identifiers are rejected.
- Service tests were replaced with explicit negative cases for A6, incomplete
  A7 and unsupported phase scope.
- The dedicated A7 typed draft publication path remains separate and continues
  to require its UX/UI, architecture and ADR artifact proposals; this does not
  by itself demonstrate full A7 package acceptance.

Commits: `98d7cb2`, `f6a105a`, `31f78ff`.

This is a containment correction, not completion of A7. The trusted SCC
specification envelope still lacks an explicit, digest-bound required-section
contract. The complete A7 package assembly and its accepted readback remain
pending.


## 11. SCC context now carries canonical Route A phase identity

The SCC specification context envelope now includes a digest-bound
`phase_identity` tuple generated by the canonical phase identity module:

- A6: `route_a.canonical.a6.v1`, `route_a.canonical.v1`, stage 6,
  generation `canonical`; intake phase name
  `DECISION_INVERSION_SCC`.
- A7: `route_a.canonical.a7.v1`, `route_a.canonical.v1`, stage 7,
  generation `canonical`; intake phase name
  `DEFINICION_PRODUCTO_REQUISITOS`.

The CAYU consumer recomputes the expected tuple from the explicitly supported
target phase and rejects a missing or mismatched identity before mapping context
to the Project Director. SCC context generation uses the same canonical identity
source. The test fixtures now carry the typed tuple and assert A6's canonical
identity.

This closes ordinal-only identity ambiguity for the specification context
boundary. It does **not** define A7's required section set, complete its
artifact bundle, or prove the E2E readback. Those remain separate blockers.

Commits: `4f8b8e7`, `8c4b464`, `bdc6883`, `e8c6c71`.

## 12. Canonical Route A intake catalog aligned

The Route A intake producer and its tests now emit the same twelve-phase
semantic sequence defined by the canonical route contract:

1. `RECEPCION_CONTINUIDAD`
2. `INVESTIGACION_CLASIFICACION`
3. `DISCOVERY`
4. `PREFACTIBILIDAD`
5. `FACTIBILIDAD`
6. `DECISION_INVERSION_SCC`
7. `DEFINICION_PRODUCTO_REQUISITOS`
8. `SNAPSHOT_AUTORIZACION`
9. `DISPATCH_EJECUCION`
10. `RESULTADOS_EVIDENCIA`
11. `QCID_ACEPTACION`
12. `REPLANIFICACION_CONTINUIDAD`

This removes the previous intake sequence that placed the SCC investment
decision at A5, requirements at A6, and UX/UI design at A7. A6 and A7 now
match the canonical phase identity and the specification-context ownership
guard. Route B and Route C catalogs are unchanged.

**Compatibility boundary:** this change updates newly generated Route A
intakes and test fixtures. It does not rewrite persisted historical intake
records or reinterpret their phase ordinals. A historical intake whose
phase catalog does not match the canonical A1–A12 sequence remains ineligible
for the canonical A6/A7 specification-context endpoint until an explicit,
governed re-intake or replan produces a new digest-bound canonical intake.
No silent migration or automatic acceptance is performed.

The existing stage-eight preparation-context resolver was also aligned with
the canonical A8 name `SNAPSHOT_AUTORIZACION`; it no longer searches for the
superseded `ESPECIFICACION_LINEA_BASE` label. Its SCC test fixture now uses
the canonical twelve-phase intake catalog and asserts the A8 mapping.

**Validation status:** source and fixture changes are committed; CI for the
resulting PR head has not yet produced a workflow run. This increment is not
claimed as test-green.

## 13. A7 scope authority and artifact boundary

The canonical A7 outcome is defined by
`docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md`: requirements, scope, UX/UI,
architecture, ADRs, plan, acceptance criteria and a reviewed design package.
The existing SCC `DesignStandardStore` is the persistence and review authority
for that package. Its `DESIGN_ARTIFACTS` tuple currently defines eleven
artifact types:

- `PRODUCT_BRIEF`
- `REQUIREMENTS_SPECIFICATION`
- `UX_UI_DESIGN`
- `ARCHITECTURE_DESIGN`
- `ADR_REGISTER`
- `THREAT_MODEL`
- `INTEGRATION_CONTRACTS`
- `TEST_STRATEGY`
- `OPERATIONAL_DESIGN`
- `DESIGN_REVIEW_RECORD`
- `IMPLEMENTATION_BASELINE`

The existing A7 publisher currently accepts only three caller-produced
proposals: `UX_UI_DESIGN`, `ARCHITECTURE_DESIGN` and `ADR_REGISTER`.
That is a partial artifact publication operation, not proof that the canonical
A7 outcome is complete. It must not be used as the A7 acceptance gate.

**Scope decision:** retain the existing eleven-artifact Design Package as the
SCC-controlled package boundary. Do not invent a parallel A7 artifact catalog
or alter the historical DesignStandard phase indexes, which are also used by
other routes. A7 completion must be proven by the canonical Route A phase
ledger and the existing DesignStandard records, joined by exact
project/request identity and digests. The legacy DesignStandard phase index is
not itself the canonical A1–A12 sequence.

**Required A7 gate evidence:**

1. A7 canonical identity `route_a.canonical.a7.v1` and sequence
   `route_a.canonical.v1`, bound to the SCC context digest.
2. The complete eleven-type artifact manifest, with persisted artifact IDs,
   versions, content digests and evidence references.
3. Exact project/request scope on every artifact or its digest-bound package
   manifest. A project-only artifact record cannot independently establish
   request ownership.
4. Independent review of every artifact; the formal design reviewer must be
   independent from artifact owners and artifact reviewers.
5. A formal design review decision of `APPROVED`, bound to the exact manifest
   digest. Conditional, rework, rejected or deferred review does not satisfy A7.
6. Evidence that the required A7 planning outputs (implementation plan,
   acceptance criteria, scope, measurable success criteria and traceability)
   are represented in the persisted artifact package, not merely in a prompt
   or worker receipt.

**Implementation constraint:** the current `record_artifact` schema persists
project scope but not a first-class request ID. Until the exact request binding
is enforced through the existing SCC phase evidence/manifest path, A7 must
remain blocked from acceptance. Do not retrofit a second package store or
pretend a caller-supplied `request_id` inside artifact JSON is an independently
verified ownership constraint.

**Current status:** the source contracts establish the artifact types and
independent review behavior, but this increment has not yet demonstrated an
end-to-end A7 manifest that joins all eleven persisted artifacts to the
canonical A7 request and phase digests. The three-artifact publisher remains a
draft publication helper only. No A7 completion or A8 eligibility is claimed.

## 14. A7 draft publication receipt is explicitly non-complete

The CAYU helper `publish_a7_specification_artifacts_from_scc()` currently
publishes only `UX_UI_DESIGN`, `ARCHITECTURE_DESIGN` and `ADR_REGISTER`.
Its receipt now explicitly reports:

- `publication_status: DRAFT_PARTIAL`
- `design_package_complete: false`
- `a7_accepted: false`
- `approval_granted: false`
- `snapshot_created: false`
- `execution_authorized: false`

This is an anti-overclaim contract. A successful persistence/readback of those
three drafts proves only that those three draft artifacts were persisted and
their digests verified. It does not satisfy the eleven-artifact Design Package,
independent artifact reviews, formal APPROVED review, or the canonical A7
request-scoped phase gate.

The service test now asserts these negative completion fields. This is not an
A7 completion increment; it makes the existing partial operation accurately
describe its status.

## 15. Two-specialist multi-process test: fail-closed negative gate

The two-specialist fixture assigns sdlc.business_analyst and
sdlc.solution_architect to two sections. Both specialists execute through
the independent native CAYU worker and their durable task results can be read
back. Those two contributions do not constitute the complete Route A dossier.

The previous test name and assertions implied that this partial bundle could
be published as a complete Route A specification. That was incorrect. The
test now asserts the correct boundary:

- both native CAYU tasks reach a durable COMPLETED state with their exact
  agent and manifest identities;
- the full Route A adapter rejects the incomplete bundle;
- no REQUIREMENTS_SPECIFICATION artifact is published to SCC;
- no approval, Snapshot or execution authorization is created.

This is a negative conformance test, not a successful enterprise publication
E2E. It does not demonstrate A7 completion, the eleven-artifact Design
Package, SCC authenticated artifact readback, or acceptance. Those gates
remain pending until the authoritative A7 package contract, request binding,
independent reviews and full artifact manifest are implemented and exercised.
