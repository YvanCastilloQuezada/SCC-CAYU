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
