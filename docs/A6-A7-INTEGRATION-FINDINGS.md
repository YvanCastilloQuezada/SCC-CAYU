# Hallazgos de integracion A6/A7 - 2026-12-30

Consolida lo verificado con greps reales en la rama canonica
feature/opc-agent-catalog-v1 (HEAD b2bd20aa, PR #75 fusionada)
para no volver a investigar lo mismo.

## 1. Componentes VERIFICADOS en produccion (grep real)

| Componente | Archivo | Linea |
|---|---|---|
| AgentDirector | packages/opc_agents/src/opc_agents/agent_director/__init__.py | 171 |
| SQLiteProjectIntakeStore | packages/opc_agents/src/opc_agents/project_intake_store.py | 37 |
| LifecycleContextAssembler | packages/scc_governance/src/scc_core/lifecycle_context.py | 77 |
| assemble_specification_context | mismo archivo | 413 |
| DesignStandardStore.record_artifact | packages/scc_governance/src/scc_core/design_standard.py | 407 |
| compile_specification_prompt_plan | packages/opc_agents/src/opc_agents/specification_prompt_plan.py | 78 |
| execute_specification_plan | cayu-app/operations/specification_coordinator.py | 264 |
| execute_specification_engineering | cayu-app/operations/specification_service.py | 28 |
| compile_and_execute_specification_engineering_from_scc | mismo archivo | 354 |
| publish_a7_specification_artifacts_from_scc | mismo archivo | 445 |
| SCCDispatchClient | packages/opc_agents/src/opc_agents/scc_dispatch.py | 22 |
| worker specification_verification | cayu-app/pyproject.toml | 27 |

## 2. Lo que NO existe (grep real, sin maquillaje)

| Elemento | Verificacion | Nota |
|---|---|---|
| build_trusted_a6_a7_producer_context | grep vacio en todo el repo | No existe con ese nombre. Su funcion la cumple compile_and_execute_specification_engineering_from_scc (linea 354), que lee contexto A6 desde SCC via get_specification_context y rechaza target_phase_id != A6 |
| Endpoint SCC que dispare CAYU | grep vacio en scc_core | No existe y NO debe existir: la arquitectura es pull (PDF 77) |
| create_deployment_app() compone A6/A7 | confirmado | server.py compone preparacion, Route C y transversales, no el productor |

## 3. Resuelto en PR #75 (b2bd20aa)

- POST /internal/scc/specification-engineering en cayu-app/integrations/http/specification_engineering.py
- Reutiliza compile_and_execute_specification_engineering_from_scc sin nuevo motor
- Auth espejo del endpoint de oportunidad: CAYU_SCC_DISPATCH_TOKEN + hmac.compare_digest + fail-closed 503
- 7 boundary tests (503/401/422 x4/happy) + regresion specification_service 11/11
- Governance intacta: approval_granted=false, snapshot_created=false, execution_authorized=false, scc_review_status=PENDING_SCC_REVIEW

## 4. CI PR #75: 7 successful + 1 cancelled

El run cancelado es la duplicacion push+pull_request que concurrency.cancel-in-progress ya cancela. Esto CONFIRMA que la consolidacion del disparador (pendiente del PDF 75) funciona en la practica. Cerrar ese pendiente documental.

## 5. Arquitectura correcta (PDF 77, paginas 17-18)

SCC gobierna, CAYU ejecuta. El productor A6/A7 vive en CAYU:
1. Caller (SCC o script) invoca POST /internal/scc/specification-engineering en CAYU
2. CAYU lee contexto A6 desde SCC (GET /v1/specification/context, ya implementado)
3. CAYU compila plan con AgentDirector y ejecuta especialistas
4. CAYU publica REQUIREMENTS_SPECIFICATION DRAFT en SCC (DesignStandardStore)
5. SCC revisa, aprueba, Snapshot, autoriza (separado, no automatico)

## 6. Orden pendiente segun expediente 77

1. Caller real del ciclo de vida (quien invoca el endpoint y cuando)
2. Vincular evidencias A6/A7 (binding blueprint/review)
3. A7: publicacion tipada existe (publish_a7...) pero la generacion por agentes sigue pendiente
4. Trazabilidad requisito-prueba-evidencia con ejecucion real
5. E2E empresarial completa
6. Recovery tras interrupcion activa (PDF 75: escenario distinto al replay post-ejecucion)

## 7. Reglas no vulnerables

- No crear segundo motor ni segundo ledger
- No reutilizar POST /v1/design/verifications para receipts de verificacion (es el contrato de dispatch A11)
- No aprobar, no Snapshot, no autorizar desde el productor
- No fusionar PR #1 ni habilitar produccion

## 8. Hallazgo: incompatibilidad TraceabilityBuilder ↔ SpecificationContribution (2026-12-30)

**Intento**: integrar `BundleTraceability` en el receipt de `execute_specification_plan`
(coordinator) para producir trazabilidad automática requisito → evidencia.

**Resultado**: revertido tras 2 fallos en CI.

**Causa raíz**: `TraceabilityBuilder.from_bundle` asume que `bundle.contributions`
es una lista de **dicts** (usa `contribution.get("section", "unknown")` en línea 107
de `packages/opc_agents/src/opc_agents/traceability.py`). Pero en el flujo real,
`SpecificationBundle.contributions` contiene objetos **`SpecificationContribution`**
(dataclass con atributos, no `.get()`).

**Evidencia**:
- `AttributeError: 'SpecificationContribution' object has no attribute 'get'`
- Reproducido en `test_specification_worker_executes_task_in_independent_process_and_reopens_sqlite`
  y `test_project_director_specification_is_published_and_read_back_from_real_scc_process`

**Fallo pre-existente no relacionado**:
- `test_specification_contribution_executes_through_cayu_worker_and_validates`
  falla con `assert 0 == 1` en `provider.requests` también en HEAD sin cambios.
  No es causado por la integración de TraceabilityBuilder.

### Resolución aplicada (PR #78):
- Adapted `TraceabilityBuilder.from_bundle` with `_normalize_contribution` and `_normalize_requirement` helpers.
- Now accepts both dict (legacy/test) and `SpecificationContribution` dataclass objects (production flow).
- Maps `scope` -> `section` and `requirement_id` -> `id` transparently.
- 3 new tests added, 10 existing tests still pass.
- Adaptar `TraceabilityBuilder.from_bundle` para aceptar tanto dicts como
  `SpecificationContribution` objects (vía `asdict()` o acceso por atributos).
- Alternativa: construir el bundle desde dicts en el coordinator antes de pasar
  a `TraceabilityBuilder`, pero esto duplica la conversión.

**Lección**: los tests unitarios de `traceability.py` usan dicts (vía
`SpecificationBundle.assemble()` que acepta dicts), pero el flujo de producción
usa `SpecificationContribution` objects. La brecha no se detectó hasta CI.


## 9. Expediente de once tipos — incremento de contrato 2026-12-31

Se añadió el publicador completo de los once tipos, con validación de campos tipados y evidencia previa a la primera escritura, digest de bundle, publicación por identidad workload, readback y digest individual. El manifiesto final correlaciona los once artefactos. El endpoint de SCC amplía su allowlist autenticada a los once tipos, conservando design:submit y DRAFT. No se infiere generación automática de contenidos ni revisión independiente: ambos siguen siendo gates separados, al igual que aprobación, Snapshot y autorización.


## 10. A7 eleven-type assembly boundary — implementation increment

The phase-scoped A7 publisher for UX/UI, architecture and ADR remains a compatibility path, not the complete eleven-type design package. The new `assemble_a7_design_package_proposals` seam derives REQUIREMENTS_SPECIFICATION from the canonical persisted OPC requirements artifact, then requires actual producer payloads for the other nine specialist-owned artifact types. It rejects missing/unsupported types, wrong identity/scope and digest drift before publication. DESIGN_REVIEW_RECORD is generated only as a pending review record bound to the verified SCC context and source requirements digest; it never claims an independent review has occurred. Approval, Snapshot and execution authorization remain false.

This is the fail-closed assembly contract, not a claim of automatic specialist generation. A caller must invoke the existing OPC specialists and provide their actual validated outputs. The next integration step is connecting that call sequence to the A7 lifecycle caller and proving the complete eleven-artifact publication/readback in an independent-process E2E.


## 11. OPC → CAYU typed specialist payload contract

The common SpecificationContribution interchange contract now has an additive, optional artifact_type + artifact_payload pair. The native CAYU worker validates and persists that pair without changing legacy contribution digests when the fields are absent. The coordinator reconstructs the same typed pair from durable task results. The OPC prompt contract explicitly requires the exact specialist artifact payload when the assigned section declares a design-package deliverable.

extract_a7_specialist_artifacts_from_requirements_artifact is the strict extraction boundary: it accepts only explicit specialist-produced payloads carried by the persisted requirements artifact, requires exactly the nine specialist-owned A7 types, rejects duplicates, omissions and empty required fields, and does not infer design content from generic requirement statements.

This connects the typed payload through OPC → native CAYU worker → coordinator → persisted requirements artifact → A7 extractor. It does not yet activate A7 lifecycle orchestration or publish the final package automatically; that caller still needs to compile the nine typed assignments from the verified SCC A7 context and invoke extraction, assembly and the eleven-type publisher. No approval, Snapshot or execution authorization is granted.


## 12. A7 orchestration and eleven-artifact package integration

A7 now builds nine specialist assignments from registered OPC catalog roles: Product Manager, UX/UI Designer, Solution Architect (architecture, ADR and integration contracts), Security Reviewer, QA Engineer, SRE and DevOps Engineer. The SCC entrypoint resolves the canonical A7 context and runs the exact assignment set through Agent Director and native CAYU contribution workers.

The specialist workflow schema accepts optional typed artifact_type and artifact_payload fields. The coordinator requires exactly the nine A7 specialist types, preserves their payloads in the persisted REQUIREMENTS_SPECIFICATION, and rejects missing or duplicate outputs. The strict extractor and assembler then create the eleven-type proposal set and call the existing SCC publisher, which verifies persisted readbacks and a final manifest.

The package remains DRAFT_COMPLETE_PENDING_INDEPENDENT_REVIEW. This is not an independent design review, SCC approval, Snapshot or execution authorization. A full independent-process runtime E2E is still required before claiming operational completion.

## 12. A7 orchestration and eleven-artifact package integration

A7 now builds nine specialist assignments from registered OPC catalog roles: Product Manager, UX/UI Designer, Solution Architect (architecture, ADR and integration contracts), Security Reviewer, QA Engineer, SRE and DevOps Engineer. The SCC entrypoint resolves the canonical A7 context and runs the exact assignment set through Agent Director and native CAYU contribution workers.

The specialist workflow schema accepts optional typed artifact_type and artifact_payload fields. The coordinator requires exactly the nine A7 specialist types, preserves their payloads in the persisted REQUIREMENTS_SPECIFICATION, and rejects missing or duplicate outputs. The strict extractor and assembler then create the eleven-type proposal set and call the existing SCC publisher, which verifies persisted readbacks and a final manifest.

The package remains DRAFT_COMPLETE_PENDING_INDEPENDENT_REVIEW. This is not an independent design review, SCC approval, Snapshot or execution authorization. A full independent-process runtime E2E is still required before claiming operational completion.