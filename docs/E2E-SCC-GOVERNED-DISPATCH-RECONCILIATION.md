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
