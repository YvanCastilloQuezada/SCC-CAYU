# Architecture Decision Record: SCC governs; CAYU executes

Status: Accepted target architecture
CAYU target: 0.28.0

## 1. System boundary

The system has one governance authority and one operational execution engine.

### SCC — governance authority
SCC owns:
- identity and trust decisions for principals, workloads, and motors;
- policy evaluation, permissions, scoped authorizations, dispatch permits, and revocation;
- portfolio, opportunity, project, business-case, lifecycle gates, financial budgets, schedule commitments, and acceptance;
- human-delegation boundaries and approvals for legal, financial, production, and externally visible effects;
- governance audit records and durable evidence of decisions.

SCC does not execute agent tasks, own worker leases, implement a second workflow engine, or duplicate CAYU runtime stores.

### CAYU 0.28.0 — operational engine
CAYU owns its native:
- agents, model inference, tools, environments, and execution;
- task/session lifecycle, workers, leases, retries, and recovery;
- durable operational workflows and task persistence;
- runtime budgets, evaluations, artifacts, and execution telemetry.

Use CAYU's native public APIs and extension points first. Add an adapter only where a required integration capability is absent. Do not fork CAYU internals or recreate its stores in SCC.

### OpenCode and ECC
- OpenCode is an execution harness/environment used by an execution motor.
- ECC is a library of capabilities for that harness: agents, skills, commands, hooks, tools, prompts, and workflows.
- ECC is not a separate task engine or governance authority.
- Capability discovery or evaluation does not grant permission to install, activate, or execute a capability.

### ARKI Cockpit
The Cockpit is the operator interface. It reads service health and operational state from their owning services and submits governed requests to SCC. It must not make authorization decisions, bypass SCC, or report success based only on a local UI state.

### Models and hardware
Models, inference endpoints, GPUs, and compute capacity are resources assigned to an execution motor under SCC policy and resource grants. Hardware telemetry is not proof of workload identity or authorization.

## 2. Governed execution protocol

For every governed operation:
1. The Cockpit or an authorized integration submits an intent to SCC.
2. SCC authenticates the caller through a trusted identity boundary; user-supplied actor IDs and worker IDs are assertions/correlation data, not credentials.
3. SCC evaluates principal, motor, project, scope, action, policy version, resource limits, expiry, and any required human approval.
4. SCC issues a narrowly scoped, expiring, single-use dispatch permit bound to the intent, motor, payload digest, and authorization generation.
5. CAYU validates/consumes the permit before native task admission. CAYU retains ownership of task creation, worker leases, fencing, execution, retries, and recovery.
6. Lifecycle callbacks are authenticated as the actual workload. A body worker_id may only be checked as an exact-match assertion against the authenticated principal/motor binding.
7. SCC records governance outcomes; CAYU records operational execution evidence. Neither store substitutes for the other.

Unknown identity, mismatched motor, expired/revoked permit, changed payload, or missing approval must fail closed.

A shared bearer token alone authenticates possession of a shared secret; it does not establish a distinct workload identity. Do not treat it as sufficient worker identity.

## 3. Failure and revocation semantics

- SCC availability is required to obtain a new governed dispatch permit.
- CAYU may continue only work already admitted under a valid, bounded permit and its native execution policy. Offline continuation must not expand scope, renew authority, or create new externally visible side effects.
- Permit expiry, authorization revocation, motor suspension, or policy invalidation must prevent new admissions and governed lifecycle transitions according to the permit contract.
- CAYU remains responsible for safe task interruption/recovery using its native lifecycle.
- SCC retains governance decisions if CAYU is unavailable; CAYU retains operational records if SCC is unavailable.
- A completed model response is not approval, acceptance, or proof that an external side effect succeeded.

## 4. Security and trust boundaries

- Trusted identity must be established by a real verifier/middleware at the ingress boundary. Never construct authenticated principals from arbitrary request headers or JSON bodies.
- Bind identity to a registered workload/motor and least-privilege permissions.
- Use authenticated transport appropriate to the actual deployment (for example, a trusted reverse-proxy identity assertion with protected network boundary, workload certificates, or validated short-lived tokens). Select the mechanism only after documenting the real ingress topology.
- Keep public ingress loopback-only until TLS and authentication are configured.
- Inject secrets at runtime; never commit secrets or predictable fallback keys.
- Do not mount host home directories, SSH/Git credentials, Docker socket, or model credentials into coding sandboxes.
- Treat repository code and model-generated content as untrusted input.
- Quarantine, scanning, hashing, and recovery are operational controls, not substitutes for SCC authorization or a hostile-code sandbox.

## 5. Artifact integrity and recovery

- SHA-256 is a digest algorithm, not a digital signature.
- An integrity manifest must define canonical bytes, algorithm, version, artifact identity, and expected digest.
- Authenticity requires a protected HMAC key or asymmetric signing key, with key rotation and verification rules. A checksum alone detects accidental change only when its expected value is trusted.
- Recovery must restore bytes from a verified immutable snapshot or content-addressed backup, then verify the restored digest. Logging an intended restore is not a successful rollback.
- Artifact custody and retention must not become a second permission authority.

## 6. Repository and change policy

- Keep CAYU 0.28.0 upstream application composition canonical.
- Prefer CAYU-native capabilities; extensions/adapters must be thin and tested.
- SCC owns governance; CAYU owns execution. No duplicate task stores, worker leases, workflow engines, or runtime recovery systems.
- Keep GitHub Actions disabled unless explicitly approved; prefer local validation and Gitea-compatible workflows.
- No direct changes to main for architectural or security corrections. Use focused branches and pull requests.
- Preserve uncommitted local work, ignored files, data, and existing worktrees. Never infer that a clean tracked status makes a worktree disposable.

## 7. Acceptance criteria

A feature is not complete because the UI says online or an endpoint returns HTTP 200. Acceptance requires:
- authenticated principal and motor binding tested at the real service boundary;
- deny-by-default tests for missing, forged, mismatched, expired, replayed, and revoked credentials/permits;
- single-use/idempotency and payload-digest binding tests;
- native CAYU task admission and lifecycle tests;
- evidence that the Cockpit displays source-derived status and distinguishes offline, unauthorized, unreachable, and degraded;
- artifact restore tests that verify actual restored bytes and cryptographic integrity;
- retained test output and a documented deployment configuration.
