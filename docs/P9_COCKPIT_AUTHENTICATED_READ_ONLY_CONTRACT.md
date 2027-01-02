# P9 — Cockpit authenticated read-only integration contract

**Status:** CONTRACT PREPARED; LIVE ADAPTERS NOT IMPLEMENTED  
**UI owner:** existing cockpit/ prototype  
**Governance authority:** SCC  
**Operational source:** CAYU 0.28.0 and its canonical stores

## 1. Decision

P9 must evolve the existing cockpit, not replace it. The browser-only prototype remains explicitly disconnected until server-side adapters expose canonical data through authenticated APIs. This contract defines the minimum safe integration boundary; it does not claim that live integration exists.

No browser-local project, fabricated event, fixture, placeholder metric or cached response may be presented as current operational state.

## 2. Read-only resource contract

Each resource response must include contract_version, source_system (SCC or CAYU), resource_type, stable resource identifier, observed_at (UTC), freshness (FRESH, STALE, UNAVAILABLE), typed canonical data and evidence_refs where available.

| Cockpit view | Authoritative source | Minimum read-only projection |
|---|---|---|
| Projects and routes | SCC | project identity, route, phase, lifecycle status |
| Governance decisions | SCC | decision identity, status, scope, digest, conditions |
| Dispatch and authorization | SCC | authorization reference, exact operation binding, dispatch state |
| Tasks and workers | CAYU | task identity, declared type, state, permitted worker/claim metadata |
| Receipts and artifacts | SCC/CAYU | receipt identity, status, content digest, evidence references |
| Audit events | SCC | immutable event identity, actor, action, outcome, timestamp |
| Health and telemetry | Each service | source timestamp, service health, bounded-cardinality metrics |

A missing source must be represented as UNAVAILABLE, never as an empty successful collection. Stale data must be visibly marked and must not be used to authorize an action.

## 3. Authentication and authorization

- Authenticate the operator at the server boundary using the canonical SCC identity/session mechanism.
- Enforce project-level authorization and role/attribute policy on every request; hiding UI controls is not authorization.
- Use service identity for SCC-to-CAYU reads. Do not forward browser bearer tokens to CAYU.
- Enforce project scope before querying or serializing canonical records.
- Deny by default on missing, invalid, expired or out-of-scope identity.
- Never expose workload secrets, provider credentials, raw prompt contents, private payloads or unrestricted filesystem paths.
- Record sensitive-resource access in the canonical SCC audit trail where policy requires it.

No new identity provider, authorization authority, data store or proxy runtime is permitted.

## 4. API adapter requirements

Adapters must be server-side, typed, read-only and thin. They must call existing SCC/CAYU APIs or read services, not open private SQLite files or duplicate business logic. They must apply schema validation, bounded pagination, explicit timeouts, safe error mapping, source freshness, correlation propagation, redaction and project-scope checks.

Initial routes may be mounted under the existing SCC server only after canonical auth middleware and service-to-service identity are confirmed. Do not introduce an unauthenticated convenience endpoint.

## 5. UI acceptance

- Replace prototype-only source labels only when the corresponding adapter is live and authenticated.
- Show source, observed time and freshness for every operational panel.
- Distinguish loading, empty, stale, unavailable and forbidden states.
- Provide keyboard navigation, visible focus, semantic labels and responsive layout.
- Keep mutation controls disabled until separate governed action contracts exist.
- Do not allow the cockpit to create approvals, snapshots or execution authorizations.

## 6. Required tests

1. Authenticated in-scope read returns canonical source data.
2. Missing, invalid or expired identity is denied.
3. Cross-project read is denied.
4. SCC/CAYU unavailable is rendered as unavailable, not empty.
5. Stale data is marked and not used for decision-making.
6. Sensitive fields are redacted.
7. Pagination and query limits are enforced.
8. Trace context is propagated without high-cardinality metric labels.
9. Browser UI never exposes mutation actions in read-only mode.

## 7. Current state

The existing cockpit/app.js contains browser-local state and explicit No conectado source indicators. cockpit/README.md states that project creation and copilot intent are local-only. No live adapter is claimed by this contract.

**P9 acceptance remains open** until server-side authenticated adapters, negative tests, readback against canonical sources and UI freshness/error states are implemented and demonstrated on the same commit.
 
## 8. Implemented server boundary increment — 2026-12-31

The SCC API now exposes `GET /v1/cockpit/projects/{project_id}` as a read-only project workspace projection. It:
- requires the existing trusted `principal_resolver`;
- requires the exact project-scoped permission `cockpit:project:{project_id}:read`;
- reads project, bounded tasks and bounded operations from the canonical SCC SQLiteStore;
- returns contract version, source system, resource identity, observation time and freshness;
- rejects unknown query parameters and task/operation limits outside 1–100;
- performs no writes and does not create approvals, snapshots or execution authorizations.

Regression tests cover missing principal, project-scope denial, canonical project/task readback and bounded task/operation pagination.

**Remaining P9 work:** the browser cockpit is not yet wired to this endpoint; the current deployment does not establish a browser session-to-SCC trusted principal bridge. CAYU task/worker, artifact/receipt, audit and telemetry projections are not yet exposed through this read model. The SCC operations projection is read-only and must not be mistaken for CAYU worker/runtime telemetry. Do not deploy the browser UI with a privileged bearer token or store such a token in browser storage. P9 remains PARTIAL until the existing operator identity boundary can safely call this API and remaining source projections are implemented and tested.


## 9. Deployment identity boundary verification — 2026-12-31

A deployment-level review of `docs/SECURITY.md`, `deploy/README.md`, `identity.py`, the SCC API composition and the workload verifier confirms the following boundary:

- `AuthenticatedPrincipal` is a verified-principal data contract; it does not authenticate credentials.
- `principal_resolver` is an injected host integration point. The repository does not currently configure a human operator identity issuer, session verifier, OIDC/JWKS trust or canonical role-to-permission mapping for browser requests.
- The configured HMAC workload-token mechanism authenticates short-lived machine/workload requests. It is not a human operator identity provider and must not be repurposed as a browser login mechanism.
- The deployment documentation explicitly states that non-worker authenticated routes remain fail-closed and that the bootstrap operator ID is an asserted audit label, not verified human identity.
- The cockpit therefore has no verified browser-session-to-SCC-principal bridge in this branch.

**P9 consequence:** do not wire the browser to the project read endpoint until the deployment supplies a trusted operator identity/session verifier and a server-side resolver that emits the canonical `AuthenticatedPrincipal`. Do not add a second identity provider, treat CAYU BasicAuth as SCC identity, accept a caller-supplied principal ID, or expose workload HMAC tokens to browser code.

The next implementation boundary is an adapter to the existing deployment identity mechanism once that mechanism exists and its issuer, session validation, permission mapping, expiry/revocation behavior and project scoping can be tested. Until then, the SCC project read endpoint remains an independently tested server contract, not a browser-integrated feature.
