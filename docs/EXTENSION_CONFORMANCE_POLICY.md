# Extension Conformance Policy

**Contract status:** policy baseline; extension-specific conformance remains required.  
**Authority:** SCC. **Operational engine:** CAYU 0.28.0.

## Purpose

Define how third-party or internal capabilities may extend SCC-CAYU without creating a second runtime, authority, registry or persistence system.

## Required declaration

Every extension must provide a versioned manifest containing:

- Stable extension ID and semantic contract version.
- Owner and maintenance contact.
- Existing host extension point and supported host versions.
- Input/output schemas and deterministic validation rules.
- Required permissions, resource scope and secret references.
- Lifecycle hooks, timeout, cancellation and failure behavior.
- Idempotency and retry semantics for side effects.
- Data classification, retention and deletion responsibilities.
- Compatibility, migration and rollback policy.
- Conformance test entry point and evidence digest.

## Admission gates

1. Resolve the host extension point from the existing catalog/contract; reject undeclared hooks.
2. Validate the manifest and schemas before loading.
3. Enforce SCC-issued identity, scope and permissions at the trusted boundary.
4. Keep provider credentials outside extension payloads and untrusted execution contexts.
5. Execute conformance tests for valid, malformed, unauthorized, cross-project, replay and timeout cases.
6. Record version, artifact digest, test evidence and approval in the existing governance/evidence stores.
7. Reject extensions that introduce their own worker engine, task lifecycle, policy authority, agent registry or durable source of truth.

## Lifecycle

`PROPOSED → VALIDATED → REVIEW_REQUIRED → APPROVED → ENABLED → DEPRECATED/REVOKED`

Only SCC can approve or revoke governed enablement. Validation is not approval. An extension must fail closed when its contract version or permission envelope is unsupported.

## Current status

This policy defines the admission contract. It does not claim that a generic extension installer, marketplace or runtime loader exists. Each extension point must demonstrate its own adapter and conformance tests before being called implemented.
