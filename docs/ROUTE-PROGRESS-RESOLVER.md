# Route Progress Resolver — SCC Lifecycle Context

**Status:** implementation committed; acceptance pending CI on the current PR head.  
**Scope:** read-only, request-scoped progress resolution for Routes A, B and C.

## Purpose

Expose the authoritative progress of a selected A/B/C route to Lifecycle Context and Copilot without creating another ledger, importing OPC into SCC, advancing a route, or treating agent output as an accepted decision.

## Canonical phase counts

| Route | Canonical phases | Acceptance authority |
|---|---:|---|
| A | 12 (A1–A12) | `route_a_phase_records`; the ledger gates are backed by DesignStandard evidence, Snapshot, SCC authorization and acceptance |
| B | 7 (B1–B7) | Route B dossier + exact review + persisted SCC decision binding |
| C | 12 (C1–C12) | Route C dossier + exact review + persisted SCC decision binding |

Historical contract slots are not canonical phase numbers. In particular, the historical A1–A10 contract family must not be presented as the current Route A phase count.

## Resolver contract

`LifecycleContextAssembler.resolve_route_progress(database, project_id, request_id, route)` is read-only and requires an exact project/request/route scope.

It returns:
- schema version and exact scope;
- canonical phase identifiers and states;
- accepted phase count and next phase;
- status (`IN_PROGRESS`, `BLOCKED`, or `COMPLETE`);
- a canonical SHA-256 `progress_digest`.

A phase is accepted only when its authoritative route ledger says so. B/C additionally require:
1. one unique dossier for the exact project/request/stage;
2. dossier content digest and identity to verify;
3. one unique review tied to that exact dossier digest;
4. review content digest, stored digest and identity to verify;
5. decision = `ACCEPTED` and a persisted SCC decision binding.

A dossier or review merely existing is not acceptance. Missing SCC binding remains `PENDING_SCC_ACCEPTANCE`. Multiple versions/reviews are rejected as ambiguous rather than silently selecting the newest.

## Lifecycle Context binding

The caller supplies the resolver result as `route_progress` together with the already validated stage-8 `route_context`. The assembler rechecks the progress digest and exact project/request/route identity, then includes the complete progress record in the final lifecycle `context_digest`.

This preserves the existing SCC → OPC boundary: SCC reads its governance ledgers; OPC does not become a source of governance truth. The adapter does not write to route stores, authorize execution, dispatch CAYU tasks, or change any phase.

## Safety and known boundaries

- Route A records must be contiguous; acceptance after a missing/rejected predecessor is rejected.
- B/C acceptance must be contiguous; later accepted stages after an unaccepted predecessor are rejected.
- B/C stage ambiguity is an error requiring explicit version selection.
- Resolver does not infer acceptance from agent output, task completion, a prompt, or a generated artifact.
- Resolver does not replace the A11/A12 gates, QCID, authorization, Snapshot, or acceptance workflows.
- Route Q is intentionally outside this A/B/C resolver.

## Validation

Tests cover A ledger progress, B dossier/review without and with SCC binding, cross-request rejection, and binding route progress into the lifecycle context digest. CI must pass on the same PR HEAD before this increment is considered accepted.
