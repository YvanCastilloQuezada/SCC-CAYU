# SCC-CAYU — Contratos de eventos y agentes transversales

**Versión:** 1.0.0  
**Fecha:** 2026-12-28  
**Estado:** Contrato técnico versionado; implementación parcial, sin dispatch productivo.  
**Autoridad:** SCC.  
**Motor operativo:** CAYU 0.28.0.

## 1. Propósito y alcance

Este documento fija los contratos de entrada, salida, destinatarios, idempotencia y autoridad para los seis roles transversales: Copilot, Project Director, Memory Manager, Agent Selector, Prompt Director y QCID.

No crea seis motores ni seis colas. Los seis roles se ejecutan mediante el coordinador transversal y el event store SQLite existente. Cada entrega es una invocación acotada de un adaptador propietario. La existencia del contrato no demuestra que el handler esté compuesto ni que el evento se esté produciendo en el runtime.

## 2. Separación de dimensiones de ciclo de vida

Un evento debe conservar separadas estas dimensiones:

- `route_id`: ruta empresarial A, B o C.
- `route_phase_id`: fase específica de la ruta.
- `enterprise_stage`: etapa empresarial 1..12.
- `lifecycle_stage_id`: uno de los nueve identificadores generales.
- `event_type`: tipo de evento de integración, no una fase.

La correspondencia semántica obligatoria está en [SCC-12-STAGE-LIFECYCLE-MAPPING.md](SCC-12-STAGE-LIFECYCLE-MAPPING.md). Los contratos específicos de ruta se mantienen en `packages/opc_agents/src/opc_agents/project_intake.py`, `route_b.py` y `route_c.py`; su correspondencia se explica en [ROUTE-A-PHASE-CONTRACT-MAPPING.md](../ROUTE-A-PHASE-CONTRACT-MAPPING.md). No se deduce equivalencia por ordinal.

## 3. Sobre común del evento

Contrato de código: `TransversalLifecycleEvent`.

| Campo | Tipo | Regla |
|---|---|---|
| event_id | string | Identidad estable del evento. |
| project_id, request_id | string | Alcance empresarial obligatorio. |
| route_id | A/B/C | Ruta seleccionada; no es capability route. |
| route_phase_id | string | Fase route-specific existente. |
| enterprise_stage | integer | 1..12, independiente de lifecycle_stage_id. |
| lifecycle_stage_id | string | Debe pertenecer al catálogo de nueve lifecycle IDs. |
| event_type | string | Debe tener regla de destinatarios. |
| correlation_id | string | Correlación de la operación origen. |
| idempotency_key | string | Única; misma clave con contenido distinto produce conflicto. |
| actor_id | string | Principal que originó la operación. |
| context_digest_sha256 | SHA-256 | Digest del contexto ensamblado. |
| snapshot_digest_sha256 | SHA-256 opcional | Solo si el evento pertenece a un Snapshot existente. |
| authorization_id | string opcional | Solo si existe autorización real; nunca se inventa en preparación. |
| artifact_refs/evidence_refs | lista de referencias | Referencias, no copias de artefactos. |
| payload | objeto JSON finito | Datos de entrada específicos del tipo de evento. |
| recipient_roles | lista de roles | Roles explícitos, únicos y pertenecientes a AGENT_ROLES. |
| created_at | ISO-8601 | Metadato temporal, excluido del digest semántico. |

El digest semántico incluye destinatarios y payload. Por tanto, reutilizar una idempotency_key cambiando el contenido o los destinatarios se rechaza. Los eventos históricos sin recipient_roles mantienen sus filas históricas; la compatibilidad no reescribe entregas ya persistidas.

## 4. Matriz de eventos y destinatarios

| event_type | Destinatario | Propósito | Estado de productor |
|---|---|---|---|
| LIFECYCLE_PREPARATION_READY | PROJECT_DIRECTOR, MEMORY_MANAGER, QCID | Analizar estado de proyecto, memoria pertinente y gate de preparación después de persistir evidencia OPC. | Implementado en API de preparación. |
| COPILOT_QUERY_REQUESTED | COPILOT | Responder a una consulta explícita del usuario dentro del proyecto. | Contrato definido; productor dedicado pendiente. |
| OPC_AGENT_SELECTION_REQUESTED | AGENT_SELECTOR | Recomendar agentes para una tarea con contexto OPC autoritativo. | Contrato definido; productor dedicado pendiente. |
| OPC_PROMPT_COMPILATION_REQUESTED | PROMPT_DIRECTOR | Compilar un plan de prompts/secciones con referencias de modelo, política y herramientas. | Contrato definido; productor dedicado pendiente. |

El evento histórico genérico `PHASE_UPDATED` conserva fan-out de seis roles exclusivamente para compatibilidad de pruebas/datos existentes. No debe usarse como productor nuevo. Todo nuevo event_type debe registrarse en EVENT_RECIPIENT_ROLES y documentarse aquí.

## 5. Contratos por agente

### 5.1 Project Director

**ID de salida:** `scc.transversal.project_director.read.v1`  
**Entrada:** sobre común; usa `project_id`, `route_id` y `enterprise_stage`.  
**Operación propietaria:** `ProjectDirectorStore.list_objectives(project_id, limit=100, offset=0)`.  
**Salida:** `project_id`, `route_id`, `enterprise_stage`, `objectives[]`, `count`, `mode=READ_ONLY`.  
**Límite:** lectura de objetivos existentes. No crea, actualiza ni prioriza objetivos automáticamente.

### 5.2 Memory Manager

**ID de salida:** `scc.transversal.memory_manager.read.v1`  
**Entrada:** sobre común; `payload.memory_query` opcional, texto de hasta 500 caracteres. Si se omite, se delega al store la consulta sin filtro textual.  
**Operación propietaria:** `ProjectMemoryStore.search_memory(project_id, query, limit=20, offset=0)`.  
**Salida:** `project_id`, `query`, `items[]`, `count`, `mode=READ_ONLY`.  
**Límite:** no crea ni modifica memorias, ni eleva una memoria a fuente autoritativa por sí sola.

### 5.3 QCID

**ID de salida:** `scc.transversal.qcid.gate_read.v1`  
**Entrada:** sobre común; el gate se deriva de `lifecycle_stage_id`.  
**Operación propietaria:** `QualityDirectorStore.assess_gate(project_id, gate)`.  
**Salida:** `project_id`, `lifecycle_stage_id`, `assessment`, `mode=READ_ONLY`, `authority=RECOMMENDATION_ONLY_SCC_RETAINS_ACCEPTANCE`.  
**Límite:** QCID recomienda y evalúa evidencia; SCC conserva la decisión y aceptación. QCID no acepta su propio trabajo ni autoriza ejecución.

### 5.4 Copilot

**ID de salida:** `scc.transversal.copilot.read_only_response.v1`  
**Entrada requerida:** `payload.copilot_message`, texto no vacío de hasta 12.000 caracteres.  
**Entrada opcional:** `payload.copilot_history`, lista de hasta 20 objetos con exactamente `role` (user/assistant) y `content` (texto no vacío).  
**Operación propietaria:** `SCCCopilot.respond(message, history=tuple(...), project_id=event.project_id)`.  
**Salida:** `project_id`, `request_id`, `content`, `tool_results`, `turns`, `mode=READ_ONLY_NO_SESSION_MUTATION`, `authority=SCC_RETAINS_GOVERNANCE_AND_EXECUTION_CONTROL`.  
**Límite:** no muta sesiones persistentes, no autoriza ni despacha. El evento requiere una consulta explícita; nunca se dispara por una preparación de fondo.

### 5.5 Agent Selector

**ID de salida:** `scc.transversal.agent_selector.opc_recommendation.v1`  
**Entrada requerida:** `payload.project_context` objeto OPC y `payload.task_description` texto no vacío.  
**Entrada opcional:** `payload.requested_agents`, lista de IDs no vacíos.  
**Alcance:** `project_context.project_id` y `project_context.request_id` deben coincidir exactamente con el sobre. El objeto debe satisfacer el constructor canónico OPC `ProjectContext`.  
**Operación propietaria:** `AgentDirector.recommend_agents(context, task_description, requested_agents=...)`.  
**Salida:** `project_id`, `request_id`, `route_id`, `decision`, `mode=RECOMMENDATION_ONLY`, `authority=NO_ASSIGNMENT_NO_AUTHORIZATION_SCC_RETAINS_CONTROL`.  
**Límite:** recomienda; no asigna workers, no concede permisos y no autoriza.

### 5.6 Prompt Director

**ID de salida:** `scc.transversal.prompt_director.opc_plan.v1`  
**Entrada requerida:** `payload.project_context` con el mismo control de alcance OPC; `payload.sections` lista no vacía de objetos aceptados por el tipo de sección OPC; referencias no vacías `model_profile_ref`, `policy_ref`, `tools_ref`.  
**Operación propietaria:** compilador OPC inyectado por composición, con `AgentDirector` canónico.  
**Salida:** `project_id`, `request_id`, `route_id`, `plan`, `mode=PROMPT_PLAN_ONLY`, `authority=NO_TASK_DISPATCH_NO_AUTHORIZATION_SCC_RETAINS_CONTROL`.  
**Límite:** compila un plan; no crea tareas, no despacha, no autoriza ni amplía el alcance.

## 6. Contrato específico de preparación

El productor `LIFECYCLE_PREPARATION_READY` solo puede ejecutarse después de:

1. Autenticar el principal y comprobar `lifecycle:prepare`.
2. Resolver route metadata desde intake SCC persistido y verificar su digest.
3. Ensamblar contexto autoritativo y ejecutar el adaptador OPC.
4. Persistir evidencia de preparación y verificar read-back exacto.
5. Encolar el evento con idempotency_key derivada de preparation_id.

Destinatarios exactos: Project Director, Memory Manager y QCID. Agent Selector y Prompt Director ya participan en la preparación OPC; su resultado debe estar contenido en evidencia OPC, no duplicarse como nuevas ejecuciones sin una solicitud separada. Copilot no participa en procesamiento de fondo. El evento no lleva Snapshot digest ni authorization_id y no equivale a aprobación, autorización ni dispatch.

Payload de preparación actual:
- preparation_id: string.
- evidence_digest: SHA-256.
- readiness: PREPARED_PENDING_SCC_APPROVAL.
- requires_scc_approval: true.

## 7. Contratos de ruta A, B y C

Los contratos de ruta existentes no se reemplazan por el contrato transversal:

- **Ruta A:** contrato de intake y etapas de producto nuevo en `packages/opc_agents/src/opc_agents/project_intake.py`; mantener sus 12 fases específicas.
- **Ruta B:** `packages/opc_agents/src/opc_agents/route_b.py`, contrato `scc.route_b.stage.v1` y revisión `scc.route_b.review.v1`; siete etapas para intervención de producto existente.
- **Ruta C:** `packages/opc_agents/src/opc_agents/route_c.py`, contrato `scc.route_c.integrated_stage.v1` y revisión `scc.route_c.integrated_review.v1`; doce etapas integradas y workstreams NEW/EXISTING/SHARED.

Cada ruta mantiene su propio esquema, entregables, evidencias, revisión y digest. No convertir la cardinalidad de una ruta en otra ni reutilizar el número de fase como enterprise_stage. La equivalencia con las nueve lifecycle stages y doce enterprise stages se rige por el mapping documentado.

## 8. Estados de implementación y brechas

| Capacidad | Contrato | Handler | Productor | Composición runtime |
|---|---|---|---|---|
| Project Director | Definido | Implementado, lectura | Preparación | Pendiente |
| Memory Manager | Definido | Implementado, lectura | Preparación | Pendiente |
| QCID | Definido | Implementado, recomendación | Preparación | Pendiente |
| Copilot | Definido | Adaptador implementado | Productor de consulta pendiente | Pendiente |
| Agent Selector | Definido | Adaptador OPC implementado | Productor dedicado pendiente | Pendiente |
| Prompt Director | Definido | Adaptador OPC implementado | Productor dedicado pendiente | Pendiente |

El worker transversal existe como primitiva supervisable. No se declara un worker residente ni una composición productiva. No ejecutar handlers hasta que el composition root inyecte dependencias reales y se pruebe el ciclo multiproceso.

## 9. Pruebas contractuales obligatorias

- Validación del sobre y de los tres identificadores de lifecycle independientes.
- Roles desconocidos, roles duplicados y lista de destinatarios vacía.
- Selección exacta de destinatarios por event_type.
- Payload incompleto o inválido para cada uno de los seis handlers.
- project_context con project_id/request_id cruzados.
- OPC section inválida y referencias model/policy/tools ausentes.
- Copilot history con rol inválido, forma extra o límite excedido.
- Salida de cada handler con contract ID esperado y sin efectos laterales.
- Idempotencia: mismo evento/replay y conflicto por payload o destinatarios diferentes.
- Reapertura SQLite y recuperación explícita de RUNNING.
- Compatibilidad de eventos históricos sin recipient_roles.
- Aislamiento HTTP/worker y no despacho dentro del request.
- Ninguna preparación puede crear Snapshot, autorización o dispatch.

## 10. Criterio de aceptación

Un contrato se considera cubierto cuando existe esquema documentado, validación de entrada, salida versionada, autoridad y límites, pruebas, productor y handler identificados. Una capacidad no se considera operativa hasta que además esté compuesta con dependencias reales, ejecutada por worker independiente, observada en CI sobre el mismo SHA y validada en E2E.

Este documento no habilita producción, no crea autorizaciones y no sustituye la aceptación SCC.


## 10. Asociación autoritativa de sesiones Copilot a solicitudes

La sesión Copilot puede asociarse opcionalmente a una solicitud SCC mediante `request_id`, además de `project_id`.

Reglas implementadas en `CopilotMemoryStore` y `POST /v1/copilot/sessions`:

- `request_id` solo se admite si también existe `project_id`.
- SCC comprueba que exista exactamente un intake persistido para el par proyecto/solicitud.
- El intake debe conservar estado `ROUTE_SELECTED`, ruta A/B/C y digest SHA-256 íntegro; el contenido debe repetir exactamente el mismo proyecto, solicitud, estado y ruta.
- La asociación se persiste en `copilot_sessions.request_id`; no se acepta que un turno posterior sustituya el scope.
- La columna se incorpora mediante migración SQLite aditiva. Las sesiones históricas conservan `request_id = NULL` y siguen siendo utilizables como sesiones Copilot no vinculadas.
- La creación no acepta `route_id`, `route_phase_id`, etapa empresarial ni lifecycle ID del cliente. Esos valores deben resolverse desde el intake SCC al publicar el evento.

**Límite actual:** esta asociación no publica todavía `COPILOT_QUERY_REQUESTED`. Tampoco resuelve aún la fase/etapa empresarial ni genera la clave idempotente del turno. El productor de eventos sigue pendiente; no declarar integración transversal de Copilot completa.


## 11. Idempotencia durable de turnos Copilot

`POST /v1/copilot/sessions/{session_id}/turn` admite el campo opcional `idempotency_key` (1–128 caracteres). Cuando se proporciona, SCC reclama el turno dentro de una transacción SQLite mediante `copilot_turns`, asociada a la sesión y al contenido exacto de la consulta.

- La primera petición crea un turno `RUNNING` y persiste el mensaje de usuario de forma atómica.
- Repetir la misma clave y el mismo contenido después de `COMPLETED` devuelve la respuesta persistida sin invocar de nuevo el modelo.
- Reutilizar la clave con contenido diferente se rechaza.
- Repetir mientras el turno permanece `RUNNING` se rechaza para impedir una segunda inferencia concurrente.
- La respuesta y el mensaje del asistente se completan en una transacción y quedan disponibles para replay.
- Los clientes antiguos pueden seguir omitiendo la clave; en ese caso se conserva el comportamiento anterior, sin garantía de replay idempotente.

**Límite operativo:** un turno que queda `RUNNING` por caída del proceso no se reejecuta automáticamente. Requiere una política de recuperación explícita antes de habilitar workers; reintentar a ciegas podría duplicar una inferencia que sí llegó a ejecutarse. Esta tabla es estado de turnos de Copilot, no un segundo event store ni un broker.

**Integración transversal pendiente:** el evento `COPILOT_QUERY_REQUESTED` no se publica todavía. Falta resolver la fase y etapa empresarial vigentes con evidencia persistida y decidir la semántica asíncrona de respuesta antes de activar el handler COPILOT; no se debe ejecutar el modelo una segunda vez para el mismo turno.

### 11.1 Inspección de turnos y cierre inmutable

Se incorpora `CopilotMemoryStore.get_turn(session_id, principal_id, idempotency_key)` como lectura de estado durable limitada al propietario de la sesión. Devuelve clave, consulta, estado, respuesta y marcas temporales; no reclama, reintenta ni modifica el turno. Un turno `RUNNING` puede inspeccionarse sin habilitar una segunda inferencia. Si la clave no pertenece a una sesión del principal, se responde como no encontrado.

`complete_turn` ahora exige que una repetición de cierre sobre un turno `COMPLETED` aporte exactamente la misma respuesta persistida. Un contenido distinto produce conflicto en lugar de tratarse como éxito silencioso. Esto protege la inmutabilidad del resultado idempotente.

**No equivale a recuperación automática:** el estado `RUNNING` continúa sin mecanismo de takeover. La inspección permite diagnóstico; no prueba que el proveedor de inferencia no haya completado la solicitud. Una futura operación de resolución debe ser explícita, auditada y separada del camino de replay HTTP.
### 11.2 Resolución del progreso de ciclo para Copilot — bloqueada por evidencia

La auditoría del 2026-12-28 confirma que el intake acredita la ruta seleccionada, no la fase actual. `lifecycle_transitions.stage` acredita una transición aprobada bajo un contrato histórico; no se convierte automáticamente en `RoutePhaseId`. En particular, la cardinalidad A1–A12 del ledger no subsana que `LifecycleGovernanceService` solo componga contratos históricos A1–A10.

`LifecycleContextAssembler.resolve_preparation_route()` es específico de la preparación empresarial en etapa 8 y no debe reutilizarse como resolvedor general.

Por tanto, el sobre `COPILOT_QUERY_REQUESTED` no debe recibir una fase actual inferida. El futuro resolvedor debe distinguir `selected_route_id`, `last_approved_lifecycle_contract_stage`, `current_route_phase_id` y `enterprise_stage`; los dos últimos solo se rellenan cuando la evidencia canónica y el mapping exacto los justifican. Hasta completar la correlación de intake, dossier, review, decisión, transición y replanificación, el productor Copilot permanece pendiente.
### 11.3 Asimetría de evidencia persistida A/B/C

La inspección del 2026-12-28 confirmó que el ledger SCC común es secuencial y append-only, pero las fuentes de evidencia por ruta no son simétricas: A compone stores de dominio separados y bindings específicos; B expone modelos/validadores de dossier/review en `route_b.py` sin que ese módulo demuestre store SQLite ni binding durable; C cuenta con `SQLiteRouteCStore` para dossiers, reviews y bindings inmutables. No se debe resolver fase vigente desde el número de transición solamente.

Antes de publicar `COPILOT_QUERY_REQUESTED`, el adaptador de lectura debe recuperar y verificar dossier, review, binding SCC y digest en la fuente canónica de cada ruta. Si una ruta no dispone de persistencia verificable, el contexto debe declararla como evidencia no resuelta y bloquear cualquier afirmación de fase aceptada. No se crea un store paralelo para compensar una brecha de persistencia.

### 11.4 Evidencia Route B durable y lectura inequívoca

Ruta B dispone ahora de `SQLiteRouteBStore` en la base canónica SCC. Dossier y review son inmutables, sus digests se verifican al escribir y leer, y la review se enlaza al dossier persistido. `route_b_review_decision_bindings` asocia la review con `decision_id` y `approval_record_digest_sha256`; el resolvedor verifica la decisión mediante autorización SCC exacta y exige la transición persistida con el mismo proyecto, solicitud, ruta B, stage y digest.

La lectura por `(project_id, request_id, stage)` falla si encuentra cero o múltiples versiones. No selecciona el registro más reciente como fase actual. Las reviews enumeradas se revalidan contra el dossier seleccionado.

Esto cierra la persistencia nueva de B, pero no resuelve todavía `current_route_phase_id`: siguen pendientes la correlación durable equivalente para todas las fases A, la resolución de Route C junto con su replanificación, y la regla común de avance/reapertura. No publicar `COPILOT_QUERY_REQUESTED` todavía.

### 11.5 Brecha de persistencia Route A y límite de `advance()`

La auditoría de `build_route_a_lifecycle_service()` y `LifecycleGovernanceService.advance()` encontró stores canónicos para A2, A3 y A4 (preinvestment, blueprint, prefeasibility y feasibility, con contratos distintos); no encontró en esa composición un store de evidencia de entrega para A5-A10 ni métodos específicos de persistencia/binding/recuperación para esos slots históricos. A1 tampoco queda cubierto por el mero `ProjectIntakeStore`: intake no equivale a dossier/review aceptados.

`advance()` persiste dossier/review y binding dentro del branch B; no implementa persistencia genérica A o C. Route C tiene su propio store y flujo explícito, no debe confundirse con ausencia de persistencia C.

El siguiente incremento debe terminar el inventario A1-A12 y confirmar reutilización de stores existentes antes de diseñar código. No crear tablas o stores paralelos por conveniencia. El resolvedor transversal debe reportar evidencia no resuelta cuando falte cualquier vínculo exacto entre dossier, review, decisión humana, digest y transición. `COPILOT_QUERY_REQUESTED` continúa bloqueado.

### 11.6 Catálogo contractual Route A de doce fases

LifecycleGovernanceService ahora requiere slots A1-A12. Los slots A1-A10 mantienen sus validadores dossier/review. A11 y A12 tienen tipos de gate dedicados: autorización SCC del Snapshot exacto y verificación/aceptación independiente con QCID. El advance() genérico falla cerradamente para A11/A12. La cardinalidad de doce queda alineada con Route A sin debilitar la autoridad específica de esas puertas.

## 12. Auditoría de integración real de los seis agentes y siete contratos funcionales (2026-12-28)

La auditoría del HEAD e56539772e6ee67c0fa367c3270493d61a3e40cb confirma que existen contratos documentados para los seis agentes y para el enrutamiento por eventos. También confirma que no deben confundirse contrato, adaptador, productor, composición y ejecución worker.

| Capacidad | Contrato | Adaptador/handler en código | Productor / composición runtime | Estado |
|---|---|---|---|---|
| Project Director | Sí | Sí; consulta ProjectDirectorStore | Preparación produce evento; servidor compone coordinador con handlers vacíos | Parcial |
| Memory Manager | Sí | Sí; consulta ProjectMemoryStore | Preparación produce evento; servidor compone coordinador con handlers vacíos | Parcial |
| QCID | Sí | Sí; consulta QualityDirectorStore y solo recomienda | Preparación produce evento; servidor compone coordinador con handlers vacíos | Parcial |
| Copilot | Sí | Sí; build_transversal_copilot_handler | Productor COPILOT_QUERY_REQUESTED pendiente; no inyectado en server | Parcial |
| Agent Selector | Sí | Sí; build_opc_transversal_handlers | Productor dedicado pendiente; inyección OPC runtime no conectada en server | Parcial |
| Prompt Director | Sí | Sí; build_opc_transversal_handlers | Productor dedicado pendiente; inyección OPC runtime no conectada en server | Parcial |
| Enrutamiento evento→destinatarios | Sí | Sí; EVENT_RECIPIENT_ROLES, recipient_roles en digest e idempotencia SQLite | LIFECYCLE_PREPARATION_READY tiene productor; eventos dedicados de Copilot/OPC siguen pendientes | Implementado como contrato y persistencia; no operativo de extremo a extremo |

**Prueba de composición:** server.create_deployment_app() crea TransversalAgentCoordinator(transversal_store, {}). El mapa de handlers está vacío. No instancia build_transversal_coordinator(), no inyecta los tres adaptadores SCC ni los adaptadores OPC/Copilot y no inicia TransversalAgentWorker. Por ello, las entregas seleccionadas no se ejecutan mediante el servidor de despliegue actual. La primitiva worker y las fábricas de handlers existen, pero no forman todavía una composición runtime supervisada.

**Alcance real de las pruebas:** test_transversal_agent_handlers.py prueba los seis adaptadores con dependencias inyectadas; test_transversal_agent_worker.py prueba el worker con handlers de prueba. Esas pruebas demuestran los contratos de los componentes, no la composición productiva real ni la ejecución multiproceso de los seis agentes propietarios.

**Conclusión:** los siete elementos están incorporados documentalmente; los seis handlers tienen adaptadores de código; el enrutamiento selectivo e idempotente está implementado. No es correcto afirmar que los siete están plenamente integrados operativamente. La integración runtime está en fase de composición y activación supervisada, bloqueada por contexto autoritativo completo, productores dedicados y prueba multiproceso. No conectar handlers ficticios ni iniciar el worker dentro del servidor HTTP.
