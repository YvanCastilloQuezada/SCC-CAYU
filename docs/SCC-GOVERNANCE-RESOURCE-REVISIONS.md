# SCC governance resource revisions

Status: storage foundation only. No approval endpoint, permission mapping, provider activation or execution path is added.

## Scope

GovernanceResourceStore stores immutable revisions for exactly two governed resource types:

- project_profile_revision
- preparation_bundle_revision

It uses the same SQLite database exposed by SCC SQLiteStore. It does not create a second database or policy engine.

## Revision contract

Each revision binds project ID, resource type, stable resource ID, monotonically increasing revision, canonical JSON content, SHA-256 content digest and creation timestamp.

The content is bounded to 1 MiB and must be JSON-serializable. Canonical encoding sorts object keys, uses compact separators, preserves UTF-8, and rejects NaN/Infinity. Database triggers reject UPDATE and DELETE. Each append writes an audit event in the same transaction.

## Approval separation

The resource record does not contain an editable approval status. Approval is resolved separately by SQLiteStore.resolve_governance_approval() against the exact tuple:

project_id + resource_type + resource_id + revision + content_digest

A later revision cannot inherit an earlier revision's approval. REJECT or REVOKE decisions are interpreted by the decision resolver; resource content remains unchanged.

## Deliberate limitations

This foundation does not yet define the complete project-profile or preparation-bundle domain schema, field provenance policy, authoring workflow, human approver roster, issuer trust configuration, or deployment permissions. Those must be specified and tested before exposing creation/approval routes or using the records to build production OPC inputs.

resolve_current(project_id, resource_type, resource_id) returns the latest canonical binding and is directly compatible with the resolver callback required by GovernanceDecisionService. The host must still use an authoritative SCC database and trusted callbacks.

## Tests

Tests cover same-database storage, revision increments, project/resource isolation, canonical digest, tamper detection, immutable triggers, invalid resource types, unknown projects and malformed/oversized JSON.
