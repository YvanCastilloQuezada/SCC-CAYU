# SCC-governed dispatch and reconciliation E2E

## Purpose

Close the gap between the existing three-process CAYU HTTP cycle and the SCC
execution-governance boundary. This increment adds an orchestration helper that
uses the deployed SCC HTTP API for dispatch and reconciliation while retaining
CAYU HTTP for native task completion and authenticated artifact readback.

It does not create a Snapshot, authorization, or dispatch intent. Those records
must already exist in SCC and must be supplied by their persisted identifiers.

## Implemented in this increment

- Dispatch through
  `POST /v1/execution-dispatch-intents/{intent_id}/dispatch`.
- Exact replay of the identical SCC request and assertion of stable CAYU task
  and dispatch-intent identities.
- Readback of the persisted SCC dispatch intent and its original authorization.
- Full correlation checks across project, plan, task, request digest, authorization, Snapshot ID/digest, authorized workstreams, and CAYU runtime task identity.
- Exact Snapshot ID and SHA-256 binding checks before reconciliation and again in the final intent projection.
- Native CAYU terminal-task wait and authenticated artifact readback using the
  existing helpers, including receipt and content-digest verification.
- Reconciliation through
  `POST /v1/execution-dispatch-intents/{intent_id}/reconcile`.
- Final SCC intent readback requiring `SUCCEEDED` and preserving the original
  authorization, intent, project/plan/task scope, request digest, Snapshot,
  authorized workstreams, and runtime execution identity.
- Unit coverage for successful orchestration, replay identity substitution,
  and Snapshot substitution.

## Explicit non-goals

- No direct SQLite writes from the orchestration helper.
- No second authorization or authorization renewal.
- No direct CAYU dispatch from the new governed orchestration path.
- No replacement of CAYU's native opportunity worker or artifact store.
- No production execution enablement.
- No claim that QCID, Design Standard verification, or human acceptance has
  been proven by these helper tests. Those remain separate final acceptance
  gates in the complete business E2E.

## Test command

From `cayu-app`, using the project's selected Python environment:

```bash
python -m pytest tests/test_opportunity_e2e_support.py -q
```

The remote CI run `Tests #2800` completed successfully for exact code
HEAD `ce6bf3a600e5dbc3b8fb298be4980776f317f852`. The SCC Governance,
CAYU App, OPC Agents, and SCC Container jobs all completed with
`success`. This validates the committed suites and container liveness smoke
test; it does not establish that the live three-process governed dispatch
scenario below has executed.

## Integration blocker status — atomic persistence implemented

The previously documented split transaction between HTTP dispatch and
`dispatch_operation_links` has been corrected in the current branch.

- `SQLiteStore.create_governed_operation()` persists or recovers the
  OperationRequest and its existing `dispatch_operation_links` row under one
  `BEGIN IMMEDIATE` transaction.
- The HTTP handler calls this shared store primitive directly. It no longer
  creates a `GovernedDispatchCoordinator(runtime=None)` merely to invoke the
  coordinator's private link method.
- A conflicting link aborts the transaction, including the newly inserted
  operation and audit event.
- The Snapshot-bound HTTP test now asserts exactly one operation, one durable
  link, the correct intent/digest correlation, and the original authorization.

The implementation and regression tests are committed. The atomicity increment
still requires a successful CI run on the exact latest HEAD. The separate live
three-process SCC → CAYU HTTP → native worker → durable receipt/artifact
readback → SCC reconciliation scenario remains unexecuted and is still an
acceptance gate.

A second digest-contract mismatch was confirmed and a code correction has
now been committed:

- The HTTP opportunity intent is created and validated with
  `opportunity_request_digest()`, whose canonical fields are
  `project_id`, `plan_id`, `scc_task_id`, `request_id`, `idea`, and
  `context`.
- `PersistedSnapshotResolver` previously reconstructed a different object
  and hashed it with `SQLiteStore.digest_payload()`.
- The resolver now recomputes the intent digest using
  `opportunity_request_digest()` from the persisted OperationRequest fields.
  The existing `get_operation_request()` path independently verifies the
  OperationRequest storage-integrity digest before semantic correlation.
- The resolver fixture now uses the canonical opportunity digest and includes
  a rehashed semantic-payload substitution regression case.

Code and test commits:
- `7ec15fa62229d803b2cb64541f30f284616a89e0`: resolver digest correction.
- `a73d22551a55757eab1371af32e98477b55f44e3`: canonical resolver fixture.
- `e4ce3cd4796f88c473a92879cb5557e54c14f8df`: semantic substitution test.

This correction has not yet been executed in CI. The separate missing
OperationRequest / dispatch-operation link in the HTTP dispatch path remains
unfixed and is still a blocker for the live E2E.

## Remaining integration gates

1. Provision a clearly marked E2E fixture through existing SCC domain services
   and contracts, not direct SQL or fabricated evidence.
2. Supply the already-persisted Snapshot, authorization, and dispatch intent
   to `run_scc_governed_opportunity_http_cycle`.
3. Configure SCC's internal CAYU dispatch and readback endpoints to the
   independent CAYU HTTP process, with distinct least-privilege credentials.
4. Verify the actual three-process scenario and durable SQLite recovery after
   process restart.
5. Run QCID from the reconciled intent, then Design Standard verification and
   acceptance using independent principals and exact Snapshot/authorization/
   intent references.
6. Execute negative-path tests for timeout ambiguity, altered payload, expired
   or revoked authorization, worker interruption, stale fencing, artifact
   corruption, and replay after restart.
7. Record the full evidence manifest and test results for the exact commit.

## Status

Implementation and stronger readback assertions added. CI run `Tests #2800`
passed on exact code HEAD `ce6bf3a600e5dbc3b8fb298be4980776f317f852`
across SCC Governance, CAYU App, OPC Agents, and SCC Container. No live
three-process SCC-governed dispatch E2E has yet been executed in this
remote-edit session; the integration gates above remain open.
