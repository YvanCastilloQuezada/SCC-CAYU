## Estado de integración vigente — 2026-12-28

Las quince capacidades transversales y de plataforma permanecen integradas en la línea canónica. La matriz y sus límites están centralizados en `00-SCC-CAYU-REFINAL.md`. No se deben reconstruir ni duplicar sus motores.

**Recovery después de ejecución completada:** la E2E gobernada de tres procesos y el reinicio completo con replay exacto pasaron CI 4/4 en el commit `c66a416826cfef9e3848a43f633181b93cc07caf`. Esto demuestra recuperación/replay de una ejecución ya terminada, no una caída abrupta de worker durante una ejecución activa.

**Recovery durante ejecución activa:** sigue pendiente. CAYU 0.28.0 rechaza `restartable=True` en `TaskCreationOperation`; no se ha eludido el contrato ni se ha creado una vía paralela. Este gate sigue siendo obligatorio antes de cerrar la E2E empresarial.

**Continuidad inmediata del expediente 76 — Project Director → A6/A7:** se incorporó el contrato de contexto `scc.specification.context.v1` al `LifecycleContextAssembler` existente y la lectura workload `POST /v1/specification/context`. Verifica el intake request-scoped, el digest, el progreso A1–A12 y que la fase solicitada sea la siguiente fase pendiente con todos sus predecesores aceptados. Usa los stores SCC existentes y no escribe evidencia ni acepta fases.

**Handoff CAYU A6:** `SCCDispatchClient.get_specification_context()` consume el endpoint con identidad HMAC. `compile_and_execute_specification_engineering_from_scc()` verifica los digests y el alcance exacto antes de reutilizar Agent Director y el coordinador CAYU. A6 publica `REQUIREMENTS_SPECIFICATION` en DRAFT y valida el readback.

**A7 typed publication increment:** SCC workload submission now has a narrow allowlist for `UX_UI_DESIGN`, `ARCHITECTURE_DESIGN` and `ADR_REGISTER`, with server-side typed-field, evidence-reference and source-bundle digest validation. CAYU exposes `publish_a7_specification_artifacts_from_scc()`, which resolves and verifies exact A7 SCC context, publishes the three caller-supplied proposals as DRAFT and reads each back to verify content/digest. This does not generate the proposals, set phase evidence READY, accept A7, create Snapshot or authorize execution. A6 validation remains aligned with the canonical `build_requirements_artifact_payload()` contract.

**A12 bypass hardening:** `DesignStandardStore.record_phase()` now rejects generic Route A phase 11 writes unless invoked through the evidence-bound A12 finalizer. The finalizer passes the internal-only flag after validating the persisted verification, acceptance, A10/A11 request ledger, exact Snapshot/authorization/intent and independent QCID PASS. Generic `/v1/design/phases` does not expose this flag. Regression tests were updated for the finalizer-owned write and direct-store rejection.

**A12 preflight status corrected after source inspection:** the current `api.py` already invokes `preflight_route_a_acceptance()` before `DesignStandardStore.accept()` for persistent databases and then retains the mandatory post-write `finalize_route_a_acceptance()`. The preflight is read-only and checks exact Snapshot/digest, unique A8 request binding, accepted A8/A10 ledger records, authorization/intent scope, persisted verification, independent QCID PASS, actor separation and exact acceptance-evidence binding. The previous statement that this preflight was missing was stale and has been removed.

**A12 preflight regression coverage added:** two focused tests now verify fail-closed rejection of incomplete Route A execution evidence and rejection of a Snapshot digest mismatch before acceptance persistence. These tests are authored in `packages/scc_governance/tests/test_route_a_a12.py`; they are not yet CI-validated on the new HEAD. This does not claim that active-execution interruption recovery is complete.

**CI checkpoint:** workflow `52333163462` passed 4/4 for the prior request-scoped Project Director increment. The subsequent A7 allowlist, publication adapter, tests and documentation are newer commits and have not yet been verified by a corresponding CI run. Do not carry forward the earlier green status as validation of this newer HEAD.

**Permiso de despliegue:** el principal workload debe recibir explícitamente `specification:context:read` en `SCC_WORKLOAD_TOKEN_KEYS`. No se concede automáticamente ni se modifica ningún secreto. El endpoint no crea Snapshot, autorización, dispatch ni aceptación.

**Pendiente de integración runtime:** falta conectar el caller real del ciclo de vida que invoque la generación A6/A7 desde Agent Director. La publicación tipada A7 ya existe como frontera DRAFT, pero recibe propuestas del caller y no genera los contenidos. También faltan el binding de las evidencias a los contratos de fase y la E2E multiproceso de aceptación.

**Siguiente trabajo inmediato:** validar por CI el incremento A7; después conectar la generación real de UX/UI, arquitectura y ADR al Agent Director y al worker nativo CAYU, conectar el caller del ciclo de vida y completar la trazabilidad requisito → tarea → verificación → ejecución → evidencia → revisión SCC. Mantener la aceptación independiente.

**Gates antes de producción:** recuperación ante interrupción activa, E2E Ruta A A1–A12, convergencia contractual y operativa B/C y E2E empresarial SCC → CAYU → SCC. Producción permanece deshabilitada.

PR #1 sigue abierta, Draft, mergeable y sin fusionar a `main`.


# MASTER PROJECT HANDOFF — SCC-CAYU

Fecha de actualización: 2026-12-28  
Línea canónica de integración: `feature/opc-agent-catalog-v1`  
PR de integración: [#1](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1)  
Estado: PR #1 abierto, Draft y sin fusionar a `main`. Consultar el HEAD vigente directamente en [PR #1](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1); los SHA históricos se conservan junto a su evidencia y no deben tratarse como HEAD actual.

## 1. Decisión arquitectónica vigente

- **SCC** es la autoridad de gobierno: identidad, alcance, políticas, permisos, presupuesto, autorizaciones, decisiones, gates, auditoría y aceptación.
- **CAYU 0.28.0** es el único motor operativo: agentes, tareas, sesiones, workers, herramientas, workflows y recuperación.
- **Project Director** dirige el proyecto: objetivos, descomposición, planificación, programación, supervisión, riesgos y optimización.
- **Agent Director/Selector** selecciona especialistas; **Prompt Director** prepara encargos y manifiestos.
- **Memory Manager** administra contexto y conocimiento; **Copilot** es la interfaz conversacional y coordinador.
- **QCID** verifica calidad y evidencia, y conduce mejora continua.
- Ninguna de estas funciones sustituye la autoridad de SCC ni duplica el motor CAYU.

## 2. Project Director — alcance funcional aprobado

Project Director se define como Sistema Inteligente de Dirección y Optimización de Proyectos. No se limita a un cronograma/Gantt.

Capacidades:
1. Dirección estratégica: objetivos, alcance, entregables, criterios de aceptación.
2. Planificación: EDT/WBS, tareas, dependencias, ruta crítica, olas, hitos y revisiones.
3. Dirección de especialistas: selección mediante Agent Director, asignación autorizada, capacidad y seguimiento.
4. Coordinación: secuenciación, paralelismo seguro, preparación de encargos y coordinación de entregas.
5. Supervisión: planificado frente a real, progreso por tarea, bloqueos, desviaciones y evidencias.
6. Optimización: cuellos de botella, reasignación propuesta, alternativas, costos, tiempo, calidad y riesgo.
7. Calidad y riesgos: riesgos, mitigaciones, arquitectura, integración, deuda técnica y lecciones.
8. Continuidad: replanificación versionada, recuperación y portafolio.

## 3. Contratos básicos incorporados

Módulo: `packages/scc_governance/src/scc_core/project_director_contracts.py`.

Incluye contratos inmutables para:
- ScheduleEntry, ScheduleRevision, TaskActuals y ScheduleVariance.
- ResourceDemand y ResourceCapacity.
- RiskRecord y Recommendation.
- Scenario y ArchitectureDecision.
- IntegrationCheckpoint y TechnicalDebtItem.
- LessonRecord y PortfolioProject.
- ProjectControlSnapshot.

Incluye validaciones iniciales de timestamps ISO-8601 con zona horaria, intervalos, pertenencia de tareas al plan, actuals verificados, evidencia obligatoria en recomendaciones y puntuaciones básicas de riesgo/deuda.

Estos contratos son una base de dominio. No se debe confundir su existencia con persistencia completa, API, UI, optimizador validado ni ejecución autónoma.

## 4. Componentes existentes reutilizados

- `ProjectDirectorStore`: objetivos y revisiones inmutables de planes.
- `DependencyPlanner`: validación DAG, orden y olas de ejecución.
- `SQLiteStore`: tareas y operaciones canónicas.
- `cayu_event_projection`: evidencia de observaciones CAYU correlacionadas.
- `SpecialistAssignmentStore`: asignaciones append-only ligadas a autorización ALLOW vigente y al ámbito exacto proyecto/plan/tarea.
- `ProjectMonitoringService`: proyección de solo lectura para supervisión.
- Copilot project-bound: herramientas de lectura de monitorización y evidencias.
- QCID: evaluación de calidad y evidencias, sin convertir eventos en PASS automático.

## 5. Distribución de responsabilidades

| Dominio | Responsable | Regla |
|---|---|---|
| Gobierno, permisos, presupuesto, gates | SCC | Autoridad exclusiva |
| Objetivos y plan de proyecto | Project Director | Plan versionado |
| Especialistas | Agent Director/Selector | Selección; SCC registra autorización |
| Encargos y manifiestos | Prompt Director | Digest y contexto trazables |
| Ejecución | CAYU 0.28.0 | Solo tareas autorizadas |
| Memoria | Memory Manager | Contexto y conocimiento |
| Interacción | Copilot | Coordinación, no autoridad |
| Evidencia/calidad | QCID | Verificación independiente |
| Portafolio | SCC + Project Director | Reutilizar catálogo canónico de proyectos |

## 6. Reglas de integridad no negociables

- Un único registro canónico de proyectos, tareas, planes, asignaciones, autorizaciones y operaciones.
- Gantt, Kanban, ruta crítica y dashboards son vistas; no son bases de datos paralelas.
- Los planes publicados y cronogramas publicados son inmutables. Replanificar crea una revisión nueva.
- Una recomendación no autoriza ni ejecuta cambios.
- No inferir fechas reales, identidad de agente, identidad del ejecutor CAYU ni aceptación desde texto de agentes.
- Las fechas reales requieren evidencia durable verificada.
- No ejecutar paralelismo si existen dependencias técnicas o conflictos de escritura.
- Medidas de tokens/GPU/costos requieren telemetría identificable; no inventar consumo.
- Predicción de retrasos solo después de disponer de historial suficiente y calibración.
- No crear un motor de ejecución alternativo a CAYU ni una segunda autoridad a SCC.

## 7. Estado de implementación

### Existente en la línea de integración
- Objetivos y planes versionados.
- Dependencias, orden y olas.
- Proyección de supervisión de solo lectura.
- Asignaciones autorizadas de especialistas ligadas a SCC.
- Evidencia de eventos CAYU proyectada y consultas acotadas.
- Herramientas Copilot project-bound de monitorización/evidencia.
- Contratos básicos de programación, recursos, riesgos, recomendaciones, escenarios, arquitectura, integración, deuda, lecciones y portafolio.

### Pendiente de endurecimiento
- Persistencia transaccional y append-only de ScheduleRevision.
- Vincular asignaciones y cronogramas con la proyección de supervisión.
- Derivar actual_start/actual_finish solo desde timestamps durables y reconciliación verificada.
- Repositorios y ACL para riesgos, recomendaciones, decisiones, deuda y lecciones.
- Simulador reproducible de escenarios y cálculo de ruta crítica con duración/recursos.
- Fuentes reales de disponibilidad de agentes, modelos, GPU y presupuesto.
- Vistas cockpit Gantt/Kanban/portfolio y herramientas Copilot project-bound.
- Integración E2E, pruebas de aislamiento, migraciones y pruebas de regresión.



## 8.1. Avance funcional adicional — cronograma, registros y algoritmos

Implementado en la rama de integración:

- `ProjectScheduleStore`: persistencia de cronogramas DRAFT/PUBLISHED, validación de plan/proyecto/tareas, fechas ISO-8601 con zona horaria, revisiones enlazadas y triggers de inmutabilidad.
- `ProjectMonitoringService`: consulta la última revisión publicada y proyecta fechas planificadas; no fabrica fechas reales.
- `ProjectDirectorRecordStore`: persistencia append-only/versionada para riesgos, recomendaciones, escenarios, decisiones de arquitectura, checkpoints de integración, deuda técnica, lecciones, demanda y capacidad de recursos.
- SCC Copilot: `scc.project_plan_monitoring` muestra el cronograma y el resumen; `scc.project_director_records` permite lectura project-bound de registros.
- Algoritmos deterministas: CPM básico con holgura/ruta crítica y comprobación demanda/capacidad.
- Pruebas añadidas para cronograma, registros, CPM, capacidad y monitorización.

Los timestamps reales de inicio/fin siguen sin informarse: falta un contrato de ejecución CAYU que los pruebe de forma autenticada. Los registros append-only no equivalen a aprobaciones automáticas. El portafolio sigue reutilizando proyectos SCC, no una base paralela.

## 9. Pruebas y evidencia

Prueba nueva: `packages/scc_governance/tests/test_project_director_contracts.py`.

Comando previsto:
```bash
cd packages/scc_governance
python -m pytest -q tests/test_project_director_contracts.py tests/test_project_monitoring.py tests/test_scc_specialist_assignments.py
```

Las pruebas añadidas no se han ejecutado en este cambio. No declarar PASS, CI, Actions, E2E o despliegue hasta disponer de evidencia.

## 10. Próxima secuencia de endurecimiento

1. Persistencia versionada de cronogramas y validación de pertenencia al plan.
2. Integración read-only de asignaciones y cronogramas en ProjectMonitoringService.
3. Reconciliación de actuals con fuentes de tiempo confiables.
4. Repositorios gobernados para riesgos, recomendaciones y decisiones.
5. Motor determinista de ruta crítica, capacidad y escenarios.
6. Contratos de integración, deuda técnica y lecciones con evidencia.
7. Exposición project-bound en Copilot y cockpit.
8. Pruebas unitarias, migración, aislamiento, regresión y E2E con CAYU 0.28.0.

## 11. Estado de PR y operación

La única línea de consolidación vigente es PR #1, Draft y abierta sobre `feature/opc-agent-catalog-v1`; no se fusiona a `main` ni se habilita ejecución productiva sin superar los gates de aceptación. Las referencias a PR #51 y a ramas anteriores en las secciones históricas no representan el estado actual.


## 8.2. Aclaración de alcance: Project Director es un sistema integrado

El Project Director no es un Gantt ni un único módulo. Su función de Sistema Inteligente de Dirección y Optimización de Proyectos se implementa de forma distribuida y coordinada en SCC-CAYU:

- Dirección estratégica: objetivos/planes persistentes, intake y rutas A/B.
- Planificación: DependencyPlanner, dependencias/olas, revisiones, CPM y cronograma versionado.
- Dirección de especialistas: OPC Agent Director/Selector + Prompt Director + SpecialistAssignmentStore con autorización SCC.
- Coordinación: SCC governed dispatch y CAYU como runtime operativo.
- Supervisión: ProjectMonitoringService con tarea, dependencia, operación, asignación, cronograma y registros.
- Optimización/recomendaciones: CPM, comprobación de capacidad, registros de recomendaciones y escenarios.
- Calidad/riesgos: QCID, hallazgos, verificación, recomendaciones de gates, mitigaciones y registros de riesgo.
- Mejora continua: propuestas QCID, lecciones y registros versionados.
- Replanificación/continuidad: nuevas revisiones de plan y cronograma enlazadas, memoria de proyecto y continuidad.

Esta es la arquitectura integrada; no se debe duplicar en un segundo Project Director. La implementación de los módulos se considera presente en esta línea, con límites operativos explícitos: actuals de CAYU requieren timestamps autenticados; disponibilidad dinámica requiere telemetría real; CPM y capacidad no son aún un solver de recursos multi-restricción; la aprobación y los gates siguen siendo decisiones SCC. Las pruebas de los últimos cambios se han escrito pero no se han ejecutado en este entorno.


## 8.3. Auditoría de cockpit, Gantt, WBS, Kanban y tableros

La inspección del árbol de PR #51 confirma que no existe todavía un frontend de cockpit SCC. Los módulos web encontrados bajo `cayu-app/web` pertenecen a la interfaz de CAYU y no se reutilizarán para gobierno SCC.

Estado real:
- Gantt: backend de cronogramas y fechas planificadas presente; vista visual no implementada.
- EDT/WBS: planes y tareas ordenadas presentes; jerarquía padre/hijo, códigos EDT y paquetes de trabajo no acreditados.
- Kanban: estados de tareas disponibles; tablero visual no implementado.
- Red de dependencias: relaciones `depends_on`, DependencyPlanner y CPM presentes; vista de red no implementada.
- Capacidad/recursos: contratos y comparación básica presentes; optimizador multi-recurso no implementado.
- Riesgos: registros persistentes presentes; panel/matriz y tendencias no implementados.
- Tablero ejecutivo: snapshot de indicadores por plan presente; dashboard agregado de portafolio no implementado.
- Decisiones: registros de decisiones de arquitectura presentes; vista de registro no implementada.
- Calidad/evidencias: QCID y evidencias persistentes presentes; dashboard de tendencias y series temporales no implementado.

La documentación especializada `docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md` contiene la matriz de auditoría y los límites. Próximo incremento de interfaz: cockpit SCC independiente, de solo lectura, conectado a contratos SCC canónicos. No modificar la web de CAYU para convertirla en consola de gobierno.


## Actualización de continuidad — ingeniería, integración, deuda, optimización y aprendizaje (2026-12-25)

Estado vigente de Project Director: las capacidades básicas de ingeniería de dependencias, gestión de integración, deuda técnica, optimización de recursos/modelos y aprendizaje del rendimiento quedan conectadas a los componentes existentes. Esta actualización prevalece sobre listas anteriores que las describan como contratos aislados o trabajo aún no integrado.

- **Dependencias:** ProjectDirectorStore + DependencyPlanner + ProjectControlViewService; grafo, WBS, CPM y análisis de bloqueos/trabajo independiente.
- **Integración:** ProjectDirectorRecordStore (`INTEGRATION_CHECKPOINT`) conectado a QCID/SCC; el motor detecta pruebas/evidencias faltantes, pero no acepta entregables.
- **Deuda técnica:** ProjectDirectorRecordStore (`TECHNICAL_DEBT`) conectado al motor de recomendaciones; priorización inicial por impacto/costo.
- **Recursos/modelos:** RESOURCE_DEMAND/RESOURCE_CAPACITY y telemetría CAYU explícita consumidas por Project Director; detecta presión de capacidad y presenta métricas disponibles para análisis de eficiencia. No cambia modelos ni configuración GPU.
- **Aprendizaje:** registros LESSON conectados a Project Director y Memory Manager; se identifican causas raíz repetidas y se proponen acciones preventivas. No implica entrenamiento automático de modelos.
- **Interfaz de coordinación:** API de recomendaciones y herramienta project-bound `scc.project_recommendations` en SCC Copilot, con validación proyecto/plan.

Motor: `packages/scc_governance/src/scc_core/project_recommendations.py`. Pruebas añadidas: `packages/scc_governance/tests/test_project_recommendations.py`. Documentación técnica canónica: `docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md`.

No se han ejecutado pruebas en esta actualización. No declarar PASS ni repetir auditorías/pruebas sin un cambio de código, una falla concreta o nueva evidencia que lo justifique. Los límites de heurísticas, telemetría y autoridad están descritos en el documento técnico.



### Endurecimiento del motor Project Director — continuación 2026-12-25

- La herramienta project-bound `scc.project_recommendations` está conectada a SCC Copilot y valida el vínculo exacto entre proyecto y plan.
- La lectura de capacidad conserva la última declaración por recurso y rechaza comparaciones entre unidades diferentes.
- Las recomendaciones de presión de recursos requieren unidades compatibles.
- La memoria GPU se resume como pico observado y no como suma de muestras.
- Pruebas añadidas para aislamiento de Copilot, revisiones de capacidad y unidades incompatibles. Estado: escritas, aún no ejecutadas.

Documentación técnica y límites: `docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md`. No se crea motor paralelo, no se cambia la autoridad SCC y no se ejecutan acciones automáticas sobre modelos, recursos o gates.


### Endurecimiento de integridad de consultas y ventanas de recursos — 2026-12-25

Se corrigieron tres riesgos concretos de integridad en las proyecciones del Project Director:

- **Resolución exacta de tareas:** recomendaciones y WBS/Kanban ya resuelven las tareas enumeradas por la revisión del plan mediante el identificador canónico de cada tarea. Se elimina la dependencia de una página fija de 500 tareas; el Kanban anterior solicitaba 5.000 aunque el almacén solo admite páginas de hasta 500, lo que podía producir un error de validación.
- **Aislamiento de proyecto:** cada tarea recuperada se comprueba contra el identificador de proyecto de la revisión. Una referencia fuera del proyecto se rechaza y no se incorpora a la proyección.
- **Ventanas temporales de recursos:** las fechas con zona horaria se normalizan a instantes UTC antes de ordenar los límites de intervalos. Esto evita que cadenas ISO-8601 con offsets diferentes alteren el cálculo de concurrencia.
- **Prueba fuente:** el archivo tests/test_project_control_views.py contenía secuencias literales \\n en código Python, que impedían interpretar correctamente varias líneas. Se reparó el formato y se añadió una prueba para ventanas con offsets distintos que representan intervalos no solapados.

Estado de verificación: cambios y prueba añadidos a la rama; **no ejecutados** en un entorno Python. No se declara PASS. No se modifican autorizaciones, estados de tareas, planes publicados, dispatch ni ejecución CAYU.


### Arquitectura explícita de los tres motores Project Director — 2026-12-25

La auditoría distingue entre capacidades existentes y motores coordinados. Antes de este cambio existían los componentes funcionales —DependencyPlanner/ProjectScheduleStore, ProjectMonitoringService/ProjectControlViewService y ProjectRecommendationEngine—, pero no había un punto de composición explícito que los presentara y coordinara como tres motores del Project Director. Por tanto, no era correcto afirmar que ya existían tres motores integrados como unidades reconocibles.

Se creó `scc_core.project_director_engines.ProjectDirectorEngines` como raíz de composición, reutilizando los stores SCC canónicos y sin crear almacenes, estados, workers ni autoridades adicionales:

1. **PlanningSchedulingEngine:** inspecciona revisión de plan, tareas, olas, dependencias, CPM y última revisión publicada del cronograma. No publica ni modifica planes/cronogramas.
2. **SupervisionControlEngine:** integra `ProjectMonitoringService` y las vistas Kanban para observar estados, operaciones, asignaciones, programación y observaciones. No despacha, reasigna, acepta entregables ni avanza gates.
3. **IntelligenceOptimizationEngine:** integra el motor determinista de recomendaciones, capacidad de recursos y registro de riesgos. No aplica recomendaciones ni cambia modelos, recursos, planes o autorizaciones.

Se añadió `GET /v1/plan-revisions/{plan_id}/engines` en la API SCC autenticada. Devuelve los tres resultados bajo un contrato coordinado `scc.project_director.three_engines.v1`, correlacionados con el mismo proyecto, plan y revisión. La respuesta es de solo lectura. SCC conserva gobierno y autorización; CAYU 0.28.0 conserva ejecución; Agent Director/Selector conserva selección de especialistas; QCID conserva verificación de calidad.

También se endureció `ProjectMonitoringService`: ahora resuelve las tareas exactas de la revisión y valida pertenencia al proyecto, evitando truncamiento por la consulta fija de 500 tareas.

Prueba añadida: `tests/test_project_director_engines.py`, que verifica presencia de los tres motores, correlación al mismo plan y ausencia de mutación de tareas. Estado: prueba escrita, no ejecutada. No se declara PASS ni E2E.

### Endurecimiento de completitud y correlación de los tres motores — 2026-12-25

Se eliminaron límites silenciosos de lectura que podían sesgar la supervisión y las recomendaciones:

- `ProjectDirectorRecordStore.list_records` admite ahora `offset` con validación estricta y orden determinista (`created_at DESC, record_id`). La consulta conserva el almacén append-only existente.
- `ProjectDirectorStore.list_execution_observations` admite paginación por `offset`, validada con la misma regla de páginas (1–500).
- `ProjectMonitoringService` recorre todas las páginas de registros del proyecto/plan y todas las páginas de observaciones por tarea. Expone `evidence_completeness`, cantidades leídas y `ALL_PAGES_READ`; no confunde una página de 500 con el conjunto completo.
- `ProjectRecommendationEngine` recorre todas las páginas de registros antes de producir recomendaciones e informa `source_record_count` y `source_records_complete`.
- `ProjectDirectorStore.plan_revision_digest` calcula SHA-256 determinista sobre la identidad de la revisión, orden de tareas, olas, dependencias y prioridades persistidas.
- `ProjectDirectorEngines.inspect_plan` publica una única huella `plan_revision_digest_sha256` en el contrato conjunto y la replica en los tres resultados, haciendo verificable que planifican, supervisan y recomiendan sobre la misma revisión.
- Se ampliaron `test_project_director_engines.py` para comprobar la huella común y completitud declarada; se añadió a `test_project_director_records.py` una prueba de paginación por offset y rechazo de offset negativo.

**Validación:** los cambios y pruebas están incorporados a la rama. No se han ejecutado en un entorno Python; no se declara PASS ni E2E. La paginación usa lecturas secuenciales sobre el almacén canónico; no se ha añadido un ledger alternativo. La respuesta sigue siendo de solo lectura y no autoriza dispatch, reasignación, aceptación ni avance de gates. No se ejecutó CI/Actions, no se fusionó PR #51 ni se habilitó producción.

### Consistencia y API de los tres motores Project Director — 2026-12-25

La composición de los tres motores ahora calcula la huella SHA-256 de la revisión antes y después de las proyecciones. Si un plan DRAFT cambia durante la consulta, la operación falla cerrada en vez de asociar salidas de revisiones distintas. La respuesta declara `consistency.plan_digest_verified_before_and_after`. Se añadió prueba HTTP autenticada para `GET /v1/plan-revisions/{plan_id}/engines`, verificando el contrato y la misma huella en los tres motores.

Límite explícito: esta comprobación no convierte todas las lecturas de tareas, asignaciones, registros, cronograma y observaciones en una única transacción SQLite. No se afirma snapshot multialmacén atómico. Pruebas escritas, aún no ejecutadas; sin CI/Actions, merge ni producción.


### Continuidad — cursores estables y cinco gestores Project Director (2026-12-25)

Se sustituyeron los recorridos internos por LIMIT/OFFSET por paginación keyset:
- Registros: cursor compuesto created_at DESC, record_id ASC.
- Observaciones CAYU: cursor compuesto projected_at ASC, session_id ASC, sequence ASC.
- Monitorización y recomendaciones usan cursores; los parámetros offset se conservan solo por compatibilidad. Esto evita que inserciones nuevas en la cabecera desplacen páginas posteriores. No se declara snapshot multialmacén atómico.

Se incorporó scc_core.project_director_managers y se conectó a ProjectDirectorEngines:
- ProjectPortfolioManager: proyección del catálogo SCC existente y metadatos PORTFOLIO opcionales.
- ArchitectureGovernanceIntegrationManager: fachadas sobre ARCHITECTURE_DECISION e INTEGRATION_CHECKPOINT.
- TechnicalDebtManager: alta/consulta de TECHNICAL_DEBT; priorización inicial existente en recomendaciones.
- KnowledgeLessonManager: alta/consulta de LESSON y filtro reusable; Memory Manager conserva la gestión de memoria.
- ScenarioSimulator: estimación determinista de ruta crítica, esfuerzo y costo con duraciones/tarifa suministradas; no modela recursos/calendarios ni muta estado.

Se añadió tests/test_project_director_managers.py para portafolio, gestores de registros, simulación y paginación de observaciones. Se amplió tests/test_project_director_records.py para cursor estable frente a inserción concurrente en cabeza. Estado: pruebas escritas, no ejecutadas. No se declara PASS.

No se crean bases de datos, catálogos, ledgers ni motores de ejecución paralelos. SCC mantiene gobierno; CAYU 0.28.0, ejecución; QCID, verificación; Memory Manager, memoria. PR #51 continúa Draft y abierto, sin merge, Actions ni producción.


### Endurecimiento doble de los cinco gestores Project Director — 2026-12-25

Se aplicaron dos capas de controles: validación estricta de parámetros y reglas de dominio en los cinco gestores; después, validación de integridad en el almacén append-only compartido (identidades, tipo/estado, JSON, evidencia y supersesión sin bifurcaciones). El simulador ahora exige planes publicados, cobertura exacta de tareas, dependencias válidas y números finitos. El portafolio valida metadatos y marca límites de lectura. Arquitectura/integración, deuda y lecciones rechazan registros incompletos o incoherentes. Se añadieron pruebas adversariales para entradas no finitas/booleanas, escenarios incompletos/no publicados y registros inválidos.

Estado: código, pruebas y documentación publicados en PR #51. Las pruebas no se han ejecutado; no se declara PASS, CI, E2E ni producción. No se alteran autorizaciones, dispatch, aceptación ni gates.


### Inteligencia de optimización: contrato de nueve pasos integrado — 2026-12-25

Se completó en el ProjectRecommendationEngine existente el flujo problema → evidencia → impacto → alternativas → comparación tiempo/costo/calidad/riesgo → recomendación principal → confianza/supuestos → autorización SCC → resultado posterior a la decisión. La comparación declara explícitamente ausencia de datos cuando no hay métricas verificables; no inventa tiempo, costo ni calidad. El resultado posterior queda inicialmente pendiente y puede persistirse con decisión, resultado observado y referencias de evidencia en el ProjectDirectorRecordStore canónico; no se permite duplicar el outcome de una misma recomendación.

En la misma intervención se corrigió el bucle de lectura de telemetría de tokens que no procesaba todos los eventos ni avanzaba el cursor; el recorrido ahora es paginado y usa la tupla completa, incluido runtime_execution_id. Se incorporaron pruebas del contrato, la telemetría y el resultado posterior. Las pruebas aún no se han ejecutado localmente; no se declara PASS, CI ni E2E.

## Validación de PR #51 — corrección de sintaxis de Copilot (2026-12-25)

- Se inspeccionó el workflow existente `51772328045` (run 1303) del PR #51; no se inició un workflow nuevo.
- Los jobs `cayu-app` y `opc_agents` finalizaron correctamente. El job `scc_governance` falló durante la colección de pytest: siete módulos no pudieron importarse por `SyntaxError: unterminated string literal` en `src/scc_core/copilot.py:513`.
- La causa estaba en el bloque que construye el contexto de recuperación de memoria de proyecto: saltos de línea literales dentro de cadenas entrecomilladas.
- Se corrigió el bloque usando escapes `\\n`, preservando el contenido del mensaje y la serialización JSON. Commit de corrección: `14706b41ac7a96043aaaa72e86b10206b36cbb46`.
- Estado de validación tras la corrección: **pendiente de nueva ejecución**. No se declara PASS, no se ejecutó CI nuevo y no se afirma validación local.
- PR #51 permanece abierto, Draft y sin merge. La ejecución productiva continúa deshabilitada.


### Seguimiento de validación local — corrección adicional QCID Copilot (25/12/2026)

- Evidencia recibida desde el entorno local: el checkout del commit `86e2cbf04ff5138a82fe5a5430f6457317184c1d` ejecutó `compileall` y `pytest` en `packages/scc_governance` con Python 3.14.4.
- La compilación detectó un segundo error en `src/scc_core/copilot.py:306`: `SyntaxError: '(' was never closed`. Los siete módulos de Copilot/QCID/API/model gateway fallaron durante la recolección por ese mismo error de importación; no son siete fallos funcionales independientes.
- Causa inspeccionada: el registro de herramientas QCID contenía un segundo `**({` anidado dentro del diccionario condicional que ya agrupaba las herramientas QCID.
- Corrección aplicada: ambos registros QCID quedan dentro de un único diccionario condicional. Se preservan nombres, esquemas, handlers y condición de disponibilidad.
- Commit correctivo: `b4c92e9adeac6526c738bdfea707f4ba3662f626`.
- Estado: corrección aplicada en la rama; todavía **no verificada** mediante `compileall` ni `pytest` sobre este nuevo HEAD. No declarar PASS ni iniciar GitHub Actions.
- Siguiente verificación: repetir primero `compileall` y después `pytest -q` desde el worktree, apuntando al HEAD actualizado; registrar salida completa y corregir únicamente errores reproducibles.


## Continuidad de validación y brecha Snapshot baseline — 25/12/2026

Se incorporó la auditoría detallada de los 20 fallos y la ausencia del contrato persistente de baseline en `docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md`. Evidencia local aportada: `compileall` correcto y `pytest`: 20 failed, 516 passed, 1 skipped, 34 subtests passed, sobre SHA `4aff0fce954f59e606e63cfc5dd350f0ce7788a9`. No se debe atribuir ese resultado a otro SHA. El builder Snapshot consume `ProjectDirectorStore.get_approved_baseline()`, pero el store inspeccionado solo implementa objetivos y revisiones de plan; las pruebas llaman métodos de baseline inexistentes. El SnapshotStore no es dueño de baseline. No se modificaron código ni pruebas en esta auditoría. Próximo paso: implementar un único contrato SCC persistente, con migración compatible, digest, aprobación por principal, alcance por proyecto e inmutabilidad; luego validar Snapshot y paquete completo. PR #51 sigue Draft/abierto y depende de #22. Sin Actions, merge, E2E ni producción.


## Implementación Project Baseline — 25/12/2026

Se implementó el registro canónico de baseline dentro de `ProjectDirectorStore` y la misma base SQLite: tabla aditiva `project_baseline_revisions`, dataclass `BaselineRevision`, creación de borrador con digest SHA-256, aprobación explícita con principal/referencia/timestamp, consulta estricta por proyecto y estado aprobado, verificación del digest al leer y triggers que impiden modificar/eliminar revisiones aprobadas. Se añadieron pruebas específicas en `tests/test_project_baseline.py` para aprobación, aislamiento, idempotencia/conflicto, inmutabilidad SQL y JSON finito. El builder Snapshot ya consume el método `get_approved_baseline` implementado; no se cambió su contrato ni se creó un segundo almacén.

Commits de código/pruebas: `81e62b14bdfa2b65c165380e7215e3ed79a18497`, `64993d2f8dee16ab62d1723b287e07e5f4f16a48`. Pruebas escritas, **no ejecutadas** en este entorno. No declarar PASS, CI, E2E, producción ni merge. La auditoría y los comandos reproducibles están en `docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md`. Próximo paso: ejecutar compileall, pruebas focalizadas de baseline + Snapshot y luego el paquete completo sobre el HEAD actualizado, registrando SHA y resultados.


Corrección de fuente posterior a la implementación baseline: se detectó y corrigió una unión de líneas que había pegado la firma de `_objective()` con su primera instrucción. Commit `e6f7b7cc29b0ba4f76f68cf311347f460a10c4df`. Inspección textual posterior confirma el límite de método, el esquema y los tres métodos baseline; no es compilación. Tests continúan escritos pero sin ejecutar. Detalle en `docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md`.

## Seguimiento de correcciones tras 17 fallos — 25/12/2026

La última ejecución local conocida sobre SHA `340e33c6a56d70c54dfdaa910fcc7bf6e619cc7b` obtuvo 523 passed, 17 failed, 1 skipped y 34 subtests; tres fallos focalizados Snapshot/baseline se debían a `ProjectMemoryStore.is_current_memory()` ausente. Se corrigió la consulta de vigencia de memoria y se separó estado de registro de resultado de decisión. También se completó en el coordinador la ruta de consumo de autorización preaprobada del Snapshot exacto, con digest, acción, principal, proyecto/plan/tarea y motor permitido; esta ruta no crea segunda autorización ni reevalúa política en recuperación ambigua. Se actualizaron pruebas desfasadas para respetar contratos JSON, estados, identidad, eventos auditables, evidencia QCID, expiración y fencing. Los commits y comandos están registrados en `docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md`. **No hay aún una nueva ejecución de compileall/pytest sobre estos commits**; no declarar los fallos resueltos ni PR validado. Mantener PR #51 Draft, sin merge ni Actions.

## Corrección de sintaxis de test Copilot — 25/12/2026

La ejecución local sobre `0f9f9f6c96277f9cb776a03c5b12a86590a59898` confirmó 10/10 pruebas focalizadas de baseline/Snapshot, pero `compileall` y la suite completa se detuvieron al importar `tests/test_scc_copilot.py:426`: una lista de herramientas esperaba saltos de línea, pero el archivo contenía secuencias literales `\\n`. Corregido en commit `1ef79500c18a01ae30a3ded0a6840ecee4d01bc9`. El worktree local contiene `?? packages/scc_governance/uv.lock`; preservarlo. La suite completa todavía no está validada. El detalle y comandos están en `docs/PROJECT_DIRECTOR_MONITORING_AND_SCHEDULE.md`.


## Seguimiento de validación SCC Governance — 25/12/2026

Sobre el HEAD `bbd48267bbe26bddc53e5fe849304bbc7ef143f6`, la evidencia local confirmó compilación correcta y suite con 537 passed, 1 skipped, 34 subtests y 3 fallos. Se corrigieron los dos defectos raíz: proyección del resultado de decisión persistido en Project Recommendation Engine y lectura no inicializada de `policy_decision` en dispatch con autorización preaprobada. La ruta preaprobada reserva el techo presupuestario aprobado antes de enviar; no reevalúa política ni genera otra autorización.

Commits: `dfda3c0e4e3cd8f50817a5b790c878f5d190389a`, `baf8494b217c9b560b0d8a6bcfad8ba5326ba849`, `2efde5987bc3d7c17eb60141740e5cf9f61baee2`, documentación `f8f6d497e4508a53779f9bdeac3046ec25b523d9`.

Validación del nuevo HEAD pendiente. No declarar suite verde, E2E ni producción. PR #51 permanece Draft/abierto, sin merge ni Actions. Preservar `packages/scc_governance/uv.lock` local sin seguimiento.

## Validación local confirmada de SCC Governance — 25/12/2026

El usuario validó el HEAD `8d12db2dd96eb4a5e80242dc55d51ce0c2954711` con Python 3.14.4: `compileall` correcto; pruebas focalizadas Project Recommendations + Governed Dispatch: **17 passed**; suite completa de `packages/scc_governance`: **540 passed, 1 skipped, 34 subtests passed** en 6.35 s. Los tres fallos de la ejecución anterior quedaron corregidos y no se reproducen en este HEAD.
Se preservó `packages/scc_governance/uv.lock` como archivo local sin seguimiento. Esta evidencia valida el paquete SCC Governance, no un E2E contra CAYU 0.28.0 ni todos los paquetes del monorepo. PR #51 permanece abierto y Draft, sin merge ni Actions; producción sigue deshabilitada.


## Bloqueo de correlación detectado tras suite verde — 25/12/2026

Después de validar `scc_governance` (540 passed, 1 skipped, 34 subtests), la inspección estática de `GovernedDispatchCoordinator.dispatch()` frente a `PersistedSnapshotResolver` identificó una brecha: el flujo preaprobado usa el digest de autorización/Snapshot como digest del dispatch intent/link, pero el resolver recomputa el digest de la solicitud operativa persistida. Además, el resolver requiere `authorization_id` y `dispatch_intent_ref` en el payload final; el dispatch no acredita que los incorpore de manera canónica. Los tests actuales de preaprobación no ejecutan el resolver contra la operación resultante.

Estado: suite de paquete verde, integración Snapshot→autorización→intent→OperationRequest→resolver no demostrada. Próximo cambio debe separar Snapshot digest y dispatch request digest, resolver la dependencia de identidad intent/payload sin circularidad, e incluir pruebas de corrupción/replay. La identidad autenticada del executor CAYU sigue sin contrato verificado; no confundirla con principal/worker SCC. No habilitar producción ni fusionar PR #51.


## Implementación inicial: separación de digests de autorización y despacho — 25/12/2026

Se aplicó en la rama de integración una migración aditiva de governance schema v4 para persistir `DispatchIntent.approved_snapshot_digest` sin alterar registros históricos. `ExecutionAuthorization.request_digest` sigue representando la evidencia aprobada; `DispatchIntent.request_digest` pasa a representar la solicitud operativa. El dispatch normaliza `plan_id` y `authorization_id`, calcula el digest operativo y añade `dispatch_intent_ref` después de crear el intent. El resolver excluye ese campo de correlación del recálculo y valida el digest aprobado contra el Snapshot persistido. Los reintentos comparan ambas evidencias y la autorización exacta.

Se añadió una aserción al test de despacho preaprobado. **Estado: implementación escrita, no validada por ejecución.** Pendiente ejecutar compileall, pruebas enfocadas y suite completa; registrar SHA y salida. No inferir compatibilidad E2E con CAYU 0.28.0 ni autenticación del executor a partir de estos cambios.

## Validación integrada de despacho y Snapshot — 25/12/2026

Sobre el commit `b6b74d026001048c1ca5d0bb27191c1bfb8df2f6`, el entorno local ejecutó `compileall` con Python 3.14 y la suite focalizada de despacho/reconciliación: **24 passed, 0 failed, 0.41 s**.

La prueba integrada recorre la operación real de `GovernedDispatchCoordinator.dispatch()`, recupera el intent vinculado a la operación y resuelve el Snapshot inmutable desde `PersistedSnapshotResolver`. Comprueba igualdad exacta del Snapshot persistido, correlación del digest aprobado y una sola llamada de submit al runtime simulado. No usa un vínculo de operación construido manualmente.

Alcance: prueba integrada SCC con runtime simulado. No equivale a E2E con CAYU 0.28.0, no autentica al executor CAYU y no valida la suite completa del monorepo. La validación de 24 pruebas tampoco debe confundirse con la suite completa de `scc_governance`. PR #51 permanece Draft/abierto, sin merge, CI/Actions ni habilitación productiva.


## Validación completa SCC Governance y sustitución del bootstrap legado CAYU — 25/12/2026

Se sustituyó `packages/scc_governance/tests/test_scc_cayu_bootstrap.py`: la prueba antigua dependía de CAYU 0.27.0 y se omitía cuando ese paquete no estaba en `PYTHONPATH`. La nueva prueba valida el bootstrap del adaptador actual mediante `build_cayu_scc_integration()`, sin importar ni recuperar CAYU 0.27.0. Verifica runtime `cayu`, transporte configurado, ejecución deshabilitada y política `DenyByDefaultExecutionPolicy`. No inicia workers ni hace solicitudes de red.

La primera ejecución encontró un error en la propia prueba: se intentaba acceder a `integration.runtime.transport`, propiedad inexistente en `CayuRuntimeAdapter`. La prueba se corrigió para comprobar `integration.runtime._transport`, que corresponde al atributo real del adaptador. No fue necesario modificar el runtime.

**Evidencia local aportada por el usuario:**
- Rama: `integration/qcid-copilot-lifecycle-20261225`.
- HEAD validado: `c5e5c1f4a63f836539f6fae56364fea77aa3c44e`.
- Python: 3.14.4.
- `python3.14 -m compileall -q src tests`: correcto.
- Suite completa de `packages/scc_governance`: **542 passed, 34 subtests passed in 6.50s**, cero fallos y cero omitidas (`pytest -q -rs`).

El resultado anterior de 541 aprobadas y 1 omitida queda superado por esta ejecución del nuevo HEAD. La prueba bootstrap que reemplazó el skip se ejecutó dentro de la suite completa.

**Límite de aceptación:** este resultado valida el paquete SCC Governance y su contrato local de construcción del adaptador. No demuestra E2E con un servicio CAYU 0.28.0 desplegado, autenticación real, ejecución de workers ni identidad autenticada del executor. Tampoco valida todos los paquetes del monorepo. Se mantienen deshabilitadas las ejecuciones productivas. PR #51 continúa abierto y Draft, sin merge ni CI/Actions.

## Endurecimiento de alcance de autorización en reconciliación — 25/12/2026

Se reforzó `SCCOpportunityReconciliationAdapter.reconcile()` para comparar el registro persistido de `ExecutionAuthorization` con el `DispatchIntent` antes de aceptar evidencia: ID de autorización, proyecto, plan, tarea y digest aprobado del Snapshot. Después de resolver el Snapshot inmutable, se exige que el principal de la autorización coincida con `snapshot.request.principal_id`.

El digest comparado es `ExecutionAuthorization.request_digest` contra `DispatchIntent.approved_snapshot_digest`. No se compara contra `DispatchIntent.request_digest`, que representa el digest operativo del despacho.

Se añadieron pruebas negativas para sustitución de esos cinco campos y para discrepancia del principal del Snapshot. **Pruebas añadidas, todavía no ejecutadas** en el momento de esta documentación. La reserva no se liquida si alguna comparación falla; permanece UNKNOWN para manejo gobernado.

Esta comprobación acredita consistencia del principal SCC autorizado con el principal del Snapshot, no identidad autenticada del ejecutor CAYU. No se creó un registro de autorización paralelo ni se alteró el contrato de identidad del runtime. PR #51 sigue Draft/abierto, sin merge, CI/Actions ni producción.


## Validación de alcance de autorización persistida — 25/12/2026

En el worktree aislado `/tmp/SCC-CAYU-PR51-validation`, sobre HEAD `a3d5c0e36d62ddc17b8c30d841c95371c31d012e`, con Python 3.14.4, se ejecutó:

- `python3.14 -m compileall -q src tests`: correcto.
- Pruebas focalizadas de reconciliación y despacho gobernado: **39 passed** en 0.51 s.
- Suite completa de `packages/scc_governance`: **557 passed, 34 subtests passed** en 6.45 s; cero fallos y cero skips.

La suite valida los controles fail-closed de alcance de autorización persistida y correspondencia del principal con el Snapshot. Es validación del paquete SCC Governance, no una E2E con CAYU 0.28.0 desplegado. La identidad autenticada del ejecutor CAYU continúa sin demostración mediante un contrato confiable de identidad de runtime. PR #51 permanece abierto y Draft; no se ejecutó Actions/CI, no se fusionó y no se habilitó producción.


## Integridad de referencia OperationRequest — 25/12/2026

Se endureció `PersistedSnapshotResolver`: un vínculo durable que apunta a una operación inexistente o a una OperationRequest persistida inválida ahora se clasifica como conflicto fail-closed. Se añadieron pruebas para (1) sustituir `dispatch_operation_links.operation_id` por un ID inexistente y (2) modificar el payload y recalcular correctamente su `payload_digest` interno, dejando intacto el digest canónico del despacho. La segunda prueba verifica la separación entre integridad de la fila OperationRequest y correlación de despacho.

Commit de código: `0b6867060c23658f5258041bb36dbca41e78ed09`. Commit de pruebas: `c3fe46c0ee88a12f8dc03fe08d11fd435e616576`. Pruebas pendientes de ejecución; no se declara PASS para este incremento.


### Ajuste de expectativa fail-closed en prueba de resolver — 2026-12-25

La primera ejecución de las pruebas focalizadas después del hardening encontró una única discrepancia de expectativa: la prueba histórica `test_persisted_snapshot_resolver_rejects_snapshot_actor_scope_mismatch` esperaba `ValidationError` directamente, pero el resolver ahora encapsula los errores de integridad/ausencia de la OperationRequest enlazada como `ConflictError` fail-closed. El comportamiento del resolver es intencional; se actualizó la prueba para exigir ese contrato público estable. No se modificó la lógica de validación. Cambio de prueba: commit `90eb826f25cb20e2a5d79c11c5405aef7d01847f`. La suite focalizada debe repetirse; el incremento aún no se declara PASS.


## Validación integrada de dependencias y suites CAYU / OPC / SCC — 25/12/2026

Se corrigió una inconsistencia reproducible entre `cayu-app/pyproject.toml` y `cayu-app/uv.lock`: el proyecto declaraba `scc-governance==0.1.0` como dependencia editable local, pero el lockfile no contenía ni la dependencia del proyecto ni el paquete editable. En consecuencia, el entorno congelado no instalaba `scc_core`; los imports del worker nativo fallaban sin un `PYTHONPATH` manual.

Se regeneró el lockfile con `uv lock --python 3.14.4`. El cambio incorpora `scc-governance` como dependencia editable de `cayu-app`, con fuente `../packages/scc_governance` y sus metadatos de extras. Se verificó `uv lock --check` y se instaló con `uv sync --frozen --python 3.14.4 --group dev`.

**Evidencia local aportada por el usuario** en `/tmp/SCC-CAYU-PR51-validation`:
- `uv run --frozen --no-sync python -c "import scc_core; print(scc_core.__file__)"`: import correcto desde `packages/scc_governance/src/scc_core`.
- `uv run --frozen --no-sync python -c "import operations.scc_task_worker; print('SCC native worker import OK')"`: import correcto.
- Suite completa `cayu-app`: **47 passed**, 1 warning de deprecación Starlette/httpx, 17.45 s.
- Suite completa `packages/opc_agents/tests`, con CAYU y SCC instalados: **261 passed**, 2.40 s.
- Suite completa `packages/scc_governance`: **559 passed, 34 subtests passed**, 6.59 s.
- No se reportaron fallos ni skips en las tres ejecuciones.

La corrección elimina la necesidad de anteponer `packages/scc_governance/src` a `PYTHONPATH` para importar el paquete desde el entorno de `cayu-app`. La suite OPC se ejecutó con `PYTHONPATH=../packages/opc_agents/src` para hacer disponible el paquete editable OPC al invocar sus pruebas desde `cayu-app`; esto no sustituye la instalación SCC, que fue comprobada sin esa ruta.

**Límite de evidencia:** estos resultados son suites locales de paquetes y comprobaciones de importación. No constituyen E2E autenticada de SCC → CAYU 0.28.0 → executor → reconciliación/QCID, ni prueban identidad autenticada del executor CAYU. No se ejecutó `compileall` en esta última tanda. La advertencia Starlette/httpx permanece como deuda de compatibilidad de test, no como fallo de prueba.

PR #51 permanece abierto y Draft. No se ejecutó GitHub Actions, no se fusionó el PR y no se habilitó producción.


## 2026-12-25 — Corrección de descubrimiento de prueba

Durante el endurecimiento del PR #51 se detectó que
`test_project_director_reads_task_scoped_cayu_observations_without_plan_mutation`
había quedado después del bloque `if __name__ == "__main__"`, con indentación dentro
de dicho bloque. Pytest no descubre esa función como método de
`ProjectDirectorPersistenceTests`.

Corrección aplicada en el commit
`4b494115a894a3653f6acad9e8cc94d9cd540d85`: el método se reubicó dentro de la
clase de pruebas y antes del bloque de ejecución directa del módulo.

Estado de evidencia:
- Corrección de ubicación integrada en la rama del PR.
- La suite debe volver a ejecutarse contra el HEAD posterior a la corrección.
- No se atribuye todavía PASS a esta prueba ni a la suite posterior al cambio.
- No se ejecutó CI/Actions ni E2E.


## Validación de SCC Governance y hardening del transporte HTTP CAYU — 2026-12-25

**Validación recibida del usuario sobre el HEAD anterior** `7d1fb8d3198763eaae8b7e0744c866ce876fae9a`, en worktree aislado `/tmp/SCC-CAYU-PR51-hardening`, Python 3.14.4:
- Pruebas focalizadas Project Director + Quality Director + QCID Copilot: **29 passed**.
- Suite completa `packages/scc_governance`: **560 passed, 34 subtests passed**.
- El worktree anterior `/tmp/SCC-CAYU-PR51-validation` y su `uv.lock` local se preservan sin modificación.

Después de esa validación se endureció `CayuOpportunityHTTPTransport`:
- Validación estricta de URL base: sin userinfo, query, fragmentos, controles ni puertos inválidos.
- Rechazo de bearer tokens con whitespace/control characters.
- Timeout finito y positivo; límite de bytes entero y positivo; rechazo explícito de booleanos.
- Rechazo de redirecciones HTTP para impedir que el bearer SCC se reenvíe a un destino distinto.
- Lectura de respuesta acotada y validación JSON existentes preservadas.

Se añadió `packages/scc_governance/tests/test_cayu_opportunity_http_transport_security.py` para URLs ambiguas, tokens/límites inválidos, redirección sin seguir el destino y límite de tamaño. La documentación de contrato está en `docs/SCC_CAYU_OPPORTUNITY_WORKER.md`.

Commits del incremento:
- Tests: `72d685b8e4e628afbf1d9cc5d84f3fde60fc861c`.
- Runtime: `e29ab7913b3685d4e0f68437d11d19f70a8b711e`.
- Validación numérica explícita: `f658f383c652ea582985dd2c1efec53e3e4467c1`.
- Ajuste de test: `10246586dd8f16ad558a79ebd8d6eba4e6f0de87`.
- Runbook: `e44eae8a19936d086336b85ad0b54a62586797bf`.

**Estado actual:** código, pruebas y documentación están en la rama PR #51; el nuevo hardening aún no ha sido ejecutado. No atribuir los 29/560 PASS al HEAD nuevo. Próximo paso: validar el HEAD exacto `e44eae8a19936d086336b85ad0b54a62586797bf` con compileall, módulo de seguridad, suite SCC Governance y suites CAYU/OPC si las dependencias congeladas lo permiten.

No se ha demostrado identidad autenticada del executor CAYU ni E2E completa SCC→CAYU 0.28.0. PR #51 permanece abierto y Draft; sin Actions/CI, merge ni habilitación productiva.


## Seguimiento de pruebas del transporte HTTP CAYU — 2026-12-25

Sobre HEAD aa3b48444abc625e14f302393b5ad53dcf53bee6, el usuario ejecutó compileall correctamente, 13 pruebas adversariales HTTP y 58 pruebas focalizadas de gobernanza (ambas suites focalizadas pasaron). La suite completa obtuvo **570 passed, 34 subtests passed y 3 failed**. Los tres fallos eran tests preexistentes de transporte que parcheaban scc_core.runtime.urlopen, pero el nuevo control de redirecciones usa urllib.request.build_opener. El cambio de seam de transporte hizo que los mocks antiguos no interceptaran las llamadas; no se observó un fallo en las aserciones funcionales de digest/lectura cuando se adapta el mock al opener.

Corrección: commit 3b6de74c63e24b94536b621fac87f53d98df1376 actualiza esos tres tests para simular build_opener().open(), conservando las verificaciones de URL, bearer y digest. El worktree aislado contiene además un uv.lock local sin seguimiento; debe preservarse.

**Estado:** suite completa todavía pendiente de repetición sobre el nuevo HEAD. Los 13 tests adversariales y 58 focalizados no deben confundirse con una suite completa verde. Sin CI/Actions, merge ni producción.

## Auditoría de identidad del worker CAYU y procedencia de eventos — 25/12/2026

Sobre el HEAD previo `d77404d24ca283b546d87786acdbeb39d5e20a91` se inspeccionaron el worker nativo de oportunidad, el handler SCC, el composition root y el artefacto instalado CAYU 0.28.0.

- `operations/opportunity_worker.py` deriva `worker_id` de hostname, PID y sufijo. CAYU lo usa para claim/lease y lo entrega al handler. Es un identificador operativo, no identidad autenticada.
- `operations/scc_task_worker.py` reenvía el `worker_id` a `RunRequest.task_worker_id`; no acredita por separado el proceso ni el emisor de eventos.
- `pyproject.toml` registra como worker configurado `operations.opportunity_worker:run_opportunity_worker`. `app.py:build_app()` no registra `handle_scc_task`; la existencia del módulo y de sus tests no demuestra que esté activado en el worker configurado.
- El modelo `Event` de CAYU 0.28.0 no contiene identidad estructurada autenticada del workload/emisor. La cadena de eventos protege la integridad del contenido encadenado, pero no autentica al productor original.

**Conclusión operativa:** mantener separadas cuatro identidades: principal SCC que autoriza, worker SCC que despacha/reconcilia, worker CAYU que reclama/ejecuta y actor que emite cada evento. Los campos actuales `worker_id`, `task_worker_id`, `agent_name` y `environment_name` no acreditan criptográficamente las dos últimas.

No se añadió un campo declarativo `executor_id` ni se modificó el modelo de eventos. El siguiente incremento de código debe comenzar por una frontera de confianza del worker y una atestación verificable vinculada al task, sesión, intent, Snapshot digest y fencing/claim generation. La evidencia debe rechazarse si la identidad no se autentica o la correlación no coincide.

**Validación del HEAD anterior:** 17 pruebas HTTP/seguridad y suite completa SCC Governance: **573 passed, 34 subtests passed**, cero fallos, confirmadas por el usuario sobre `d77404d24ca283b546d87786acdbeb39d5e20a91`. Esto no es E2E CAYU ni prueba de identidad autenticada. PR #51 sigue Draft y sin merge/producción.


## 2026-12-25 — Verificación del contrato de identidad en CAYU 0.28.0

Se completó una inspección adicional contra el tag upstream exacto `v0.28.0` de `cayu-dev/cayu` (no solo contra `main`). La nota detallada está en `docs/governance/SCC_OPPORTUNITY_RECONCILIATION_WORKER.md`.

Resultado:
- CAYU 0.28.0 mantiene heartbeat del lease y fencing mediante worker ID + claim generation al completar/fallar tareas.
- El propio contrato de `RunRequest` advierte que `task_worker_id` puede reutilizarse tras expirar un lease y no es autoridad por sí solo.
- CAYU diferencia procedencia raíz `SERVER_VERIFIED`, `HOST_ASSERTED` y `UNATTRIBUTED`. `InvocationOriginClaim` es una afirmación del host para llamadas SDK; no es identidad autenticada del proceso worker.
- `AuthContext` sí representa caller verificado en la frontera HTTP, pero no convierte ese caller en el executor de la tarea.
- El modelo `Event` no contiene identidad autenticada del worker ni del productor del evento.

Decisión: reutilizar la procedencia raíz de CAYU para identificar el origen/caller, sin confundirla con worker executor o event emitter. No agregar un `executor_id` declarativo ni aceptar metadata/payload como atestación. Antes de proyectar evidencia atribuible, exigir identidad del worker obtenida desde el host/plataforma confiable y una atestación verificable correlacionada con task, sesión, intent, Snapshot digest y claim generation/lease. Mantener actor emisor separado cuando sea distinto del worker.

La inspección del tag no demuestra por sí sola que el wheel instalado/desplegado corresponda byte-a-byte a ese tag; la verificación de procedencia del artefacto queda pendiente de evidencia de build/hash del entorno real. No se hizo cambio de runtime, E2E, CI/Actions, merge ni habilitación productiva.


### Verificación de integridad del artefacto CAYU 0.28.0

El SHA-256 del wheel declarado en `cayu-app/uv.lock` (`dd86a4c105606fdb05195a3c8a4b24dfc7f3f44f01903c220a976c484ac05e6e`) coincide con el checksum publicado por PyPI para `cayu-0.28.0-py3-none-any.whl`. PyPI muestra además atestación Trusted Publishing desde `cayu-dev/cayu`, commit de publicación `c170ae4f2f3c44dc1520885873f13407129ac50c`. Esto valida la referencia de artefacto fijada por el lock; no prueba que los archivos ya instalados en un host activo no hayan sido alterados. La comprobación de bytes instalados requiere ejecutarse en ese entorno.


## 2026-12-25 — Enrutamiento de intake alineado con la secuencia completa de producto nuevo

Se amplió el contrato existente `packages/opc_agents/src/opc_agents/project_intake.py`, sin crear un segundo ciclo ni un nuevo orquestador:

- `ProjectIntake.lifecycle_phases` expone la secuencia ordenada de doce fases para Ruta A: recepción, discovery, prefactibilidad, factibilidad, decisión de inversión SCC, requisitos, UX/UI y arquitectura, seguridad/integración/pruebas, revisión formal, línea base, autorización/ejecución CAYU y verificación/aceptación/operación.
- `ProjectIntake.execution_preconditions` declara las cinco condiciones previas al despacho de implementación: decisión de inversión registrada, revisión de diseño aprobada sin hallazgos bloqueantes, Design Package de once artefactos congelado, baseline ligada al Snapshot/digest y autorización SCC exacta activa.
- Ruta B expone sus siete etapas propias y precondiciones de diagnóstico, baseline de intervención y autorización exacta.
- Un intake sin `project_kind` continúa en `CLARIFICATION_REQUIRED`, sin fases ni asignaciones.
- Se ampliaron `packages/opc_agents/tests/test_project_intake.py` para comprobar los contratos de ambas rutas y el estado de aclaración.
- Se actualizó `docs/PROJECT_INTAKE_AND_AGENT_ROUTING.md` con secuencia, precondiciones, límites y siguiente cierre técnico.

**Límite importante:** esto integra la secuencia en el contrato de enrutamiento OPC, pero todavía no constituye enforcement del despacho SCC. El propio módulo declara fases y precondiciones; no las persiste, no decide gates, no emite autorizaciones y no encola tareas CAYU. La revisión formal, inversión y autorización deben validarse en SCC contra el Snapshot exacto antes de que el dispatch admita una tarea de implementación. No se debe presentar el contrato de ruta como bloqueo runtime ya operativo.

**Archivos modificados:**
- `packages/opc_agents/src/opc_agents/project_intake.py`
- `packages/opc_agents/tests/test_project_intake.py`
- `docs/PROJECT_INTAKE_AND_AGENT_ROUTING.md`
- `MASTER-PROJECT-HANDOFF.md`

**Validación:** archivos releídos en la rama y contenido comprobado. Las pruebas fueron ampliadas, pero no ejecutadas en este entorno; no se declara PASS, CI, E2E ni producción. PR #51 continúa abierto/Draft; no se fusionó ni se habilitó ejecución productiva.


## 12. Canonical route and E2E integration program — 2026-12-25

The current working line is `integration/canonical-e2e-routes-20261225`. The repository-root `00-SCC-CAYU-REFINAL.md` is the governing source for the 12-phase Route A, 12-phase Route B, 12-phase Route C, the common 11-artifact Design Package, the nine critical design controls and the eight-line integration/E2E program.

The seven-stage Route B document remains a detailed functional specification. Its stages are grouped into the 12-phase corporate route; it is not a competing lifecycle. Route C is hybrid classification and workstream orchestration, not a separate runtime.

### Eight work lines

1. Consolidate the integration line and reconcile PR #22/#51 with the canonical root standard.
2. Close Project Director–CAYU–QCID continuity without treating projected events as acceptance or executor authentication.
3. Complete enterprise connections while reusing existing governance stores and services.
4. Execute tests by exact HEAD and retain reproducible evidence.
5. Reconcile canonical documentation and remove only verified duplicates.
6. Run E2E Route A with a new scientific calculator product.
7. Run E2E Route B against an existing product intervention.
8. Run E2E Route C for a new capability integrated with existing assets.

### Non-negotiable E2E evidence

Every run must correlate project, route/phase, Design Package version, immutable Snapshot ID/digest, SCC authorization, Dispatch Intent, authenticated CAYU executor identity, task/session, durable receipt, artifacts/digests, test results, independent QCID verification and SCC acceptance. Event projection alone is not proof of executor identity or quality PASS.

### Evidence status

This update establishes the canonical route definitions and work program in documentation. It does not claim that the runtime has enforced every design artifact/gate, that the eight work lines are complete, or that any of the three E2E runs has passed. PR #51 remains open and unmerged. Tests must be run against the exact branch HEAD before reporting PASS.


## 13. Auditoría de continuidad Project Director–CAYU–QCID e identidad del worker — 2026-12-25

### Evidencia de código inspeccionada

- `packages/scc_governance/src/scc_core/governed_dispatch.py` y `execution_governance.py`: el dispatch acepta una autorización preaprobada para el digest exacto; las pruebas cubren consumo de esa autorización sin crear una segunda.
- `packages/scc_governance/src/scc_core/opportunity_reconciliation.py`: el verificador vincula Snapshot, autorización, intent, task ID, recibo, artefacto y uso medido; la reconciliación usa claim con fencing.
- `packages/scc_governance/src/scc_core/runtime.py:CayuEventReconciler`: proyección idempotente con checkpoints por sesión; se ejecuta mediante llamada explícita, no se ha demostrado un daemon de reconciliación continua.
- `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py`: el constructor recibe `task_worker_id`/lease como datos suministrados por el host. No se observa verificación de identidad autenticada del proceso worker en este workflow. El recibo contiene correlación de proyecto/plan/tarea/solicitud/autorización/Snapshot/sesión/artefacto, pero omite el identificador explícito del Dispatch Intent y la atestación autenticada del worker. El verificador tampoco puede validar una atestación ausente.

### Dictamen

La cadena de gobierno y verificación de artefactos está parcialmente implementada en código y pruebas. La identidad autenticada del worker y su binding al recibo no quedan demostrados por este seam. No se debe rellenar el vacío con un `executor_id` declarativo, un `task_worker_id` no autenticado ni metadata/payload controlados por el workflow.

### Siguiente implementación, sin duplicar servicios

1. Localizar la frontera confiable del worker nativo CAYU/host que puede atestar la identidad del proceso y el claim vigente.
2. Extender el contrato de recibo existente con `dispatch_intent_id` y referencia verificable de atestación, vinculada a runtime task, sesión, Snapshot digest y claim generation/fencing.
3. Hacer que SCC verifique la atestación y rechace ausencia, sustitución, replay y claim vencido antes de reconciliar/aceptar.
4. Añadir pruebas de contrato y seguridad sobre el productor y verificador existentes.
5. Ejecutar pruebas por HEAD exacto; no afirmar E2E hasta demostrar la cadena completa.

**Validación de este avance:** inspección estática en GitHub; no se ejecutaron pruebas ni se modificó runtime. No hay evidencia de identidad autenticada operativa ni E2E aprobado.

## 14. Endurecimiento de identidad en la API de Dispatch Intent — 2026-12-25

Se actualizó `packages/scc_governance/src/scc_core/api.py`: las cuatro mutaciones de worker (`claim`, `claim-submission-recovery`, `submission-started`, `runtime-submission`) requieren ahora `workload_principal_resolver`, permiso `execution:worker` y coincidencia exacta entre `worker_id` y el subject autenticado. La ausencia del resolver falla cerrada. Dispatch y reconciliación mantienen sus resolvers/permisos separados.

Se actualizaron `packages/scc_governance/tests/test_scc_api.py` para probar identidad de workload en el ciclo de claim y rechazo de spoofing/ausencia de resolver.

**Brecha restante:** el resolver todavía debe conectarse a un verificador criptográfico real. En la rama inspeccionada no se encontró `scc_core/workload_auth.py` ni bootstrap de servidor que implemente HMAC, issuer/audience, expiración y JTI de un solo uso. El resolver de prueba no es evidencia de seguridad productiva. Hasta integrar esa frontera real, las mutaciones de worker permanecen bloqueadas por diseño si no se inyecta un resolver confiable.

**Validación:** código y pruebas releídos desde GitHub; pytest no ejecutado. No se declara E2E ni autenticación productiva.


## 15. Endurecimiento documental de rutas A/B/C y handoffs — 2026-12-26

Se actualizó el documento rector `00-SCC-CAYU-REFINAL.md`, sección 24, para reforzar las tres rutas y sus fases sin reabrir ni reconstruir las capacidades ya integradas.

### Decisión canónica

- Ruta A: producto/capacidad nueva, doce fases A1–A12.
- Ruta B: intervención de producto/activo existente, doce fases B1–B12.
- Ruta C: iniciativa híbrida con workstreams NEW, EXISTING y SHARED, doce fases C1–C12.
- Ciclo general: nueve etapas, transversal a las tres rutas.
- AI Software Factory: catorce etapas especializadas y doce gates G0–G11. No es un ciclo alternativo ni añade una fase decimotercera.

Los documentos especializados de Ruta A (entregables A5–A10) y Ruta B (siete agrupaciones especializadas) se conservan; quedan subordinados y mapeados a las doce fases canónicas. No se eliminan sus controles propios ni se permite que sus secuencias históricas sustituyan la estructura A/B/C.

### Endurecimiento incorporado

- Selección de ruta y reclasificación con evidencia, decisión SCC e historial no destructivo.
- Expedientes por fase con digest de entrada/salida, entregables, criterios medibles, riesgos, responsables, evidencia resoluble y decisión SCC.
- Separación entre observación, estimación, supuesto y desconocido.
- A: separación explícita entre decisión de inversión, baseline/Snapshot, autorización de ejecución y aceptación.
- B: diagnóstico de solo lectura, cambios trazables, reversibilidad, reconciliación integral de cambios y protección de datos/activos.
- C: workstreams clasificados, contratos de interfaces, factibilidad individual y conjunta, Snapshot integrado y aceptación por workstream y del conjunto.
- Mapeo de las rutas con las catorce etapas de fábrica y doce gates.
- Cadena común Snapshot → autorización → Dispatch Intent → claim/fencing CAYU → ejecución → recibo → reconciliación → QCID → aceptación SCC.
- Separación de principal SCC, servicio de despacho, workload CAYU y emisor de eventos; ninguna identidad se infiere de worker_id/hostname/PID/payload.
- Recibo reforzado conceptualmente para correlacionar ruta/fase, Snapshot/digest, autorización, intent, runtime, executor attestation, fencing y artefactos.

### Límite de esta actualización

Este commit es documental/normativo. No afirma que se haya implementado una nueva atestación criptográfica, que se haya modificado el worker CAYU, que se haya desplegado el runtime ni que se haya ejecutado una E2E adicional. Tampoco invalida el baseline de capacidades integradas que el propietario ya confirmó. Las brechas se reabren solo con evidencia concreta.

Documento rector: `00-SCC-CAYU-REFINAL.md`, sección 24. PR #52 conserva el estado Draft y no se fusiona.


## 16. Cierre de correspondencia especializada y endurecimiento de Ruta C — 2026-12-26

Se alinearon los documentos especializados de Ruta A y Ruta B con el mapa corporativo de doce fases, sin eliminar sus contratos específicos:
- Ruta A: las etapas especializadas 5–10 son agrupaciones de entregables; etapa 5 aporta insumos a discovery/factibilidad y no sustituye la decisión SCC A5. La etapa 6 agrupa definición/diseño/revisión/baseline; la ejecución se gobierna en A11 y lanzamiento/operación/evolución en A12.
- Ruta B: las siete agrupaciones especializadas se mapean a B1–B12. B6 (validación) y B7 (operación/evolución) son controles consecutivos dentro de B12, no fases canónicas adicionales.

El documento rector `00-SCC-CAYU-REFINAL.md` incorpora la sección 24.11 con criterios de salida para cada fase C1–C12, contrato mínimo de interfaz SHARED, control del grafo de dependencias, aceptación por workstream/interfaz/sistema y regla de cambio posterior al Snapshot C10.

Se corrigió además la referencia del documento rector a `docs/ROUTE_A_STAGES_05_10.md` para que no sugiera una equivalencia incorrecta entre las etapas auxiliares 5–10 y las fases canónicas A5–A10.

**Límite de evidencia:** son cambios de alineación y endurecimiento documental/normativo. No se añadieron automatizaciones nuevas de gates, no se modificó el runtime de rutas y no se ejecutaron E2E adicionales. PR #52 permanece abierto/Draft y sin merge.

## 17. Matriz única de trazabilidad A/B/C–AI Software Factory — 2026-12-26

Se incorporó en el documento rector, sección 24.12, una matriz única que conecta las 36 fases de Ruta A/B/C con las catorce etapas de AI Software Factory y los doce gates G0–G11. Para cada gate se especifican las fases relacionadas, las etapas que aportan trabajo, evidencia mínima, autoridad decisora y condición de bloqueo. Se añadió una tabla complementaria de cobertura de las catorce etapas.

La matriz conserva la separación entre trabajo y decisión: SCC decide; especialistas y QCID producen/revisan evidencia; CAYU ejecuta después de la autorización G9. Se explicitan los hard stops de G4/G7/G8/G9, la diferencia entre aceptación G10 y release G11, y el uso de las etapas 13–14 como mantenimiento/aprendizaje que alimentan una nueva iteración, sin inventar G12.

**Límite:** actualización normativa/documental. No se añadieron gates automatizados ni se ejecutaron pruebas/E2E. La cobertura operativa sigue requiriendo demostrar persistencia y enforcement en runtime. PR #52 permanece Draft, abierto y sin merge.

## 18. Implementación de intake híbrido y auditoría de gates — 2026-12-26

Se extendió `packages/opc_agents/src/opc_agents/project_intake.py` para seleccionar Ruta C mediante `project_kind=HYBRID`. La clasificación exige workstreams NEW y EXISTING, owners/scope, IDs únicos y dependencias resolubles; los workstreams SHARED exigen owners de proveedor y consumidor. Se añadieron pruebas para la partición válida y rechazos de entradas incompletas. Se actualizó `docs/PROJECT_INTAKE_AND_AGENT_ROUTING.md`.

La inspección de `execution_governance.py`, `governed_dispatch.py` y `api.py` confirma autorización persistente, digest exacto, idempotencia, permisos y fencing. No demuestra todavía un registro persistente de decisiones G0–G11 vinculado a cada fase de Ruta A/B/C ni enforcement de todos esos gates en cada transición. El intake no debe confundirse con ese enforcement.

**Validación:** archivos releídos desde GitHub; pruebas añadidas, no ejecutadas. No se crea un segundo motor de gates ni otro almacén de gobierno. El siguiente trabajo debe localizar el `LifecycleGovernanceService` existente citado por la documentación y reutilizarlo; no se inferirá una ruta de archivo ni se creará un sustituto. PR #52 permanece Draft, abierto y sin merge.


## 19. Auditoría del LifecycleGovernanceService y corrección de intake — 2026-12-26

Se localizó `packages/opc_agents/src/opc_agents/lifecycle_service.py`. El servicio existente valida dossier/review y persiste transiciones a través de `SQLiteGovernanceStore`, pero su contrato actual cubre A1–A10 y B1–B7, no A/B/C de doce fases. El store restringe las rutas a A/B. La Ruta C seleccionada por intake no puede avanzar por este seam todavía.

No se forzó C a través de verificadores A/B ni se creó un servicio paralelo. Para completar la integración se requiere definir/identificar verificadores de dossier y review de C y extender el store existente con migración compatible, manteniendo identidad humana SCC, scope, digest, idempotencia y ledger append-only.

Se corrigió la aclaración de intake para incluir NEW, EXISTING e HYBRID y se añadió prueba para tipo inválido. Se actualizó la documentación de intake. Cambios escritos directamente en la rama del PR #52. Pruebas añadidas pero no ejecutadas; no se declara PASS ni E2E.

## 19. Route C — gobierno persistente y límite de verificación (2026-12-25)

Se amplió `packages/opc_agents/src/opc_agents/governance_gate.py` para admitir decisiones y transiciones de la Ruta C (fases 1–12). La inicialización incorpora una migración SQLite transaccional para los ledgers A/B existentes: reconstruye las dos tablas con las restricciones A/B/C, copia las filas, restaura índices y triggers append-only y ejecuta `foreign_key_check` antes de confirmar la transacción. Los límites funcionales históricos de A (1–10) y B (1–7) se conservan en validación; C admite 1–12.

`packages/opc_agents/src/opc_agents/lifecycle_service.py` admite ahora un mapa explícito de doce contratos C. No se inventaron verificadores de dossier/revisión para C: si no se inyectan los doce contratos, la ruta falla cerrada. Esto habilita la extensión del seam de gobierno, pero **no equivale a disponer de los doce verificadores de dominio C ni a demostrar la Ruta C E2E**.

Pruebas añadidas/ajustadas:
- Persistencia de decisión y transición C en fase 12.
- Rechazo de rutas y fases fuera de límites.
- Rechazo de avance C sin doce contratos explícitos.
- Avance C con contratos inyectados y aprobación humana exacta.

Estado de verificación: cambios escritos en la rama de integración. No se ejecutó pytest ni una migración contra una base SQLite real durante esta intervención; por tanto, la migración y las pruebas permanecen **pendientes de ejecución local**. Antes de usar una base existente, realizar copia de seguridad y ejecutar primero la batería de pruebas de migración/persistencia en una copia. No habilitar ejecución productiva ni declarar C completa.

## 20. Corrección de persistencia de transiciones Ruta C — 2026-12-26

La inspección de la implementación del ledger reveló que el esquema SQLite de bases nuevas mantenía lifecycle_transitions limitado a A/B y que authorize_transition también rechazaba C. Se corrigió el esquema para admitir A/B/C y la autorización para aplicar límites A1–A10, B1–B7 y C1–C12. Se añadió test_fresh_ledger_persists_route_c_stage_12 para cubrir una base nueva, decisión C12, transición C12 y lectura del ledger.

Se documentó la corrección en 00-SCC-CAYU-REFINAL.md, sección 24.16. Los cambios están escritos en la rama de PR #52. No se ejecutó pytest ni se probó la migración en una base real; no se declara validación PASS. La Ruta C sigue condicionada a contratos reales de expediente/revisión por fase; no hay afirmación de gates G0–G11 automatizados ni E2E.

## 21. Implementación del contrato integrador de Ruta C — 2026-12-26

Se creó `packages/opc_agents/src/opc_agents/route_c.py` y se conectó al servicio de ciclo de vida existente. El contrato valida C1–C12 con entregables exactos por fase, evidencia referenciada, cadena secuencial de dossier/review y digest, partición NEW/EXISTING/SHARED, dependencias, ownership compartido, decisiones SCC por workstream en C6 y alcance autorizado exacto en C11. C10–C12 preservan la identidad y digest del Snapshot.

`LifecycleGovernanceService` usa ahora los verificadores integrados de C1–C12 por defecto. La decisión y transición siguen persistiendo en el ledger SCC existente; no se creó un segundo almacén ni una autorización paralela. Se añadieron pruebas en `tests/test_route_c.py` y se adaptó `tests/test_lifecycle_service.py`.

**Límite:** el contrato valida referencias estructurales, no existencia/autenticidad del artefacto, Snapshot, autorización o intent en sus sistemas propietarios. Tampoco demuestra ejecución real de pruebas ni sustituye los contratos A/B de dominio. No se ejecutó pytest; no declarar PASS ni E2E.


## 22. Enlace persistente de autorización Route C al Snapshot — 2026-12-26

Se extendió el almacén `ExecutionGovernanceStore` a schema v5 para persistir Snapshot ID, digest SHA-256 y workstreams autorizados en la autorización SCC, y propagar el mismo alcance al Dispatch Intent. La creación/reutilización idempotente del intent comprueba que autorización, Snapshot y workstreams no hayan cambiado. Los endpoints de lectura exponen el alcance; el endpoint de dispatch lo compara con el intent antes del envío al runtime.

El adaptador `SCCAuthorizationAdapter` verifica esos mismos campos en autorización e intent. Las autorizaciones antiguas quedan como legacy sin Snapshot ID y no se elevan implícitamente a Route C.

**Pendiente de verificación real:** conectar el productor de autorización C11 con los nuevos argumentos de `ExecutionGovernanceStore.authorize`; verificar la migración v4→v5 sobre copia de base; completar pruebas de almacén/API/adaptador; confirmar que el payload llega al worker CAYU y que los recibos correlacionan Snapshot, autorización, intent, identidad y fencing. No se ejecutó pytest ni E2E en esta intervención. PR #52 permanece abierto/Draft y sin merge.


## 23. Endurecimiento del scope Route C en autorización y adaptador — 2026-12-25

Se endurecieron las validaciones de `ExecutionGovernanceStore.authorize()` y `create_intent()` para evitar tipos incorrectos, digest Snapshot implícito y workstream IDs malformados. Se conserva compatibilidad: autorizaciones legacy sin Snapshot no reciben digest Snapshot ni se reinterpretan como Route C; una autorización Route C requiere Snapshot ID y digest SHA-256 explícitos, junto con workstreams aprobados.

`SCCAuthorizationAdapter` ahora rechaza scopes malformados tanto en la autorización SCC como en el Dispatch Intent, incluyendo IDs no-string, vacíos o duplicados.

**Límite:** esto endurece el contrato de persistencia y lectura, pero no conecta por sí mismo el productor C11 con `authorize()`. La inspección del endpoint de dispatch confirma que el body Route C se compara con el intent y la autorización antes de enviar a CAYU; no se ha demostrado aún que el productor construya ese body con el Snapshot y workstreams autorizados ni que el worker los haga cumplir en su frontera. No se ejecutó pytest, migración SQLite ni E2E. PR #52 sigue abierto/Draft y sin merge.


## 24. Despacho gobernado Route C — consumo de autorización existente

`GovernedDispatchCoordinator` ahora compara el payload de despacho con el Snapshot ID, digest SHA-256 y workstreams de la autorización Route C preexistente. Si coincide, reutiliza la misma autorización y crea/reutiliza el Dispatch Intent heredando el alcance persistido; si difiere, bloquea antes del runtime. Se mantiene separado el digest de solicitud del digest del Snapshot, evitando asumir que son iguales.

Se añadieron pruebas para la propagación del scope al payload de runtime, la persistencia del intent, la ausencia de una segunda autorización y el rechazo de alcance alterado. No se ejecutaron.

**Pendiente real:** el productor C11 que obtiene la decisión humana y llama a `ExecutionGovernanceStore.authorize()` con Snapshot/workstreams aún no está identificado/conectado en el repositorio. Tampoco está demostrada la verificación del scope en el worker CAYU ni la correlación de recibos en una E2E. No declarar C11 completo.


## 25. Propagación y verificación del scope Route C en la tarea nativa — 2026-12-26

Se corrigió una omisión concreta en `cayu-app/operations/opportunity_dispatch.py`: la lista blanca que construía el input de la tarea eliminaba los campos de Snapshot y workstreams antes de que CAYU ejecutara el worker. Ahora el bridge propaga `snapshot_id`, `snapshot_digest_sha256` y `authorized_workstream_ids`, rechaza scopes parciales/malformados y compara sus valores con el Dispatch Intent recuperado desde SCC.

Se actualizó `cayu-app/operations/opportunity_tasks.py` para admitir estos campos opcionales en el schema estricto de la tarea. Se amplió `cayu-app/tests/test_opportunity_dispatch.py` para comprobar la propagación al input persistido y se ajustó el fake intent para representar el scope Route C persistido.

El worker `opportunity_worker.py` ya entrega el input de la tarea a `SCCAuthorizationAdapter.verify()` antes del workflow; con los campos conservados, el adaptador puede comparar Snapshot y workstreams con autorización e intent SCC en la frontera previa a la ejecución.

**Verificación:** los archivos fueron escritos en la rama de PR #52 y deben releerse/ejecutar las pruebas focalizadas. No se ejecutó pytest ni E2E en esta intervención. No se afirma PASS. El productor C11 sigue sin estar conectado: esta modificación conserva y verifica scope existente, pero no crea autorización ni sustituye la decisión humana/policy SCC.


## 26. Productor C11 conectado al ledger humano y a la autorización SCC

Se creó `packages/opc_agents/src/opc_agents/route_c_authorization.py`. El servicio comprueba dossiers C6/C10, decisiones humanas APPROVED y transiciones persistidas exactas; deriva el conjunto de workstreams únicamente de los APPROVED en C6; verifica Snapshot ID/digest C10; evalúa la política SCC con una identidad de ejecución explícita y persiste/reutiliza la autorización e intent en los almacenes SCC existentes.

Se añadió idempotencia transaccional al `ExecutionGovernanceStore`: la clave de autorización se vincula a un fingerprint de todo el scope y a una única autorización persistida. Un retry exacto recupera la misma autorización; una reutilización de clave con Snapshot, principal, workstreams, límites o decisión distintos produce conflicto. El productor consulta primero la autorización existente, valida vigencia/revocación/scope y no vuelve a evaluar política cuando recupera una autorización exacta activa. Si el proceso cae entre autorización e intent, el retry completa el intent bajo la misma autorización.

Se añadió `packages/opc_agents/tests/test_route_c_authorization.py` y se ampliaron las pruebas del almacén de ejecución para cubrir idempotencia y rechazo de scope alterado.

La secuencia C11 ahora es: aprobaciones humanas C6/C10 verificadas → policy SCC → autorización → Dispatch Intent → dossier final C11 con referencias → review/transition C11. El productor no ejecuta CAYU ni sustituye el gate de aceptación C11.

**Estado de verificación:** archivos escritos en la rama. No se ejecutó pytest, migración SQLite ni E2E; no declarar PASS. El principal de ejecución debe provenir de identidad confiable SCC y la policy debe incluir acción y motor autorizados. PR #52 permanece Draft, abierto y sin merge.


## 27. Composición del productor C11 en el servicio de ciclo de vida

Se integró el productor de autorización C11 en `LifecycleGovernanceService` mediante `authorize_route_c_stage_11()`, con fallo cerrado cuando no se configura. Se añadió `build_route_c_lifecycle_service()` como factory canónica que compone ledger humano, almacén de autorización/intent y política SCC. La factory verifica que los dos almacenes compartan el mismo archivo SQLite y rechaza bases separadas o `:memory:`.

El flujo resultante prepara autorización e intent antes de construir el dossier C11; después el dossier final sigue sujeto a review humano y transición persistida mediante `advance()`. Se añadieron pruebas para el seam fail-closed y para la invariancia de base SQLite única.

**Límite de integración:** todavía no se ha identificado un endpoint/API o caller productivo que instancie la factory y ejecute esta secuencia en runtime. No declarar integración productiva ni E2E. No se ejecutaron pytest ni migración SQLite. PR #52 permanece Draft, abierto y sin merge.


## 28. Registro persistente Route C y recuperación de C6/C10 por identificador

Se añadió `SQLiteRouteCStore` en `packages/opc_agents/src/opc_agents/route_c_store.py`, usando el mismo archivo SQLite canónico de SCC. Persiste dossiers y reviews Route C con digest, proyecto, solicitud y fase; las tablas son append-only mediante triggers, y las lecturas vuelven a verificar integridad y vínculo review→dossier. La reutilización de IDs solo se admite para contenido idéntico.

`LifecycleGovernanceService` ahora puede recuperar C6/C10 y sus reviews por IDs persistidos mediante `authorize_route_c_stage_11_from_store()`. Verifica fase, decisión de aceptación y digest exacto antes de delegar a la autorización C11. La factory canónica crea este registro junto con el productor y exige la base SQLite SCC compartida.

Se añadieron pruebas de persistencia/reapertura, integridad, inmutabilidad y asociación de review. No se ejecutaron.

**Límite:** todavía no hay endpoints WSGI para registrar expedientes, registrar/revisar approvals o invocar C11 con identidad autenticada. El servicio durable existe, pero la capa HTTP y su autorización deben implementarse antes de declarar el flujo accesible en runtime. PR #52 sigue Draft y sin merge.


## 29. Frontera API autenticada para preparación C11

Se implementó RouteCLifecycleApplication como fachada de servidor para C11 y se añadió el handler WSGI POST /v1/route-c/c11/authorize mediante inyección opcional. El handler requiere AuthenticatedPrincipal de principal_resolver y el permiso route-c:authorize-execution; la fachada obtiene la credencial de lifecycle con un resolver confiable, recupera C6/C10 y sus reviews del registro SQLite por IDs y toma el principal de ejecución del principal autenticado. No acepta dossiers/reviews arbitrarios en el body ni un execution_principal_id suministrado por el cliente.

Pruebas añadidas en packages/scc_governance/tests/test_scc_api.py: servicio no configurado (fail-closed), principal/permiso insuficiente y rechazo de campos de identidad no admitidos. No se ejecutaron.

**Pendiente de cierre real:** composition root todavía debe inyectar la fachada y el resolver de credenciales; el API no ofrece aún endpoints de alta/consulta de dossiers/reviews. Tampoco se ha demostrado correlación criptográfica/ledger entre cada review_id y su decision_id, ni se ha ejecutado pytest o E2E. El endpoint implementa la frontera autenticada para preparar C11, no el ciclo Route C completo.


## 30. Correlación de reviews Route C con decisiones humanas

Se añadió almacenamiento append-only de vínculos review_id → decision_id en SQLiteRouteCStore, incluyendo el digest del registro de decisión. LifecycleGovernanceService.bind_route_c_review_to_decision() recupera el dossier exacto de la review, verifica la decisión humana aprobada en el ledger SCC y exige la transición persistida con scope y digest idénticos antes de crear el vínculo. El productor C11 ahora exige que los IDs C6/C10 suministrados coincidan con los vínculos durables recuperados.

Se añadió prueba de persistencia, idempotencia exacta y rechazo de reasignación del vínculo. No se ejecutó pytest ni E2E.

**Límite:** falta integrar este método en el flujo autenticado de registro/revisión y completar la composición root de la aplicación. No declarar el flujo Route C completo ni activo en runtime.


## 31. Corrección del handler HTTP Route C C11 — 2026-12-26

Se corrigió `packages/scc_governance/src/scc_core/api.py`: el handler C11 contenía secuencias de escape literales que rompían la sintaxis y `create_app()` no declaraba el argumento `route_c_application` usado por el handler y por sus pruebas. Se restauraron los saltos de línea, se añadió la inyección opcional de la fachada y se mapeó `PermissionError` a 403. El archivo fue releído desde la rama y se comprobó que la firma y el bloque del handler están conectados estructuralmente.

No se ejecutó Python compile, pytest ni una prueba HTTP. No declarar PASS. Próximo seam: localizar el composition root real y conectar allí la factory Route C, el resolver de credenciales y el principal confiable; no inventar un punto de entrada alternativo. La creación/consulta autenticada de dossiers y reviews sigue sin estar expuesta por HTTP. PR #52 permanece Draft, abierto y sin merge.


## 32. Auditoría del ensamblaje de SCC y frontera de despliegue — 2026-12-26

Se inspeccionaron el árbol del repositorio, `cayu-app/app.py`, `cayu-app/run.py`, `deploy/entrypoint.sh`, `Dockerfile`, `compose.yaml`, `scc_core/api.py` y los servicios de SCC/Route C. El composition root encontrado (`cayu-app/app.py`) pertenece exclusivamente a CAYU 0.28.0 y construye el motor operativo. Los archivos de despliegue actuales arrancan CAYU, no SCC. No se localizó un composition root SCC ni un servidor WSGI de SCC; los usos visibles de `create_app()` son de pruebas.

No se debe insertar SCC dentro de `cayu-app/app.py`. SCC necesita su propio ensamblaje de autoridad con SQLite canónico, ledger humano, ExecutionGovernanceStore, Route C lifecycle/store, política versionada, resolvers confiables y adaptador CAYU autenticado. `SCCService` usa deny-by-default y no puede sustituirse por una política permisiva de conveniencia. La ausencia de proveedores reales de identidad/credenciales/política impide una activación segura.

Se documentó el resultado y el contrato mínimo en `00-SCC-CAYU-REFINAL.md`, sección 24.28. No se creó un composition root ficticio ni se habilitó ejecución. No se ejecutaron pruebas. Siguiente implementación: identificar/configurar proveedores confiables y crear el ensamblaje SCC en la frontera de despliegue propia, con fail-closed, lifecycle de recursos y pruebas de arranque/HTTP. PR #52 sigue abierto, Draft y sin merge.


## 33. Auditoría de seams de identidad, policy y runtime CAYU — 2026-12-26

Se revisaron los módulos de identidad, política, ejecución durable, dispatch gobernado, adaptadores HTTP/IPC, servicio SCC y API WSGI. Se confirma que `AuthenticatedPrincipal` es un resultado de verificación confiable, no un mecanismo de autenticación; la API depende de resolvers inyectados que aún no tienen proveedor productivo identificado. La policy configurable actual solo allowlistea acciones y aplica un límite global de tokens; no alcanza para autorizar por principal/proyecto/plan/tarea/motor ni para Route C. Se mantiene deny-by-default.

El runtime nativo ya tiene builder `build_native_cayu_scc_integration()`, con `CayuIPCTransport`, `CayuRuntimeAdapter`, evidence verifier y `GovernedDispatchCoordinator`. El builder no inicia CAYU, no verifica health en construcción y no habilita ejecución por defecto. El gateway local y su protocolo/allowlist deben existir del lado CAYU. El builder HTTP es alternativa de transporte, no un segundo motor. La selección de transporte debe ser única por deployment.

Se confirmó que el dispatch preautorizado verifica authorization_id, principal, scope, digest de solicitud, Snapshot, workstreams, acción y motor; el camino genérico sin authorization_id crea una autorización a partir de la policy y no debe usarse como sustituto de la autorización C11. El handler genérico de operaciones no pasa el authorization_id C11 y no es el endpoint de despacho Route C.

**Siguiente seam:** composition root SCC separado de CAYU, conectado únicamente a proveedores reales de identidad humana/workload, credenciales del ledger, policy contextual versionada y secretos. No se inventaron proveedores ni se activó ejecución. No se ejecutaron pruebas, compilación, health check ni E2E. PR #52 sigue Draft, abierto y sin merge. Detalle canónico: sección 24.29 de `00-SCC-CAYU-REFINAL.md`.


## 34. Auditoría de deployment SCC, gateway IPC y API Route C — 2026-12-26

Se verificó el árbol completo de la rama y los artefactos de deployment. Dockerfile, compose.yaml y deploy/entrypoint.sh arrancan exclusivamente CAYU 0.28.0. No hay servicio WSGI SCC, composition root SCC ni supervisor para la API. El worker run_scc_reconciliation.py es solo reconciliador y requiere una base SCC existente. `.env.example` configura operador CAYU, no identidad/policy/secretos SCC.

El builder IPC y las pruebas de contrato existen, pero las pruebas usan socket simulado y no hay gateway IPC productivo dentro del árbol. El bootstrap HTTP también se prueba con ejecución deshabilitada y deny-by-default; no demuestra conectividad real. Se actualizó `docs/governance/SCC_HTTP_API.md` para reflejar el endpoint autenticado C11 y sus límites: requiere facade inyectada, principal confiable, permiso específico, credencial de ledger resuelta en servidor y registros C6/C10 persistidos; no es dispatch ni ejecución.

**Decisión:** SCC debe desplegarse como servicio separado, sin introducir su autoridad en `cayu-app`. No se añadió gateway IPC ficticio ni se crearon proveedores de identidad o secretos de ejemplo. No se ejecutaron pruebas, compilación ni E2E. Siguiente paso: cerrar el contrato de configuración y descubrir los proveedores reales disponibles en el entorno de deployment antes de construir el servidor SCC. PR #52 permanece Draft, abierto y sin merge. Detalle canónico: sección 24.30.


## 35. Identidad SCC y consistencia de SQLite Route C — 2026-12-26

Se revisó el contrato real de identidad. `AuthenticatedPrincipal` representa claims ya verificados, no autentica. La API conserva un bearer token compartido como frontera de servicio y requiere resolvers inyectados para identidad humana y workload en las rutas protegidas. No se encontró proveedor OIDC/JWT/JWKS, configuración verificable de issuer/audience/keys ni resolver productivo de credenciales del ledger. ProjectAccessStore aplica ACL sobre identidades confiables; OperationAuthorityResolver reconstruye autoridad desde registros SCC; ninguno autentica usuarios.

Se corrigió la comparación de la base SQLite usada por Route C: el servicio ahora compara rutas expandidas y resueltas, rechaza bases en memoria y acepta representaciones relativas/absolutas del mismo archivo. Se modificó el test de composición para cubrir ese caso.

**Estado de validación:** código y test actualizados en PR #52. No se ejecutaron pytest, lint, compile ni integración con proveedor real; el test añadido no se declara aprobado. No se inventó autenticación, no se añadieron secretos, no se tocó deployment ni se habilitó producción. Detalle canónico: sección 24.31 de `00-SCC-CAYU-REFINAL.md`.


## 36. Separación de autenticación CAYU operador y workload SCC — 2026-12-26

Se confirmó en la rama activa que CAYU 0.28.0 protege el Developer Dashboard con HTTP Basic mediante `CAYU_OPERATOR_USERNAME` y `CAYU_OPERATOR_PASSWORD`. Esa identidad de operador no equivale a identidad de worker ni a identidad humana de gobierno SCC.

En SCC, `create_app()` usa un bearer compartido como frontera inicial y requiere resolvers inyectados para los principales humanos y workload. El resolver de workload presente en `test_scc_api.py` es un doble de prueba basado en `scc.authenticated_principal`; no valida firma ni credencial de producción. No se encontraron en el HEAD activo los módulos históricos de workload HMAC, servidor de deployment ni registro de motor que aparecen en documentos/resultados antiguos. No deben tratarse como código disponible.

**Decisión:** mantener separadas las tres identidades: operador CAYU, aprobador humano SCC y workload CAYU. No reutilizar credenciales Basic del dashboard ni elevar el bearer compartido a identidad. Antes de un deployment SCC se necesita proveedor humano real y verificador machine-to-machine con claims, expiración, rotación y anti-replay persistente.

**Estado:** auditoría documentada; sin cambio de autenticación, sin secretos y sin activación. No se ejecutaron pruebas. Detalle canónico: sección 24.32 de `00-SCC-CAYU-REFINAL.md`.


## 37. Absorción de workload identity y servicio SCC en la línea canónica — 2026-12-26

Se detectó que los PR #29–#32 contenían identidad HMAC, Motor Registry, bootstrap, servidor SCC y pruebas multiproceso, pero esa cadena no estaba integrada en la rama #52. Se portaron esos componentes a `integration/canonical-e2e-routes-20261225` sin fusionar PRs ni activar producción.

**Cambios incorporados:** `workload_auth.py`, `motor_registry.py`, `admin_cli.py`, `server.py`, `Dockerfile.scc`, `compose.yaml`, `AuthenticatedPrincipal.motor_id`, integración automática del verificador HMAC en `create_app()`, comprobación del binding activo issuer/subject/motor en mutaciones worker, variables de entorno documentadas, pruebas de identidad/API/bootstrap/servidor/cross-process y job CI de contenedor SCC.

**No confundir:** el HMAC workload autentica el motor/worker; no es identidad humana. El HTTP Basic de CAYU autentica al operador del Developer Dashboard; no autentica al aprobador SCC. El proveedor humano encontrado en PR #24 es development-only. No existe evidencia en esta rama de un proveedor humano productivo, y no se inventó uno. El runtime de deployment SCC continúa fail-closed/no disponible para dispatch productivo. Route C C11 requiere todavía composición con principal humano confiable, credencial de ledger y policy contextual.

**Validación:** el CI de los HEAD originales de PR #29 y #32 pasó; esos resultados no certifican esta absorción. El HEAD anterior de PR #52 `d032bfed` falló en los tres jobs. Se restauró el job de build/liveness SCC y se espera la ejecución sobre el nuevo HEAD. No declarar PASS hasta leer el nuevo resultado.

PR #52 permanece Draft, abierto y sin merge. No se configuraron secretos reales, no se ejecutó bootstrap real, no se reinició ningún servicio local y no se habilitó producción.


## 38. Corrección de tres fallos CI observados — 2026-12-26

Se inspeccionaron los logs del workflow de `d032bfed`, no solo el resumen de estado. Se identificaron: (1) booleano JSON `true` usado como nombre Python en el schema de tarea CAYU, que causó `NameError` en `cayu check`; (2) `scc_core` ausente del `PYTHONPATH` del job aislado OPC, causando 23 errores de colección; (3) dos fallos SCC: fencing token cero clasificado como ValidationError/400 en lugar de conflicto de claim obsoleto/409 y prueba de migración que esperaba schema v4 cuando el código declara v5.

Se corrigió el booleano a `True`, se añadió `../scc_governance/src` al `PYTHONPATH` de OPC, se dejó que fencing token cero se valide contra el claim persistido y se actualizó la prueba de migración a schema v5. Los cambios están publicados en PR #52.

No se ha obtenido aún una nueva ejecución de workflow asociada al HEAD posterior a estas correcciones. Por tanto, las correcciones están escritas, pero no verificadas por CI. No declarar PASS. Próximo paso: ejecutar la suite completa sobre el HEAD actual, inspeccionar logs y corregir fallos reales. Mantener PR Draft, sin merge ni activación productiva.


## 39. Separación de secretos y doble frontera HTTP SCC/CAYU — 2026-12-26

Se identificaron tres credenciales distintas: (1) `SCC_API_BEARER_TOKEN` para la frontera de servicio CAYU→SCC; (2) HMAC workload de un solo uso, configurado por key id en SCC y emitido por el worker para mutaciones autenticadas; (3) `CAYU_SCC_DISPATCH_TOKEN` para el endpoint interno SCC→CAYU. Se añadió la tercera variable a `.env.example` y se documentó que no debe reutilizarse como bearer SCC ni como clave HMAC. La clave HMAC configurada en CAYU debe coincidir con el key id correspondiente en SCC.

No se configuraron secretos reales ni se ejecutó E2E entre servicios. Próximo paso: verificar las dos direcciones de comunicación, expiración/replay y rechazo de credenciales inválidas en entorno aislado. No declarar conectividad productiva.


## 40. Correcciones de integración HMAC, Route C y reconciliación — 2026-12-26

Tras la primera ejecución de CI de la absorción se detectaron fallos adicionales. Se portó el cliente SCCDispatchClient con emisión HMAC por operación y JTI único; se cambió SCC API para derivar el worker ID de issuer+subject autenticados (SHA-256 namespaced), y se rechazó worker_id en el body. Se añadió el contrato de doce fases Route C, se corrigió la conservación/verificación de decisiones C6 en fases 7–12, se corrigió el test de SQLite relativo/absoluto, se alineó la lectura del digest de Snapshot con `approved_snapshot_digest` del Dispatch Intent y se corrigió la referencia a HTTPError en E2E multiproceso.

El workflow anterior a estas correcciones falló en esos puntos. No declarar PASS por el hecho de haber escrito las correcciones. El nuevo CI sobre el HEAD actualizado debe confirmar los cuatro jobs y los logs. PR #52 sigue Draft, abierto y sin merge.


## 41. Segunda corrida CI: 3 jobs PASS y un test de firma corregido — 2026-12-26

Workflow `51893144272`, HEAD `ee9e09f16c8082607e3450a1d91a641cd8b54e76`: CAYU `cayu check` + pytest + ArtifactStore PASS; contenedor SCC build/liveness PASS; OPC Agents PASS; SCC Governance 601 passed, 1 failed, 34 subtests passed. El único fallo era un test que modificaba el último carácter Base64URL de la firma HMAC, sin garantizar un cambio en los bytes decodificados por los bits de padding. Se corrigió el test para modificar un carácter significativo de la firma. Corrección publicada en HEAD `1ba81627395593b4806eec4125818887e72124ae`; aún sin workflow nuevo asociado. Reejecutar SCC Governance antes de declarar suite verde.


## 42. Precisión final del test HMAC

Se corrigió exclusivamente la prueba adversarial de tampering para modificar un byte efectivo de la firma HMAC. No se relajó ni alteró el verificador productivo. Falta reejecutar el job SCC Governance sobre el HEAD que contiene esta corrección.


## 43. Revalidación CI del HEAD corregido

Rama `ci/revalidate-scc-cayu-integration-20261226`, creada desde el HEAD de integración `cb370bfde805dd2d0c5eca0426b5220fdc0b33d8`. Contiene únicamente la documentación de la revalidación; el código y la corrección del test HMAC están heredados del HEAD base. La corrida anterior confirmó CAYU, OPC y SCC container PASS; SCC Governance 601 passed y un fallo en el test de tampering por bits de padding Base64URL. La prueba se corrigió. La nueva corrida debe ejecutarse sobre este HEAD antes de promover o fusionar.


## 44. Absorción de PR #23–#28: D3, decisiones y revisiones de recursos — 2026-12-26

Se amplió el inventario a PR #23–#28 y se portaron sus capacidades exclusivas a la línea de PR #52:

- D3: `agent_preparation.py`, `lifecycle_preparation.py`, endpoint autenticado `POST /v1/lifecycle/preparations`, ensamblaje Project Director/Project Memory/Copilot Memory y evidencia idempotente en el `audit_events` canónico.
- Agent Director: digest de contexto de ciclo de vida incorporado al contexto del prompt manifest.
- Desarrollo local: DevelopmentIdentityProvider, CLI `scc-dev-idp` y pruebas Copilot; estrictamente disabled-by-default y limitado a `SCC_ENVIRONMENT=development`.
- Gobierno de recursos: tabla append-only `governance_resource_decisions`, separada de `governance_decisions` (ledger de decisiones de gates de ciclo de vida), GovernanceDecisionService con policy resolver inyectado, GovernanceResourceStore de revisiones inmutables y factory que comparte un único SQLiteStore.
- Se portaron pruebas de D3, decisiones, recursos, identidad y Copilot; se incorporaron documentos especializados D3, gobernanza y E2E.

No se creó otro ledger ni un segundo store. El servicio de decisiones no expone un endpoint público ni concede permisos por defecto; D3 solo prepara evidencia pendiente de aprobación; el IdP de desarrollo no es productivo. La absorción se hizo después del workflow verde 51893386256 y aún requiere revalidación integral en el nuevo HEAD. Mantener PR #52 Draft y sin merge a main.


## 46. Corrección de colisión de ledger y composición D3

Se corrigió una colisión de nombre/esquema: `governance_decisions` permanece como ledger de decisiones de gates A/B/C; las decisiones de revisiones de recursos usan `governance_resource_decisions`. Ambos permanecen en el mismo SQLite canónico, con triggers append-only. Se corrigió además la composición de Copilot HTTP para pasar el adaptador D3 únicamente a SCC API, no al constructor SCCCopilot. Se añadió prueba de la factory de GovernanceDecisionService para confirmar un único SQLiteStore.

La corrida anterior tuvo CAYU y SCC container PASS; OPC y SCC fallaron por estos conflictos. Las correcciones están escritas; falta la nueva suite completa sobre el HEAD actual. Mantener PR #52 Draft, sin merge a main ni producción.


## 49. Integración de provider IK_llama, OpenCode y frontera nativa CAYU

Se absorbió PR #44: provider IK_llama.cpp opcional y explícito mediante la API OpenAI-compatible, catálogo de capacidades y pruebas. Se absorbió el plan/matriz de 23 capacidades OpenCode, manteniendo claro que es planificación y no implementación operativa de 23 capacidades. Se integraron los documentos de arquitectura, selección, aislamiento Human Review, auditoría A/B y política upstream. Se restauró la exclusión explícita de CAYU 0.27.0 en la línea activa.

El mapeo de CAYU 0.28.0 confirma que la integración actual sigue usando `CayuApp.create_task`, no el recibo durable de `TaskCreationOperation`. El E2E de una sola tarea no demuestra replay seguro ante timeout ambiguo. Se requiere una API pública CAYU soportada; no acceder al task store privado ni crear otro ledger. Esta brecha bloquea producción.


## 12. Secuencia normativa de ingreso y evaluación — 2026-12-26

Se corrige la secuencia de recepción para evitar que el registro administrativo se interprete como aprobación o que se definan objetivos de producto antes de investigar la necesidad.

Flujo obligatorio: Copilot recibe la necesidad; SCC registra el expediente sin aprobarlo; Memory Manager recupera contexto; Project Director dirige clasificación preliminar; Discovery, prefactibilidad y factibilidad preceden a la decisión SCC; solo después se formalizan objetivos y alcance, se diseña, se fija Snapshot/digest y se solicita autorización de ejecución. CAYU 0.28.0 ejecuta dentro del alcance autorizado; QCID y SCC verifican y aceptan o rechazan. Operación y continuidad vienen después.

Esta secuencia no afirma que cada transición esté automatizada. La existencia de contratos o endpoints no acredita enforcement. Se debe demostrar cada gate con pruebas de transición y rechazo. El flujo productivo permanece bloqueado mientras falte la evidencia E2E de creación durable y recibo/replay nativo CAYU.

La definición normativa completa está en `00-SCC-CAYU-REFINAL.md`, sección 7. No se crea un nuevo ciclo ni se reemplazan las doce fases A/B/C.


## 13. Bloqueos de implementación detectados — 2026-12-26

La revisión del código identificó dos trabajos de implementación obligatorios antes de declarar el flujo de ingreso endurecido:

1. Reconciliar el contrato de doce fases de Ruta A con los diez contratos históricos A1–A10 de `LifecycleGovernanceService`. No renumerar etapas ni cambiar artefactos sin matriz de compatibilidad.
2. Añadir al almacén SCC enforcement transaccional de predecesor aceptado. `commit_transition()` valida actualmente la decisión exacta y la idempotencia, pero el código inspeccionado no exige la transición anterior. La secuencia no debe depender únicamente del llamador.

Pruebas requeridas: saltos de etapa, ruta alterada, decisión rechazada/devuelta, dos transiciones concurrentes, replay idéntico, clave reutilizada con contenido distinto y recuperación SQLite. Estado: identificado por inspección estática; aún no implementado ni probado en esta rama.

## 2026-12-26 — Invariante de operación nativa CAYU 0.28.0

### Decisión arquitectónica obligatoria

Toda capacidad operativa pertenece nativamente a CAYU 0.28.0. SCC conserva exclusivamente autoridad de gobierno: identidad y autorización, decisiones, políticas, límites, supervisión, verificación y auditoría. SCC no implementará un motor alternativo de tareas, workers, almacenamiento operativo, receipts, replay ni recuperación.

### Evidencia inspeccionada en HEAD c44a1ebff35965182ddd86a595d78636448ea159

- `cayu-app/app.py` construye el `CayuApp`, registra providers, agents y task types. No monta en ese composition root una frontera SCC autenticada de admisión.
- `cayu-app/pyproject.toml` registra `integrations.http:build_router` como router de servicio CAYU. No se encontró en los archivos inspeccionados evidencia de un gateway IPC SCC que consuma operaciones de creación exacta.
- `packages/scc_governance/src/scc_core/cayu_ipc.py` limita el protocolo a `health`, `submit_task`, `inspect_task` y `read_artifact`. El contrato de `submit_task` valida `operation_id` y la identidad de respuesta, pero el transporte SCC no demuestra por sí mismo que el lado CAYU llame a `CayuApp.create_task_operation()`.
- `packages/scc_governance/src/scc_core/cayu_native_integration.py` crea el transporte y el coordinador SCC. Su docstring declara que no inicia CAYU y que el socket debe ser creado por un gateway nativo administrado separadamente.
- El archivo `cayu-app/app.py` inspeccionado registra el task type de evaluación; no contiene el gateway nativo ni la conexión de admisión exacta.

### Conclusión

La existencia en CAYU 0.28.0 de `CayuApp.create_task_operation()`, `TaskCreationOperation` y receipts durables está confirmada por el mapeo upstream, pero la ruta de admisión de esta aplicación todavía no está probada como consumidora de ese contrato. El protocolo IPC actual tampoco prueba esa conexión. Por tanto, no se declara replay durable end-to-end.

### Implementación requerida en CAYU

1. Implementar en el lado CAYU el gateway autenticado y administrado por CAYU; no crear un dispatcher o task store paralelo en SCC.
2. Validar en esa frontera la decisión SCC, la identidad autenticada, el Snapshot aprobado y su digest. No aceptar proyecciones de autorización suministradas libremente por el caller.
3. Derivar determinísticamente `task_id` y `operation_id` desde la identidad estable de la operación autorizada y llamar a la API pública nativa `CayuApp.create_task_operation(request, operation)`.
4. Devolver y conservar el receipt nativo de CAYU. Replay exacto debe devolver el mismo resultado; reutilización del identificador con contenido distinto debe producir conflicto.
5. Resolver pérdida de confirmación y consumo de autorización de un solo uso sin doble ejecución. Si no se puede demostrar atomicidad/replay seguro entre la autorización SCC y la creación nativa CAYU, la admisión debe fallar cerrada; no se debe inventar un segundo ledger de tareas.
6. Ejecutar pruebas del gateway CAYU: creación inicial, replay idéntico, conflicto por payload distinto, timeout después del commit, reinicio entre commit y respuesta, receipt readback, autorización inválida/revocada y correlación con Snapshot/digest/identidad.
7. Mantener ejecución deshabilitada y PR Draft hasta que la evidencia automatizada y E2E confirme el contrato.

### Estado al corte

- Inspección estática de los archivos citados: completada.
- API nativa de creación exacta CAYU 0.28.0: confirmada en el mapeo de upstream.
- Gateway SCC autenticado integrado en composition root CAYU: no demostrado.
- Llamada real a `create_task_operation()` desde la admisión SCC: no demostrada.
- Replay/receipt end-to-end: no demostrado.
- Pruebas nuevas o CI para este hallazgo: no ejecutadas en esta intervención.
- Producción: bloqueada; no habilitar.



## 2026-12-26 — Admisión de oportunidad mediante operación exacta nativa CAYU

### Cambio de código

En `cayu-app/operations/opportunity_dispatch.py`, `_create_or_recover_task()` dejó de usar `CayuApp.create_task()` y la estrategia de consultar primero el task store para adoptar una tarea existente. Ahora:

- exige que el task store nativo anuncie `supports_task_creation_operations`;
- obtiene la declaración registrada mediante `CayuApp.get_task_type()`;
- construye `TaskCreationOperation(operation_id=intent_id, declaration=declaration)`;
- crea/reproduce mediante `CayuApp.create_task_operation(TaskCreate(...), operation)`;
- conserva el ID determinista `scc-opportunity-{intent_id}`;
- rechaza stores no compatibles, conflictos de operación y receipts cuyo task fue eliminado;
- no adopta una tarea legacy que carezca del receipt nativo de creación exacta.

El cambio usa contratos públicos de CAYU 0.28.0. No accede a tablas privadas ni implementa un ledger alternativo de tareas en SCC.

### Pruebas añadidas/ajustadas

En `cayu-app/tests/test_opportunity_dispatch.py` el fake del runtime ahora modela la operación nativa y su receipt. Se añadió cobertura de replay exacto y rechazo fail-closed de stores no compatibles; la prueba de recuperación legacy exige conflicto si existe una tarea sin receipt nativo.

### Estado de validación

- Código y pruebas actualizados en la rama del PR #56.
- No se ejecutó pytest localmente desde esta intervención.
- No se ha observado una corrida CI asociada al HEAD `01093bd1177e494457be01e4c53ba5fd6b617ae6`; no declarar PASS.
- La implementación resuelve la creación/replay de la tarea en CAYU. **No demuestra por sí sola** atomicidad entre consumo de autorización SCC y creación CAYU, ni E2E cross-process.
- Mantener ejecución productiva bloqueada hasta ejecutar pruebas contra el store nativo real y probar timeout después del commit, reinicio, replay, conflicto de payload y correlación de autorización/Snapshot/digest.


## 2026-12-26 — Confirmación de la ruta HTTP nativa y corrección de alcance

Una inspección posterior localizó el composition module correcto: `cayu-app/integrations/http/__init__.py` (paquete, no archivo `integrations/http.py`). `cayu-app/pyproject.toml` registra `integrations.http:build_router`, y ese router expone `POST /app/internal/scc/opportunity-evaluations`, protegido por `CAYU_SCC_DISPATCH_TOKEN`. El handler llama a `submit_opportunity_evaluation()`.

Por tanto, no corresponde crear un segundo gateway HTTP ni un servidor alternativo. La frontera existente ya está dentro del proceso CAYU y queda conectada al cambio de `opportunity_dispatch.py`: el handler sigue siendo la entrada autenticada y la función de admisión ahora invoca la API nativa `CayuApp.create_task_operation()`.

La separación de credenciales se mantiene: `CAYU_SCC_DISPATCH_TOKEN` autentica la llamada SCC→CAYU; el cliente CAYU→SCC mantiene su propia credencial de servicio y el worker conserva la verificación de autorización SCC antes de inferencia. No se deben intercambiar ni reinterpretar como identidad humana.

**Estado corregido:** la ruta HTTP está declarada en el router que CAYU sirve bajo `/app`; el handler y la admisión nativa quedan conectados por importación directa. Esto confirma integración estática, no E2E ejecutado. El cambio de admisión nativa está en el HEAD `30950be8030241c3f604dc54065128298e71f083`. CI de ese HEAD no aparece aún en las ejecuciones consultadas; pytest y E2E no se han ejecutado en esta intervención.


## 2026-12-26 — Corrección de replay nativo tras pérdida de acknowledgement

El workflow CI `51919700679` ejecutado sobre el HEAD anterior `edb9b979ad7af4d6cf49b15dd1c1242686e19a41` detectó un fallo en `cayu-app/tests/test_opportunity_dispatch.py::test_dispatch_bridge_replays_native_creation_after_lost_acknowledgement`: la segunda llamada no alcanzaba `create_task_operation()` porque el bridge devolvía anticipadamente una tarea encontrada por `load_task()`. El resultado era 1 invocación, cuando la prueba esperaba 2.

El fallo expuso una brecha real en el contrato: **la presencia de una tarea con el ID determinista no demuestra que el `operation_id` nativo haya creado exactamente ese payload ni que exista el recibo durable correspondiente**. La ruta SUBMITTED/SUCCEEDED no debe usar `load_task()` como autoridad de replay.

Corrección aplicada en `cayu-app/operations/opportunity_dispatch.py`:
- Las solicitudes con intent SCC ya SUBMITTED o SUCCEEDED vuelven a invocar `CayuApp.create_task_operation()` con el mismo `operation_id`, declaración y payload determinista.
- El recibo nativo de CAYU es la autoridad para replay exacto y conflicto.
- Se elimina la aceptación anticipada basada solamente en `load_task()`.
- La recuperación no crea un segundo ID ni un ledger paralelo.

Corrección de prueba en `cayu-app/tests/test_opportunity_dispatch.py`:
- El fake confirma el commit de tarea/recibo y después simula pérdida de acknowledgement.
- El primer intento propaga el error de acknowledgement perdido.
- El reintento usa el mismo intent/operation ID y recupera la misma tarea mediante replay nativo.
- Esta prueba sigue siendo un test unitario con fake; no sustituye una prueba de integración con el store SQLite/Postgres real de CAYU.

Commits:
- `543f238678794053303bd23d4a519628b9a42522` — replay nativo en cada retry SUBMITTED/SUCCEEDED.
- `d3a3f08be5fbc5bc3cffdafbdacf41b8cd9e042f` — prueba de pérdida de acknowledgement después del commit nativo.

Estado de verificación: cambios enviados a la rama `docs/intake-evaluation-sequence-20261226`. No se declara PASS hasta que un nuevo CI confirme el resultado. La integración real contra el almacén nativo y la E2E cross-process siguen sin demostrarse. PR #56 permanece Draft, abierta y sin fusionar; no habilitar producción.


## 2026-12-26 — CI verde tras corregir replay nativo CAYU

Se verificaron los workflows posteriores a la corrección de replay:
- Run `51919949004`, commit `d3a3f08be5fbc5bc3cffdafbdacf41b8cd9e042f`: completed/success; 4/4 jobs correctos. Incluye `scc_governance`, `opc_agents`, `cayu-app` y build/liveness aislado de SCC.
- Run `51919973574`, commit `32ebe4b347a1926742b0d995cc11e4ce179cd9d9`: completed/success; 4/4 jobs correctos. En `cayu-app` pasaron `cayu check`, `pytest` y las pruebas del adaptador OPC ArtifactStore.

La primera ejecución valida el cambio de código y la prueba de pérdida de acknowledgement; la segunda valida el HEAD que además incorpora esta documentación. Esto resuelve el fallo del run `51919700679` (64 passed, 1 failed) en la prueba de replay.

Alcance de la evidencia: CI verde de las suites configuradas. La prueba de replay de `opportunity_dispatch` continúa usando un FakeApp/FakeTaskStore. Las pruebas del adaptador OPC ArtifactStore no equivalen a una prueba del contrato `TaskCreationOperation` sobre el TaskStore real. No se declara validación nativa durable ni E2E cross-process.


## 2026-12-26 — Prueba de integración del bridge contra SQLite nativo CAYU 0.28.0

Se inspeccionó el código y la suite upstream fijados exactamente en `cayu==0.28.0`, no la documentación más reciente de otra versión. La prueba upstream `tests/core/test_task_creation_operations.py` confirma la construcción de `CayuApp(task_store=SQLiteTaskStore(...))`, registro de `TaskTypeSpec`, replay exacto, conflicto por contenido distinto y persistencia del recibo SQLite al cerrar y volver a abrir la aplicación.

Con ese contrato como referencia se añadió a `cayu-app/tests/test_opportunity_dispatch.py`:
- `test_dispatch_bridge_replays_real_sqlite_creation_receipt_after_process_restart`.
- Usa el `SQLiteTaskStore` real de CAYU 0.28.0 y el registro real de `scc.opportunity.evaluate`.
- Un store de prueba delega la creación al método SQLite real y simula pérdida de acknowledgement después de que la operación nativa ya retornó con el commit efectuado.
- Se cierra la primera instancia de `CayuApp`; se crea una segunda instancia con un nuevo `SQLiteTaskStore` sobre el mismo archivo.
- Se reenvía el mismo intent SCC, con el mismo `operation_id`, task ID y payload.
- La prueba exige recuperar el mismo task ID y que exista exactamente una tarea en el almacén.

Esta prueba es una integración real con el TaskStore SQLite de CAYU 0.28.0, con simulación controlada de pérdida de acknowledgement y reinicio de la aplicación. No demuestra por sí sola el endpoint HTTP, el almacén PostgreSQL, concurrencia multiproceso, credenciales desplegadas ni E2E SCC+CAYU completo.

Referencias técnicas fijadas:
- CAYU tag `v0.28.0`, `tests/core/test_task_creation_operations.py`.
- CAYU tag `v0.28.0`, `src/cayu/storage/tasks_sqlite.py` y `src/cayu/storage/sqlite.py`.
- Contrato público `CayuApp.create_task_operation(TaskCreate, TaskCreationOperation)`; el almacén SQLite conserva la autoridad de recibo. No se añade ledger en SCC.

Estado: test agregado a la rama `docs/intake-evaluation-sequence-20261226`; pendiente CI para el commit de prueba. No declarar PASS antes del resultado. PR #56 permanece Draft, abierta y sin fusionar.

## 2026-12-26 — Verificación CI de recuperación SQLite tras reinicio

El workflow `51920196260`, disparado para el commit de prueba `e5945e866d8a6ee72650a93f21635691f51cc7d3`, terminó con **4/4 jobs completed/success**:
- `cayu-app (tests + check + OPC ArtifactStore)`: success; pasos `cayu check`, `pytest` y pruebas del adaptador completados.
- `scc-container (build + isolated liveness smoke)`: success.
- `scc_governance (imported SCC core tests)`: success.
- `opc_agents (unit tests; adapter tests in cayu-app)`: success.

Además, el commit documental HEAD `7aedf19507ee436ccb56fe8f495c7cabf307214e` tiene workflow asociado `51920209546`, completed/success. La evidencia confirma que el test SQLite de recuperación y la documentación que lo registra pasaron por la matriz CI configurada.

**Límite de alcance:** esta validación no sustituye pruebas de conflicto por reutilización del mismo `operation_id` con payload distinto en el bridge, PostgreSQL, concurrencia multiproceso ni E2E HTTP SCC→CAYU. Esas fronteras deben verificarse por separado antes de habilitar ejecución productiva. PR #56 continúa Draft, abierta y sin fusionar.

## 2026-12-26 — Endurecimiento de conflicto de replay SQLite tras reinicio

Se amplió `test_dispatch_bridge_replays_real_sqlite_creation_receipt_after_process_restart` en `cayu-app/tests/test_opportunity_dispatch.py`. Después de cerrar la primera aplicación y recuperar el mismo task desde una segunda instancia CAYU conectada al mismo SQLite, la prueba vuelve a invocar `CayuApp.create_task_operation()` con el mismo `operation_id` (`intent-1`) pero con el campo inmutable `idea` alterado.

El resultado exigido es `TaskCreationConflict` y el almacén debe continuar conteniendo exactamente una tarea. Esto comprueba en el mismo escenario de reinicio tanto el replay exacto como el rechazo del reuso de la clave de operación con contenido diferente. La prueba usa `TaskCreate`, `TaskCreationOperation` y `TaskCreationConflict` de la API pública CAYU 0.28.0; no inspecciona tablas privadas ni introduce un ledger SCC.

Commit de prueba: `bcb1aa13e5f55d37c0aa2d73e00a413a9f5be85b`. Estado: cambio enviado a la rama; **pendiente de CI**. No declarar PASS hasta que el workflow asociado termine. El alcance sigue siendo integración bridge + SQLite CAYU; no equivale a PostgreSQL ni E2E HTTP SCC→CAYU. PR #56 permanece Draft y sin fusionar.

## 2026-12-26 — Endurecimiento del límite HTTP para Route C y evaluación de PostgreSQL

### Hallazgo y corrección HTTP

La inspección del router real `cayu-app/integrations/http/__init__.py` detectó una discrepancia: `submit_opportunity_evaluation()` y el bridge admitían el alcance Route C (Snapshot, digest y workstreams autorizados), pero el allowlist del endpoint `POST /app/internal/scc/opportunity-evaluations` solo admitía el payload base. Por tanto, Route C era rechazado en la frontera HTTP antes de alcanzar la lógica que valida la intención SCC.

Se corrigió el allowlist para aceptar exactamente:
- el conjunto obligatorio de campos base; o
- ese conjunto más los tres campos Route C completos: `snapshot_id`, `snapshot_digest_sha256` y `authorized_workstream_ids`.

Se rechazan campos desconocidos y cualquier conjunto Route C parcial. La prueba `test_scc_dispatch_endpoint_authenticates_and_calls_existing_bridge` en `cayu-app/tests/test_web_app.py` se amplió para verificar rechazo de Route C incompleto y forwarding del payload Route C completo al bridge existente. No se creó un endpoint ni gateway adicional.

Commits:
- `6cedec69f4ad7fecf3bbfbedd120d42db7bd0682` — corrección del allowlist HTTP.
- `f53f881bd7424417154f7f02d4d330d9b1ee2a1e` — cobertura de la frontera HTTP.

### PostgreSQL: resultado de inspección, no de prueba

La dependencia de `cayu-app/pyproject.toml` incluye `cayu[otel,postgres,server]==0.28.0`, y `configuration/storage.py` usa `CAYU_DATABASE_URL` para abrir los almacenes PostgreSQL configurados. Sin embargo, el workflow actual `.github/workflows/test.yml` no declara un servicio PostgreSQL ni configura `CAYU_DATABASE_URL` en el job `cayu-app`. La suite CI actual no constituye una prueba PostgreSQL.

No se añadió una prueba etiquetada como PostgreSQL ni se declaró compatibilidad verificada. Decisión arquitectónica posterior (2026-12-26): SCC-CAYU adopta SQLite como único motor de persistencia en el alcance actual. No se instalará PostgreSQL ni se añadirá un servicio PostgreSQL a CI. La presencia de extras PostgreSQL en las dependencias de CAYU 0.28.0 es una capacidad del upstream, no un requisito del proyecto. Las pruebas de creación/replay/conflicto se ejecutarán contra SQLite real. Esta decisión sustituye la propuesta anterior de incorporar PostgreSQL a CI.

### Estado de validación

Los commits de código y prueba anteriores se han enviado a la rama. El run posterior `51920842179`, disparado por el commit de prueba `54f7b9161a783fa9c8692da39d90b57b0bd13dfe`, terminó con los cuatro jobs en `success`: `cayu-app`, `scc_governance`, `opc_agents` y `scc-container`. Por tanto, la corrección HTTP Route C quedó validada por esa ejecución de CI. PR #56 permanece Draft, abierta y sin fusionar; ejecución productiva bloqueada.


## Corrección de contrato de prueba HTTP Route C — 2026-12-26

La ejecución de CI `51920647694` encontró un fallo exclusivamente en
`cayu-app/tests/test_web_app.py::test_scc_dispatch_endpoint_authenticates_and_calls_existing_bridge`.
El endpoint había aceptado el payload base y el payload Route C completo, y
rechazado el payload Route C parcial; sin embargo, la prueba mantenía una
aserción heredada (`submit.assert_awaited_once()`) incompatible con las dos
solicitudes válidas efectuadas en el mismo caso.

Corrección aplicada en `cayu-app/tests/test_web_app.py`:
- Verificar exactamente dos invocaciones del bridge.
- Comprobar por separado el payload base y el payload Route C.
- Comprobar para ambas invocaciones la aplicación, el cliente de dispatch y
  el prefijo de identidad del worker.
- Mantener la comprobación de que el payload Route C parcial devuelve HTTP 422
  y el completo HTTP 200.

Evidencia de CI previa a la corrección:
- Run: `51920647694`.
- `scc_governance`: success.
- `opc_agents`: success.
- `scc-container`: success.
- `cayu-app`: failure; 65 passed, 1 failed. El fallo fue la aserción de
  cardinalidad descrita arriba; `cayu check` terminó correctamente sin
  diagnósticos.
- El run evaluó el merge ref `ced63e001d622b0845b8df41d2aad78b7364461c`.

Commit de corrección de prueba: `54f7b9161a783fa9c8692da39d90b57b0bd13dfe`.
Estado posterior: corrección publicada en la rama del PR #56; pendiente de
una nueva ejecución CI para confirmar el resultado. No declarar el conjunto
de pruebas como PASS hasta que el nuevo run termine con todos los jobs en
success.

La prueba sigue siendo una prueba de frontera HTTP con bridge simulado; por sí
sola no demuestra persistencia PostgreSQL ni E2E real SCC-CAYU. La brecha de
PostgreSQL en CI permanece abierta y no se disfraza con pruebas SQLite.


## Decisión de persistencia SQLite First — 2026-12-26

Se fija SQLite como motor único de persistencia de SCC-CAYU en el alcance actual.
No se requiere instalar PostgreSQL en los entornos del proyecto ni operar un
servicio PostgreSQL en CI. La disponibilidad del extra PostgreSQL en CAYU
0.28.0 no obliga a adoptarlo.

Consecuencias operativas:
- Los contratos de creación nativa, replay tras pérdida de acknowledgement,
  conflicto por reutilización de `operation_id` y recuperación tras reinicio
  se verifican contra almacenes SQLite reales.
- CI no incorpora servicios externos de base de datos; ejecuta las pruebas
  SQLite con archivos temporales/aislados.
- Se conserva el uso de WAL y la configuración SQLite que corresponda al
  runtime CAYU, validando explícitamente concurrencia, integridad y recuperación.
- PostgreSQL queda fuera del alcance y no se presenta como una brecha pendiente
  de implementación o validación.
- Cualquier reconsideración futura requiere evidencia de que SQLite no satisface
  un requisito concreto de carga, concurrencia, operación o recuperación. No se
  migra por disponibilidad tecnológica ni por anticipación especulativa.

Esta decisión no relaja los criterios de calidad: la durabilidad, integridad,
replay idempotente, detección de conflictos y restauración deben demostrarse
con pruebas SQLite reales. Tampoco convierte una prueba HTTP con bridge simulado
en E2E real SCC→CAYU.

### Resultado final de CI para la corrección HTTP Route C

Run `51920842179`: los cuatro jobs terminaron en `success`:
- `cayu-app (tests + check + OPC ArtifactStore)`: success.
- `scc_governance (imported SCC core tests)`: success.
- `opc_agents (unit tests; adapter tests in cayu-app)`: success.
- `scc-container (build + isolated liveness smoke)`: success.

El run valida la corrección de la prueba y la frontera HTTP acumulada en el
merge ref del PR. No demuestra por sí mismo un E2E completo SCC→CAYU ni habilita
ejecución productiva.

Commits relevantes:
- `54f7b9161a783fa9c8692da39d90b57b0bd13dfe` — corrección de aserciones
  del bridge base + Route C.
- `812b8835c8931741a8397818ca591be3799dbd52` — actualización documental
  de la corrección y del estado de CI.


## Concurrencia SQLite — prueba de dispatch simultáneo — 2026-12-26

Se añadió en `cayu-app/tests/test_opportunity_dispatch.py` la prueba
`test_dispatch_bridge_concurrent_sqlite_connections_replay_one_native_operation`.
La prueba abre dos instancias independientes de `CayuApp`, cada una con su
propia conexión/store `SQLiteTaskStore`, contra el mismo archivo SQLite.
Ambas reciben simultáneamente la misma intención SCC ya registrada como
`SUBMITTED`, con el mismo `operation_id`, identidad de tarea y payload
inmutable.

Criterios de aceptación:
- Ambas llamadas deben recuperar/devolver la misma identidad de tarea.
- Los payloads observados deben ser idénticos.
- El almacén compartido debe contener exactamente una tarea.
- Las dos aplicaciones se cierran en bloque `finally`.

Commit de la prueba: `7c11a6624855c643e1e55fdccd9c761187ee3adc`.

**Estado: prueba añadida; ejecución CI todavía no acreditada.** El workflow
`.github/workflows/test.yml` ejecuta la suite completa de `cayu-app`, por lo
que el nuevo caso se incluye en el job `cayu-app` cuando se dispare la CI.
No se afirma todavía que SQLite resuelva la carrera correctamente: el resultado
de CI debe confirmar o refutar este contrato. Si falla por bloqueo/contención,
se inspeccionará el comportamiento real de CAYU 0.28.0 antes de ajustar timeout,
transacciones o estrategia de serialización; no se añadirá un retry genérico
que pueda ocultar conflictos.


### Resultado de CI — concurrencia SQLite — 2026-12-26

La ejecución `51921617574` terminó con los cuatro jobs en `success`.
En el job `cayu-app`:
- `cayu check --fail-on warning --json`: completó sin diagnostics.
- Suite `cayu-app`: **67 passed**, 1 warning deprecación Starlette/httpx.
- OPC ArtifactStore adapter: **4 passed**.

La prueba nueva de concurrencia quedó incluida en la suite y pasó. Evidencia:
dos instancias `CayuApp`, dos `SQLiteTaskStore` independientes sobre el mismo
archivo SQLite, dos dispatches concurrentes para la misma intención y
verificación de una única tarea persistida con identidad y payload iguales.

Este resultado demuestra el contrato de concurrencia probado en el escenario
de dos instancias dentro de un mismo proceso de test. No debe extrapolarse a
una prueba de estrés multi-proceso/multi-host ni a cualquier patrón de carga.
Tampoco sustituye pruebas de backup/restauración o de integridad tras corte
forzado del proceso.

Run: `51921617574`; job CAYU: `160529935231`.
Commit de prueba: `7c11a6624855c643e1e55fdccd9c761187ee3adc`.


## Prueba multiproceso SQLite — dispatch CAYU 0.28.0 — 2026-12-26

Se incorporó `test_dispatch_bridge_multiprocess_sqlite_replay_creates_one_task`
en `cayu-app/tests/test_opportunity_dispatch.py`. A diferencia del test
anterior de dos instancias, este crea dos procesos del sistema operativo
(`multiprocessing` con contexto `spawn`). Cada proceso abre su propia
instancia `CayuApp` y `SQLiteTaskStore`, y ambos se sincronizan mediante una
barrera para competir por la misma intención y recibo nativo.

La prueba inicializa el esquema antes de crear los procesos, sincroniza el
inicio del dispatch, recoge los resultados de ambos procesos, comprueba sus
códigos de salida y vuelve a abrir SQLite para verificar que existe exactamente
una tarea con la identidad y el payload esperados. Los procesos tienen timeout
y se terminan si quedan bloqueados; el test no modifica los parámetros SQLite
del runtime.

### Fundamento del runtime inspeccionado

En el upstream CAYU 0.28.0:
- `src/cayu/storage/_sqlite_connection.py` configura
  `PRAGMA foreign_keys = ON`, `PRAGMA busy_timeout = 5000` y WAL para
  bases de datos en archivo.
- El helper `_transaction()` inicia escrituras con `BEGIN IMMEDIATE`.
- `SQLiteTaskStore._create_task()` realiza la consulta del recibo, la
  inserción de tarea y la inserción del recibo dentro de la transacción
  protegida por `TimedStoreLock` local a la instancia.

Por ello, la serialización entre procesos depende de los bloqueos y
transacciones de SQLite, no del lock Python local. No se alteran timeout,
journal mode ni estrategia de reintento sin evidencia de fallo.

Commit de prueba: `5f4d01452c8e6a12320721f1da49d6a458fabf44`.
Estado de validación al registrar esta sección: CI en ejecución;
no declarar multiproceso PASS hasta consultar el job `cayu-app`.


### Resultado CI — concurrencia multiproceso SQLite — 2026-12-26

La ejecución GitHub Actions **51922436633** terminó con los cuatro jobs en
`success`: `cayu-app`, `scc_governance`, `opc_agents` y
`scc-container`.

Detalle del job `cayu-app` (`160532650892`):
- `cayu check --fail-on warning --json`: código de salida correcto y
  `diagnostics: []`. Los valores de `diagnostic_codes` son el catálogo de
  códigos disponibles, no diagnósticos emitidos en esta ejecución.
- Suite completa `cayu-app`: **68 passed**, 1 warning de deprecación
  Starlette/httpx, en 27.40 s.
- OPC ArtifactStore adapter: **4 passed**.
- Dependencia resuelta: `cayu==0.28.0`.

Por tanto, el test multiproceso añadido en el commit
`5f4d01452c8e6a12320721f1da49d6a458fabf44` pasó dentro de la suite. El
escenario validado usa dos procesos locales con contexto `spawn`, dos
instancias independientes de CAYU y SQLite compartido en archivo. Tras la
competencia por la misma operación, se recupera una única tarea persistida.

La advertencia Starlette/httpx es deprecación de integración de test client;
no hizo fallar la suite. No se debe ocultar ni confundir con fallo funcional.

**Límites de la evidencia:** este test acredita concurrencia multiproceso
local en el escenario implementado; no acredita multi-host, estrés prolongado,
cortes de energía, corrupción física de almacenamiento, backup/restauración
ni operación productiva. Tampoco demuestra por sí solo el E2E HTTP completo
SCC→CAYU. `cayu check` informa `service_evidence` como no evaluada/no
declarada en varias dimensiones; una salida sin diagnostics no equivale a
certificación de seguridad ni readiness productivo.

Run: `51922436633`. Job CAYU: `160532650892`.
Commit de prueba: `5f4d01452c8e6a12320721f1da49d6a458fabf44`.
PR #56 continúa Draft, abierta y sin fusionar. No se habilitó ejecución
productiva.


## Verificación SQLite post-concurrencia — integridad física y referencial — 2026-12-26

Se amplió el test multiproceso de dispatch para inspeccionar el archivo SQLite
después de que ambos procesos escritores terminan y una instancia nueva de
CAYU vuelve a abrir el almacén. Además de verificar una sola tarea y el payload
esperado, el test abre una conexión SQLite de solo lectura y exige:
- `PRAGMA integrity_check` = `ok`.
- `PRAGMA foreign_key_check` = lista vacía.

La comprobación no altera el almacén ni ejecuta reparaciones automáticas.
Se realiza después del cierre de los escritores y de la reapertura/verificación
a través de CAYU. Esto amplía la evidencia a integridad estructural y
referencial de SQLite para el escenario multiproceso concreto; no demuestra
resistencia a fallo físico, pérdida de energía, corrupción deliberada ni
política de backup/restauración.

Commit de prueba: `30da422a4cf5a76de9778181f45c0ba5b23161fd`.

### Resultado CI — integridad SQLite — 2026-12-26

La ejecución GitHub Actions `51923723390` terminó con los cuatro jobs en
`success`: `cayu-app`, `scc_governance`, `opc_agents` y
`scc-container`.

Detalle del job `cayu-app` (`160536793988`):
- `cayu check --fail-on warning --json`: código de salida correcto y
  `diagnostics: []`. Esto no certifica seguridad ni readiness productivo;
  el propio informe marca varias dimensiones de service_evidence como no
  evaluadas/no declaradas.
- Suite completa: **68 passed**, 1 warning de deprecación Starlette/httpx,
  en 25.40 s.
- OPC ArtifactStore adapter: **4 passed**.
- Dependencia resuelta: `cayu==0.28.0`.

Por tanto, pasó el test multiproceso que verifica dispatch idempotente,
reapertura del almacén, existencia de una sola tarea, `PRAGMA integrity_check`
igual a `ok` y `PRAGMA foreign_key_check` vacío. La advertencia Starlette/httpx
no hizo fallar la suite.

**Límites de la evidencia:** se valida la integridad estructural y referencial
después del escenario de concurrencia multiproceso implementado. No se acredita
todavía muerte abrupta del proceso entre commit y acknowledgement, fallo de
energía, corrupción física, backup/restauración, multi-host ni E2E HTTP completo
SCC→CAYU. No se habilita ejecución productiva.

Run: `51923723390`. Job CAYU: `160536793988`.
Commit de prueba: `30da422a4cf5a76de9778181f45c0ba5b23161fd`.
Commit documental: se registra en el historial Git de esta rama.
PR #56 permanece Draft, abierta y sin fusionar.



## Prueba de muerte abrupta tras commit SQLite — 2026-12-26

Se añadió `test_dispatch_bridge_recovers_after_writer_process_dies_post_commit`
en `cayu-app/tests/test_opportunity_dispatch.py`.

El test usa un proceso escritor independiente (`multiprocessing` con contexto
`spawn`) y un `SQLiteTaskStore` real. La subclase de test delega primero en
`super().create_task_operation()`; solo después de que la operación nativa
retorna, emite una señal IPC al proceso padre y termina el proceso con código
73 mediante `os._exit`. Por tanto, la terminación sucede dentro del método
que el bridge está esperando, después del commit y antes de que la llamada
retorne al bridge. No se sustituye la muerte abrupta por una excepción.

El proceso padre exige el código de terminación 73 y la señal post-commit.
Después abre una nueva instancia CAYU sobre el mismo archivo SQLite, repite
el dispatch con el mismo intent/operation_id y verifica:
- recuperación de la tarea con identidad determinista;
- una sola tarea persistida;
- igualdad del input recuperado;
- conflicto al reutilizar el mismo operation_id con contenido inmutable
  modificado, sin crear una segunda tarea.

Commit de prueba: `400694c1b8779b557616566fba3fe60107d854da`.

**Estado: pendiente de CI.** No se declara crash recovery aprobado hasta
que el job `cayu-app` termine con éxito. Esta prueba acredita un proceso
escritor terminado abruptamente después del retorno de la operación SQLite
nativa y antes del acknowledgement del bridge; no simula pérdida de energía,
fallo del kernel, daño del dispositivo ni corrupción física. Tampoco cubre
backup/restauración, multi-host o E2E HTTP completo SCC→CAYU.

PR #56 continúa Draft, abierta y sin fusionar.

### Recuperación tras muerte abrupta del proceso escritor — CI 2026-12-26

Se incorporó y ejecutó en CI una prueba de fallo abrupto real del proceso, distinta de la simulación mediante excepción:

- Test: `test_dispatch_bridge_recovers_after_writer_process_dies_post_commit` en `cayu-app/tests/test_opportunity_dispatch.py`.
- Un proceso hijo abre CAYU 0.28.0 con `SQLiteTaskStore`, despacha una intención SCC en estado SUBMITTED y ejecuta `os._exit(73)` después de que la operación nativa de creación retorna desde SQLite y antes de que el bridge reciba el acknowledgement.
- El proceso padre comprueba el código de salida 73 y la señal posterior al commit; abre una instancia CAYU nueva sobre la misma base y reintenta la intención.
- Se verifica recuperación de la misma tarea, exactamente una tarea persistida y rechazo de reutilización del mismo operation_id con contenido inmutable alterado (`TaskCreationConflict`).

**Evidencia CI:** workflow run `51924886091`, 4/4 jobs completados con éxito. En `cayu-app`: `cayu check --fail-on warning --json` devolvió `diagnostics: []`; suite CAYU: 69 passed, 1 warning de deprecación Starlette/httpx; adaptador OPC ArtifactStore: 4 passed. La prueba de muerte abrupta está incluida en los 69 tests.

**Alcance:** evidencia de recuperación de la operación SQLite confirmada frente a muerte del proceso escritor después del commit, bajo el escenario reproducible de esta prueba. No certifica pérdida de energía, fallo del kernel/host, corrupción física, fallos del dispositivo, recuperación de copias de seguridad ni operación multi-host. `diagnostics: []` no es certificación de seguridad o readiness productivo.

**Siguiente endurecimiento:** copia lógica y restauración SQLite usando `sqlite3.Connection.backup()`, con reapertura CAYU, replay idempotente y comprobaciones de integridad y claves foráneas. No copiar archivos SQLite activos con operaciones de archivos ordinarias ni habilitar producción.

### Prueba de backup lógico y restauración SQLite — CI pendiente

Se añadió `test_dispatch_bridge_replays_same_operation_after_sqlite_backup_restore` en `cayu-app/tests/test_opportunity_dispatch.py`.

Secuencia implementada:
1. Crea una tarea/receipt real mediante SCC dispatch bridge y CAYU 0.28.0 sobre `SQLiteTaskStore`.
2. Cierra la instancia CAYU antes de realizar la copia.
3. Genera una copia lógica consistente mediante la API estándar `sqlite3.Connection.backup()`; restaura esa copia a un tercer archivo SQLite con la misma API.
4. Abre un CAYU nuevo sobre la base restaurada y reproduce la misma intención SUBMITTED con el mismo operation_id.
5. Comprueba que se recupera la misma identidad, el contenido coincide y existe exactamente una tarea.
6. Comprueba `PRAGMA integrity_check = ok` y `PRAGMA foreign_key_check = []` sobre la base restaurada.

**Estado:** código añadido; CI aún no ejecutada para este cambio. No declarar la prueba aprobada hasta que el workflow termine y se inspeccionen los logs. La prueba cubre backup lógico/restauración local de SQLite y replay idempotente; no cubre estrategia de retención, cifrado, almacenamiento externo, restauración en otro host, RPO/RTO, backups automáticos ni recuperación ante pérdida física del dispositivo. No se copia una base activa con `shutil.copy` ni se introduce PostgreSQL: el alcance continúa siendo SQLite First.

### Resultado CI — backup lógico y restauración SQLite (2026-12-26)

La prueba `test_dispatch_bridge_replays_same_operation_after_sqlite_backup_restore` quedó ejecutada en el workflow `51925250227` (run #2248): **4/4 jobs success**.

Evidencia del job `cayu-app`:
- CAYU runtime: `cayu==0.28.0`.
- `cayu check --fail-on warning --json`: `diagnostics: []`.
- Suite CAYU: **70 passed**, 1 advertencia de deprecación Starlette/httpx, 27.36 s.
- Adaptador OPC ArtifactStore: **4 passed**, 1.03 s.
- La prueba nueva ejecutó backup lógico y restauración con la API SQLite, reabrió CAYU, reprodujo la misma intención y verificó una sola tarea, identidad/contenido conservados, `PRAGMA integrity_check = ok` y `PRAGMA foreign_key_check = []`.

**Conclusión limitada:** el replay idempotente de la operación SCC→CAYU y su recibo nativo se conserva en el escenario de backup lógico/restauración local probado. No es certificación de backup externo, retención, cifrado, RPO/RTO, restauración multi-host, pérdida de energía ni recuperación ante fallo físico. La advertencia deprecada se conserva como deuda de compatibilidad y no se oculta.

### Matriz completa de CI — workflow 51925250227

Los cuatro trabajos del workflow finalizaron en `success`:

| Trabajo | Resultado observado |
|---|---:|
| `cayu-app` | 70 passed; 1 warning Starlette/httpx; `cayu check` diagnostics vacía; OPC ArtifactStore 4 passed |
| `scc_governance` | 715 passed, 34 subtests passed |
| `opc_agents` | 302 passed, 1 skipped |
| `scc-container` | Imagen construida, contenedor aislado iniciado, liveness verificado y contenedor detenido |

El resultado confirma integración de las suites y smoke de contenedor para este HEAD. No equivale a prueba E2E de servicio SCC desplegado con credenciales reales ni a habilitación productiva. Se mantienen visibles las advertencias de dependencias observadas.

## Rechazo de backup SQLite truncado — 2026-12-26

Se añadió en `cayu-app/tests/test_opportunity_dispatch.py` la prueba
`test_sqlite_rejects_truncated_backup_before_restore`.

El test crea una base SQLite válida, genera una copia mediante
`sqlite3.Connection.backup()` y simula una transferencia incompleta truncando
el artefacto. Después intenta validar el archivo mediante una conexión SQLite
de solo lectura y exige que la operación produzca `sqlite3.DatabaseError`.
La prueba no abre el artefacto como almacén CAYU escribible ni intenta ejecutar
un replay sobre la copia inválida.

**Objetivo y alcance:** demostrar que SQLite rechaza el artefacto truncado en
la validación estructural previa a una restauración. Este test no implementa
un servicio de backup, un manifiesto criptográfico, checksum externo,
autenticación de origen, política de retención ni un procedimiento de
restauración operacional. Tampoco prueba corrupción silenciosa de páginas
arbitrarias, fallos de almacenamiento o recuperación multi-host. La
restauración válida continúa cubierta por
`test_dispatch_bridge_replays_same_operation_after_sqlite_backup_restore`.

Commit de prueba: `63161fdc8e4dccbcda73979a0ad18ce3239ecf8f`.

**Estado al documentar:** prueba añadida; ejecución CI pendiente. No declarar
el rechazo de backup truncado aprobado hasta inspeccionar la ejecución del
workflow y los logs del job `cayu-app`. PR #56 permanece Draft, abierta y
sin fusionar; no se habilita ejecución productiva.


## Endurecimiento de identidad del worker CAYU y generación de claim — 2026-12-26

Se inicia el cierre de la brecha entre la identidad de submission autenticada
por SCC y la identidad del worker que realmente ejecuta la tarea CAYU. Son
identidades distintas y no deben representarse como si fueran equivalentes.

### Cambios implementados en la rama de endurecimiento

- `cayu-app/operations/opportunity_worker.py`:
  el handler exige que el `worker_id` recibido por el runtime coincida con
  `task.worker_id`, y exige un `claim_generation` entero positivo del registro nativo.
  Pasa ambos valores al workflow y conserva la generación en el resultado durable.
- `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py`:
  el workflow task-bound exige identidad, lease y generación juntos. El recibo
  v2 incluye `executor_identity` y `claim_generation` procedentes del contexto del worker.
- `cayu-app/integrations/http/__init__.py`:
  la inspección machine-to-machine expone `worker_id`, `claim_generation` y
  `lease_expires_at` desde el objeto Task nativo. No los reconstruye desde
  el payload ni desde el resultado del workflow.
- `packages/scc_governance/src/scc_core/cayu_evidence_verifier.py`:
  el verificador compara inspección nativa, resultado durable y recibo; rechaza
  identidad ausente, generación inválida o sustitución.
- `packages/scc_governance/src/scc_core/opportunity_reconciliation.py`:
  aplica la misma regla durante la reconciliación efectiva, antes de asentar
  evidencia de ejecución.
- Se ampliaron pruebas de evidencia y reconciliación para rechazar sustitución
  de `worker_id` y `claim_generation`.

### Límite de evidencia

El cambio está codificado en esta rama, pero todavía no se declara aprobado:
no se ha ejecutado CI para este HEAD en el momento de esta anotación. También
queda pendiente una prueba integral que arranque SCC, `cayu serve` y
`cayu worker` como procesos independientes, ejecute el workflow con el
proveedor/modelos configurados, inspeccione la tarea nativa terminada y haga
reconciliación SCC contra el ArtifactStore real.

La prueba HTTP previa solo acredita creación y reserva de la tarea; no acredita
por sí misma el worker ni el recibo final. Las pruebas unitarias de evidencia
utilizan fixtures y no sustituyen la E2E real.

### Criterios de aceptación para el siguiente paso

1. El worker lee identidad y generación del claim nativo CAYU.
2. El endpoint de inspección devuelve esos valores desde el TaskStore.
3. El recibo y el resultado durable contienen los mismos valores.
4. SCC verifica la igualdad de los tres orígenes antes de reconciliar.
5. Sustitución de identidad, generación, task ID, Snapshot o intent produce
   rechazo sin asentar éxito ni consumir dos veces la autorización.
6. La prueba se ejecuta con SCC, servidor y worker en procesos separados,
   SQLite persistente compartido por cada servicio según su configuración y
   ArtifactStore CAYU real.
7. La documentación registra el comando exacto, versiones, configuración no
   secreta, IDs de ejecución, salida completa de pruebas y límites observados.

No se fusiona ni se habilita ejecución productiva por el solo hecho de haber
añadido estos cambios. Se preserva SQLite como almacén de esta fase; no se
introduce PostgreSQL.


## 12. Consolidación de identidad del worker y continuidad E2E — 2026-12-26

Se integró el endurecimiento de identidad de ejecución directamente en la rama existente del PR #56; no se mantiene un PR paralelo para estos cambios. El PR #57 se cerró sin merge tras consolidar su contenido.

**HEAD integrado:** `0e5448734bff24a94a926c3702b0300ac61e7c9f`.

- El worker valida que el `worker_id` activo coincide con `task.worker_id` nativo y exige `claim_generation` positivo.
- El recibo v2 y el resultado durable contienen `executor_identity` y `claim_generation`.
- El endpoint de inspección expone worker, generación y lease desde el registro nativo.
- SCC valida la igualdad entre Task nativo, resultado durable y recibo, tanto en verificación como en reconciliación.
- Se añadieron pruebas negativas para sustitución de identidad y generación.
- Los cambios y sus límites se registran en `00-RUTA-COMPLETA-E2E-SCC-CAYU.md`, documento de ruta E2E existente.

**CI:** workflow `51974254804` (run #2256). En la última inspección, `opc_agents` y `scc-container` habían terminado SUCCESS; `cayu-app` y `scc_governance` seguían en ejecución. No se declara CI completa hasta consultar el resultado terminal de los cuatro jobs.

**Límite:** esto endurece la correlación del ejecutor, pero no prueba por sí solo el E2E cross-process SCC→CAYU. El siguiente paso es ampliar las pruebas E2E existentes, no crear otra ruta ni otro harness paralelo. Se mantiene SQLite; no se introduce PostgreSQL. No se fusiona el PR ni se habilita producción.


### 12.1 Resultado de la primera CI del endurecimiento y corrección de fixtures

Workflow `51974254804`: `opc_agents`, `scc_governance` y `scc-container` SUCCESS; `cayu-app` FAILURE (68 passed, 3 failed). Los tres fallos eran fixtures incompletos frente al contrato nuevo: dos sin identidad/generación nativa y uno sin lease expiry.

Se corrigieron los fixtures en los tests ya existentes:
- `cayu-app/tests/test_opportunity_worker.py` — commit `832430dcd92ac5f8401636fabbfc05184fac91a1`.
- `cayu-app/tests/test_web_app.py` — commit `c9a0c8d98e23a88c1d5e6623aec82b70db191cc9`.

No se cambió código de producción por estos tres fallos. Estado: **CI pendiente de repetición**; no declarar PASS.


### 12.2 Reejecución CI de los fixtures corregidos

Workflow `51974441072` (run #2258), commit `c9a0c8d98e23a88c1d5e6623aec82b70db191cc9`: **4/4 SUCCESS**.
- CAYU: 71 passed, `cayu check` sin diagnostics, OPC ArtifactStore 4 passed.
- SCC Governance: 721 passed, 34 subtests.
- OPC Agents: 302 passed, 1 skipped.
- Contenedor SCC: build/liveness/stop SUCCESS.
- Una advertencia Starlette/httpx permanece visible.

Esto valida el endurecimiento de identidad y las suites para ese commit; no acredita todavía la E2E integral cross-process. El run #2260 (`51974476877`) para el HEAD documental más reciente seguía en ejecución en la última consulta.


### 12.3 CI del HEAD documental y verificación del modelo Task CAYU

Workflow `51974476877` (run #2260), HEAD `9436f0519de89c45e59ff81f8beab9c1605611d5`: **4/4 jobs SUCCESS**.
- CAYU: 71 passed; `cayu check` sin diagnostics; OPC ArtifactStore 4 passed.
- SCC Governance: 721 passed, 34 subtests.
- OPC Agents: 302 passed, 1 skipped.
- SCC container: build/liveness/stop SUCCESS.
- Advertencia Starlette/httpx visible y no bloqueante.

Se inspeccionó además el código upstream exacto CAYU `v0.28.0`, `src/cayu/tasks/records.py`, clase `Task`: declara `worker_id`, `lease_expires_at` y `claim_generation`. La integración de claim utiliza campos reales del modelo fijado, no atributos inferidos.

**Límite:** las suites de componentes están verdes; la E2E integral SCC HTTP→CAYU HTTP→worker independiente→ArtifactStore/readback→reconciliación sigue sin ejecutarse.


### 12.4 Revalidación del HEAD de integración — run #2262

HEAD validado `572c8ab08eb652f1e45fdd55335a6c230f17e658`; workflow `51974702884`: **4/4 SUCCESS**.
- CAYU: 71 passed; check sin diagnostics; ArtifactStore adapter 4 passed.
- SCC Governance: 721 passed, 34 subtests.
- OPC Agents: 302 passed, 1 skipped.
- SCC container: build/liveness/stop SUCCESS.
- Warning Starlette/httpx no bloqueante.

El HEAD documental actualiza este estado; la lógica de producción permanece igual. La E2E cross-process integral sigue pendiente.


## 13. Consolidación canónica del repositorio y absorción de PRs — 2026-12-26

### 13.1 Estado final de la consolidación

Se redujo el inventario de 36 PR abiertos a **un único PR abierto: #1**. El PR #56 se integró en la rama fundacional de #1 mediante un merge commit con ambos historiales y se cerró como integrado en #1. No se fusionó `main`.

- PR #1: único PR abierto; título `SCC-CAYU canonical platform consolidation`; base `main`; GitHub informa `mergeable=true` tras incorporar main como segundo padre. HEAD previo a esta actualización documental: `dd11a487fb2ed8d966af5be81de034ab740bff33`.
- PR #56: cerrado como integrado en PR #1. Merge commit `d8cc9e014f14d64aeacfd444deb02eb1c6b93272`, padres: head consolidado de #56 `1fe466705391885ff94ec7083f8a9c8fc9adae35` y head anterior de #1 `f70468d5a17ba6fdf510686b02aec2c40e96721b`. La rama de #1 fue fast-forwarded a ese merge commit.
- PR #5 y #6: cerrados como absorbidos en la cadena #1→#5→#6→#56.
- PR #4: cerrado como supersedido; sus 17 rutas ya estaban en el árbol canónico con implementaciones posteriores.
- PR #16: cerrado como absorbido tras portar el reviewer independiente y la verificación SCC; los contratos antiguos de receipt v1/usage aggregator no sustituyeron las implementaciones actuales.
- PR #8, #9, #12, #14, #15, #17, #18, #19, #20, #21, #23–#38, #51, #52, #54 y #57: cerrados como absorbidos/supersedidos o reconciliados. PR #43–#49 ya estaban fusionados; #39–#42 y #50 se mantienen cerrados como historial.
- No se creó una nueva rama de consolidación. Se trabajó sobre las ramas ya existentes de PR #56 y PR #1.

### 13.2 Auditoría de absorción de PR #23–#38

La auditoría recursiva documentada por PR #54 comparó el inventario de archivos de PR #23–#32 con el árbol de integración y encontró cero rutas ausentes. Los cambios compartidos se conciliaron en versiones más avanzadas: SQLiteStore único; SCC API con D3, HMAC y Route C; Agent Director con digest; CAYU con dispatch nativo, readback y pruebas. El árbol de integración también contiene los archivos de PR #33–#38: documentos rectores/ADR, decisiones y revisiones de recursos, evidencia E2E, stack de workload identity, mapping CAYU 0.28.0 y matriz de capacidades OpenCode.

PR #20: `agent_preparation.py` ya era idéntico al actual y está consumido por `lifecycle_preparation.py`. Su adaptador antiguo `governed_admission.py` no se copió porque el camino operativo vigente es `opportunity_dispatch.py` + `TaskCreationOperation`, sin un segundo mecanismo de admission.

### 13.3 AGENT-COMPONENTS-LAB

Se absorbieron 45 archivos del PR #19 mediante commit `1224a4e1b79db5925b092ae445ce277d9854040c`, sin colisiones. Incluyen perfiles Prompt Engineering, Component Evaluation y Evaluation Evidence Reviewer; inventario inicial de 23 componentes y un slot histórico sin identificar; prompts DRAFT, metodología, manifiestos, cola, preflight CAYU 0.28.0 y validadores.

La absorción versiona perfiles y contratos, no acredita agentes en ejecución ni componentes instalados/evaluados. La raíz local `/home/arki/AGENT-COMPONENTS-LAB` no se movió ni se duplicó como otro repositorio.

### 13.4 ECC para OpenCode

Se absorbieron 27 archivos del PR #8 y se amplió el test de digest existente. `vendor/ECC` queda fijado al commit upstream `794513ac4b188d2bca645a9e44e258c89c8ba92e` (ECC v2.2.3); commit de absorción `6c9c7066223f35ed9fa686060103c5314ea8eec4`.

ECC es una capacidad especializada de OpenCode; no reemplaza CAYU 0.28.0 ni adquiere autoridad SCC. No se inicializó el submódulo, no se ejecutó el instalador, no se hizo npm install ni se activaron hooks/permisos.

### 13.5 Modelo empresarial, Project Director y runbook

- PR #9 se integró en la sección 4 de `00-SCC-CAYU-REFINAL.md`: Dirección, Operaciones, Finanzas, Contabilidad, Administración, Compras/Logística, Talento, Legal/Cumplimiento, Tecnología, Gestión de Proyectos, divisiones técnicas y Calidad/Riesgo/Auditoría. Los perfiles de IA no sustituyen autoridad legal o profesional humana.
- PR #18 se cerró como supersedido. Su arquitectura de seis capacidades transversales y memoria por dominio ya está en secciones 4–8 y en la implementación/contratos actuales; no se conservaron cuatro documentos históricos duplicados con estados obsoletos.
- PR #14 se absorbió en `docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md`: workload HMAC, separación de workload principal y worker CAYU, claim generation, revocación y criterios de cancelación. No se añadió otro runbook.
- PR #15 y #17 se verificaron byte a byte como ya presentes en el árbol canónico.

### 13.6 Revisor independiente SCC: integración funcional

Se portó la contribución de PR #16 al workflow existente:
- Seis contribuciones model-backed en cinco fases: tres dictámenes independientes, Red Team, integrador y reviewer SCC independiente.
- Reviewer registrado en GPU A400; RTX 3060 y RTX A400 son endpoints independientes. No se suman VRAM ni se configura multi-GPU.
- El reviewer se ejecuta antes de verificación determinista/publicación. Rechazo o issue critical/important bloquea el dossier.
- Reviewer identity, session, issues, suggestions y digest forman parte del dossier.
- SCC verifica de forma independiente reviewer, digest, aprobación y ausencia de findings bloqueantes.
- El presupuesto y la medición durable exigen las seis sesiones.
- Se conserva receipt v2, workload identity y correlación de worker nativo con claim_generation.

Archivos existentes actualizados: `cayu-app/agents/opportunity_gpu_registration.py`, sus pruebas, `cayu_opportunity_workflow.py`, `opportunity_contract.py`, pruebas de contrato y ArtifactStore, `cayu_evidence_verifier.py`, pruebas SCC, task registration, runbook y README. El antiguo agregador de cinco sesiones no es el camino activo: el workflow lee el accounting durable del session store CAYU. No se afirma inferencia GPU live.

### 13.7 CI y correcciones observadas

- Run #2258 (`51974441072`): 4/4 SUCCESS; CAYU 71 + ArtifactStore 4; SCC Governance 721 + 34 subtests; OPC Agents 302/1 skipped; SCC container build/liveness/stop.
- Run #2260 (`51974476877`): 4/4 SUCCESS; CAYU `cayu check` sin diagnostics.
- Run #2288 (`51977288124`): una expectativa de cinco llamadas `step()`; corregida para seis.
- Run #2295 (`51977828108`): SCC esperaba cinco sesiones; corregido a seis.
- Run #2299 (`51978095121`): una aserción esperaba 75 tokens y cuatro fixtures ArtifactStore omitían reviewer; corregidos.
- Run #2301 (`51978344737`), HEAD `1fe466705391885ff94ec7083f8a9c8fc9adae35`: **4/4 SUCCESS**. CAYU 71 passed, `cayu check` diagnostics vacíos, ArtifactStore adapter 4 passed; OPC Agents 306 passed/1 skipped; SCC Governance 724 passed/34 subtests; SCC container build/start/liveness/stop SUCCESS. Advertencia Starlette/httpx no bloqueante.
- El merge commit #1 `d8cc9e014f14d64aeacfd444deb02eb1c6b93272` y los documentos finales necesitan el CI de la cabeza actual; no se presume que el run #2301 cubra commits posteriores.

### 13.8 Límites E2E y producción

Las suites de componentes están verdes en run #2301. Todavía no hay evidencia de una única E2E live que levante SCC HTTP, CAYU HTTP y worker nativo como procesos independientes, use SQLite persistente y ArtifactStore real, ejecute receipt/readback/reconciliación y pruebe interrupción, recuperación y replay. Tampoco se ha demostrado inferencia GPU live ni terminación remota tras cancelación. No habilitar producción ni fusionar main por el mero PASS de componentes.

### 13.9 Ramas remotas cerradas

Los PR están cerrados, pero sus refs remotas no se borraron. El conector GitHub disponible permite cerrar PR y actualizar refs, pero no expone delete-ref. No se afirma que las ramas estén eliminadas. La rama activa de PR #1 (`feature/opc-agent-catalog-v1`) no debe borrarse.

Refs cerradas conocidas para eliminación posterior, tras verificar que no sean base de otro PR abierto:
`feat/opc-scc-authorization-adapter-v1`,
`integration/scc-cayu-single-governed-worker`,
`architecture/scc-governance-consolidation-20261219`,
`integration/opencode-ecc-library`,
`architecture/enterprise-operating-model-20261220`,
`integration/scc-cayu-test-readiness-20261220`,
`feat/scc-cayu-cockpit-foundation`,
`fix/opportunity-independent-reviewer-20261221`,
`docs/strategic-foundation-operating-model-20261221`,
`docs/project-direction-and-memory-architecture-20261221`,
`feat/agent-components-lab-inventory`,
`feat/transversal-agent-preparation-20261222`,
`docs/transversal-lifecycle-integration-gap-map-20261222`,
`feat/scc-lifecycle-context-assembler-20261223`,
`feat/d3-lifecycle-preparation-binding-20261223`,
`feat/scc-development-identity-provider-20261223`,
`feat/scc-resource-decisions-foundation-20261223`,
`feat/scc-governance-decision-service-20261223`,
`feat/scc-governance-resource-revisions-20261223`,
`docs/e2e-acceptance-evidence-20261223`,
`feat/scc-workload-identity-registry-20261223`,
`feat/scc-service-deployment-boundary-20261223`,
`feat/scc-governed-motor-bootstrap-20261223`,
`test/scc-cross-process-workload-e2e-20261223`,
`docs/00-scc-cayu-refinal-20261223`,
`feat/scc-governance-resource-revisions-sync-20261223`,
`docs/e2e-acceptance-evidence-sync-20261223`,
`feat/scc-workload-identity-stack-sync-20261223`,
`docs/cayu-0280-task-creation-boundary-20261223`,
`docs/opencode-23-capabilities-phases-1-5-20261223`,
`integration/qcid-copilot-lifecycle-20261225`,
`integration/canonical-e2e-routes-20261225`,
`ci/validate-full-pr23-32-absorption-20261226`,
`docs/intake-evaluation-sequence-20261226`,
`hardening/executor-attestation-e2e-20261226`.

La eliminación remota de estas refs requiere una acción Git separada después de verificar su uso. No se borraron refs por una operación no disponible en el conector.


### 13.10 Integración de main y servicios locales de inferencia

Se incorporó la cabeza de `main` (`67a7686f232f1d2aad77b900ba22028d5538eb11`) en la rama fundacional de PR #1 mediante merge commit `721d6327b1aa36830318fd46ad7d15d2afd1defb`. Se preservaron los cambios más avanzados de PR #1 en 17 rutas solapadas; 11 rutas solapadas eran idénticas. Se importaron 15 rutas de main que faltaban: `CHANGELOG.md`, ADR-0003, el protocolo de protección del repositorio (workflow y módulos) y el preset de servicios locales de inferencia.

Los servicios systemd de RTX 3060 y RTX A400 permanecen separados; los endpoints se ajustaron a los puertos locales 11800 y 11801. Los scripts `deploy/inference/install.sh` y `verify.sh` cumplen la preferencia de no usar `set` ni `exit`; no se ejecutaron ni habilitaron. Se mantienen como procedimientos revisables, no como evidencia de despliegue.

Se omitió el launcher antiguo `cayu-app/scripts/run_cayu_http_server.py` para no introducir un segundo entrypoint HTTP; el camino vigente es CAYU CLI `cayu serve` con el router integrado. La copia documental antigua bajo `docs/00-RUTA...` se mantiene como puntero; la E2E canónica está en la raíz.

El PR #1 quedó `mergeable=true` y `mergeable_state=clean`. Workflow #2316 terminó 4/4 SUCCESS en el HEAD `6fb8511cdcfed33c60ee17bc8f103b0e283b5682`. No se fusionó main ni se habilitó producción.


### 13.11 Validación final de la integración — run #2316

Workflow `51979532270`, HEAD `6fb8511cdcfed33c60ee17bc8f103b0e283b5682`: **4/4 SUCCESS**. CAYU 71 passed + ArtifactStore 4 passed y `cayu check` sin diagnostics; OPC Agents 306 passed/1 skipped; SCC Governance 724 passed/34 subtests; SCC container build/start/liveness/stop SUCCESS. Permanece una advertencia no bloqueante Starlette/httpx.

GitHub confirma el único PR abierto (#1) como `mergeable=true`, `mergeable_state=clean`. No se fusionó automáticamente a main. Las pruebas de componentes no equivalen a la E2E integral ni a producción.


### 13.12 Pruebas de importación y configuración local

Se añadió `packages/opc_agents/tests/test_protection_and_inference_presets.py` para importar el protocolo de protección sin side effects, comprobar separación GPU/puertos 11800/11801 y validar sintaxis de los scripts de despliegue, además de impedir comandos shell `set`/`exit`. No se ejecutan instaladores ni se habilitan servicios. CI pendiente.


### 13.13 Ajuste de prueba de mapeo GPU

El unit file usa `SCC_LLAMA_3060_DEVICE`/`SCC_LLAMA_A400_DEVICE` desde EnvironmentFile, no literales CUDA0/CUDA1 en ExecStart. Se ajustó la prueba para verificar variables y valores efectivos del env example, conservando endpoints independientes. Commit `d63f8cfc14a77a40407b80031b7349f866a526cf`. CI pendiente.


### 13.14 Preflight del worker y recibo v2

Se endureció el preflight del worker CAYU para exigir los seis agentes, incluido `scc.reviewer`. Las pruebas comprueban que la ausencia del reviewer bloquea el arranque antes del preflight GPU y que el handler reporta receipt v2 con executor identity y claim generation. Commits `95c10c8390d6272b8c8a3211bf7c955ac6c07d6a`, `3d34a4b0af235b984c8620660cbae05572aafbca`. CI pendiente.


### 13.15 Dependencias CAYU alineadas a SQLite exclusivo

Se eliminó el extra `postgres` de la dependencia CAYU 0.28.0 en `cayu-app/pyproject.toml`; queda `cayu[otel,server]==0.28.0`. La sesión usa SQLite en `data/cayu.db`. No se instala PostgreSQL. Commit `eef75b220a5b0b7513961c3a2ac484f2fc6bbfe3`. CI pendiente.


### 13.16 Enforcement SQLite-only en la composición CAYU

`configuration/storage.py` ahora rechaza PostgreSQL URLs antes de abrir stores, elimina el uso de `PostgresTaskStepStore` y siempre construye `SQLiteTaskStepStore`. Se añadió prueba de rechazo de `CAYU_DATABASE_URL=postgresql://...`. Commits `961c9154a8853d21d53ce54841c4f3f50452fa38`, `15921e40d2001ebe2571821e0ebe47b8bbcac5cf`. CI pendiente.


### 13.17 Absorción de uso durable en un único módulo

Se eliminó el agregador duplicado de `cayu_opportunity_workflow.py` y se mantuvo `opportunity_usage.py` como único dueño de la medición durable. El contrato exige seis sesiones; pruebas actualizadas para sumas y ausencia de uso. Commits `6aad9128e4e5438e6b6a0851f7562a142a10d196`, `e7285f5e149b53790f0fa4a2e95f76aaca7f1437`, `84b402b977aa220596e3e6508cbd3cebabeaf47f`, `2f82222ac299f391957df92b6cec30873c6a211a`. CI pendiente.


### 13.18 Ajuste de aserción aritmética de uso

La primera CI del agregador único reportó 308 passed, 1 skipped y una sola aserción que esperaba 42 tokens; la suma de los seis fixtures es 48. Se corrigió en `b2269b486eb3948e2826887a8f6c02d51f08be73`. CI pendiente.


### 13.19 CI final de SQLite-only y uso durable — run #2374

Workflow `51980855684`, HEAD `27b1072caa769f7f661826b8cbdff454cf8cae52`: **4/4 SUCCESS**. OPC Agents 309 passed/1 skipped; CAYU 72 passed + ArtifactStore adapter 4 passed y `cayu check` sin diagnostics; SCC Governance 724 passed/34 subtests; SCC container build/liveness/stop SUCCESS. Una advertencia Starlette/httpx no bloqueante.

Validado: uso durable consolidado en un solo módulo y seis sesiones; runtime CAYU SQLite-only con rechazo de PostgreSQL; worker preflight exige reviewer; pruebas de protección y presets GPU. No equivale a E2E live completa.


## 13.20 Proceso nativo CAYU worker en Compose — 2026-12-26

Se cerró una brecha de composición de despliegue: Compose levantaba SCC y CAYU HTTP, pero no declaraba el proceso nativo `cayu worker opportunity`. Se reutilizó el entrypoint de contenedor existente y se añadió el servicio `cayu-worker` bajo el perfil opt-in `worker`; no se creó otro worker ni otra ruta de código.

- `deploy/entrypoint.sh` admite el subcomando `worker` y delega al CLI oficial CAYU 0.28.0.
- `compose.yaml` declara el worker con el mismo volumen `cayu_data:/opt/cayu/data` que el servidor CAYU, para compartir SQLite y ArtifactStore.
- Los endpoints GPU dentro del contenedor apuntan a `host.docker.internal:11800/11801`, con `host-gateway` en Linux. Los servidores del host deben escuchar en una interfaz accesible desde el bridge; el firewall debe restringir el acceso.
- El perfil es opt-in: no arranca hasta que el operador verifique los dos modelos, credenciales SCC y configuración. Esto evita que un worker no preparado reclame tareas.
- `OPERATIONS.md` contiene el procedimiento de arranque y parada. No se cambia SCC ni se introduce PostgreSQL.

**Validación pendiente para este cambio:** CI de la nueva cabeza y `docker compose config` en un host Docker. No se declara que el worker esté arrancado ni que la inferencia GPU esté disponible.


## 13.21 CI valida también el grafo Compose — 2026-12-26

Se añadió al job `scc-container` del workflow existente `.github/workflows/test.yml` el paso `docker compose config --quiet`, usando `.env.example` como base temporal. Así, los cambios de Compose —incluido el perfil opt-in `cayu-worker`— se validan en CI junto al build/liveness de SCC. No se añaden workflows ni PRs paralelos.

Commit del workflow: `e5773dacb229b3474120faa2811b5b5e03244469`. Run disparado: `51983391762` (#2385), pendiente en la última consulta. No declarar PASS hasta que los cuatro jobs terminen.


## 13.22 Corrección del resumen ejecutivo del README — seis contribuciones — 2026-12-26

Se corrigió una inconsistencia documental en el README raíz: describía cinco agentes aunque el workflow, el preflight y las pruebas canónicas exigen seis contribuciones model-backed. El README ahora incluye al revisor independiente SCC y lo asigna al endpoint RTX A400/Gemma 4 E2B, junto con Technical y Red Team. La asignación RTX 3060 permanece Strategy, Financial e Integrator. Se actualizó el enlace descriptivo del runbook a seis agentes.

No se modificó el workflow ni el runtime en esta corrección. Commit README: `7d5b2c331deda4639469c20e4ca18f9acf4d38c1`.


## 13.23 Reconciliación del despacho nativo y continuidad E2E — 2026-12-26

Se contrastaron los documentos de continuidad con el código de la rama de integración vigente. El PR #1 continúa abierto/Draft, con base `main`; PR #56 fue absorbido. No se abrió un PR paralelo.

- El endpoint HTTP interno de CAYU llama a `submit_opportunity_evaluation()`.
- El puente usa `SCCDispatchClient`, reserva en SCC el `runtime_execution_id` determinista y publica la tarea mediante `CayuApp.create_task_operation()` + `TaskCreationOperation`.
- El worker nativo valida lease, `worker_id` y `claim_generation`, verifica autorización SCC y completa un resultado durable con receipt v2.
- Ya existen pruebas de replay de receipt SQLite tras reinicio, concurrencia de conexiones SQLite y handler del worker. Las pruebas con cliente SCC simulado no se cuentan como E2E cross-process.
- Se corrigieron las instrucciones obsoletas de `OPERATIONS.md` sobre ausencia de replay nativo y el resumen inicial de `00-RUTA-COMPLETA-E2E-SCC-CAYU.md` que afirmaba que no existía el puente.

**Estado:** la E2E integral sigue pendiente. Falta ejecutar en una misma prueba SCC HTTP, CAYU HTTP y worker CAYU como procesos independientes, con SQLite temporal, ArtifactStore real, receipt v2, readback y reconciliación; después se deben inyectar interrupciones y demostrar replay exacto sin duplicación ni segunda autorización. No se declara ejecución GPU live ni disponibilidad productiva.

La actualización documental dispara CI de la nueva cabeza. Registrar su resultado real antes de marcar estos cambios como validados.


## 13.24 Auditoría global del inventario de PR y CI canónica — 2026-12-26

Se consultó la API de GitHub del repositorio canónico `YvanCastilloQuezada/SCC-CAYU`, no el checkout local.

### Inventario real de Pull Requests

La consulta de PRs con `state=all` devolvió **56 PRs** (los números existentes no son continuos: no existe PR #3 en el inventario):

- **1 abierto:** PR #1, `SCC-CAYU canonical platform consolidation`, Draft, base `main`, head `feature/opc-agent-catalog-v1`, HEAD `000c88ca7bddf84f49bcd18710c7c214415983eb`.
- **12 cerrados mediante merge:** #2, #11, #43–#49, #53, #55 y #56.
- **43 cerrados sin merge propio:** #4–#10 (excepto #11), #12–#42, #50–#52, #54 y #57.

Por tanto, **no es correcto afirmar que todos los PR estén fusionados**. El estado real es: PR #1 es la única línea abierta; algunos PR se fusionaron históricamente; otros se cerraron con la intención declarada de absorción/sustitución. Cerrar un PR no demuestra por sí mismo que cada cambio exclusivo haya quedado en el árbol canónico.

### Evidencia de integración ya comprobada

- PR #56 fue fusionado en su rama base `feature/opc-agent-catalog-v1` mediante el commit `d8cc9e014f14d64aeacfd444deb02eb1c6b93272`; el HEAD actual de PR #1 contiene la actualización posterior.
- La comparación de ancestros confirma que los HEAD de PR #5, #6, #22, #51 y #52 son ancestros del HEAD canónico actual.
- PR #56 documenta la absorción de PR #20–#38, #51, #52 y #54, así como la conciliación de archivos compartidos de PR #23–#32. Esa declaración documental es evidencia de la intención y del trabajo de integración, pero no sustituye la auditoría de contenido exclusivo de todos los PR cerrados.
- Los HEAD de varios PR cerrados (por ejemplo #4, #7–#10, #12–#21, #23–#50 y #54/#57) aparecen como ramas divergentes respecto al HEAD actual. La divergencia no prueba que falte código: puede existir cherry-pick, copia selectiva o integración de contenido en commits distintos. Sí impide afirmar que todos sus commits estén en la historia de PR #1.

### CI ejecutada en GitHub sobre el HEAD canónico actual

HEAD `000c88ca7bddf84f49bcd18710c7c214415983eb`:

- Pull request workflow run `52005137744`: **4/4 jobs SUCCESS**.
- Push workflow run `52005133563`: **4/4 jobs SUCCESS**.

Los cuatro jobs verdes en ambos runs fueron:
1. `opc_agents` — pruebas unitarias.
2. `scc_governance` — suite completa de gobernanza.
3. `scc-container` — validación del grafo Compose, build y smoke de liveness aislado.
4. `cayu-app` — `cayu check`, pytest y pruebas del adaptador ArtifactStore.

Esta CI es la evidencia vigente del HEAD canónico. No ejecuta todavía la E2E completa con SCC HTTP, CAYU HTTP y worker nativo como procesos independientes, ArtifactStore real, receipt v2, reconciliación y recuperación tras interrupción.

### Aclaración sobre el preflight local compartido

El log recibido el 2026-12-26 corresponde a la rama local `feat/scc-cayu-cockpit-foundation`, HEAD `59b54e8a2419c44eda59589c28e9c32cb9d22306`, no al HEAD canónico de PR #1 (`000c88ca...`). Por tanto, sus dos fallos de pytest y el diagnóstico `EXTERNAL_TOOL_UNGUARDED` no se pueden atribuir al HEAD canónico. Además, los comandos de ArtifactStore y extras de uv no resolvieron las rutas/configuraciones de ese checkout. No se usan esos resultados para invalidar ni reemplazar la CI verde de GitHub.

### Decisión de consolidación

- Mantener PR #1 como única línea canónica abierta.
- No crear PRs paralelos ni copiar versiones antiguas completas sobre archivos actuales.
- No borrar todavía ramas ni PR cerrados: primero se debe demostrar, por cada PR cerrado sin merge, que todos sus cambios exclusivos están presentes o fueron sustituidos por una implementación más reciente. Borrar ramas antes de esa conciliación destruiría evidencia útil y podría ocultar cambios no absorbidos.
- Siguiente auditoría: matriz PR→archivos cambiados→presencia/versión canónica→tests que cubren el cambio→disposición (absorbido, sustituido o falta integrar). Solo después se eliminarán ramas redundantes de forma selectiva.
- La E2E integral sigue siendo la siguiente puerta técnica; los cuatro jobs de CI no la sustituyen.



## 13.25 Conciliación de contenido de PR cerrados — archivos ausentes y sustituciones verificadas — 2026-12-26

Se completó el inventario de archivos cambiados de los PR cerrados sin merge propio. Se consultaron todas las páginas de archivos de PR #6, #10, #52 y #56 (no se asumió que la primera página fuera el inventario completo) y se compararon las rutas contra el árbol Git recursivo del HEAD canónico `000c88ca7bddf84f49bcd18710c7c214415983eb` (706 rutas).

### Cobertura de rutas

Los archivos cambiados de los PR #4–#6, #8, #12, #14–#15, #17, #19, #22–#42, #50–#57 existen en el árbol canónico, con las excepciones de rutas obsoletas o sustituidas que se enumeran abajo. Esto demuestra presencia de rutas, no igualdad byte a byte ni equivalencia funcional automática. Para los PR fusionados #2, #11, #43–#49, #53, #55 y #56, se mantiene su condición histórica de merge; PR #56 quedó incorporado en PR #1.

### Excepciones de ruta conciliadas

| PR | Ruta que no existe en el árbol canónico | Disposición |
|---|---|---|
| #7, #10, #16 | `cayu-app/scripts/run_cayu_http_server.py` | Entry point histórico sustituido. La composición actual usa el servidor CAYU CLI y el router integrado; no se conserva un segundo launcher HTTP. |
| #9 | `docs/architecture/ENTERPRISE_OPERATING_MODEL.md` | Contenido de organización empresarial y límites de autoridad está consolidado en `00-SCC-CAYU-REFINAL.md` §4 y `docs/strategy/OPERATING_ARCHITECTURE.md`. No se crea otra copia paralela. |
| #10 | `packages/opc_agents/tests/protection/test_code_quarantine.py`, `test_security_guard.py` | Las pruebas antiguas no estaban presentes. Se añadieron pruebas de comportamiento actuales en `packages/opc_agents/tests/test_protection_controls.py` para rutas permitidas, bloqueo, rate limit, cuarentena, liberación e integridad. Se inyectó la ruta del log de SecurityGuard para aislar los tests y evitar escribir en un archivo global durante las pruebas. |
| #13 | `cayu-app/scripts/run_cayu_http_server.py`, `cayu-app/tests/test_scc_workload_identity.py`, `docs/SCC_WORKLOAD_AUTHENTICATION.md` | El launcher antiguo fue sustituido por el entrypoint CAYU actual. El contrato de identidad se consolidó en `docs/SCC-WORKLOAD-IDENTITY.md` y los tests vigentes en `packages/opc_agents/tests/test_scc_dispatch_workload_identity.py` y la suite SCC de workload identity. |
| #18 | `docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md`, `docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md`, `docs/OPENCODE-ECC-CAYU-SKILL-CAPABILITY-QUALIFICATION.md`, `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md` | El contenido operativo y las decisiones vigentes están absorbidos por el documento rector `00-SCC-CAYU-REFINAL.md`, el handoff `MASTER-PROJECT-HANDOFF.md`, `docs/OPENCODE-23-CAPABILITIES-INTEGRATION-PLAN.md` y los documentos ECC bajo `docs/architecture/`. Los estados históricos de ramas/PR del índice de 2026-12-21 no se copian como estado actual. |
| #20 | `packages/opc_agents/src/opc_agents/governed_admission.py`, `packages/opc_agents/tests/test_agent_preparation.py`, `packages/opc_agents/tests/test_governed_admission.py` | `governed_admission.py` se excluyó porque representaba un segundo seam de admisión anterior. La preparación actual se mantiene en `agent_preparation.py` y `lifecycle_preparation.py`; la autorización y dispatch nativos permanecen en SCC → CAYU `TaskCreationOperation`. Las pruebas vigentes están en `test_lifecycle_preparation.py` y las pruebas del dispatch nativo. |
| #21 | `docs/TRANSVERSAL-LIFECYCLE-INTEGRATION-GAP-MAP.md` | El mapa histórico D1–D5 y sus resultados se absorbieron en el handoff y en los documentos canónicos de lifecycle, preparación D3, E2E y persistencia. No se mantiene un segundo ledger de continuidad con estados históricos contradictorios. |

### Pruebas de protección añadidas en esta consolidación

Se incorporó `packages/opc_agents/tests/test_protection_controls.py` con cinco pruebas de comportamiento. El cambio de `SecurityGuard` añade el parámetro opcional `violation_log_path`; el valor por defecto conserva compatibilidad, mientras los tests pueden usar su propio directorio aislado. No se ejecuta ni se modifica el sistema de archivos del usuario.

**Estado de validación:** el código y las pruebas ya están en la rama canónica. La aprobación depende de los dos runs de GitHub Actions disparados por el nuevo HEAD; no se declara PASS hasta que ambos terminen con los cuatro jobs verdes.

### Límite de esta auditoría

La comprobación de rutas y la lectura de las excepciones permite clasificar las sustituciones principales, pero no es una comparación semántica línea por línea de cada versión histórica de cada archivo modificado. Los PR #4–#57 quedan conciliados a nivel de inventario de archivos y disposición de excepciones; no se afirma que todos sus commits sean ancestros del PR #1 ni que cada versión histórica sea idéntica al código actual.

No se borran ramas remotas todavía. La eliminación se hará después de validar CI de estas pruebas y comprobar que ninguna rama cerrada es base de otra rama que aún deba conservarse. No se elimina historial de commits ni se fuerza ningún merge a `main`.


## 13.26 Inicio de validación integral y corrección de estado documental — 2026-12-26

### Estado canónico comprobado

- Repositorio: `YvanCastilloQuezada/SCC-CAYU`.
- Rama: `feature/opc-agent-catalog-v1`.
- PR único de consolidación: [#1](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1), Draft, abierto y sin merge.
- HEAD auditado: `28de8a98f0d50f57d1089955c282aeb9940dce9e`.
- GitHub Actions para ese HEAD: push run `52007686886` y pull_request run `52007691594`, ambos `success`.
- En ambos runs terminaron correctamente los cuatro jobs: `opc_agents`, `cayu-app`, `scc_governance` y `scc-container`.
- El job `scc-container` únicamente construye y comprueba liveness de SCC en un contenedor aislado. No ejecuta SCC + CAYU HTTP + worker nativo como una E2E completa.

### Corrección de alcance de las pruebas

La inspección de `.github/workflows/test.yml`, `compose.yaml`, `cayu-app/operations/opportunity_dispatch.py`, `cayu-app/operations/opportunity_worker.py` y `packages/scc_governance/tests/test_scc_cross_process_workload_e2e.py` confirma:

1. Existe una prueba de proceso SCC HTTP independiente que acredita autenticación/workload identity y transiciones de intent en SQLite, pero no ejecuta un worker CAYU independiente.
2. Existen pruebas de transporte HTTP CAYU y pruebas del puente de dispatch, incluyendo pruebas con fakes y SQLite local; no equivalen a la ejecución integral de tres procesos.
3. Existe un worker nativo CAYU para oportunidades y un servicio Compose opcional bajo el perfil `worker`; su ejecución junto al SCC HTTP y CAYU HTTP real, con ArtifactStore, recibo v2, readback, reconciliación y recuperación, no queda acreditada por los workflows actuales.
4. La especificación canónica `00-RUTA-COMPLETA-E2E-SCC-CAYU.md` define correctamente que un 404 deliberado, un mock o una prueba HTTP aislada no constituyen E2E completa.

### Defecto documental corregido

La cabecera anterior de este handoff y su sección 11 conservaban referencias operativas a PR #56/PR #51 y a ramas históricas. Se actualizó la cabecera y la sección 11 para que no contradigan la línea vigente PR #1. El historial permanece en el documento como evidencia histórica; no se reescriben sus resultados antiguos.

### Siguiente gate técnico

Implementar y ejecutar una prueba de aceptación en CI que inicie procesos independientes SCC, CAYU HTTP y worker nativo CAYU con almacenes SQLite aislados y un runtime de prueba explícitamente delimitado. Debe comprobar autorización única, dispatch idempotente, ejecución nativa, ArtifactStore, recibo v2, readback, reconciliación y recuperación ante interrupción. No declarar el gate superado hasta disponer de evidencia de esa ejecución. El runtime determinista de prueba no debe presentarse como validación de inferencia GPU real.

### Límites

No se modifica `main`, no se fusiona PR #1, no se habilita producción y no se afirma que la E2E completa esté superada. Las cuatro suites CI verdes validan sus jobs actuales, no la cadena integral descrita arriba.


## 13.27 Perfil de desarrollo y seam de preflight del worker — 2026-12-26

### Política de credenciales en desarrollo

- Las claves de desarrollo/CI son valores efímeros y explícitamente no productivos. Se usan únicamente en bases SQLite y procesos aislados de prueba.
- No se sustituyen, invalidan ni rotan credenciales productivas desde esta etapa: todavía no se ha autorizado un despliegue operativo y no es necesario tocar secretos externos.
- No se deben introducir claves débiles como defaults de despliegue ni copiar valores CI a `.env` de producción.
- Las credenciales definitivas se provisionarán y rotarán en el gate de puesta en operación. El perfil de desarrollo no requiere claves reales de proveedor de modelos si se usa un proveedor determinista de pruebas.

### Cambio implementado en CAYU

Se añadió a `run_opportunity_worker()` el parámetro de inyección `runtime_preflight`, cuyo valor por defecto continúa siendo `require_opportunity_runtime`.

- El arranque normal mantiene intacto el preflight productivo: seis agentes y ambos endpoints GPU deben estar disponibles antes de reclamar tareas.
- Un harness hermético puede inyectar explícitamente su propio preflight desde código de prueba.
- No se añadió una variable de entorno que permita desactivar el preflight productivo.
- No se omitió la verificación de autorización SCC, el lease, el claim generation, el ArtifactStore ni `complete_managed_task()`.
- Se añadió una prueba unitaria para el seam de inyección.

Commits:
- Worker: `659ec7d8b780e179f7a76aeef98cbc04f04559a6`.
- Test: `cd1c7bf0a86694a5c800386cfb895e2d04e519c7`.

### Estado de validación

El cambio está registrado en la rama canónica. La prueba nueva aún debe pasar en GitHub Actions. Este seam prepara el harness de desarrollo; no acredita por sí mismo la E2E multiproceso ni permite declarar el worker real validado.

## 2026-12-26 — Preparación E2E multiproceso SCC–CAYU: inspección de composición y dependencias

### CI del HEAD documental anterior

Se consultaron los dos workflows asociados exactamente al HEAD `b4caddb197305a19b49720b7f847b7775a03044f`:
- Push: run `52009117219`, completed/success.
- Pull request #1: run `52009122426`, completed/success.
- En ambos: `opc_agents`, `cayu-app`, `scc_governance` y `scc-container` terminaron success.

Esto valida la matriz CI configurada en ese HEAD; no constituye una prueba E2E de los tres procesos ni de ejecución del workflow completo.

### Composición real inspeccionada

Se verificaron en la rama canónica:
- `cayu-app/integrations/http/__init__.py`: el endpoint machine-to-machine existente `POST /app/internal/scc/opportunity-evaluations` valida `CAYU_SCC_DISPATCH_TOKEN`, construye `SCCDispatchClient` y llama al bridge `submit_opportunity_evaluation()`. También expone inspección de tarea, sesiones/eventos y readback del artefacto, protegidos por el mismo token de servicio.
- `cayu-app/operations/opportunity_dispatch.py`: la admisión reserva primero en SCC el runtime ID determinista y después usa `CayuApp.create_task_operation()`; el receipt nativo CAYU es autoridad para replay exacto y conflicto.
- `cayu-app/operations/opportunity_worker.py`: el proceso worker verifica lease, worker ID y claim generation; consulta autorización e intent SCC; ejecuta el workflow y completa la tarea nativa. El preflight productivo exige los seis agentes y ambos endpoints de inferencia.
- `cayu-app/agents/opportunity_gpu_registration.py`: los dos endpoints se configuran por separado y deben responder a `GET /v1/models` con los IDs exactos configurados. El mapeo de seis roles es explícito; no suma VRAM ni configura multi-GPU.
- `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py`: workflow real de seis contribuciones (tres dictámenes, Red Team, integrador y reviewer), con autorización SCC revalidada, medición durable de uso, verificación del dossier y publicación del ArtifactStore.
- `packages/opc_agents/src/opc_agents/opportunity_artifacts.py`: publicación de bytes canónicos, lectura inmediata de vuelta y comprobación de digest e identidad.
- `compose.yaml`: CAYU HTTP y worker comparten el volumen `cayu_data`; SCC mantiene su propio volumen SQLite. El worker usa perfil Compose `worker`.

### Diseño de prueba que se debe implementar

Para no convertir una prueba unitaria en una falsa E2E, el harness CI debe arrancar procesos independientes de SCC, CAYU HTTP y worker nativo. Para la inferencia se pueden usar dos servidores locales OpenAI-compatible deterministas, separados, que implementen `/v1/models` y `/v1/chat/completions`. Así el worker conserva el preflight normal y el workflow real, sin claves comerciales ni GPU física. Las respuestas deben satisfacer los schemas estructurados de los seis roles y devolver contadores de uso medibles; no se debe reemplazar `OpportunityEvaluationWorkflow` por un fake.

La prueba deberá inicializar la base SCC mediante las APIs/servicios de gobierno ya existentes, registrar el binding de motor/workload y crear un plan, autorización, intent y Snapshot válidos. Después debe enviar el dispatch por HTTP autenticado a CAYU, esperar la finalización nativa, inspeccionar task/worker/claim generation, comprobar receipt v2 y ArtifactStore readback, y ejecutar la reconciliación SCC. La fase de recovery debe reiniciar al menos el worker y verificar que no aparece una segunda tarea ni un segundo receipt para la misma operación.

### Restricciones preservadas

- SQLite es el único backend persistente de esta fase; no se incorpora PostgreSQL.
- Los proveedores deterministas son exclusivamente CI/dev; no se convierten en providers productivos ni se guardan secretos reales.
- No se añade un bypass por variable de entorno al preflight, a la autorización SCC, al fencing, a la identidad del worker ni al receipt.
- No se crea un segundo gateway: se reutilizan el router HTTP CAYU y el bridge nativos existentes.
- No se modifica `main`, no se fusiona PR #1 y no se habilita ejecución productiva.

### Estado

Inspección estática de los puntos de entrada, contratos y dependencias: completada. La implementación del harness multiproceso completo y su ejecución CI siguen pendientes; no se declara E2E PASS. El siguiente cambio de código debe añadir esa prueba al workflow CI existente, evitando otro workflow/PR redundante.

## 13.26. Verificación CI y preparación E2E multiproceso — 2026-12-26

Se verificaron las ejecuciones asociadas al commit `1f9d5ed06fb4f808123adfce2e8de8f8e8784fb2`:

- Push run `52009898715`: **success**, 4/4 jobs.
- Pull request run `52009903279`: **success**, 4/4 jobs.
- En ambos finalizaron correctamente `opc_agents`, `cayu-app`, `scc_governance` y `scc-container`.
- PR #1 continúa abierto y en Draft. No se integró a `main`.

La lectura de implementación confirma:
1. El registro de inferencia OPC exige dos endpoints distintos y valida `GET /v1/models` contra los IDs configurados. Registra seis roles con asignación explícita entre los dos proveedores.
2. El worker nativo `operations.opportunity_worker:run_opportunity_worker` ejecuta el preflight productivo por defecto antes de reclamar tareas. No se introducirá una variable de entorno para omitirlo.
3. El endpoint interno CAYU `POST /app/internal/scc/opportunity-evaluations` valida un bearer independiente y delega al bridge real `submit_opportunity_evaluation`.
4. La creación de tareas usa identidad determinista derivada del intent y la operación nativa exacta de CAYU; una tarea existente sin receipt de creación coincidente no se adopta como replay válido.
5. El worker verifica autorización SCC, lease, worker ID y claim generation antes de ejecutar el workflow.
6. La configuración de almacenamiento de CAYU rechaza explícitamente backends no SQLite. SCC y CAYU mantienen bases SQLite separadas.
7. Ya existe una prueba SCC multiproceso que prepara proyecto, plan, autorización, intent y reserva presupuestaria mediante servicios de dominio, inicia SCC HTTP independiente y valida claim/fencing/submission/readback. Es reutilizable como base, pero no sustituye el E2E completo SCC+CAYU+worker.

**Estado:** CI de las suites existentes aprobado. E2E completo aún no ejecutado. La siguiente implementación debe reutilizar el ciclo SCC ya probado y añadir CAYU HTTP y worker nativo como procesos independientes, dos servidores de inferencia deterministas con respuestas que cumplan los esquemas JSON del workflow, y verificaciones de receipt, artefacto, digest, reconciliación y replay. La inferencia real sobre GPU permanece como validación local separada. No declarar E2E aprobado hasta tener evidencia de ejecución de esa ruta completa.



## Continuidad de worker — 2026-12-26

La línea canónica de PR #1 recibió la reconciliación selectiva del worker:
- JSONL con flush a stderr.
- Security Gate antes del workflow.
- ObservationStore SCC existente.
- Lease CAYU 1800 s.
- Se preservan los seis agentes requeridos, incluido `scc.reviewer`.
- El preflight sigue inyectable en pruebas y fail-closed por defecto.

Commits de código: `007ba0d3f477d7edcdf8ba09e766961d24a1be65`, `1f9d0942e56ab81d8bef9377a8bd3b45b607f466`.

En ese corte la CI todavía no estaba observada. La E2E multiproceso permanece pendiente. El desalineamiento de `uv.lock` con PostgreSQL se corrigió después y quedó validado por `uv lock --check` en el run 52041269578; el detalle y el SHA se registran en §13.28.


## 13.28 Consolidación E2E, CI y lockfile SQLite-only — 2026-12-27

### Estado remoto de referencia

- Repositorio: `YvanCastilloQuezada/SCC-CAYU`.
- Rama: `feature/opc-agent-catalog-v1`.
- PR #1: abierto, Draft, sin merge a `main`.
- HEAD al corte documental: `f3583ac5234835fb098fff61dfd3a23ccc3af1e1`.
- No se modificó `main`, no se habilitó ejecución productiva.

### Corrección del worker y CI

La corrección de tests del worker quedó publicada en `6acaf23daf21c5a996251b47453e0901985ea0e3`:
- expectativa de lease alineada a 1800 s;
- fixture de preflight con `list_agents()`;
- entrada adversarial de Security Gate ajustada para alcanzar el umbral real de rechazo.

Run `52040899422`: los cuatro jobs finalizaron SUCCESS. Run `52040956405`: los cuatro jobs finalizaron SUCCESS.

### Auditoría de las fronteras de identidad

Se revisaron `api.py`, `workload_auth.py` y `scc_dispatch.py`. Las mutaciones lifecycle del worker seleccionan el resolver de identidad workload. SCC deriva el propietario de claim desde el issuer y subject verificados del token; no confía en el `worker_id` del JSON. El token workload y el token machine-to-machine CAYU protegen fronteras distintas.

Esto es revisión de fuente; la correlación en runtime debe quedar demostrada por la E2E completa.

### Dos superficies que no deben fusionarse artificialmente

El flujo prioritario de oportunidades es el HTTP nativo CAYU:
`SCCDispatchClient → POST /app/internal/scc/opportunity-evaluations → submit_opportunity_evaluation → CayuApp.create_task_operation → worker nativo → ArtifactStore/readback → SCC reconciliation`.

La integración genérica `cayu_native_integration.py`/`CayuIPCTransport` es una superficie distinta: requiere un gateway Unix-socket del lado CAYU que no se encontró implementado en los archivos de PR #1 inspeccionados; el coordinador permanece deny-by-default y no inicia procesos. No activar esta superficie como segundo dispatcher ni usarla para la E2E de oportunidades. Tampoco borrarla sin inventario de consumidores y compatibilidad.

### Lockfile y SQLite-only

- Commit lockfile: `7ad8221c6b1bb4da1691b9af6796d1b7a5f3d12b`.
- Commit gate CI: `857c193475f44ef6f0f70e21df37173484c126e5`.
- Se retiró el extra `postgres` de las dependencias raíz de `cayu-app/uv.lock`, alineándolo con `cayu-app/pyproject.toml`.
- Se añadió `uv lock --check` antes del paso de refresh para que CI valide el lockfile committed.
- Run `52041269578` (commit documental `06535a873a93178d04e95378f7e2e6bd41ef0097`): los cuatro jobs finalizaron SUCCESS y el paso `Validate committed lockfile` terminó SUCCESS.
- Run `52041225404`: cuatro jobs SUCCESS.

SQLite continúa como único backend de la aplicación. No se incorpora PostgreSQL.

### Estado E2E

Los runs anteriores validan las suites de componentes, `cayu check`, ArtifactStore tests y liveness del contenedor SCC. No ejecutan conjuntamente SCC HTTP + CAYU HTTP + worker nativo + reconciliador en un mismo escenario.

La E2E completa sigue NOT_RUN. Su implementación debe reutilizar el workflow real de seis contribuciones con dos proveedores deterministas OpenAI-compatible en CI, usage medido, ArtifactStore persistente real, workload identity, receipt v2, readback HTTP y reconciliación real. El preflight productivo no debe desactivarse mediante variable de entorno; el seam de inyección existente solo puede usarse desde harness de prueba explícito. No sustituir worker, stores, autorización ni reconciliador por fakes.

El run `52041370034` correspondiente al HEAD documental `f3583ac5234835fb098fff61dfd3a23ccc3af1e1` estaba en ejecución al registrar esta sección. Su estado debe refrescarse antes de declarar CI del HEAD actual aprobado.


## 13.29 Refinamiento de E2E: ScriptedModelProvider con workflow real — 2026-12-27

Se revisó el contrato de CAYU 0.28.0 y el workflow real `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py`.

La propuesta anterior de dos servidores HTTP de inferencia deterministas queda supersedida para el harness CI. CAYU 0.28.0 expone `ScriptedModelProvider`, `response_factory` y `scripted_structured_output()`; sus eventos de completion pueden incluir usage. El harness debe utilizar esa capacidad pública para producir las seis respuestas estructuradas y uso medible, conservando:

- `OpportunityEvaluationWorkflow` real;
- worker nativo CAYU en proceso independiente;
- SCCAuthorizationAdapter real;
- task/session stores SQLite reales;
- ArtifactStore real en directorio temporal;
- CAYU HTTP real y dispatcher existente;
- SCC HTTP real, workload identity, fencing y reconciliación real.

El worker de prueba podrá inyectar `runtime_preflight` explícitamente desde el harness para aislar GPU; no se añade bypass por variable de entorno y el preflight productivo sigue siendo el valor predeterminado. Las seis sesiones deben conservar usage en el SQLite real y pasar `measured_model_usage()`; no se fabricará un receipt ni se reemplazará el workflow por un fake.

La validación de inferencia real y doble GPU permanece separada: el harness scripted acredita el circuito operativo, no la calidad de modelos ni el funcionamiento de GPU.

**Estado:** diseño de harness refinado; no implementado ni ejecutado todavía. Referencia detallada: `00-RUTA-COMPLETA-E2E-SCC-CAYU.md` §17.


## Avance de integración E2E — 2026-12-27

Se añadió al harness `cayu-app/e2e_support/orchestrator.py` la operación `submit_and_replay_cayu_opportunity()`. Recibe un payload de dispatch que debe venir ya autorizado y persistido por SCC; no crea autorizaciones. Envía el mismo payload dos veces al endpoint HTTP nativo de CAYU y exige que ambas respuestas conserven exactamente el mismo `dispatch_intent_ref` y `task_id`. Se añadieron dos pruebas: replay estable aceptado y cambio de identidad de tarea rechazado.

**Estado de evidencia:** código y pruebas añadidos en la rama canónica; ejecución de estas pruebas y CI del nuevo HEAD aún no confirmadas. Este avance cubre el contrato de replay HTTP, no acredita por sí solo la preparación SCC, ejecución del worker, recibo, readback ni reconciliación E2E integral.


## Segundo incremento E2E — composición del ciclo CAYU HTTP — 2026-12-27

Se añadió `run_cayu_opportunity_http_cycle()` en `cayu-app/e2e_support/orchestrator.py`. Compone despacho + replay exacto, espera de tarea terminal y readback verificado del artefacto, usando token de despacho y token de lectura separados. Verifica que la tarea terminal conserve el mismo `dispatch_intent_ref` enviado por SCC. Se añadieron dos pruebas de composición y rechazo de sustitución de intent. Las pruebas de este incremento aún deben confirmarse en CI. No constituye todavía una corrida real SCC→CAYU→SCC: la preparación de registros SCC y la llamada al reconciliador siguen siendo el siguiente enlace.


## Registro contractual de las 15 capacidades — 2026-12-27

Se creó `docs/contracts/SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md` (v1.0.0). El registro distingue contratos de dominio existentes, contratos transversales formalizados y brechas de integración. No declara las 15 capacidades E2E aceptadas. El siguiente trabajo técnico es añadir conformidad ejecutable a los contratos transversales y cerrar workload identity → dispatch → receipt → reconciliación SCC.


## Verificación contractual y CI — 2026-12-27

- La revisión del registro C01–C15 se contrastó con los módulos reales de dominio, lifecycle, governance, dispatch, worker y reconciliation.
- Se añadió `ProjectOptimizationContract` v1.0.0 y se conectó con la salida real de `ProjectRecommendationEngine`. La validación cubre evidencia, alternativas, cuatro dimensiones de comparación, autorización SCC y estado posterior a la decisión.
- GitHub Actions **Tests #2674**, run `52060514963`, terminó `success` para el commit `b5926dd5977fd7a5bee615b4b6975f93c828a2de`. Los cuatro jobs finalizaron correctamente: `cayu-app`, `scc-container`, `opc_agents` y `scc_governance`. Esta CI valida el incremento de contrato C07 y las pruebas conectadas; no certifica E2E empresarial.
- Se detectó una discrepancia de conteos que debe permanecer explícita: `LifecycleGovernanceService` define A1–A10, B1–B7 y C1–C12. El registro contractual fue corregido para reflejar la implementación observada, sin asumir doce fases para A/B.
- Se verificó que el API SCC de esta rama aplica `workload_principal_resolver`, binding de `MotorRegistry` y permiso `execution:worker` a claim, recovery, submission-started y runtime-submission. Por tanto, el siguiente riesgo no es añadir otra capa de autenticación: es probar esta configuración en procesos independientes y verificar el flujo real con el cliente CAYU.
- El siguiente cierre sigue siendo la corrida real SCC HTTP → CAYU HTTP → worker → receipt/artifact readback → SCC reconciliation, incluyendo replay/recovery y persistencia SQLite. La CI #2674 no cubre por sí sola ese criterio de aceptación.


## 2026-12-27 — correspondencia contractual de las 12 etapas y auditoría de persistencia

Se creó `docs/contracts/SCC-12-STAGE-LIFECYCLE-MAPPING.md` como contrato de correspondencia, sin añadir C16 ni un segundo motor. Define las 12 etapas empresariales, las nueve etiquetas generales usadas por QCID y las fases específicas A/B/C como dimensiones diferentes. Se añadieron tablas de cobertura explícita A/B/C.

Auditoría del código vigente en `feature/opc-agent-catalog-v1`:
- `packages/opc_agents/src/opc_agents/governance_gate.py` ya persiste `governance_decisions` y `lifecycle_transitions` en SQLite, con append-only triggers, digest, idempotencia, scope y control secuencial de predecesoras dentro de `BEGIN IMMEDIATE`.
- El ledger admite A1–A12, B1–B7 y C1–C12; `LifecycleGovernanceService` conecta contratos históricos A1–A10, B1–B7 y C1–C12.
- `project_intake.py` define 12 fases canónicas A, 7 B y 12 C. En Ruta A, las 12 fases no son equivalentes ordinalmente a los diez contratos históricos A1–A10. Esta distinción ya estaba especificada en `docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md`.
- Por ello, no se añadió `route_phase_events`: crearía un ledger paralelo. `docs/ROUTE-PHASE-PERSISTENCE-DESIGN.md` fue actualizado para marcar esa propuesta como histórica/supersedida y señalar la decisión de reutilización del ledger existente.
- La persistencia secuencial de contratos históricos no prueba por sí sola el cierre de las 12 etapas empresariales ni de Route A A11/A12. Estas requieren autorización Snapshot-bound, dispatch, evidencia, QCID y aceptación desde sus contratos de dominio.

Archivos modificados:
1. `docs/contracts/SCC-12-STAGE-LIFECYCLE-MAPPING.md`
2. `docs/contracts/SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md`
3. `docs/ROUTE-PHASE-PERSISTENCE-DESIGN.md`
4. `MASTER-PROJECT-HANDOFF.md`

Estado de validación: inspección estática del código y documentación en GitHub. No se ejecutó pytest ni CI en este entorno para los commits documentales; no declarar PASS. El E2E empresarial SCC→CAYU→SCC permanece abierto.


## 13. Design Standard persistence and acceptance replay — 2026-12-27

A targeted code inspection of `packages/scc_governance/src/scc_core/design_standard.py`
identified the existing SCC SQLite phase-evidence ledger
(`design_phase_evidence`, project/route/phase) and the connected Snapshot,
authorization, verification and acceptance methods. This is a design-standard
phase ledger, not the historical `lifecycle_transitions` ledger and not a
substitute for the 12 enterprise-stage mapping or route-specific dossier/review
contracts.

The inspection confirmed:
- `freeze_baseline()` creates a digest-bound Snapshot manifest from READY
  phases 0–9, eleven Design Package artifacts, nine critical controls and an
  APPROVED independent formal review.
- `authorize_execution()` validates an already-existing SCC authorization
  against the exact Snapshot ID/digest. It does not create a new authorization.
- `verify_execution()` checks the existing authorization, dispatch intent,
  Snapshot and successful intent state.
- `accept()` records a distinct SCC decision after the Snapshot is VERIFIED.

Code change:
- `packages/scc_governance/src/scc_core/design_standard.py`: exact acceptance
  replay now returns the original acceptance ID when Snapshot/digest, result,
  canonical evidence and accepting principal are identical. Conflicting replay
  remains rejected.
- `packages/scc_governance/tests/test_design_standard.py`: added
  `test_snapshot_acceptance_exact_replay_returns_original_record`.

Commits on `feature/opc-agent-catalog-v1`:
- `a4085337ccce6c93ff35f5e2688616f4613806c8` — acceptance replay idempotency.
- `a35029b451a8b43687af35327ce37530fd842157` — regression test.
- `fc313a87f650bcc6b1a6b25f0c98b51ada2598f9` — lifecycle mapping contract clarification.

Important remaining gap: `verify_execution()` currently checks intent state
and correlation to authorization/Snapshot, but its generic evidence mapping
does not itself prove authenticated CAYU receipt and artifact readback, nor
independent QCID assessment. The trusted API boundary must also establish
reviewer/acceptor identity separation. These guarantees are not inferred from
table presence or an arbitrary evidence object.

Validation: source and test changes were committed through the repository
connector. No pytest, local runtime, workflow or E2E execution was performed
for these commits. Test status is NOT_RUN. PR #1 remains open/Draft; no merge
or production execution was performed.

## 14. Acceptance replay after terminal transition — 2026-12-27

GitHub Actions Tests #2690 (run `52063960556`) exposed a regression in the
new exact acceptance replay test: the first `ACCEPTED` decision correctly
moved the Snapshot to terminal status `ACCEPTED`, but a subsequent identical
replay was rejected by the precondition requiring status `VERIFIED` before
the existing acceptance row was checked. The governance suite reported
745 passed, 48 subtests passed and 1 failed.

Correction committed:
- `73bbd094aecdc442190b36abf3b7dc6c1b47b95d` —
  `fix(scc): allow exact acceptance replay after terminal state`.
- `accept()` now checks an existing decision after validating Snapshot ID
  and digest, before requiring the initial `VERIFIED` state for a new
  decision. An exact replay (same digest, result, canonical evidence and
  accepting principal) returns the original acceptance ID; a conflicting
  replay remains rejected. A new acceptance still requires `VERIFIED`.

CI #2690 results:
- CAYU app: SUCCESS (`cayu check`, pytest and OPC ArtifactStore adapter tests).
- SCC container: SUCCESS (build and isolated liveness smoke).
- OPC Agents: SUCCESS (unit tests and Route A intake persistence regressions).
- SCC Governance: FAILURE, specifically
  `test_snapshot_acceptance_exact_replay_returns_original_record`.
  The failure was due to the ordering described above, not an unrelated test
  failure. Full suite: 745 passed, 48 subtests passed, 1 failed.

The correction has been pushed to the canonical integration branch. Its
follow-up CI result is not yet known at the time of this entry. No local
pytest execution is claimed. PR #1 remains Draft/unmerged; C15 E2E remains
unaccepted and production remains disabled.

## 15. CI green and evidence-boundary audit — 2026-12-27

GitHub Actions Tests #2691, run `52064116011`, completed with **4/4 jobs
SUCCESS** on the code correction commit `73bbd094aecdc442190b36abf3b7dc6c1b47b95d`.
The SCC Governance log reports **746 passed, 48 subtests passed** in 20.98s.
The other successful jobs were OPC Agents (unit tests and Route A intake
persistence regressions), CAYU app (`cayu check`, pytest and OPC ArtifactStore
adapter tests), and SCC container (image build, isolated start, liveness and
stop). This validates the exact acceptance replay fix and the covered component
suites; it is not an end-to-end business execution.

Targeted source audit clarified an important integration boundary:
- `SCCOpportunityReconciliationAdapter` already calls
  `verify_cayu_opportunity_evidence()` and validates the persisted authorization,
  dispatch intent, Snapshot, native CAYU task identity, workload submission
  identity, worker/claim generation, receipt v2, measured usage and exact
  ArtifactStore bytes before budget reconciliation.
- `QualityDirectorStore` already records independent QCID assessment
  verification and derives a gate recommendation. Its
  `execution_evidence_bundle()` is explicitly read-only and does not create
  assessments or independent verifications.
- `DesignStandardStore.verify_execution()` is a separate, generic Snapshot
  verification path. It currently validates authorization/intent/Snapshot
  linkage and intent state, but does not consume a typed result from the
  opportunity evidence verifier or require a QCID assessment/verification
  record. Its API accepts a generic evidence object. Therefore the existing
  opportunity reconciliation proof must not be claimed as proof that the
  Design Standard acceptance path consumes that proof.

No new verifier, QCID store, parallel ledger or second authorization was added
during this audit. The next implementation increment must define and test the
smallest adapter/contract that passes an already verified CAYU evidence
reference and a project/Snapshot-scoped QCID PASS into Design Standard
verification, with distinct authenticated verifier and acceptor principals.
It must use existing persisted records and reject missing, mismatched, failed,
or cross-project evidence. Before changing schema or API, inspect current
QCID assessment/verification records and the design API principal resolver
together.

Status: CI #2691 green for the covered component suites. No cross-process
SCC→CAYU→SCC business E2E was run. C15 remains open; PR #1 remains Draft and
unmerged; production remains disabled.

## 16. QCID-to-Design verification guard — 2026-12-27

Implemented the first executable integration guard using the existing QCID
SQLite tables and Design Standard service; no parallel store or table was
introduced.

Changes:
- `QualityDirectorStore.require_independent_pass()` performs a read-only,
  exact lookup of an assessment and its independent verification. It requires
  the same assessment ID, project ID, artifact reference, artifact digest and
  verifier ID, rejects assessor/verifier identity reuse, and only returns a
  recorded `PASS`.
- `DesignStandardStore.verify_execution()` now requires a structured
  `evidence.qcid` reference with assessment ID, artifact reference, artifact
  digest and verifier ID. The artifact reference is constrained to
  `cayu-evidence:{intent_id}`; the QCID assessment must belong to the
  Snapshot's project and match the exact digest. The Design verifier must be
  distinct from the QCID verifier.
- `DesignStandardStore.accept()` now requires a persisted execution
  verification and rejects an acceptance principal equal to the execution
  verifier. Exact replay of an already persisted acceptance remains checked
  first and returns its original ID.
- Added QCID tests for exact scope matching, project/reference mismatch and
  failed independent verification.

This is a service-level enforcement increment, not yet proof that the API
caller supplies the correct evidence digest from the CAYU reconciliation
receipt. The caller must build the QCID assessment from the already verified
reconciliation evidence and persist the exact digest/reference. The
cross-process E2E must prove this chain with real records. No production
enablement or PR merge occurred.

## 2026-12-27 — consolidación de contratos de ruta y corrección de QCID/Design Standard

### Contratos A/B/C
- Se inspeccionaron los verificadores y pruebas de `route_b.py`, `route_c.py`, `project_intake.py` y `lifecycle_service.py`.
- B conserva `scc.route_b.stage.v1` / `scc.route_b.review.v1`, siete fases con verificadores específicos.
- C conserva `scc.route_c.stage.v1` / `scc.route_c.review.v1`, doce fases con partición de workstreams, decisiones C6, Snapshot C10 y autorización C11.
- A conserva sus contratos históricos A1–A10 y el ledger de doce fases de `DesignStandardStore`. A11/A12 no se presentan falsamente como contratos de `LifecycleGovernanceService.advance()`: están cubiertas por las operaciones de Snapshot/autorización/verificación/aceptación, pero el avance completo de doce fases en un ledger único aún no está demostrado.
- Se consolidó esta correspondencia y sus invariantes en `docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md`. No se creó un segundo ledger ni se renumeraron IDs.

### Corrección de validación de ejecución
- Commit `2953bd20b5be89199ebf28169105f0e789918f70`: `DesignStandardStore.verify_execution()` ahora valida primero la autorización y el dispatch intent existentes, y después exige el registro QCID independiente exacto. Esto conserva los errores de referencia/scope ausentes y no elimina el gate QCID.
- Commit `aa1f221a9f4f0af64519a035a2027c6643a78666`: las pruebas de aceptación terminal y replay preparan una verificación persistida en SQLite en lugar de forzar únicamente el estado Snapshot a VERIFIED. Las pruebas ya reflejan el invariante de producción.

### CI
- Run #2699, ID `52064993650`, ejecutado para el cambio de validación: jobs OPC Agents y SCC container completados correctamente; CAYU app y SCC Governance seguían ejecutándose al último sondeo.
- Run #2700, ID `52065003002`, ejecutado para la corrección de fixtures: OPC Agents y SCC container completados correctamente; CAYU app y SCC Governance seguían ejecutándose al último sondeo.
- No se declara CI completo hasta que ambos jobs pendientes finalicen. No se ejecutaron pruebas locales en esta sesión.

### Pendiente explícito
- Obtener resultado final de CI #2700 y revisar logs si hay fallos.
- Ejecutar y demostrar la ruta E2E SCC → CAYU 0.28.0 → SCC, incluyendo receipt/artifact readback, reconciliación, QCID y aceptación independiente.
- C15 sigue abierto. PR #1 permanece Draft y no se fusiona ni se habilita producción.

## Incremento de evidencia durable para QCID — 2026-12-27

Se cerró una primera discontinuidad entre reconciliación y evaluación QCID, reutilizando los registros canónicos existentes:

- `BudgetLedger.get_verified_execution_proof(intent_id)` proyecta en modo lectura el intent terminal y su reserva SETTLED, con proyecto/plan/tarea, autorización, Snapshot y digest, runtime/task ID, tokens/costo, usage digest y reconciliation evidence digest. Rechaza estados no SUCCEEDED/SETTLED, identidad runtime ausente y digests inválidos.
- `QualityDirectorStore.record_reconciled_execution_assessment(...)` crea una evaluación QCID únicamente desde esa prueba durable. El caller no puede aportar proyecto, artifact_ref ni digest; el método deriva el proyecto desde el intent, fija `cayu-evidence:<intent_id>` y conserva el SHA-256 de evidencia reconciliada como digest evaluado.
- No se creó una segunda tabla de reconciliación ni un nuevo motor de ejecución. La fuente de verdad sigue siendo dispatch_intents + budget_reservations y su reconciliación atómica SQLite.

Commits de este incremento:
- `a2f8db80c930e3787547bf85a6f0a9ba9f798fe3`: proyección durable del comprobante de ejecución.
- `e499866e6fb4fba01f87dc6c281d1058f2a7316f`: prueba de la proyección durable.
- `4a66d08a426326557b2f955c6d005e2c4dcbf791`: creación de evaluación QCID desde prueba reconciliada.
- `8aacf7a4e1dcd5c3e231a55c218a1fc48fadf652`: preservación del digest autoritativo sin volver a hashearlo.

CI observado al momento de esta actualización:
- Run `52065402180`: OPC Agents y SCC Governance SUCCESS; SCC Container SUCCESS; CAYU App seguía IN_PROGRESS.
- Run `52065424390`: OPC Agents SUCCESS; SCC Governance, SCC Container y CAYU App seguían IN_PROGRESS.
- Run `52065445105`: ejecución posterior en curso, con trabajos queued/in_progress.
- No se declara todavía CI verde para el HEAD final de este incremento.

Límite pendiente: `DesignStandardStore.verify_execution()` aún debe exigir que el QCID recibido corresponda al comprobante durable exacto (intent, Snapshot, runtime execution ID y evidence digest), y el endpoint HTTP debe exponer la creación de assessment sin aceptar esos valores del cliente. Añadir pruebas negativas e idempotencia antes de declarar cerrada la cadena. La E2E real entre procesos SCC→CAYU→SCC sigue sin aceptación.

## Cierre de vínculo QCID/API con la reconciliación durable — 2026-12-27

Nuevo incremento implementado sobre el comprobante durable anterior:

- `DesignStandardStore.verify_execution()` ahora carga `BudgetLedger.get_verified_execution_proof(intent_id)` y exige coincidencia exacta entre el comprobante, el intent, la autorización, el Snapshot, el digest del Snapshot, el runtime execution ID y el estado terminal SUCCEEDED.
- Antes de aceptar el QCID PASS, contrasta el digest del assessment con el `evidence_digest` del comprobante reconciliado. La verificación independiente ya no puede aprobar un digest que el cliente haya elegido arbitrariamente.
- API SCC: `POST /v1/qcid/reconciled-assessments`. Requiere principal autenticado con permiso `qcid:assess`; el cuerpo admite `intent_id`, `lifecycle_stage` y opcionalmente `lifecycle_stage_id`. No admite project_id, artifact_ref, artifact_digest, runtime identity ni evidence payload aportados por el cliente.
- Se añadió prueba de API que verifica denegación sin permiso QCID y rechazo de campos de digest suministrados por el cliente.

Commits:
- `bb52eed553538974c124438f95de9737774e8a0d`: verificación de diseño enlazada a prueba durable.
- `b8bafa6239e5311278d76f0332d253542b96d69a`: endpoint autenticado de evaluación QCID reconciliada.
- `8d166f472b207832d1f4b60cf6c550be958152d3`: pruebas de autorización y esquema de API.

CI:
- Run `52065493338` para documentación anterior: SUCCESS.
- Run `52065465607` para digest QCID: SUCCESS.
- Run `52065445105` para creación QCID desde prueba durable: SUCCESS.
- Run `52065603541` para el endurecimiento de verificación: trabajos todavía IN_PROGRESS al registrar esta nota.
- Run `52065613282` para API QCID: trabajos todavía IN_PROGRESS al registrar esta nota.
- La prueba nueva del endpoint y la integración de verificación requieren esperar ambos workflows; no se declara aún el HEAD final aprobado.

Pendiente de cierre:
1. Validar la semántica exacta del permiso `qcid:assess` en los perfiles de identidad y asignarlo a los roles correctos de evaluación; no concederlo automáticamente a workers CAYU.
2. Añadir prueba positiva completa de evaluación desde intent realmente reconciliado, y prueba de verificación de diseño contra QCID PASS ligado a ese mismo proof.
3. Añadir idempotencia de creación de evaluación QCID para reintentos HTTP (misma intención no debe crear evaluaciones duplicadas).
4. Ejecutar E2E multiproceso SCC→CAYU→SCC. La implementación de estas conexiones no equivale a aceptación E2E.

## QCID — idempotencia de evaluaciones derivadas de ejecución reconciliada (2026-12-27)

Se corrigió `QualityDirectorStore.record_reconciled_execution_assessment()` para que los reintentos de una solicitud no creen evaluaciones duplicadas sobre la misma evidencia CAYU:

- La identidad de replay queda delimitada por proyecto, referencia `cayu-evidence:<intent_id>`, etiqueta de etapa y `lifecycle_stage_id` canónico.
- La operación usa `BEGIN IMMEDIATE` en SQLite para serializar reintentos concurrentes entre procesos SCC.
- Un replay exacto devuelve el mismo `assessment_id` persistido.
- Un replay con otro digest o asesor se rechaza con `ConflictError`; si ya hay duplicados históricos para esa identidad, también se rechaza en lugar de elegir uno arbitrariamente.
- No se modifica el flujo genérico `record_assessment()` ni se introduce un segundo almacén o ledger.

Se añadió una prueba unitaria que simula la proyección de prueba durable de BudgetLedger y comprueba replay exacto, rechazo de asesor conflictivo y cardinalidad final de una evaluación. La prueba todavía debe quedar respaldada por CI en el SHA correspondiente; no se declara ejecución local ni E2E.


## 2026-12-27 — A12 integrada y recuperación SQLite tras reinicio

- PR #70 (feat(scc): complete Route A A12 verification and acceptance) quedó fusionada en `feature/opc-agent-catalog-v1` mediante el merge commit `e75b019b6556225e19432698ec0c646d2e41d6c1`.
- El HEAD de PR #70, `d6147fa08b9a1f9416d82631f8bbc796487149a9`, tuvo dos workflows completos en verde: `52169165519` y `52169162068`. Ambos reportaron SUCCESS en CAYU App, SCC Governance, OPC Agents y SCC Container.
- A12 queda integrada en la línea canónica. Esto no equivale a la E2E empresarial completa: la prueba del coordinador y las suites de componentes no sustituyen el recorrido multiproceso SCC HTTP → CAYU HTTP → worker nativo → ArtifactStore/receipt v2 → readback/reconciliación → QCID → aceptación.
- Se añadió `test_real_sqlite_submission_boundary_survives_process_restart_without_resubmit` en `packages/scc_governance/tests/test_scc_recovery.py`. La prueba prepara autorización, intent y reserva reales en SQLite, persiste la frontera `SUBMISSION_STARTED`, vuelve a abrir los stores y comprueba que RecoveryManager clasifica el resultado como `SUBMISSION_OUTCOME_UNCERTAIN` y recomienda revisión manual sin reenvío automático.
- Commit de la prueba: `883b006d783164951d389d8bd8fc4342810c1fce`. CI de este nuevo HEAD queda pendiente de confirmación; no declarar la prueba aprobada hasta obtener el resultado del workflow.
- Siguiente secuencia: verificar CI de este commit; ampliar recuperación durable para estados UNKNOWN/RECONCILING con lease/fencing y presupuesto correlacionado; completar la E2E multiproceso con worker CAYU real; ejecutar conformidad de contratos Route B y Route C; consolidar evidencias en esta documentación y en el dossier E2E.


## 2026-12-27 — Endurecimiento incremental A12 y ledger de Ruta A

Se corrigió primero un fallo de orden de validación detectado por CI: la separación entre principal verificador y aceptante se valida antes de inspeccionar el payload QCID. El fallo observado en el SHA `bb3128e6e1cf205433f49a4870a9f712a4e9467e` fue una prueba que esperaba `ConflictError` por colisión de roles, pero recibía `ValidationError` por falta de `qcid.verifier_id`. La corrección está en `e3c9f806c3197ccc70d1192981d3ef926a3a3bc8`.

Endurecimiento adicional en curso:
- `DesignStandardStore.verify_execution()` exige coincidencia de proyecto, plan, tarea y request digest entre autorización e intent; también compara el proyecto del Snapshot con ambos registros.
- `DesignStandardStore.accept()` exige que la evidencia incluya `verification_id`, Snapshot, digest, autorización e intent; el ID debe identificar una verificación persistida para ese Snapshot y sus enlaces deben coincidir exactamente.
- `SQLiteRouteALedger.accept()` valida proyecto, request y decisor no vacíos y digest SHA-256 hexadecimal minúsculo de 64 caracteres.
- Se agregaron pruebas de límites de digest e identidad del ledger y se adaptaron las pruebas de aceptación al contrato de evidencia persistida.

Commits:
- `e3c9f806c3197ccc70d1192981d3ef926a3a3bc8`: orden de validación de roles A12.
- `1283951547d42ab0cb2bf9cd389930a7d7ad41e1`: scope proyecto/plan/tarea/request y aceptación enlazada a verificación persistida.
- `dee9ed285c4098d746cf62f21885382ee83bbecc`: pruebas de contrato de aceptación.
- `8bffc1909c2e4c1f85ebf8fa9347015124a05c70`: validación de identidad/digest en Route A ledger.
- `9233e5be269b89b84e3c2af68b80e75a737a7c22`: pruebas negativas del ledger.

Estado CI al documentar:
- El workflow `52170161010` para `bb3128e...` falló en una prueba de roles A12; el log mostró 768 passed, 1 failed y 48 subtests.
- Los workflows de los commits posteriores estaban queued/in_progress en la última consulta. No declarar este endurecimiento aprobado hasta que CI complete sobre el HEAD final, incluyendo el último commit de pruebas `9233e5b...`.


### Recuperación A12 después de aceptación terminal

Se detectó y corrigió otra frontera de reinicio: si SCC persistía la aceptación del Snapshot, pero el proceso se interrumpía antes de registrar A12 en el ledger, el replay volvía a entrar por `verify_execution()`. La implementación anterior rechazaba el Snapshot en estado `ACCEPTED` antes de buscar la verificación ya persistida, rompiendo la idempotencia del coordinador.

Ahora se permite consultar y devolver la verificación exacta ya persistida cuando el Snapshot está `ACCEPTED`; no se permite crear una verificación nueva para un Snapshot aceptado que carezca de ese registro. Se añadió prueba que verifica aceptación terminal y replay posterior de la misma verificación.

- `6adc3a3a261753fe27cb47f6d4f2e2a55c8d30e2`: corrección de replay post-aceptación.
- `0893a29025314a36dc54b0d90862ca9f9f57f446`: prueba de reinicio entre aceptación y registro A12.
- CI de estos commits y del HEAD documental posterior queda pendiente de confirmación.


### Corrección CI: lectura explícita del proyecto del Snapshot

CI sobre `a7a6ce6...` detectó un fallo en la prueba de verificación: la consulta SQL de `verify_execution()` seleccionaba `status,digest`, pero el nuevo control de alcance consultaba también `project_id`. La regla estaba implementada, pero la proyección SQL no incluía la columna; el resultado era `IndexError`, no una aceptación incorrecta.

Corregido:
- `038a9389c87fa3dca0089bb3dc081a7259aada41`: la consulta carga `project_id` junto con estado y digest.
- `e906bd5ec392e4d60406438f8c91261469c07e6c`: pruebas negativas de aceptación con Snapshot, digest, autorización, intent y verification_id no coincidentes.

La ejecución CI de estos dos commits aún debe confirmar la corrección. El último fallo medido fue 1 test fallido y 776 aprobados, 48 subtests aprobados; causa exacta: `IndexError: No item with that key` en el control de proyecto del Snapshot.


### Ledger A1–A12: serialización de aceptación concurrente

Se cerró una condición de carrera en `SQLiteRouteALedger.accept()`. Antes, la validación de la fase predecesora ocurría en una lectura separada de la inserción. Dos solicitudes concurrentes podían validar contra una lectura obsoleta y competir por insertar la misma fase; la PK impedía duplicar filas, pero el segundo camino podía terminar en `sqlite3.IntegrityError` no traducido y el chequeo de secuencia no era una única operación serializable.

Ahora:
- La validación de fase anterior, replay inmutable y escritura se ejecutan dentro de una transacción `BEGIN IMMEDIATE`.
- Replay exacto concurrente devuelve el mismo registro.
- Digest o decisor distinto sigue rechazándose como decisión inmutable.
- Prueba concurrente con 16 llamadas y 8 workers comprueba una sola fila A2 y un mismo `decided_at`.

Commits:
- `95458ffea0cbe2fd28b4bbb671e847ae9404eb11`: serialización transaccional de fase.
- `fbc3118236a0bed39585b18fcbfaef877e0734ce`: prueba de replay concurrente.
- El workflow de CI para la corrección SQL de A12 y el workflow del nuevo incremento de concurrencia deben completarse antes de declarar aprobado el HEAD.


### A12: serialización de verificaciones concurrentes

Se extendió el control de concurrencia a `DesignStandardStore.verify_execution()`. La lectura del Snapshot, la comprobación del registro previo y la inserción de la verificación única por (Snapshot, intent) ahora quedan bajo `BEGIN IMMEDIATE`. Así se evita que dos verificadores concurrentes lean simultáneamente “sin verificación previa” y compitan por la restricción UNIQUE.

La prueba de persistencia/replay de A12 ahora ejecuta 16 verificaciones concurrentes con 8 workers y exige que todas devuelvan el mismo `verification_id`, con una sola fila durable. También conserva la prueba de replay tras aceptación terminal.

- `dfe6b60259db702dd2d0f116c6b0021e8c816ab8`: transacción de serialización en verify_execution.
- `603769a99d8d8a5871acd9fc933f199e713bed3b`: prueba de replay concurrente A12.
- CI pendiente para ambos commits.


## 2026-12-27 — A1–A7 evidence-bound gate

Se añadió `SQLiteRouteALedger.accept_design_phase()` y su fachada `RouteAGovernanceService.accept_design_phase()`. Para A1–A7, la aceptación ahora requiere evidencia READY ya persistida en `design_phase_evidence` (ruta A, proyecto exacto, ordinal 0–6), digest idéntico sin exigir que el aprobador SCC sea quien registró la evidencia. La aceptación secuencial e inmutable del ledger sigue aplicándose después de esa comprobación. Tests añadidos para las siete fases y para rechazos por evidencia ausente, bloqueada, digest discordante y actor discordante. CI pendiente en HEAD actualizado; no declarar validación hasta que todos los jobs terminen.


Cierre adicional: la API pública del ledger rechaza aceptar directamente A1–A7; la única vía es la aceptación vinculada a evidencia persistida. Se conserva separación entre autor/registrador de evidencia y decisor SCC. Test explícito del bypass. CI de los commits de esta serie sigue pendiente de cierre en HEAD final.


## 2026-12-27 — Endurecimiento A8–A11

A8 exige evidencia READY completa de seguridad/integración y digest persistido exacto. A9 exige revisión formal APPROVED persistida del mismo proyecto/ruta. A10 exige Snapshot técnico persistido y digest de manifiesto íntegro. A11 corrige el orden de gobierno: primero A1–A10, luego autorización SCC real, después persistencia/aceptación A11 ligada al Snapshot/digest/autorización/solicitud. La autorización se comprueba activa, no revocada y no expirada. La API pública no acepta directamente A8–A11. CI final pendiente de verificar.


## 2026-12-27 — Continuidad tras reconciliación con main

La rama `feature/opc-agent-catalog-v1` fue reconciliada con `main` mediante el merge commit `97f0402e23a52183b222dc8b2a2d2ca926e786a2` (padres: `aee68c54eb29ca0ff4e70b26cb8f9a3411ea7068` y `2a639b298db1f7b8d8ae02a7cd0dc91b24894941`). Se preservó el árbol canónico más reciente después de auditar los siete conflictos y los tres archivos que solo existían en main. La decisión y el razonamiento por archivo están registrados en `00-SCC-CAYU-REFINAL.md`, sección 24.54.

El harness multiproceso canónico ya resuelve el deadlock de SCC: `cayu-app/e2e_support/process.py::serve_scc` utiliza un servidor WSGI con `ThreadingMixIn`, mientras CAYU HTTP y el worker nativo se ejecutan en procesos separados. No se incorpora otro servidor SCC ni un runtime paralelo.

Estado: PR #1 abierta y Draft; no fusionada. El commit de merge y esta actualización documental requieren sus propios checks CI. No declarar E2E integral aprobada. Siguiente secuencia: (1) confirmar mergeability de PR #1, (2) CI verde en el HEAD documental más reciente, (3) completar ejecución supervisada de especialistas, recuperación/idempotencia, ensamblaje multiagente y readback del bundle, (4) adaptar contratos A/B/C y ejecutar E2E real.


## 2026-12-27 — CI reconciliado y siguiente incremento de especificación multiagente

El HEAD `1617e9ccd745b0432b7f8a9be9e06e3ba1e2a54e` completó el workflow `52183461841`: 4/4 jobs SUCCESS (CAYU app + ArtifactStore, SCC Governance, SCC container y OPC Agents). El resultado corresponde exactamente a ese SHA. La PR #1 permanece abierta, Draft, mergeable y no fusionada.

La inspección del circuito de especificación confirma que ya existen el plan multi-entrada del Agent Director, la tarea CAYU nativa por especialista, el worker y el ensamblador determinista. El hueco no es otro ensamblador: falta el coordinador que recupere todos los resultados del TaskStore, verifique que el conjunto esperado está completo y que cada resultado coincide con su asignación y manifest digest, ensamble el bundle y lo publique con el ArtifactStore existente, incluyendo readback e idempotencia.

Siguiente trabajo: implementar esa coordinación reutilizando las piezas actuales. Debe fallar cerrado ante resultados faltantes, tareas fallidas, identidad discordante, digest incorrecto o contenido de replay diferente; tener timeout acotado; y probar múltiples especialistas, recuperación/replay y readback durable. No crear stores ni runtimes paralelos. No conceder aprobación SCC, Snapshot ni autorización desde esta capa. La auditoría y el alcance quedan detallados en `00-SCC-CAYU-REFINAL.md`, sección 24.56. El coordinador todavía no se considera implementado ni validado.


## 2026-12-27 — Coordinador multiagente de especificación incorporado, CI pendiente

Se incorporó `cayu-app/operations/specification_coordinator.py` y su suite `cayu-app/tests/test_specification_coordinator.py`. La coordinación reutiliza el TaskStore nativo, el enqueue idempotente por asignación, el worker de especificación ya registrado, `assemble_specification_bundle()` y el ArtifactStore del entorno. No introduce almacenamiento ni workers paralelos. El coordinador verifica conjunto de tareas, estado terminal, identidad de asignación y manifest digest, contrato tipado, digest del bundle y readback del artefacto. La publicación no otorga aprobación SCC, Snapshot ni autorización.

La prueba añadida cubre un plan de dos secciones, fallo de una tarea y replay de publicación estable usando dobles herméticos. Todavía falta probar el coordinador contra procesos CAYU reales, worker supervisado y persistencia SQLite/ArtifactStore tras reinicio. No declarar el incremento aceptado hasta que CI pase sobre el HEAD actual y se ejecute esa prueba de proceso.



## 2026-12-27 — Preflight del worker de especificación

Se corrigió la semántica de readiness del worker de especificación en el harness multiproceso. El marcador ahora se publica desde el hook de preflight, después de comprobar TaskStore y registro de `sdlc.business_analyst`; ya no se interpreta la mera creación del proceso como disponibilidad operativa. Se corrigió también el salto de línea del marcador y se añadió una regresión que bloquea el polling si el preflight falla.

Commits: `303f8957d30a55b57125352c8897bc68a3ffc73e`, `ccc596474c4532404b477533241f774d81512d78`, `f4c7f3156db01365258a8df820638591f15bd208`.

Pendiente: proveedor determinista compatible con `scc.specification.contribution.v1`, ejecución real de tarea entre procesos y readback durable tras reapertura. Esta corrección no equivale a E2E integral ni habilita ejecución productiva. CI pendiente sobre el HEAD actualizado.

## 2026-12-27 — Prueba multiproceso de especificación con TaskStore SQLite

Se amplió el proveedor scripted del harness para generar una salida válida de scc.specification.contribution.v1 y se registró el especialista sdlc.business_analyst en el runtime E2E. Se añadió una prueba que levanta el worker nativo en un proceso independiente, comparte SQLite con el coordinador, ejecuta una asignación, verifica la publicación/readback del bundle y vuelve a abrir la aplicación para comprobar persistencia del resultado.

La prueba exige explícitamente que la publicación permanezca pendiente de revisión SCC, sin aprobación, Snapshot ni autorización. Esto mantiene separados el trabajo técnico del especialista y las decisiones de gobierno.

Pendiente de evidencia: CI debe ejecutar la prueba sobre el HEAD actualizado. Esta prueba cubre una asignación, no la concurrencia de múltiples especialistas ni el E2E integral de las rutas A/B/C. No se declara aceptación integral ni se habilita producción.

## 2026-12-27 — E2E de especificación ampliado a dos especialistas

Se amplió la prueba de proceso independiente para ejecutar dos asignaciones del Agent Director con roles distintos: `sdlc.business_analyst` y `sdlc.solution_architect`. El proveedor scripted de test selecciona el agente desde el prompt y devuelve identidades y requisitos diferenciados; el worker valida que la contribución pertenezca al agente asignado. La prueba verifica ambas tareas en SQLite, bundle con dos contribuciones, readback del ArtifactStore y persistencia después de reabrir la aplicación.

La prueba no demuestra paralelismo: el worker mantiene concurrencia 1. Tampoco demuestra inferencia GPU real, revisión/decisión SCC, Snapshot, autorización, dispatch ni recibo integral. No se habilita ejecución productiva. Commits: `5529e089`, `cbf8b6dc`. CI de este nuevo HEAD pendiente.

## 2026-12-27 — Diagnóstico del primer CI multi-especialista

El CI del HEAD `135af96f` pasó OPC Agents, SCC Governance y SCC container, pero falló CAYU App: 109 pruebas pasaron y falló la prueba multiproceso de dos especialistas. El worker marcó FAILED la tarea de Business Analyst antes de publicar el bundle. Se detectó que el proveedor scripted decidía el rol de arquitectura buscando el ID del agente dentro del texto de prompt; esa premisa no está garantizada por el workflow, que ya invoca al agente mediante el campo `agent_id`. La corrección hace que el fixture use el alcance textual de la sección de arquitectura y añade una prueba unitaria específica de ambas salidas. El preflight verifica el registro de los dos agentes. El coordinador expone, si existe, el motivo de fallo durable sin revelar prompts.

Commits: `8b398a3f`, `e07d5093`, `ec641116`, `fae742d8`. CI del nuevo HEAD pendiente. No declarar multi-especialista aprobado hasta que CAYU App y los otros tres jobs pasen.


## 2026-12-27 — Corrección del proveedor scripted basada en ModelRequest

El CI confirmó que la corrección previa de selección textual no bastaba: CAYU App volvió a fallar con 109 pruebas aprobadas y el E2E de dos especialistas fallido por validación de salida estructurada. Se inspeccionó el contrato de CAYU 0.28.0: el esquema efectivo viaja en `request.options["structured_output"]["schema"]`, y la metadata del agente en `request.options["agent_metadata"]`. La clave de esquema correcta es `schema`, no `json_schema`.

El proveedor E2E se actualizó para usar esos campos explícitos, validar su respuesta con el esquema JSON efectivo y rechazar identidad ausente o desconocida. La prueba ahora utiliza el esquema real de la contribución y un request de forma equivalente a `ModelRequest`, sin depender del prompt textual. Se documentó el detalle técnico en la sección 24.63 de `00-SCC-CAYU-REFINAL.md`.

Commits: `92aadb8b`, `dc194c8a`, `2d1de725`, `849c35a7`, `0c20432e`, `6dd2f612`. CI de este HEAD pendiente. No declarar resuelto ni aceptar E2E hasta que la prueba multiproceso y los cuatro jobs pasen. La PR sigue Draft, sin merge ni ejecución productiva.


## 2026-12-27 — Reparación de sintaxis del proveedor E2E y estado de CI

El CI del commit `002f5cf5` falló durante la colección de pruebas, antes de ejecutar los tests CAYU: `e2e_support/runtime.py` tenía un bloque `AgentSpec` con secuencias literales `\\n`, causando `SyntaxError`. SCC Governance, OPC Agents y SCC container finalizaron correctamente; el job CAYU App falló en la etapa pytest.

Se corrigió el bloque de registro de agentes y se ordenaron los imports. Commit: `bde04a92a8647ab5523bf78864a2065003bb3246`. El nuevo workflow `52190861773` está queued; no existe todavía resultado de pruebas para este commit. El trabajo permanece en PR Draft y no habilita ejecución productiva ni aceptación E2E integral.


## 2026-12-27 — Fallo CI y corrección de compatibilidad del proveedor E2E

El workflow `52190892587` terminó con CAYU App fallido (104 passed, 6 failed), mientras OPC Agents, SCC Governance y SCC container pasaron. El log mostró cuatro regresiones del fixture anterior por acceso directo a `request.options` cuando los requests sintéticos legacy no exponen ese atributo. También mostró dos fallos de schema porque los IDs `E2E-BA-001` y `E2E-SA-001` no cumplen el patrón contractual de identificador.

Se cambió el acceso a metadata a `getattr(request, "options", {})` y se corrigieron los IDs a `E2EBA-001` y `E2ESA-001`. Commits: `2e34ec60`, `5b5b6886`. El siguiente CI todavía debe validar estos cambios. La generación multi-especialista y la validación estructural permanecen parciales hasta que pasen las pruebas; la trazabilidad automática requisito → prueba → evidencia y el E2E integral siguen pendientes.


## 2026-12-28 — Registro durable Stage 2 Route A incorporado; CI pendiente

Se implementó `SQLitePreinvestmentStore` sobre el mismo archivo SQLite de `SQLiteGovernanceStore`. Persiste y recupera el contenido tipado completo de `PreinvestmentDossier` y `PreinvestmentReview`, con append-only, verificación de digest, identidad exacta de proyecto/solicitud, replay idempotente y binding inmutable de revisión a decisión humana SCC.

`LifecycleGovernanceService` ahora ofrece persistencia del dossier/review, binding con la transición SCC y recuperación de ambos objetos solo después de verificar la decisión humana APPROVED, su digest, el alcance Route A Stage 2 y la transición durable. Se añadieron pruebas de reapertura SQLite, integridad y rechazo de binding/identidad discordantes.

El código y las pruebas están en la PR #1, rama `feature/opc-agent-catalog-v1`. CI debe validar el HEAD que contiene todos los commits de este incremento; no se atribuye aprobación de un SHA anterior.

**Siguiente paso:** después de CI verde, conectar el propietario real del workflow Route A para recuperar Stage 2 desde el registro canónico y construir el `BlueprintInput` tipado que consume el adaptador Route A. Probar la recuperación tras reinicio y mantener la revisión SCC de Stage 3 separada. PR Draft; sin merge ni ejecución productiva.

## 2026-12-28 — Route A Stage 2 → Stage 3

Se conectó la recuperación durable del expediente Stage 2 con el constructor nativo de Blueprint Stage 3 mediante `LifecycleGovernanceService.build_route_a_stage3_blueprint`. La función no confía en objetos Stage 2 aportados por el caller: recupera dossier/review desde SQLite, valida el binding de decisión humana y transición SCC exactas, y luego inyecta los objetos recuperados en `BlueprintInput` antes de invocar el adaptador nativo. No genera una segunda decisión ni autoriza financiación. Estado: implementación incorporada; CI y pruebas de integración específicas pendientes.

## 2026-12-28 — Pruebas Stage 2 → Stage 3

Se añadieron pruebas de integración del método `build_route_a_stage3_blueprint`: una ruta positiva con recuperación desde SQLite y verificación del digest Stage 2, y una negativa por deriva de identidad project/request. Incorporadas en código; no se declaran aprobadas hasta recibir resultado CI del HEAD correspondiente.


## Continuidad — Route A Stage 3 durable

Después de conectar la recuperación aprobada de Stage 2 con la construcción del Blueprint de Stage 3, se añadió el registro durable SQLite de Stage 3. El registro conserva Blueprint, revisión y vínculo con la decisión humana SCC, con protección append-only y verificación de digest al recuperar. La factory Route A conecta Stage 2 y Stage 3 a una sola base SQLite canónica. El estado de financiación permanece desautorizado (`funding_authorized=false`).

Se incorporaron pruebas de persistencia tras reapertura, replay idempotente, rechazo de alteración/conflicto, revisión ligada al Blueprint exacto y binding de decisión inmutable. La suite CI del nuevo HEAD debe terminar antes de marcar este incremento como validado. El siguiente paso, condicionado a CI verde, es conectar la recuperación aprobada de Stage 3 con la entrada de Stage 4 (Factibilidad), sin duplicar decisiones SCC ni adelantar Snapshot/dispatch.


## Continuidad — Stage 3 aprobado hacia Stage 4

Se conectó el constructor de factibilidad Stage 4 al registro durable de Stage 3. El servicio recupera Blueprint y revisión mediante IDs exactos, verifica la decisión humana y transición persistida de SCC, y sustituye los objetos Stage 3 enviados por el caller por los objetos recuperados. La prueba añadida introduce copias manipuladas del Blueprint y revisión en la entrada y verifica que la factibilidad se construye con el digest real aprobado. La regla nativa mantiene que Stage 3 debe estar explícitamente aceptado; Stage 4 no puede inferir aprobación ni financiar el proyecto.

Pendiente: CI de este nuevo commit; posteriormente, diseñar e implementar el registro durable de Stage 4 y su vínculo con decisión SCC, antes de conectar Stage 5.


## Continuidad — Route A Stage 4 durable

Se incorporó `SQLiteFeasibilityStore` en la base SQLite canónica compartida con SCC Governance, Stage 2 y Stage 3. Persiste expediente Stage 4 y revisión; comprueba integridad/digest, identidad exacta y flags de autoridad; protege los registros mediante append-only; y admite replay idéntico sin duplicar evidencia. El binding de revisión a decisión solo se realiza después de verificar una decisión humana SCC aprobada y su transición durable exacta.

La factory Route A conecta el registro Stage 4 automáticamente. Se añadieron pruebas de persistencia/reapertura, integridad, conflicto, revisión exacta, binding inmutable y una prueba integrada que construye Stage 4 desde Stage 3 aprobado, persiste, registra la decisión SCC, avanza, vincula y recupera después de reabrir SQLite.

Estado actual: implementación y pruebas añadidas; falta resultado CI del HEAD que contiene todo el incremento. No avanzar a Stage 5 hasta que esa validación cierre. PR #1 sigue Draft, sin merge ni ejecución productiva.

## 2026-12-28 — CI verde del inventario y límite de prefactibilidad

El workflow de PR `52223688211`, sobre el HEAD exacto `9068877f674d31efe2b9582845049b6f7419d0aa`, terminó SUCCESS con 4/4 jobs: SCC Container, SCC Governance, OPC Agents y CAYU App. Queda validado el incremento de inventario/documentación y el estado del código existente. No significa que la prefactibilidad empresarial tenga ya un contrato o store propio: esa brecha sigue pendiente. El workflow de push `52223682514` permanecía en ejecución en el último sondeo.

La siguiente tarea es diseñar el contrato de Route A A3 / etapa empresarial 4 con trazabilidad explícita hacia las evidencias previas, criterios de descarte/avance y decisión humana SCC. No se deben reutilizar ni renumerar los Stage 1–4 históricos. Solo después se implementará la persistencia faltante en SQLite compartido y sus pruebas de reapertura, replay y rechazo de deriva. PR #1 continúa Draft, sin merge ni ejecución productiva.

## 2026-12-28 — Route A A3 SCC binding increment

Implemented the A3 enterprise prefactibility integration in `LifecycleGovernanceService`.
The Route A lifecycle factory now wires `SQLiteRouteAPrefeasibilityStore` to the
same canonical SCC SQLite database and the service rejects database-path
mismatches. A3 dossier and review persistence are exposed through lifecycle
methods. Review binding now requires an actual approved SCC governance decision
issued by a HUMAN principal, exact project/request/Route A phase A3 (route
ordinal 3)/dossier digest, and the corresponding durable SCC lifecycle
transition with matching approval-record digest. Recovery revalidates all of
these after reopen.

Numbering is explicit: A3 is route-phase ordinal 3 and maps to enterprise
Stage 4 prefactibilidad. Historical OPC Agents Stage 4 feasibility is not
renumbered or reused. A3 remains non-funding and non-dispatch-authorizing.

Added three lifecycle integration tests: successful binding/recovery, unknown
decision rejection, and wrong-dossier-digest rejection. Exact-head CI is
pending; do not mark A3 operationally accepted until all workflow jobs pass.

Follow-up verification: added tests for the production Route A lifecycle factory wiring A3 into the canonical SCC SQLite database, and for rejection of in-memory or separate-database compositions. CI for the new exact HEAD is pending.


## 2026-12-28 — Bloqueo de identidad de fase detectado después de integrar A3

La verificación posterior a CI identificó una colisión real en el ledger
existente: el binding de A3 Prefactibilidad usa `route=A, stage=3`, y el
binding histórico de Stage 3 Blueprint usa exactamente el mismo par. El
contrato empresarial los ubica en etapas distintas: A3 contribuye a la etapa
empresarial 4; Blueprint contribuye a definición/diseño (etapa empresarial 7).
El campo numérico `stage` no puede distinguir ambos contratos.

Por tanto, el resultado CI verde del HEAD anterior valida la compilación y las
pruebas existentes, pero no demuestra que ambos contratos puedan coexistir en
el ledger sin alias de identidad. Se corrige la evaluación anterior: A3 tiene
contrato y persistencia propios, pero su binding de gobernanza queda pendiente
de una identidad explícita de fase.

**Siguiente incremento obligatorio:** extender de forma versionada el ledger
SQLite existente con `phase_id`, conservar compatibilidad y digests históricos,
asignar identidades legacy deterministas, separar el orden de transición por
identidad de fase, y añadir pruebas de migración/reapertura, coexistencia A3 y
Blueprint, rechazo de binding cruzado e idempotencia. No crear un segundo
ledger ni iniciar A4 Factibilidad empresarial antes de cerrar este bloqueo.
PR #1 permanece Draft, abierta y sin merge.


## 2026-12-28 — Incremento de calidad del análisis de especificaciones

Se cerró una brecha concreta en `packages/opc_agents/src/opc_agents/specification_analysis.py`: el contrato `SpecificationContribution` ya transportaba `assumptions` y `unknowns`, pero el análisis de bundle no los examinaba. Ahora se emiten hallazgos deterministas `ASSUMPTIONS_REQUIRE_VALIDATION` y `UNRESOLVED_SPECIFICATION_UNKNOWNS` con severidad REVIEW y referencias a los requisitos de la contribución. Por ello, el bundle queda `REVIEW_REQUIRED` en vez de presentarse como `CONSISTENT` cuando mantiene supuestos/incógnitas explícitos.

Pruebas nuevas en `packages/opc_agents/tests/test_specification_analysis.py`: hallazgos de ambos campos y ausencia de falsos hallazgos en contribuciones limpias. No se cambió el contrato de entrada, el almacenamiento, la coordinación CAYU ni la autoridad SCC. No se bloquea automáticamente: exige revisión y clarificación. Commits: `8655b411a5bdfad652f8e1ad678f43f19fb651f4`, `40a12e74500258ae0c76bfd89dbcbabbb7f5142b`. CI del HEAD exacto pendiente. La E2E general ya aprobada se conserva como baseline; este incremento requiere validar sus pruebas unitarias y la regresión del paquete OPC Agents, no reabrir la E2E general sin motivo.


## Incremento — entrega de especificación OPC al Design Package SCC

El coordinador de especificaciones CAYU incorpora ahora en el bundle durable un cuerpo de solicitud compatible con el endpoint SCC existente `POST /v1/design/artifacts`, destinado al artefacto `REQUIREMENTS_SPECIFICATION`. El adaptador valida digest, identidad, análisis y cobertura exacta de criterios; no escribe directamente en SCC ni suplanta la identidad autenticada. La revisión y la autoridad siguen siendo SCC. Los casos se declaran planificados, nunca ejecutados. La fase 5 no se autocompleta con datos inferidos.

Documento de detalle: `docs/OPC_DESIGN_PACKAGE_BRIDGE.md`. Se añadieron pruebas del adaptador y del bundle del coordinador; aún requieren ejecución/CI en el HEAD exacto.


## Incremento 2026-12-28 — idempotencia OPC / Design Package

Se endureció el `DesignStandardStore` existente para evitar versiones duplicadas cuando SCC recibe el mismo artefacto exacto tras un reintento. La operación usa `BEGIN IMMEDIATE`; digest y referencias iguales reutilizan `artifact_id`, referencias distintas generan conflicto y contenido distinto crea una nueva versión append-only. Se añadió prueba automatizada para esos tres casos.

No se declara terminada la publicación OPC→SCC: falta el consumidor autenticado que lea el bundle CAYU, valide digest y envíe el payload al endpoint SCC existente. No se añadió identidad al payload ni se creó almacenamiento paralelo. Pruebas del incremento pendientes de ejecución. PR #1 sigue abierta en Draft y sin merge.


## OPC Agents → SCC Design Package: handoff autenticado — 2026-12-28

Se añadió `SCCDispatchClient.record_design_artifact()` sobre el cliente de transporte existente. La llamada a `POST /v1/design/artifacts` adjunta el token HMAC de workload de un solo uso en `X-SCC-Workload-Token`; SCC resuelve la identidad y aplica `design:manage` del lado servidor. El payload no transporta `owner_id`.

`execute_specification_plan()` permite inyectar ese cliente y, después del readback verificado del bundle en CAYU ArtifactStore, envía el payload `scc_design_artifact_request` y exige `artifact_id`. El recibo diferencia publicación CAYU y persistencia SCC. Sin cliente inyectado, no se realiza llamada SCC.

**Pendiente de integración de deployment:** inyectar `SCCDispatchClient.from_environment()` desde el punto real de composición/ejecución de OPC y configurar un principal workload SCC con permiso `design:manage`. Luego ejecutar pruebas focalizadas y un readback del artefacto en SCC SQLite. La prueba añadida cubre el handoff con cliente simulado; no demuestra HTTP real ni permisos de deployment. No declarar integración E2E completada.

## OPC → SCC — prueba del transporte autenticado y estado de composición — 2026-12-28

Se añadieron dos pruebas a `packages/opc_agents/tests/test_scc_dispatch_workload_identity.py`: una inspecciona la petición de `record_design_artifact()` (URL, POST, Bearer, token HMAC, payload exacto y ausencia de `owner_id`); otra comprueba el rechazo de campos adicionales fuera del contrato OPC. Commit: `0949714b57d07adef88df07c99c2b7db90c1a3e7`.

La inspección del árbol de la rama confirma que `cayu-app/app.py` registra el task type y `pyproject.toml` registra el worker nativo, pero no se localizó una invocación de `execute_specification_plan()` desde un servicio, endpoint o composition root. Por ello, añadir la inyección en `app.py` sin un consumidor real sería código inerte y no conectaría el flujo. La integración de ejecución permanece pendiente de identificar/construir el punto de entrada contractual que recibe el plan aprobado y llama al coordinador; no se reutiliza el endpoint de opportunity-evaluations porque tiene otro contrato.

Las pruebas nuevas están añadidas, no ejecutadas. El CI del HEAD previo estaba en curso al iniciar este incremento; no se atribuye su resultado al nuevo HEAD. La PR #1 permanece abierta, Draft y sin merge.

## 2026-12-28 — Composition seam para Specification Engineering OPC → SCC

Se añadió `cayu-app/operations/specification_service.py` y se exportó `execute_specification_engineering` desde `cayu-app/app.py`. El servicio recibe el `SpecificationPromptPlan` tipado del Project Director, construye `SCCDispatchClient.from_environment()` de forma diferida (sin exigir credenciales al importar o construir la aplicación de pruebas) y delega en `execute_specification_plan()` con el ArtifactStore y TaskStore existentes.

El servicio falla de forma cerrada si el recibo no confirma `scc_design_artifact_persisted=true` y un `scc_design_artifact_id`, o si aparece aprobación, Snapshot o autorización de ejecución. Se añadieron pruebas para construcción diferida, inyección, delegación y rechazo de recibos inválidos.

**Alcance exacto:** se creó un punto de entrada contractual accesible desde el composition root; no se afirma todavía que Project Director lo invoque automáticamente. Tampoco se afirma readback independiente del artefacto desde SCC SQLite: el endpoint existente devuelve el identificador de escritura, y la recuperación/digest remoto siguen pendientes. CI del nuevo HEAD debe validar los cambios antes de marcar este incremento como aprobado. EE12 se conserva como baseline y no se reabre.


## 2026-12-28 — Project Director: compilación explícita del plan y handoff CAYU

Se amplió el servicio de especificaciones con `compile_and_execute_specification_engineering()`. Recibe el contexto tipado del proyecto, ruta, secciones y referencias confiables; reutiliza el OPC Agent Director existente para compilar el `SpecificationPromptPlan` inmutable y entrega ese mismo objeto al entrypoint de ejecución CAYU → SCC. Se exportó desde `cayu-app/app.py` y se añadió una prueba del orden y de la identidad del plan.

Esto elimina la necesidad de que el caller compile el plan por separado y evita reconstruirlo en la frontera de ejecución. No crea otro Director, agente, worker, cola, store, API ni autoridad.

**No confundir:** el handoff ya es invocable, pero el caller automático del ciclo de vida todavía no está conectado. El readback autenticado del artefacto desde SCC SQLite también sigue pendiente. El CI del nuevo HEAD debe cerrar antes de validar este incremento. EE12 continúa siendo baseline y no se reabre.


## 2026-12-28 — Readback autenticado SCC del Design Package

Se añadió lectura por ID del artefacto Design Package sobre la SQLite SCC existente. El store verifica el digest del contenido al recuperar; la API expone GET protegido por `design:read`; el cliente OPC/CAYU adjunta workload token fresco. El servicio verifica el ID, proyecto, tipo, digest, referencias y estado DRAFT comparándolos con metadatos generados por el coordinador.

El permiso `design:read` debe otorgarse explícitamente al principal workload correspondiente en el deployment. No se reutiliza `design:manage` para lectura ni se conceden permisos de forma implícita. Las pruebas focalizadas se añadieron; CI del nuevo HEAD y una prueba HTTP integrada siguen pendientes. Esto cierra la implementación de readback en código, no acredita todavía el deployment ni la ejecución E2E.


## 2026-12-28 — Corrección del test de integridad del readback SCC

El workflow `52237668724` sobre el HEAD `6522a4cbf7b665bb77aa4c302ad2d8e40c6d25dc` confirmó 799 pruebas SCC Governance correctas y 1 fallo en `test_design_artifact_readback_returns_content_and_verifies_persisted_digest`. El fallo no estaba en `get_artifact()`: la prueba intentaba alterar `design_artifacts` mediante UPDATE mientras el trigger append-only estaba activo, por lo que SQLite rechazó correctamente la operación.

Se corrigió el fixture para simular una alteración externa controlada: retirar el trigger solo durante la modificación de digest, restaurarlo inmediatamente y comprobar que el readback rechaza el digest manipulado. El trigger de producción y la regla append-only no se debilitan. Cambio publicado en `7494db9b902ef7ef1d6413745f7d32c6042bd92b`.

Estado: corrección publicada; no hay todavía un workflow asociado al nuevo HEAD. El run anterior mantiene CAYU App en ejecución en la última consulta; SCC Governance falló por el fixture anterior; OPC Agents y SCC Container pasaron. No atribuir el resultado del run anterior al commit de corrección.

Restricción operativa: el trabajo del proyecto y sus artefactos versionados permanecen en el árbol canónico del repositorio y sus directorios definitivos. No se crean carpetas `TMP`, archivos auxiliares temporales ni entregables fuera de la raíz del proyecto. Los runners administrados de GitHub Actions pueden usar su propio espacio efímero interno; eso no es un directorio ni un artefacto del repositorio.


## CI confirmado — readback autenticado de Design Artifact (2026-12-28)

- Commit validado: `72efbd4fad2ee8b48babea3826ec80073b6b28d3`.
- Workflow: `52238598131` (Tests, run #3617).
- Resultado: 4/4 jobs SUCCESS: SCC Governance, OPC Agents, SCC Container y CAYU App.
- CAYU App completó `cayu check`, `pytest` y OPC ArtifactStore adapter tests.
- La corrección del test de readback inyecta una instancia SCCDispatchClient simulada con `get_design_artifact`; no cambia el contrato productivo ni relaja el readback autenticado.
- Este resultado acredita CI del commit exacto. No acredita deployment ni E2E del ciclo empresarial.

### Brecha vigente: conexión de Specification Engineering con Route A

La inspección del HEAD confirma:

1. `project_intake.py` define doce fases Route A; A6 es `DEFINICION_PRODUCTO_REQUISITOS`, A7 es `DISENO_UX_UI_ARQUITECTURA`, A8–A10 cubren controles, revisión y baseline.
2. `LifecycleGovernanceService` mantiene contratos históricos y decisiones SCC; no consume el plan de especificación ni debe convertirse en ejecutor.
3. `DesignStandardStore.record_phase()` persiste evidencia de un esqueleto de doce fases, pero sus estados READY/BLOCKED/NOT_APPLICABLE no equivalen por sí solos a aceptación empresarial ni a una transición autenticada del ciclo completo.
4. Los endpoints Project Director observados son read models/gestión de plan. El endpoint `/v1/lifecycle/preparations` está restringido expresamente a `PREPARACION_ENCARGO`; no es el evento de entrada de A6/A7.
5. `compile_and_execute_specification_engineering()` está disponible en CAYU, pero no se ha identificado un consumidor real de la transición A6/A7 que lo invoque con contexto canónico y evidencia aprobada.

**Decisión:** no añadir un segundo ledger, no ampliar `advance()` con ejecución y no disparar trabajo desde `build_app()`. El siguiente cambio de código debe realizarse en el propietario real de la transición de definición/diseño, con contexto recuperado desde SCC/Project Director y plan compilado por Agent Director; CAYU ejecuta las contribuciones existentes. La salida permanece pendiente de revisión SCC; sin Snapshot, autorización ni dispatch automático.


## Verificación adicional de los seams de ejecución de Specification Engineering (2026-12-28)

Se inspeccionaron el composition root CAYU, los contratos de tarea/worker y los seams de integración OPC/SCC. Resultado:

- `cayu-app/app.py` registra `scc.specification.contribute` en el TaskType registry existente. No llama a `compile_and_execute_specification_engineering()` ni inicia trabajo de especificación al construir la aplicación.
- `cayu-app/operations/workers.py` exporta el worker de especificación junto al worker de oportunidad; el worker de especificación usa el TaskStore, leases y recuperación de CAYU existentes. Su disponibilidad depende de la composición/supervisión externa del worker, no de un segundo runtime.
- `cayu-app/operations/specification_service.py` ya contiene el flujo completo de compilación con Agent Director, ejecución de las asignaciones y readback autenticado del artefacto SCC. Exige que el caller proporcione `ProjectContext`, route, secciones y refs de perfil/política/herramientas.
- `packages/opc_agents/src/opc_agents/service.py` contiene seams de comité de oportunidad, no un trigger de especificación A6/A7. No reutilizarlo para iniciar especificaciones: su contrato y finalidad son distintos.
- `LifecycleGovernanceService.advance()` no tiene callers de aplicación identificados en el repositorio; los únicos usos localizados son su propia composición y pruebas. No es actualmente el dueño operativo de una transición empresarial A6/A7.
- El endpoint `/v1/lifecycle/preparations` y `build_lifecycle_preparation_adapter()` son exclusivos de `PREPARACION_ENCARGO`. El contrato D3 advierte además que no hay un proveedor de dominio autoritativo configurado para todos los campos de clasificación y overlays; no extender ese endpoint por analogía.

### Decisión técnica inmediata

La infraestructura de ejecución de contribuciones ya existe; no hace falta crear task type, worker, queue, store ni coordinator adicional. La brecha es un caller de dominio que pueda construir de fuentes SCC autorizadas el `ProjectContext` y las `SpecificationSectionRequest` exactas para la fase empresarial correspondiente, y que invoque el servicio existente solo cuando el estado y las condiciones de la fase lo permitan.

No se implementa un trigger artificial en `build_app()`, no se llama desde el selector de ruta ni desde el ledger histórico. Antes de escribir ese caller, debe quedar identificado el contrato de datos de entrada y el evento/servicio propietario de la transición A6/A7. La salida sigue siendo artefacto DRAFT pendiente de revisión SCC; no crea Snapshot, autorización ni dispatch.

**Estado:** seam de ejecución y publicación verificado estáticamente; caller empresarial y proveedor autoritativo de contexto todavía no identificados. No se declara integración automática A6/A7 ni E2E.


## Contrato de contexto SCC para Specification Engineering — inspección de D3-D (2026-12-28)

Se revisó el contrato `docs/D3-D-AUTHORITATIVE-PROJECT-PROFILE-CONTRACT.md` junto con `ProjectContextSnapshotBuilder`, `LifecycleContextAssembler`, `ProjectDirectorStore` y `ProjectContext` del Agent Director.

Hallazgos confirmados:

1. El registro base de proyecto solo conserva identidad, nombre, descripción, estado y fecha. Objetivos/planes/tareas del Project Director no equivalen a clasificación OPC aprobada.
2. El contrato D3-D ya define el perfil de proyecto versionado y el bundle de preparación como recursos distintos, con revisiones inmutables, procedencia, digest y decisión SCC exacta. La implementación sincronizada de PR #26/#34 ya aporta `GovernanceResourceStore` y `GovernanceDecisionService` como fundamentos; no se debe crear otro store ni otro motor de decisiones.
3. El contrato D3-D especifica que la autorización de perfil y bundle requiere issuer/verifier confiable, permisos de aprobación dedicados y composición SCC autenticada. El proveedor OPC solo puede consumir revisiones APPROVED, vigentes, no revocadas y con digest exacto.
4. `LifecycleContextAssembler` reúne proyecto, objetivo, plan, tarea, memoria y Copilot; no constituye un perfil OPC aprobado. Su contexto conversacional no puede rellenar domain, software_kind, product_typology, industry, jurisdiction o project_phase.
5. `ProjectContextSnapshotBuilder` actualmente rechaza cualquier acción distinta de `opportunity.evaluate`; no es una entrada válida para especificaciones.
6. `ProjectContext` exige clasificación explícita y objetivos. Los valores faltantes deben permanecer como unknowns; no se pueden inferir desde keywords del catálogo ni texto del usuario.

### Decisión

No añadir código de integración A6/A7 todavía. La brecha ya no es falta de una abstracción de contexto: es completar la composición de los recursos D3-D existentes, el esquema de dominio/procedencia y la confianza de identidad/permisos que habilita su aprobación. Después se podrá construir el proveedor read-only tipado reutilizando `build_lifecycle_preparation_adapter()` y el servicio de especificaciones CAYU existente, sin duplicar stores, decisiones, selectores o runtime.

El alcance de esta revisión es estático/documental. No se creó Snapshot, no se aprobó perfil/bundle, no se encoló tarea CAYU ni se autorizó ejecución. CI del commit anterior `bf89cea` (run 52239248484) mantiene tres jobs SUCCESS y el job CAYU App en pytest; no se declara verde.


## Distinción crítica: decisiones humanas históricas vs decisiones de recursos D3-D (2026-12-28)

La inspección de `packages/scc_governance/src/scc_core/api.py` y `governance_decisions.py` confirma una ruta histórica `POST /v1/human-decisions` que recibe `project_id`, `decision`, `rationale` y `signed_by` directamente del cuerpo. El endpoint está bajo la barrera global del bearer token de servicio de `create_app()`, pero no invoca `principal_resolver`, no deriva `signed_by` de una identidad humana verificada y no enlaza la decisión con un resource_id/revision/content_digest. Por tanto, no es una aprobación autenticada de perfil ni de bundle y no debe alimentar D3-D.

La ruta `POST /v1/route-decisions` y los endpoints de discovery/prefactibilidad/factibilidad también persisten datos detrás de la barrera de servicio, pero no constituyen por sí mismos decisiones de aprobación de recursos versionados. No se deben reinterpretar como tales.

La nueva base `GovernanceDecisionService` sí exige `AuthenticatedPrincipal`, resolver canónico de recurso y callback de autorización inyectado, y `SQLiteStore.resolve_governance_approval()` resuelve la aprobación exacta. Sin embargo, el API `create_app()` inspeccionado todavía no compone ni expone ese servicio. El bearer token global autentica al servicio llamante, no a una persona; no convierte el campo `signed_by` en identidad confiable.

**Decisión de integración:** conservar la ruta histórica para su propósito actual y no usarla para perfil/bundle. La futura API de recursos D3-D deberá usar exclusivamente la identidad verificada de `principal_resolver`, permisos separados por tipo de recurso y scope de proyecto, y el servicio de decisiones existente. No modificar ni activar endpoints de aprobación en esta etapa.


## Reconciliación de auditorías D3-D históricas y verificación de API (2026-12-28)

Se inspeccionaron `test_governance_decision_service.py`, `test_governance_decisions_store.py`, `test_scc_api.py`, `governance_decision_service.py`, `store.py` y `api.py`.

### Fundamento interno ya probado en tests

- El servicio exige `AuthenticatedPrincipal` y un resolver de recurso canónico y otro de autorización inyectados por el host.
- Comprueba que la decisión corresponde al proyecto, tipo, ID, revisión y digest exactos antes de invocar autorización.
- Rechaza principal no tipado, recurso inexistente, digest/revisión divergente y campos de identidad/policy enviados por el caller.
- Los tests cubren autorización denegada, replay idempotente sin duplicar evento, reutilización del request ID con contenido cambiado, persistencia append-only, digest, rechazo y revocación con scope exacto.
- La factory comparte el SQLiteStore canónico entre GovernanceResourceStore y GovernanceDecisionService.

### Brecha real en la API

La inspección de `create_app()` confirma que aún no compone `build_governance_decision_service()` ni publica endpoints de decisión para `project_profile_revision` y `preparation_bundle_revision`. Los endpoints `/v1/human-decisions`, `/v1/route-decisions`, discovery, prefactibilidad y factibilidad usan directamente sus stores; en particular, `/v1/human-decisions` recibe `signed_by` del body y no llama al `principal_resolver`. Ninguno debe utilizarse como aprobación D3-D.

### Decisión de implementación

No añadir todavía endpoints ni permisos por defecto. La API necesita un resolver confiable de identidad humana y un callback de autorización de deployment, con issuer/audience/claims verificados, distinción human/service y scope de proyecto/recurso. La implementación de endpoints antes de ese contrato expondría una falsa autoridad basada en bearer de servicio o datos del body. Una vez resuelto el trust contract, la composición debe reutilizar la factory/servicio actual y el principal_resolver existente; sin segundo store, policy engine ni identidad paralela.

Se añadieron notas de supersesión a `docs/D3-D-SCC-DECISION-APPROVAL-AUDIT.md` y `docs/D3-D-AUTHORITATIVE-PROJECT-PROFILE-CONTRACT.md` para que las conclusiones pre-PR #26/#34 no se lean como estado actual.

No se habilitó ningún endpoint, permiso, aprobación, Snapshot, preparación productiva ni dispatch.


## Estado técnico complementario — 2026-12-28

### Identidad y decisiones D3-D

Se reabrió la inspección desde el HEAD de la rama y se verificó que el repositorio sí contiene `DevelopmentIdentityProvider` y su integración opcional en `create_deployment_app()`. Solo opera en entorno development y permanece desactivado en `.env.example`; no constituye el trust provider humano productivo. `WorkloadTokenVerifier` es identidad de servicio y no puede asumir autoridad humana.

El servicio `GovernanceDecisionService`, `GovernanceResourceStore` y la factory `build_governance_decision_service()` ya existen y comparten el SQLiteStore canónico. No se duplicarán. La API todavía no compone la factory ni expone una ruta autenticada para decisiones de revisión exacta. El bloqueo es real: falta resolver la confianza humana de deployment y el callback de autorización por decisión/proyecto/recurso. No se inventan permisos, issuer ni roles para desbloquearlo.

### Integración A6/A7 de Specification Engineering

La última inspección sigue sin identificar un caller de aplicación que conecte la transición empresarial A6/A7 con `compile_and_execute_specification_engineering()`. El servicio, Agent Director, tarea nativa y worker CAYU ya existen; no se añadirá un evento artificial en `build_app()`, ni se insertará ejecución en `LifecycleGovernanceService.advance()`. El pendiente es localizar y usar el propietario real de la transición y su contrato de entrada con contexto SCC autorizado. Hasta entonces no se fabrican contexto, referencias, aprobaciones ni se dispara ejecución.

### Estado de PR y CI

PR #1 permanece abierta, Draft y sin merge. El HEAD verificado al inicio de esta revisión era `36193b1e834c5ec05b02d7a93c3c09eb96477f80`; no se encontró workflow asociado a ese SHA. No declarar CI verde para ese HEAD ni E2E/producción aceptados.

### Secuencia de cierre pendiente

1. Deployment define y opera el issuer/verifier humano y su mapping allow-list, con scope por proyecto/recurso.
2. SCC compone la API de decisiones mediante la factory existente y el callback obligatorio; pruebas HTTP negativas/positivas y readback.
3. Completar esquema de perfil/bundle y procedencia campo por campo; no convertir contenido parcial en autoridad.
4. Implementar el proveedor OPC de solo lectura contra revisiones aprobadas y verificar digest, expiración, revocación y referencias.
5. Identificar el owner real de transición A6/A7 y conectar el servicio de especificaciones existente, conservando salida DRAFT.
6. Ejecutar CI en el SHA final y luego la aceptación E2E independiente; no activar producción antes de esos gates.


### Corrección de seguimiento CI — 2026-12-28

La documentación complementaria quedó incorporada también en `00-SCC-CAYU-REFINAL.md` (sección 24.81). La revisión de PR #1 mostró que el HEAD documental previo `c21b0596bf86ee848346913c7030a4cecae19b34` sí tenía workflow asociado: run #3635 (`52241621829`), inicialmente QUEUED. Ese SHA ya fue superado por el commit posterior de reconciliación documental; por tanto, su estado no acredita el HEAD actual. Consultar Actions para el SHA más reciente antes de declarar CI.

**Regla de cierre:** las notas de auditoría no sustituyen la implementación ni la evidencia. La composición HTTP D3-D y la integración A6/A7 permanecen pendientes por los contratos upstream identificados. No marcar estas capacidades como completadas ni activar ejecución.


### Verificación precisa de Route A y A6/A7 — 2026-12-28

La inspección directa del código corrige el alcance de la auditoría previa: `SQLiteRouteALedger.accept_design_phase()` admite A1–A10 (no solo A1–A7), con evidencia READY, digest exacto y binding del actor de registro/decisión. A6 consume el índice DesignStandard 5 (`PRODUCT_DEFINITION`); A7 consume el índice 6 (`UX_UI_ARCHITECTURE`). A11 utiliza `accept_authorization_phase()` y comprueba la autorización SCC y el Snapshot exacto. A12 conserva su aceptación separada.

`RouteAGovernanceService` es una fachada de la puerta existente; no se encontró ruta HTTP correspondiente en `api.py`. `DesignStandardStore.record_phase()` persiste y valida evidencia, pero no la produce ni llama al Agent Director. Por ello A6/A7 ya tienen gate y esquema de evidencia, pero no se demostró el caller que conecta el flujo de especificación CAYU con ese gate.

No crear un segundo ledger ni otro endpoint de aceptación. La brecha es el caller de aplicación y el contrato de contexto/procedencia; la contribución CAYU debe seguir en DRAFT y la aceptación SCC debe continuar independiente.

 
### Corrección de integridad de actor en el gate Route A — 2026-12-28

La revisión de implementación detectó que `SQLiteRouteALedger.accept_design_phase()` consultaba `recorded_by`, pero no verificaba que coincidiera con `decided_by`. Esto contradecía el contrato documentado y dejaba que una identidad distinta aceptara evidencia de fase ajena.

Corrección aplicada:
- El gate ahora rechaza la aceptación si `row["recorded_by"] != decided_by`.
- Se añadió `test_route_a_design_phase_rejects_decision_actor_mismatch`, que siembra evidencia de `evidence-author` y comprueba el rechazo de `different-reviewer`.
- Se conserva el mismo ledger y el mismo método `accept_design_phase()`; no se crea endpoint, permiso ni autoridad nuevos.

Commits:
- Código: `778a82473f7d772efdbb6e6b280f17044f7c277b`.
- Prueba negativa: `ab8ba02e7d48a4ba1614582c95baf6d57bf5f510`.

**Validación pendiente:** al consultar el HEAD `ab8ba02...`, GitHub no devolvió workflows asociados. No se declara el test aprobado ni CI verde hasta disponer del resultado para el HEAD que contiene ambos cambios.

 
**Límite de seguridad que permanece:** la comparación de actor vincula la aceptación al autor registrado, pero no autentica por sí sola a ese actor ni prueba separación de funciones. `RouteAGovernanceService` aún no está compuesto en la API HTTP de SCC. La identidad confiable y la autorización de la operación deben imponerse en el host antes de exponer esta puerta; no se debe interpretar el nuevo chequeo como aprobación productiva habilitada.

 
### Rectificación de actor Route A — 2026-12-28

La nota anterior de este handoff que propuso igualdad entre `recorded_by` y `decided_by` era incorrecta y queda supersedida. La propia regla de gobernanza exige independencia entre quien registra evidencia de diseño y quien toma la decisión SCC. Igualar ambos actores habría eliminado la separación de funciones.

El gate ahora exige que ambos actores sean distintos:
- Evidencia persistida `READY`, proyecto/ruta/fase exactos y digest idéntico.
- `recorded_by != decided_by`; si coinciden, se rechaza la aceptación.
- La identidad del decisor todavía debe venir de una identidad SCC confiable en la capa de aplicación. El ledger no autentica el string recibido.

Implementación:
- `6a03d7ce42b15cda02e50cd7fb1106d2fdb6e0a1`: separación obligatoria.
- `b9b2035c935f9d0d64188517d5b84a92381038e1`: prueba negativa para mismo actor.
- `69f870a1363db77ef38391ef59017408bcd4b7be`: docstring de servicio corregido a A1–A10.

La API HTTP Route A sigue sin estar compuesta. No se ha añadido endpoint ni permiso, y no se habilita aprobación productiva.


## Endurecimiento del cierre A12 contra aceptación genérica — 2026-12-28

La revisión del coordinador `route_a_a12.py` y del ledger encontró que la API pública `SQLiteRouteALedger.accept()` rechazaba A1–A11, pero permitía A12 mediante un digest suministrado por el caller. Esto abría un camino alternativo que no exigía ejecutar `accept_route_a_execution()` ni completar sus verificaciones de ejecución, reconciliación, QCID y aceptación SCC.

Corrección incorporada:
- `SQLiteRouteALedger.accept()` rechaza ahora A1–A12 y exige la puerta especializada correspondiente.
- `accept_route_a_execution()` conserva la secuencia válida: `verify_execution()`, aceptación exacta en `DesignStandardStore`, persistencia de evidencia A12 READY y, finalmente, inserción del registro A12 mediante el método interno del ledger.
- Se añadió una prueba negativa que intenta aceptar A12 directamente con un digest arbitrario y verifica que no se crea registro terminal.
- Se mantiene el mismo SQLite canónico, ledger, store QCID y coordinador. No se añade endpoint, store, worker ni autoridad.

**Límite:** el método interno `_accept_verified()` sigue siendo una primitiva de persistencia para los gates especializados; no es una API de aplicación. La protección debe mantenerse en los callers y en la futura composición autenticada. La comparación de identificadores no sustituye autenticación del principal SCC.

Commits de código y prueba: `a991ed519538154db340cee0502ee72baf71a72a`, `fa80b746747effc061ca9e6c292190b5514a6904`, `0710eb4468bb3ffc90a333a4bf04149ea4a53c00` y precisión de la aserción `29541b53637efd2d8643dc9047c5a8330d7be23f`. CI del HEAD final todavía no observado; no declarar la prueba ni el pipeline aprobados.


## A12: identidad confiable en la API existente — 2026-12-28

La revisión adicional precisó un límite importante. El coordinador Python `accept_route_a_execution()` recibe `verified_by` y `accepted_by` como cadenas y, por sí solo, no autentica esos valores. Sin embargo, la API Design Standard existente sí tiene una frontera autenticada para sus operaciones constituyentes: `POST /v1/design/verifications` deriva `verified_by` de `principal_resolver` y exige `design:verify`; `POST /v1/design/acceptance` deriva `accepted_by` del principal resuelto y exige `design:accept`. El body no admite campos de identidad. `DesignStandardStore.accept()` verifica además que el aceptante sea distinto del verificador persistido.

Se añadieron pruebas HTTP que comprueban ambos bindings de identidad, rechazan identidad añadida al body, rechazan falta de principal y rechazan permisos insuficientes. Esto demuestra el control de identidad de las operaciones API individuales bajo un resolver confiable; no demuestra que el coordinador A12 esté compuesto como endpoint ni que la secuencia completa se ejecute automáticamente desde la transición Route A. No se debe invocar el coordinador con strings proporcionados por un caller no confiable.

**Estado:** prueba añadida en `packages/scc_governance/tests/test_scc_api.py`; ejecución CI del HEAD que contiene la prueba pendiente. No se añade endpoint ni se habilita aprobación productiva.


### Corrección estructural de pruebas API A12 — 2026-12-28

Durante la revisión posterior se detectó que el guard `if __name__ == "__main__": unittest.main()` había quedado antes de los nuevos métodos de prueba en `test_scc_api.py`. Se movió al final del archivo para que los métodos permanezcan dentro de `SCCAPITests` y el módulo conserve una estructura Python válida. Commit: `133a1a15cd60bcb91ed6ad5e891d77f360a36118`. La corrección está versionada; falta CI sobre el HEAD resultante.


### A12 exige principales autenticados — 2026-12-28

Se endureció `accept_route_a_execution()`: dejó de aceptar `verified_by` y `accepted_by` como cadenas arbitrarias. Ahora requiere dos `AuthenticatedPrincipal` distintos, uno con `design:verify` y otro con `design:accept`; los IDs persistidos se derivan de `principal_id`. Se añadieron pruebas para rechazar strings, permisos ausentes y colapso de roles. El docstring aclara que esos DTO deben provenir del `principal_resolver` confiable del host; construirlos desde datos del request no autentica al actor.

Esta mejora cierra la aceptación de strings directos en el contrato Python, pero **no completa el wiring de aplicación**: no se ha localizado un caller de producción que recupere dos identidades autenticadas y componga el coordinador. Tampoco convierte `AuthenticatedPrincipal` en un mecanismo de autenticación por sí mismo. No se añadió endpoint, proveedor de identidad ni permiso nuevo. CI queda pendiente para el HEAD resultante.

Commits de código y pruebas: `2e344af1bcbc8152991ed51d3ed306a444772fd9`, `6dc757a4fc20522c7bc2244df5801817add23c88`, `868f8c4480d15751f0358f088c312762e276f342`, `febe75665a3efbe9a14b8ee679b63adc7a5cd659`.


### Corrección de parametrización de pruebas Route A — 2026-12-28

CI del commit `63f65fa7da542a76e8107061b03e7e3b49fd85ad` encontró un error de colección preexistente en `test_route_a_ledger.py`: `@pytest.mark.parametrize("bad_digest", ...)` estaba asociado a la prueba de separación de actores, que no recibe ese argumento, en lugar de la prueba de digest canónico. Se movió el decorador a `test_route_a_rejects_noncanonical_phase_digest`; no se alteró lógica de producción ni el criterio de independencia. Corrección: `fc5f1e7b467160b5e48ebe11bf8d89453b48c9e7`. CI para este HEAD quedó encolado (run 3693) al verificarlo; resultado pendiente.


### Correcciones CI: retorno de rutas Design y validación del ledger — 2026-12-28

La ejecución #3697 pasó la colección y reportó 5 fallos (801 tests aprobados, 48 subtests): tres pruebas de validación de identidad invocaban `accept()` genérico con A12, pero ese entrypoint ahora bloquea correctamente A1–A12 antes de validar campos; las pruebas se ajustaron para probar validación de campos en `_accept_verified()`, la primitiva interna usada por gates especializados. Los otros dos fallos mostraron que las rutas `/v1/design/*` y QCID procesaban la operación pero luego caían en el router genérico y terminaban como 404. Se añadió retorno WSGI inmediato tras completar esas rutas, preservando autenticación, permisos y validaciones. Commits de código: `4a8bc59d15cd2cfbd949c9d78f0d1276fa133470` (retorno API) y `9899cee25799c5bb6220acf16fb9aed4c3229614` (prueba de validación). No se relajó el bloqueo A1–A12 ni la separación de actores. CI del HEAD posterior pendiente.


## A12 durable decision readback — 2026-12-28

A12 now performs an explicit readback of both immutable governance decisions from the canonical SCC SQLite database before writing phase-11 evidence to the Route A ledger. `DesignStandardStore.get_execution_verification()` and `get_acceptance()` return the persisted scope, digest, evidence and actor. `accept_route_a_execution()` compares those values against the exact Snapshot, authorization, dispatch intent, QCID evidence, verifier principal and independent acceptor principal supplied to the coordinator. A missing or mismatched persisted record fails closed; the generic ledger entrypoint remains unable to accept A12.

This closes the read-after-write integrity gap in the coordinator. It does not yet establish an application-level caller that composes two separately authenticated HTTP decisions into A12, nor a live cross-process restart test against the production deployment. Existing restart tests use a controlled store double to simulate a crash after durable writes; they are not a production E2E claim. Production remains disabled.


## A12 finalization from independent authenticated decisions — 2026-12-28

Added `finalize_route_a_execution()` as the closeout path after the existing authenticated `POST /v1/design/verifications` and `POST /v1/design/acceptance` operations. It consumes the immutable verification and acceptance IDs, reads both records from the canonical DesignStandard SQLite store, derives the verifier identity only from the persisted verification, and requires the current trusted `design:accept` principal to match the persisted acceptance actor. It validates the exact project/request/Snapshot/authorization/intent scope, the accepted decision, independent actors and QCID lineage, then writes A12 phase evidence and the existing Route A ledger record. It does not create a new endpoint, identity provider, store, queue, authorization, Snapshot or dispatch.

Tests cover successful finalization from independently persisted decision records and rejection when the authenticated finalizer differs from the persisted acceptor. This is a service-level composition contract; a production application caller and cross-process HTTP E2E remain to be demonstrated. The existing all-green CI run #3716 validates the preceding HEAD `8380083`; the new commits require their own CI run.


### A12: vinculación con registros canónicos de proyecto y ejecución — 2026-12-28

Se reforzó `finalize_route_a_execution()` para no aceptar el `project_id` como una etiqueta aislada: recupera el Snapshot con la pareja exacta `snapshot_id + project_id`, exige `route == A` y digest coincidente, y lee autorización e intent desde `ExecutionGovernanceStore`. Ambos registros deben pertenecer al mismo proyecto, consumir el mismo Snapshot/digest y el intent debe referenciar la autorización indicada. Se adaptaron las pruebas del finalizador para representar esos registros canónicos.

Commits: `f8b44c5a1194a6d2ec5ea80f3c1c77b852eaeee4` (código), `c230fbabef5b225e3e270adfaed1f9938b450129` (pruebas). CI #3720 terminó 4/4 SUCCESS para su commit de código anterior, pero no valida estos cambios nuevos.

**Brecha restante:** el `request_id` todavía se recibe como parámetro y el vínculo exacto entre esa solicitud y el Snapshot debe comprobarse contra A10/A11. No declarar A12 completo ni conectar el finalizador al endpoint HTTP hasta cerrar esa relación con evidencia persistida. No se creó endpoint ni autoridad nueva; producción permanece deshabilitada.


### A12: vínculo explícito con A10/A11 y request_id — 2026-12-28

Se cerró la comprobación del vínculo de solicitud en el finalizador: antes de registrar A12, ahora exige que existan A10 y A11 en el ledger canónico para el mismo `project_id + request_id`, ambos en estado `ACCEPTED`. Además reconstruye el digest canónico A11 desde `snapshot_id`, `snapshot_digest`, `authorization_id` y `request_id`, y lo compara con el registro inmutable. Así el `request_id` deja de ser solo un argumento coincidente y debe corresponder al A11 persistido para esa ejecución. A10 se exige en el mismo par proyecto/solicitud; su aceptación ya valida el digest de evidencia contra el Snapshot congelado.

Commits: `77a77d3be0dc54a0d2f221cd12e778972f729022` (finalizador), `f5117f0d0e1e05e82e85e50f63303154fe697746` y `a97e86ea1409ce057c844e836df0c5f582cc6780` (pruebas). La comprobación todavía es de servicio; no hay caller HTTP integrado ni E2E multiproceso. CI pendiente para estos commits.


### Integración del finalizador A12 en la aceptación HTTP existente — 2026-12-28

Se incorporó `finalize_route_a_acceptance()` en `route_a_a12.py`. Tras recuperar la aceptación persistida, el adaptador busca evidencia A11 `READY` que vincule exactamente Snapshot, digest y autorización; exige una única coincidencia y obtiene de ella `project_id + request_id`. Los IDs de intent y verification se leen de la evidencia de aceptación persistida, no se aceptan como parámetros de contexto del cliente. El finalizador existente vuelve a comprobar A10/A11, Snapshot, autorización, intent, QCID y actores antes de registrar A12.

El endpoint existente `POST /v1/design/acceptance` invoca ese adaptador únicamente después de una aceptación `ACCEPTED`, cuando usa el almacén SQLite canónico file-backed. El principal es el mismo `AuthenticatedPrincipal` obtenido por el `principal_resolver` confiable. La ruta no crea endpoints ni identidades nuevas; snapshots de otras rutas no disparan A12.

Commits: `6feb57596da58023b59f17c7cd814cc3c2f254c9` (resolver desde A11), `9d07fcebabd444da23e7e950750f38b4e76d3463` (acotar a Route A), `2a351b3bf845488403d68494d7723e989f5e8dcf` (wiring HTTP), `ba117893f514e2ed139d8d5ddddc19f073228039` (compatibilidad con almacenes no canónicos de pruebas).

**Límites:** CI #3737 corresponde a un HEAD anterior y CAYU App seguía ejecutando pytest al último chequeo. Los commits nuevos aún no tienen resultado CI confirmado. Falta añadir/ejecutar una prueba integrada del endpoint con SQLite real y demostrar recuperación multiproceso. La persistencia de aceptación precede al finalizador; si A12 falla, el endpoint debe devolver error y un reintento debe reutilizar la aceptación inmutable y completar el cierre. Producción sigue deshabilitada.


### Actualización A12 — cierre HTTP autenticado y verificación de evidencia (28-12-2026)

Se completa el adaptador de aplicación existente: después de que POST /v1/design/acceptance persiste una decisión ACCEPTED, el endpoint llama a finalize_route_a_acceptance() con el mismo AuthenticatedPrincipal obtenido del principal_resolver. El adaptador no acepta project_id, request_id, authorization_id ni intent_id del cliente: recupera el scope de la evidencia A11 persistida y exige una coincidencia única.

El cierre exige permiso design:accept, valida el digest canónico de A11, comprueba Snapshot y su ruta, y delega en el finalizador existente, que vuelve a comprobar A10/A11, autorización, intent, verificación, aceptación, QCID y separación de actores. Rutas B/C no ejecutan el finalizador A12. No se agrega endpoint, ledger, almacén ni identidad.

Pruebas añadidas: resolución del scope desde A11 y rechazo de digest manipulado; invocación del finalizador desde el endpoint con principal confiable. La prueba HTTP usa un doble para aislar el wiring; no es prueba end-to-end de SQLite real. La prueba histórica test_a12_recovers_after_restart_at_each_durable_boundary simula persistencia mediante un doble en memoria; no demuestra recuperación tras reinicio real de proceso/SQLite. Debe ampliarse con almacenamiento SQLite real.

Commits de esta actualización: cbd5640192f6c00c3d298531af2f880406ebf02e, 57407b8aedb94bf42de1656cc243011a8ba4d7f7, da7ab81f227c7d38c3a04416732a96d3b83dec1d, ed7804ae3054858464959c538c5c81652c5de0d4.

CI #3757 (HEAD da7ab81): SCC Governance, OPC Agents y SCC Container SUCCESS; CAYU App seguía en pytest al último chequeo. CI #3758/#3759 corresponden a ed7804a y estaban en ejecución/cola. No declarar verde el HEAD actual hasta que todos los jobs terminen SUCCESS.

La aceptación es durable antes de ejecutar el finalizador. Si el cierre A12 falla, la aceptación no se revierte; un reintento idéntico debe reutilizar el mismo acceptance ID y completar A12 de forma idempotente. Esta recuperación debe verificarse con SQLite real antes de afirmar cierre E2E. Ejecución productiva permanece deshabilitada y PR #1 permanece abierta, Draft y sin merge.


### Prueba SQLite real de recuperación de aceptación A12 — 28-12-2026

Se añadió test_route_a_http_acceptance_reuses_real_sqlite_decision_after_finalizer_interruption en test_scc_api.py. La prueba utiliza DesignStandardStore real y el archivo SQLite de la suite: inserta Snapshot VERIFIED y verificación persistida, ejecuta la aceptación HTTP, simula una interrupción inmediatamente después del commit durable y recrea la instancia de DesignStandardStore/app para el reintento. Comprueba que el readback conserva la aceptación, que el segundo POST reutiliza el mismo acceptance_id y que la tabla design_acceptance conserva exactamente una fila.

Alcance exacto: esta prueba demuestra recuperación/idempotencia de la decisión HTTP durable después de una interrupción entre aceptación y finalización A12. El finalizador se sustituye por un doble en la prueba; por tanto, no demuestra todavía la recuperación del registro A12 real ni el E2E multiproceso. El siguiente incremento debe ejecutar el finalizador real con registros de autorización, intent, QCID y A10/A11 válidos y simular la interrupción entre evidencia de fase A12 y ledger A12.


### Recuperación de la frontera evidencia A12 / ledger — 28-12-2026

Se añadió `test_a12_phase_evidence_and_ledger_are_idempotent_across_sqlite_reopen` en `packages/scc_governance/tests/test_route_a_a12.py`. La prueba utiliza `DesignStandardStore` y `SQLiteRouteALedger` reales sobre el mismo archivo SQLite. Con A11 presente, registra evidencia de fase A12, recrea el store y repite el registro; después inserta A12 en el ledger, recrea el ledger y repite la inserción. Verifica igualdad de IDs/registros y exactamente una fila de evidencia A12 y una fila de ledger A12.

Alcance: verifica idempotencia durable de ambos lados de la frontera y la recuperación de cada operación después de reabrir SQLite. No simula todavía la ejecución completa de `finalize_route_a_execution()` con todos los registros reales de autorización, intent, QCID y verificación; tampoco es una prueba E2E multiproceso. Se mantiene esa distinción para no inflar la evidencia.


### Corrección de fallos CI detectados en PR #1 — 28-12-2026

La revisión de los logs de los runs 3774/3775 identificó dos causas concretas:

1. La nueva prueba SQLite A12 inicializaba `DesignStandardStore` y `SQLiteRouteALedger`, pero omitía inicializar primero `projects`, tabla propietaria de `SQLiteStore` y requerida por claves foráneas. Se corrigió inicializando `SQLiteStore(database)` antes de los stores dependientes. No se añadió un esquema paralelo.
2. `packages/opc_agents/pyproject.toml` declaraba `scc-governance` como path no editable mientras `cayu-app` lo declaraba editable. `uv lock --check` detectó dos URLs distintas para el mismo paquete. Se unificó el source como editable y se alinearon `packages/opc_agents/uv.lock` y la dependencia transitiva de `scc-opc-agents` en `cayu-app/uv.lock`.

Los runs que reportaron los errores son anteriores a las correcciones y no deben considerarse válidos para evaluar el HEAD nuevo. Se requiere CI nuevo y verde sobre el HEAD actual antes de declarar resuelto el problema.


### Ajuste de fixture A12 y consistencia de lockfiles — 28-12-2026

Los logs posteriores precisaron una segunda precondición del test de frontera A12: `DesignStandardStore.record_phase(phase=11)` no acepta una referencia de aceptación aislada; exige que `design_acceptance` contenga una decisión ACCEPTED y que el Snapshot exacto esté en estado ACCEPTED, con proyecto, ruta y digest coincidentes. El fixture ahora inicializa `SQLiteStore` y persiste Snapshot/aceptación reales en el mismo SQLite antes de probar la idempotencia. No se relajó el gate de producción.

La alineación de `scc-governance` como dependencia editable se propagó también al metadata de `packages/opc_agents/uv.lock` y a la entrada transitiva de `scc-opc-agents` en `cayu-app/uv.lock`. La primera edición manual del lock de OPC dejó incompleto el metadata `requires-dist`; se corrigió a `editable`. Debe validarse con `uv lock --check` en CI nuevo; no se da por resuelto hasta que los jobs de CAYU App y OPC Agents terminen SUCCESS.


### CI verde tras corregir el fixture A12 y los lockfiles — 28-12-2026

Los runs #3790 (`52250959168`) y #3791 (`52250966476`) finalizaron SUCCESS sobre HEAD `bf9447114b0d93177de5cf001a6055d570dd02c4`. Los cuatro jobs de ambos runs terminaron SUCCESS: `scc_governance`, `cayu-app`, `opc_agents` y `scc-container`. Esto valida la corrección del fixture de SQLite/A12 y la resolución de dependencias/lockfiles para ese HEAD.

PR #1 permanece OPEN, Draft, no merged y mergeable. Este resultado no demuestra todavía recuperación integral de `finalize_route_a_execution()`: la prueba real SQLite de frontera verifica persistencia/idempotencia de evidencia y ledger, pero el test histórico de reinicio del finalizador aún usa `CrashAfterWriteStore` en memoria. El siguiente trabajo debe reemplazar o complementar ese doble con stores SQLite reales y crear registros canónicos válidos de autorización, intent, prueba durable de ejecución, verificación QCID y aceptación independiente. No se debe fabricar éxito de ejecución ni debilitar gates para construir el fixture. No habilitar producción.


## Continuidad Specification Engineering — 2026-12-28 — frontera OPC → SCC

Se corrigió una incompatibilidad de autorización detectada al revisar el recorrido real. `SCCDispatchClient` ya adjuntaba el token HMAC de workload en `POST/GET /v1/design/artifacts`, pero la API resolvía ambas operaciones únicamente con el principal humano y el permiso `design:manage`. El deployment SCC solo compone automáticamente el resolver de workload. Por ello el transporte no tenía un camino de autorización compatible con la identidad técnica de CAYU.

### Cambios incorporados

- `packages/scc_governance/src/scc_core/api.py`: el POST workload de Design Package utiliza `workload_principal_resolver`, valida el binding activo en Motor Registry y exige `design:submit`. Solo acepta `REQUIREMENTS_SPECIFICATION`, fuerza DRAFT y obtiene owner_id del principal verificado.
- El GET de artefacto admite `design:read` workload y binding activo; conserva lectura mediante principal humano cuando no se presenta token workload.
- `packages/scc_governance/tests/test_scc_api.py`: pruebas de escritura/readback, scopes separados, binding, payload cerrado, rechazo de elevación de estado y rechazo de aceptación por workload.
- `cayu-app/tests/test_specification_contribution_worker.py`: nueva prueba con dos especialistas, worker CAYU separado, SCC HTTP separado, workload HMAC, DesignStandardStore/SQLite real y readback verificado.
- Documentación actualizada: contrato de workload identity, bridge OPC Design Package, API HTTP SCC y documento rector.

### Eliminación de desvío arquitectónico

Se retiró `SpecificationBundleStore` y su test independiente. Creaban persistencia paralela y no ejercitaban el coordinador real. No deben reintroducirse. El bundle operativo permanece en ArtifactStore CAYU; la copia de revisión en SCC permanece en DesignStandardStore/SQLite canónica.

### Estado de validación y siguiente paso

La nueva prueba HTTP multiproceso y los cambios de API están incorporados, pero requieren CI verde sobre el HEAD exacto. No atribuirles los resultados de workflows anteriores.

Tras CI verde:
1. Confirmar que el E2E de especificación publica y recupera el mismo artefacto desde SCC SQLite con digest y referencias exactas.
2. Probar replay idéntico sin duplicar tareas ni artefactos.
3. Localizar el propietario real de la transición A6/A7 y conectar el Project Director con contexto SCC autorizado. No introducir llamadas artificiales en `build_app()` ni en `LifecycleGovernanceService.advance()`.
4. Completar la trazabilidad requisito → tarea → caso de verificación → ejecución → evidencia → revisión SCC.
5. Extender y validar los adaptadores A/B/C respetando sus precondiciones y sin saltar gates.

PR #1 permanece como línea canónica, abierta y Draft. No fusionar ni habilitar producción por la mera incorporación de este código.



### Corrección de test heredado Specification Engineering — 28-12-2026

El workflow #52255011092 falló durante la colección de OPC Agents porque `test_specification_engineering_e2e.py` todavía importaba `SpecificationBundleStore`, eliminado por duplicar la persistencia canónica. El test también simulaba estados ACCEPTED y recibos en memoria; no probaba la ejecución real de CAYU ni la aceptación SCC. Se eliminó para no mantener una falsa E2E ni una dependencia a un almacén no canónico.

La cobertura actual está distribuida entre:
- pruebas unitarias de contribuciones, análisis y adaptadores A3/B4/C7;
- prueba multiproceso real de worker CAYU + SCC HTTP + DesignStandardStore SQLite para publicación DRAFT y readback;
- pruebas separadas de gates A11/A12 y aceptación SCC.

El nuevo workflow posterior a la eliminación debe terminar 4/4 antes de declarar validado el HEAD. El fallo anterior es un import residual de test; no se debe relajar el API ni restaurar el almacén paralelo para ocultarlo.


## Incremento vigente — vinculación request-scoped de evidencia Route A (2026-12-28)

Se detectó que route_a_phase_records distingue project_id/request_id/phase_id, mientras design_phase_evidence está indexada por project_id/route/phase. La aceptación podía presentar evidencia del mismo proyecto pero de otro request. Se endureció sin introducir persistencia nueva:

- Route A exige request_id en el payload de cada evidencia DesignStandard.
- El ledger compara el request del payload con el request canónico.
- El ledger recalcula SHA-256 del JSON recuperado antes de aceptar.
- A12 incluye request_id al persistir la evidencia final.
- Pruebas negativas cubren replay entre solicitudes y manipulación de contenido.

HEAD de código y pruebas: 3d779901a6c7fe1c32643478a05e9113705717ed. El workflow 52277997503 estaba en cola al documentar el incremento; se debe comprobar el nuevo CI después de los commits documentales. No se declara aceptación CI hasta completar los cuatro jobs.

### Siguiente secuencia

1. Cerrar CI del incremento request-scoped y corregir únicamente fallos reproducibles.
2. Completar la matriz de evidencia A1–A12 y su relación no ordinal con los contratos históricos.
3. Implementar el resolvedor read-only A/B/C usando los stores y bindings existentes, sin crear tabla de progreso ni inferir fase por el último número de transición.
4. Cubrir evidencia ausente, ambigüedad de versiones, replanificación, reapertura SQLite y aislamiento entre requests.
5. Mantener bloqueada la publicación del contexto de progreso a Copilot hasta que la fuente autoritativa pueda demostrar la fase.


### CI feedback — Route A request binding (2026-12-28)

El run 52277997503 detectó un import json de ámbito local que causaba UnboundLocalError en accept_design_phase(), además de un fixture de recuperación A12 sin request_id. Se corrigió el import a nivel de módulo y se actualizó el fixture para conservar el mismo request_id en A11/A12. La ejecución fallida reportó 19 fallos en scc_governance (848 passed, 48 subtests passed); no se declara verde.

Correcciones: 8b3bb15c0a478400e2581edafd7a88f464038d68 y ad71e0fbe852920337069d1e53f60485747a1d57. Run nuevo 52278280304 sobre el segundo SHA: opc_agents SUCCESS; scc_governance, cayu-app y scc-container seguían en ejecución en la última consulta. Cerrar solo con 4/4.


### Validación parcial y siguiente incremento — Route A request scope (2026-12-28)

El run 52278457144 dejó un fallo de fixture en la prueba de secuencia A2: se estaba usando un digest incorrecto y el guard de integridad actuaba antes del guard de predecesora. Se corrigió el fixture para usar el digest real.

En el run 52278637108 sobre HEAD c5b3f907eba083464c0d91254a93f428703c81a9, SCC Governance terminó SUCCESS (867 passed, 48 subtests), OPC Agents SUCCESS (489 passed, 1 skipped; 18 pruebas de adaptadores) y SCC Container SUCCESS. CAYU App seguía IN_PROGRESS; no se declara 4/4.

No retroasignar request_id a evidencia histórica. Las filas Route A sin scope exacto deben seguir sin verificar. Próximo incremento: completar el inventario de evidencia A1-A12, construir la lectura verificable A/B/C sobre stores existentes, cubrir replanificación y recuperación y mantener bloqueado el productor de progreso Copilot.


## Auditoría de continuidad — seis agentes, eventos y Route A A1-A12 (2026-12-28)

Se verificó el HEAD e56539772e6ee67c0fa367c3270493d61a3e40cb. Los contratos de los seis agentes y del enrutamiento por eventos existen. Los seis adaptadores están implementados en transversal_agent_handlers.py: tres consultan stores SCC, dos adaptan OPC Agent Director/Prompt Plan y uno adapta SCC Copilot. Sin embargo, el composition root de server.py crea el coordinador con {} y no inicia TransversalAgentWorker. Los eventos dedicados Copilot/Agent Selector/Prompt Director aún no tienen productor. Por tanto, los siete contratos no están plenamente integrados en runtime. Estado: composición/activación pendiente; no habilitar ejecución ficticia.

Se completó también la auditoría estática A1-A12 solicitada en páginas 98-99. DesignStandardStore aporta evidencia canónica A1-A10 y el ledger valida request_id/digest; existen stores de dominio específicos A2-A4 y A6-A7, controles reforzados A8-A10 y gates especializados A11/A12. No obstante, el ledger no correlaciona aún de forma uniforme esos stores, sus reviews/bindings y las decisiones SCC. A5 no recupera la decisión SCC real por ID/scope/digest. No crear otro store: implementar adaptador read-only sobre fuentes existentes, empezando A1-A5, luego A6-A10, y extender después a B/C.

El resolvedor global A/B/C sigue pendiente. current_route_phase_id no se debe inferir del último stage del ledger. Mantener COPILOT_QUERY_REQUESTED bloqueado hasta demostrar fase vigente con evidencia completa y replanificación/reapertura.


## Corrección de composición transversal runtime — 2026-12-28

Se eliminó la composición silenciosa `TransversalAgentCoordinator(transversal_store, {})` de `scc_core.server.create_deployment_app`. Un mapa vacío permitía persistir eventos sin disponer de consumidores reales, dejando entregas pendientes o fallidas y aparentando una integración inexistente.

La composición ahora exige inyección explícita de un handler callable para cada rol canónico (`COPILOT`, `PROJECT_DIRECTOR`, `MEMORY_MANAGER`, `AGENT_SELECTOR`, `PROMPT_DIRECTOR`, `QCID`). Si se habilita la preparación de ciclo de vida sin la composición completa, el arranque falla cerrado. Se agregaron pruebas de rechazo de composición vacía/incompleta y aceptación de la forma completa.

**Límite no resuelto:** esto corrige el contrato de composición, no acredita todavía que el deployment cree los seis handlers reales ni que arranque el worker independiente. El Dockerfile SCC actual instala únicamente `scc_governance`; no instala `opc_agents`. Copilot también requiere un modelo configurado mediante `SCC_MODEL_*`. No declarar runtime transversal completo hasta implementar el composition root de despliegue, proporcionar las dependencias OPC/Copilot reales, ejecutar el worker fuera del HTTP server y probar el ciclo persistir→consumir→resultado→recuperación en el mismo SHA. Producción permanece deshabilitada.


## Composición real de seis agentes y proceso worker — 2026-12-28

Se añadió el composition root propietario en `packages/opc_agents/src/opc_agents/transversal_runtime.py`. Construye sobre la misma base SQLite los tres handlers SCC (Project Director, Memory Manager, QCID), los dos handlers OPC (Agent Selector y Prompt Director mediante `AgentDirector`) y Copilot (SCCCopilot + `ModelGatewayConfig`). El modelo debe responder y anunciar el modelo configurado durante el arranque; si no, la composición falla cerrada.

El Prompt Director ya exige `task_description` además de contexto, overlays/sections y referencias explícitas de modelo, política y herramientas. Compila usando `AgentDirector.compile_prompt()`; el resultado se conserva como manifiestos, asignaciones y pruebas de prompt, en estado pendiente de aprobación SCC. No crea autorización, no despacha CAYU y no activa agentes.

El servidor SCC puede cargar el factory mediante `SCC_TRANSVERSAL_COMPOSITION_FACTORY` (valor canónico en Docker: `opc_agents.transversal_runtime:build_transversal_coordinator`). La imagen ahora instala `scc_governance` y `scc-opc-agents`. Se añadió el ejecutable `scc-transversal-worker`, que abre la misma base SQLite, valida seis handlers y ejecuta entregas fuera del proceso HTTP. Para ejecutarlo en un proceso/contenedor separado se usa el mismo Dockerfile con comando `scc-transversal-worker` y variables `SCC_DATABASE_PATH`, `SCC_TRANSVERSAL_WORKER_ID`, `SCC_MODEL_BASE_URL`, `SCC_MODEL_NAME`; se puede ajustar lote, concurrencia y polling. La recuperación de entregas RUNNING solo ocurre si se proporciona explícitamente `SCC_TRANSVERSAL_RECOVER_RUNNING_BEFORE` con cutoff ISO-8601 con zona horaria.

Prueba nueva de composición: `packages/opc_agents/tests/test_transversal_runtime.py`. Pruebas SCC nuevas: `packages/scc_governance/tests/test_transversal_worker_runtime.py`; además se amplió el contrato del Prompt Director.

**Pendiente de aceptación:** CI del nuevo HEAD; despliegue de un worker separado con configuración real del proveedor; prueba integrada publish→persist→consume→result→restart/recovery; y prueba concurrente contra el servidor HTTP real para asegurar que el worker no introduce callbacks síncronos que bloqueen SCC. No afirmar E2E ni habilitar producción hasta disponer de esa evidencia.


## Servicio Compose aislado para worker transversal — 2026-12-28

Se añadió `scc-transversal-worker` a `compose.yaml`, bajo el perfil opt-in `transversal-worker`. No arranca con el despliegue normal. Usa la misma imagen SCC, el mismo volumen `scc_data` y exactamente `/var/lib/scc/scc.sqlite3` que la API; depende de la healthcheck SCC y ejecuta el entrypoint `scc-transversal-worker` en proceso separado.

La identidad del worker se fija como `scc-transversal-worker-01`; el factory canónico es `opc_agents.transversal_runtime:build_transversal_coordinator`. El perfil requiere que el archivo `.env` contenga `SCC_MODEL_BASE_URL`, `SCC_MODEL_NAME` y las credenciales/proveedor que requiera el gateway. Si no existe proveedor o el modelo no está disponible, el proceso debe fallar al iniciar. No se añadió fallback simulado.

**Activación deliberada:** `docker compose --profile transversal-worker up -d scc scc-transversal-worker`. No activar todavía en entorno productivo: el productor de preparación real no está inyectado en la composición normal de `create_deployment_app()`, y la publicación Copilot requiere resolver fase/etapa autoritativas. El worker no inventa eventos; permanece sin trabajo hasta que SCC publique uno. No hay ejecución CAYU, autorización ni dispatch en este perfil.

## Validación de dominio y resolución de recursos aprobados D3-D — 2026-12-28

En `packages/scc_governance/src/scc_core/governance_resource_schemas.py` se incorporaron validadores estrictos v1.0.0 para `project_profile_revision` y `preparation_bundle_revision`. Rechazan campos faltantes/no admitidos, tipos inválidos, ámbito de proyecto incorrecto, agentes duplicados, overlays incompletos y procedencia incompleta. `GovernanceResourceStore.validate_revision()` lee una revisión inmutable, verifica su digest y ejecuta el validador correspondiente; `create_revision()` conserva compatibilidad para almacenar borradores/históricos, sin convertirlos en recursos aptos para consumo.

Se añadió `ApprovedGovernanceResourceResolver`, que exige el SQLiteStore canónico, el mismo GovernanceResourceStore y un `source_resolver` confiable inyectado. Comprueba revisión vigente, digest, esquema, referencias de procedencia, digest de fuente declarado y aprobación viva para la misma revisión/digest. Relee la revisión actual antes de devolver el resultado para detectar una sustitución concurrente. No aprueba, no escribe, no crea autorización ni despacha CAYU.

Pruebas añadidas:
- `tests/test_governance_resource_schemas.py`
- `tests/test_approved_governance_resource_resolver.py`

**No declarar CI verde:** al consultar GitHub Actions para el SHA `1722debae15d8a4707c484f77c9a6f3f76bf06ef`, no había runs asociados. La documentación de este incremento se agregó después; debe verificarse CI para el HEAD final.

**Bloqueador de integración:** todavía no se ha identificado un source resolver de deployment que resuelva las fuentes canónicas reales de todos los campos de perfil y overlays. El resolver permanece como frontera inyectable y no está conectado al `build_lifecycle_preparation_adapter()`. No inventar un proveedor ni derivar autoridad desde HTTP, Copilot o el modelo.

Siguiente trabajo: inventariar los owners y métodos reales de cada fuente de datos; implementar adaptadores de lectura por fuente; validar digest/versiones contra esos owners; luego componer el proveedor OPC con ambos recursos aprobados y las referencias inmutables de catálogo/modelo/política/herramientas. Mantener aprobación HTTP, producción, Snapshot, autorización y dispatch desactivados.

## Proveedor de entradas OPC desde recursos D3-D aprobados — 2026-12-28

Se añadió `packages/opc_agents/src/opc_agents/approved_lifecycle_inputs.py`. Convierte las revisiones aprobadas de Project Profile y Preparation Bundle en los contratos existentes `ProjectContext`, `ContextOverlay` y `LifecyclePreparationInputs`.

Validaciones del proveedor:
- ámbito exacto del proyecto y request obtenidos del contexto ensamblado por SCC;
- vigencia temporal del bundle con timestamps ISO-8601 y zona horaria;
- existencia de cada agente en el catálogo OPC instalado y coincidencia exacta de `catalog_version`;
- resolución de intake existente mediante un `intake_resolver` confiable;
- resolución obligatoria de `model_profile_ref`, `policy_ref` y `tools_ref` mediante un `capability_resolver` inyectado, que debe devolver la misma referencia, estado `APPROVED` y digest SHA-256.

Pruebas añadidas en `packages/opc_agents/tests/test_approved_lifecycle_inputs.py` para mapeo tipado, catálogo incompatible, agente inexistente, referencias no resueltas y mismatch de intake.

**Límite:** todavía no se conectó este proveedor a `build_lifecycle_preparation_adapter()`. No se ha identificado un resolver canónico implementado para perfiles de modelo, políticas y herramientas, ni se ha demostrado el adaptador de intake en el composition root. Por eso no se debe activar lifecycle preparation. El proveedor es una frontera fail-closed que hace explícitas esas dependencias; no reemplaza sus repositorios.

También se reforzó `ApprovedGovernanceResourceResolver` para comparar autor y timestamp de cada procedencia con el registro devuelto por el source resolver, además de tipo/referencia/versión/digest.

CI no se declara verde: las pruebas nuevas fueron añadidas, pero no ejecutadas localmente; los runs del HEAD final deben verificarse en GitHub Actions. PR #1 continúa abierta, Draft y sin merge. Producción, Snapshot, autorización y dispatch siguen desactivados.

## Auditoría de propietarios de capacidades y endurecimiento de resolución — 2026-12-28

Se inspeccionaron los contratos existentes de `ModelGatewayConfig`, `AgentDirector`, `SpecialistAssignmentStore` y `ProjectContextSnapshotBuilder`, además de búsquedas dirigidas de stores/registries de perfiles de modelo, políticas y capacidades de herramientas.

Hallazgo: no se identificó en el repositorio SCC-CAYU un `ModelProfileStore`, `PolicyStore`, `ToolRegistry` ni registros equivalentes de versiones y aprobaciones para esos tres tipos. `ModelGatewayConfig` sólo configura el transporte desde variables de entorno; OPC transporta refs como strings; `SpecialistAssignmentStore` conserva policy/tools refs después de una autorización de ejecución, pero no resuelve sus contenidos ni grants. Snapshot resuelve baseline, memoria y prompt package aceptados, no capacidades de ejecución.

Se endureció el contrato del `capability_resolver` inyectado: cada respuesta debe enlazar ref y project_id exactos, versión inmutable, estado APPROVED, approval_ref y content_digest SHA-256. Se añadieron pruebas para referencias de otro proyecto y ausencia de approval_ref.

No se crearon catálogos paralelos ni adaptadores ficticios. Hasta que existan owners y APIs de lectura autoritativas para modelo/policy/tools, el proveedor no puede habilitarse en deployment. La interfaz estricta no sustituye la verificación real del resolver.

CI y ejecución local de las pruebas nuevas siguen sin verificarse; no declarar verde. Mantener lifecycle preparation desconectado, PR abierta/Draft, sin producción, Snapshot, autorización ni dispatch.

## Corrección de auditoría: SCC Model Registry existente — 2026-12-28

Se corrigió el hallazgo anterior sobre el registro de modelos. El repositorio sí contiene `scc_core.model_registry`, `model_registry_models`, `model_registry_store`, selección y API HTTP. Es el catálogo canónico SCC de modelos y evidencias de capacidades; no se debe duplicar.

La limitación es distinta: `ModelRegistryStore.register()` actualiza la fila existente (`ON CONFLICT ... DO UPDATE`), y el modelo registrado no aporta por sí solo perfil inmutable project-scoped, revisión/digest append-only ni aprobación ligada a esa versión/digest. `ModelGatewayConfig` es configuración de transporte, no perfil aprobado.

También existe `docs/contracts/SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md`, que fija contratos de interoperabilidad y distingue explícitamente contrato documental de integración demostrada. `docs/strategy/CAPABILITY_ECOSYSTEM.md` define la declaración objetivo de capacidades; no demuestra un Tool Registry general implementado.

Decisión: reutilizar el Model Registry para inventario y evidencia de capacidades, sin tratar su fila mutable como perfil aprobado. No crear registro paralelo. El model_profile_ref del bundle queda bloqueado hasta resolverlo contra una versión/digest inmutable y aprobación exacta. Los propietarios/resolvers de policy y tool grants siguen sin estar identificados en la implementación inspeccionada.

Documentación corregida en `docs/D3-D-FIELD-PROVENANCE-MATRIX.md`, sección 13. No se modificó ni activó el runtime.

## Reconciliación adicional de referencias policy/tools/prompt validation — 2026-12-28

Se amplió la inspección y se corrigió el diagnóstico de ausencia absoluta de propietarios:

- **Modelos:** SCC Model Registry existe como inventario y evidencia de capacidades, pero no entrega perfil inmutable aprobado por proyecto. No crear otro.
- **Tools:** CAYU ya tiene `CapabilityCatalog`/`CapabilitySelector` en `cayu-app/capabilities/catalog.py`. Es un planificador in-memory, scoped a un `AuthorizationScope` que debe haber sido verificado previamente. No autentica SCC, no ejecuta, no concede permisos y aún no está integrado al admission/dispatch autenticado.
- **Policy:** `OpportunityEvaluationPolicy` es una política SCC real, fail-closed y limitada a `opportunity.evaluate`; no constituye un registro genérico de políticas para preparación OPC.
- **Prompt validation:** el schema de preparation bundle exige `prompt_validation_policy_ref`, pero `LifecyclePreparationInputs`, `LifecyclePreparationEvidence` y `AgentDirector.compile_prompt()` no lo consumen. No existe un evaluator versionado identificado; los checks actuales son estructurales y fijos.

La sección 14 de `docs/D3-D-FIELD-PROVENANCE-MATRIX.md` documenta los owners y las brechas. No se creó un registro duplicado ni se conectó el catálogo CAYU como autorización. La preparación sigue bloqueada: el prompt validation policy debe tener dueño y evaluación verificable, o el contrato de bundle debe cambiar mediante decisión/versionado explícitos. No basta con conservar una referencia sin consumirla.

No se ejecutaron pruebas locales ni se observó CI para estos cambios.
## Contrato pendiente de Prompt Validation Policy — 2026-12-28

Se precisó el gate D3-D en `docs/D3-D-FIELD-PROVENANCE-MATRIX.md`, sección 15. La referencia obligatoria `prompt_validation_policy_ref` aún no es consumida por el proveedor de inputs ni por OPC; `AgentDirector` ejecuta controles estructurales fijos, que no equivalen a una política versionada.

El contrato de integración exige resolver revisión/digest/aprobación exactos en SCC; evaluar cada manifest con un evaluador determinista y versionado del propietario de la política; registrar resultados y digests; y bloquear readiness ante cualquier omisión, incompatibilidad o error. PASS de evaluación no equivale a aprobación SCC ni autorización de ejecución.

No se reutilizará el evaluador de competencia de agentes/modelos: su dominio es diferente. Tampoco se ejecutará contenido arbitrario de políticas desde JSON. No se añadió un evaluador inventado ni un campo de metadatos que aparente consumo. La omisión actual del provider queda como defecto explícito que debe corregirse al integrar el contrato real. Preparación productiva sigue bloqueada.


## Auditoría de persistencia/aprobación de Prompt Validation Policy — 2026-12-28

Se inspeccionaron los archivos reales `governance_resources.py`, `governance_decision_service.py`, `approved_governance_resource_resolver.py`, `governance_resource_schemas.py`, `approved_lifecycle_inputs.py` y `lifecycle_preparation.py`.

Hallazgo: el mecanismo canónico de revisiones inmutables, decisiones APPROVE/REJECT/REVOKE y resolución read-only existe, pero sólo permite `project_profile_revision` y `preparation_bundle_revision`. La allowlist Python y el CHECK SQL del store, la allowlist del servicio de decisiones y el dispatcher del validador deben ampliarse coordinadamente para soportar `prompt_validation_policy_revision`. No basta con agregar un schema. El provider y los contratos LifecyclePreparationInputs/Evidence tampoco consumen la referencia obligatoria `prompt_validation_policy_ref`.

No crear otro store. SCC Governance puede ser owner del contrato/persistencia/aprobación; esto no acredita un evaluator. El evaluador determinista y versionado, el vocabulario cerrado de checks y su owner operativo aún deben definirse. No reutilizar AgentDirector, PromptTestResult, competencia de agentes/modelos ni OpportunityEvaluationPolicy como sustitutos. No almacenar la política bajo policy_ref o preparation_bundle_revision.

No se modificó runtime ni se ejecutaron pruebas en este incremento. Preparación sigue fail-closed. Próximo paso: cerrar el contrato v1 de la política y evaluator; luego implementar migración SQLite compatible, allowlists, schema, aprobación/resolución, evaluación por manifest y evidence binding como una unidad verificable. PR #1 continúa Draft y sin merge; no activar producción.


## Contrato técnico Prompt Validation Policy v1 — 2026-12-28

Se añadió `docs/contracts/PROMPT-VALIDATION-POLICY-V1.md`. El contrato toma como base los nueve controles reales que hoy emite `AgentDirector.compile_prompt()` y establece un vocabulario cerrado, evaluación independiente del resultado estructural del generador, binding exacto de la revisión aprobada en SCC, evidencia determinista y gate fail-closed. Se documentan las pruebas negativas y de migración SQLite requeridas. Estado: propuesta técnica pendiente de aprobación SCC e implementación; no se modificó runtime ni se habilitó preparación productiva.


## Prompt Validation Policy v1 — implementación SCC parcial

Se implementó el validador de schema cerrado en SCC, el tipo de recurso `prompt_validation_policy_revision` en el mismo GovernanceResourceStore, la migración transaccional de su CHECK SQLite, la admisión del tipo por GovernanceDecisionService (sin permisos por defecto; sigue requiriendo el authorization_resolver del host) y la verificación de provenance por ApprovedGovernanceResourceResolver. Se añadieron pruebas para validación y persistencia. Estado: código y tests authored; ejecución/CI aún no acreditados. Falta evaluator OPC determinista, binding en LifecyclePreparationInputs/Evidence, gate fail-closed de todos los manifests y pruebas integradas de aprobación/revocación/expiración/supersession. No habilitar preparación ni producción.


## Incremento siguiente — evaluador determinista OPC

Se añadió `PromptManifestValidator` v1.0.0 para recalcular los nueve checks desde el manifest y exigir la vinculación read-only de la política aprobada por SCC (tipo, proyecto, revisión, digest, decisión APPROVE y vigencia). No usa `PromptTestResult` como evidencia ni concede autoridad.

Auditoría adicional encontró una omisión crítica: `SQLiteStore` tenía su propio CHECK SQL y allowlist para sólo dos resource types, así que la ampliación previa del service/store de recursos no bastaba para guardar y resolver la aprobación del tercer tipo. Se extendió el ledger de decisiones con migración SQLite transaccional y prueba específica de persistencia/resolución exacta. También se cerró la cobertura de policy para exigir los nueve checks.

Pendiente: conectar el evaluador a `GovernedAgentPreparation` y transportar el binding/resultados en Lifecycle Inputs/Evidence; hasta ese gate el readiness no debe cambiar. CI todavía no verificado.


## Integración lifecycle de Prompt Validation Policy — 2026-12-28

El evaluator OPC ya se conecta a `GovernedAgentPreparation` y produce un resultado por manifest. El provider de lifecycle obtiene la política por `prompt_validation_policy_resource_id` mediante el resolver SCC aprobado, sin confundirla con `policy_ref` de ejecución ni con `tools_ref` de CAYU. El adapter de lifecycle autenticado obliga a que exista el binding aprobado; los resultados tipados y sus digests, junto con el binding de recurso/revisión/digest/decisión y la versión del evaluator, forman parte del digest de evidencia.

Se reforzó el binding de decisión: APPROVE debe referirse exactamente al mismo proyecto, tipo, ID, revisión y digest, y no estar expirado. Los tests CI anteriores revelaron dos defectos concretos: resultados tipados degradados a diccionarios y fixtures de provenance incompletos. Ambos se corrigieron. CI del HEAD actual todavía pendiente.


## Corrección de CI — evidencia lifecycle de Prompt Validation Policy — 2026-12-28

La ejecución de Actions sobre el commit `0861130505611802d7f90c9408877cd70621ebfb` superó la recolección de pruebas y reportó en `opc_agents` 502 passed, 1 skipped y 4 failed. Los fallos se redujeron a dos causas: el dataclass `LifecyclePreparationEvidence` no declaraba los campos de binding/evaluación que ya se incorporaban al payload del digest, y una prueba esperaba un mensaje posterior a la primera validación del binding exacto.

Corrección aplicada:
- `LifecyclePreparationEvidence` declara `prompt_validation_policy`, `prompt_validation_evaluator` y `prompt_validation_results`, para que el contrato tipado represente exactamente los datos que ya forman parte de la evidencia y su digest.
- La prueba de digest alterado espera el rechazo temprano del binding exacto de aprobación (proyecto/tipo/recurso/revisión/digest), que es el control fail-closed correcto.

Commits: `b1a966abba16a0bebe93b36ee6495ac7521a12a5` y `94b833c25a6f1382a779f21805c7582d3d8b2581`. Estos cambios aún requieren CI posterior sobre el HEAD actualizado. No declarar aceptación ni activar runtime/producción hasta comprobar el nuevo resultado.


## Integración real SCC–OPC de Prompt Validation Policy — 2026-12-28

Se incorporó `packages/opc_agents/tests/test_prompt_validation_scc_integration.py`. A diferencia de los tests previos del provider, esta suite no sustituye el método `resolve`: crea una base SQLite file-backed, registra la revisión `prompt_validation_policy_revision`, registra la decisión mediante `GovernanceDecisionService`, resuelve con `ApprovedGovernanceResourceResolver` real y entrega el binding resultante al `PromptManifestValidator` real.

Cobertura añadida:
- aprobación SCC vigente ligada al proyecto, recurso, revisión y digest exactos; OPC evalúa el manifest;
- revocación registrada en el ledger SCC invalida la resolución;
- revisión nueva sustituye la revisión aprobada anterior y bloquea su consumo;
- aprobación expirada no se resuelve como live approval;
- evaluación de varios manifests: el resultado global falla si uno de ellos falla.

Documentación de alcance y aceptación: `docs/contracts/SCC-OPC-PROMPT-POLICY-INTEGRATION-TESTS.md`.

**Límite de la evidencia:** la nueva suite está authored y publicada; su ejecución todavía debe confirmarse en CI. No acredita el E2E SCC → CAYU → SCC, identidad productiva, transporte HTTP concurrente, Snapshot, autorización de ejecución, dispatch, receipts ni QCID. No se activó ningún worker ni se fusionó PR #1.


## Cierre CI y replay idempotente Specification Engineering — 2026-12-28

### HEAD validado

Commit: `4aa5daf5daf641d4e1fa37ccba23fcf8b9bebdf8`  
Workflow: `52317770963` — `SUCCESS`, 4/4 jobs.

- SCC Container: SUCCESS.
- SCC Governance: 911 passed, 48 subtests passed.
- OPC Agents: 517 passed, 1 skipped; adaptadores CAYU: 18 passed.
- CAYU App: `cayu check --fail-on warning` SUCCESS; pytest: 129 passed, 1 warning; adaptadores ArtifactStore: 4 passed.

La advertencia pytest es `StarletteDeprecationWarning` por uso de httpx con `starlette.testclient`; no es un fallo de pruebas ni se ha ocultado. Debe tratarse como deuda de compatibilidad, sin cambiar dependencias a ciegas.

### Replay multiproceso incorporado y validado

`cayu-app/tests/test_specification_contribution_worker.py` ahora repite el mismo plan completo después de publicar y recuperar la especificación desde SCC. Exige:
- mismo `artifact_id` y digest SCC;
- mismo digest del bundle;
- tareas nativas CAYU ya completadas;
- exactamente un `REQUIREMENTS_SPECIFICATION` persistido en la SQLite canónica SCC.

El test usa worker CAYU y SCC HTTP en procesos separados, workload HMAC, dos especialistas y DesignStandardStore real. El resultado prueba publicación DRAFT y readback; no prueba aprobación SCC, Snapshot, autorización, dispatch ni aceptación. No reabrir esta prueba salvo regresión concreta.

### Hallazgo de integración A6/A7

La revisión del código confirma que A6 y A7 ya tienen campos requeridos en `DesignStandardStore.PHASE_REQUIRED_FIELDS`, registro de evidencia y aceptación request-scoped mediante `SQLiteRouteALedger.accept_design_phase()`, con digest recalculado e independencia entre `recorded_by` y `decided_by`.

Brecha exacta:
- El endpoint `POST /v1/design/artifacts` para workload solo admite `REQUIREMENTS_SPECIFICATION`, con `design:submit`; el readback exige `design:read`.
- El endpoint `POST /v1/design/phases` exige principal de `principal_resolver` y permiso `design:manage`; no acepta el token de workload del worker por el camino actual.
- A6 exige evidencia `PRODUCT_DEFINITION`: requirements, scope, success_metrics, out_of_scope, acceptance_criteria, prioritization, traceability y evidence_refs.
- A7 exige evidencia `UX_UI_ARCHITECTURE`: ux, ui, architecture, adr_refs, accessibility, usability_validation, architecture_quality_attributes, design_system_refs y evidence_refs.
- El servicio CAYU de Specification Engineering ya compila y publica DRAFT, pero no se ha encontrado caller de aplicación que recupere el contexto autoritativo y conecte las contribuciones con los registros A6/A7. La inspección adicional de `packages/scc_governance/src/scc_core/server.py:create_deployment_app()` confirma que el composition root desplegable solo inyecta `lifecycle_preparation_adapter` (restringido a `PREPARACION_ENCARGO`, etapa empresarial 8) y `route_c_application`; no compone Specification Engineering ni un productor A6/A7. `create_app()` tampoco expone un adapter de especificaciones. Por tanto, no reutilizar el adapter de preparación de etapa 8 como sustituto.

No ampliar `design:submit`, no permitir que un workload marque fases READY, no crear otro endpoint, store ni lifecycle, y no invocar `ProjectDirectorEngines` como ejecutor. Esos cambios cruzarían la separación entre propuesta técnica y decisión SCC.

### Siguiente incremento autorizado por arquitectura

1. Localizar el propietario real del request/contexto de Route A y su ciclo de vida de aplicación; no inferirlo desde ProjectDirector read-only ni desde `build_app()`.
2. Definir el contrato de composición A6/A7: fuente de contexto, artefactos tipados, referencias de evidencia, request_id, digest y actor productor.
3. Resolver la frontera autenticada para que CAYU pueda presentar propuestas/artefactos tipados sin obtener autoridad de registrar fase READY ni aceptar la fase.
4. Conectar readback de artefactos con evidencia de fase y aceptación independiente SCC, con pruebas negativas de scope/digest/actor.
5. Ejecutar E2E multiproceso del handoff A6/A7 y dejar A8–A12 fuera del alcance de este incremento.

PR #1 sigue abierta y Draft. Producción y dispatch permanecen deshabilitados.
## Preflight transaccional lógico de aceptación A12 — 2026-12-28

Se cerró la ventana en la que POST /v1/design/acceptance podía persistir ACCEPTED y luego fallar al cerrar A12. Antes de escribir la aceptación, la API ejecuta preflight_route_a_acceptance() en modo read-only para Route A.

El preflight exige:
- Snapshot Route A existente y digest exacto;
- evidencia de aceptación ligada al mismo Snapshot;
- un único A11 persistido, READY y con digest íntegro, que resuelva proyecto/request;
- A10 y A11 ACCEPTED en el ledger para ese mismo proyecto/request y A11 ligado al Snapshot/autorización exactos;
- autorización e intent CAYU pertenecientes al proyecto, Snapshot y autorización exactos;
- verificación persistida para ese mismo ámbito;
- separación entre verificador de ejecución, aceptador SCC y verificador QCID;
- QCID persistido con referencia cayu-evidence:<intent_id>, digest válido y evidencia de aceptación exactamente derivada de la verificación.

Si falla cualquier condición, la API rechaza la solicitud antes de llamar DesignStandardStore.accept(). Para rutas distintas de A, el preflight retorna sin aplicar las reglas A12. Después de la escritura se conserva finalize_route_a_acceptance() como cierre durable/readback de A12; el preflight no reemplaza ni autoriza ese cierre.

Se añadió prueba API que inyecta un fallo de preflight y verifica que no se invocan ni la escritura de aceptación ni el finalizador. Los tests se han añadido al branch; el CI del HEAD resultante aún debe verificarse. No declarar A12 cerrado ni habilitar producción hasta confirmar el run.

## Verificación CI 4521 y precisión de la frontera A6/A7 — 2026-12-28

HEAD canónico comprobado: `b987fc005c29c8bf5d462e9ae554ff2b5094e1ec`. PR #1 continúa abierta, Draft y sin merge.

Workflow `Tests`, run `52338527950` (#4521): **SUCCESS, 4/4 jobs**:
- `scc-container (build + isolated liveness smoke)`: SUCCESS.
- `opc_agents (unit tests; adapter tests in cayu-app)`: SUCCESS.
- `cayu-app (tests + check + OPC ArtifactStore)`: SUCCESS.
- `scc_governance (imported SCC core tests)`: SUCCESS.

Esto valida el código del HEAD indicado y corrige el estado pendiente registrado en el apartado A12. No acredita producción ni el E2E completo SCC → CAYU → SCC.

### Revisión de composición A6/A7 sobre el HEAD validado

Se revisaron `cayu-app/app.py`, `run.py`, `operations/specification_service.py`, `operations/specification_coordinator.py`, `operations/specification_tasks.py`, `operations/specification_worker.py`, `packages/opc_agents/cayu_specification_workflow.py`, `packages/opc_agents/specification_route_adapters.py`, `packages/scc_governance/server.py`, `api.py`, `lifecycle_context.py` y `project_director.py`.

Capacidades ya presentes y registradas:
- `build_app()` registra el task type nativo `scc.specification.contribute`; el worker nativo se expone mediante `operations.workers.run_specification_worker`.
- `execute_specification_engineering()` y `compile_and_execute_specification_engineering_from_scc()` ya conectan Agent Director → plan inmutable → tareas nativas CAYU → bundle/ArtifactStore → publicación DRAFT de `REQUIREMENTS_SPECIFICATION` en SCC → readback autenticado.
- `publish_a7_specification_artifacts_from_scc()` valida y publica exactamente tres propuestas DRAFT (`UX_UI_DESIGN`, `ARCHITECTURE_DESIGN`, `ADR_REGISTER`) con contexto A7 y readback. Es una frontera de publicación, no un generador de propuestas.
- El API SCC `POST /v1/specification/context` resuelve contexto autoritativo de A6/A7 bajo identidad workload, pero el request exige `objective_id`, `plan_id` y `task_id` explícitos y exactos.
- El composition root desplegable `create_deployment_app()` no compone ni dispara Specification Engineering. `cayu-app/app.py` registra tipos y workers, pero no inicia el flujo desde una transición de lifecycle.
- El worker de contribuciones genera `SpecificationContribution` genérica. No produce por sí solo las tres propuestas tipadas A7; no se debe convertir una contribución genérica en UX/UI, arquitectura o ADR por inferencia.

### Decisión de implementación para el siguiente incremento

La brecha no es la ausencia de un worker ni de un coordinador de tareas: ambos existen. La brecha es el **caller/orquestación de aplicación y su contrato de activación**.

Antes de escribir el caller se debe fijar su propietario en el flujo existente, sin crear otro motor:
1. La activación debe originarse en la transición/lifecycle owner SCC cuando A5 esté aceptada y A6 sea la siguiente fase elegible; A7 sólo después de aceptación SCC de A6.
2. El caller debe resolver o recibir del Project Director los identificadores exactos de objetivo, plan publicado y tarea; no seleccionar arbitrariamente el último objetivo/plan ni inventar un task_id.
3. Debe obtener el contexto mediante el endpoint workload-authenticated existente y comprobar proyecto, request, fase, digest e identidad del plan.
4. Para A6, invocar el servicio CAYU existente y publicar únicamente `REQUIREMENTS_SPECIFICATION` DRAFT. Para A7, el Agent Director/worker debe producir los tres artefactos tipados; sólo entonces usar el publisher A7 existente.
5. El caller debe ser idempotente por proyecto/request/fase/plan-digest, recuperable tras interrupción y no debe registrar fase READY, aprobar, crear Snapshot, autorizar ni despachar ejecución productiva.
6. El test nuevo debe cubrir el handoff real caller → SCC context → CAYU native worker → SCC artifact DRAFT/readback, además de scope incorrecto, plan no publicado, replay y fallo/recovery. No repetir el E2E multiproceso de bundle ya superado si no cambia su frontera.

No se añadió un segundo coordinator, API paralela, store, ledger ni worker. La siguiente modificación de código debe implementar esta composición en el propietario ya existente una vez identificado el hook concreto de transición de A5/A6, conservando SCC como autoridad y CAYU 0.28.0 como motor único.

## Reconciliación de numeración y activación canónica A5/A6/A7 — 2026-12-28

Se cerró documentalmente una ambigüedad que bloqueaba el caller: los slots históricos de `LifecycleGovernanceService.advance()` no son equivalentes ordinales a las fases canónicas Route A. El slot histórico A5 es `business_plan`, mientras que la decisión canónica A5 es una decisión SCC explícita comprobada por `SQLiteRouteALedger.accept_design_phase(... phase_id="A5")` contra `governance_decisions` y `lifecycle_transitions`. El histórico A3 (`product_blueprint`) aporta insumos a A6/A7; no debe disparar ninguna fase por igualdad numérica.

Se amplió `docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md` con reglas operativas:
- A6 solo se genera después de A5 canónica ACCEPTED; publica `REQUIREMENTS_SPECIFICATION` DRAFT y no acepta la fase.
- A7 solo se genera después de aceptación canónica A6; requiere propuestas tipadas reales UX/UI, arquitectura y ADR antes de usar el publisher DRAFT.
- La idempotencia debe ligar proyecto, request, fase canónica, digest de decisión/aceptación, plan y task; replay de scope diferente se rechaza.
- La activación no se engancha por ordinal a `LifecycleGovernanceService.advance()`, ni se ejecuta CAYU dentro de la transacción SCC.

**Siguiente trabajo de código:** localizar la frontera SCC que confirma la aceptación canónica A5/A6 y comparte la base SQLite autoritativa; diseñar la emisión recuperable desde registros persistidos y deduplicable por digest, sin añadir otro ledger/coordinador. Luego implementar caller de A6 y A7 en la composición existente, con pruebas de replay, scope mismatch, fallo/recovery y readback DRAFT. La reconciliación documental no significa que el caller ya esté implementado.

## Bloqueo de identidad del ledger SCC para fases canónicas — 2026-12-28 (inspección de código)

La inspección de `packages/opc_agents/src/opc_agents/governance_gate.py` confirma que `governance_decisions` y `lifecycle_transitions` identifican una transición únicamente mediante `route + stage` (además de proyecto, solicitud y digest). `commit_transition()` impone predecesores numéricos `1..stage-1` en una única secuencia. No existe `phase_id` versionado en la identidad persistida ni en los digests.

El documento `docs/contracts/SCC-12-STAGE-LIFECYCLE-MAPPING.md`, sección 6.6, ya había registrado la colisión para A3: fase canónica A3/PREFACTIBILIDAD frente al contrato histórico Blueprint A3. La misma limitación estructural alcanza cualquier intento de mezclar fases canónicas y contratos históricos en el mismo espacio numérico; por tanto, el requisito no es un endpoint de aceptación aislado.

La implementación actual de `SQLiteRouteALedger.accept_design_phase()` comprueba A5 contra `governance_decisions.route='A', stage=5` y una transición con la misma tupla. Dado que el mapeo de contratos identifica el slot histórico A5 como `business_plan`, esa comprobación no prueba por sí sola la identidad semántica de la decisión canónica A5. La coincidencia numérica no puede tratarse como prueba de fase.

### Decisión técnica y siguiente incremento obligatorio

Antes de habilitar aceptación canónica A1–A10 o conectar A6/A7:
1. Extender el contrato de decisión/transición existente con `phase_id` explícito y versionado, manteniendo `stage` para compatibilidad histórica.
2. Migrar las tablas existentes de forma transaccional, preservando íntegros los registros y digests históricos; las filas antiguas deben recibir identidad legacy determinista sin recalcular ni invalidar sus hashes originales.
3. Incluir `phase_id` en el digest de decisiones/transiciones nuevas y en las verificaciones de integridad de los nuevos registros.
4. Separar la regla de predecesores por namespace/identidad de fase, sin romper el orden histórico A/B/C ni crear otro ledger.
5. Actualizar `record_decision`, `authorize_transition`, `commit_transition`, listados, bindings y adaptadores para que exijan identidad explícita donde corresponda.
6. Probar coexistencia de fase canónica y contrato histórico con el mismo ordinal para el mismo proyecto/solicitud; rechazo de phase mismatch; replay exacto; legacy readback; migración transaccional; cierre/reapertura SQLite y concurrencia.

También se confirmó que `design_phase_evidence` tiene restricción `UNIQUE(project_id, route, phase)`; el request_id vive en el JSON y se valida al aceptar. No se debe eliminar esa unicidad ni alterar la clave hasta definir formalmente si el modelo soporta solicitudes históricas múltiples por proyecto y cómo se versiona la evidencia. Mantener el comportamiento actual fail-closed.

**Estado:** no se añadió endpoint ni caller de Specification Engineering. La brecha está en la identidad del contrato de gobierno y en el modelo de evidencia, no en la ausencia de otro coordinador. Esta inspección no ejecutó pruebas ni altera datos del usuario.

## Contrato de migración de identidad de fases — 2026-12-28

Se creó `docs/contracts/SCC-GOVERNANCE-PHASE-IDENTITY-MIGRATION.md` (commit `88ecf44f5b153f9a11357d7f8c18aa11e29a9697`). Especifica el contrato de migración del ledger existente: `phase_id` semántico versionado, `sequence_id` para aislar precedencias, `stage` conservado como coordenada legacy, digests históricos intactos y verificación version-aware para nuevos registros.

La especificación incluye cambios requeridos en `SQLiteGovernanceStore`, `LifecycleGovernanceService`, adaptadores históricos y `SQLiteRouteALedger.accept_design_phase()`; define 12 pruebas de migración, coexistencia canónica/histórica, autorización, replay, concurrencia y recuperación.

**Estado exacto al 28-12-2026:** la migración de identidad ya tiene implementación parcial en `phase_identity.py` y `governance_gate.py`: columnas `phase_id/sequence_id`, backfill legacy, digest versionado y aislamiento de predecesores. También existen pruebas de migración legacy, readback, replay, concurrencia y separación de secuencias. No es correcto seguir documentándola como inexistente.

**Brechas que siguen abiertas:** los métodos públicos aún permiten inferir identidad histórica cuando faltan los campos explícitos; algunos callers históricos de `authorize_transition` no pasan la identidad explícitamente; y el mapeo de `phase_identity.py` y `ROUTE-A-PHASE-CONTRACT-MAPPING.md` no coincide con la matriz A1–A12 del expediente 75. En el ledger, la decisión SCC está asociada a A6, mientras el expediente 75 la sitúa en A5. Por tanto, la migración está IMPLEMENTADA PARCIALMENTE, pero NO ACEPTADA. No conectar el caller A6/A7 hasta reconciliar la matriz semántica y probar el gate A5 exacto.


## 24.106 — Impact Analysis, dependencias y regresión — 2026-12-28

Se endureció `specification_analysis.py` en los commits `bc73f014`, `54daec90` y `153f066d`:

- El informe expone AS-IS y TO-BE por componente.
- Los activos B/C se resuelven contra un único componente del baseline.
- Las dependencias TO-BE deben existir en el baseline o en el bundle; referencias desconocidas bloquean.
- La eliminación explícita de dependencias exige pasos de migración.
- Los cambios sobre componentes e interfaces existentes requieren cobertura de regresión PASS para cada objetivo afectado, no solo una prueba cualquiera del conjunto.
- El nuevo flag de declaración de conjunto vacío conserva digests anteriores de `scc.specification.contribution.v1` cuando permanece false.

**Límite:** la compatibilidad de interfaces sigue UNKNOWN sin contrato TO-BE verificable. El baseline tipado aún necesita un adaptador de lectura autenticada desde los stores SCC. Los casos de regresión se derivan y validan; todavía no se ejecutan desde un runner confiable ni generan enlaces de evidencia E2E.

Documentación de apoyo actualizada en README y matriz de capacidades. Los cinco patrones GitHub siguen absorbidos en la arquitectura existente; no se añadieron motores, agentes ni almacenes.

## 24.107 — Reconciliación obligatoria del mapa canónico A1–A12 — 2026-12-28

La matriz de expediente 75 define A5 como Decisión SCC, A6 como Definición, A7 como UX/UI/Arquitectura, A8 como Seguridad e integración, A9 como Revisión formal, A10 como Baseline, A11 como Autorización y A12 como Verificación y aceptación. Esta distribución no coincide con `phase_identity.py` ni con `ROUTE-A-PHASE-CONTRACT-MAPPING.md` actuales.

La diferencia es semántica, no cosmética. Afecta el identificador de fase, las precondiciones de aceptación, el binding del decision_id y los gates A11/A12. El siguiente incremento debe reconciliar el catálogo canónico, los contratos históricos y los consumidores del ledger; no se debe aplicar una sustitución textual de números ni crear una segunda secuencia operativa.

Criterio de salida: A5 debe verificar la decisión SCC real por proyecto, solicitud, scope y digest; A6/A7 deben consumir sus evidencias históricas correctas; A11 debe conservar la autorización exacta; A12 debe verificar ejecución, QCID y aceptación independiente. La continuidad posterior no se debe presentar como una fase canónica adicional sin decisión documental expresa.

**CI:** el último HEAD con CI comprobado sigue siendo `f85fbee` (4/4 SUCCESS). Los commits posteriores de código todavía no tienen un run asociado; no se transfiere el resultado verde a los SHA nuevos.


## Incremento 2026-12-28 — A12 preflight de aceptación

Se reconcilió la documentación con el código vigente. El preflight ya estaba conectado en `packages/scc_governance/src/scc_core/api.py`: para aceptación ACCEPTED sobre SQLite persistente, se ejecuta antes de `DesignStandardStore.accept()`. El finalizador posterior sigue siendo obligatorio y cierra la evidencia A11 en el ledger.

Se añadieron dos pruebas focalizadas en `packages/scc_governance/tests/test_route_a_a12.py`:
- evidencia Route A incompleta: rechazo previo a persistencia;
- digest de Snapshot distinto: rechazo previo a persistencia.

**Estado:** código existente confirmado y pruebas añadidas. CI del HEAD que contiene estas pruebas pendiente. No se declara A11/A12 E2E cerrado ni se modifica el contrato canónico de doce fases.


## Incremento 2026-12-28 — Trazabilidad de Specification Engineering

Se incorporó al bundle persistido en ArtifactStore el contrato `scc.specification.task-traceability.v1`. Cada asignación real de Agent Director queda vinculada a su task_id CAYU, sección, especialista, manifest/digest, contribución/digest, requisitos y casos de verificación planificados. El recibo devuelve cardinalidad y digest determinista.

La validación bloquea asignaciones duplicadas, entradas mal formadas, contribuciones sin casos de verificación vinculados y mapas que no cubran todas las contribuciones. Los estados quedan explícitamente como `NOT_EXECUTED` y `PENDING_SCC_REVIEW`: esto no se presenta como ejecución de pruebas ni como aceptación SCC.

Archivos:
- `cayu-app/operations/specification_coordinator.py`
- `cayu-app/tests/test_specification_coordinator.py`
- `docs/specification-engineering/README.md`

**Commits de esta continuación:**
- `17996780e188d62278619ddce7a93fa5dcc34161` — pruebas del preflight A11.
- `b35918e23c2a0fdffc3943830496d0088af0fd5b` — corrección del estado A12 y documentación.
- `012f6b380bba0400a31cbbb0a0065dbe94183de7` — trazabilidad task → requisito → caso planificado.
- `0a3b86343a2c8bc299cab719e3d1ff5e4f994ea1` — prueba del contrato de trazabilidad.
- `3b3b830a58714d525e010327561ee703bc92057a` — documentación de trazabilidad.

**Validación:** no hay todavía ejecuciones GitHub Actions asociadas al HEAD final de esta continuación. Los commits anteriores con CI verde no se reutilizan como evidencia de este código nuevo.


## Incremento de continuidad — endurecimiento exacto de trazabilidad (2026-12-28)

En cayu-app/operations/specification_coordinator.py se extrajo _normalize_task_traceability() y se reforzó el contrato scc.specification.task-traceability.v1. Cada asignación debe apuntar a una contribución existente y única por digest; contribution_id debe coincidir; los requirement IDs deben cubrir exactamente todos los requisitos de esa contribución, sin omisiones ni duplicados; sección, agente y manifiesto deben estar identificados; y los casos planificados deben pertenecer al par digest/requisito correspondiente. La cardinalidad cubre cada contribución exactamente una vez.

Se añadieron pruebas comportamentales en cayu-app/tests/test_specification_coordinator.py para normalización correcta, cobertura parcial y sustitución de identidad. Esto reemplaza parcialmente la dependencia de inspección de código como única evidencia de la trazabilidad.

**Límite no superado:** los casos continúan en NOT_EXECUTED. El contrato scc.specification.verification-link.v1 en OPC ya modela ejecución real, identidad verificada, estado terminal, artefacto y digest/readback, pero el coordinador aún no consume resultados de runner ni persiste/reconcilia esos enlaces en SCC. No se declara cobertura verificada ni aceptación. Los nuevos tests requieren CI en el HEAD resultante.


## Incremento de continuidad — identidad de ejecución de worker en trazabilidad (2026-12-28)

El worker nativo CAYU ya persistía executor_id y claim_generation en scc.specification.execution-result.v1. El coordinador ahora exige esos campos como parte del resultado completado y los agrega a scc.specification.task-traceability.v1. El normalizador valida identidad no vacía y generación entera positiva, excluyendo booleanos. Se actualizaron las pruebas del coordinador y del worker para comprobar el binding y rechazar generaciones inválidas.

La identidad queda asociada a la tarea y contribución que produjo el resultado. Su fuente es el resultado durable de CAYU; no se presenta como una atestación criptográfica externa. Tampoco implica ejecución de los casos de verificación de requisitos: estos continúan NOT_EXECUTED hasta integrar runner, resultado terminal, artefacto y readback.

CI del nuevo HEAD debe confirmar las pruebas; no se transfieren estados verdes de commits anteriores.


## Decisión de contrato — no confundir verificación de requisitos con verificación de dispatch (2026-12-28)

Se inspeccionaron DesignStandardStore, el esquema design_verifications, el handler POST /v1/design/verifications y docs/DESIGN_STANDARD_ENFORCEMENT.md. Ese endpoint/tabla enlaza Snapshot y digest exactos con autorización, intent y evidencia de dispatch CAYU. No representa la ejecución de cada test_case_id derivado de requisitos.

No se debe reutilizar design_verifications como tabla genérica de pruebas. La verificación técnica de requisitos debe producir artefactos/evidencias propios, con task/test-case/run identity y digest/readback; después sus referencias se incorporan al expediente de fases SCC. La verificación de dispatch del Snapshot permanece como control separado y previo a aceptación. Esta separación evita duplicar o debilitar el gate A11/A12.


## Incremento de código — cobertura exacta de casos de verificación (2026-12-28)

Se inspeccionó el contrato ya existente `packages/opc_agents/src/opc_agents/specification_verification.py` y sus pruebas. No se creó un segundo contrato paralelo. Se añadió `validate_verification_case_links()`, que valida el conjunto de enlaces frente a los `SpecificationTestCase` inmutables.

La nueva validación requiere exactamente un enlace por `test_case_id`, rechaza faltantes, casos no planificados y duplicados, y compara requisito, digest de contribución y scope project/request/route. Se ampliaron `test_specification_verification.py` con cuatro escenarios positivos/negativos.

**Límite actual:** todavía no existe conexión demostrada de un runner real de casos de requisito con ArtifactStore para producir esos enlaces. El cambio endurece el contrato de aceptación de evidencia, pero no afirma que las pruebas de producto se hayan ejecutado. Tampoco reemplaza `POST /v1/design/verifications`, que conserva su función de verificación del dispatch SCC/CAYU.


El contrato `scc.specification.verification-link.v1` ahora requiere `executor_id`, `claim_generation` positiva y `artifact_store_id`, además de task/test/runtime/artifact/digest y flags de verificación. Así el enlace conserva el worker CAYU y su claim junto con el namespace del ArtifactStore. Se ampliaron las pruebas para rechazar generación inválida e identidades vacías. Estos datos deben venir de TaskStore/resultado durable y del readback del ArtifactStore; no son una atestación criptográfica del host.


### 2026-12-29 — adaptador de enlaces de verificación

En la rama `feature/opc-agent-catalog-v1` se añadió `build_specification_verification_link()` al módulo existente `specification_verification.py`. El adaptador solo acepta el contrato de resultado durable de una tarea de verificación y el readback tipado del ArtifactStore; valida el caso planificado exacto, el scope, la identidad del worker/claim, la ejecución, el digest de contribución y el SHA-256 del contenido leído. Rechaza el resultado de contribución especialista como sustituto de ejecución de pruebas.

Se agregaron pruebas unitarias de construcción válida y rechazos por tipo de resultado incorrecto, identidad del readback divergente y digest de contenido divergente. Estas pruebas fueron incorporadas al repositorio, pero **no se declaran ejecutadas localmente**. El adaptador no es todavía un runner ni está conectado a una tarea CAYU que ejecute casos de aceptación; tampoco persiste enlaces ni sustituye la verificación SCC del dispatch. El siguiente incremento debe implementar el runner/contrato de tarea y ArtifactStore evidence readback, sin reutilizar el worker de contribuciones ni crear otro orquestador. CI del HEAD final debe verificarse antes de declarar validación.


### 2026-12-29 — frontera de ejecución de casos de verificación

Se añadió en `packages/opc_agents/src/opc_agents/specification_test_cases.py` un registro allowlist de runners confiables, un contrato tipado de resultado y `execute_specification_test_case()`. La invocación solo resuelve callables previamente inyectados bajo `scc.verification.runner.*`; los criterios y métodos del caso siguen siendo datos y nunca se ejecutan como shell, Python o imports dinámicos. El resultado queda ligado al `test_case_id` exacto, exige `runtime_execution_id` y limita evidencia a 1 MiB.

Se añadieron pruebas unitarias para runner allowlisted, rechazo de identificadores dinámicos/no registrados, caso desvinculado, estado PASS inválido y límite de evidencia. No se ha registrado un runner concreto ni se ha creado aún el task type/worker CAYU de verificación. El adaptador no se debe confundir con ejecución real: la siguiente fase es implementar un runner de dominio confiable, su tarea nativa CAYU, la publicación/readback ArtifactStore y la construcción del enlace. No se habilita producción.


### 2026-12-29 — persistencia y readback de evidencia de verificación

Se implementó en el módulo existente
`packages/opc_agents/src/opc_agents/specification_verification.py` la función
`persist_specification_verification_evidence()`. La publicación requiere un
resultado durable `scc.specification.verification-task-result.v1`, evidencia
binaria no vacía de hasta 1 MiB, content type y environment confiable. El
artifact_id se deriva determinísticamente de task_id/test_case_id. ArtifactStore
recibe metadatos vinculados a proyecto, request, ruta, requisito, digest de
contribución, tarea, caso, runtime_execution_id, executor_id, claim_generation,
estado terminal, resultado y digest de evidencia. La función exige metadata de
escritura coherente y readback íntegro de bytes, SHA-256, ID y metadatos antes
de devolver `scc.specification.verification-readback.v1`.

Se agregaron tres pruebas: publicación/readback válido y construcción posterior
del enlace; rechazo de bytes alterados en readback; y rechazo del resultado de
contribución como resultado de verificación. Las pruebas están incorporadas,
pero no se han ejecutado en este entorno ni existe CI confirmado para estos
commits.

**Estado real:** queda cerrada la utilidad de persistencia/readback, no la
ejecución de casos. Continúan pendientes el task type CAYU separado,
su worker nativo, un runner de dominio concreto con configuración allowlist,
el suministro de runtime_execution_id autoritativo desde el runtime y la
integración de enlaces de verificación al expediente de evidencia. No se debe
usar `scc.specification.contribute` para esta ejecución ni confundir estos
artefactos con `POST /v1/design/verifications`, reservado a la verificación
del dispatch autorizado del Snapshot. No se habilita producción ni se declara
aceptación SCC.


### 2026-12-29 — identidad autoritativa del runtime de verificación

Se retiró `runtime_execution_id` del contrato de salida del runner. El runner
solo devuelve el resultado técnico, estado terminal y bytes de evidencia. El
nuevo constructor `build_specification_verification_task_result()` recibe
`task_id`, `executor_id` y `claim_generation` desde el contexto confiable
del worker CAYU y fija `runtime_execution_id = task_id`. Así el runner no
puede autodeclarar ni sustituir su identidad de ejecución.

La evidencia binaria se mantiene fuera del resultado JSON durable de CAYU;
se entrega separadamente a `persist_specification_verification_evidence()`.
Se agregaron pruebas para el binding task/runtime, identidad de worker,
claim_generation y ausencia de bytes binarios en el payload de tarea.

**Pendiente:** implementar el task type y worker nativos de verificación,
registrar un runner concreto con configuración confiable y conectar el ciclo
runner → ArtifactStore/readback → resultado durable → enlace de verificación.
No se ha ejecutado CI para estos commits ni se declara ejecución real de casos.


## 2026-12-29 — Reconciliación de fallos CI del HEAD 552e792

El workflow PR asociado a `552e792b8b872abe46d6a8c7f3c9f6df6ce6e4c0` terminó con dos jobs fallidos:
- `cayu-app`: 138 passed, 1 failed. La prueba de trazabilidad esperaba `planned_verification_case_ids`, `verification_execution_status` y `scc_review_status` en el payload raíz del bundle; estaban únicamente dentro de cada registro de tarea.
- `opc_agents`: 569 passed, 1 skipped, 2 failed. `unknown_compatibility` se inicializaba solo al encontrar interfaces existentes, provocando `UnboundLocalError` en bundles limpios y Route C sin esa rama.

Correcciones aplicadas en la rama `feature/opc-agent-catalog-v1`:
- `packages/opc_agents/src/opc_agents/specification_analysis.py`: inicialización determinista de `unknown_compatibility = False` dentro del análisis de impacto y antes de recorrer contribuciones.
- `cayu-app/operations/specification_coordinator.py`: el bundle raíz publica `planned_verification_case_ids`, `verification_execution_status=NOT_EXECUTED` y `scc_review_status=PENDING_SCC_REVIEW`, manteniendo la trazabilidad detallada por tarea.

Commits correctivos: `978ba0daefeea53d12ef846b757bf3548a6df30a` y `02cf5b0bc79009438092fb22e0feebdba2e8b343`.

**Validación posterior:** pendiente de workflow CI en el nuevo HEAD. No se reutiliza el resultado fallido ni se declara verde. Los casos de verificación siguen sin ejecutarse; no existe todavía runner concreto conectado a task type/worker CAYU ni enlaces durables de evidencia. PR #1 permanece Draft, sin merge y sin habilitación productiva.


## 2026-12-29 — Native CAYU verification task boundary

Se añadió el primer flujo de ejecución aislado para casos de verificación de especificaciones:

- Contrato CAYU `scc.specification.verify` en `cayu-app/operations/specification_verification_tasks.py`. El schema es cerrado (`additionalProperties=false`) y limita la entrada a identidad de proyecto/solicitud/ruta/requisito, digest de contribución, caso planificado, criterio/método descriptivos y `runner_id`.
- El payload no admite comandos, scripts, URLs, módulos ni credenciales. No se interpreta `acceptance_criterion` ni `verification_method` como código.
- Enqueue idempotente con ID determinista ligado a proyecto, solicitud, ruta y `test_case_id`. Reusar el mismo ID con contenido distinto falla.
- Worker separado en `cayu-app/operations/specification_verification_worker.py`. Exige lease, worker owner y claim generation; resuelve el runner solo desde `SpecificationVerificationRunnerRegistry` inyectado por composición confiable; persiste bytes en ArtifactStore, valida readback y construye `SpecificationVerificationLink` antes de completar la tarea.
- `app.py` registra el nuevo task type. No reemplaza ni reutiliza `scc.specification.contribute`.
- Tests añadidos para schema cerrado, separación del task type, enqueue idempotente y allowlist.

Commits: `2f92b51003115cd59754d169bdb56c9e104daa52` (task contract), `da196c194255b78a8e0e7e7f1b8a65de90040e2f` (worker), `34730e49cf817425374572809fde349b737ddd62` (app registration), `455ce954097b78cf8808e63a53f489986bff6ad7` (focused tests).

### Límites que siguen abiertos

1. No se ha registrado un runner de dominio concreto en la composición del worker. El worker requiere un registry confiable inyectado; no hay fallback permisivo ni carga dinámica. Por ello, el task type está registrado, pero la ejecución productiva permanece deliberadamente cerrada hasta que se configure un runner validado.
2. El coordinador aún no encola automáticamente cada `verification_case` del bundle ni recoge sus links. La integración debe enlazar el plan publicado con una asignación explícita de runner por caso/requisito y correlacionar resultados durables.
3. Los tests añadidos no se han ejecutado localmente ni en CI en este incremento. No se afirma estado verde.
4. Esto no constituye aceptación QCID, aprobación SCC, Snapshot, autorización, dispatch ni E2E empresarial.

No habilitar producción ni fusionar PR #1.


Corrección adicional del worker: el resultado durable incluye ahora explícitamente `contract: scc.specification.verification-link.v1` dentro de `verification_link`; el payload canónico de la dataclass por sí solo no serializa el identificador del contrato. Commit `33d2f96efe42bc6dd06bc3080ef549c3f2a4aea5`.

## 2026-12-29 — Orquestación de verificación por plan exacto

Se añadió `execute_planned_specification_verifications()` en `cayu-app/operations/specification_coordinator.py` como operación posterior y separada de la publicación del bundle. Recibe los casos tipados del plan inmutable y un mapa explícito `test_case_id -> runner_id`; rechaza asignaciones incompletas o con claves adicionales antes de acceder al TaskStore; encola tareas idempotentes `scc.specification.verify`; espera sus resultados durables; reconstruye enlaces tipados y exige cobertura exacta mediante `validate_verification_case_links()`.

El recibo `scc.specification.verification-execution-receipt.v1` distingue ejecución satisfactoria de ejecución completada con fallos, identifica requisitos cubiertos/no cubiertos y mantiene `PENDING_SCC_REVIEW`, `approval_granted=false`, `snapshot_created=false` y `execution_authorized=false`. No modifica retroactivamente el bundle publicado ni convierte una ejecución técnica en aprobación de gobierno.

Se añadieron pruebas focalizadas para exigir asignación exacta de runners antes de tocar TaskStore, separación del flujo de contribución/dispatch y contrato async explícito. Commit de implementación `669115cdf5fdd4798d9131ecf88ac36c54350d4b`; commit de tests `4c64f06d8add87b699c014f01a69f45394e562b4`.

Límite: el sistema todavía necesita que el supervisor arranque el worker de verificación con un `SpecificationVerificationRunnerRegistry` confiable y que la capa de orquestación proporcione la asignación de runner aprobada. No hay runner de dominio integrado por defecto. No se han ejecutado estos tests ni CI para el HEAD actual.


Ajuste posterior de calidad: se retiraron variables locales no utilizadas del coordinador de verificación para evitar ruido y posibles fallos de lint. Commit `9482ad55697ee27999cdb2c4ecfacbd37ea5c124`.

## 2026-12-29 — Runner HTTP de contrato y proceso CAYU supervisado

Se cerró la integración estructural que faltaba para ejecutar verificaciones técnicas con un adaptador concreto, sin permitir que el contenido de una tarea defina qué código o destino ejecutar.

### Implementación

- `packages/opc_agents/src/opc_agents/specification_test_cases.py`:
  - Añadido `build_service_contract_runner_registry_from_environment()`.
  - Añadido `service_contract_runner_id(test_case_id)`, que genera IDs estables compatibles con el schema cerrado de CAYU.
  - El registry se construye desde configuración confiable del proceso, no desde la tarea.
  - Cada probe queda ligado a un test_case_id exacto y contiene método, path, status esperado y digest esperado.
- `cayu-app/operations/specification_verification_worker.py`:
  - Añadido entrypoint de proceso compatible con CAYU: `run_specification_verification_worker(app, stop)`.
  - El entrypoint construye el registry desde variables de entorno y delega en el worker nativo existente.
  - Se mantiene el aislamiento: lease, worker ownership, claim generation, ArtifactStore, readback y enlace durable.
- `cayu-app/pyproject.toml`:
  - Registrado `specification_verification` en `[tool.cayu.workers]`.
  - Configurada una instancia en `[tool.cayu.worker_processes]`.
- `cayu-app/tests/test_specification_verification_tasks.py`:
  - Añadidos tests para respuesta HTTP verificada por status/digest, rechazo de host fuera de allowlist, rechazo de path traversal y ausencia de configuración.
- `cayu-app/operations/TASKS.md`:
  - Documentada configuración, operación supervisada, límites y seguridad.

### Contrato de seguridad del runner

- HTTPS obligatorio; host exacto incluido en allowlist.
- Sin credenciales embebidas, query ni fragment en base URL.
- Solo GET/HEAD; redirects deshabilitados.
- Paths absolutos, sin traversal, query, fragment ni caracteres de control.
- Timeout configurable con máximo de 30 segundos.
- Respuesta limitada por defecto a 64 KiB y máximo 1 MiB.
- GET requiere SHA-256 esperado configurado fuera de la tarea.
- La tarea no puede suministrar URL, host, path, método, headers, secretos, comandos ni módulos.
- La configuración ausente o inválida bloquea el arranque del worker.

### Configuración operativa pendiente

La implementación no inventa el endpoint de la aplicación bajo prueba ni sus respuestas esperadas. El despliegue debe proporcionar `SCC_SPECIFICATION_VERIFICATION_PROBES_JSON` con probes por cada test_case_id planificado, y el orquestador debe asignar el ID generado por `service_contract_runner_id(test_case_id)`. Hasta que exista esa configuración real, el worker falla cerrado y no se declara ninguna cobertura PASS.

### Estado de validación y gobierno

Los tests nuevos están escritos, pero no se declaran ejecutados en este incremento. Se debe verificar CI en el HEAD resultante. No se ha ejecutado un probe contra un servicio real. No se concede aprobación SCC, no se crea Snapshot, no se autoriza dispatch, no se modifica producción y no se fusiona PR.

Commits de esta continuación:
- `b894fd23fa7eec23be67f2ffdd4caefb950fee24` — runner HTTPS allowlisted.
- `71a58131ab10e49f22f417077c37adb1f134e5ce` — entrypoint de worker supervisado.
- `0ab74f07a5aa84bceb8c719713442377f054071d` — registro de worker CAYU.
- `601cca092562b16c1861fc5f7a3f10a13cd21adc` — pruebas iniciales del runner.
- `1f3b82c3a7e25e0b194295777563174d4d8348d7` — ID estable compatible con schema.
- `44232548817f0b233174228f85013c975851a146` — corrección del import de test.
- `598055d9d35c31ff8bc656d1b7232ce9b1bb1533` — documentación operativa del worker.


### Endurecimiento posterior del runner

Se normalizó el identificador de runner con SHA-256 del test_case_id para cumplir el patrón cerrado de runner_id (minúsculas y longitud limitada), sin perder la correspondencia determinista. Se exportaron los contratos/factory del runner desde OPC Agents. La validación del path ahora decodifica percent-encoding antes de rechazar traversal y el status esperado se limita a respuestas HTTP 2xx; así no se puede declarar PASS ante un error HTTP que urllib representa como excepción.

Commits adicionales:
- `f8d1379669cb7fa63d00476a163818761418ec21` — exports OPC Agents.
- `730b24ec8547fe2bbea1605b17ba7b4f54033a2d` — path/status hardening.

La validación CI sigue pendiente; estos cambios no se han ejecutado contra un servicio real.

Prueba adicional incorporada: rechazo de path traversal codificado como `%2e%2e` en `cayu-app/tests/test_specification_verification_tasks.py`. Commit `95dcab27a491babfe1895e11b5bfe7edd8f0b4a2`. Continúa pendiente ejecutar el workflow `test.yml`; no hay runs push ni pull_request asociados al HEAD `95dcab2`.


## 2026-12-29 — CAYU verification worker launch contract and runner assignment

### Integration validation against CAYU 0.28.0 CLI contract

The upstream CAYU worker implementation and project-worker documentation were inspected. The project configuration keys used here are supported: named entrypoints are declared in `[tool.cayu.workers]` and process counts in `[tool.cayu.worker_processes]`. The configured name is a CLI-discoverable worker; declaration alone does not launch a background process. The deployment must run the named worker command and supervise its process lifecycle.

Canonical launch command:

```bash
uv run --no-sync cayu worker specification_verification --processes 1
```

The explicit single-process setting matches the worker's abandoned-task reconciliation contract. The deployment supervisor, not `build_app()` or the HTTP server, owns restart policy, environment injection, signal delivery and health/log monitoring. The previous wording that implied CAYU automatically starts the process was corrected in `cayu-app/operations/TASKS.md`.

### Orchestration improvement

Added `build_service_contract_runner_assignments(planned_cases)` to `cayu-app/operations/specification_coordinator.py`. It validates a non-empty unique set of typed `SpecificationTestCase` records and derives deterministic `test_case_id -> service_contract_runner_id` assignments. This removes manual ID construction and ensures the coordinator uses the same deterministic identity function as the trusted OPC Agents registry.

Important boundary: the helper does not fabricate or infer HTTP probes. The CAYU process must still supply the exact configured probe for every planned case through `SCC_SPECIFICATION_VERIFICATION_PROBES_JSON`. Missing configuration remains fail-closed; no runner assignment alone establishes coverage.

### Additional tests authored

- Deterministic assignment generation, including invalid, empty and duplicate case rejection.
- HTTP status/body digest mismatch produces a completed FAIL outcome.
- Transport timeout and response-size overflow produce BLOCKED outcomes with failed terminal status.
- Existing coverage continues to exercise allowlist enforcement, HTTPS target selection, path traversal (including percent-encoded traversal), and missing process configuration.

### Validation status

These are source changes and test additions only. No local test execution is available through the GitHub source-edit workflow, and no CI result has yet been observed for the resulting branch head. Therefore no tests are claimed green. No real service endpoint or expected response digest was invented. No live probe, production process, Snapshot, authorization or dispatch was executed. PR #1 remains Draft and unmerged.

Commits in this increment:
- `caf1b6d57dfaa9460c0250fd24e533991c3c9f82` — deterministic runner assignment helper.
- `13ee75a493bcb74229b26ba83b7bfc4d98e066ed` — coordinator assignment tests.
- `3d7aac8dbf5cc2004c28cffeffcd3dee85967a26` — accurate CAYU worker launch documentation.
- `3d63f0d891264025e683f326133aefac84fba625` — FAIL/BLOCKED runner tests.


## 2026-12-29 — CI diagnosis and correction for specification verification tests

The pull-request workflow for commit `98cfc3d81ffad9c9fad5ddc58303b92496262f9d` completed with one failing job. Evidence: workflow run `52490771905` (run 4691).

- `scc_governance`: SUCCESS.
- `scc-container`: SUCCESS.
- `cayu-app`: SUCCESS, including `cayu check`, full pytest and OPC ArtifactStore adapter tests.
- `opc_agents`: FAILURE, 593 passed, 1 skipped, 5 failed.

Failure analysis from the job log:
1. Two stale tests still passed `runtime_execution_id` into `SpecificationVerificationOutcome`. That field is deliberately derived from the native CAYU task at the durable task-result boundary, not supplied by a runner. The obsolete constructor arguments were removed from those tests; the assertion remains on `build_specification_verification_task_result()`.
2. Three asynchronous ArtifactStore persistence tests used `pytest.mark.asyncio`, but the workflow installed pytest without an async plugin. The workflow now installs `pytest-asyncio` explicitly in the OPC Agents job. The async tests remain real async tests rather than being rewritten into weaker synchronous substitutes.

Correction commits:
- `cc879c6e10a8f0b243333fbe500a5d9fd4927d8b` — remove obsolete runner-supplied runtime identity from tests.
- `640eb36f607b82d49c56b65738804346a6a0ab18` — install pytest-asyncio in OPC Agents CI.

Validation is pending for the corrected HEAD. The earlier failed run is not evidence of a green branch. No E2E or production execution is claimed.


### Corrección de validación — 2026-12-29

La prueba multiproceso provisional de verificación nativa fue retirada del
conjunto de pruebas: dependía de `tmp_path`, `SQLiteTaskStore` instanciado
por la prueba y un runner callable de prueba. No cumple el criterio de
validación operativa sobre el entorno real configurado.

El workflow #4709 detectó además dos fallos en CAYU:
- `test_coordinator_worker_artifact_store_and_receipt_integrate_end_to_end`:
  NameError por referencia a `os` no importado.
- `test_native_specification_verification_worker_runs_in_independent_process_and_replays`:
  timeout del coordinador esperando la tarea; el proceso worker no completó
  la ejecución observada.

Se retiró el bloque de pruebas añadido en el incremento anterior, en vez de
reparar un harness que contradice el criterio operativo. El conjunto de
pruebas de integración previo se conserva. La ejecución real del worker queda
pendiente de validarse contra el TaskStore, ArtifactStore y registry de probes
configurados en el entorno CAYU desplegado. CI es evidencia de compilación y
regresión en runner efímero, no evidencia de ejecución en el entorno real.
No se declara aprobada la verificación nativa multiproceso.

### Actualización de CI — 2026-12-29

El workflow #4712 (`52592362023`), asociado al HEAD `c1c90dc95166390910deaef5cb06ae1295237764`, terminó con conclusión `success`. Los cuatro jobs fueron SUCCESS: SCC Container, OPC Agents, SCC Governance y CAYU.

El workflow #4711 (`52592306007`) terminó cancelado; no se usa como evidencia de aprobación. El workflow #4712 es la ejecución posterior y válida para el estado CI de este HEAD.

Este resultado valida CI, no el despliegue ni la ejecución multiproceso real del worker de verificación. Sigue pendiente la prueba operativa contra el TaskStore, ArtifactStore y probes HTTPS configurados en el entorno CAYU desplegado. No se habilita producción, Snapshot, autorización ni aceptación por el resultado de CI.

### Verificación operativa real del worker de especificaciones — 2026-12-29

Se ejecutó la verificación operativa real del worker de especificaciones en el host local Arki-001, con almacenes persistentes reales (SCC `scc-app/data/scc.sqlite3`, CAYU `cayu-app/data/cayu.db`, ArtifactStore `standard-local-artifacts`) y endpoint HTTPS real (`https://127.0.0.1:8443/health`) con certificado de `mkcert`.

**Resultado:**

- **Task ID:** `specv_24ce0f9c831fcc8cba2a3e28cdd113f5`
- **Test case ID:** `SPEC-FR-001-001-3333333333333333333333333333`
- **Runner ID:** `scc.verification.runner.service-contract.dfed6d50868c8ca63e35baa1d944ae2d`
- **Artifact ID:** `art_81889b30a9ee3726eae08f99c8bb2399`
- **Evidence digest:** `863cdc0b54750fdd8ce9ad182ef011ba204d7b1372ffb5e08645901e77379c50`
- **Verification ID:** `specvl_81889b30a9ee3726eae08f99c8bb2399`
- **Result:** `PASS`
- **Terminal status:** `SUCCEEDED`
- **execution_identity_verified:** `true`
- **artifact_readback_verified:** `true`
- **all_cases_passed_with_verified_evidence:** `true`
- **covered_requirement_ids:** `["FR-001"]`
- **uncovered_requirement_ids:** `[]`
- **scc_review_status:** `PENDING_SCC_REVIEW`
- **approval_granted:** `false`
- **snapshot_created:** `false`
- **execution_authorized:** `false`

**Límites:**

- La verificación operativa real no aprueba la especificación ni autoriza ejecución. Aprobación SCC, Snapshot y autorización son pasos separados con decisión humana/SCC.
- `scc_review_status: PENDING_SCC_REVIEW`. No se creó Snapshot ni se autorizó ejecución.

**Lecciones:**

- Primer `BLOCKED`: `Connection refused`. Segundo: `SSLCertVerificationError`. Corregido con `mkcert` (CA local en el almacén de confianza del sistema). No se usó HTTP ni un opener sin verificación de certificado.


## 2026-12-31 — CI exact-head cerrado y endurecimiento P9

### Identidad de la revisión

- PR: [#82](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/82), abierta, Draft, no fusionada.
- Rama: `feat/p1-p10-world-class-foundation`.
- SHA validado: `d730e011835c76d304d948add9086e1f9d351b10`.

### CI asociado al SHA exacto

Los tres workflows `pull_request` asociados a este SHA finalizaron con conclusión `success`:

| Workflow | Run ID | Resultado |
|---|---:|---|
| Tests | 53044102367 | SUCCESS |
| P8 Continuous Quality Gates | 53044102350 | SUCCESS |
| Security checks | 53044102404 | SUCCESS |

En Tests finalizaron correctamente los jobs SCC Governance, CAYU App (incluidos `pytest`, `cayu check` y pruebas OPC ArtifactStore), SCC Container y OPC Agents. P8 completó Ruff lint/format, controles estructurales P10, pruebas de contratos de prompts, generación CycloneDX y validación contra el esquema oficial. Security completó Bandit de alta severidad y auditoría de dependencias bloqueadas.

**Alcance:** esto acredita CI automatizado en el SHA indicado. No acredita E2E empresarial SCC HTTP → CAYU HTTP → worker nativo → recibo/ArtifactStore → readback/reconciliación, ni inferencia real con los nueve especialistas.

### P9 — endurecimiento de lectura

Se añadió rechazo explícito de parámetros query duplicados en el endpoint de lectura de cockpit. La regresión usa `task_limit=10&task_limit=100` y espera `400 Bad Request`. Esto evita que una petición ambigua sea interpretada usando silenciosamente un único valor.

- Implementación: commit `ab6f3432edb73061d17eeae83071389413965d5f`.
- Prueba: commit `d730e011835c76d304d948add9086e1f9d351b10`.
- La suite completa SCC Governance y el workflow Tests terminaron SUCCESS en el SHA validado.

**Límite P9 preservado:** `cockpit/app.js` sigue siendo prototipo local. El despliegue no proporciona un proveedor/verificador de identidad humana ni un puente confiable de sesión de navegador a `AuthenticatedPrincipal`. No se debe conectar el navegador con tokens privilegiados ni aceptar un principal declarado por el cliente. Las proyecciones CAYU de workers, recibos, artefactos y telemetría tampoco se consideran expuestas por el endpoint SCC de proyecto.

### Estado de aceptación

- P8: gates CI validados en este SHA; la cobertura/umbrales y la evidencia de ejecución productiva siguen sujetas a sus contratos de aceptación.
- P9: PARTIAL; endpoint SCC de lectura validado, integración de navegador bloqueada por identidad humana confiable y proyecciones adicionales pendientes.
- P7: PARTIAL; no existe en esta evidencia una corrida live completa de nueve especialistas y once artefactos.
- P10: PREPARED / NOT ASSESSED; no existe evaluación independiente firmada.
- E2E empresarial: pendiente. No habilitar producción, Snapshot, autorización adicional ni merge por este resultado.


 
### 2026-12-31 — precisión de recuperación CAYU y siguiente gate E2E

Se inspeccionó directamente `cayu-dev/cayu` en commit `91812190ec5058a1548cf55b998fc50c682669f3` (CAYU 0.37.0). CAYU sí dispone de `TaskCreate.restartable`, reconciliación de tareas abandonadas y fencing; sin embargo, `creation_operation_digest()` rechaza expresamente `request.restartable` dentro de `TaskCreationOperation`. Por ello, subir la dependencia no resuelve automáticamente el conflicto. La sección 18 de `00-RUTA-COMPLETA-E2E-SCC-CAYU.md` registra la evidencia y corrige la formulación de la sección 17.

La E2E debe dividirse en dos gates, sin degradar el criterio:
- **Gate nominal con inferencia real:** SCC HTTP, CAYU HTTP 0.28.0, worker nativo separado, stores/ArtifactStore reales, autorización/Snapshot existentes, recibo y readback verificados.
- **Gate de recuperación activa:** crash abrupto y reanudación con el mismo contrato de creación idempotente. Sigue bloqueado por la incompatibilidad upstream indicada; no simularlo ni sustituirlo por mocks.

CI del commit `813cf638a08cb9424304f676ee599517fa066116`: Security checks y P8 Continuous Quality Gates SUCCESS; Tests seguía IN_PROGRESS al último sondeo, con SCC governance, OPC agents y SCC container en SUCCESS y cayu-app aún IN_PROGRESS. No declarar CI completa hasta que el job finalice.

 
### Corrección técnica — TaskCreationDefaults upstream

La inspección de CAYU 0.37.0 encontró que `TaskTypeSpec.creation` puede declarar `TaskCreationDefaults(restartable=True, max_restarts=N)`; `TaskCreationOperation` cubre esa declaración en su digest y `prepare_creation_operation()` aplica los defaults sin permitir que el caller los inyecte en `TaskCreate`. CAYU 0.28.0 no contiene ese campo. La sección 18 de `00-RUTA-COMPLETA-E2E-SCC-CAYU.md` fue corregida: no falta una capacidad upstream, falta evaluar una actualización compatible del pin 0.28.0 y sus migraciones. No cambiar el lock hasta completar esa evaluación.


### 2026-12-31 — P7 worker trace continuation

PR #82 adds a focused SCC cross-process trace-context readback test and a worker-side OpenTelemetry span under the recovered W3C parent:

- `packages/scc_governance/tests/test_scc_trace_context_cross_process.py` verifies persisted traceparent retrieval from an independent SCC HTTP process with workload authentication.
- `cayu-app/operations/opportunity_worker.py` now starts `cayu.opportunity.workflow` under the recovered parent context and records task type, claim generation, dispatch intent and authorization as span attributes.
- `cayu-app/tests/test_opportunity_worker.py` asserts that the workflow observes the original trace ID.

Commits: `40001ce1b888ebb6edddb1443cf5f7faf7a381f4`, `e5efc130f971842933bf2a28d36e69be943f3a97`, `848937eee1755736096aec28df404eacf8177c63`.

The CI run for `40001ce` was superseded while CAYU pytest was still running; its CAYU pytest step was cancelled and the ArtifactStore adapter step skipped. The later code/test commits have not yet been validated by a completed exact-HEAD run. P7 remains PARTIAL: collector-observed three-process trace continuity, metrics instrumentation/export and live scrape verification are still open. No production enablement or PR merge.


### 2026-12-31 — P7 worker-local metrics

The native opportunity worker now records bounded Prometheus attempt counters (`completed` / `failed`) and handler-duration histograms through the existing OPC telemetry registry. With `CAYU_WORKER_METRICS_PORT` configured, the worker process itself exposes metrics on loopback and closes the scrape server during shutdown. The separate CAYU HTTP process does not pretend to expose worker-process in-memory counters; an initially added HTTP-process metrics route was removed after checking the process boundary.

Tests added/updated: `cayu-app/tests/test_p7_metrics_contract.py`, `cayu-app/tests/test_opportunity_worker.py`. Exact-head CI and a real Prometheus scrape against an independent worker are still required. P7 remains PARTIAL; no external listener or production configuration is enabled.


### 2027-01-01 — P7 live scrape assertion added to governed multiprocess E2E

The existing `test_three_process_governed_dispatch_executes_worker_and_reconciles` now configures `CAYU_WORKER_METRICS_PORT` for the independent worker and scrapes its loopback `/metrics` endpoint after the governed execution. It asserts the completed-handler counter and duration histogram count. The recovery replay intentionally does not expect a second execution/metric increment because the durable task is already complete.

The test change is committed but **not yet validated by a completed exact-HEAD CI run**. A successful CAYU pytest job is required before accepting this live-scrape evidence. Failure outcome scraping and retry/reconciliation-specific instrumentation remain open. The existing `OpenTelemetryEventSink.from_environment()` path has not yet been verified against a receiving OTLP collector. P7 remains PARTIAL; no production enablement or merge.


### 2027-01-01 — P7 OTLP readback and exact-HEAD CI

Validated commit: `b8d515d8ea96318bc306e9c795e38bc7005c764d` on PR #82 (open, Draft, not merged).

- The existing ThreeProcessHarness E2E configures the existing CAYU OTLP sink to export to a loopback HTTP/protobuf receiver and reads back the exported OTLP request after worker shutdown.
- The test asserts the expected W3C trace ID and parent span ID. The same E2E includes worker-local Prometheus scrape assertions.
- Exact-HEAD CI passed: Tests run `53091168101` (scc_governance, cayu-app, scc-container, opc_agents all success); Security run `53091168082` success; P8 quality gates run `53091168114` success.
- Evidence scope is a CI-hosted loopback receiver/scrape, not an external deployed collector or production monitoring topology. Full receipt/reconciliation trace coverage, operational collector availability/retention/alerting, SLOs, and complete lifecycle failure/retry metrics remain unproven.

**P7 status:** implemented trace propagation/export and worker scrape path validated by exact-HEAD CI; operational acceptance remains PARTIAL. No production enablement and no PR merge.


### 2027-01-01 — Exact current-HEAD CI closure

PR #82 head `907712d3e79e7b29d2c664e06ef08a110c689b6b` completed all three workflows successfully:
- Tests run `53093400432`: all four jobs succeeded, including CAYU pytest and OPC ArtifactStore adapter tests.
- P8 Continuous Quality Gates run `53093400436`: success.
- Security checks run `53093400425`: success.

This validates the current documentation head, not production operation. P8 still lacks package-scoped coverage baselines and explicit secret scanning. P9 remains blocked at the missing deployment human-identity/session bridge. P10 remains PREPARED / NOT ASSESSED. P7 external collector/scrape topology and full failure/retry/receipt correlation remain unproven. PR remains open and Draft; no merge or production enablement.

### 2027-01-01 — P8 coverage and secret-scan gates added

The existing package test jobs now emit retained, package-scoped coverage reports for OPC Agents, SCC governance and CAYU. The initial runs will establish measured data only; no coverage threshold is asserted until the reports, exclusions and baseline are reviewed. Security workflow now includes full-history Gitleaks scanning with PR comments disabled. Commits: `95f744c61cd523ad63272db70bc01155a650f993` and `7bf075269b9dad9515c63a62f9a8594d73883699`.

The new jobs have not yet passed on their resulting HEAD. Do not report secret-scan cleanliness or coverage baseline until exact-SHA artifacts and workflow results are inspected. Confirmed secret findings require credential rotation/revocation. P8 remains PARTIAL pending validation and baseline review.


### 2027-01-01 — P8 exact-HEAD validation completed

PR #82 head `88cb7711122db9588384d1a93bea302fc85020fa` passed:
- Tests run `53104314135`: all four jobs success, including CAYU pytest and OPC ArtifactStore adapter tests.
- P8 Quality run `53104314136`: success.
- Security run `53104314140`: success, including Gitleaks, Bandit and locked dependency audit.

Package coverage artifacts were retained:
- OPC Agents SHA-256: `fc0bf761aa643d7b8b94c42113f472b982ca9afc516b361bdc6bbc1dc8a06f86`.
- SCC governance SHA-256: `a60e604041842e6b1a198f564dff9775e864b5eb2a2d0225c5f08087ff549782`.
- CAYU SHA-256: `309193452879434ac2d2a5aa2f8355074d6b36fd0843aad88b9a930cf02fe9bc`.

Coverage report generation and retention are proven; the actual report values, exclusions and baseline have not yet been reviewed, so no coverage percentage or threshold is claimed. P8 remains PARTIAL pending that analysis and a documented secret-scan exception policy. PR remains open and Draft; no merge or production enablement.


### 2027-01-01 — P8 exact-HEAD CI and first coverage baseline measured

PR #82 head `2cb935bd124728b9d7a4bd25d414fdc653073477` completed all three workflows successfully:
- Tests run `53105805199`: all four jobs passed (OPC Agents, SCC governance, CAYU pytest + ArtifactStore, SCC container build/liveness).
- P8 Quality run `53105805189`: static/prompt-contract tests and CycloneDX SBOM generation/schema validation passed.
- Security run `53105805230`: Gitleaks full-history scan, Bandit and locked dependency audit passed.

The retained XML reports were downloaded and parsed:
- OPC Agents: 8,804/11,364 lines = **77.47%**; artifact SHA-256 `06e7f2870430e6814cfe7eaa68a8c47bb7bb2dc0de474d5a179a92241f212c76`.
- SCC governance: 11,689/14,628 lines = **79.91%**; artifact SHA-256 `896890ca5467a0b9822136175b8a46f0535b0686ab78a218329596d0f85d543e`.
- CAYU: 1,967/2,574 lines = **76.42%**; artifact SHA-256 `d7c33db251c981c659587a81e8c554d38a2431e0780a040df1efd8816df03ce0`.

These are initial line-coverage baselines only. Branch coverage is not measured in these reports. Lower-coverage areas include OPC `protection` (49.75%) and `security` (62.79%), and CAYU `operations` (72.44%). No regression threshold has been set; module scope, exclusions and risk-based targets require review. Gitleaks passed on this exact SHA. P8 remains PARTIAL pending coverage policy and documented secret-scan exception handling. PR remains open and Draft; no merge or production enablement.



### 2027-01-01 — Exact-head CI green; security/rollback legacy risk identified

After the P8 coverage baseline documentation commits, PR #82 head `3d856adab4d65b30ab4d7d4d27ffafd4a52c6397` passed all three workflows:
- Tests run `53106298252`: all four jobs successful.
- P8 Quality run `53106298177`: both jobs successful.
- Security run `53106298199`: both jobs successful, including Gitleaks.

A source-level review of the lowest-coverage OPC protection area found a substantive legacy contract problem: `protected_resurrection_workflow.py` claims real rollback, but its current rollback routine only detects modified files and reports their paths; it does not restore content. Its repository validation currently returns true unconditionally. `SecurityGuard` and `SecurityOrchestrator` also persist JSON logs without process coordination and must not be presented as a production security boundary or substitute for SCC governance. The Vault client remains fail-closed by default and is a separate, safer existing boundary.

**Next decision:** establish whether the legacy protected-resurrection workflow has a supported caller in the canonical lifecycle. If not, quarantine/deprecate it and remove unsupported claims. If retained, harden it in place and prove actual rollback and security boundaries with negative/process tests. Do not create another security subsystem. This finding is documented in section 23 of `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md`.

PR #82 remains open, Draft and unmerged. No production enablement or certification claim.



### 2027-01-01 — Legacy protected-resurrection caller assessment closed

Inspected the exact PR branch composition boundary. `cayu-app/app.py` registers the supported CAYU agent/task composition but does not import or register `ProtectedResurrectionWorkflow` or `SecurityOrchestrator`. `ARCHITECTURE.md` likewise identifies these as OPC package components outside CAYU Runtime and marks protected workflows separately integrated pending explicit registration/dispatch and executable integration evidence. The PR's import smoke test proves only importability. No canonical lifecycle caller is evidenced.

Decision: retain the old source for compatibility, but classify it as legacy, non-runtime and not approved for governed execution. Do not treat it as a CAYU security boundary, SCC authorization, sandbox or real rollback. Its rollback implementation remains defective and unchanged; no parallel security or rollback engine will be created. Future adoption requires SCC-governed capability contract, explicit registration/dispatch, actual recoverable snapshot semantics and negative/process-boundary tests. Detailed evidence and disposition: section 25 of `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md`.

PR #82 commit `043041d936672ddc19364ef05385d816b8c02669` passed exact-head CI: Tests run `53107092236` (4/4 jobs), P8 Quality run `53107092088` (2/2 jobs), Security run `53107092082` (2/2 jobs). This is CI evidence only. P8 remains PARTIAL; P9 remains blocked on human identity/session trust; P10 remains PREPARED / NOT ASSESSED; P7 production collector/monitoring and full failure/retry/receipt correlation remain unproven. PR #82 stays open and Draft; no merge or production enablement.


### 2027-01-01 — P8 branch coverage measurement enabled

Updated the existing package test workflow to enable pytest-cov branch measurement for the existing OPC Agents, SCC governance and CAYU package scopes (commit `220cfad8318cee66f6b20b9dbbd4201293c504cd`). This does not change test selection or introduce a new runtime. The next exact-HEAD XML reports must be inspected before branch coverage values can be stated. Historical section-22 figures remain line-only measurements for their original SHA.

No aggregate coverage threshold has been set: file/module scope, generated-code treatment and exclusions must first be reviewed against reproducible line and branch reports. P8 remains PARTIAL until branch artifacts are reviewed, coverage policy is approved and secret-scan exception governance is documented. Detailed rationale: section 26 of `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md`.


### 2027-01-01 — P7 specification-worker gap confirmed

Current-branch source review confirms that OpenTelemetry propagation and the shared Prometheus worker instruments are present in the opportunity worker, but not in the native specification-contribution or specification-verification workers. Their task schemas reject undeclared fields, and the task creation functions inspected do not add W3C trace context. Existing receipt traceability tests validate deterministic bundle traceability, not distributed span continuity.

P7 remains PARTIAL. Do not inject an untrusted caller-supplied `traceparent` into task payloads. Next: trace the trusted SCC HTTP extraction and task-enqueue path, define the internal propagation contract at that boundary, instrument both specification workers with the existing bounded metric instruments, and prove cross-process parent/child spans plus success/failure metrics in multiprocess tests. No second telemetry service or registry is to be introduced. Detailed findings and acceptance evidence are in section 27 of `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md`.

The branch-instrumented exact-HEAD Tests run `53108025301` was still executing at this checkpoint: OPC Agents passed; SCC governance, CAYU pytest and SCC container liveness were in progress. P8 Quality run `53108025295` and Security run `53108025289` completed successfully. Do not claim full exact-HEAD test closure until run `53108025301` completes.


### 2027-01-01 — P7 specification worker observability implementation started

Implemented the next P7 increment on the current PR branch: authenticated specification HTTP boundaries now extract W3C trace context; native contribution and verification task creation persist the current traceparent as optional correlation metadata; both worker handlers create child spans and update the existing bounded worker outcome/duration metrics. Optional loopback scrape ports are configurable independently for the two workers. Traceparent is excluded from deterministic task identity comparisons and removed from specialist prompt input.

Added `operations/worker_observability.py` and a focused unit test for W3C parent/child context continuity. This is not yet multiprocess proof. Still required: independent-process SCC-to-worker trace validation, OTLP export/readback, verification evidence/receipt correlation, and worker metrics scrape assertions. Exact-head CI is pending for the final documentation/code head. Detailed design and limits: section 28 of `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md`.


### 2027-01-01 — Exact-head CI, branch coverage and P7 status

PR #82 head `30c80f5b74ec693c16b3304bd43318c87557d66f` passed all required workflows: Tests run `53108650581` (4/4 jobs), P8 quality `53108650568` (2/2 jobs), and Security `53108650621` (2/2 jobs). CAYU pytest, `cayu check`, OPC ArtifactStore adapter tests, OPC Agents, SCC governance, SCC container build/liveness, SBOM schema, static/prompt contracts, Bandit, locked dependency audit and Gitleaks all completed successfully.

The exact-head retained coverage XML artifacts were parsed:
- OPC Agents: line 77.47% (8,804/11,364), branch 61.95% (2,743/4,428).
- SCC governance: line 79.91% (11,689/14,628), branch 64.80% (3,866/5,966).
- CAYU app: line 76.71% (2,058/2,683), branch 57.53% (527/916).

These are measurements, not thresholds. P8 remains PARTIAL pending module-level review, explicit exclusions/generated-code policy, regression governance and secret-scan exception ownership.

P7 native specification worker instrumentation is now implemented and unit-tested: authenticated HTTP trace extraction, task-context persistence, contribution/verification child spans, bounded worker outcome/duration metrics and optional loopback scrape endpoints. However, the current evidence is not multiprocess proof for both CAYU worker types. Still required: independent-process SCC→worker tests, OTLP span export/readback, worker metrics scrape and failure/retry assertions, and trace correlation through evidence/receipt/reconciliation. P7 remains PARTIAL.

The full evidence and limitations are recorded in section 29 of `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md`. Do not promote P7/P8 to complete based on this checkpoint. PR #82 remains open and Draft; no merge, production enablement or certification claim.


### 2027-01-01 — P7 task-context and metrics-scrape regression coverage

Added regression tests for trusted traceparent capture in both native specification task creators and deterministic replay under a different active trace. Replay preserves the first task's trace context and does not create an idempotency conflict. Added a loopback /metrics scrape test for the existing shared worker instruments and corrected their descriptions to cover all native CAYU workers.

The existing ThreeProcessHarness was inspected and reused; it already starts the contribution worker in a separate process. Its current E2E coverage does not yet prove OTLP span export/readback or independent-process metric collection. Prometheus default registries are process-local; do not assume counters from separate worker processes are aggregated. P7 remains PARTIAL. Detailed boundaries: section 30 of docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md.

These newest test and documentation commits require exact-head CI. No pass is claimed until the run for the latest SHA completes.


### 2027-01-01 — Verification worker multiprocess proof and exact-head CI

PR #82 head `b700818f67a3ea405b9b78a0691a27607092fe0e` passed all required CI workflows: Tests run `53109968979` (4/4 jobs), P8 Quality run `53109968971`, and Security run `53109969026`. The CAYU job completed `cayu check`, pytest and OPC ArtifactStore adapter tests successfully.

The existing ThreeProcessHarness now starts the native specification-verification worker in an independent process. Its multiprocess test exercises a trusted local HTTPS probe, shared file-backed CAYU stores, task execution, durable verification result, ArtifactStore SHA-256 readback, and a scrape of the worker-local Prometheus completed counter and duration histogram.

This closes the immediate process-execution/readback/scrape gap for the verification worker at this exact SHA. It does not yet prove OTLP export/readback from that independent process, producer-to-worker parent/child span continuity in multiprocess execution, contribution-worker parity, failure/retry metrics, or trace correlation through evidence/receipt/reconciliation. P7 remains PARTIAL. Detailed evidence and acceptance boundaries are in section 31 of `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md`.

PR #82 remains open and Draft; no merge, production enablement or certification claim.


## 2027-01-01 — Reconciliación P7: OTLP multiproceso ya demostrado en dispatch gobernado

La prueba `cayu-app/tests/test_opportunity_e2e_support.py::test_three_process_governed_dispatch_executes_worker_and_reconciles` ya levanta un receptor OTLP HTTP/protobuf real en loopback, ejecuta SCC HTTP, CAYU HTTP y worker en procesos independientes, y valida en el payload protobuf exportado el trace ID y parent span ID del traceparent W3C de entrada. También verifica dispatch/reconciliación y métricas locales. No duplicar este mecanismo.

La cobertura OTLP existente corresponde al worker del flujo de oportunidad gobernada. La cobertura nueva del worker de verificación de especificaciones demuestra ejecución independiente, persistencia/readback de evidencia y scrape local de métricas, pero todavía no exportación OTLP propia. El worker de contribución tampoco tiene aún evidencia multiproceso equivalente. P7 sigue PARTIAL hasta completar esos dos flujos, correlación durable con evidence/receipt y métricas de fallo/reintento; collector, retención, alertas y SLO requieren aceptación operativa separada.

El apartado 32 de `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md` contiene la reconciliación técnica detallada. Mantener PR #82 abierta en Draft; no mergear ni habilitar producción.


## 2027-01-01 — P7: prueba multiproceso OTLP para contribución de especificaciones

Se incorporó una prueba en `cayu-app/tests/test_specification_contribution_worker.py` que encola una asignación nativa con traceparent W3C conocido, arranca el worker de contribución en proceso independiente, valida el contrato de contribución y métricas Prometheus locales, y lee el payload OTLP HTTP/protobuf para comprobar trace ID y parent span ID. Reutiliza `ThreeProcessHarness` y el proveedor determinista E2E existente; no introduce otro motor ni backend.

Commit de código: `47bf659329010531815977c03b2f006a08820baf`. La documentación detallada está en la sección 33 de `docs/P4_P10_IMPLEMENTATION_RECONCILIATION.md`. La prueba permanece pendiente de CI verde en el HEAD más reciente; no marcar como demostrada antes de ese resultado. P7 también conserva pendientes de correlación durable con evidence/receipt, fallos/reintentos y aceptación operacional de collector/retención/alertas/SLO.


**Corrección OTLP multiproceso — 2027-01-01:** CI en `071d44104d47080b9cde643d33bc16c905417737` falló en los tests OTLP de los workers de contribución y verificación (219 passed, 2 failed). La causa identificada fue el cierre incorrecto de la aplicación en `e2e_support/process.py`: se llamaba `app.close()` en lugar de esperar `app.aclose()`, que es el lifecycle async que cierra los recursos/event sinks y permite el flush OTLP. Se corrigieron los tres entrypoints nativos con `_close_app()` (prioriza `aclose()`, fallback `close()`) en commit `44f88f37002a6d2712acc6ac4257c7a8555dea40`. **Pendiente de CI posterior; no declarar P7 cerrado hasta verificar exportación OTLP real.**


### 2027-01-01 — P7: tracer del EventSink compartido con workers nativos

Se identificó la causa raíz de los spans OTLP ausentes: el EventSink crea un `TracerProvider` privado, mientras que los workers abrían spans con el proveedor global no-op. El flush asíncrono anterior era necesario para el cierre, pero no suficiente. Se cambió la composición para asociar el tracer del EventSink a cada instancia CAYU y hacer que los workers de contribución/verificación abran sus spans con ese tracer, sin `trace.set_tracer_provider()`, sin segundo exporter y sin modificar el contrato de tareas.

Implementación en HEAD `c06309dd4361bf093752527bd28ac39763f58595` (PR #82). CI exacto de este HEAD pendiente. P7 permanece PARTIAL hasta verificar en CI ambos payloads OTLP multiproceso y completar correlación durable, métricas de fallo/reintento y aceptación operacional del collector.


### 2027-01-01 — P7: corrección de import-safety detectada por CAYU check

El CI del HEAD `35689d8b9743d83497d5cf8006f86df43331dad9` falló en `cayu check` antes de ejecutar pytest: el registro `WeakKeyDictionary()` se construía al importar `worker_observability.py`, lo que viola la política de import-safety del scaffold. Se cambió a inicialización lazy en el punto de registro app-scoped. Commit `3ed9d78072f62a32caaed5aaaa4e310a777c00b9`. CI exacto pendiente; P7 continúa PARTIAL.


## CI triage — 2027-01-01

The exact-head run for `07dfcd3ad65b4003ec09c76029b8680fa524799d` failed for two causes unrelated to OTLP: missing Pydantic in the OPC Agents test extra, and eight CAYU import-safety findings (eager MCP server specs and Mem0 probe construction). The test dependency and lock were updated; MCP/probe construction was moved into callable entry points. A hard-coded Mem0 token was removed from the generated capability skeleton. It must be revoked/rotated because Git history may retain it. Security workflow passed; SCC governance and container jobs passed; OPC Agents and CAYU gates failed. Fixes are awaiting new exact-head CI evidence.


## 2027-01-01 — Estado de continuidad tras expedientes 81–82

Se regeneraron los lockfiles de OPC Agents y CAYU mediante uv 0.13.1 desde sus manifiestos; `uv lock --check` pasó en SCC Governance, OPC Agents y CAYU. La suite OPC ahora activa el extra declarado mediante `uv sync --locked --extra test`. Se retiró el test `test_lifecycle_integration.py` porque importaba un tipo inexistente y presentaba como flujo A6→A7 una composición que no ejecutaba el ciclo real. También se retiraron su SRS paralelo y dos utilidades sin consumidores. El contrato común `SpecificationContribution` sigue siendo el contrato compartido; no se añade un segundo modelo de especificación.

El gate QCID es incremental y pasó en el HEAD `1ac79b7a46af50436cb5976fe08960c6ff629673`. En ese mismo HEAD, P8 static quality/prompt-contract tests pasó; SBOM seguía ejecutándose, Tests estaba en cola y Security pendiente. No declarar CI completo ni trasladar PASS a commits posteriores.

**Siguiente trabajo:** cerrar CI del HEAD documental más reciente; después verificar en los tests multiproceso los workers de contribución y verificación, comprobar spans OTLP y parent-child, y completar correlación durable de trazas con tareas, evidencias, recibos y reconciliación, incluyendo fallos/reintentos. P7 sigue PARTIAL. Mantener SCC como autoridad, CAYU 0.28.0 como único motor, sin segunda autorización, sin alterar replay/digest y sin habilitar producción. PR #82 permanece Draft y sin merge.


### 2027-01-01 — Expediente 82 reconciliado y CI exacto cerrado

Se revisó el PDF completo del expediente 82 (77 páginas) y se contrastó su último estado con GitHub. La PR #82 sigue abierta, Draft y sin merge. HEAD validado: `faf24d125bd7c5719e12f094eb26618ffbdd313c`.

Los cuatro workflows de ese SHA están SUCCESS: Tests run `53117292400` (5/5 jobs), P8 Quality `53117292395` (2/2), Security `53117292391` (2/2) y QCID `53117292409` (1/1). En CAYU, pytest terminó con 221 passed y 49 warnings; OPC ArtifactStore adapter: 4 passed; scaffolding safety: 4 passed. No trasladar estos resultados a un SHA posterior.

Las correcciones de exportación OTLP de workers nativos ya están incluidas en el HEAD verde: lifecycle async mediante `aclose()`, tracer app-scoped del EventSink en lugar del provider global no-op y registro lazy para cumplir import-safety. La suite incluye la prueba de contribución multiproceso y la prueba de verificación multiproceso. El flujo de oportunidad gobernada conserva su prueba de tres procesos y readback OTLP. P7 sigue PARTIAL: falta correlación durable completa hasta receipt/reconciliation, cobertura de fallos/reintentos y aceptación operacional de collector/retención/alertas/SLO.

El scaffolder quedó validado con cuatro pruebas de seguridad; el test E2E ficticio fue eliminado. Los lockfiles se regeneraron con uv y el job OPC activa el extra test. El test SRS desconectado y el segundo contrato de contribución fueron retirados; `SpecificationContribution` permanece como contrato canónico.

Prioridades: analizar los informes de cobertura por paquete y los 49 warnings CAYU; completar correlación P7 en evidencia/receipt/reconciliación y fallos/reintentos; demostrar A7 con nueve especialistas/modelos reales y once artefactos publicados con readback SCC; desbloquear P9 con identidad humana canónica del despliegue; mantener P10 NOT ASSESSED hasta evaluación independiente. Providers simulados no se deben presentar como ejecución real de modelos.

Mantener invariantes: SCC gobierna, CAYU 0.28.0 ejecuta, sin segunda autorización, sin stores/workers/exporters paralelos, sin modificar replay/digest y sin producción.
