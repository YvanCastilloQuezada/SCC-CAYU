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


## Test correction — 2027-01-01

The first exact-head run exposed a defect in the new test, not in the production
counter: the test injected arbitrary exceptions through the SCC authorization
adapter, but the worker intentionally wraps unexpected adapter failures as a
fail-closed authorization verification error. That test setup did not model
the real failure stages.

The test now exercises each classification at its actual handler boundary:
SCCAuthorizationError from authorization, SecurityGateError from the security
scan, ValueError from an unsupported task type, and RuntimeError from a missing
active lease. The production wrapper and fail-closed authorization behavior
remain unchanged.

The corrected test is included in exact-head commit `ae07174bf0a5f687f3b01f2eeb21b49089c44e92`. Tests workflow `53195922914` completed successfully; CAYU app reported 226 passed and the worker failure-metric regressions are included in the suite. P7 remains PARTIAL because queue polling, lease loss, abandoned-task recovery, retry counters, full cross-process trace continuity and external collector acceptance are not demonstrated by this handler-level metric.
