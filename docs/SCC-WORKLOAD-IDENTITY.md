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

When this key configuration is present, it takes precedence over an injected
`principal_resolver`. Without workload keys, an explicitly injected resolver
remains a trusted-host integration point for controlled tests or deployments;
it must itself authenticate the credential and must never be a loopback or
development identity resolver in production. The actual production launcher
composition still requires a dedicated test and review before qualification.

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

CAYU 0.28.0 must be adapted to obtain a fresh signed token for every request and
omit the caller-supplied worker ID. Until that client adaptation and its
cross-boundary tests are complete, this API change is not deployable.

## Acceptance gates not yet satisfied

1. Unit tests execute successfully in the canonical Python environment.
2. HTTP tests prove each of the four routes rejects missing, invalid, replayed,
   wrong-motor and revoked credentials, and accepts only the matching active
   binding.
3. The production service launcher is identified and tested to ensure its
   principal resolver cannot be a development/loopback resolver.
4. CAYU 0.28.0 client signs every request with a fresh token and uses the same
   deterministic workload-owner derivation.
5. End-to-end claim, fencing, submission, receipt correlation and reconciliation
   pass without issuing another authorization.
6. CI is green. No secrets, production configuration, service restart or
   productive execution are performed by this branch.
