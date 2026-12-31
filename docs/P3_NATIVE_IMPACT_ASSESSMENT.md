# P3 — Native impact assessment

## Purpose

P3 adds a deterministic, read-only impact assessment over an explicitly versioned project baseline. It computes direct and transitive asset impact from proposed changes and the baseline dependency graph.

## Reuse boundary

- Route B remains the source contract for existing-product findings, change records, affected assets, risks, dependencies and evidence references.
- Route C remains the source contract for workstream partitioning and workstream dependencies.
- SCC Project Context Snapshot remains the immutable, provenance-bearing execution context. It is an optional exact binding on the impact report, not a replacement baseline.
- The implementation is a pure capability in OPC Agents. It introduces no database, registry, worker, API, runtime or artifact store.

## Contract

Input `ImpactAssessmentInput` carries project/request identity, baseline version and SHA-256, asset inventory, dependency edges, proposed changes and optional exact Snapshot ID/digest.

Each asset has a stable ID, type, version, criticality, dependencies, owner reference and evidence references. Each proposed change has a stable ID, target assets, change type, evidence references and an external-effect flag.

The builder:
1. Validates baseline digest, identities, unique IDs and dependency references.
2. Rejects unknown dependencies, unknown change targets and dependency cycles.
3. Computes direct impact and transitive dependent impact.
4. Produces a deterministic digest-bound assessment and explicit risk flags.
5. Keeps evidence status at `REFERENCED_NOT_VERIFIED`; it does not claim evidence verification.

## Governance and safety boundary

Every assessment requires human SCC review. The report always sets execution, funding and external-action authorization to false. An external-effect proposal is surfaced as a risk flag and raises the minimum risk level to HIGH; it does not grant permission.

The assessment is analytical output only. It does not mutate Route B/C dossiers, baseline records, Snapshot records or governance decisions.

## Verification

Focused tests cover transitive dependency closure, deterministic digest, criticality, external-effect flags, unknown references, dependency cycles, Snapshot binding, tamper detection and duplicate identities.

## Known integration boundary

This increment defines and tests the native analysis contract. A future lifecycle integration must map authoritative Route B/C and SCC baseline records into this input without inventing missing asset relationships or treating evidence references as verified evidence. Persisting the report must use an already-owned canonical artifact/evidence path; this module does not create a parallel store.


## Governed Route B/C adapters

The next increment adds `impact_input_from_route_b` and `impact_input_from_route_c` in `opc_agents.impact_route_adapters`.

- Route B accepts only a digest-valid B5 dossier with its exact digest-bound SCC review decision `ACCEPTED`. Each change maps its declared `affected_assets`, test-evidence references and external-effect flag. Every target must exist in the caller-supplied baseline inventory.
- Route C accepts only a digest-valid dossier with its exact digest-bound SCC review decision `ACCEPTED`. NEW workstreams are excluded from existing-asset impact. EXISTING and SHARED workstreams map only their declared `existing_asset_id`. Workstream dependency IDs are deliberately not converted into asset dependency edges.
- Both adapters require the explicit baseline version, SHA-256 digest and asset inventory. Neither adapter fabricates missing assets or dependencies.
- An optional Snapshot must pass SCC Snapshot digest verification and match the exact project/request identity. Its SCC-prefixed digest is normalized to the raw SHA-256 expected by the impact contract.
- The adapters are pure. They do not persist reports, change dossiers, authorize execution or verify evidence bytes. Evidence remains `REFERENCED_NOT_VERIFIED`.

Focused adapter tests cover accepted B5 mapping, exact SCC review gating, Route C existing/shared mapping, transitive closure from supplied baseline edges, and fail-closed behavior for tampered dossiers. Execution evidence is pending until the focused test file runs against the resulting branch HEAD.
