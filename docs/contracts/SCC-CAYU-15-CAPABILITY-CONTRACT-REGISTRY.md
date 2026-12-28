# SCC–CAYU: registro de contratos de las 15 capacidades

**Contrato:** `scc.cayu.capability-registry`  
**Versión:** 1.0.0  
**Estado:** baseline contractual consolidada; la aceptación de cada enlace depende de pruebas de implementación. La CI #2674 validó el contrato tipado C07 y su integración con el motor de recomendaciones.  
**Fecha:** 2026-12-27  
**Ámbito:** las 15 capacidades de la matriz maestra SCC–CAYU.  
**Autoridad:** SCC gobierna; CAYU 0.28.0 ejecuta. SQLite es el único almacén persistente de esta integración.

## 1. Propósito y regla de precedencia

Este registro elimina la ambigüedad entre “existe un módulo”, “existe un contrato” y “el flujo está integrado”. Fija el contrato de cada capacidad sin crear un segundo motor, almacén, selector, sistema de autorización o runtime.

Precedencia:
1. Los contratos de dominio y las interfaces públicas implementadas en código son autoridad para sus campos y operaciones.
2. Este registro define la interoperabilidad mínima entre capacidades y señala los enlaces que aún deben probarse.
3. Los documentos históricos o conceptuales no pueden redefinir una interfaz ya implementada.
4. Una referencia documental no demuestra que el comportamiento esté ejecutado.

No se reemplazan los contratos específicos ya existentes: Snapshot v1, Execution Governance, opportunity dossier, contratos Project Director, Model Registry, CAYU TaskCreationOperation, ArtifactStore ni los contratos nativos de CAYU 0.28.0.

## 2. Convenciones comunes obligatorias

### 2.1 Identidad y correlación

Toda operación que cruce capacidades debe preservar, cuando aplique:

- `contract`, `contract_version`, `project_id`, `request_id`, `operation_id`;
- `initiating_principal_id` y `executor_identity` como identidades distintas;
- `snapshot_id`, `snapshot_digest`, `authorization_id`, `dispatch_intent_ref`;
- `parent_operation_id`, `runtime_task_id`, `artifact_id`;
- `created_at`, `observed_at`, `source`, `schema_version`;
- `payload_digest` y digest de evidencia cuando el objeto sea inmutable.

Los campos no aplicables pueden omitirse; no pueden sustituirse por valores inventados. Identificadores de negocio no son credenciales.

### 2.2 Integridad y evolución

- JSON canónico UTF-8, claves ordenadas, sin NaN/Infinity para payloads con digest.
- SHA-256 sobre la representación canónica; el digest no es firma ni prueba de identidad.
- Contratos versionados de forma independiente de SCC y CAYU.
- Consumidores rechazan versiones mayores desconocidas y campos obligatorios ausentes.
- Cambios aditivos compatibles incrementan versión menor; cambios incompatibles, versión mayor.
- Estados desconocidos se conservan como desconocidos; nunca se convierten en éxito.
- SQLite transaccional, migraciones versionadas y recuperación determinista. No se introduce PostgreSQL.

### 2.3 Fallos y repetición

- Reintentos de mutaciones conservan `operation_id`, intent, task ID y payload exactos.
- Un cambio material de alcance, Snapshot, presupuesto, herramientas, modelo o efectos requiere una nueva decisión SCC.
- Timeout o ACK perdido produce estado UNKNOWN/RECONCILIATION_REQUIRED, nunca éxito supuesto.
- No se crean autorizaciones paralelas para reparar un dispatch.
- La ejecución y la aceptación empresarial son decisiones separadas.

## 3. Contratos por capacidad

### C01 — Memory Manager y memoria de proyecto

**Propietario:** SCC Project Memory.  
**Implementación de referencia:** `scc_core.project_memory.ProjectMemoryStore`, `project_memory_sources`, ingestion y módulos de contradicción.

**Operaciones:** ingest, append, get, search, mark/supersede, resolve contradiction.  
**Entrada mínima:** project_id, source_ref, source_type, content, provenance, observed_at, actor, classification.  
**Salida:** memory_id, project_id, content_digest, source/provenance, status, created_at, supersedes/contradiction references.  
**Invariantes:** memoria siempre scoped al proyecto; historial append-only; no sobrescritura silenciosa; digest reproducible; procedencia preservada; contradicciones explícitas; los elementos superseded no se presentan como actuales.  
**Eventos:** MemoryCandidateCreated, MemoryAccepted, MemorySuperseded, ContradictionDetected, ContradictionResolved.  
**Rechazos:** proyecto ausente, fuente no trazable, digest inválido, identidad no autorizada, colisión de ID con contenido distinto.  
**Evidencia:** tests de stores/ingestion/contradictions + lectura posterior desde SQLite.  
**Brecha contractual detectada:** no se encontró un único contrato de interoperabilidad de memoria que describa el intercambio completo con Copilot, Project Director y Snapshot. Este C01 lo normaliza; no reemplaza las estructuras internas existentes.

### C02 — Copilot SCC

**Propietario:** SCC Copilot / coordinación.  
**Implementación de referencia:** `scc_core.copilot`, `copilot_http`, `copilot_memory`.

**Operaciones:** open/resume conversation, resolve project context, retrieve memory, classify request, prepare recommendation/command, request approval, report outcome.  
**Entrada:** project_id, conversation_id, principal, user_message, context_refs, request_id.  
**Salida:** response, intent classification, referenced evidence, proposed next action, required approval, correlation IDs.  
**Invariantes:** Copilot coordina; no ejecuta herramientas fuera de CAYU; no concede permisos; no convierte texto conversacional en autorización; contexto y memoria aislados por proyecto; respuestas distinguen hechos, inferencias y desconocidos.  
**Eventos:** CopilotTurnStarted, ContextResolved, EvidenceRetrieved, ActionProposed, ApprovalRequested, TurnCompleted.  
**Rechazos:** proyecto no accesible, referencias inexistentes, petición fuera de alcance o acción sin autorización.  
**Evidencia:** tests Copilot HTTP/memory + integración de sesión y proyecto.  
**Brecha:** el contrato de conversación no demuestra por sí mismo despacho autorizado ni composición con todas las capacidades.

### C03 — Project Director

**Propietario:** SCC Project Director.  
**Implementación de referencia:** `project_director.py`, `project_director_contracts.py`, `project_director_records.py`, `project_director_managers.py`, `project_director_engines.py`.

**Operaciones:** assess project, produce control snapshot, analyze schedule/resources/risks, recommend, approve/reject/supersede recommendation, record actuals.  
**Entrada:** project_id, baseline_ref, current_snapshot_ref, evidence_refs, schedule/resources/risks, request_id.  
**Salida:** ProjectControlSnapshot, Recommendation(s), scenarios, risk and variance records, confidence, assumptions, required_decision.  
**Invariantes:** recomendaciones no equivalen a aprobación; cambios de baseline son versionados; fechas con timezone; evidencia y supuestos visibles; ninguna recomendación ejecuta cambios sin autorización SCC.  
**Eventos:** ProjectAssessed, VarianceDetected, RecommendationProposed, RecommendationDecided, BaselineRevised.  
**Rechazos:** baseline incompatible, evidencia insuficiente para estado VERIFIED, dependencias inválidas, identidad sin permiso.  
**Evidencia:** tests Project Director contracts/engines/managers/records.

### C04 — Agent Selector / Agent Director

**Propietario:** SCC para asignación y límites; catálogo OPC/CAYU para capacidades ejecutables.  
**Implementación de referencia:** `packages/opc_agents`, `agent_director`, `specialist_assignments.py`.

**Operaciones:** resolve catalog, assess capability fit, propose assignment, validate assignment, bind project/request, return execution plan.  
**Entrada:** project_id, request_id, task_type, required_competencies, constraints, approved_capability_refs, model_profile_ref.  
**Salida:** assignment_id, selected_agent_ids, rationale, capability/version refs, exclusions, constraints, confidence.  
**Invariantes:** selección no autoriza; agentes no pueden autoactivarse ni ampliar tools; definiciones nuevas permanecen PROPOSED hasta decisión SCC; asignaciones son project/request scoped; ejecución únicamente por CAYU.  
**Eventos:** AssignmentProposed, AssignmentValidated, AssignmentActivated, AssignmentRejected.  
**Rechazos:** capability inexistente/inactiva, perfil incompatible, permiso ausente, asignación de otro proyecto.  
**Evidencia:** tests Agent Director, specialist assignments y CAYU registration.  
**Brecha:** el selector semántico autónomo y la disponibilidad dinámica deben demostrar integración real; el contrato no promete matching inteligente si el selector actual es determinista.

### C05 — Prompt Director

**Propietario:** SCC/OPC Agent Director; ejecución de prompt en CAYU.  
**Implementación de referencia:** `packages/opc_agents/AGENT_DIRECTOR.md`, `prompt-engineering-agent`, `cayu-app/prompts`.

**Operaciones:** compile, validate, digest, verify, bind-to-assignment.  
**Entrada:** project/request context, immutable agent identity, overlay, task, deliverables, acceptance criteria, policy/tool/model refs.  
**Salida:** manifest_id, manifest_version, content_digest, layer refs, assignment_ref, model_profile_ref, validation result.  
**Invariantes:** cinco capas ordenadas; aislamiento por project_id/request_id; policy_ref y tools_ref son referencias, no permisos; prompt no es frontera de seguridad; manifiesto inmutable y verificable.  
**Eventos:** PromptManifestCompiled, PromptManifestVerified, PromptManifestRejected.  
**Rechazos:** digest inválido, contexto cross-project, capa requerida ausente, referencia no resuelta.  
**Evidencia:** tests de manifest/agent director y comprobación del digest en el consumidor.  
**Brecha:** compilación/validación no prueba obediencia del modelo ni que CAYU haya ejecutado el manifest.

### C06 — QCID / Quality Director

**Propietario:** SCC Quality Director.  
**Implementación de referencia:** `quality_director.py`, `QualityDirectorStore`, tests QCID/Copilot integration.

**Operaciones:** assess, record finding, assign mitigation, verify mitigation independently, assess gate, propose improvement.  
**Entrada:** project_id, lifecycle_stage, gate, artifact/evidence refs, criteria_version, assessor identity.  
**Salida:** assessment_id, findings, severity, evidence status, gate decision, independent_verification, mitigation status.  
**Invariantes:** verificación independiente no la firma el ejecutor del trabajo; hallazgo crítico bloquea gate; evidencia MISSING/PARTIAL no se presenta como VERIFIED; QCID no altera artefactos fuente; aceptación humana de negocio sigue en SCC.  
**Eventos:** QualityAssessmentRecorded, FindingRaised, MitigationRecorded, MitigationVerified, GateAssessed.  
**Rechazos:** evidencia no resoluble, verificador no independiente, gate sin criterios versionados.  
**Evidencia:** tests Quality Director y QCID Copilot integration.  
**Brecha:** la cobertura transversal de todos los gates de rutas A/B/C debe probarse, no inferirse del store.

### C07 — Optimización Project Director de nueve pasos

**Propietario:** SCC Project Director.  
**Implementación de referencia:** recommendation/optimization engine y records.

**Operación:** emitir expediente de optimización con nueve pasos ordenados: (1) problema, (2) evidencia, (3) impacto, (4) alternativas, (5) comparación tiempo/costo/calidad/riesgo, (6) recomendación principal, (7) confianza y supuestos, (8) autorización requerida, (9) resultado posterior a la decisión.  
**Entrada:** project_id, problem_ref, evidence_refs, alternatives, comparison_basis, decision_scope.  
**Salida:** optimization_case_id, nueve secciones completas, recommendation_ref, confidence, assumptions, authorization_ref nullable hasta decisión, post_decision_result nullable hasta ejecución.  
**Invariantes:** no omitir pasos; toda comparación usa unidades y horizonte explícitos; recomendación no se autoaprueba; el paso 9 se completa después de medir resultado; decisiones y versiones quedan auditadas.  
**Eventos:** OptimizationCaseOpened, AlternativesCompared, RecommendationIssued, AuthorizationLinked, OutcomeMeasured.  
**Rechazos:** evidencia insuficiente, alternativas sin comparabilidad, falta de supuestos o autorización para side effect.  
**Evidencia:** test específico de completitud/orden de nueve pasos y test de resultado posterior.  
**Código contractual añadido:** `scc_core.project_optimization_contract.ProjectOptimizationContract` (v1.0.0), con validación al construir y pruebas negativas para evidencia, dimensiones comparativas, autoridad SCC y resultado posterior. El motor `ProjectRecommendationEngine` ya produce la proyección de nueve pasos y conserva el resultado posterior en registros. `test_project_recommendations.py` ahora pasa la recomendación real del motor por el contrato tipado, además de las pruebas unitarias positivas/negativas del contrato. La suite CI debe confirmar el incremento.

### C08 — Rutas A/B/C y lifecycle

**Propietario:** SCC lifecycle/governance; CAYU ejecuta las tareas aprobadas.  
**Implementación de referencia:** `lifecycle_stages.py`, `route_evaluation.py`, `planning.py`, `lifecycle_preparation`, route mapping docs.

**Operaciones:** classify route, define lifecycle plan, evaluate phase, pass/fail gate, replan, transition.  
**Entrada:** project_id, route_id (A/B/C), lifecycle_stage_id, phase_id, gate_id, evidence_refs, decision_ref.  
**Salida:** route plan, ordered phases, gate criteria, gate assessment, next permitted transition.  
**Invariantes:** A = producto nuevo; B = mejora de producto existente; C = incorporación de capacidades a plataforma existente. Mantener las nueve etapas generales separadas de las fases/gates específicos de cada ruta y de las catorce etapas/doce gates de AI Software Factory. **La implementación consultada de `LifecycleGovernanceService` define actualmente Ruta A: 10 etapas, Ruta B: 7 etapas y Ruta C: 12 etapas.** No uniformar ni afirmar 12 para A/B sin una reconciliación de contratos de dominio y catálogo; esta diferencia debe resolverse como control de consistencia de lifecycle. **Nomenclatura obligatoria:** estas rutas A/B/C son rutas de ciclo de vida de proyecto. Las rutas A/B/C/D descritas en `docs/SCC-CAYU-INTEGRATION-CONTRACT.md` son canales de capacidad/runtime (IK_llama.cpp, OpenCode, agentes/frameworks, otros proveedores); no son las mismas rutas y no deben compartir el campo `route_id`. Usar `project_route_id` para ciclo de vida y `capability_route_id` para selección de runtime. QC transversal no sustituye gates. Transición solo con evidencia/decisión requeridas.  
**Eventos:** RouteClassified, PhasePrepared, GatePassed, GateBlocked, RouteReplanned.  
**Rechazos:** route ambiguity, lifecycle ID inválido, gate sin evidencia, transición no permitida.  
**Evidencia:** tests route evaluation/lifecycle preparation y E2E de transición.  
**Evidencia de código:** `opc_agents.lifecycle_service` configura A1–A10, B1–B7 y C1–C12, con verificación de dossier, review y decisión humana persistida. La suite `test_lifecycle_service.py` cubre rechazo de dossier inválido, review no aceptada, ruta/etapa desconocida, decisión fuera de scope, actor agente y registro de 12 contratos C. **Brecha:** falta demostrar consistencia de estos conteos con la definición maestra de rutas y enforcement desde todas las APIs de transición. El contrato de lifecycle debe usar `project_route_id`; no reutilizar `route_id` de los canales de capacidad.

### C09 — Discovery y evaluación de inversión

**Propietario:** SCC Discovery/Opportunity.  
**Implementación de referencia:** opportunity workflow, opportunity_contract.py, evaluation and reconciliation modules.

**Operaciones:** intake, discovery, due diligence, technical/financial feasibility, Red Team, integrate, independent review, decision.  
**Entrada:** project/plan/request, idea/context, source evidence, assumptions, financial/technical parameters, snapshot and authorization refs.  
**Salida:** dossier versionado y digest, tres opiniones independientes, Red Team, integrator, SCC reviewer, unresolved questions, risks, recommendation.  
**Invariantes:** exactamente tres opiniones independientes; Red Team y reviewer independiente; seis contribuciones en total (3 evaluaciones, Red Team, Integrator, Reviewer); no GO si acceptance gate falla; la decisión humana SCC permanece obligatoria.  
**Eventos:** OpportunityReceived, DiscoveryCompleted, FeasibilityAssessed, RedTeamCompleted, DossierIntegrated, ReviewerApproved, SCCDecisionRecorded.  
**Rechazos:** atribución incorrecta, opinión faltante, digest incorrecto, reviewer no independiente, riesgo bloqueante.  
**Evidencia:** `scc.opportunity.evaluation.v1`, workflow tests, reconciliation tests.  
**Brecha:** el contrato de dossier cubre la evaluación de oportunidad; no equivale al contrato global de todas las fases discovery→prefactibilidad→factibilidad→decisión. Mantener ambos niveles diferenciados.

### C10 — SCC Governance

**Propietario:** SCC governance core.  
**Implementación de referencia:** identity, project access, governance decision service, execution governance, budget ledger, operation authority, audit stores.

**Operaciones:** authenticate principal, resolve project access, evaluate policy, authorize/revoke, create dispatch intent, claim/fence, reconcile, accept/reject.  
**Entrada:** principal, project/operation scope, policy version, request digest, limits, snapshot ref, idempotency key.  
**Salida:** decision/authorization, policy version, scope, limits, expiry, dispatch intent, fencing/claim state, audit evidence.  
**Invariantes:** human principal != workload executor; authorization precedes dispatch; immutable bounded scope; least privilege; SQLite transactions; append-only decision evidence; no trust in body-supplied identity; reconciliation is separate from dispatch. Workload `design:submit` may create only `REQUIREMENTS_SPECIFICATION` in DRAFT; `design:read` only reads it back. Neither scope grants review, Snapshot, execution authorization or acceptance.  
**Eventos:** AuthorizationIssued, AuthorizationRevoked, IntentPrepared, IntentClaimed, SubmissionStarted, RuntimeSubmissionRecorded, ReconciliationCompleted.  
**Rechazos:** missing/expired/revoked/mismatched auth, project/snapshot/digest mismatch, stale fence, wrong motor binding.  
**Evidencia:** tests execution governance, workload auth, motor registry, API and reconciliation.  
**Brecha:** la protección de todas las mutaciones HTTP debe validarse con workload principal autenticado; no basta bearer token compartido ni worker_id del body.

### C11 — CAYU 0.28.0 runtime

**Propietario:** CAYU.  
**Implementación de referencia:** pinned CAYU 0.28.0 SDK/API, native task store, TaskCreationOperation, worker runtime, ArtifactStore.

**Operaciones:** create/replay task operation, claim/execute, pause/resume/cancel, emit events, persist artifact/receipt, expose readback.  
**Entrada:** stable task_id, TaskCreate, TaskCreationOperation operation_id, immutable input, worker claim.  
**Salida:** task/session/event state, terminal result, artifact ref, receipt and execution diagnostics.  
**Invariantes:** CAYU owns runtime task/session/worker state; no SCC mirror task engine; exact replay uses same operation and receipt; runtime approvals remain native; SQLite stores persist across restart; worker process is independent.  
**Eventos:** TaskOperationCreated/Replayed, TaskClaimed, TaskStarted, TaskCompleted/Failed, ArtifactStored.  
**Rechazos:** unsupported task operation, operation ID reused with different payload, invalid worker claim, unsupported store semantics.  
**Evidencia:** native CAYU 0.28.0 tests, process harness and persistent restart tests.  
**Brecha:** successful container liveness is not proof of application API admission, worker execution or cross-system governance.

### C12 — Model Registry V3–V6

**Propietario:** SCC Model Registry; CAYU adapter consumes resolved profiles.  
**Implementación de referencia:** model_registry, model_registry_models, discovery, selection and store.

**Operaciones:** discover, normalize metadata, validate, register/version, reconcile, select eligible profile.  
**Entrada:** provider/model identity, version/revision, capabilities, modality, context window, resource profile, runtime/endpoint, evidence/provenance.  
**Salida:** registered model/profile, capability declarations, status, provenance, digest, compatibility result.  
**Invariantes:** discovery evidence is not authorization; unknown capabilities are not inferred; profile selection respects project scope, allowlist, health and resource limits; no aggregation of separate GPU VRAM; runtime execution stays CAYU.  
**Eventos:** ModelDiscovered, ModelValidated, ModelRegistered, ModelProfileSelected, ModelUnavailable.  
**Rechazos:** conflicting model identity, unverifiable metadata, unsupported profile, unavailable runtime, scope/limit violation.  
**Evidencia:** tests model registry/discovery/reconciliation and CAYU provider adapter.  
**Brecha:** la versión histórica V3–V6 debe quedar trazada como procedencia; no es por sí sola el número de versión del contrato público actual.

### C13 — Snapshot, autorización e identidad HMAC/workload

**Contrato normativo complementario:** `SCC-WORKLOAD-IDENTITY-CONTRACT.md` (v1.0.0). Define token HMAC, claims, variables de entorno, JTI anti-replay, rutas worker, scopes OPC `design:submit`/`design:read` para contribución DRAFT y readback del Design Package, permisos, Motor Registry y conformance tests. Reutiliza el mismo sistema de identidad workload; no crea uno adicional.

**Propietario:** SCC.  
**Implementación de referencia:** project_context_snapshot, snapshot store, execution_governance, motor_registry, workload_auth, dev_identity.

**Operaciones:** build/verify/persist immutable Snapshot, authorize exact digest, bind motor principal, issue/verify workload token, submit/read back DRAFT specification artifact with narrow workload scopes, revoke/expire.  
**Entrada:** project scope, accepted context refs, policy version, request digest, principal, motor, permissions, TTL.  
**Salida:** snapshot_id/digest, authorization_id, intent_id, verified principal/motor/permissions, token claims/jti.  
**Invariantes:** authorization binds exact Snapshot/digest and scope; HMAC token authenticated by SCC verifier; jti anti-replay durable; principal-to-motor binding server-side; human initiator distinct from executor; secrets not persisted in task payload/logs.  
**Eventos:** SnapshotPersisted, AuthorizationIssued, WorkloadTokenVerified, WorkloadTokenRejected, AuthorizationRevoked.  
**Rechazos:** digest mismatch, expiry, revoked auth, replayed jti, motor mismatch, invalid signature, insufficient permission.  
**Evidencia:** snapshot, execution governance, workload auth and motor registry tests; OPC design artifact scope tests and real SCC HTTP/SQLite Specification Engineering E2E pending CI on the current HEAD.  
**Brecha:** development identity provider is not a production identity provider; do not claim production-grade identity based on dev-only configuration.

### C14 — Native dispatch, receipt v2 and SCC reconciliation

**Contrato normativo complementario:** `SCC-CAYU-DISPATCH-LIFECYCLE-CONTRACT.md` (v1.0.0). Define ciclo de vida, correlación, replay, worker, receipt, readback, reconciliación y recuperación.

**Propietario:** CAYU for task/receipt; SCC for authorization, verification and reconciliation.  
**Implementación de referencia:** `opportunity_dispatch.py`, `opportunity_worker.py`, `opportunity_reconciliation.py`, `runtime.py`, ArtifactStore.

**Operaciones:** verify authorization, claim intent, mark submission started, record runtime task identity, create/replay exact native task, execute, emit receipt, readback, verify, reconcile.  
**Entrada:** approved intent, exact snapshot/digest, original authorization, stable operation/task identity, verified workload identity.  
**Salida:** same task ID on replay, terminal task, receipt, artifact bytes/digest, measured usage, reconciliation result.  
**Invariantes:** one original authorization; deterministic task ID; exact immutable input; worker validates SCC authorization before inference; receipt correlates intent/auth/snapshot/digest/task/executor/artifact/usage; readback authenticated; SCC independently verifies evidence; no duplicate settlement.  
**Eventos:** DispatchClaimed, SubmissionStarted, RuntimeSubmissionRecorded, WorkerAuthorized, ArtifactCommitted, ReceiptRead, EvidenceReconciled.  
**Rechazos:** intent mismatch, auth/snapshot mismatch, changed replay payload, stale fence, wrong executor, artifact digest mismatch, missing receipt, unsupported usage evidence.  
**Evidencia:** dispatch/worker/reconciliation tests plus real three-process E2E.  
**Brecha:** helper de dispatch/replay/readback no invoca todavía reconciliación SCC en la misma corrida; por tanto C14 no está aceptado E2E.

### C15 — E2E empresarial SCC → CAYU → SCC

**Contrato normativo complementario:** `SCC-CAYU-DISPATCH-LIFECYCLE-CONTRACT.md`, secciones 8–10. El arranque de tres procesos y los helpers mock no satisfacen aceptación C15.

**Propietario:** transversal; SCC acceptance authority.  
**Implementación de referencia:** `cayu-app/e2e_support/ThreeProcessHarness`, process/runtime/orchestrator, SCC API and reconciliation adapter.

**Operaciones:** provision isolated stores, authenticate human/workload identities, prepare project/Snapshot/auth/intent, dispatch, replay, execute independent worker, persist receipt/artifact, authenticated readback, reconcile, recover after interruption.  
**Entrada:** test scenario, isolated SQLite paths, approved project/request, policy, exact Snapshot and original authorization, worker binding.  
**Salida:** run_id, all correlated IDs, process exit/status evidence, SQLite readback, receipt/artifact digests, reconciliation decision, recovery outcome.  
**Invariantes:** SCC HTTP, CAYU HTTP and worker are distinct OS processes; independent SQLite stores; no fake governance decisions; test agent providers may be deterministic but are explicitly labeled test fixtures; original authorization consumed; no second authorization; same task on replay; durable evidence survives restart; final SCC reconciliation matches CAYU receipt.  
**Eventos:** E2ERunPrepared, GovernanceAuthorized, DispatchSubmitted, WorkerExecuted, ArtifactVerified, GovernanceReconciled, RecoveryVerified.  
**Rechazos:** any missing process, auth, receipt, digest, identity, evidence, mismatch, duplicate task/authorization or failed readback.  
**Aceptación:** una corrida automatizada reproducible, con logs/IDs/SQLite readback y resultado terminal de reconciliación SCC. El arranque de tres procesos o pruebas unitarias mock no es aceptación E2E.

## 4. Matriz de existencia contractual

| # | Capacidad | Contrato preexistente localizado | Resultado de esta verificación |
|---:|---|---|---|
| 1 | Memory Manager | APIs/store y contratos de procedencia parciales | C01 consolida intercambio y eventos |
| 2 | Copilot | módulos/API, contrato transversal parcial | C02 formaliza interacción y límites |
| 3 | Project Director | dataclasses/records de dominio | C03 enlaza operaciones y decisiones |
| 4 | Agent Selector/Director | Agent Director + assignment contracts | C04 explicita frontera selección/ejecución |
| 5 | Prompt Director | prompt manifest/schema + Agent Director | C05 formaliza binding y digest |
| 6 | QCID | QualityAssessment/Finding/GateAssessment | C06 consolida independencia y gates |
| 7 | Optimización 9 pasos | estructuras de recomendación, sin shape único demostrado | C07 define expediente completo |
| 8 | Rutas A/B/C | lifecycle IDs, route evaluation y mapping | C08 separa lifecycle/phases/gates |
| 9 | Discovery/inversión | opportunity dossier v1 y workflow | C09 separa dossier y ciclo discovery |
| 10 | SCC Governance | execution authorization/intent/workload APIs | C10 fija autoridad y controles |
| 11 | CAYU 0.28.0 | native task operation/receipt contracts | C11 mapea runtime y persistencia |
| 12 | Model Registry V3–V6 | model/capability dataclasses y store | C12 normaliza ciclo discovery→selection |
| 13 | Snapshot/auth/HMAC | Snapshot v1 + Execution Governance + workload token | C13 consolida binding exacto |
| 14 | Dispatch/receipt v2 | dispatch adapter, worker, evidence verifier | C14 fija correlación y reconciliación |
| 15 | E2E SCC→CAYU→SCC | harness de procesos y helpers parciales | C15 define aceptación verificable |

## 5. Resultado de auditoría

- **Contratos específicos sólidos ya existentes:** Snapshot v1, Execution Governance/DispatchIntent, Opportunity Dossier v1, Agent Director manifest, Project Director domain records, Model Registry records, CAYU TaskCreationOperation/receipt.
- **Contratos existentes pero con composición incompleta:** Memory↔Copilot↔Project context, Agent Selector↔Prompt Director↔CAYU, QCID↔route gates, workload identity↔mutating dispatch routes, receipt↔SCC reconciliation.
- **Contratos formalizados aquí por ausencia de una especificación única suficiente:** C01–C09 como contratos transversales de interoperabilidad, especialmente C07; C10–C15 consolidan invariantes entre contratos ya existentes.
- **No se afirma:** que los 15 contratos estén implementados íntegramente, que cada gate esté enforced, que la identidad sea apta para producción o que el E2E empresarial haya pasado.

## 6. Plan de verificación y cierre

Orden:
1. Añadir validadores de contrato/fixtures de conformidad donde falten, sin duplicar dominio stores.
2. Conectar C01/C02/C03/C04/C05 por referencias de proyecto/request y digest; no duplicar memoria.
3. Probar C06/C08: cada gate bloquea transición sin evidencia y decisión exigidas.
4. Probar C07 como expediente de nueve pasos completo.
5. Cerrar C10/C13 para todas las rutas mutantes con identidad workload autenticada y motor binding.
6. Cerrar C14/C15 con reconciliación SCC real, crash/restart y replay.

**No fusionar ni habilitar producción por el hecho de añadir este registro.** La aceptación se basa en pruebas y evidencia de runtime, no en documentación.


## 7. Contratos normativos complementarios — 2026-12-27

Se añadieron dos contratos específicos para resolver la granularidad que C13 y
C14 no expresaban con suficiente precisión:

- `docs/contracts/SCC-WORKLOAD-IDENTITY-CONTRACT.md`: wire format HMAC,
  configuración cliente/servidor, binding motor/principal, permisos, rutas
  mutantes, rechazo/replay y pruebas de conformidad.
- `docs/contracts/SCC-CAYU-DISPATCH-LIFECYCLE-CONTRACT.md`: secuencia
  autorizada SCC→CAYU→SCC, correlation envelope, idempotencia, receipt v2,
  readback, reconciliación, persistencia SQLite y matriz de recuperación.

Son contratos complementarios de C13/C14/C15, no nuevas capacidades, servicios,
bases de datos ni motores. No se incorpora C16: el registro C01–C15 sigue
siendo la matriz maestra.

La formalización contractual no convierte la integración E2E en aceptada. C15
permanece abierta hasta que una prueba real use SCC HTTP, CAYU HTTP y worker
independientes, ejecute reconciliación SCC y demuestre recuperación/replay
sobre los mismos almacenes SQLite.


## 8. Correspondencia con el ciclo empresarial de 12 etapas — 2026-12-27

La secuencia empresarial de 12 etapas se formaliza en
`docs/contracts/SCC-12-STAGE-LIFECYCLE-MAPPING.md`. Este documento define
la correspondencia entre las 12 etapas, los nueve identificadores generales
de `lifecycle_stages.py` y las fases específicas A/B/C de
`project_intake.py`.

No se añade C16 ni un segundo motor de ciclo de vida. El mapeo preserva los
IDs existentes de QCID y separa las etapas empresariales de las fases de ruta.
La existencia de esta correspondencia no demuestra que un ledger de fases
esté implementado ni que las transiciones estén enforced en runtime. C15
continúa abierta hasta la corrida E2E real definida en su contrato.
