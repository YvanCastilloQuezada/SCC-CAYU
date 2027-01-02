# Diseño de persistencia de fases canónicas A/B/C

**Estado:** especificación técnica previa a implementación; no es enforcement runtime.  
**Fecha:** 2026-12-26  
**Rama:** `docs/intake-evaluation-sequence-20261226`

## 1. Objetivo y límites

Persistir el avance de las fases canónicas declaradas por `project_intake.py` sin alterar ni renumerar los contratos históricos de `LifecycleGovernanceService`, sin duplicar el ledger de decisiones SCC y sin convertir el registro de intake en una aprobación.

Identidades distintas:

- `RoutePhaseId`: identidad estable de la fase de proceso (A1–A12, B1–B7, C1–C12).
- `LifecycleContractId`: identidad de contrato histórico de dossier/review (A1–A10, B1–B7, C1–C12).
- `GovernanceDecisionId`: decisión humana SCC registrada y digest-verificada.
- `ExecutionAuthorizationId`: autorización SCC para ejecución, con alcance y Snapshot exactos.

## 2. Fuente de verdad

El almacén SQLite canónico de SCC sigue siendo la única base de datos de gobernanza:

- `governance_decisions` es la fuente de verdad de las decisiones.
- `lifecycle_transitions` es el ledger de contratos históricos.
- `route_c_dossiers`, `route_c_reviews` y `route_c_review_decision_bindings` conservan los registros durables de C.
- El servicio SCC de execution governance conserva autorizaciones e intents.

El registro de fases no copia cuerpos de decisión, dossiers, reviews ni autorizaciones. Debe conservar referencias, digests y alcance para verificar esos objetos desde su fuente canónica.

## 3. Modelo de persistencia propuesto — histórico, no aprobado para implementación

La propuesta de `route_phase_events` de esta sección queda supersedida por la decisión anterior. No implementar esta tabla sin una nueva justificación técnica que demuestre que el ledger existente no puede ampliarse de forma compatible.

No implementar como una fila mutable `current_status` que pueda reescribirse. Se propone un ledger append-only `route_phase_events`, con un evento por fase y decisión de cierre, y campos mínimos:

| Campo | Propósito |
|---|---|
| `event_id` | Identificador único del evento de fase. |
| `idempotency_key` | Replay seguro y detección de reutilización conflictiva. |
| `project_id`, `request_id` | Scope obligatorio de la solicitud. |
| `route` | A, B o C; inmutable salvo evento explícito de replanificación. |
| `phase_id` | ID canónico, por ejemplo `A5_DECISION_INVERSION_SCC`. |
| `phase_sequence` | Orden de la fase dentro de su ruta; validado contra catálogo versionado. |
| `phase_catalog_version` | Versión del catálogo de fases y reglas. |
| `phase_event_type` | `PHASE_ACCEPTED`, `PHASE_RETURNED`, `PHASE_REPLANNED` u otro tipo cerrado. |
| `evidence_refs_json` | Referencias verificables a artefactos/evidencias, no copias. |
| `contract_refs_json` | Contratos/dossiers/reviews que aportan evidencia. |
| `decision_id`, `decision_record_digest_sha256` | Decisión SCC exacta y digest íntegro. |
| `snapshot_id`, `snapshot_digest_sha256` | Obligatorios en fase de baseline/autorización según ruta. |
| `authorization_id`, `dispatch_intent_id` | Obligatorios en fase de autorización de ejecución. |
| `actor_id`, `actor_type`, `created_at` | Auditoría de identidad y tiempo. |
| `event_digest_sha256` | Integridad del evento y de su payload canónico. |

La secuencia actual y el estado derivado se calculan desde el ledger; no se actualizan contadores por separado. Deben existir índices únicos por `idempotency_key` y por cierre aceptado de `project_id/request_id/route/phase_id/phase_catalog_version`, con semántica de replanificación definida antes de activar el índice.

## 4. Reglas de aceptación y orden

1. La primera fase de una ruta no puede omitirse; las fases sucesivas requieren el prefijo completo de predecesoras aceptadas.
2. El replay con la misma clave y payload íntegro devuelve el mismo evento; la misma clave con payload diferente falla.
3. Una fase no se acepta por el simple hecho de crear un intake, dossier o asignación de agente.
4. Solo una decisión SCC humana `APPROVED`, vinculada al mismo proyecto, solicitud, ruta, fase/alcance y digest de evidencia, puede cerrar una fase que requiere decisión.
5. `REJECTED` o `RETURNED` no avanzan la secuencia. Se conservan como decisiones/eventos auditables, no se convierten en aceptación.
6. La aprobación de inversión (A5) no autoriza ejecución (A11). Son alcances y decisiones independientes.
7. En A11/C11 se exige autorización SCC activa para el Snapshot/digest exactos y el scope autorizado. La decisión anterior no sustituye esa autorización.
8. A12/C12 requieren receipts vinculados al Snapshot, digest, autorización, intent y ejecutor, además de verificación independiente, QCID y aceptación SCC.
9. Los eventos de cambio de ruta/replanificación deben indicar decisión autorizante, ruta previa/nueva, fases invalidadas o preservadas, nueva baseline y dependencias. Sin ese contrato, el runtime debe seguir rechazando cambios de ruta.
10. Las correcciones/retrabajos no borran la aceptación previa. Se registran como eventos nuevos con referencia al hallazgo y a la fase reabierta.

## 5. Matriz de autoridad y evidencia

| Fase | Autoridad/cierre mínimo |
|---|---|
| A1/B1/C1 recepción/diagnóstico inicial | Registro validado y evidencia de origen; sin aprobación de inversión ni ejecución. |
| A2–A4 / B2–B4 / C2–C5 | Dossier, evidencias y revisión de fase; decisiones de descarte/continuidad donde aplique. |
| A5 / C6 | Decisión humana SCC de inversión o por workstream; no autoriza despacho. |
| A6–A10 / B5–B6 / C7–C10 | Requisitos, arquitectura, seguridad, revisión formal y baseline; cada fase ligada a sus artefactos y decisiones de alcance. |
| A11 / C11 | Autorización SCC de ejecución + dispatch intent + Snapshot/digest exactos + límites de ejecución. |
| A12 / C12 / B7 | Receipts correlacionados, pruebas, reconciliación, QCID, aceptación SCC y handoff operativo. |

Route B no tiene una fase de inversión equivalente a A5/C6: la decisión de intervención debe usar su alcance contractual propio y no se debe inventar una aprobación de inversión por correspondencia numérica.

## 6. Atomicidad y compatibilidad

La implementación debe:

- usar la misma base file-backed de SCC y la misma configuración SQLite de integridad/locking;
- abrir una transacción de escritura `BEGIN IMMEDIATE` para verificar predecesoras y persistir evento;
- verificar dentro de la transacción la decisión SCC exacta, su digest y el scope;
- evitar una transacción falsa entre bases de datos separadas;
- mantener los contratos y registros históricos intactos;
- definir migración versionada, idempotente y no destructiva;
- no autocompletar fases históricas a partir de números de contratos;
- producir un informe de compatibilidad de expedientes históricos con evidencia explícita, sin inferencias de aceptación.

La emisión de autorización en el servicio de execution governance puede tener una frontera transaccional distinta. La fase de autorización solo debe cerrarse tras recuperar y verificar los registros persistidos de autorización e intent, no por una intención en memoria.

## 7. Pruebas obligatorias antes de habilitar

- Catálogo: IDs desconocidos, ruta incorrecta, versión desconocida.
- Orden: salto, duplicado, retroceso, cierre sin predecesoras.
- Autoridad: decisión ausente, rechazada, scope incorrecto, actor no humano, digest incorrecto.
- Separación: A5 no habilita A11; C6 no habilita C11; intake no es aceptación.
- Snapshot: ID/digest distintos, autorización revocada/caducada, scope de workstreams diferente.
- Receipts: receipt huérfano, identidad ejecutora incorrecta, digest/authorization mismatch.
- Replay: mismo payload idempotente y payload conflictivo.
- Concurrencia: dos aceptaciones incompatibles de la misma fase; exactamente una puede persistir.
- Recuperación: cierre/reapertura SQLite y reanudación de la secuencia.
- Replanificación: ruta diferente bloqueada sin evento formal y aprobaciones exactas.
- Histórico: expedientes con huecos, duplicados o contratos A1–A10 que no prueban RoutePhaseId.

## 8. Criterio de salida

La especificación no se considera implementada hasta que existan migración y código, pruebas unitarias y de integración ejecutadas, CI verde sobre el commit exacto y documentación de compatibilidad histórica. La aprobación de CI de otros cambios no acredita este diseño como enforcement.

**Estado al 2026-12-27:** existe el ledger SQLite append-only `lifecycle_transitions` y el servicio `LifecycleGovernanceService`, con enforcement secuencial de contratos históricos A1–A10, B1–B7 y C1–C12. No existe equivalencia automática con las RoutePhaseId canónicas. En particular, Ruta A tiene 12 fases canónicas y solo 10 contratos históricos. La correspondencia y sus límites están documentados en `docs/contracts/SCC-12-STAGE-LIFECYCLE-MAPPING.md`. La aceptación integral de las 12 etapas empresariales requiere evidencia cross-domain; no se declara completa.


## 9. Auditoría de correlación de autorización, despacho y recibo (2026-12-26)

**Alcance:** inspección estática de los contratos y adaptadores presentes en el HEAD de la rama. No equivale a una prueba E2E del runtime desplegado.

### 9.1 Controles confirmados en código

- `ExecutionGovernanceStore` usa el SQLite file-backed canónico y declara esquema versión 5.
- `execution_authorizations` persiste `snapshot_id`, `snapshot_digest_sha256` y `authorized_workstream_ids_json`.
- `dispatch_intents` persiste `authorization_id`, `request_digest`, `approved_snapshot_digest`, `snapshot_id` y workstreams.
- `authorize()` exige digest SHA-256 explícito cuando existe Snapshot y vincula scope e idempotencia.
- `create_intent()` comprueba decisión ALLOW, revocación, expiración, Snapshot, digest, workstreams y colisiones de idempotencia.
- El adaptador SCC de CAYU vuelve a consultar autorización e intent; verifica el vínculo intent→authorization, el scope de proyecto/plan/tarea, el Snapshot/workstreams cuando el request los incluye, estado SUBMITTED y runtime_execution_id.
- La composición Route C comprueba que el lifecycle ledger y execution governance compartan el mismo archivo SQLite. No se observó una base paralela en esa composición.
- El productor de oportunidad CAYU exige Snapshot ID/digest en contexto y los incluye en el dossier y recibo.

### 9.2 Brecha demostrada: recibo frente al intent autorizado

El contrato actual del recibo `scc.opportunity.dossier.receipt.v1` incluye `authorization_ref`, `snapshot_id` y `snapshot_digest`, además de IDs de proyecto/plan/solicitud/tarea y evidencia de artefacto. Sin embargo:

- El productor inspeccionado no incluye `dispatch_intent_ref` en el recibo.
- El verificador `verify_cayu_opportunity_evidence()` exige `authorization_ref`, pero su lista de identidad esperada no exige `dispatch_intent_ref`, `snapshot_id` ni `snapshot_digest`.
- El verificador de recibo no enlaza el recibo con el ID/digest exactos del Snapshot autorizado ni con la intención persistida que llegó a SUBMITTED.
- El contrato observado tampoco acredita en el recibo una identidad de ejecutor/workload independiente del task ID. No inferir que task ID equivale a identidad de workload.
- Por ello, el control de despacho y la verificación de artefacto existen, pero no forman todavía una cadena de evidencia completa y verificable desde el intent hasta el recibo.

### 9.3 Corrección requerida antes de cerrar A12/C12

1. Definir un contrato versionado de recibo de ejecución para CAYU 0.28.0; no modificar silenciosamente el contrato v1.
2. Incluir como mínimo `authorization_ref`, `dispatch_intent_ref`, `snapshot_id`, `snapshot_digest_sha256`, `runtime_execution_id`, `operation_id`, `project_id`, `plan_id`, `scc_task_id`, identidad autenticada del workload/ejecutor y digest de evidencia/artefacto.
3. Hacer que el productor tome los valores de identidad de la autorización/intent verificados y de la identidad de workload autenticada; no aceptar valores autodeclarados por el resultado del agente.
4. Hacer que SCC recupere el intent por ID y compruebe autorización, Snapshot, digest, scope, runtime, operación y estado final esperado antes de aceptar el receipt.
5. Añadir pruebas negativas para cada campo alterado/ausente, receipt cruzado entre intents, runtime ID distinto, identidad de workload no autenticada y Snapshot sustituido.
6. Mantener compatibilidad explícita: recibos v1 históricos se pueden verificar bajo su contrato anterior, pero no satisfacen automáticamente el nuevo gate de aceptación RoutePhaseId. No reescribirlos ni elevarlos retroactivamente.

### 9.4 Estado de verificación

- CI del HEAD documental `7bb3f157f44657a81e878fd288bdda53912d6aea`: workflow run `51912393287`, 4/4 jobs success (`scc-container`, `scc_governance`, `opc_agents`, `cayu-app`).
- Este CI valida el estado actual del repositorio; no demuestra la correlación completa receipt→intent descrita arriba.
- La persistencia de `RoutePhaseId` sigue siendo diseño, no runtime.
- La correlación completa del recibo de ejecución sigue siendo una brecha de contrato/enforcement identificada; no se declara cerrada.


## 10. Implementación inicial del recibo v2 y límites restantes (2026-12-26)

Se implementó una primera corrección del contrato de evidencia de oportunidad CAYU:

- El productor emite `scc.opportunity.dossier.receipt.v2`.
- El recibo incluye `dispatch_intent_ref` obtenido del objeto `VerifiedSCCAuthorization`, no de un valor libre producido por el agente.
- El recibo incluye `snapshot_id`, `snapshot_digest_sha256` y `runtime_execution_id` tomados de la autorización verificada, con fallback al contexto de Snapshot que el flujo ya exige.
- El verificador SCC exige que el recibo v2 coincida con `dispatch_intent_ref`, Snapshot ID/digest y runtime ID del OperationRequest persistido y contexto confiable.
- El digest de evidencia SCC ahora incorpora autorización, intent, Snapshot/digest y runtime, además de los digests del artefacto y del uso.
- Se añadieron pruebas negativas para intent ausente/alterado, Snapshot digest alterado y runtime_execution_id alterado.

**Límite explícito:** esta implementación no demuestra todavía una identidad de workload/ejecutor separada del actor SCC ni recupera de nuevo el intent desde ExecutionGovernanceStore durante la verificación final del receipt. El intent se valida antes de ejecutar mediante `SCCAuthorizationAdapter`; la verificación final coteja su referencia con el OperationRequest persistido y el recibo. Para cerrar la cadena end-to-end falta que el verificador SCC consulte la fuente canónica del intent y valide su estado/runtime/scope al reconciliar la evidencia, además de incorporar una identidad autenticada de workload si el runtime la expone mediante contrato confiable.

Los recibos v1 históricos no se reinterpretan como v2 ni se migran retroactivamente. La aceptación A12/C12 permanece condicionada a la correlación completa y a la identidad de ejecutor. No se declara cerrado el gate de aceptación ni habilitada producción.

**Estado de pruebas:** se añadieron pruebas de contrato, pero el CI del nuevo HEAD debe finalizar antes de afirmar PASS. La implementación de RoutePhaseId continúa siendo una especificación, no enforcement runtime.


### 10.1 Reconciliación final con el intent canónico

La verificación final SCC se amplió para recibir un `intent_reader` y recuperar el registro canónico por `dispatch_intent_ref`. El reconciliador exige que el intent recuperado coincida en:

- intent ID y authorization ID;
- project, plan y task;
- Snapshot ID y digest aprobado;
- runtime `cayu`, runtime_execution_id y estado `SUBMITTED`.

La composición nativa SCC-CAYU inyecta `ExecutionGovernanceStore.get_intent` como lector canónico. La verificación falla cerrada si no se proporciona el lector, el intent no existe o cualquiera de esos campos difiere. El digest de evidencia incorpora las referencias de autorización, intent y Snapshot verificadas.

Se añadieron pruebas que proporcionan un intent persistido simulado y verifican rechazos de receipt alterado. La identidad de workload independiente sigue sin estar demostrada: no se debe equiparar el actor SCC, el worker de despacho ni el task ID a una identidad autenticada del proceso CAYU sin un contrato verificable. Ese control queda abierto.


### 10.2 Cobertura negativa del intent canónico

Se añadieron pruebas parametrizadas que modifican el registro devuelto por el lector canónico en `authorization_id`, `snapshot_id`, `approved_snapshot_digest`, `runtime_execution_id` y `state`. Cada modificación debe ser rechazada por el verificador SCC. Se añadieron además casos para intent inexistente y lector no configurado.

Commit: `a79db9129b8e47cc40b9fcaab67514c3d91f91c0`.

La consulta de ejecuciones CI por SHA no devolvió un workflow asociado en el momento de documentar este cambio. No se infiere que las pruebas hayan sido ejecutadas ni se declara PASS. La identidad autenticada del workload permanece como brecha independiente.


### 10.3 Correlación de workload identity

La implementación reutiliza el límite de identidad existente: SCC valida un token HMAC de uso único, resuelve `AuthenticatedPrincipal`, verifica el binding activo del Motor Registry y deriva el `claim_owner` a partir de issuer + principal. El `claim_owner` mutable puede cambiar al reclamar reconciliación. Por ello no se reutiliza como prueba histórica del submitter: `record_runtime_submission` escribe el worker autenticado en el evento append-only `execution.runtime_submission_recorded`, y `get_intent` expone ese dato como `submission_worker_id`.

La adaptación de autorización CAYU ahora exige ese `claim_owner` en el intent canónico y lo expone como `workload_identity_ref`. El recibo v2 transporta el valor; el verificador SCC no confía en él aisladamente, sino que lo coteja con `submission_worker_id` recuperado del evento inmutable de runtime submission. El digest de evidencia incorpora esa identidad. La verificación falla cerrada ante ausencia o formato inválido del owner y ante receipt con identidad distinta.

Esto cierra la correlación lógica del recibo con el workload autenticado que reclamó el intent, bajo el supuesto de que las credenciales HMAC y el servicio SCC están desplegados en un entorno confiable. No demuestra protección de secretos en el host, rotación/revocación operativa de claves ni ejecución E2E cross-process en el entorno de destino. Mantener esos gates abiertos hasta disponer de evidencia real.


## 11. Auditoría de fuente de progreso para contexto Copilot (2026-12-28)

Se inspeccionó el HEAD de `feature/opc-agent-catalog-v1` antes de proponer un resolvedor general de fase. La evidencia encontrada establece:

- `lifecycle_transitions` es un ledger append-only con `project_id`, `request_id`, `route`, `stage`, `decision_id`, digest del dossier, digest de aprobación, actor y digest de transición. Su lectura por proyecto está expuesta por `LifecycleGovernanceStore.list_transitions()`.
- `LifecycleGovernanceService` valida contratos históricos de transición. Su constructor exige contratos A1–A10 para Ruta A, B1–B7 para Ruta B y C1–C12 para Ruta C cuando C está configurada. El ledger admite cardinalidad 1–12 para A/B/C, pero esa capacidad de almacenamiento no demuestra que cada número sea una `RoutePhaseId` canónica.
- `project_intake.py` conserva el catálogo seleccionado de fases A/B/C dentro del intake inmutable y digest-verificado. El intake no contiene un cursor de fase actual ni un estado por fase.
- `LifecycleContextAssembler.resolve_preparation_route()` solo resuelve la fase de preparación de etapa empresarial 8: `ESPECIFICACION_LINEA_BASE` (A), `ARQUITECTURA_PLAN_OBJETIVO` (B) o `DESIGN_PACKAGE_BASELINE_INTEGRADA` (C). El método declara expresamente que no infiere progreso desde el catálogo.
- Los dossiers/reviews de Route A, Route B y Route C conservan evidencia por contrato de dominio, pero la inspección no demuestra un único registro transversal que permita resolver sin ambigüedad la fase actual de las tres rutas, especialmente para las doce fases canónicas A frente a los diez contratos históricos A.

### 11.1 Conclusión normativa

**No existe todavía una fuente única y suficiente para responder `current_route_phase_id` de forma autoritativa en A/B/C.** El último `lifecycle_transitions.stage` no se debe convertir directamente en RoutePhaseId, ni el mayor dossier stage debe tratarse como fase vigente sin comprobar review, transición SCC, digest, solicitud, ruta y eventuales replanificaciones.

Para el contexto de Copilot se deben mantener separados, si se exponen, estos datos:

- `selected_route_id`: ruta seleccionada y verificada desde intake.
- `last_approved_lifecycle_contract_stage`: número y referencia de la última transición aprobada recuperada del ledger, etiquetado explícitamente como contrato histórico y no como RoutePhaseId.
- `current_route_phase_id`: solo se podrá emitir cuando una fuente de progreso canónica demuestre la fase vigente con evidencia exacta; mientras tanto debe ser `null`/no resuelta.
- `enterprise_stage` y `lifecycle_stage_id`: dimensiones distintas, resueltas únicamente por evidencia y mapping normativo; no derivarlas del número de contrato.

### 11.2 Trabajo requerido antes de publicar COPILOT_QUERY_REQUESTED

1. Definir, con los propietarios de Route A/B/C, qué registro existente representa el estado de fase vigente y qué evidencia permite considerarlo aceptado, reabierto o reemplazado.
2. Resolver A1–A12 sin fingir que los diez contratos históricos A cubren A11/A12. Mantener B1–B7 y C1–C12 con sus respectivos contratos.
3. Correlacionar intake, dossier, review, decisión SCC y transición por `project_id`, `request_id`, ruta, fase/contrato y digests. Incorporar la replanificación formal para invalidar o preservar fases explícitamente.
4. Implementar una consulta read-only sobre la base SQLite canónica, con pruebas de solicitud cruzada, rutas incompatibles, transición ausente, digest alterado, fase reabierta, replanificación, historial incompleto y lectura tras reabrir SQLite.
5. Hasta que exista esa evidencia, Copilot puede recibir la ruta seleccionada y el progreso histórico etiquetado, pero no se le debe atribuir una fase actual. El productor `COPILOT_QUERY_REQUESTED` permanece bloqueado para evitar contexto inventado.

Esta auditoría es estática sobre los archivos de la rama; no afirma que se haya ejecutado una prueba E2E ni que la persistencia canónica de progreso esté implementada.

## 12. Segunda auditoría: asimetría de persistencia de evidencia A/B/C (2026-12-28)

Se inspeccionaron `lifecycle_service.py`, `governance_gate.py`, `route_b.py`, `route_c.py` y `route_c_store.py` en la rama `feature/opc-agent-catalog-v1`.

### 12.1 Evidencia confirmada

- **Ledger SCC común:** `SQLiteGovernanceStore` conserva decisiones humanas y transiciones aprobadas en `governance_decisions` y `lifecycle_transitions`. `commit_transition()` exige la decisión exacta, valida scope/digest y comprueba el prefijo secuencial de etapas dentro de `BEGIN IMMEDIATE`. El cambio de ruta exige replanificación gobernada.
- **Ruta A:** `LifecycleGovernanceService` recibe stores separados para los expedientes A2, A3, A4 y otros dominios; existen operaciones específicas de binding review→decisión y resolución de evidencia aprobada para varias fases. Aun así, los diez slots de contrato histórico no son equivalentes uno-a-uno a las doce `RoutePhaseId` canónicas.
- **Ruta B:** `route_b.py` define modelos, validación de dossier/review, referencias al dossier previo y decisiones `ACCEPTED`/`REJECTED`. En el módulo inspeccionado no se encontró un store SQLite equivalente al de C ni un binding persistido review→decisión SCC. Esta observación se limita a los archivos inspeccionados; no se afirma que no exista otro adaptador en el repositorio.
- **Ruta C:** `SQLiteRouteCStore` persiste `route_c_dossiers`, `route_c_reviews` y `route_c_review_decision_bindings`; permite recuperar dossier por review, verificar el review contra el dossier y obtener el binding. `LifecycleGovernanceService.bind_route_c_review_to_decision()` contrasta además la decisión humana aprobada y la transición exacta.

### 12.2 Consecuencia

El ledger común sí puede determinar el último contrato histórico aprobado y el prefijo de etapas registrado. No puede, sin consultar los almacenes de dominio y validar sus bindings, declarar por sí solo que la fase canónica está cerrada. La asimetría de persistencia entre rutas impide un resolvedor uniforme que asuma que todas las rutas tienen el mismo tipo de evidencia durable.

### 12.3 Secuencia de implementación corregida

1. No crear `route_phase_events` ni una tabla mutable `current_phase`; la sección 3 ya declara supersedida la propuesta de tabla independiente.
2. Inventariar los stores/adaptadores reales de B y todos los stores de A que se componen en el servidor; comprobar que usan el mismo archivo SQLite canónico que SCC.
3. Definir una interfaz de lectura común (sin duplicar cuerpos) que devuelva referencias verificadas de dossier, review, binding y digest por `project_id/request_id/route/contract_stage`.
4. Añadir al ledger existente la referencia inequívoca a la identidad canónica de fase y a la evidencia de dominio solo si la auditoría demuestra que no se puede resolver sin ambigüedad por joins compatibles. Toda ampliación debe ser aditiva, migrable y mantener intactas las filas históricas.
5. Mantener separadas las decisiones `RETURNED`/`REJECTED`, las revisiones `CHANGES_REQUESTED`/`REJECTED` y las aceptaciones. No contar una fase como cerrada por tener únicamente dossier o transición sin review/binding íntegro.
6. Resolver el estado de replanificación/retrabajo desde eventos y decisiones persistidas; nunca deducirlo del mayor número de stage.
7. Solo después publicar un servicio read-only de progreso y conectarlo al contexto Copilot. Mientras tanto, exponer únicamente hechos verificados y marcar `current_route_phase_id` como no resuelta.

Esta auditoría es estática. No se modificó código runtime ni se declara validación de pruebas para el nuevo diseño.

## 13. Auditoría de composición real de servicios A/B/C y servidor SCC (2026-12-28)

Se inspeccionaron `packages/opc_agents/src/opc_agents/lifecycle_service.py`, `packages/scc_governance/src/scc_core/server.py` y los puntos de composición de `api.py` en el HEAD de la rama.

### 13.1 Composición observada

- `build_route_a_lifecycle_service()` crea `SQLitePreinvestmentStore`, `SQLiteBlueprintStore`, `SQLiteFeasibilityStore` y `SQLiteRouteAPrefeasibilityStore` sobre `governance_store.database`, y los inyecta en `LifecycleGovernanceService`. La composición exige un archivo SQLite persistente canónico.
- `build_route_c_lifecycle_service()` comprueba que `execution_governance.database` y `governance_store.database` son el mismo archivo, crea `SQLiteRouteCStore` sobre esa base e inyecta store y servicio de autorización.
- No se encontró `RouteBStore`, `SQLiteRouteBStore` ni una fábrica de persistencia B en los módulos y búsquedas inspeccionados. `route_b.py` define validación de dossier/review; `LifecycleGovernanceService.advance()` verifica esos objetos recibidos y persiste la transición SCC con su digest, pero no persiste allí el cuerpo de dossier/review ni una relación recuperable review→decisión equivalente a C.
- `server.create_deployment_app()` construye el SCC API y, si recibe `route_c_application`, la pasa al API. No compone `LifecycleGovernanceService` A/B/C ni un servicio transversal de progreso. La ruta de lifecycle que configura es exclusivamente `resolve_preparation_route()` para la etapa empresarial 8.
- La interfaz de `create_app()` admite `route_c_application`, lifecycle preparation y transversal coordinator; no admite un `route_progress_resolver` general. El coordinador transversal en server se crea con handlers vacíos y no activa un worker.

### 13.2 Diagnóstico

El déficit de B no es solo un problema de lectura: el camino `advance()` no garantiza recuperación del contenido de dossier/review ni su binding durable a la decisión SCC para esa ruta. En consecuencia, una futura interfaz read-only común no puede reconstruir B sin añadir persistencia de dominio o demostrar otro store existente en la composición real. La transición SCC que conserva un digest no sustituye el objeto ni su review.

### 13.3 Cambio de secuencia requerido

1. Diseñar `SQLiteRouteBStore` en la misma base canónica SCC, reutilizando contratos `RouteBStageDossier` y `RouteBStageReview` existentes; no duplicar su validación ni introducir un segundo motor de workflow.
2. Persistir dossier y review como registros inmutables, vinculados por IDs, scope, stage y digest; la lectura debe revalidar review contra dossier.
3. Añadir binding review→decisión SCC análogo al patrón C: decisión humana APPROVED exacta, transición persistida, proyecto/solicitud/ruta/stage y digest coincidentes. No aceptar `decision_id` autodeclarado ni una decisión de otro scope.
4. Inyectar el store B en `LifecycleGovernanceService`; adaptar el flujo B para persistir dossier/review antes de binding y transición. Preservar compatibilidad histórica explícita: transiciones B antiguas sin store/binding no se elevan retroactivamente a fase aceptada.
5. Crear un compositor explícito de lectura de progreso que reciba stores A/B/C y `SQLiteGovernanceStore`, y verifique que todos apunten al mismo archivo SQLite canónico. El compositor no debe aceptar credenciales ni IDs de actor del cliente.
6. Solo después exponer el resolver read-only al contexto Copilot. El servidor actual no lo debe habilitar hasta que exista la composición y pruebas de integración.

### 13.4 Pruebas mínimas específicas de B

- dossier y review persisten y se recuperan después de cerrar/reabrir SQLite;
- mismo ID con contenido distinto falla; replay exacto es idempotente;
- review con digest de dossier distinto no se guarda o no se resuelve;
- binding exige decisión humana APPROVED y transición exacta del mismo proyecto/solicitud/B-stage/digest;
- decisión RETURNED/REJECTED, review CHANGES_REQUESTED/REJECTED o binding ausente no cierran fase;
- conflicto entre review/decision y binding previo falla sin mutar registros;
- store B en otra base, `:memory:` o ruta no canónica es rechazado;
- transiciones históricas sin dossier/review durable aparecen como `UNVERIFIED_LEGACY`, no como aceptación;
- no se puede resolver fase actual con huecos, replanificación no documentada o contrato histórico fuera de mapping.

**Estado:** hallazgo estático confirmado en los puntos de composición inspeccionados. No se implementó aún el store B ni se afirma ejecución de pruebas.

## 14. Persistencia durable Route B — primer cierre de brecha (2026-12-28)

Se implementó `packages/opc_agents/src/opc_agents/route_b_store.py` como registro inmutable de dossier/review B en el archivo SQLite canónico SCC. El esquema añade `route_b_dossiers`, `route_b_reviews` y `route_b_review_decision_bindings`; no crea una base separada ni una tabla de progreso.

Controles implementados:

- `put_dossier()` valida `verify_route_b_dossier`, persiste JSON canónico y digest, aplica `BEGIN IMMEDIATE` y rechaza reutilización del mismo ID con contenido diferente.
- `put_review()` recupera el dossier persistido y exige `verify_route_b_review(review, dossier)` antes de insertar la review.
- `get_dossier()`, `get_review()` y `get_dossier_for_review()` reconstruyen y vuelven a verificar la integridad al leer.
- Binding review→decisión es append-only, único por review y decision, y conserva digest del registro de decisión SCC.
- Triggers SQLite impiden UPDATE/DELETE en dossiers, reviews y bindings.
- `LifecycleGovernanceService.advance(route='B')` exige un decision SCC humano exacto antes de persistir evidencia; después registra la transición SCC y vincula la review al `approval_record_digest_sha256` devuelto por esa transición. Si el binding posterior falla, el servicio lo comunica como reconciliación requerida; el retry idempotente puede reparar el binding sin duplicar transición.
- `resolve_approved_route_b_stage()` es read-only y exige dossier/review íntegros, binding, decisión humana APPROVED y transición exacta con mismo proyecto, solicitud, stage y digest.
- `build_route_b_lifecycle_service()` crea el store en la base canónica. Las fábricas de composición Route A y Route C también inyectan el store B sobre el mismo archivo.

Pruebas añadidas en `packages/opc_agents/tests/test_route_b.py`: persistencia tras reopen, inmutabilidad de dossier, revisión vinculada al dossier, binding inmutable y flujo B1 completo con decisión SCC y resolvedor de evidencia.

### 14.1 Límites que siguen abiertos

- Las transiciones B históricas creadas antes del store no reciben dossier/review retroactivo; permanecen sin evidencia durable verificable.
- No se ha implementado todavía un resolvedor unificado de RoutePhaseId A/B/C ni el cursor derivado de replanificación/retrabajo.
- `RouteBStore` asegura persistencia y binding; no convierte `ACCEPTED_WITH_CONDITIONS` en aceptación de predecesora. La cadena B existente sigue requiriendo `ACCEPTED` exacto para construir la fase siguiente.
- La composición de servidor SCC aún no expone el resolvedor general ni el evento Copilot.

El código y las pruebas quedan sujetos a CI del HEAD resultante; no se afirma ejecución local.

## 14.2 Endurecimiento del resolvedor y lectura por scope (2026-12-28)

Se amplió `SQLiteRouteBStore` con `get_dossier_by_scope(project_id, request_id, stage)` y `list_reviews_for_dossier(dossier_id)`. La búsqueda por scope exige exactamente un dossier; si hay varias versiones para el mismo scope/stage, falla y exige selección explícita por digest/ID. No elige silenciosamente el último registro.

`resolve_approved_route_b_stage()` ahora valida la decisión mediante `SQLiteGovernanceStore.authorize_transition()` sobre el binding exacto. Esto evita exigir un rol adicional de auditoría para un principal humano que ya tiene permiso de transición; la autorización sigue comprobando proyecto, solicitud, ruta, stage, digest, estado APPROVED y la integridad del registro.

Se añadieron pruebas de lectura exacta por scope, ambigüedad de versiones, enumeración de reviews y resolución con principal humano que solo posee `scc.governance.transition`.

**CI:** el run `52274423211` corresponde al HEAD anterior `5a38fad22b394b3c48bd2396592b4a18a260baf6`; no valida los cambios posteriores. La ejecución del HEAD actual debe consultarse por SHA exacto.

### 14.3 CI feedback and correction (2026-12-28)

El run `52274564087` ejecutó `opc_agents` sobre el merge ref del PR que incorporaba el HEAD `38560e91e5efb68eedb2e0f5417d826ed38fe58b`. Resultado de ese job: 484 passed, 1 skipped, 2 failed. Ambos fallos estaban en las pruebas nuevas de Ruta B, no en validadores preexistentes: (1) la prueba de inmutabilidad alteraba el dossier sin recalcular su digest, por lo que el verificador rechazaba antes de alcanzar el conflicto de ID; se corrigió generando un segundo dossier válido con distinto contenido. (2) la prueba de fail-closed utilizaba credencial y decision_id incorrectos, por lo que fallaba en autorización antes de alcanzar la ausencia de store; se corrigió usando el principal y la decisión exactos. Cambios publicados en `a4cf1632fd3c2a88a860fa17b30be939534131c2`. No hay todavía run asociado a ese SHA, por lo que la corrección no está validada por CI.

### 14.4 Auditoría de cobertura real Route A y comportamiento de advance (2026-12-28)

La composición `build_route_a_lifecycle_service()` crea `SQLitePreinvestmentStore`, `SQLiteBlueprintStore`, `SQLiteFeasibilityStore` y `SQLiteRouteAPrefeasibilityStore` con la ruta de base de datos expuesta por `SQLiteGovernanceStore`; la factoría rechaza `:memory:`. El constructor valida además la identidad de base de datos de cada store inyectado.

La cobertura encontrada en `LifecycleGovernanceService` es específica y desigual: existen persistencia/binding/recuperación explícitos para A2 (preinvestment), A3 (prefeasibility y blueprint en sus contratos distintos) y A4 (feasibility). Los slots históricos A5-A10 usan `verify_stage_delivery_dossier` y `verify_stage_delivery_review`, pero la factoría Route A no compone un store de delivery y el servicio no expone para esos slots métodos específicos de persistencia/binding/recuperación. A1 tampoco dispone en esta composición de un store de dossier/review equivalente; el store de intake no debe confundirse con evidencia de revisión aprobada.

La lectura de `advance()` confirma que el único branch que persiste dossier/review y crea binding tras `commit_transition()` es Route B. Route A y Route C no reciben ese tratamiento genérico en `advance()`. C tiene su flujo explícito de `SQLiteRouteCStore` y sus métodos de binding/resolución; por tanto, no concluir ausencia de persistencia C, sino que `advance()` no es el mecanismo de persistencia de C.

**Consecuencia:** la transición del ledger por sí sola no permite reconstruir evidencia Route A. Antes de una interfaz común hay que inventariar los stores de dominio A y confirmar cuáles cubren realmente A1-A12, incluidas las fases que reutilizan contratos históricos A5-A10. No añadir un `RouteADeliveryStore` ni una tabla nueva hasta revisar si `delivery_lifecycle.py`, `design_package` u otros módulos ya ofrecen persistencia canónica reutilizable. El resolvedor debe devolver `UNRESOLVED` ante ausencia de evidencia y jamás inferir aceptación por stage o timestamp.

**CI actualizado:** run `52274743449` para HEAD `c9881b2d3501fe6d0c11545fea0d6352b62734d7`: `opc_agents` SUCCESS, `scc_governance` SUCCESS, `scc-container` SUCCESS; `cayu-app` seguía IN_PROGRESS en la última consulta. Este run no cubre cambios posteriores a ese HEAD.

### 14.5 Corrección de cardinalidad contractual Route A A1-A12 (2026-12-28)

Se corrige el catálogo de LifecycleGovernanceService: ahora exige exactamente doce slots contractuales A1-A12, alineados con las doce fases canónicas de Route A. A1-A10 conservan sus verificadores dossier/review y sus decisiones aceptadas actuales. A11 y A12 se registran como slots especializados (SCC_EXECUTION_AUTHORIZATION e INDEPENDENT_VERIFICATION_ACCEPTANCE).

Los slots especializados no aceptan dossiers/reviews genéricos: advance() los rechaza expresamente. A11 debe pasar por la puerta SCC que comprueba Snapshot y autorización exactos; A12 por la finalización que verifica ejecución, QCID independiente y aceptación humana separada. Así la cardinalidad es doce sin crear una vía de bypass ni simular validación.

Se añadieron pruebas para la cardinalidad exacta y para impedir que A11/A12 utilicen advance() genérico. La corrección del test multiproceso de SpecificationBundle también ajusta la expectativa: tras la manipulación intencional del proceso 2, el proceso 3 debe rechazar el replay y la fila debe permanecer única y alterada, no restaurarse mágicamente al payload original.

## 14.6 Vinculación de evidencia canónica Route A al request exacto (2026-12-28)

La revisión de la frontera entre design_phase_evidence y route_a_phase_records detectó una asimetría de scope: el ledger canónico identifica cada fase por project_id + request_id + phase_id, mientras que design_phase_evidence identifica el registro por project_id + route + phase. Sin un vínculo explícito dentro del payload, una evidencia de otra solicitud del mismo proyecto podía ser presentada al ledger con un request_id distinto.

Se endureció la frontera sin añadir columnas, tablas ni almacenes paralelos:

- DesignStandardStore.record_phase() exige request_id dentro de la evidencia para todas las fases de Route A. El valor forma parte del JSON canónico y de su SHA-256.
- SQLiteRouteALedger.accept_design_phase() recupera el payload, comprueba que su request_id coincide con el de la fase canónica y recalcula el digest del contenido persistido antes de aceptar.
- El coordinador A12 incluye request_id en la evidencia de fase que persiste después del readback de aceptación.
- A11 ya conserva request_id en su evidencia canónica.
- Las pruebas incorporan rechazo de replay entre solicitudes y rechazo de contenido alterado sin digest correspondiente.

La clave de persistencia existente de DesignStandard continúa siendo por proyecto/ruta/fase; por ello no se declara que el sistema admita múltiples revisiones simultáneas de evidencia de fase para el mismo proyecto. La política existente de revisión de proyecto se mantiene; el nuevo control impide reutilizar silenciosamente esa evidencia para otro request_id.

**Estado de validación:** cambios de código y pruebas publicados en el HEAD 3d779901a6c7fe1c32643478a05e9113705717ed. El workflow 52277997503 estaba QUEUED al registrar esta nota. No se declara validación CI hasta que el workflow termine sobre el SHA exacto. El resolvedor global A/B/C continúa pendiente y no se habilita COPILOT_QUERY_REQUESTED.


### 14.7 Correcciones posteriores al primer CI del binding request-scoped (2026-12-28)

El primer CI del HEAD 3d779901a6c7fe1c32643478a05e9113705717ed detectó dos problemas concretos:

1. El import local de json dentro de accept_design_phase() convertía json en variable local de toda la función y provocaba UnboundLocalError antes de la lectura de evidencia. Se movió al ámbito del módulo.
2. El test de recuperación A12 todavía generaba evidencia de fase sin request_id. Se actualizó el fixture para persistir el request exacto tanto en A11 como en A12.

La ejecución reportó 19 fallos en scc_governance (848 passed y 48 subtests passed); 18 procedían del primer problema de import y uno del fixture A12. No se atribuyen fallos al código de producción fuera de esas causas observadas.

Correcciones publicadas en 8b3bb15c0a478400e2581edafd7a88f464038d68 y ad71e0fbe852920337069d1e53f60485747a1d57. Nuevo workflow PR 52278280304 asociado al HEAD ad71e0fbe852920337069d1e53f60485747a1d57: en ejecución al registrar esta actualización. El job opc_agents ya aparece SUCCESS; los otros tres jobs siguen en ejecución. No declarar CI completo hasta 4/4.


### 14.8 Cierre de regresiones de binding Route A y estado de CI (2026-12-28)

El segundo CI sobre 97adf0eacfb252b43c15f86e705641fd18748cde dejó un único fallo: la prueba de secuencia A2 esperaba alcanzar el guard de predecesora, pero su fixture entregaba un digest deliberadamente incorrecto. Se corrigió para pasar el digest real del payload persistido y mantener el objetivo de la prueba en la secuencia A1→A2.

El CI siguiente corresponde al HEAD c5b3f907eba083464c0d91254a93f428703c81a9 (run push 52278637108). Resultados observados:
- scc_governance: SUCCESS, 867 passed y 48 subtests passed.
- opc_agents: SUCCESS, 489 passed, 1 skipped; adaptadores en cayu-app: 18 passed.
- scc-container: SUCCESS.
- cayu-app: IN_PROGRESS en la última consulta.

Por tanto, el incremento de código Route A está verde en las tres suites terminadas, pero todavía no existe 4/4 para el HEAD c5b3f907. No se debe declarar CI completo hasta que cayu-app finalice.

La evidencia histórica A1-A10 que no contenga request_id no se migrará automáticamente ni se elevará a ACCEPTED: debe quedar sin verificar y pasar por una reconstrucción gobernada. No se debe inventar request_id retrospectivamente.


### 14.9 Inventario de evidencia canónica Route A A1-A12 y brechas de correlación (2026-12-28)

Se completó la inspección estática solicitada en las páginas 98-99 del expediente 74 sobre el HEAD e56539772e6ee67c0fa367c3270493d61a3e40cb. Esta sección distingue evidencia existente de un vínculo de aceptación que el código realmente verifica.

| Fase canónica | Fuente durable observada | Control que hoy aplica el ledger A | Resultado de auditoría |
|---|---|---|---|
| A1 Recepción | ProjectIntakeStore + DesignStandardStore phase 0 | A1 exige evidencia DesignStandard READY, request_id y digest íntegro | Existe persistencia en dos fuentes; el ledger no consulta intake para probar que el mismo intake originó esa evidencia. |
| A2 Discovery | DesignStandard phase 1; contrato histórico preliminary study | READY, request_id, digest e independencia del actor | Evidencia durable; falta binding explícito en el ledger entre DesignStandard y el dossier/review histórico A1. |
| A3 Prefactibilidad | DesignStandard phase 2; SQLitePreinvestmentStore y SQLiteRouteAPrefeasibilityStore | READY, request_id, digest e independencia del actor | Stores de dominio existentes; el ledger no comprueba el dossier/review y binding exactos de ambos stores al aceptar A3. |
| A4 Factibilidad | DesignStandard phase 3; SQLiteFeasibilityStore | READY, request_id, digest e independencia del actor | Store de dominio existente; falta el join de aceptación desde ledger al dossier/review/binding exactos. |
| A5 Decisión SCC | DesignStandard phase 4 y SQLiteGovernanceStore de decisiones/transiciones | Evidencia READY, request_id, digest e independencia del actor | La evidencia contiene decision_ref/decision/rationale; accept_design_phase no recupera ni coteja la decisión SCC real por ID, scope y digest. Brecha abierta. |
| A6 Definición | DesignStandard phase 5; ProductBlueprintStore como fuente de requisitos/blueprint | READY, request_id y digest | Existe evidencia y store de blueprint; falta demostrar el binding exacto de blueprint/review al registro canónico A6. |
| A7 UX/UI/arquitectura | DesignStandard phase 6; ProductBlueprintStore y artefactos de diseño | READY, request_id y digest | Existe evidencia de diseño; falta resolver referencias de artefactos/reviews contra el digest exacto aceptado. |
| A8 Seguridad/integración/pruebas | DesignStandard phase 7 | Además exige threat model, integration contracts, test strategy, clasificación de datos, controles, privacidad, failure modes y observabilidad no vacíos | Validador específico presente; falta correlación de cada referencia con artefactos verificables, no solo campos presentes. |
| A9 Revisión formal | DesignStandard phase 8 + design_reviews | Exige review_id persistido, mismo project_id, route A y decisión APPROVED | Binding parcial real; la lectura del review no comprueba request_id ni digest de la revisión contra el digest de evidencia A9. |
| A10 Baseline | DesignStandard phase 9 + design_snapshots | Recalcula digest del manifest y comprueba phase_evidence["9"] contra digest/evidence A10 | Binding al Snapshot frozen presente; la selección de Snapshot usa última revisión por proyecto/ruta, no un snapshot_id declarado en la evidencia. Requiere comprobar ambigüedad y request exacto en el manifest. |
| A11 Autorización | ProjectContextSnapshotStore + ExecutionGovernanceStore + route_a_a11 | Verifica A1-A10 aceptadas, Snapshot del mismo proyecto/request, digest y autorización exactos | Gate especializado implementado; no usa advance() genérico. |
| A12 Verificación/aceptación | DesignStandardStore verification/acceptance + QCID + route_a_a12 | Exige verificación persistida, Snapshot/digest, autorización/intent y aceptación humana separada | Gate especializado implementado; la cobertura integral depende de receipt/readback/workload identity y E2E del mismo HEAD. |

**Conclusión de inventario:** no falta un único store genérico para A5-A10: existe DesignStandardStore para evidencia canónica, delivery_lifecycle.py para contratos de entrega, y stores específicos de dominio para preinversión, blueprint, factibilidad y prefactibilidad. Lo que falta es la correlación verificable y uniforme entre esas fuentes, sus reviews/bindings, la decisión SCC y route_a_phase_records. No crear RouteADeliveryStore ni otra tabla de progreso para resolver una brecha de joins.

**Límite del ledger:** SQLiteRouteALedger.accept_design_phase() verifica evidencia DesignStandard A1-A10 por proyecto/ruta/índice, request_id, digest recalculado y separación de actor. Tiene validaciones adicionales para A8, A9 y A10. No recupera todavía de forma uniforme los stores de dominio para A1-A7 ni prueba el decision_id SCC real de A5. El hecho de que el método acepte A1-A10 no demuestra por sí solo que todos los vínculos contractuales de cada fase estén cerrados.

**Siguiente implementación:** construir un adaptador read-only de correlación sobre stores existentes, comenzando por A1-A4 y A5, con rechazo de cero/múltiples candidatos, request cruzado, digest distinto, review sin binding, decisión no aprobada, replanificación y evidencia histórica incompleta. Después extender A6-A10, y solo entonces usar la misma interfaz para B/C y el resolvedor de progreso. Mantener current_route_phase_id como UNRESOLVED cuando no exista evidencia completa.
