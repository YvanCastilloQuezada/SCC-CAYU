# P2 — A/B/C lifecycle contract conformance

## Purpose and authority

P2 makes the existing route contracts discoverable and testable without creating replacement lifecycle engines. The authoritative domain contracts remain in `opc_agents`; SCC governance remains the authority for human decisions and lifecycle transitions; CAYU remains the execution engine.

## Route inventory

| Route | Canonical phases | Existing domain contract | Required decision behavior |
|---|---:|---|---|
| A | 12 | Canonical phase identities plus historical A dossier/review slots and dedicated A8–A12 gates | SCC decision for each applicable approval; A8–A12 cannot use generic dossier advance |
| B | 7 | `route_b.STAGE_DEFINITIONS`, dossier/review digest contracts and SQLiteRouteBStore | Exact predecessor dossier + exact SCC ACCEPTED review; conditional review does not unlock next stage |
| C | 12 | `route_c.STAGE_DEFINITIONS`, integrated workstream dossier/review and SQLiteRouteCStore | Exact predecessor dossier + exact SCC ACCEPTED review; C6 decisions per workstream; C10 Snapshot; C11 exact authorization/intent; C12 inherits exact C11 scope |

## Route A semantic alignment — explicit finding

Route A has two identity generations, which must not be conflated:

- Canonical A1–A12 identities are defined by `phase_identity.canonical_route_a` and use the agreed sequence: reception/continuity, research/classification, discovery, prefeasibility, feasibility, SCC decision, definition/planning, Snapshot/authorization, dispatch/execution, results/evidence, QCID/acceptance, replanning/continuity.
- Historical A ordinal slots A1–A10 still bind preliminary study, preinvestment, product blueprint, feasibility and delivery dossiers; historical A11/A12 are dedicated legacy gate slots.

Equal ordinals do not prove semantic equivalence. P2 records this mismatch in `route_contract_catalog.py` as `UNRECONCILED` for canonical A1–A7. The canonical identities and A8–A12 dedicated gate protections remain explicit. The historical A dossier APIs are preserved; they are not silently relabelled.

**This is a real integration gap, not a documentation issue.** Full P2 acceptance requires an explicit canonical A1–A7 adapter/transition contract, with migration and compatibility tests. Until that bridge exists, P2 must not be marked fully accepted.

## Contract fields represented by the catalogue

Each phase declares:

- Route, ordinal and stable phase/sequence identity.
- Name and title.
- Exact required deliverables where the domain contract defines them.
- Predecessor and gate preconditions.
- Required evidence classes.
- Accepted SCC decision.
- Expected output.
- Canonical implementation binding status and source module.

For B and C, required deliverables are imported directly from their authoritative `STAGE_DEFINITIONS` maps; the catalogue does not maintain a competing copy.

## Transition invariants

1. Route and stage must be known; unknown values fail closed.
2. Stage numbers are not interchangeable across routes.
3. A historical identity and canonical identity are distinct unless a deliberate adapter proves the mapping.
4. B2–B7 require the exact previous B dossier and an exact SCC `ACCEPTED` review.
5. C2–C12 require the exact previous C dossier and an exact SCC `ACCEPTED` review.
6. Conditional acceptance is recorded but does not unlock the next B/C stage.
7. Every dossier/review pair is bound by digest.
8. SCC human governance approval must match project, request, route, stage and dossier digest.
9. B and C durable registries must share the canonical SCC database.
10. A8 Snapshot authorization, A9 dispatch, A10 results, A11 independent QCID acceptance and A12 continuity remain dedicated gates; generic `advance()` is prohibited.
11. C11 authorization must bind the accepted C6 decisions and C10 Snapshot; C12 must preserve C11 Snapshot, authorization and intent.
12. No route transition grants a broader execution scope or authorizes production by implication.

## P2 code delivered in this increment

- `packages/opc_agents/src/opc_agents/route_contract_catalog.py`: typed A/B/C phase catalogue and runtime conformance validation.
- `packages/opc_agents/tests/test_route_contract_catalog.py`: route counts, canonical/historical distinction, B/C deliverables and preconditions, fail-closed behavior and service conformance.
- `packages/opc_agents/src/opc_agents/lifecycle_service.py`: Route C now persists the accepted dossier/review and binds the exact SCC decision during `advance()`, matching the durable evidence behavior already present for Route B.
- `packages/opc_agents/tests/test_lifecycle_service.py`: regression test for Route C durable evidence persistence and exact decision binding.

## Verification

Run:

```bash
bash scripts/verify_pc0_p1_p2.sh
```

This is a targeted verification script. It does not run the full repository suite or start CAYU.

## Acceptance status

- B contract catalogue and lifecycle conformance: implemented in this increment; tests pending.
- C contract catalogue and lifecycle conformance: implemented in this increment; Route C durable persistence/binding gap patched; tests pending.
- A canonical A8–A12 dedicated gate catalogue and protection: present; tests pending.
- A canonical A1–A7 semantic adapter: implementation delivered; representative positive-path runtime coverage and governance-store-backed A6 verification remain open.
- P2 overall: **IN PROGRESS — NOT ACCEPTED** until the A1–A7 semantic bridge, targeted tests and required CI are complete.


## Canonical Route A A1-A7 adapter — implementation increment

The semantic bridge is now implemented in
`packages/opc_agents/src/opc_agents/canonical_route_a_adapter.py`.

It binds the canonical phases to existing domain evidence contracts:

| Canonical phase | Bound evidence contract | Validation boundary |
|---|---|---|
| A1 Reception and continuity | Durable SCC intake request | RECEIVED record, payload digest, execution_authorized=false |
| A2 Research and classification | ProjectIntake | Route selected without unresolved classification |
| A3 Discovery | PreliminaryStudyDossier | Existing preliminary-study integrity verifier |
| A4 Prefeasibility | RouteAPrefeasibilityDossier | Existing Route A prefeasibility integrity verifier |
| A5 Feasibility | FeasibilityDossier | Existing feasibility integrity verifier |
| A6 SCC decision | Exact SCC governance decision | Human actor, APPROVED decision, request/project and dossier digest |
| A7 Definition and planning | ProductBlueprint | Typed blueprint, review-ready status, no funding authorization |

The adapter returns a typed evidence envelope with canonical phase ID,
project/request scope, source contract and digest. It does not write lifecycle
transitions, make SCC decisions, authorize funding, authorize dispatch, or
create a parallel ledger. Historical A ordinal contracts remain intact and
separate; semantic equivalence is not inferred from matching stage numbers.

Focused tests were added in
`packages/opc_agents/tests/test_canonical_route_a_adapter.py`, and the
catalogue now marks A1-A7 as bound to the canonical adapter rather than
`UNRECONCILED`. The catalogue test was updated accordingly.

**Verification status:** implementation and test code are committed to the PR
branch. Runtime tests and CI for the resulting HEAD must pass before P2 can be
accepted. In particular, the A1-A7 typed evidence adapters must be exercised
against representative valid domain objects, not only their catalogue entries.


## A1-A7 hardening increment

The adapter now applies common fail-closed checks to the evidence envelope:
- A1 requires a durable RECEIVED record, a valid 64-character SHA-256 payload digest, a request identity, and the explicit non-authorizing flag. An unassigned project is represented as `UNASSIGNED` only for intake before project binding.
- A2 rejects clarification-required intake and computes a deterministic digest from the typed ProjectIntake value; project/request scope is mandatory.
- A3-A5 invoke their existing domain integrity verifiers and additionally require non-empty project/request scope and syntactically valid SHA-256 dossier digests.
- A6 requires decision identity, HUMAN actor, APPROVED decision, project/request scope and a valid digest. **This adapter-level check does not prove that the decision was read from the authoritative SCC governance store or remains active/non-revoked.** The caller must supply an authenticated decision read-back; a dedicated read-only governance-store resolver is still required before treating A6 as an end-to-end trusted gate.
- A7 requires a typed ProductBlueprint, a review-ready/accepted state, valid scope/digest, and `funding_authorized=false`.

Additional negative tests cover malformed A1/A6 digests and missing decision/request identity. The targeted verification script now treats adapter-test failures as blocking failures.

**Not yet proven:** valid positive-path runtime construction for A2-A5/A7, trusted SCC-store read-back for A6, cross-phase project/request/digest continuity, and CI execution for the final branch HEAD. Therefore A1-A7 are hardened at the adapter boundary but are **not accepted as a complete lifecycle implementation**.


## A6 authoritative resolution and A1-A7 continuity increment

A6 now has a separate trusted entry point:
`resolve_canonical_route_a_decision(...)` calls the existing
`SQLiteGovernanceStore.authorize_transition` in SCC with the exact canonical
A6 phase and sequence identity. This forces authenticated HUMAN transition
authority, verifies the stored decision record digest, and matches decision ID,
project, request, route, stage and dossier digest. Historical A6 decisions
cannot be substituted for canonical A6 because the canonical phase identity is
passed explicitly. The adapter fails closed if SCC resolution fails.

This does **not** add a second governance ledger. It reuses the existing SCC
governance store. The current `SQLiteGovernanceStore` contract does not expose
a decision-revocation operation in this path; therefore this increment proves
the authoritative persisted decision and its integrity, but does not claim
revocation-aware authorization. That requires an explicit SCC governance
policy/API decision, not an adapter-side assumption.

A1-A7 now also expose `validate_canonical_route_a_chain`, which requires:
- exactly seven adapted phase records in canonical A1-to-A7 order;
- identical project and request scope across all seven;
- exact canonical phase IDs and source-contract identities;
- valid SHA-256 evidence digests; and
- a bound project identity (the provisional A1 `UNASSIGNED` scope cannot
  pass the completed-chain check).

**Continuity limitation:** the existing A2-A7 domain dossier contracts do not
uniformly expose a predecessor-digest field. The chain validator therefore
proves ordered phase identity and common project/request scope, not a
cryptographic hash chain between every predecessor and successor. We must not
claim stronger continuity until those existing contracts are extended
minimally and consistently, without duplicating their stores.

Focused tests were added for exact A6 SCC read-back, wrong digest, unauthorized
principal, A1-A7 order, shared scope and unassigned project rejection.
Runtime verification remains pending. No test result or CI success is claimed
for the current branch HEAD.


## Consolidated P2 increment — canonical A1–A7 predecessor continuity

The canonical Route A evidence envelope now carries
`predecessor_evidence_digest`. `link_canonical_route_a_chain()` binds A2–A7
to the exact SHA-256 evidence digest of the immediately preceding canonical
phase. `validate_canonical_route_a_chain()` rejects missing, reordered,
cross-scope, malformed or mismatched predecessor links. A1 must not declare a
predecessor.

This preserves the existing domain dossier contracts and historical A ordinal
slots. The chain is represented in the canonical adapter envelope; it does not
rewrite source dossiers or introduce a second lifecycle store.

Focused regression coverage verifies the linked chain and rejects missing or
tampered predecessor digests. Final acceptance remains tied to successful CI
for the exact commit containing this increment.
