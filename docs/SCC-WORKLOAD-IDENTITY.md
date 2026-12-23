# SCC workload identity boundary

Status: implementation branch / not production-qualified.

## Responsibility split

SCC remains the authority for workload identity, motor registration, permissions,
issuer/subject-to-motor binding, and audit evidence. CAYU 0.28.0 remains the
execution engine. This boundary does not create a second dispatch authorization
or permit protocol.

## Credential contract

SCC accepts a short-lived HMAC-SHA256 token in
`X-SCC-Workload-Token`. Tokens have:

- header: `alg=HS256`, `typ=SCC-WORKLOAD`, configured `kid`;
- claims: `iss`, `sub`, `motor_id`, `aud`, `iat`, `exp`, unique `jti`;
- maximum lifetime: 300 seconds (recommended 60 seconds);
- one-time JTI consumption in the canonical SCC SQLite database;
- server-side permissions from key configuration only. Token claims cannot
  grant permissions or choose an identity outside the configured key entry.

The API's existing SCC bearer token remains required. The workload token is an
additional identity credential, not a replacement for the service boundary.

Configure `SCC_WORKLOAD_TOKEN_KEYS` as protected runtime secret JSON. Example
shape (replace every illustrative value; never commit a real secret):

```json
{
  "cayu-028-key-1": {
    "secret": "<at-least-32-random-bytes>",
    "issuer": "scc-workloads",
    "principal_id": "cayu-028-worker",
    "motor_id": "cayu-028",
    "permissions": ["execution:worker"]
  }
}
```

Optional audience override: `SCC_WORKLOAD_TOKEN_AUDIENCE`; default is
`scc-workload-api`.

Workload HMAC verification is a separate resolver used only by the four worker
lifecycle routes. It does not replace the injected `principal_resolver` used
for human/service Copilot, dispatch authorization, or reconciliation. Worker
lifecycle routes fail closed when workload keys are not configured; they do not
fall back to a development resolver. The actual production launcher composition
still requires a dedicated test and review before qualification.

## CAYU 0.28.0 client

The canonical `packages/opc_agents/src/opc_agents/scc_dispatch.py` client now
supports the workload credential variables below and sends a newly signed
`X-SCC-Workload-Token` on every worker lifecycle request:

- `SCC_WORKLOAD_KEY_ID`
- `SCC_WORKLOAD_HMAC_SECRET` (minimum 32 bytes)
- `SCC_WORKLOAD_ISSUER`
- `SCC_WORKLOAD_PRINCIPAL_ID`
- `SCC_WORKLOAD_MOTOR_ID`
- optional `SCC_WORKLOAD_TOKEN_AUDIENCE`

The existing `SCC_API_BASE_URL` and `SCC_API_BEARER_TOKEN` remain required.
The client no longer serializes `worker_id` into claim, recovery, submission
or runtime-submission bodies. Its old method parameter remains temporarily
for source compatibility only; SCC ignores it and derives the fencing owner
from the verified issuer/subject tuple. Do not use the parameter as identity.

The client implementation is adapted from the earlier canonical OPC adapter
contract, not copied from or coupled to a CAYU 0.27.0 vendor tree. It does not
implement dispatch permits.

## Motor Registry

The registry is persisted in the same file-backed SCC SQLite database used by
the governance stores. SCC must register an active motor and bind the exact
issuer + principal pair to it before accepting workload requests. A binding
cannot be inferred from a request body or from an unverified token claim.
Revoked bindings and inactive motors fail closed.

Registry audit events are append-only. The implementation intentionally omits
the old `motor_dispatch_permits` table and its issue/consume APIs.

## Worker lifecycle HTTP contract

All four worker mutation routes require a verified principal with the
`execution:worker` permission and an active SCC Motor Registry binding:

- `POST /v1/execution-dispatch-intents/{intent_id}/claim`
- `POST /v1/execution-dispatch-intents/{intent_id}/claim-submission-recovery`
- `POST /v1/execution-dispatch-intents/{intent_id}/submission-started`
- `POST /v1/execution-dispatch-intents/{intent_id}/runtime-submission`

The caller must not send `worker_id`. SCC derives the fencing owner as
`workload:` + lowercase hex SHA-256 of UTF-8
`issuer + NUL + principal_id`. Request bodies are:

- claim / recovery: `{"lease_seconds": <integer>}`
- submission-started: `{"fencing_token": <integer>}`
- runtime-submission: `{"fencing_token": <integer>, "runtime_name": "...", "runtime_execution_id": "...", "status": "..."}`

The CAYU 0.28.0 OPC client adaptation is implemented and its unit tests pass in
CI. It obtains a fresh signed token for each lifecycle request and omits the
caller-supplied worker ID. Live cross-process integration remains an acceptance
gate.

## Validation evidence

GitHub Actions runs 616 (push) and 617 (pull request) completed successfully
on the resolver-isolation revision:

- SCC Governance: 522 passed, 1 skipped, 31 subtests passed (Python 3.14.8).
- CAYU 0.28.0 app: 45 passed; cayu check --fail-on warning passed; 4 OPC
  ArtifactStore adapter tests passed (Python 3.13).
- OPC Agents: 264 passed, 1 skipped (Python 3.14).

These results validate repository CI only. They do not establish a live service
deployment, real credential provisioning, or cross-process operation.

## Acceptance gates still open

1. There is currently no SCC service launcher in the repository deployment
   topology: Compose defines only the CAYU application service, while SCC is
   described as a later governance phase. Do not pretend the WSGI factory is
   deployed. A separately governed SCC service entry point and deployment
   definition must be established before production launcher tests are possible.
   It must require configured HMAC workload keys for worker routes and must not
   fall back to a development/loopback resolver.
2. Provision the motor record and issuer/principal binding through a controlled
   SCC administrative bootstrap procedure. Do not seed production identity
   records by ad-hoc SQL.
3. Run live cross-process claim, fencing, submission, receipt correlation,
   recovery and reconciliation against CAYU 0.28.0 without issuing a second
   authorization.
4. Validate key rotation, revocation propagation, backup/restore and SQLite
   concurrency in the target deployment environment.

No secrets, production configuration, service restart or productive execution
were performed by this branch.

## Controlled initial motor bootstrap

The workload-identity branch now includes the one-time bootstrap capability in the same canonical `MotorRegistry` used by the worker API:

- `MotorRegistry.bootstrap_motor_binding()` atomically creates the initial motor and issuer/subject binding in the canonical SCC database.
- An immutable singleton `scc_bootstrap_guard` prevents a second initial bootstrap.
- The motor registration and workload-binding audit events are committed in the same transaction.
- The offline `scc-admin bootstrap-motor` command requires an absolute persistent `SCC_DATABASE_PATH` and verifies a one-time token supplied through a hidden prompt against `SCC_ADMIN_BOOTSTRAP_TOKEN_SHA256`.
- The CLI is not an HTTP admin endpoint and does not grant dispatch authorization.
- The `operator_id` is an asserted audit label, not proof of a human identity. Operational use must be controlled outside this CLI boundary.

The implementation is covered by `test_scc_admin_bootstrap.py`: atomic creation, one-time rejection, immutable guard and denial before database mutation when the supplied token is wrong.

The bootstrap method and CLI were ported from the separate PR #31 implementation into this PR #29 branch so the workload verifier and the initial motor setup use one registry implementation. Do not merge or retain a second `MotorRegistry` from PR #31; reconcile its remaining branch-specific changes before closing that draft line.

CI for the bootstrap-port commit is still pending. This section describes the committed implementation and tests, not a passing result.
