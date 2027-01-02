# SCC–CAYU: contrato de correspondencia del ciclo empresarial de 12 etapas

**Contract ID:** `scc.cayu.lifecycle_stage_mapping`
**Version:** 1.0.0
**Status:** normative mapping; does not introduce a new lifecycle engine or claim runtime phase-persistence acceptance
**Owners:** SCC Governance; CAYU 0.28.0 for authorized execution only
**Persistence:** SQLite
**Canonical branch:** `feature/opc-agent-catalog-v1`

## 1. Purpose

This contract fixes the meaning and relationship of three existing structures that must not be conflated:

1. The 12 enterprise lifecycle stages listed in this document.
2. The nine general lifecycle identifiers in `scc_core/lifecycle_stages.py`, consumed by QCID and lifecycle evidence.
3. The route-specific phases exposed by `packages/opc_agents/src/opc_agents/project_intake.py`: Route A (12), Route B (7), and Route C (12).

These are different dimensions. Their numeric positions are not interchangeable. This document is a mapping contract, not a new workflow engine, stage store, decision ledger, authorization system, or task dispatcher. It does not add a C16 capability to the C01–C15 registry.

## 2. Canonical enterprise lifecycle

| Stage | Canonical name | Purpose / exit evidence | Authority |
|---:|---|---|---|
| 1 | Recepción y continuidad | Request recorded, project/request scope resolved, source and continuity references retained. Intake is not approval. | SCC |
| 2 | Investigación y clasificación | Problem, context, evidence provenance, uncertainties and initial classification recorded. | SCC |
| 3 | Discovery | Need, users/stakeholders, current state, opportunities, constraints and alternatives investigated. | SCC |
| 4 | Prefactibilidad | Early viability screening; fatal constraints and options to discard are evidenced. | SCC |
| 5 | Factibilidad | Technical, economic, operational, legal/regulatory and delivery feasibility assessed to the scope applicable. | SCC |
| 6 | Decisión SCC | Explicit, attributable and durable SCC decision with scope, evidence digest, conditions and rationale. Decision may be GO, CONDITIONAL_GO, NO_GO or a domain-specific equivalent. | SCC human/governance authority |
| 7 | Definición y planificación | Approved direction translated into scope, requirements, deliverables, acceptance criteria, dependencies, resources and plan. | SCC / Project Director |
| 8 | Snapshot y autorización | Immutable Snapshot and digest verified; one original execution authorization bound to exact scope, budget and Snapshot. | SCC |
| 9 | Dispatch y ejecución | Existing authorization and intent consumed by governed dispatch; CAYU 0.28.0 executes the exact authorized operation. No second authorization. | SCC authorizes; CAYU executes |
| 10 | Resultados y evidencia | Durable task outcome, receipt, artifact, digests, measured usage and executor correlation are read back and verified. | CAYU produces; SCC verifies |
| 11 | QCID y aceptación | Independent quality assessment and mitigation verification; SCC records acceptance or rejection. Execution success is not acceptance. | QCID verifies; SCC accepts |
| 12 | Replanificación y continuidad | Findings, changed assumptions, residual work and new baseline/decision needs are recorded for the next controlled cycle. | SCC |

Stage 6 (investment/intervention decision) and Stage 8 (execution authorization) are separate decisions. A positive decision at Stage 6 does not authorize dispatch. Stage 8 requires the exact Snapshot and execution scope.

## 3. Mapping to the nine general lifecycle identifiers

The nine identifiers remain canonical for general lifecycle evidence and QCID. Do not rename, renumber, or replace them with the 12 enterprise stage numbers.

| Enterprise stage(s) | Nine-stage identifier | Mapping rule |
|---|---|---|
| 1 | `RECEPCION_CONTINUIDAD` | Direct correspondence. |
| 2, 3, 4, 5, 6 | `INVESTIGACION_CLASIFICACION` | The enterprise process separates discovery, feasibility and SCC decision into explicit control stages. They remain within the broader investigation/classification lifecycle dimension; the decision remains an independently governed event, not an additional QCID lifecycle ID. |
| 7 | `DEFINICION`, `PLANIFICACION` | One enterprise stage intentionally spans two existing general lifecycle dimensions. Preserve both IDs when evidence is specifically attributable to definition or planning. |
| 8 | `PREPARACION_ENCARGO` | Snapshot creation/verification and authorization preparation belong to preparation; authorization remains its own governed object. |
| 9 | `EJECUCION` | Direct correspondence. |
| 10 | `SUPERVISION_VERIFICACION` | Direct correspondence for results, readback and evidence verification. |
| 11 | `ACEPTACION_ENTREGA` | Direct correspondence; QCID independent assessment is evidence for, not a substitute for, SCC acceptance. |
| 12 | `REPLANIFICACION_CONTINUIDAD` | Direct correspondence. |

A record may carry the enterprise stage reference and the applicable general `lifecycle_stage_id` as separate fields. Never place an enterprise stage number into `lifecycle_stage_id`. If evidence spans multiple general identifiers, emit separately attributable observations; do not invent a composite identifier.

## 4. Relationship to Route A/B/C

Route-specific phase IDs describe the detailed work sequence for the selected project route. They are not the enterprise stage IDs and must not be stored in `lifecycle_stage_id`.

- Route A: 12 route phases from `RECEPCION_NECESIDAD` through `VERIFICACION_ACEPTACION_OPERACION`.
- Route B: 7 route phases from `DIAGNOSTICO_DESCUBRIMIENTO` through `OPERACION_EVOLUCION`.
- Route C: 12 route phases from `RECEPCION_ENCARGO_HIBRIDO` through `VERIFICACION_ACEPTACION_OPERACION`.

The route phase catalog and its existing identifiers remain owned by `project_intake.py` and their route contracts. A phase may contribute evidence to one or more enterprise stages. The mapping must be explicit in route-specific records; never infer a route phase from a general lifecycle ID or vice versa.

`project_route_id` (A/B/C) and any runtime `capability_route_id` are distinct identifiers and must never share a field or be substituted for one another.


## 4.1 Explicit mapping from route phases to the enterprise stages

The following is a semantic coverage map, not an assertion that route phase number equals enterprise stage number.

### Route A — new product

| Route A phase | Enterprise stage(s) | Reason |
|---|---|---|
| A1 RECEPCION_NECESIDAD | 1 | Intake and continuity. |
| A2 DISCOVERY_PRODUCTO | 2, 3 | Classification and product discovery. |
| A3 PREFACTIBILIDAD | 4 | Early viability. |
| A4 FACTIBILIDAD | 5 | Full feasibility assessment. |
| A5 DECISION_INVERSION_SCC | 6 | Explicit SCC investment decision. |
| A6 DEFINICION_PRODUCTO_REQUISITOS | 7 | Scope and requirements definition. |
| A7 DISENO_UX_UI_ARQUITECTURA | 7 | Detailed design contributes to the approved plan. |
| A8 SEGURIDAD_INTEGRACION_PRUEBAS | 7, 8 | Design assurance and preparation of the exact baseline. |
| A9 REVISION_FORMAL_DISENO | 7, 8 | Independent design review before baseline authorization. |
| A10 ESPECIFICACION_LINEA_BASE | 8 | Snapshot/baseline preparation. |
| A11 AUTORIZACION_SCC_EJECUCION_CAYU | 8, 9 | SCC authorization, then governed dispatch/execution; the authorization itself is not execution. |
| A12 VERIFICACION_ACEPTACION_OPERACION | 10, 11, 12 | Results/evidence, independent QCID and acceptance, then operational continuity. |

### Route B — intervention of an existing product

| Route B phase | Enterprise stage(s) | Reason |
|---|---|---|
| B1 DIAGNOSTICO_DESCUBRIMIENTO | 1, 2, 3 | Intake, classification, diagnosis and discovery. |
| B2 EVALUACION_ESTADO_FACTIBILIDAD | 4, 5 | Prefeasibility and feasibility of intervention. |
| B3 ESTRATEGIA_INTERVENCION | 6 | SCC decision on intervention strategy and scope. |
| B4 ARQUITECTURA_PLAN_OBJETIVO | 7, 8 | Target definition, plan and execution baseline preparation. |
| B5 EJECUCION_CONTROLADA | 9 | Governed CAYU execution of authorized changes. |
| B6 VALIDACION_ACEPTACION | 10, 11 | Results, evidence, independent quality verification and acceptance. |
| B7 OPERACION_EVOLUCION | 12 | Operational handoff, continuity and next evolution cycle. |

### Route C — hybrid incorporation of new and existing capabilities

| Route C phase | Enterprise stage(s) | Reason |
|---|---|---|
| C1 RECEPCION_ENCARGO_HIBRIDO | 1 | Intake and continuity. |
| C2 CLASIFICACION_PARTICION_WORKSTREAMS | 2 | Classification and workstream partition. |
| C3 DISCOVERY_CAPACIDAD_NUEVA | 3 | Discovery of new capacity. |
| C4 DIAGNOSTICO_ACTIVOS_EXISTENTES | 2, 3 | Evidence-based classification and discovery of existing assets. |
| C5 FACTIBILIDAD_INTEGRADA | 4, 5 | Prefeasibility/feasibility of the integrated proposal. |
| C6 DECISION_SCC_POR_WORKSTREAM | 6 | SCC decision per workstream and integrated scope. |
| C7 REQUISITOS_ARQUITECTURA_INTEGRADA | 7 | Definition and integrated planning. |
| C8 SEGURIDAD_MIGRACION_INTEGRACION_PRUEBAS | 7, 8 | Preparation, design controls and baseline readiness. |
| C9 REVISION_FORMAL_MULTIDISCIPLINARIA | 7, 8 | Formal review before baseline and authorization. |
| C10 DESIGN_PACKAGE_BASELINE_INTEGRADA | 8 | Integrated Snapshot/baseline preparation. |
| C11 AUTORIZACION_EJECUCION_GOBERNADA | 8, 9 | Exact SCC authorization and CAYU dispatch/execution. |
| C12 VERIFICACION_ACEPTACION_OPERACION | 10, 11, 12 | Results, QCID/acceptance and continuity. |

These mappings deliberately allow one route phase to cover more than one enterprise stage and one enterprise stage to receive evidence from more than one route phase. A route phase is accepted only by its own applicable route contract and SCC decision; this mapping does not itself accept or close a phase.

## 4.2 Existing persistence: what it does and does not prove

The current `SQLiteGovernanceStore` in `packages/opc_agents/src/opc_agents/governance_gate.py` persists an append-only `lifecycle_transitions` ledger with project/request/route/stage, decision ID, dossier digest, approval digest, actor, idempotency key and transition digest. Its transaction checks route consistency and requires all earlier numeric stages before a later stage can be committed. The same store persists append-only human governance decisions.

That ledger is the existing persistence mechanism for the historical route-contract stages:
- Route A: A1–A10 in `LifecycleGovernanceService`;
- Route B: B1–B7;
- Route C: C1–C12.

It is not a dedicated ledger for the 12 enterprise stages and does not make the historical Route A A1–A10 contracts equivalent to Route A's 12 canonical product phases. In particular, a stored A10 historical lifecycle transition is not proof that canonical Route A phase A10 (baseline), A11 (authorization) or A12 (acceptance) has been accepted. The route mapping, exact dossier/review contracts and authorization/receipt records remain necessary.

Decision: do not add the proposed `route_phase_events` table as a parallel ledger. Reuse `lifecycle_transitions` for its existing historical contract semantics, and rely on the authoritative domain stores for Snapshot, authorization, dispatch intent, receipts and acceptance. If future runtime enforcement needs a separate RoutePhaseId event identity, first demonstrate that it cannot be represented safely as a versioned extension of the existing ledger without breaking historical meaning; only then propose a migration.

**Current implementation gap:** Route A canonical 12-phase progression is not equivalent to the 10 historical Route A transitions enforced by `LifecycleGovernanceService`. The mapping above is normative, but canonical A11/A12 must be proven through their dedicated authorization, execution, evidence, QCID and acceptance contracts. Do not report the 12-stage enterprise lifecycle as a single persisted sequence until the complete cross-domain evidence chain is demonstrated.

## 5. Contract reuse and precedence

This mapping composes existing contracts; it does not supersede their domain rules:

- C01–C12 in `SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md` govern the corresponding capabilities.
- C13 and `SCC-WORKLOAD-IDENTITY-CONTRACT.md` govern Snapshot-bound authorization and workload identity.
- C14 and `SCC-CAYU-DISPATCH-LIFECYCLE-CONTRACT.md` govern dispatch, native execution, receipt and reconciliation.
- C15 governs full cross-process E2E acceptance.
- Existing route-specific contracts govern route deliverables, decisions and phase-specific gates.
- `lifecycle_stages.py` remains the source of truth for the nine general lifecycle IDs.

Where this mapping conflicts with an implemented domain contract, do not silently change the domain contract. Record and resolve the conflict through a versioned amendment approved by the relevant owner.

## 6. Transition invariants

1. Intake, classification, discovery or a feasibility dossier does not by itself approve investment or execution.
2. Stage 6 requires an explicit SCC decision bound to project, request, route/workstream, evidence and decision scope.
3. NO_GO blocks the affected downstream scope. CONDITIONAL_GO advances only within its explicit conditions; it is not unconditional approval.
4. Stage 7 must preserve the decision conditions and produce a versioned scope/plan.
5. Stage 8 creates or verifies one immutable Snapshot and one original authorization for the exact execution scope. A changed material scope requires a new SCC decision/authorization according to policy.
6. Stage 9 consumes the existing authorization and intent. Recovery/replay must not issue a second authorization or duplicate task.
7. Stage 10 requires durable CAYU receipt/artifact evidence and authenticated SCC readback. A task status alone is insufficient.
8. Stage 11 requires independent QCID verification and an explicit SCC acceptance decision. The executor cannot accept its own work.
9. Stage 12 appends a new continuity/replanning decision and preserves the prior audit trail; it does not rewrite accepted history.
10. Rejected, returned, blocked, unknown or missing evidence is never normalized to accepted/success.

## 6.1 Existing DesignStandardStore phase ledger — clarification 2026-12-27

A further code inspection identified an existing SCC-owned SQLite phase-evidence ledger in
`packages/scc_governance/src/scc_core/design_standard.py`:
`design_phase_evidence`, keyed by `project_id`, `route` and zero-based
`phase` (0–11). It is distinct from the historical route-contract
`lifecycle_transitions` ledger and from the nine general lifecycle identifiers.

The Design Standard phase catalog is a common 12-phase skeleton (INTAKE through
VERIFICATION_ACCEPTANCE_OPERATION) applied to routes A/B/C/Q. It therefore
provides durable phase evidence for that design-standard workflow, but it must
not be represented as proof that every route-specific phase contract or all
12 enterprise lifecycle stages have been accepted. In particular, phase
evidence status READY is not by itself a human SCC lifecycle decision, execution
authorization, verified CAYU receipt, QCID result or SCC acceptance.

The existing methods already provide important domain operations:
- `freeze_baseline()` creates a digest-bound immutable manifest from phase
  evidence, the eleven Design Package artifacts, nine critical controls and
  independent formal review.
- `authorize_execution()` validates an existing SCC authorization against the
  exact Snapshot and digest; it does not mint a new authorization.
- `verify_execution()` checks that the existing authorization and dispatch
  intent match the Snapshot and that the intent is SUCCEEDED.
- `accept()` records a separate SCC acceptance decision after Snapshot status
  becomes VERIFIED.

A correction was applied on 2026-12-27: exact replay of the same acceptance
decision (same Snapshot/digest, result, canonical evidence and accepting
principal) now returns the original acceptance ID. A different result, evidence
or accepting principal remains a conflict. This is idempotent replay, not a
second decision. The corresponding regression test was added. Tests have not
yet been executed on this branch head.

Remaining conformance work: verify that the evidence passed to
`verify_execution()` is itself derived from authenticated CAYU receipt and
artifact readback, and that QCID's independent assessment is verified before
SCC acceptance. The current generic evidence mapping and `intent.state ==
SUCCEEDED` check alone do not establish those facts. Also verify reviewer/
acceptor identity separation at the trusted API boundary. Do not infer those
guarantees from the existence of the design tables.

## 7. Runtime persistence and enforcement status

This document establishes the semantic mapping only. It does not assert that all 12 enterprise stages are currently persisted as a single append-only ledger or that transitions are enforced at runtime.

The existing `docs/ROUTE-PHASE-PERSISTENCE-DESIGN.md` describes a proposed `route_phase_events` ledger and explicitly identifies itself as a design, not runtime enforcement. Its current implementation status must be verified against the branch before any claim that route-phase persistence is complete. Do not create a parallel table or service if an equivalent canonical implementation already exists.

Runtime acceptance requires evidence that the authoritative SCC SQLite store:
- records stage/route-phase transitions with immutable event identity and digest;
- checks predecessor acceptance, route/version and decision scope transactionally;
- links decision, Snapshot, authorization and dispatch intent by exact IDs/digests;
- handles exact replay idempotently and rejects conflicting replay;
- preserves returned/rejected/blocked states and historical records;
- survives SQLite close/reopen and process restart;
- exposes the same persisted state through authenticated readback.

Until those tests are executed on the exact branch head, this mapping is normative but the end-to-end transition-enforcement gate remains unaccepted.

## 8. Required conformance tests

- Every enterprise stage maps only to the declared general lifecycle identifier(s).
- Enterprise stage numbers are rejected as `lifecycle_stage_id` values.
- Route A/B/C phase IDs are not accepted as general lifecycle IDs.
- Missing/unknown IDs are rejected or explicitly UNMAPPED under the existing observation contract; never inferred from event names.
- Stage 6 decision cannot be treated as Stage 8 execution authorization.
- Stage 8 Snapshot/digest mismatch blocks Stage 9 dispatch.
- Stage 9 replay returns the same native task and does not create a second authorization.
- Stage 10 receipt mismatch (intent, authorization, Snapshot, digest, executor, artifact or usage) blocks reconciliation.
- Stage 11 rejects self-verification and records SCC acceptance separately.
- Stage 12 preserves prior decisions and accepted evidence.
- All durable transition tests run against file-backed SQLite and include close/reopen/restart coverage.

## 9. Change control

This document is a mapping contract, not a new capability ID. It does not add C16 and does not create a second lifecycle implementation. Changes to enterprise stage semantics require a major version when IDs or ordering change; additive clarifications may use a minor version. Changes to route catalogs or nine-stage IDs remain governed by their respective source contracts and code.

## 6.2 Route A prefactibilidad — inventory and implementation boundary (2026-12-28)

The repository inventory distinguishes the following existing artifacts:

| Existing artifact | Historical code stage | Durable persistence found | What it establishes |
|---|---:|---|---|
| `preliminary_study.py` | 1 | No dedicated Stage 1 store found in the OPC Agents package inventory | Typed preliminary-study dossier and review; the dossier can recommend advancement to Stage 2. |
| `preinvestment.py` | 2 | `SQLitePreinvestmentStore` | Typed pre-investment dossier/review, append-only persistence, digest verification and binding to the exact SCC decision. It consumes an accepted Stage 1 preliminary-study dossier. |
| `product_blueprint.py` / `blueprint_store.py` | 3 | `SQLiteBlueprintStore` | Product blueprint and review persistence/binding. |
| `feasibility.py` / `feasibility_store.py` | 4 (historical) | `SQLiteFeasibilityStore` | Feasibility dossier/review persistence and binding. This is not automatically enterprise Stage 4. |
| `project_intake_store.py` | Intake record | `SQLiteProjectIntakeStore` | Immutable intake and route selection only; it does not approve a feasibility gate. |

The current code therefore contains a preliminary-study contract that may supply evidence to enterprise Stage 4 (Prefactibilidad), but the inventory does not establish a dedicated, durable, enterprise-Stage-4 prefactibility decision record. The Stage 2 pre-investment store must not be relabelled as the enterprise Stage 4 store: its contract explicitly consumes the Stage 1 preliminary-study dossier and has a different historical purpose. Likewise, historical Stage 4 feasibility must not be renumbered to enterprise Stage 4.

### Required crosswalk before implementation

1. Treat `Route A A3 PREFACTIBILIDAD` and enterprise Stage 4 as the business-level prefactibility gate.
2. Treat the historical Stage 1 preliminary-study dossier as an input/evidence source, not as proof of the complete enterprise Stage 4 gate.
3. Treat historical Stage 2 pre-investment as a distinct existing contract; do not silently equate it with enterprise Stage 4 or Stage 5.
4. Keep historical Stage 3 Blueprint and Stage 4 Feasibility identifiers and tables unchanged for compatibility.
5. Before adding persistence, specify the enterprise Stage 4 dossier/review content, exit criteria, decision authority, exact upstream evidence bindings and relationship to the existing preliminary-study and pre-investment records.
6. The implementation must reuse the canonical SCC SQLite database and existing governance decision/transition mechanisms. Do not create a second lifecycle ledger or a new engine.

### Current status

This is a source-code inventory and a boundary clarification, not an implementation claim. The repository currently has typed preliminary-study and pre-investment contracts, but no verified dedicated durable enterprise Stage 4 prefactibility record in the inspected OPC Agents package. The next code increment is to define and test that missing enterprise gate only after the crosswalk is approved in code-level tests. It must not modify or renumber historical Stage 1–4 records. CI for exact HEAD `9068877f674d31efe2b9582845049b6f7419d0aa` completed successfully in PR workflow `52223688211` (4/4 jobs: SCC Container, SCC Governance, OPC Agents and CAYU App). This validates the current inventory/documentation and existing code, not a prefactibility implementation that does not yet exist. The corresponding push workflow was still running at the last poll.


### 6.3 Route A A3 prefactibilidad — first domain contract (2026-12-28)

The first typed enterprise prefactibility contract is now implemented in
`packages/opc_agents/src/opc_agents/route_a_prefeasibility.py`:

- Contract ID: `scc.route_a.prefeasibility.enterprise_stage4.v1`.
- Explicit route identity: `A3_PREFACTIBILIDAD`; enterprise stage: `4`.
- Five assessment dimensions: problem/market, technical, regulatory,
  operational and economic.
- Evidence records preserve source reference, source date, verification status
  and limitations. Assumptions, estimates and unverified evidence are not
  silently promoted to verified facts.
- Recommendations distinguish proceed to feasibility, proceed with conditions,
  reformulate and stop.
- A review is digest-bound to the exact dossier and requires a reviewer
  reference. It does not itself create an SCC governance decision.
- The dossier always requires human decision and never authorizes funding.

The contract deliberately does not consume or relabel historical Stage 2
Preinvestment, historical Stage 3 Blueprint or historical Stage 4 Feasibility.
It can carry the exact Stage 1 preliminary-study digest as provenance, but that
reference is not treated as proof of enterprise prefactibility approval.

**Implementation boundary:** this increment is the domain contract and its
unit tests only. Durable SQLite persistence, SCC decision binding and the
enterprise-stage transition mapping remain pending. Do not claim A3 is
operationally accepted until those controls, exact replay/conflict handling,
close/reopen readback and integration tests pass. No second lifecycle ledger
has been introduced.


### 6.4 Route A A3 prefactibilidad — durable SQLite registry (2026-12-28)

The A3 domain contract now has a dedicated append-only registry in
`packages/opc_agents/src/opc_agents/route_a_prefeasibility_store.py`.
It uses the canonical SCC SQLite database; it is not a second lifecycle
transition ledger or an approval service.

The registry stores:
- immutable enterprise Stage 4 / A3 dossier records;
- immutable reviews bound to the exact dossier digest;
- immutable review-to-SCC-decision bindings containing the decision ID and
  decision-record digest.

It enforces file-backed SQLite, WAL, FULL synchronous mode, foreign keys,
busy timeout, append-only update/delete triggers, exact replay idempotency and
conflict rejection. Dossier and review reads reconstruct typed records and
re-run digest/integrity verification. Tests cover close/reopen readback,
idempotent replay, tampering/conflict rejection, review scope and immutable
decision binding.

**Boundary:** this store does not itself prove that a supplied decision ID and
digest correspond to an approved human SCC decision, nor does it commit the
enterprise A3 lifecycle transition. The binding API is a persistence primitive;
the next integration must validate the actual SCC governance record and human
principal before invoking it. A3 is not yet an accepted operational stage.


### 6.5 Route A A3 — SCC governance binding and recovery (2026-12-28)

The A3 registry is now composed by `build_route_a_lifecycle_service` on the
same canonical file-backed SCC SQLite database as the existing lifecycle
governance store. The lifecycle service rejects a separately located A3
database. No additional approval or transition ledger is created.

The service integration adds:
- persistence entry points for the A3 dossier and review, with domain digest
  verification delegated to the typed A3 contract and registry;
- binding only after `SQLiteGovernanceStore.authorize_transition` resolves an
  actual APPROVED decision from an authenticated HUMAN principal, matching
  project, request, Route A phase A3 (route ordinal 3) and exact dossier digest;
- confirmation that the matching immutable SCC lifecycle transition exists
  and carries the exact approval-record digest before the review binding is
  persisted;
- recovery after database reopen, rechecking the dossier, review, immutable
  binding, SCC decision, human actor type, scope, digest and transition.

**Numbering clarification:** A3 is Route A phase ordinal 3. Its business
crosswalk is enterprise Stage 4 (prefactibilidad). These are distinct
coordinates. The governance ledger continues to use the route-phase ordinal
(`route="A", stage=3`) so that it binds to A3, while the dossier contract
retains `enterprise_stage=4`. Historical OPC Agents Stage 4 Feasibility is
unchanged and is not overwritten or relabelled.

Three integration tests now cover successful human-decision binding and
close/reopen recovery, rejection of an unknown decision ID, and rejection of
a decision carrying a different dossier digest. The implementation is in
code; operational acceptance remains conditional on the exact-head CI result.
A3 review approval still does not authorize funding or dispatch.

**Factory verification (2026-12-28):** added tests that exercise the supported Route A factory, confirm it wires the A3 registry to the canonical SCC database, reject an in-memory governance database, and reject an A3 registry on a separate SQLite file. These close the composition seam that the earlier lifecycle integration tests instantiated manually. Exact-head CI is pending.


### 6.6 Governance identity collision discovered after A3 integration (2026-12-28)

A post-integration review found that the A3 binding currently calls
`SQLiteGovernanceStore.authorize_transition(... route="A", stage=3 ...)`,
and then searches `lifecycle_transitions` for `route="A", stage=3`. The
historical Route A Stage 3 Blueprint binding uses the same tuple. This means
the current governance ledger does not distinguish the business phase
`A3_PREFACTIBILIDAD` from the historical Stage 3 Blueprint contract, despite
their different enterprise meanings (enterprise Stage 4 versus enterprise
Stage 7).

The existing ledger's numeric predecessor rule also treats `stage` as a
single ordered sequence. A3 cannot safely share that numeric slot with the
historical Blueprint stage. The prior statement that A3's route ordinal alone
was a sufficient identity is therefore incomplete and must not be used as an
acceptance claim.

**Required correction before A4 implementation:** introduce an explicit,
versioned phase identity in the existing governance decision/transition
contract (for example `phase_id`) while retaining the historical `stage`
field for backward compatibility. Migration must preserve old record digests
and rows, assign deterministic legacy identities to existing records, include
the new identity in new decision/transition digests, enforce predecessor order
within the correct identity namespace, and retain exact replay/conflict
semantics. The migration must be transactional, file-backed SQLite tested,
and verified after close/reopen. Do not create a parallel transition ledger.

A3 binding/recovery and historical Blueprint binding/recovery must then query
and verify their own exact phase identity. Add regression tests proving both
can coexist for the same project/request without aliasing, that wrong-phase
bindings fail, that old records remain readable, and that replay is idempotent.
Until this correction passes CI on the exact branch head, A3's domain/store
implementation exists but its governance integration is not accepted as
collision-free. A4 (enterprise Stage 5 Factibilidad) is blocked on this fix.
