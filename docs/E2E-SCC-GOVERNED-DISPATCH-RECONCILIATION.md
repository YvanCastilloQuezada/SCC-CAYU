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

## Newly confirmed integration blocker

A source-level contract mismatch remains between the HTTP dispatch path and
reconciliation:

- The SCC HTTP dispatch handler in
  `packages/scc_governance/src/scc_core/api.py` validates the persisted intent
  and authorization, reserves budget, then calls `_submit_to_cayu(payload)`.
  It does not persist an `OperationRequest` or create a
  `dispatch_operation_links` row.
- `PersistedSnapshotResolver` in
  `packages/scc_governance/src/scc_core/opportunity_reconciliation.py`
  requires that exact durable link and resolves the persisted
  `OperationRequest` from it before it will accept the Snapshot.
- The link is currently created by
  `GovernedDispatchCoordinator.dispatch()`, but that coordinator path invokes
  its configured runtime directly. It is not the same as the SCC HTTP handler
  that the three-process E2E must exercise.

Therefore, a fixture that creates a link through the coordinator and then
submits through the HTTP handler would risk creating two execution paths or
pre-submitting the intent. That is not an acceptable E2E setup.

**Required code correction:** unify the HTTP dispatch operation persistence
with the existing governed dispatch operation/link contract, or introduce a
single shared domain operation that both paths call. It must persist exactly
one OperationRequest and one intent link, preserve the already-approved
authorization and Snapshot without creating a second authorization, and submit
to CAYU exactly once under the existing intent identity. Add an HTTP-level
regression test proving the link exists before reconciliation and that exact
replay does not create another operation, link, intent, or authorization.

This blocker is established by source inspection; it has not yet been patched
or validated by CI.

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
