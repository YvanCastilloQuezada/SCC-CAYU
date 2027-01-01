# P7 — Native CAYU worker failure metrics

Date: 2027-01-01

## Change

The existing Prometheus registry now exposes
`scc_cayu_worker_task_failures_total{failure_class}` for failures raised by
the native opportunity task handler. It reuses the existing metrics module and
worker-local loopback endpoint; no exporter, registry, store, ledger, or worker
was added.

The label is a finite enum:

- `authorization_denied`: SCC authorization adapter rejected the request.
- `security_rejected`: the request security gate rejected the input.
- `validation_error`: a ValueError propagated from the handler.
- `execution_or_persistence_error`: another ordinary exception propagated
  from workflow execution or durable task completion.

The existing attempt counter and duration histogram remain unchanged. Task,
project, authorization, dispatch, trace, and user identifiers are not metric
labels.

## Evidence boundary

A focused test verifies that each failure class increments exactly one
counter and that the exception still propagates to native CAYU. The handler
counter does not observe failures occurring outside the handler, including
native queue polling, lease renewal/loss, abandoned-task recovery decisions,
or process startup. Those events must not be inferred from this counter.

Retry and lease-loss metrics remain unimplemented until their native CAYU
contracts expose authoritative events to this worker. This change does not
claim P7 complete, does not change task retry/fencing semantics, and does not
change SCC authorization or reconciliation.

## Validation

Exact-head CI is required for the commits containing this change. Until the
Tests, P8, Security, and QCID workflows pass on the same PR head, this
increment is implemented but not CI-verified.
