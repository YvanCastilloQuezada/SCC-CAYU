# SCC governance decision service boundary

Status: internal service foundation; no HTTP approval route or productive approval workflow is enabled.

## Purpose

This service adds the missing application-level gate between a trusted SCC principal, a canonical resource revision and the append-only decision store. It is deliberately policy-injected: the repository does not assign approver roles, grant permissions or select a production identity issuer.

## Required composition

The host must construct the service with two server-side callbacks:

- `resource_resolver(project_id, resource_type, resource_id)`: returns the canonical current resource binding, including project, resource type, resource ID, revision and content digest. Missing or mismatched resources fail closed.
- `authorization_resolver(principal, decision, project_id, resource_type, resource_id)`: evaluates the authenticated principal against deployment-controlled approval policy for the exact action and scope. It returns a non-empty, server-controlled policy reference only when authorized; otherwise it returns no grant.

The `principal` argument must be the `AuthenticatedPrincipal` returned by SCC's injected trusted `principal_resolver`. The service rejects other object types. It does not authenticate credentials itself.

## Trust and data rules

- Principal ID and issuer are copied from the trusted principal, never from request data.
- Policy reference is returned by the injected authorization resolver, never accepted from request data.
- Request fields are allow-listed. Caller-supplied identity, issuer, permission or policy fields are rejected.
- Canonical revision and digest are checked before the authorization callback is invoked.
- The authorization callback receives the exact decision, project and resource scope.
- The resulting record is persisted through the existing `SQLiteStore.record_governance_decision` primitive.
- Profile and preparation-bundle decisions remain distinct resource types.
- This module contains no default permission names, role mappings, approver roster, HTTP route, CAYU dispatch or execution authorization.

## Security boundary and remaining deployment work

The callbacks are trust boundaries. A production host must supply a cryptographically verified principal resolver and a reviewed authorization resolver backed by explicit deployment policy. The development identity provider is not a production substitute. The resource resolver must read the authoritative SCC revision store; it must not trust a client-supplied revision/digest pair.

The service intentionally does not define who may approve. That decision belongs to the deployment's governance owner and must be represented in the injected policy. Until the production trust root, grant source, human/service distinction and project/resource scope are configured and reviewed, no approval HTTP endpoint should be exposed.

## Tests

Focused tests verify that:
- identity and issuer derive from the trusted principal;
- policy reference derives from the server-side authorization callback;
- denial prevents persistence;
- canonical resource mismatch prevents authorization and persistence;
- untrusted principal objects are rejected;
- request-supplied identity/policy fields are rejected;
- unknown canonical resources fail closed.
