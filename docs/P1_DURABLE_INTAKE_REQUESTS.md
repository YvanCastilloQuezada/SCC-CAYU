# P1 — Durable SCC intake request registry

## Purpose

Persist every accepted request in the existing SCC SQLite store before any lifecycle routing or execution hand-off. This is a receipt and traceability boundary, not an approval or dispatch mechanism.

## Canonical ownership

- Persistence owner: `scc_core.store.SQLiteStore`.
- Existing route classification remains in `opc_agents.project_intake.build_project_intake`.
- SCC remains the governance authority.
- CAYU receives no task from this operation.

No second database, intake router, worker, or authorization path is introduced.

## Record contract

Required input fields:

| Field | Meaning |
|---|---|
| `request_id` | Caller-assigned stable request identity |
| `idempotency_key` | Retry identity, unique per actor |
| `actor_id` | Authenticated actor identity supplied by the trusted service boundary |
| `source` | Origin channel/system |
| `description` | Human-readable request intent |

Optional fields:

- `project_id`: existing SCC project association; if supplied, it must exist.
- `metadata`: JSON object for bounded source context.

Persisted fields include canonical JSON, SHA-256 payload digest, `RECEIVED` status, UTC creation time, actor/source and optional project link.

## Idempotency and conflict rules

1. The uniqueness boundary is `(actor_id, idempotency_key)`.
2. Exact retries return the original persisted record and create no second audit event.
3. Reusing an idempotency key with different content raises `ConflictError`.
4. Reusing a request ID for a different request raises `ConflictError`.
5. A supplied unknown project ID raises `NotFoundError`.
6. Invalid or unsupported fields fail validation before persistence.
7. Insert and audit event are committed in one SQLite transaction.

## Security boundary

The store method is a persistence primitive. The caller must authenticate the actor and enforce request-size/source policy at the API boundary. The stored `actor_id` is not proof of authentication by itself.

The record is always created as `RECEIVED`. It exposes `execution_authorized=false`. It does not create tasks, call CAYU, approve a lifecycle gate, create a Snapshot, or issue an execution authorization.

## Verification

Run from repository root:

```bash
bash scripts/verify_pc0_p1.sh
```

The script runs the Phase 0 baseline tests and P1 store tests only. It does not run the full suite, mutate a production database, or contact CAYU.

P1 remains pending acceptance until test output and CI are tied to the exact PR head SHA.
