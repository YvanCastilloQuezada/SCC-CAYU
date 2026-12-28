# SCC Workload Identity and Motor Binding — Normative Contract

**Contract ID:** scc.workload_identity_motor_binding  
**Version:** 1.0.0  
**Status:** implementation-aligned contract; production qualification remains open  
**Owners:** SCC Governance (identity authority), CAYU 0.28.0 (workload client/runtime)  
**Canonical database:** SCC SQLite database

## 1. Purpose and authority

This contract specifies how SCC authenticates a CAYU workload, binds it to an execution motor, authorizes worker lifecycle mutations, and correlates the resulting execution identity.

SCC owns motor registration, workload principal binding, permissions, revocation and audit. CAYU owns worker/runtime execution. The workload credential authenticates the caller; it does not authorize a task, create an execution authorization, or replace the original human/SCC authorization bound to a Snapshot.

No second identity database, dispatch permit, approval service or task engine may be introduced.

## 2. Canonical identities

A workload identity is the tuple (issuer, principal_id, motor_id, key_id). The trusted verifier resolves the credential to an immutable AuthenticatedPrincipal(principal_id, permissions, issuer). Motor binding is checked against SCC's persisted Motor Registry, not trusted from request JSON.

The effective worker/claim owner is derived by SCC: workload: + lowercase SHA-256(UTF-8(issuer + NUL + principal_id)).

The client must not establish identity by supplying worker_id, principal_id, issuer or motor_id in a request body. A workload for one motor cannot claim an intent belonging to another motor.

## 3. Credential wire contract

Header: X-SCC-Workload-Token: <token>

Token format: three-part compact signed token. Header: alg=HS256, typ=SCC-WORKLOAD, kid=configured key identifier.

Claims: iss, sub, motor_id, aud, iat, exp and unique jti.

Rules:
- HMAC-SHA256 signature; secret minimum 32 bytes.
- Lifetime 1–300 seconds; CAYU client currently issues 60-second tokens.
- Issuer, subject, motor and audience must exactly match the server-side key entry/configuration.
- SCC atomically consumes the JTI in its file-backed SQLite database and rejects replay.
- Tokens are generated per worker lifecycle request; never reuse a token.
- Permissions are configured server-side; claims cannot grant permissions.
- Secrets must not be placed in task payloads, prompts, artifacts, source control or logs.

Configuration:
- SCC: SCC_WORKLOAD_TOKEN_KEYS (JSON key map), optional SCC_WORKLOAD_TOKEN_AUDIENCE.
- CAYU: SCC_WORKLOAD_KEY_ID, SCC_WORKLOAD_HMAC_SECRET, SCC_WORKLOAD_ISSUER, SCC_WORKLOAD_PRINCIPAL_ID, SCC_WORKLOAD_MOTOR_ID, optional SCC_WORKLOAD_TOKEN_AUDIENCE.
- Both sides must agree on key ID, secret, issuer, principal, motor and audience.
- Existing SCC_API_BEARER_TOKEN remains a separate outer service gate.

## 4. SCC route authorization

The current API implementation selects the workload resolver for these routes:
- POST /v1/execution-dispatch-intents/{intent_id}/claim
- POST /v1/execution-dispatch-intents/{intent_id}/claim-submission-recovery
- POST /v1/execution-dispatch-intents/{intent_id}/submission-started
- POST /v1/execution-dispatch-intents/{intent_id}/runtime-submission
- POST /v1/design/artifacts (restricted OPC contribution path)
- GET /v1/design/artifacts/{artifact_id} (authenticated readback)

Execution lifecycle routes require the outer SCC bearer, verified AuthenticatedPrincipal, `execution:worker`, active motor/principal binding and valid intent state/fencing rules.

The Design Package contribution routes use separate least-privilege scopes:
- `design:submit`: may create only `REQUIREMENTS_SPECIFICATION` with server-forced `DRAFT` status. The request must contain exactly `project_id`, `artifact_type`, `content` and `evidence_refs`. SCC derives `owner_id` from the verified workload principal. Client-supplied owner, review status, reviewer, decision, Snapshot or authorization fields are rejected.
- `design:read`: may read one persisted artifact through `DesignStandardStore.get_artifact()`, which independently verifies the stored content digest.

Both routes require the outer SCC bearer, a valid one-use workload HMAC token, an active Motor Registry binding and the exact permission. These scopes do not grant `design:manage`, `design:review`, `design:authorize-execution`, `design:verify` or `design:accept`. Human approval and acceptance continue to require the separate trusted human principal resolver.

SCC derives worker ownership from issuer and principal. Request bodies are exactly: claim/recovery = lease_seconds; submission-started = fencing_token; runtime-submission = fencing_token, runtime_name, runtime_execution_id, status.

The human/general principal_resolver remains separate and is used for human-authorized dispatch/reconciliation routes. Workload identity must not be substituted for human reconciliation authority.

## 5. Motor Registry lifecycle

The authoritative registry persists motor ID/type/status, issuer/principal-to-motor binding and status, append-only registry events, and a one-time bootstrap guard.

Administrative operations are explicit: register motor, bind principal, suspend/revoke motor or binding, and bootstrap binding. Registration/binding is not an HTTP caller self-service operation. Production provisioning requires an SCC administrative actor and an auditable controlled path.

The verifier key entry and Motor Registry binding must agree. A valid HMAC token alone is insufficient if the binding is absent, revoked or motor inactive.

## 6. Failure and replay semantics

Reject before governance mutation when credential is missing, malformed, invalidly signed, expired, wrong audience, wrong issuer/subject/motor, replayed JTI, unknown key, missing permission, missing/revoked binding, inactive motor or intent scope mismatch.

Fencing protects ordering and stale ownership; it is not authentication. A retry after uncertain acknowledgement must use the existing intent and recovery protocol. Do not mint a new authorization or silently change workload identity.

## 7. Required conformance tests

- Valid token accepted once; same JTI rejected on replay.
- Invalid signature, unknown kid, wrong claims, expired token and malformed token rejected.
- Token permission cannot elevate server-side permissions.
- Unbound/revoked principal and inactive motor rejected.
- Wrong motor cannot claim another motor's intent.
- Each of the four routes rejects bearer-only requests.
- Caller-supplied worker identity is not accepted.
- Same verified principal owns claim, submission-started and runtime-submission.
- Stale fencing token and wrong principal are rejected.
- Human reconciliation resolver and worker resolver are not interchangeable.
- Restart preserves JTI replay state and motor bindings in SQLite.

## 8. Evidence and non-claims

The branch contains the HMAC verifier, Motor Registry and API route enforcement, and the CAYU client emits workload tokens for the four lifecycle mutations. This contract does not claim production credential provisioning, key rotation/revocation operations, protected network ingress, or a successful live cross-process E2E run. Those require separate deployment evidence and acceptance.

No additional identity mechanism is permitted without revising this contract and the C13 registry entry.

## 9. OPC Specification Engineering contribution scope

The CAYU specification coordinator submits its already-published bundle reference to the existing SCC Design Package API. The workload identity is a technical contributor, not a human reviewer.

The exact workload permissions are:
- `design:submit` for a DRAFT `REQUIREMENTS_SPECIFICATION` only.
- `design:read` for authenticated readback and digest verification.

The API must reject a workload submission that supplies `owner_id`, `review_status`, an artifact type other than `REQUIREMENTS_SPECIFICATION`, or any field outside the four-field contribution contract. The API must not route workload submissions through the human `design:manage` resolver. The existing human resolver remains authoritative for artifact review, formal review, Snapshot, execution authorization, verification and acceptance.

Conformance tests must prove: successful workload submit/readback against the canonical SCC SQLite file; active Motor Registry binding; rejection of missing scopes; rejection of body-supplied ownership or elevated review status; and rejection of attempts by the same workload principal to invoke human approval/acceptance routes.
