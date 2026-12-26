# CAYU Capability Catalog and Selector

**Status:** planner implemented as a library component; production dispatch and SCC admission integration are not implemented.

## Responsibility

The catalog and selector are owned by CAYU. SCC remains the authority that issues business authorization. The selector accepts an AuthorizationScope projection only after a trusted caller has validated the authorization through the authenticated SCC boundary. The dataclass itself is not cryptographically protected and performs no SCC lookup. It is not a signature, credential or substitute for that adapter. Until the adapter is wired, callers must not treat construction of this object as proof of authorization.

## Current implementation

- cayu-app/capabilities/catalog.py defines capability descriptors, an in-process catalog, a bounded authorization projection, and deterministic single-operation selection and ordered composition planning. Tests cover route preference, stable priority tie-breaking, allowlist narrowing, availability, duplicate registration and rejection of partially unauthorized sequences.
- Selection excludes disabled, unavailable, unregistered, unauthorized and operation-incompatible capabilities.
- Route preferences are hints only; they never override the SCC allowlist.
- Plans preserve the authorization reference and scope digest for later correlation.
- No capability is invoked by the planner. A sequence is accepted only when every step is individually authorized; all planned steps retain the same authorization reference and scope digest.

## Route descriptors

The catalog can describe the four accepted routes: IK_llama.cpp, OpenCode, specialist agents/frameworks, and external providers/integrations.

A route is selectable only when an actual adapter registers its descriptor and reports availability. The existence of a route label does not mean its adapter is installed or operational.

## Required next integration

1. Implement an authenticated SCC authorization adapter and ensure only verified decisions can produce the authorization projection.
2. Build catalog entries from concrete, versioned adapters and health probes.
3. Add multi-step composition with explicit parent/child operation identity, effect constraints, cancellation and idempotent recovery.
4. Dispatch through CAYU's native task/agent/tool lifecycle, not a parallel engine.
5. Correlate receipts and immutable evidence to the SCC authorization, CAYU operation and selected capability.
6. Prove all paths with integration and security tests.

Until those steps are complete, this library is a tested selection primitive, not a production capability router.
