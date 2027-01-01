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

## P3.1 — SCC-approved inventory contract

The SCC package now defines `scc_core.impact_inventory` as the validated content contract for the P3 inventory embedded in an existing `ProjectDirectorStore` baseline revision.

The baseline's `impact_inventory` object has:
- `contract`: `scc.project.impact_inventory`
- `version`: integer `1`
- `assets`: non-empty explicit records with `asset_id`, `asset_type`, `version`, `criticality`, `dependency_asset_ids`, `owner_ref`, and `evidence_refs`.

The validator rejects duplicate asset IDs, self-dependencies, unknown dependency targets, invalid criticality, missing owner/type/version, duplicate references, unsupported contract versions and empty inventories. It does not infer assets, owners, dependencies or evidence.

`get_approved_impact_inventory()` first resolves the exact project/baseline pair through `ProjectDirectorStore.get_approved_baseline()`. The existing Project Director read path verifies the enclosing baseline content digest. The resolver then validates the inventory and returns its exact baseline ID, revision, content digest and approval lineage with the normalized assets. Draft or cross-project baselines cannot be resolved.

This is an additive content contract; it creates no table, registry, store, approval mechanism or independent digest. Existing approved baseline revisions remain immutable. Projects that need P3 inventory must create and obtain approval for a new baseline revision containing the explicit inventory.

### Current boundary

This increment closes the SCC-side contract and provenance resolver only. The Route B/C adapters still accept caller-supplied inventory arguments and have not yet been migrated to consume `ApprovedImpactInventory`. Snapshot baseline equality and immutable report publication/readback are also pending. P3 is not complete.

### Focused tests added

`packages/scc_governance/tests/test_impact_inventory.py` covers approved-only resolution, project scope, exact revision/digest/approval lineage, missing inventory, unsupported version, invalid criticality, unknown dependencies, missing owner and duplicate asset IDs. Execution remains pending until the branch is checked out and the focused tests are run.


## Publicación durable del informe P3 — 2026-12-30

Se añadió `opc_agents.impact_artifacts.persist_impact_assessment` como adaptador
de publicación hacia el ArtifactStore de CAYU 0.28.0 ya existente. No crea
tablas, bases de datos ni un registro de artefactos paralelo.

El adaptador:
- verifica el digest del informe P3 antes de publicarlo;
- serializa un payload JSON canónico;
- deriva una identidad estable de proyecto, solicitud y baseline;
- publica `impact-assessment.json` en el ArtifactStore configurado;
- lee el artefacto de vuelta y compara bytes, SHA-256, identidad, digest P3
  y digest del baseline;
- mantiene explícitamente desactivadas las autorizaciones de ejecución,
  financiación y acciones externas.

La publicación repetida del mismo informe debe ser idempotente. Un informe
distinto para la misma identidad de proyecto/solicitud/baseline no debe
sobrescribir la evidencia previa; el ArtifactStore debe rechazar el conflicto.

**Límite de gobierno:** la publicación en ArtifactStore no equivale a aprobación
SCC ni a aceptación QCID. El resultado devuelto contiene `readback_verified`,
pero `evidence_status` sigue siendo `REFERENCED_NOT_VERIFIED`: las referencias
de evidencia del análisis no se convierten en evidencia verificada por el mero
hecho de guardar el informe. La futura integración QCID deberá registrar la
referencia y digest del artefacto en el `QualityDirectorStore` canónico y
conservar la revisión humana como decisión separada.

Pruebas añadidas en `packages/opc_agents/tests/test_impact_artifacts.py`:
- publicación y readback exacto;
- reintento idéntico;
- conflicto al intentar reemplazar contenido bajo la misma identidad.

Estado: código y pruebas publicados; ejecución local/CI pendiente. No declarar
P3 completo hasta que las pruebas específicas pasen y el registro QCID quede
integrado con el flujo real de revisión.


### Registro de publicación en QCID

Se añadió `record_impact_assessment_qcid`, que registra la publicación
verificada en el `QualityDirectorStore` ya existente de SCC. Solo acepta un
resultado de publicación con `readback_verified=true` y comprueba que los
digests del informe y del baseline coincidan con el informe P3 entregado.

Este registro es evidencia append-only de que el informe se publicó y se leyó
de vuelta. **No es** una verificación independiente de las evidencias de origen,
ni una aprobación del análisis, ni una aceptación de la fase. No se ha añadido
un nuevo store ni una tabla específica para P3.

Se añadió una prueba que crea el proyecto en SQLite SCC, publica el informe en
ArtifactStore y registra el resultado en QCID. La ejecución de esta prueba
también permanece pendiente de CI/local.


## Consolidated P3 increment — independent QCID review and acceptance

The approved-baseline integration is implemented through
`impact_input_from_approved_route_b` and
`impact_input_from_approved_route_c`. Both resolve the exact approved SCC
baseline and its explicit impact inventory; caller-supplied asset inventories
are not accepted by these governed entry points. When a Snapshot is supplied,
its project, request, baseline ID, revision and digest must match the approved
baseline.

Publication remains in CAYU's existing ArtifactStore and is read back against
the exact content and report digests. The publication receipt is registered in
SCC's existing append-only `QualityDirectorStore`.

The P3 QCID path now also exposes:
- `verify_impact_assessment_independently`: records PASS/FAIL against the exact
  QCID assessment digest and requires a verifier distinct from the assessor.
- `require_impact_assessment_independent_pass`: read-only acceptance guard
  binding project, artifact reference, report digest and verifier to the exact
  persisted independent PASS.

A publication receipt or QCID assessment alone is not acceptance. P3 may be
treated as independently accepted only when the exact independent QCID PASS
is present. Evidence references inside the analytical report remain
`REFERENCED_NOT_VERIFIED`; the QCID verification concerns the exact published
report, not the truth of every referenced source item.

Focused tests cover the no-verification rejection, independent PASS acceptance,
digest binding and rejection of self-review. CI on the exact resulting HEAD is
the remaining verification step for this increment.
