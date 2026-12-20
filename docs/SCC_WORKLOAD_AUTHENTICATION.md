# SCC workload identity configuration for CAYU 0.28.0

CAYU lifecycle requests to SCC require two independent credentials:

1. `SCC_API_BEARER_TOKEN`: existing internal service-boundary token.
2. A fresh HMAC-SHA256 workload token sent as `X-SCC-Workload-Token`.

The CAYU `SCCDispatchClient` signs a new token for every lifecycle request
(claim, recovery claim, submission-started, runtime-submission and dispatch
permit consumption). It never reuses a token because SCC records each token
ID and rejects replay.

Configure these variables in the CAYU worker process:

- `SCC_API_BASE_URL`
- `SCC_API_BEARER_TOKEN`
- `SCC_WORKLOAD_KEY_ID`
- `SCC_WORKLOAD_HMAC_SECRET` (unique random secret, minimum 32 bytes)
- `SCC_WORKLOAD_ISSUER`
- `SCC_WORKLOAD_PRINCIPAL_ID`
- `SCC_WORKLOAD_MOTOR_ID`
- optional `SCC_WORKLOAD_TOKEN_AUDIENCE` (default `scc-workload-api`)

The exact issuer, principal ID, motor ID and key ID must match the SCC
`SCC_WORKLOAD_TOKEN_KEYS` server-side entry. The principal ID is also the
worker_id sent to SCC, so it must be stable; do not generate a UUID per HTTP
request. SCC independently checks the persisted Motor Registry binding and
the intent's motor ID.

The CAYU HTTP dispatch bridge requires `SCC_WORKLOAD_PRINCIPAL_ID` and passes
that stable identity to the native CAYU submission adapter. The endpoint's
existing bearer check remains in place; SCC still makes the authorization and
permit-consumption decision.

Never commit secrets, include them in logs, or reuse a CAYU secret for
OpenCode. Provision each workload separately. Rotate by provisioning a new
key ID and secret in SCC and CAYU, verifying traffic, then removing the old
key from SCC configuration.

## Required SCC registry provisioning

Before starting the worker, an SCC administrator must:
1. Register the target motor as ACTIVE.
2. Bind the exact `(issuer, principal_id)` pair to that motor.
3. Configure the matching key ID and secret in SCC runtime environment.
4. Configure the corresponding key and stable principal in CAYU runtime.

The SCC API fails closed if either the token or active registry binding is
missing. Do not enable public network access to the internal CAYU dispatch
endpoint; keep it loopback-only or behind a trusted internal TLS boundary.
