# SCC-CAYU Governance Contract

## Authority

- SCC is the sole governance authority.
- CAYU 0.28.0 is the operational execution engine.
- OpenCode is an execution harness; ECC is its capability library.
- ARKI Cockpit is an operator interface, not an authority.
- Models and GPUs are governed resources, not principals.

## Ownership boundaries

SCC owns identity/trust, policy, permissions, project scope, authorizations, dispatch permits, financial budgets, human approvals, governance audit, and acceptance.

CAYU owns agents, inference, tools, sessions, tasks, workers, leases, fencing, workflows, runtime budgets, retries, recovery, artifacts, and execution telemetry.

Use native CAYU behavior first. SCC must not recreate CAYU task stores, leases, workers, or workflow/recovery machinery. An adapter is justified only for a missing integration seam.

## Required execution controls

1. Authenticate a real principal at a trusted ingress boundary.
2. Bind that principal to a registered motor/workload and least-privilege permissions.
3. Evaluate project, operation, payload, resource grant, budget, expiry, policy version, and required approval.
4. Issue a short-lived, single-use permit bound to intent, motor, payload digest, and authorization generation.
5. Consume the permit before CAYU admits a native task.
6. Authenticate worker lifecycle callbacks independently. A worker_id supplied in JSON is not identity.
7. Keep governance evidence in SCC and operational evidence in CAYU.
8. Fail closed on unknown identity, stale generation, mismatch, expiry, revocation, or missing approval.

A shared bearer token may protect a local service boundary but does not identify an individual workload. A UI health check returning 200/401 must distinguish service reachability from authorization success.

## Security protocol requirements

- No local agent allowlist may override SCC policy.
- No protection orchestrator may grant execution permissions independently.
- Hashes, signatures, audit records, quarantine, scanning, and rollback must state exactly what they prove.
- SHA-256 digests are not digital signatures.
- Rollback is successful only after restoring verified bytes and checking the resulting digest.
- Keys must be cryptographically generated, protected, persistent where required, and rotatable. No source-code defaults or timestamp-derived keys.
- Quarantine and filesystem operations must enforce canonical workspace boundaries, symlink handling, atomicity, and race-resistant checks.

## UI truthfulness

The Cockpit must distinguish:
- reachable / unreachable;
- authenticated / unauthorized;
- healthy / degraded;
- operationally ready / not ready.

It must display evidence timestamps and the source service. It must not infer that SCC is offline from HTTP 401, or that an artifact is signed merely because a SHA-256 digest exists.

## Change discipline

- Work on focused branches and PRs; do not push directly to main.
- Do not run GitHub Actions unless explicitly approved; local validation and Gitea compatibility are preferred.
- Do not delete worktrees, branches, ignored files, untracked files, backups, or local data without dependency and preservation checks.
- Every accepted capability requires executable tests and retained evidence.
