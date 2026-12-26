# SCC resource-scoped decision persistence foundation

Date: 2026-12-23  
Status: implementation foundation only; no approval authority or productive path is enabled.

## Purpose

Provide one append-only persistence primitive in the existing canonical SCC SQLite database for decisions about exactly one immutable resource revision. Initial resource types are deliberately limited to:

- `project_profile_revision`
- `preparation_bundle_revision`

This is not a general policy engine, identity provider, approval API, or execution authorization.

## Record contract

Each record binds:

- decision ID and idempotency request ID;
- verified principal subject and issuer supplied by the trusted caller;
- project ID;
- resource type and resource ID;
- positive revision and exact lowercase SHA-256 content digest;
- decision (`APPROVE`, `REJECT`, or `REVOKE`);
- policy reference, reason, creation time and optional expiry;
- for revocation, the exact prior approval decision ID.

The record receives a deterministic digest. The row and corresponding `audit_events` event are written in one SQLite transaction. The decision table rejects UPDATE and DELETE at the database boundary.

Idempotency is unique on `(principal_id, request_id)`. An exact replay returns the existing decision; reuse with different content conflicts.

## Resolver behavior

`resolve_governance_approval()` returns an approval only for an exact match of project, resource type, resource ID, revision and content digest, and only when the latest decision for that exact binding is an unexpired `APPROVE`.

A later `REJECT` or `REVOKE` prevents resolution as approved. A revocation must reference an existing approval for the same exact resource binding. A changed revision or digest does not inherit an earlier approval.

## Explicit non-authority boundary

The storage method is a persistence primitive. It does not authenticate the supplied principal and does not decide whether that principal may approve or revoke. Any future API/service caller must:

1. obtain the principal only from a trusted verifier;
2. distinguish human approvers from service identities;
3. enforce a reviewed, dedicated permission for the exact resource type and project scope;
4. validate that the resource revision and digest exist in canonical SCC state;
5. invoke this store only after authorization succeeds.

No permission names are granted by this change. In particular, `lifecycle:prepare`, `execution:dispatch`, `execution:reconcile`, Copilot access and recovery permissions do not imply profile or bundle approval.

## Deliberately not implemented

- No HTTP approval or revocation endpoint.
- No mapping from identity-provider claims to approval permissions.
- No eligible-approver roster or project-scope policy.
- No project profile or preparation bundle schema/provider.
- No execution authorization, dispatch, worker enqueue or CAYU side effect.
- No production activation.

Those controls require an explicit owner decision on the trusted issuer, human approver classes, permission grant source and project/resource scope. Until then, this foundation must not be exposed as an approval workflow.

## Qualification

The focused tests cover append-only enforcement, atomic audit evidence, digest/read-back, idempotent replay and request rebinding, exact resource/revision/digest resolution, rejection, and revocation. CI must complete on the PR head before this foundation is considered test-qualified.
