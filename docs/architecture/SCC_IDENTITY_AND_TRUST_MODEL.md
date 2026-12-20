# SCC identity and trust model

**Status:** target security contract; implementation is not yet present.
**Applies to:** SCC, Execution Engine A (CAYU + OpenCode + ECC), Execution Engine B (OpenCode + ECC), and the ECC evaluation runner.

## 1. Authority and identity are different

SCC is the sole corporate and governance authority. An identity proves which registered principal is communicating; it does not grant authority by itself. Authority comes from an active SCC policy decision and a narrowly scoped authorization.

A model response, repository file, local configuration, endpoint name, CAYU task state, OpenCode permission prompt, or ECC hook is never an SCC decision.

## 2. Principal classes

SCC maintains stable principal records for these classes:

| Principal class | Represents | May request/submit | May authorize/revoke/accept |
|---|---|---|---|
| human | Owner or explicitly delegated human authority | According to assigned role | Only within recorded delegation |
| governance_service | SCC internal governance service | Governance operations | Yes, only through SCC policy |
| execution_engine | One of the two execution engines | Submit work/evidence within scope | No |
| execution_component | A bounded component such as CAYU or OpenCode adapter | Only explicitly assigned service operations | No |
| evaluation_runner | Isolated ECC test runner | Consume an authorization and submit evidence | No |
| model_endpoint | A model-serving endpoint identity/provenance record | Produce assessments as untrusted input | No |

Motor identities are separate:
- `motor1.cayu-opencode-ecc`: CAYU + OpenCode + ECC.
- `motor2.opencode-ecc`: OpenCode + ECC.

CAYU is a component of Motor 1, not a third engine or authority. OpenCode/ECC components do not receive independent corporate authority merely because they are separately identifiable.

## 3. Model identity is provenance, not trust

Each model assessment records, at minimum:
- stable configured endpoint ID;
- endpoint URL and protocol;
- model ID returned by that endpoint's `/v1/models` response at evaluation time;
- provider/runtime when known;
- observation timestamp and request/run correlation ID;
- model artifact digest only when the runtime actually exposes a verifiable digest.

GPU allocation is execution metadata, not cryptographic model identity. Record the assigned device by observed runtime/device metadata; do not infer a model artifact, physical GPU identity, or trusted attestation from a port number or model display name.

An endpoint can be misconfigured, spoofed, replaced, or compromised. Therefore endpoint/model metadata is provenance. It does not authenticate the model's truthfulness or authorize actions. Model output is untrusted input and must be validated against schemas, source hashes, policy and evidence.

## 4. Permission separation

Scopes are assigned by SCC and are deny-by-default. Suggested minimum scope matrix:

| Scope | Human/governance SCC | Motor 1 / Motor 2 | ECC runner | Model endpoint |
|---|---:|---:|---:|---:|
| `ecc.proposal.submit` | policy-dependent | yes | yes | no direct grant |
| `ecc.authorization.read` | policy-dependent | no by default | yes, own run only | no |
| `ecc.authorization.consume` | no | no | yes, exact runner binding | no |
| `ecc.evidence.submit` | policy-dependent | yes, attributable | yes, own run only | no |
| `ecc.authorization.issue` | SCC governance only | no | no | no |
| `ecc.authorization.revoke` | SCC governance only | no | no | no |
| `ecc.run.accept` | designated SCC authority only | no | no | no |

The matrix is a policy baseline, not an implemented permission system. SCC must bind each grant to principal, resource, action, project/context, validity interval and policy version. Do not give both motors broad access to each other's workspaces or evidence by default.

## 5. Separate authorization domains

The identity layer is shared, but authorization records are not interchangeable:

- **Operational work authorization:** the PR #7 CAYU adapter reads `/v1/execution-authorizations/{authorization_id}` and the associated `/v1/execution-dispatch-intents/{intent_id}`. It binds a project/plan/task, request digest, CAYU runtime execution ID, policy version, expiry and execution limits.
- **ECC sandbox-test authorization:** the ECC lab contract defines `/v1/ecc/test-proposals`, `/v1/ecc/test-authorizations/{authorization_id}`, atomic consume/revoke operations, an execution lease and test evidence/acceptance endpoints. It binds one ECC proposal/source hash to one runner, sandbox image digest, exact command and resource envelope.

Do not reuse an operational opportunity authorization as permission to run an ECC test. Do not make the ECC test runner a general CAYU worker. Each authorization domain has its own resource type, approval policy, scopes, lifecycle and evidence contract, while both use SCC-managed principal identity, audit and signing infrastructure. A shared authentication primitive does not imply shared authorization semantics.

## 6. Authentication and signed authorization

1. Authenticate workload principals through SCC-managed identity (mTLS or an equivalent workload-identity mechanism).
2. SCC issues signed authorization/lease assertions only after its own policy and approval process succeeds.
3. The runner trusts only public keys provisioned through a trusted out-of-band deployment process. A key included in an API response is not automatically trusted.
4. Sign a canonical representation (RFC 8785 JCS is the proposed JSON representation) with Ed25519. Include a key ID and support rotation and revocation.
5. Bind every authorization and lease to issuer, subject, audience, exact principal, proposal ID, source hash, runner ID, sandbox image digest, exact executable and arguments, scopes, issued/not-before/expiry times, nonce and policy/audit references.
6. Enforce one-time nonce consumption atomically at SCC. Enforce expiry, revocation and audience/subject binding again immediately before execution.
7. A runner fails closed if SCC cannot be reached to consume or validate the authorization. A cached approval, local file, model-generated token or CAYU task status is not a fallback.

A signature proves that a trusted key signed a specific payload; it does not prove the underlying decision was appropriate. SCC must retain the decision record, approver/delegation, policy version and audit event.

## 7. Audit and revocation

SCC records principal registration and status changes, key issuance/rotation/revocation, authentication outcomes, scope grants, proposal submission, approval/denial, authorization issuance, read/consume, nonce replay, revocation, execution evidence and acceptance decisions.

Governance events are append-only and tamper-evident. Corrections are new events referencing the prior event; do not silently rewrite history. Logs must redact credentials, private keys, bearer tokens and sensitive process output.

Revocation is checked at authorization consumption and before the runner starts. Leases must be short-lived. The initial runner must not begin a new test if it cannot confirm the lease remains valid. A running sandbox's stop-on-revocation behavior requires a separately specified and tested control channel; do not claim instantaneous cancellation until implemented.

## 8. Trust boundaries

- SCC: authoritative principal registry, policy, approval, signing, revocation and audit.
- Motor 1 and Motor 2: separate authenticated workloads; execute only within SCC-assigned envelopes.
- CAYU: Motor 1 operational lifecycle; cannot issue or broaden SCC authority.
- OpenCode: harness permission enforcement; cannot replace SCC business/governance approval.
- ECC: capability content; treated as versioned, potentially untrusted input until reviewed.
- Model endpoints: untrusted inference services; output is evidence/input, never authority.
- ECC runner: isolated service principal; may consume a specific authorization and return evidence, never approve or accept its own run.

## 9. Existing implementation evidence and remaining gaps

A review of the separate, still-open PR #7 branch (`integration/scc-cayu-governed-dispatch-20261219`) found useful partial foundations:
- `Principal` and an injected `PrincipalResolver` protocol in `packages/opc_agents/src/opc_agents/governance_gate.py`;
- a SQLite append-only governance decision/transition ledger with human-principal and project-scope checks;
- a read-only `SCCAuthorizationAdapter` in `packages/opc_agents/src/opc_agents/scc_authorization.py` that checks an authorization/dispatch-intent record, request digest, ALLOW decision, revocation timestamp, expiry, policy version, limits and runtime task binding, failing closed when SCC is unavailable.

These are not yet proof of a complete identity and trust plane. PR #7 is a separate unmerged branch, so its code must be reconciled and tested before being treated as part of this PR's runtime. Its resolver is an injected interface, not a demonstrated persistent principal registry or workload identity provider. The inspected adapter uses a bearer token and read-only GET checks; the inspected code does not establish Ed25519 signed assertions, pinned-key verification, key lifecycle, atomic one-time nonce consumption, runner attestation or a tamper-evident workload authentication chain.

This document and its schemas define the target contract. They do not implement:
- a production SCC principal registry, workload identity provider or complete authentication middleware (the PR #7 resolver is only an injected interface);
- private-key storage/KMS, signing, verification, rotation or revocation service;
- scope evaluation or policy enforcement;
- atomic nonce ledger or replay protection;
- signed runner attestation or host/container integrity measurement;
- a cryptographically tamper-evident audit chain anchored to trusted keys (PR #7 has an append-only SQLite ledger with record digests, which is a useful but incomplete foundation);
- sandbox runtime, isolation or revocation-aware process control.

These are implementation prerequisites, not implied capabilities. Until they exist and pass tests, the ECC runner remains non-executing and model-proposed tests remain pending SCC review.

## 10. Acceptance criteria

Implementation is not qualified until tests demonstrate:
1. Unknown, disabled, expired and revoked principals are rejected.
2. Motor 1 credentials cannot impersonate Motor 2, and vice versa.
3. Neither motor, model endpoint nor runner can issue, revoke or accept an SCC decision.
4. Model endpoint identity and model ID are recorded as provenance and cannot be used as authorization.
5. Signature, audience, subject, source hash, command, image digest and expiry mismatches fail closed.
6. Concurrent nonce consumption yields at most one valid lease.
7. Revocation prevents any subsequent consume/start attempt.
8. Audit events preserve actor, decision, policy version, evidence references and correlation IDs without leaking secrets.
9. A successful runner exit does not automatically mark a proposal accepted.
