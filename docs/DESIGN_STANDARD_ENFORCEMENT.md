# SCC-CAYU — Design Standard Enforcement

Date: 2026-12-26  
Canonical implementation: `packages/scc_governance/src/scc_core/design_standard.py`  
API integration: `packages/scc_governance/src/scc_core/api.py`  
Tests: `packages/scc_governance/tests/test_design_standard.py`

## Purpose and boundary

This implementation makes part of section 22 of `00-SCC-CAYU-REFINAL.md` executable in SCC. It uses the canonical SCC SQLite database and the existing authenticated SCC API. It does not create another project engine, task engine, approval authority, dispatch service or worker runtime. CAYU 0.28.0 remains the sole execution engine.

## Implemented contracts

- Twelve ordered design phases, numbered 0–11: intake, discovery, prefeasibility, feasibility, investment decision, product definition, UX/UI and architecture, security/integration/tests, formal design review, technical specification/baseline, SCC authorization/CAYU execution, and verification/acceptance/operation.
- Eleven versioned Design Package artifact types: Product Brief, Requirements Specification, UX/UI Design, Architecture Design, ADR Register, Threat Model, Integration Contracts, Test Strategy, Operational Design, Design Review Record and Implementation Baseline.
- Nine critical controls: product discovery/UX, measurable NFR, ADR, threat model, integration contracts, test strategy, operability by design, formal approval and end-to-end traceability.
- Independent artifact review: an artifact author cannot review their own artifact. Artifact versions and reviews are append-only.
- Baseline freeze: requires phases 0–9 READY, all eleven artifact types present and independently reviewed, all nine controls recorded with no latest FAIL, and a formal APPROVED design review. The frozen manifest is digest-bound.
- Execution authorization binding and acceptance records are bound to the exact Snapshot ID and digest.

## Phase evidence contracts

Each phase now validates a typed set of required evidence keys rather than accepting any non-empty JSON object. Discovery requires research findings, user segments and alternatives; prefeasibility requires options, constraints, preliminary cost and risk; feasibility requires technical/economic assessment, schedule and risk; investment decision requires an SCC decision reference, decision and rationale; product definition requires requirements, scope and success metrics; UX/UI/architecture requires UX, UI, architecture and ADR references; security/integration/tests requires threat model, integration contracts and test strategy; formal review requires a review reference; baseline preparation requires technical specification, implementation plan and acceptance criteria. Intake also requires a route-specific case key for A, B, C or Q.

## API

All routes require the SCC API bearer boundary plus an injected trusted principal resolver. The permission requirements are:

| Endpoint | Permission | Function |
|---|---|---|
| `POST /v1/design/phases` | `design:manage` | Record sequential phase evidence |
| `POST /v1/design/artifacts` | `design:manage` | Create a versioned DRAFT artifact |
| `POST /v1/design/artifact-reviews` | `design:review` | Record independent artifact review |
| `POST /v1/design/controls` | `design:review` | Record a critical control result |
| `POST /v1/design/reviews` | `design:review` | Record formal design review |
| `POST /v1/design/baselines` | `design:manage` | Freeze the design baseline |
| `POST /v1/design/authorizations` | `design:authorize-execution` | Consume the existing SCC execution authorization for the exact Snapshot/digest |
| `POST /v1/design/verifications` | `design:verify` | Verify successful CAYU dispatch against the exact Snapshot, authorization and intent |
| `POST /v1/design/acceptance` | `design:accept` | Accept/reject only after successful execution verification |

The principal ID is taken from the trusted resolver, not from the request body.

## Routes A/B/C/Q

- A: new product/software.
- B: intervention in an existing product.
- C: hybrid initiative with new and existing workstreams.
- Q: quality remediation and continuous-improvement work led by QCID, without treating it as a new-product route.

The implementation persists and validates the route identifier and applies the common 12-phase governance skeleton. It does not yet encode separate per-route deliverable schemas or a dedicated Q workstream policy. Existing Route B and Route C dossier contracts remain in place and are not replaced.

## Important limits — do not overclaim

1. Phase evidence and artifact content are submitted by callers; the service does not autonomously conduct user research, financial analysis, threat modeling, UX design or test execution.
2. Evidence references are stored and digest-bound, but this module does not independently fetch or validate every referenced external artifact.
3. The API relies on the host-injected trusted principal resolver and permissions. It does not itself provide a production human IdP.
4. The authorization endpoint looks up the existing ExecutionGovernanceStore authorization and requires ALLOW, unrevoked, unexpired, and exact Snapshot ID/digest. It does not mint a second authorization. It still relies on the existing SCC authorization creation path to have checked its own decision inputs.
5. The design authorization binding consumes the existing SCC execution authorization. The verification operation additionally requires the CAYU dispatch intent to be SUCCEEDED and to carry the same authorization ID, Snapshot ID and digest. This is a code-level binding; a live E2E run through all four routes is still required.
6. Acceptance is blocked until a successful dispatch has been independently recorded as verified. No live CAYU execution, product release or E2E Route A/B/C/Q run is claimed by these unit contracts.

## Validation

Run from the governance package:

```bash
cd packages/scc_governance
python -m pytest -q tests/test_design_standard.py
```

Then run the full governance suite and the repository's complete CI workflow. Record the exact tested commit SHA and workflow result before declaring this implementation verified.


## Hardening pass — 2026-12-26

The following defensive controls were added to the implementation:

- Phase 8 now requires a real APPROVED formal review belonging to the same project; arbitrary or fabricated review identifiers are rejected.
- Formal review input validates findings and conditions as arrays of non-empty strings. An APPROVED review cannot retain findings or conditions.
- Formal review is independent from all current Design Package artifact owners, in addition to the per-artifact independent review rule.
- Baseline creation now uses an immediate SQLite write transaction and includes the complete phase evidence payload, its digest, actor and status in the frozen manifest. The Snapshot digest therefore binds evidence content, not only phase status.
- Phase recording uses an immediate write transaction to serialize competing writers around the unique project/route/phase invariant.
- Verification and acceptance validate the supplied Snapshot digest as lowercase SHA-256 hexadecimal and validate actor/evidence inputs before persistence. Acceptance is serialized with an immediate transaction.
- Design API routes now enforce endpoint-specific required and optional JSON fields and reject missing or unsupported fields with a validation response instead of allowing a missing-key exception to surface as an internal error.

These are code-level hardening changes. They do not establish production identity assurance, external evidence authenticity, full transactionality across SCC authorization and design snapshot stores, or live CAYU E2E completion. Those remain explicit validation boundaries.

- A Snapshot can now receive only one terminal acceptance decision; a later contradictory ACCEPTED/REJECTED decision is rejected. Formal-review selection uses a deterministic timestamp/row order.


## Second hardening pass — phase quality and Route Q

The phase contract was expanded from presence-only checks to typed and semantic gates:

- Discovery (1) requires research findings, defined user segments, alternatives, source references, sample size, confidence and limitations. Confidence is constrained to [0, 1].
- Prefeasibility (2) requires options, constraints, preliminary risk/cost, a cost range, benefit hypothesis and structured option comparison.
- Feasibility (3) requires technical and economic assessment, schedule, risk assessment, total cost of ownership, dependencies, sensitivity analysis and delivery capacity.
- Investment decision (4) requires a decision reference, decision owner, rationale, explicit criteria, rejected options and conditions. CONDITIONAL_GO requires conditions; NO_GO requires documented rejected options.
- Product definition (5) requires scope, requirements, measurable success metrics, exclusions, acceptance criteria, prioritization and traceability.
- UX/UI/architecture (6) requires UX, UI, architecture, ADR references, accessibility, usability validation, architecture quality attributes and design-system references.
- Security/integration/tests (7) requires threat model, integration contracts, test strategy, data classification, security controls, privacy assessment, failure modes and observability.
- Formal review (8) remains bound to an actual approved review; the phase evidence itself must include evidence references.
- Baseline (9) requires technical specification, implementation plan, acceptance criteria, release and rollback strategies, resource baseline and change control.
- Every phase 0–9 requires non-empty evidence references. The payload is typed and rejects unsupported keys, empty lists, malformed objects, negative numeric values and invalid confidence/probability ranges.

Route Q has additional quality-specific gates at phases 0–9: a structured quality signal; defect taxonomy, affected population and measured quality baseline/target; containment options and quality risk register; root-cause analysis, corrective cost and recurrence probability; quality decision owner and residual-risk disposition; corrective requirements and regression criteria; quality user journeys and accessibility regression; regression/security test matrices and quality observability; independent quality assessor; and quality exit thresholds, monitoring window and reopen triggers. The target quality must exceed the measured baseline, and the independent quality assessor cannot be the formal reviewer.

This is an executable contract for the evidence submitted to SCC, not an automated proof that research, estimates, security analysis or test results are true. Evidence authenticity, source retrieval, independent assessor credentials and operational E2E remain separate verification responsibilities.

- Formal design reviews are now route-bound in persistence and API requests. A formal review cannot be recorded until phases 0–7 for that exact route are READY; phase 8 accepts only the approved review for the same project and route. Existing databases receive a backward-compatible route column migration (legacy review rows default to route A and must be re-reviewed for another route).


## Transactional persistence correction — 2026-12-26

The first CI run exposed a persistence defect: the store opens explicit SQLite transactions with `BEGIN IMMEDIATE` while using `isolation_level=None`, but the phase-evidence, formal-review, baseline and acceptance write paths did not commit before closing the connection. The writes were therefore rolled back on connection close. Explicit commits have now been added to those write paths. This is a correctness fix, not a relaxation of the gates.

The isolated IK-LLAMA HTTP integration test also now serves the model-discovery endpoint (`GET /v1/models`) as well as chat completions. The provider preflight must discover the configured model before inference; the prior test server only implemented POST and did not satisfy that provider contract.

The initial CI run on the preceding revision reported 689 passed, 8 failed in SCC Governance; and 62 passed, 1 failed in CAYU App. OPC Agents and the SCC container build/liveness smoke passed. Those results are retained as the defect baseline. The fixes above require a fresh full CI run; no green result is claimed until it completes.


## Third hardening pass — reviewer independence and authorization serialization

The formal design reviewer is now required to be distinct from both:
- every current Design Package artifact owner; and
- every latest independent reviewer recorded for the eleven artifacts.

This closes the prior independence gap where a person who reviewed all artifacts could also approve the complete formal package. A regression test covers that prohibited overlap.

Snapshot authorization now uses an immediate SQLite write transaction and a conditional state transition (`FROZEN` to `AUTHORIZED`) bound to the exact Snapshot ID and digest. The update must affect exactly one row; a concurrent or repeated authorization attempt is rejected rather than silently accepted. The existing SCC authorization is still looked up and validated first; this change does not create a second authorization.

Validation status for this pass: code and regression test committed; CI for the exact commit must complete before this hardening pass is declared tested. The earlier full CI run at commit `3ae8789` passed all four jobs, including the CAYU pytest and OPC ArtifactStore adapter step.



## Authenticated design artifact readback

`GET /v1/design/artifacts/{artifact_id}` requires a verified principal with the read-only `design:read` permission. It returns the persisted artifact identity, project, type, version, content, canonical content digest, evidence references, owner and review status. The SQLite store recomputes SHA-256 over the exact canonical JSON bytes and rejects malformed or digest-mismatched records.

The CAYU workload client attaches a fresh short-lived workload token to this GET request. The specification handoff compares the returned artifact ID, project, type, content digest, sorted evidence references and DRAFT status against the metadata generated by the coordinator. The readback does not grant review, approval, Snapshot, authorization or execution rights.

Deployment must explicitly grant `design:read` to the intended readback workload principal; `design:manage` remains the separate write permission. No permission is implicitly added to existing principals.
