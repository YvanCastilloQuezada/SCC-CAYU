# SCC governance phase identity and sequence migration

Status: design gate; implementation not yet accepted.
Date: 2026-12-28.
Scope: existing `SQLiteGovernanceStore`, its decision and transition tables, and consumers that bind canonical Route A acceptance.

## 1. Why this migration is mandatory

The current `governance_decisions` and `lifecycle_transitions` identify a transition by `project_id + request_id + route + stage`. The transition digest also covers `stage`, but there is no semantic phase identity. `commit_transition()` checks numeric predecessors `1..stage-1` across that whole route/request.

That representation aliases two different namespaces:
- canonical Route A phases A1–A12;
- historical OPC/lifecycle dossier contracts A1–A10.

The alias is already observable: `SQLiteRouteALedger.accept_design_phase(phase_id="A5")` looks for an approved decision and transition at `route='A', stage=5`, while the documented historical slot A5 is `business_plan`. A matching ordinal is not proof of a canonical investment decision. Likewise, historical Stage 3 Blueprint and canonical A3 Prefactibilidad cannot share the same identity.

Do not repair this by changing historical stage numbers or by adding another ledger.

## 2. Identity model

Every new decision and transition must carry both fields:

- `phase_id`: stable semantic identity, namespaced and versioned. Examples: `route_a.canonical.a5.v1`, `route_a.historical.business_plan.v1`, `route_a.historical.blueprint.v1`.
- `sequence_id`: the ordered lifecycle sequence to which predecessor enforcement applies. Examples: `route_a.canonical.v1`, `route_a.historical.opc.v1`.

Keep `route` and integer `stage` as compatibility/display coordinates. Neither is sufficient to identify a phase.

The canonical Route A twelve-phase sequence and historical contract sequence must be separate sequence namespaces. B and C retain their own established sequence identities. A governed replanification remains the only mechanism that may change the route; this migration does not relax that rule.

## 3. Legacy compatibility

Existing rows must remain byte-for-byte auditable:
1. Add nullable `phase_id` and `sequence_id` columns to both existing tables.
2. For rows present at migration time, assign deterministic legacy identities, for example `legacy.route_a.stage_5.v0` and `legacy.route_a.sequence.v0`. Derive them only from persisted route/stage; never infer canonical meaning from the dossier text.
3. Do not recalculate or overwrite `record_digest_sha256`, `transition_digest_sha256`, or `approval_record_digest_sha256` for legacy rows. Legacy verification must recompute the original digest payload, excluding the newly added identity columns.
4. New rows must require explicit non-empty `phase_id` and `sequence_id`. Include both fields in their digest payloads and readback verification.
5. Idempotent replay compares both identity fields. Reusing an idempotency key with a different phase or sequence is a conflict.
6. Migration must be transactional, preserve foreign keys, append-only triggers and indexes, and be safe on a second initialization.

No default may silently map a new canonical caller to a legacy phase. Existing historical callers may be explicitly adapted to their historical namespace; do not silently infer namespace from an integer.

## 4. Sequence enforcement

Within the existing `BEGIN IMMEDIATE` write transaction, predecessor queries must filter by `project_id + request_id + route + sequence_id`. The uniqueness/duplicate-stage check must use the same scope. The sequence's declared predecessor policy must be explicit and versioned; do not assume all sequences are contiguous 1..N if a contract defines a different dependency graph.

The route-consistency check remains scoped to the project/request and must continue rejecting an ungoverned A/B/C route switch. Separate phase namespaces do not authorize parallel route switching.

## 5. Required consumer changes

- `DecisionRecord` and every row-to-dataclass conversion.
- `record_decision`, `authorize_transition`, `commit_transition`, `list_decisions`, `list_transitions`.
- `LifecycleGovernanceService.advance()` and historical Route A/B/C adapters: pass explicit historical `phase_id` and `sequence_id`.
- Canonical Route A decision/acceptance entry points: pass explicit canonical identity; do not reuse historical `advance()` as a canonical phase trigger.
- `SQLiteRouteALedger.accept_design_phase()`: A5 must require `phase_id='route_a.canonical.a5.v1'` and the canonical sequence identity on both decision and transition, in addition to exact actor, project, request, decision, digest and approval-record linkage.
- Any audit/readback code that recomputes decision or transition digests must branch on the persisted schema/version, preserving legacy verification.

## 6. Tests required before acceptance

1. Migrate a real legacy A/B database with decision and transition rows; assert original digest values remain unchanged and legacy readback verifies.
2. Migrate a database already using A/B/C constraints; verify no table/foreign-key loss.
3. Run migration twice and reopen the file-backed SQLite database.
4. Persist historical A5 business-plan and canonical A5 investment-decision records for the same project/request and ordinal; prove they coexist with different phase/sequence identities.
5. Prove a historical A5 decision cannot satisfy canonical A5 acceptance.
6. Prove canonical A5 cannot satisfy historical A5 dossier binding.
7. Prove canonical A3 and historical Blueprint A3 coexist without aliasing.
8. Prove a wrong `phase_id` or `sequence_id` fails authorization and transition commit.
9. Prove sequence predecessor enforcement is isolated by `sequence_id`, but route switching remains blocked.
10. Prove exact replay returns the original row; changed phase, sequence, digest, or actor under the same idempotency key fails.
11. Prove two concurrent writers cannot commit competing first transitions within one sequence.
12. Verify append-only triggers and `PRAGMA foreign_key_check` after migration and reopen.

Run the focused OPC governance tests and SCC route-ledger integration tests on the exact branch head, then the required CI workflow. No production/E2E claim follows from unit tests.

## 7. Explicit non-goals

- No second ledger, event store, coordinator, queue, or approval authority.
- No rewriting historical stage numbers or old digests.
- No automatic acceptance of Design Standard evidence.
- No automatic Snapshot, authorization, dispatch, or production enablement.
- No CAYU callback inside an SCC decision transaction.

## 8. Implementation order

1. Add schema migration and version-aware digest verification to `governance_gate.py`.
2. Update dataclasses, public methods and every caller with explicit identity.
3. Update `SQLiteRouteALedger.accept_design_phase()` to verify canonical identity, not ordinal coincidence.
4. Add the migration/coexistence/replay/concurrency tests above.
5. Run focused tests and exact-head CI.
6. Only then implement canonical A5–A10 acceptance and recoverable A6/A7 activation.
