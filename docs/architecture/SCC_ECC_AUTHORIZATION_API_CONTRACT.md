# SCC ECC Authorization API Contract

Status: **architecture contract only; no endpoint is implemented by this repository yet.**

## Ownership

SCC is the sole decision authority. The ECC lab and future sandbox runner are untrusted clients. CAYU/OpenCode/ECC must not create, approve, extend, or reinterpret SCC decisions. This contract is transport-neutral; SCC may expose it over its existing authenticated API stack when that stack is ready.

## Lifecycle

1. The lab submits a test proposal reference and immutable evidence summary to SCC.
2. SCC stores the request, applies policy/budget checks, and routes it for the required human or institutional approval.
3. SCC issues an authorization only after an explicit approval. The authorization binds proposal ID, source hash, profile, immutable image digest, exact executable/argv, mount policy, resource ceilings, expiry, issuer, audit event, nonce, and signature.
4. The runner requests a one-time consume operation immediately before execution. SCC atomically checks that the authorization is active, unexpired, unrevoked, matches the submitted proposal/source/runner identity, and that the nonce has not been consumed. It then marks the nonce consumed and returns a short-lived signed execution lease.
5. The runner verifies the lease, enforces the profile and exact command, executes in an isolated disposable sandbox, and returns signed/hashed evidence.
6. SCC records evidence and makes a separate acceptance decision. A successful exit status does not imply acceptance.

## Required API operations

The eventual SCC API must provide equivalent operations. Exact paths may be adapted to SCC's established API conventions without changing the security semantics.

### Submit proposal

`POST /v1/ecc/test-proposals`

Request fields:
- `proposal_id`, `capability_id`, `source_hash`, `upstream_commit`;
- `test_type`, objective, procedure, acceptance criteria, risk level;
- evaluator identities and assessment/evidence references;
- requested profile and rationale (request only; not a grant).

Response: `202 Accepted` with `request_id`, `status=pending_review`, and audit reference. It must not contain an executable authorization.

Idempotency: repeated submissions with the same proposal ID and source hash must return the existing request or a deterministic conflict; they must not create duplicate approvals.

### Read decision

`GET /v1/ecc/test-authorizations/{authorization_id}`

Requires authenticated client identity and least-privilege authorization. Returns current status and signed authorization only to an eligible runner. Revoked, expired, rejected, consumed, or unknown records must not be returned as active.

### Consume authorization (atomic)

`POST /v1/ecc/test-authorizations/{authorization_id}/consume`

Request fields:
- `proposal_id`, `source_hash`, `nonce`;
- `runner_id`, `runner_attestation`;
- `requested_at` and a unique request idempotency key.

The operation must be atomic and single-use. Exactly one concurrent request may consume the nonce. It must re-check revocation and expiry at consumption time, not rely on a prior GET. On success, return a short-lived signed execution lease bound to the authorization, runner, exact command, image digest, source hash, and lease expiry. Replays and mismatches fail closed and create audit events.

### Revoke authorization

`POST /v1/ecc/test-authorizations/{authorization_id}/revoke`

Requires SCC governance privilege and a reason. Revocation is durable, audited, and takes effect for all unconsumed execution attempts. Already consumed leases must be short-lived and revocation-aware where the runtime permits; the runner must stop before starting if it cannot confirm a valid lease.

### Submit evidence

`POST /v1/ecc/test-runs/{run_id}/evidence`

Requires runner identity and binds evidence to authorization ID, proposal ID, source hash, image digest, command, terminal status, measured resource use, artifact hashes, and log-redaction status. SCC returns an evidence receipt and audit reference. Evidence submission does not accept the test automatically.

### Record acceptance decision

`POST /v1/ecc/test-runs/{run_id}/decision`

SCC-only governance operation. Allowed outcomes: `accepted`, `rejected`, `needs_review`. Requires decision maker, rationale, evidence receipt, timestamp, and audit event. This decision is separate from test execution.

## Security requirements

- TLS in transit and authenticated service identities (mTLS or an equivalent SCC-managed workload identity).
- Authorization decisions are signed by SCC-managed keys. Use Ed25519 initially; key IDs and rotation/revocation are mandatory.
- The runner pins trusted SCC public keys; no public key is trusted merely because it is included in the response.
- Canonical signing representation must be specified and implemented consistently (for example RFC 8785 JSON Canonicalization Scheme). Signatures cover every authorization field except the signature value itself.
- Enforce expiry, revocation, one-time nonce consumption, and idempotency server-side.
- Never accept an authorization from a local file, model response, environment variable, repository fixture, or unsigned request body.
- Deny network and credentials by default. No host mounts, sockets, devices, or GPU passthrough in the initial profiles.
- Enforce the intersection of profile ceilings and authorization limits; reject unknown fields and unknown profiles.
- Audit proposal submission, decision, issuance, read, consume, replay, revocation, execution evidence, and acceptance.
- Do not log secrets, private keys, bearer tokens, or unredacted process output.

## Failure behavior

All mismatches, invalid signatures, expired/revoked decisions, replayed nonces, unknown runner identities, unsupported profiles, excessive resource limits, and image/source drift must fail closed. Do not silently downgrade to local approval or an alternate command.

## Explicit non-goals

This contract does not implement SCC endpoints, identity management, cryptographic key storage, a sandbox runtime, a command executor, or GPU isolation. Those must be implemented and tested in SCC/the runtime owner before any model-proposed test is executable.
