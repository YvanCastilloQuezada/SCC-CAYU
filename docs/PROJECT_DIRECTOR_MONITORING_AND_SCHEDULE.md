# Supervisión y cronograma del Project Director

Fecha: 2026-12-25  
Estado: Project Director integrado con asignaciones autorizadas, cronograma versionado, registros de inteligencia y supervisión project-bound; ver matriz de estado actualizada al final.

## Responsabilidad

Project Director dirige el proyecto, descompone objetivos en tareas, ordena dependencias, supervisa el estado y propone replanificaciones. No ejecuta especialistas ni sustituye la autoridad SCC. Agent Director/Selector propone especialistas; Prompt Director prepara encargos; CAYU ejecuta tareas autorizadas; QCID verifica evidencia y calidad; SCC conserva los gates.

## Base existente reutilizada

- `ProjectDirectorStore`: objetivos y revisiones inmutables de planes.
- `DependencyPlanner`: validación de DAG y cálculo de olas de ejecución.
- `SQLiteStore`: estado canónico de tareas y operaciones.
- `cayu_event_projection`: observaciones CAYU correlacionadas por proyecto y tarea.

## Nuevo contrato

Módulo: `packages/scc_governance/src/scc_core/project_monitoring.py`

`ProjectMonitoringService.plan_snapshot(plan_id)` compone una vista de solo lectura con:
- plan/revisión y tareas en orden persistido;
- dependencias y estado actual de cada dependencia;
- estado de tarea y última operación SCC;
- cantidad de observaciones CAYU proyectadas;
- estado de supervisión derivado sin mutar tareas ni planes.

Estados de supervisión: estado terminal de tarea, BLOCKED, estado de operación en curso/espera, READY o WAITING_DEPENDENCY.

## Límites deliberados

La auditoría del esquema actual confirmó que `plan_tasks` solo enlaza plan, task y prioridad. No persiste `agent_id`, versión de especialista, manifiesto/Prompt Director, fechas planificadas ni fechas reales. Por tanto:
- `agent_assignment_status=UNASSIGNED when the assignment store is connected; UNMODELED only when that integration is absent` se devuelve explícitamente;
- `schedule_status=NOT_SCHEDULED` se devuelve explícitamente;
- no se inventan fechas, duración ni identidad de agente a partir de operaciones;
- las observaciones CAYU no prueban por sí solas quién ejecutó la tarea ni que el entregable haya sido aceptado;
- no se despacha, reasigna, reprograma ni avanza ningún gate.

El Copilot project-bound expone el contrato de solo lectura `scc.project_plan_monitoring`; valida que el plan pertenezca al proyecto de la sesión. Esta proyección es una base verificable para el cockpit, no un Gantt completo. La siguiente evolución requiere contratos SCC gobernados para asignación exacta de especialista/versión/digest y programación con zona horaria, hitos y revisiones; luego deberá enlazarse con autorización y despacho existentes.

## Pruebas añadidas

`packages/scc_governance/tests/test_project_monitoring.py`

- disponibilidad por dependencias;
- estado no mutante;
- exposición explícita de asignación no modelada y cronograma no programado;
- rechazo de plan inexistente.
- exposición al Copilot con ámbito de proyecto y rechazo de un plan de otro proyecto (`test_qcid_copilot_integration.py`).

Comando:
```bash
cd packages/scc_governance
python -m pytest -q tests/test_project_monitoring.py tests/test_scc_project_director.py
```

Las pruebas están añadidas, no ejecutadas en este cambio. No se declara PASS, E2E, CI, Actions ni despliegue.


## Vinculación OPC de especialista con tarea canónica — 2026-12-25

La auditoría del Agent Director encontró que `compile_prompt()` ya produce un `AgentAssignment` y un `PromptManifest` con digest, pero su `task_id` anterior era sintético (`task:{request_id}:{agent_id}`). Ese identificador no puede usarse como FK ni como identidad de una tarea SCC/CAYU.

Se corrigió el contrato de `AgentAssignment`:
- `compile_prompt(..., task_id=...)` acepta el identificador canónico de tarea SCC y lo conserva literalmente.
- El assignment incorpora `prompt_manifest_digest_sha256` y `catalog_version`, además del `prompt_manifest_id`.
- El test de Agent Director verifica igualdad exacta entre tarea canónica, digest del manifiesto y versión de catálogo.
- Se mantiene compatibilidad de llamadas existentes sin `task_id`, que continúan generando el identificador sintético heredado. Ese fallback es únicamente para compatibilidad y **no es apto para despacho gobernado**; los flujos SCC/CAYU deben pasar siempre el `task_id` real de la tarea incluida en la revisión de plan.

Límite: esto fortalece la identidad del artefacto OPC, pero no crea todavía una asignación aprobada por SCC ni autoriza ejecución. El registro SCC debe enlazar, en una misma operación transaccional, proyecto, revisión de plan, tarea canónica, especialista/catalog version, Prompt Manifest ID/digest y autorización SCC. El principal SCC que autoriza no se debe confundir con el especialista ni con el worker/runtime executor CAYU.

Prueba añadida/actualizada: `packages/opc_agents/tests/test_agent_director.py::test_compile_creates_digest_bound_manifest_and_assignment`. No ejecutada en este entorno.


## Registro SCC de asignación autorizada de especialista — 2026-12-25

Se incorpora `scc_core.specialist_assignments.SpecialistAssignmentStore` como registro aditivo y append-only. No reemplaza Agent Director, Prompt Director, ExecutionGovernanceStore ni los registros de tareas/planes.

### Contrato persistido

Cada asignación queda ligada a una autorización SCC existente y a su ámbito exacto:
- `project_id`, `plan_id`, `task_id`;
- `authorization_id` y `authorizing_principal_id`;
- `specialist_agent_id`, `catalog_version`;
- `prompt_manifest_id`, `prompt_manifest_digest_sha256`;
- `context_digest_sha256`, `policy_ref`, `tools_ref`;
- `assigned_at`.

La escritura `approve_assignment()` es transaccional (`BEGIN IMMEDIATE`) y exige una autorización vigente, no revocada y con decisión `ALLOW`. La FK compuesta obliga a que la autorización, proyecto, plan y tarea sean exactamente los mismos. Cada autorización solo puede respaldar una asignación. Repetir exactamente la misma solicitud devuelve el registro existente; intentar cambiar especialista o artefactos bajo esa autorización produce conflicto. Triggers impiden UPDATE y DELETE.

### Fronteras de identidad y autoridad

- Agent Director recomienda/identifica especialista y genera el artefacto de asignación.
- Prompt Director/Agent Director aporta el Prompt Manifest y sus digests.
- SCC conserva la decisión de autorización y registra la asignación gobernada.
- El principal que autoriza no se convierte en el especialista.
- El worker SCC que reclama el dispatch no se convierte en el especialista.
- El executor CAYU autenticado no se deduce del assignment ni del evento.
- Registrar la asignación no inicia dispatch, no activa un worker y no declara el trabajo completado.

### Pruebas incorporadas (pendientes de ejecución)

`packages/scc_governance/tests/test_scc_specialist_assignments.py` cubre autorización ALLOW/denegada/expirada, enlace de proyecto-plan-tarea y principal, replay idempotente, conflicto de re-asignación, formato de digest y protección append-only. No se declara PASS hasta ejecutar el suite en el entorno del repositorio.


## Ampliación integral del Project Director — contratos básicos

Fecha: 2026-12-25  
Estado: contratos de dominio básicos incorporados; persistencia y automatización de varias capacidades quedan deliberadamente para la fase de endurecimiento.

### Modelo de responsabilidad

Project Director es el sistema de dirección, planificación, supervisión y optimización del proyecto. No es solamente un Gantt. Mantiene el modelo lógico del trabajo y produce recomendaciones fundamentadas. SCC conserva autoridad, presupuesto, políticas, autorizaciones y gates. Agent Director selecciona especialistas; Prompt Director prepara encargos; CAYU ejecuta tareas autorizadas; QCID verifica evidencia y calidad; Copilot presenta y coordina capacidades.

### Contrato base incorporado

Módulo: `packages/scc_governance/src/scc_core/project_director_contracts.py`

Incluye contratos inmutables de:
- `ScheduleEntry`, `ScheduleRevision`, `TaskActuals`, `ScheduleVariance`: programación por tarea, revisiones, fechas reales y desviaciones.
- `ResourceDemand`, `ResourceCapacity`: demanda y capacidad de especialistas/recursos computacionales.
- `RiskRecord`: probabilidad, impacto, puntuación, mitigación y evidencia.
- `Recommendation`: problema, evidencias, alternativas, acción propuesta, impacto esperado, riesgo, confianza, supuestos y estado de aprobación.
- `Scenario`: escenarios comparables de tiempo, costo, riesgo y restricciones de calidad.
- `ArchitectureDecision`: decisiones arquitectónicas, alternativas, consecuencias y evidencia.
- `IntegrationCheckpoint`: componentes, contratos, pruebas, evidencias y aceptación SCC.
- `TechnicalDebtItem`: impacto, costo de remediación y priorización inicial.
- `LessonRecord`: observación, causa raíz, prevención y reutilización.
- `PortfolioProject`: prioridad estratégica, valor, riesgo y dependencias entre proyectos.
- `ProjectControlSnapshot`: resumen común para supervisión ejecutiva.

Funciones básicas:
- Validación de zona horaria ISO-8601 y rangos temporales.
- Validación de pertenencia de tareas al plan y rechazo de entradas duplicadas.
- Cálculo de desviaciones solo cuando los actuals están marcados VERIFIED y contienen referencia de evidencia.
- Validación de recomendaciones: confianza entre 0 y 1, problema/acción y evidencia obligatoria.
- Puntuación inicial de riesgo y priorización de deuda/portafolio.

### Ubicación funcional

| Capacidad | Dueño del contrato | Integración prevista |
|---|---|---|
| Objetivos, EDT y revisiones de plan | ProjectDirectorStore | SCC |
| Dependencias, olas y tareas listas | DependencyPlanner | Project Director |
| Asignaciones autorizadas | SpecialistAssignmentStore | Agent Director + SCC |
| Cronograma y Gantt | ScheduleRevision | Project Director; persistencia por endurecer |
| Recursos y carga | ResourceDemand / ResourceCapacity | Agent Director + runtime/IA-LAB como fuentes |
| Riesgos y mitigaciones | RiskRecord | Project Director + QCID |
| Recomendaciones y escenarios | Recommendation / Scenario | Project Director; aprobación SCC cuando afecte autoridad |
| Decisiones arquitectónicas | ArchitectureDecision | Project Director + especialistas |
| Integración y aceptación | IntegrationCheckpoint | CAYU aporta resultados; QCID verifica; SCC acepta |
| Deuda técnica | TechnicalDebtItem | especialistas técnicos + QCID |
| Lecciones y conocimiento | LessonRecord | Project Memory/Memory Manager |
| Portafolio | PortfolioProject | SCC governance |

### Reglas de integridad

1. Una vista Gantt, Kanban o de portafolio debe proyectarse desde contratos y registros canónicos, nunca mantener copias divergentes de tareas.
2. Los planes publicados y sus cronogramas publicados son inmutables; los cambios producen una nueva revisión enlazada a la anterior.
3. Fechas reales solo se calculan a partir de registros durables y evidencia verificada. Mensajes de agentes y eventos no correlacionados no prueban inicio ni finalización.
4. Capacidad declarada no equivale a disponibilidad real; cada medida debe incluir instante y fuente.
5. Una recomendación no es una autorización. Ninguna recomendación cambia plan, asignación, presupuesto, permiso, gate o dispatch por sí misma.
6. El paralelismo solo se propone si la dependencia técnica y el aislamiento de cambios lo permiten.
7. Las decisiones arquitectónicas, deuda e integración requieren referencias de evidencia y trazabilidad.
8. Las métricas de modelo/token/GPU deben proceder de telemetría disponible y no de estimaciones presentadas como consumo real.
9. La predicción de retrasos queda deshabilitada conceptualmente hasta acumular historial suficiente y evaluar calibración.
10. La priorización básica es heurística y explicable; no es un optimizador matemático de recursos ni una predicción validada.

### Pruebas añadidas

Archivo: `packages/scc_governance/tests/test_project_director_contracts.py`

Cubre:
- zona horaria y rango de programación;
- pertenencia al plan y duplicidad de tareas programadas;
- rechazo de actuals no verificados y cálculo con evidencia verificada;
- evidencia/confianza en recomendaciones;
- validación y puntuación inicial de riesgos y deuda.

Comando de validación:
```bash
cd packages/scc_governance
python -m pytest -q tests/test_project_director_contracts.py tests/test_project_monitoring.py tests/test_scc_specialist_assignments.py
```

No se ejecutaron pruebas en este cambio. No se declara PASS, CI, Actions, E2E ni producción.

### Límites explícitos para la siguiente fase

Los contratos anteriores son modelos de dominio y validadores básicos, no una afirmación de que todos los módulos ya tienen persistencia, API, UI o automatización. En particular:
- ScheduleRevision aún requiere almacenamiento transaccional append-only, vínculo a plan publicado y versionado.
- TaskActuals debe alimentarse desde timestamps de despacho/reconciliación verificables; no desde mensajes.
- ResourceDemand/Capacity necesita fuentes reales y una política de ventanas de disponibilidad.
- Riesgos, decisiones, deuda, lecciones y recomendaciones requieren repositorios/eventos canónicos y ACL de proyecto antes de habilitar escrituras.
- Scenario necesita simulación reproducible; las estimaciones deben distinguirse de resultados reales.
- Portfolio debe reutilizar el registro de proyectos SCC, no crear otro catálogo.
- La integración con cockpit y herramientas Copilot debe exponer lecturas project-bound; las mutaciones requieren contratos y autorizaciones SCC.
- No se creó un motor alternativo de ejecución ni un segundo sistema de tareas.



### Integración de asignaciones en supervisión — 2026-12-25

- `ProjectMonitoringService` acepta el `SpecialistAssignmentStore` y consulta la asignación por el ámbito exacto proyecto/plan/tarea.
- El snapshot muestra especialista, assignment ID, autorización, catálogo y Prompt Manifest/digest. La asignación autorizada no se presenta como prueba de ejecución ni como identidad del executor CAYU.
- SCC Copilot construye el store sobre la misma base SQLite canónica y lo inyecta en la proyección de monitorización. La lectura sigue siendo project-bound y read-only.
- La ausencia de asignación se representa como `UNASSIGNED`, no como una identidad inventada.
- Se actualizó el test de monitorización para reflejar el estado explícito. No se ejecutó pytest.


## Persistencia funcional básica — cronograma y registros de dirección — 2026-12-25

### Cronograma versionado

Nuevo módulo: `scc_core.project_schedule.ProjectScheduleStore`.

- Persiste revisiones en la misma base SQLite canónica SCC.
- Exige que el plan exista, pertenezca al proyecto y esté publicado.
- Exige que cada tarea programada pertenezca al plan; valida duplicados, intervalos y timestamps con zona horaria.
- Soporta revisiones DRAFT/PUBLISHED, publicación idempotente y vínculo `supersedes_schedule_id` para replanificación.
- Las revisiones publicadas no se pueden actualizar ni borrar mediante triggers SQLite.
- ProjectMonitoringService lee la última revisión publicada y presenta fechas planificadas por tarea.
- Copilot obtiene esta información por `scc.project_plan_monitoring`; no se añade una base de datos de Gantt separada.

### Registros de inteligencia del proyecto

Nuevo módulo: `scc_core.project_director_records.ProjectDirectorRecordStore`.

Registra de forma append-only, con versión y referencias de evidencia:
- RISK
- RECOMMENDATION
- SCENARIO
- ARCHITECTURE_DECISION
- INTEGRATION_CHECKPOINT
- TECHNICAL_DEBT
- LESSON
- RESOURCE_DEMAND
- RESOURCE_CAPACITY

Cada registro pertenece a un proyecto SCC; cuando incluye plan, se valida que el plan pertenezca al mismo proyecto. Las nuevas versiones enlazan el registro anterior mediante `supersedes_record_id`. Las recomendaciones requieren problema, acción propuesta, confianza válida y referencias de evidencia. Un registro no autoriza ejecución ni sustituye la decisión SCC.

La supervisión incorpora contadores y lista de registros del plan. Copilot expone `scc.project_director_records` con aislamiento por proyecto.

### Ruta crítica y capacidad

Se incorporan `calculate_critical_path` y `check_resource_capacity` en `project_director_contracts.py`.

- CPM determinista sobre un DAG de tareas y duraciones estimadas.
- Calcula inicio/fin temprano, inicio/fin tardío, holgura y tareas críticas.
- Rechaza IDs duplicados, duraciones inválidas, dependencias desconocidas y ciclos.
- Compara demanda con capacidad declarada y devuelve WITHIN_CAPACITY, OVER_CAPACITY, NO_CAPACITY o ZERO_DEMAND.

Estas funciones son deterministas y explicables. No son todavía un optimizador multi-recurso con calendario, turnos, dependencias de skills, costos de GPU ni asignación automática. Las duraciones siguen siendo estimaciones de entrada.

### Actuals y verificación

El modelo mantiene `actual_start` y `actual_finish` como null en la supervisión actual. El esquema durable de dispatch existente no ofrece timestamps separados y autenticados de inicio/fin de CAYU que permitan probar esos hitos. No se reutiliza `updated_at` como sustituto. La desviación se calcula únicamente cuando se aporta una fuente verificable y su referencia de evidencia.

### Pruebas añadidas

- `tests/test_project_schedule.py`: creación/publicación, pertenencia al plan/proyecto, timezone, revisión enlazada e inmutabilidad.
- `tests/test_project_director_records.py`: persistencia, alcance, evidencia de recomendaciones, versionado e inmutabilidad.
- Actualización de `tests/test_project_director_contracts.py`: CPM, ciclos y capacidad.
- Actualización de `tests/test_project_monitoring.py`: lectura de cronograma y ausencia de actuals fabricados.

Comando local previsto:
```bash
cd packages/scc_governance
python -m pytest -q \
  tests/test_project_director_contracts.py \
  tests/test_project_schedule.py \
  tests/test_project_director_records.py \
  tests/test_project_monitoring.py \
  tests/test_scc_specialist_assignments.py \
  tests/test_qcid_copilot_integration.py
```

No se han ejecutado estas pruebas. No se declara PASS ni E2E.

### Estado de integración

- ProjectScheduleStore está conectado a ProjectMonitoringService y SCC Copilot.
- ProjectDirectorRecordStore está conectado al snapshot y a la herramienta project-bound `scc.project_director_records`.
- Los contratos de escenarios, arquitectura, integración, deuda y lecciones ahora tienen un almacén append-only básico; no existe aún evaluación automática ni workflow de aprobación para cada tipo.
- Portafolio sigue usando el catálogo canónico de proyectos SCC; no se crea un catálogo duplicado.
- El cockpit visual/Gantt/Kanban no se ha modificado en esta fase; Copilot ya puede consultar la proyección canónica.


## Estado actualizado de implementación — 2026-12-25

La descripción inicial de este documento quedó desactualizada después de incorporar asignaciones, cronogramas y registros persistentes. La situación vigente es la siguiente.

### Project Director como sistema inteligente de dirección y optimización

El alcance funcional aprobado ya está distribuido en los componentes canónicos SCC-CAYU. No debe reconstruirse como una segunda plataforma ni concentrarse artificialmente en un único archivo:

| Función de dirección | Implementación canónica | Estado verificable |
|---|---|---|
| Dirección estratégica | ProjectDirectorStore: objetivos, alcance de plan y revisiones; Project Intake/Route A-B | Base persistente de objetivos y planes; criterios estratégicos se formalizan en objetivos, tareas y registros |
| Planificación inteligente | DependencyPlanner, plan revisions, CPM, ScheduleStore | DAG, dependencias/olas, revisiones de plan, CPM y cronograma versionado |
| Dirección de especialistas | OPC Agent Director/Selector, Prompt Director, SpecialistAssignmentStore | Manifiestos y asignación SCC persistida con autorización exacta, catálogo y digest |
| Coordinación de ejecución | SCC governed dispatch + CAYU runtime + event reconciler | Despacho gobernado y lectura/reconciliación de eventos; no significa automatización continua ni E2E validado |
| Supervisión y control | ProjectMonitoringService + SQLiteStore + event projection | Proyección por tarea, dependencias, operación, asignación y programación; lectura sin mutación |
| Optimización y recomendaciones | CPM, ResourceCapacityCheck, ProjectDirectorRecordStore | Ruta crítica, sobrecapacidad y recomendaciones registrables con evidencia; no es un solver multi-recurso |
| Calidad y riesgos | QCID/QualityDirectorStore + ProjectDirectorRecordStore | Hallazgos, verificación, gates recomendados, riesgos, mitigaciones y evidencia |
| Mejora continua | QCID ImprovementProposal + ProjectDirectorRecordStore LESSON | Propuestas de mejora y lecciones persistentes; aprobación/medición de impacto sigue bajo gobierno SCC |
| Replanificación y continuidad | Plan revisions, schedule revisions, supersedes links, project memory | Revisión versionada y continuidad documental; toda replanificación operativa conserva autorización SCC |

### Distinción de responsabilidades

Project Director no sustituye a los componentes que ejecutan sus funciones especializadas:
- Agent Director selecciona especialistas; Prompt Director compila encargos/manifiestos.
- SCC registra la asignación autorizada y mantiene la autoridad de permisos.
- CAYU coordina y ejecuta tareas; SCC no simula ser el worker CAYU.
- QCID evalúa calidad y evidencia; su recomendación no es aceptación automática.
- Copilot ofrece interacción y lectura coordinada; no es una segunda autoridad ni ejecutor.
- Memory Manager conserva y recupera contexto.
- SCC decide autorizaciones, gates, presupuesto y aceptación.

### Estado de integración en este HEAD

1. El snapshot Project Director ahora integra el registro de asignaciones, la última revisión de cronograma publicada y los registros de inteligencia del proyecto.
2. Copilot inicializa los stores en la base SCC canónica y expone lectura project-bound para el snapshot y los registros.
3. El filtro de registros de un plan incluye tanto registros ligados a ese plan como registros de ámbito general del proyecto.
4. Se mantienen vacíos explícitos donde no existe evidencia suficiente: timestamps reales autenticados de CAYU, disponibilidad dinámica real de especialistas/modelos/GPU y aprobación automática de propuestas.
5. Las pruebas nuevas siguen sin ejecución acreditada en este entorno; no se declara PASS.

No se crea un nuevo Project Director paralelo. La integración consolida los módulos existentes y completa las proyecciones/persistencia faltantes detectadas durante la auditoría.


## Auditoría de vistas de gestión y control solicitadas — 2026-12-25

Se inspeccionó el árbol completo del repositorio en el HEAD de PR #51, incluyendo `cayu-app/web/src`, los módulos SCC y los contratos de Project Director. No se encontró una aplicación frontend de cockpit SCC ni componentes de Gantt, Kanban, WBS jerárquica, red de dependencias, tablero ejecutivo o tendencias QCID. La interfaz web presente pertenece a CAYU y muestra el runtime/overview de CAYU; no se debe convertirla en la consola de gobierno SCC ni mezclar responsabilidades.

### Matriz de auditoría

| Capacidad solicitada | Evidencia que sí existe | Resultado |
|---|---|---|
| Gantt | `ProjectScheduleStore` persiste revisiones y fechas planificadas; `plan_snapshot` devuelve planned_start/finish | Datos backend disponibles; vista Gantt no implementada |
| EDT/WBS | `ProjectDirectorStore` persiste planes y tareas ordenadas | Descomposición plana de tareas; jerarquía WBS padre/hijo, códigos EDT y paquetes de trabajo no acreditados |
| Kanban | Estados canónicos de tareas y estado de supervisión en snapshot | Datos de estado disponibles; tablero/columnas/drag-and-drop no implementados |
| Red de dependencias | `PlannedTask.depends_on`, DependencyPlanner y CPM | Grafo lógico y cálculo de ruta crítica presentes; visualización de red no implementada |
| Capacidad y recursos | Contratos ResourceDemand/ResourceCapacity y `check_resource_capacity` | Comparación básica demanda-capacidad; asignación/optimización multiproyecto con calendarios, habilidades y turnos no implementada |
| Riesgos | ProjectDirectorRecordStore admite RISK; QCID admite hallazgos y mitigaciones | Persistencia presente; panel de riesgo, matriz probabilidad-impacto y tendencias no implementados |
| Tablero ejecutivo e indicadores | Snapshot por plan incluye contadores de tareas, asignaciones, programación y registros | Indicadores de un plan disponibles; dashboard ejecutivo de portafolio con KPIs agregados, semáforos y tendencias no implementado |
| Registro de decisiones | Tipo ARCHITECTURE_DECISION persistido como registro versionado | Registro básico presente; vista/flujo de decisión y filtros no implementados |
| Calidad, tendencias y evidencias | QCID persiste evaluaciones, hallazgos, verificaciones y propuestas; observaciones CAYU se proyectan | Evidencia y lecturas presentes; vista consolidada de calidad, series temporales y tendencias no implementada |

### Decisión de arquitectura

No se implementa ninguna de estas vistas dentro de `cayu-app/web`: esa interfaz es de CAYU y su modificación para administrar SCC mezclaría gobierno con runtime. Tampoco se declara que la existencia de datos backend equivalga a una vista funcional.

La implementación pendiente debe ser un frontend de cockpit SCC separado, consumiendo contratos read-only de SCC. El primer incremento debe incluir:
1. EDT/WBS jerárquica con IDs estables y enlaces a tareas SCC existentes (sin duplicar tareas).
2. Kanban como proyección de estados canónicos, sin cambiar estado mediante drag-and-drop hasta definir comandos gobernados.
3. Gantt basado exclusivamente en revisiones publicadas de `ProjectScheduleStore`; actuals ausentes se muestran como no disponibles.
4. Red de dependencias derivada de `depends_on` y CPM.
5. Dashboard ejecutivo de portafolio con indicadores calculados desde fuentes SCC canónicas, fecha de corte y procedencia.
6. Vistas de capacidad/recursos, riesgos, decisiones y QCID con referencias a evidencias, historial y tendencia solo cuando existan muestras temporales suficientes.

La UI no puede inferir datos, aceptar entregables, cambiar gates, reasignar especialistas, aprobar riesgos ni disparar ejecuciones. Toda mutación futura debe invocar comandos SCC autorizados. Hasta que el frontend SCC exista, estas vistas se clasifican como **no implementadas**, aunque parte de sus datos y contratos backend sí existan.



## Capacidades de ingeniería, integración, deuda, optimización y aprendizaje — 2026-12-25

Esta sección actualiza la matriz anterior y prevalece cuando exista una diferencia de estado. Se reutilizan los registros y contratos canónicos existentes; no se crea otro almacén de tareas, deuda, integración ni memoria.

### Componentes y responsabilidades

| Capacidad | Componente dueño | Conexión realizada | Alcance actual y límite |
|---|---|---|---|
| Ingeniería de dependencias | `ProjectDirectorStore`, `DependencyPlanner`, `ProjectControlViewService` | Grafo, dependencias, WBS, CPM y lectura de red de dependencias desde el plan canónico | Detecta cuello de botella y tareas independientes; no cambia dependencias ni replanifica automáticamente |
| Gestión de integración | `ProjectDirectorRecordStore` (`INTEGRATION_CHECKPOINT`) + QCID + SCC | Motor revisa pruebas requeridas, evidencia y aceptación declarada; emite brecha de integración | No declara aceptación; QCID verifica y SCC conserva la decisión |
| Gestión de deuda técnica | `ProjectDirectorRecordStore` (`TECHNICAL_DEBT`) + Project Director | Priorización básica por impacto/costo de remediación y referencias al registro | No cierra deuda ni altera backlog; remediación requiere planificación y gobierno |
| Optimización de modelos y recursos | `ProjectRecommendationEngine`, `ProjectControlViewService`, `RESOURCE_DEMAND`/`RESOURCE_CAPACITY` y telemetría CAYU | Detecta presión de capacidad; lee tokens/latencia/memoria GPU/modelo solo cuando el evento aporta métricas explícitas | No cambia modelo ni configuración GPU; una sustitución exige benchmark comparable de calidad, latencia, memoria y costo |
| Aprendizaje del rendimiento | `ProjectDirectorRecordStore` (`LESSON`) + Project Memory/Memory Manager + QCID | Detecta lecciones y causas raíz repetidas; propone reutilizarlas en planificación y Prompt Director | No entrena ni ajusta modelos automáticamente; las lecciones deben tener evidencia y validación |

### Motor de recomendaciones y conexión Copilot

Módulo: `packages/scc_governance/src/scc_core/project_recommendations.py`.

El motor determinista de solo lectura ahora incluye señales para:
- dependencia bloqueante y trabajo independiente;
- saturación aproximada por cantidad de asignaciones activas;
- posible trabajo equivalente;
- pruebas planificadas al final;
- consumo de tokens con telemetría explícita;
- entregables sin evidencia de artefacto;
- dependencia externa sin riesgo correlacionado;
- checkpoint de integración sin pruebas/evidencia verificadas y aceptación SCC;
- deuda técnica abierta priorizada por impacto/costo;
- presión de capacidad de recursos;
- métricas explícitas de modelo para evaluación de eficiencia;
- lecciones registradas y causas raíz repetidas.

Conexiones:
- API: `GET /v1/plan-revisions/{plan_id}/recommendations`.
- SCC Copilot project-bound: `scc.project_recommendations(project_id, plan_id, token_warning_threshold)`.
- Copilot valida que el plan pertenece al proyecto de la sesión.
- Registros de deuda, integración, capacidad y lecciones se leen desde `ProjectDirectorRecordStore`; no se crean registros duplicados.
- Las propuestas no autorizan dispatch, reasignación, cambios de plan, selección de modelo, presupuesto ni gates.

### Evidencia de código y pruebas

- `packages/scc_governance/src/scc_core/project_recommendations.py`
- `packages/scc_governance/src/scc_core/copilot.py`
- `packages/scc_governance/tests/test_project_recommendations.py`

Se añadieron pruebas para detectar checkpoint de integración incompleto, deuda técnica abierta, aprendizaje por lecciones, cuello de botella, tareas independientes, duplicidad posible y no mutación de planes/tareas. Las pruebas están escritas, pero **no ejecutadas en este cambio**. No se afirma PASS, CI, E2E ni despliegue.

### Limitaciones que no deben ocultarse

1. La saturación se aproxima por cantidad de asignaciones activas; faltan horas disponibles y esfuerzo restante.
2. La detección de trabajo equivalente y dependencias externas es heurística y requiere validación de especialistas.
3. El análisis de modelos se omite cuando CAYU no entrega telemetría explícita; no se inventan tokens, latencia ni VRAM.
4. La comparación de modelos no puede recomendar sustitución definitiva sin benchmarks de calidad equivalentes.
5. El aprendizaje reutiliza lecciones persistidas; no es entrenamiento automático ni fine-tuning.
6. La priorización de deuda es inicial; no estima automáticamente costo real, riesgo de cambio ni propagación de dependencias.
7. El motor presenta propuestas. La autoridad y la aprobación permanecen en SCC; la verificación de calidad permanece en QCID.



### Endurecimiento adicional de correlación y recursos — 2026-12-25

Se endureció la integración entre el motor de recomendaciones, las vistas de recursos y SCC Copilot:

- El motor de recomendaciones queda expuesto como herramienta project-bound `scc.project_recommendations`; el handler comprueba que el `plan_id` pertenece al `project_id` solicitado. La lista de herramientas permitidas para sesiones de proyecto incluye esta herramienta; no se expone en modo global.
- Se añadió prueba de integración para lectura de recomendaciones desde Copilot y rechazo de acceso a un plan de otro proyecto.
- La vista de capacidad conserva el registro de capacidad más reciente por recurso (la consulta de registros devuelve primero los más recientes).
- Se valida consistencia de unidades entre demanda y capacidad. Si las unidades difieren o hay varias unidades de demanda para el mismo recurso, el estado es `UNIT_MISMATCH`; no se compara ni se calcula utilización como si fueran equivalentes.
- El motor de recomendaciones solo declara presión de capacidad cuando demanda y capacidad tienen unidades declaradas iguales.
- La memoria GPU se agrega como pico observado, no como suma de muestras, evitando una métrica físicamente incorrecta.

Pruebas añadidas:
- `test_resource_capacity_rejects_unit_mismatch_and_uses_latest_capacity`
- `test_project_scoped_copilot_exposes_project_recommendations_without_cross_scope`

No se han ejecutado las pruebas en este cambio. Se mantiene el principio de no repetir auditorías completas ni suites sin cambio de código o señal de regresión; esta actualización registra exactamente las nuevas verificaciones incorporadas y su estado pendiente de ejecución.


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

### Consistencia durante la lectura y contrato HTTP de los tres motores — 2026-12-25

- La raíz de composición calcula el digest de la revisión antes de ejecutar las tres proyecciones y vuelve a calcularlo al terminar. Si la revisión cambia durante la lectura (posible en un plan DRAFT), falla de forma cerrada con `ConflictError`; no etiqueta resultados de distintas versiones con una huella común.
- La respuesta incorpora `consistency.plan_digest_verified_before_and_after` y la huella SHA-256 comprobada.
- Se añadió una prueba de API autenticada que crea y publica un plan, consulta `GET /v1/plan-revisions/{plan_id}/engines` y verifica contrato, huella y correlación en las tres salidas.
- Se añadió la comprobación de consistencia al test unitario de composición.

**Límite:** la doble lectura del digest detecta modificaciones de la revisión durante la operación, pero no constituye una transacción SQLite única que abarque todas las lecturas de tareas, asignaciones, registros, cronograma y eventos. Los stores mantienen sus transacciones de lectura individuales. Para una instantánea multialmacén estrictamente atómica se requeriría un contrato transaccional compartido más amplio; no se simula esa garantía.


## Endurecimiento de paginación y gestores funcionales básicos — 2026-12-25

### Paginación por cursor

Se conserva offset únicamente por compatibilidad de llamadas existentes. Los recorridos completos de Project Director usan ahora cursores de clave:

- Registros append-only: orden total created_at DESC, record_id ASC; la página siguiente filtra por created_at menor que el cursor, o igual con record_id mayor.
- Observaciones CAYU: orden total projected_at ASC, session_id ASC, sequence ASC; la página siguiente usa la tupla completa como cursor.
- ProjectMonitoringService y ProjectRecommendationEngine recorren registros mediante cursor. La supervisión y el análisis de telemetría CAYU recorren observaciones mediante cursor.
- La inserción de nuevos registros al principio de la lista ya no desplaza el offset de páginas posteriores. El cursor no incorpora retroactivamente elementos insertados antes de la posición ya recorrida ni proporciona una transacción multialmacén atómica.

Pruebas añadidas:
- tests/test_project_director_records.py: inserción concurrente en cabeza entre páginas, sin duplicar ni omitir los registros preexistentes; validación de cursor incompleto.
- tests/test_project_director_managers.py: recorrido de observaciones CAYU por cursor sin duplicados.

### Cinco funciones adicionales: ubicación e integración básica

Se incorpora scc_core.project_director_managers y se conecta desde ProjectDirectorEngines, reutilizando SQLiteStore, ProjectDirectorRecordStore y ProjectDirectorStore.

1. ProjectPortfolioManager: lectura del registro canónico SCC de proyectos, estado y conteo de tareas; admite metadatos opcionales PORTFOLIO en el mismo almacén append-only. No crea un catálogo de portafolio paralelo ni inventa presupuesto/valor/capacidad.
2. ArchitectureGovernanceIntegrationManager: fachadas de registro para ARCHITECTURE_DECISION e INTEGRATION_CHECKPOINT. La verificación QCID y la aceptación SCC siguen siendo decisiones externas al registro.
3. TechnicalDebtManager: alta y consulta de deuda TECHNICAL_DEBT sobre el almacén canónico; la priorización inicial continúa en ProjectRecommendationEngine.
4. KnowledgeLessonManager: alta y consulta de LESSON, con filtro básico de lecciones reutilizables. No entrena modelos ni sustituye Memory Manager.
5. ScenarioSimulator: simulación determinista de ruta crítica usando duraciones por tarea suministradas explícitamente, multiplicador de duración y reserva de riesgo; estima esfuerzo y costo solo con tarifa explícita. No estima duraciones ausentes, no modela competencia por recursos/calendarios y no modifica planes, cronogramas, presupuesto ni ejecución.

La raíz ProjectDirectorEngines expone los servicios portfolio, architecture_governance, technical_debt, knowledge_lessons y scenario_simulator. Los gestores de arquitectura, deuda y lecciones son fachadas básicas sobre registros ya existentes, no nuevos repositorios.

Prueba añadida: tests/test_project_director_managers.py, que cubre lectura del portafolio canónico, persistencia de los tres dominios de registros y cálculo determinista de escenario con dependencias.

### Estado de validación

Los cambios y tests están escritos en la rama de PR #51. No se han ejecutado localmente ni mediante CI; por tanto, no se declara PASS. El simulador y los gestores son fundaciones funcionales, no herramientas de optimización validadas ni endpoints HTTP adicionales. PR #51 permanece Draft; no merge, Actions ni habilitación productiva.


### Doble endurecimiento de los cinco gestores — 2026-12-25

Se realizaron dos capas independientes de endurecimiento antes de continuar con el resto del trabajo:

**Capa 1 — contratos de entrada y reglas de dominio**
- ProjectPortfolioManager valida límites/offset, estructura de metadatos, prioridad, valor estratégico, nivel de riesgo y dependencias declaradas; marca conteos de tareas limitados.
- ScenarioSimulator exige revisión publicada, cobertura exacta de IDs de tarea, identidad íntegra de la lista persistida, dependencias sin duplicados y orden topológico válido. Rechaza booleanos, NaN, infinito, negativos y resultados no finitos.
- ArchitectureGovernanceIntegrationManager exige decisión/título y checkpoints con componentes únicos y estado de evidencia permitido.
- TechnicalDebtManager valida título, impacto entero 1–5, costo finito positivo y estado de dominio.
- KnowledgeLessonManager exige causa raíz, booleano explícito de reutilización y referencias de evidencia.

**Capa 2 — integridad del almacén compartido**
- Normaliza y valida project_id, plan_id, record_type, estado y referencias antes de persistir.
- Rechaza JSON no canónico, valores numéricos no finitos y referencias de evidencia vacías/duplicadas.
- La supersesión exige mismo proyecto, tipo y ámbito de plan; impide bifurcar una cadena cuando un registro ya tiene sucesor.
- La consulta de registros valida record_type antes de construir el filtro.
- Los cinco gestores siguen utilizando los stores SCC existentes; no se introduce un registro alternativo ni autoridad nueva.

**Pruebas adversariales añadidas**
- Rechazo de NaN, infinito y booleanos como números.
- Rechazo de escenarios con duraciones incompletas o plan no publicado.
- Rechazo de decisiones/checkpoints/deuda/lecciones con campos de dominio inválidos.
- Se conserva la cobertura previa de portafolio, persistencia canónica, simulación y cursores.

**Estado:** cambios y pruebas publicados en PR #51. No se han ejecutado localmente ni mediante CI; no se declara PASS. La validación de ejecución sigue siendo necesaria. Los gestores no autorizan despacho, aceptación, cambio de plan ni avance de gates.


### Contrato de inteligencia de optimización y ciclo de decisión — 2026-12-25

Se verificó el motor ProjectRecommendationEngine y se integró el contrato de nueve pasos en cada recomendación, reutilizando el motor y el almacén ProjectDirectorRecordStore existentes; no se creó un motor paralelo:

1. Problema detectado (`problem_detected`).
2. Evidencia y referencias (`evidence.references`), sin convertir una referencia en verificación QCID.
3. Impacto sobre el proyecto (`project_impact`).
4. Alternativas (`alternatives`), incluyendo acción propuesta y continuidad de la situación actual.
5. Comparación explícita en tiempo, costo, calidad y riesgo (`comparison`). Las cifras se dejan sin cuantificar cuando no existen datos comparables; no se fabrican estimaciones.
6. Recomendación principal (`primary_recommendation`).
7. Confianza y supuestos (`confidence`, `assumptions`).
8. Autorización SCC requerida y estado pendiente (`authorization`).
9. Resultado posterior (`post_decision_result`): inicia como `AWAITING_SCC_DECISION` y se completa al registrar decisión/outcome con evidencia en el ledger canónico de recomendaciones. `record_decision_outcome` rechaza segunda decisión para la misma recomendación.

Durante esta revisión también se corrigió un defecto de paginación en la lectura de telemetría de tokens: el procesamiento estaba fuera del bucle de eventos y no avanzaba el cursor ni terminaba correctamente. Ahora procesa cada evento dentro de su página y avanza por el cursor completo, incluyendo `runtime_execution_id`. Se alineó también el cursor de telemetría de modelos con la clave de orden total.

Pruebas añadidas para el contrato de nueve pasos, el recorrido/terminación de telemetría y la persistencia/lectura del resultado posterior a decisión. Estado: código y pruebas publicados; aún no ejecutados. La comparación de tiempo/costo/calidad/riesgo permanece explícitamente no cuantificada si las fuentes no aportan estimaciones comparables. SCC conserva la autorización; el motor no ejecuta ni aplica recomendaciones.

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


## Auditoría de continuidad — fallos de validación y contrato de línea base Snapshot (25/12/2026)

### Evidencia de validación aportada desde el entorno local

En el worktree temporal `/tmp/SCC-CAYU-PR51-86e2`, sobre el commit `4aff0fce954f59e606e63cfc5dd350f0ce7788a9`, se ejecutó con Python 3.14.4:

```bash
cd /tmp/SCC-CAYU-PR51-86e2/packages/scc_governance
uv run --python 3.14.4 --extra test python -m compileall -q src tests
uv run --python 3.14.4 --extra test python -m pytest -q
```

Resultado comunicado: `compileall` terminó sin errores; `pytest` terminó con **20 failed, 516 passed, 1 skipped, 34 subtests passed in 6.29s**. No es una validación PASS del paquete. Esta ejecución se hizo sobre el SHA indicado; no debe atribuirse automáticamente a commits posteriores.

### Hallazgo estructural: fuente de baseline aprobada

La inspección de la rama `integration/qcid-copilot-lifecycle-20261225` confirma:

- `ProjectContextSnapshotBuilder.build()` llama a `ProjectDirectorStore.get_approved_baseline(project_id, baseline_id)`.
- `ProjectDirectorStore` persiste objetivos y revisiones de plan, pero su esquema/implementación inspeccionados no contienen tablas ni métodos para revisiones de baseline, aprobación o consulta de baseline aprobada.
- `test_project_context_snapshot.py` invoca `create_baseline_revision()` y `approve_baseline_revision()`, métodos ausentes del store inspeccionado.
- El árbol de la rama no contiene un módulo de baseline independiente identificado por nombre; tampoco se encontró una fuente alternativa conectada al builder.
- `ProjectContextSnapshotStore` persiste Snapshots inmutables; no es la fuente de baseline y no debe asumir ese rol.

Conclusión: hay una brecha real entre el consumidor Snapshot y la persistencia de baseline. No se corrigió cambiando expectativas de tests ni añadiendo un alias superficial. Antes de implementar, el contrato debe quedar en un único dueño canónico SCC, reutilizando la misma base SQLite y con revisión, contenido/digest, estado, principal creador, aprobación explícita/principal, alcance de proyecto, consulta de solo baseline aprobado e inmutabilidad tras aprobación. La migración del esquema existente debe ser compatible con bases SCC ya creadas. No se debe crear un segundo registro de autoridad.

### Clasificación de los 20 fallos

- Snapshot/baseline: 6; bloqueados por la ausencia del contrato persistente de baseline y sus validaciones asociadas.
- Recomendaciones Project Director: 1; el motor intenta persistir `APPROVED/REJECTED`, mientras el store de registros acepta otro conjunto de estados. Resolver contrato de estado sin degradar trazabilidad.
- Copilot/QCID: 3; revisar contrato JSON de herramientas, estado canónico de asignación y listas de herramientas; conservar aislamiento project-bound.
- Mitigación QCID: 1; el test no sigue el flujo actual de verificación independiente requerido antes de registrar mitigación.
- Copilot project scope: 1; discrepancia entre herramientas expuestas y expectativas de la prueba; no relajar el control de ámbito.
- Dispatch gobernado: 4; discrepancia de argumentos/identidad de autorización y validaciones de snapshot/motor. Mantener autorización única, identidad del principal y fail-closed.
- Proyección/reconciliación de eventos: 2; las consultas de auditoría incluyen eventos adicionales válidos. Los tests deben filtrar el tipo proyectado, sin borrar auditoría.
- Reconciliación de oportunidades: 2; los dobles de prueba no implementan renovación de lease/fencing. Mantener la renovación.
- Asignación de especialista: 1; la prueba intenta crear una autorización ya expirada, operación que debe seguir siendo rechazada.

### Estado y límites

- Se corrigieron previamente dos errores de sintaxis de Copilot (commits `14706b41ac7a96043aaaa72e86b10206b36cbb46` y `b4c92e9adeac6526c738bdfea707f4ba3662f626`), pero la evidencia local de 20 fallos corresponde al SHA `4aff0fce954f59e606e63cfc5dd350f0ce7788a9`; hace falta ejecutar sobre el HEAD actual para certificar el estado posterior.
- PR #51 permanece abierto y Draft, depende de PR #22; no fusionar ni habilitar producción por esta evidencia.
- No se ejecutó GitHub Actions ni se afirma E2E.
- No se alteraron garantías de seguridad: expiración de autorizaciones, renovación de lease/fencing, verificación independiente de mitigaciones, aislamiento por proyecto y auditoría append-only.

### Próximo orden técnico

1. Diseñar e implementar el contrato persistente de baseline en el dueño canónico SCC, con migración compatible, identidad de aprobación, digest y pruebas de integridad/ámbito/inmutabilidad.
2. Conectar Snapshot al contrato y ejecutar primero el módulo de Snapshot; después ejecutar el paquete completo.
3. Resolver las otras categorías una por una, distinguiendo defectos de implementación de pruebas desactualizadas y dobles incompletos.
4. Actualizar esta evidencia con el SHA exacto validado y salidas reproducibles; no declarar PASS hasta que el comando termine con cero fallos.


## Implementación del registro canónico de Project Baseline — 25/12/2026

Se cerró la brecha de persistencia detectada entre `ProjectContextSnapshotBuilder` y `ProjectDirectorStore` mediante una implementación en el dueño canónico SCC, sin crear un almacén paralelo ni reutilizar incorrectamente `ProjectContextSnapshotStore`.

### Cambios de código

- `packages/scc_governance/src/scc_core/project_director.py`: se añadió el contrato inmutable `BaselineRevision` y la tabla aditiva `project_baseline_revisions` en la misma base SQLite de Project Director.
- `create_baseline_revision()`: registra borradores por proyecto, asigna revisión incremental, valida JSON finito, conserva creador y calcula SHA-256 del contenido canónico.
- `approve_baseline_revision()`: registra aprobación explícita, referencia de aprobación, principal aprobador y timestamp; el replay del mismo aprobador es idempotente y un aprobador distinto produce conflicto.
- `get_approved_baseline()`: solo devuelve una revisión aprobada dentro del proyecto solicitado.
- La lectura vuelve a calcular el digest y falla ante discrepancia. Triggers SQLite bloquean UPDATE y DELETE de revisiones aprobadas.
- El cambio de esquema es aditivo mediante `CREATE TABLE/INDEX/TRIGGER IF NOT EXISTS`; no requiere borrar ni reconstruir tablas existentes. Se mantiene la versión 1 del esquema porque no se alteran tablas previas ni su contrato.
- Se añadieron pruebas en `packages/scc_governance/tests/test_project_baseline.py` para aprobación explícita, aislamiento de proyecto, replay/conflicto de aprobador, inmutabilidad SQL y JSON no finito.
- Las seis pruebas de `test_project_context_snapshot.py` pasan ahora a disponer de los métodos de baseline que su fixture invoca, pero esto no equivale a afirmar que ya pasen.

### Validación y límites

- Código y pruebas se incorporaron a la rama mediante commits GitHub; no se ejecutó Python/pytest en el entorno del usuario ni en un runner remoto.
- Estado de pruebas: **escritas, todavía no ejecutadas**. No declarar PASS, CI, Actions, E2E ni producción.
- No se cambió el builder Snapshot: consume el contrato ahora implementado mediante `get_approved_baseline(project_id, baseline_id)`.
- No se modifica la autoridad del despacho: la aprobación de baseline es una aprobación de contexto de proyecto, no sustituye la autorización de ejecución gobernada.

### Comandos de validación local pendientes

Desde el worktree actualizado:

```bash
cd /home/arki/SCC-CAYU
 git fetch origin integration/qcid-copilot-lifecycle-20261225
 git worktree add --detach /tmp/SCC-CAYU-baseline-check origin/integration/qcid-copilot-lifecycle-20261225
cd /tmp/SCC-CAYU-baseline-check/packages/scc_governance
uv run --python 3.14.4 --extra test python -m compileall -q src tests
uv run --python 3.14.4 --extra test python -m pytest -q tests/test_project_baseline.py tests/test_project_context_snapshot.py
uv run --python 3.14.4 --extra test python -m pytest -q
```

Registrar SHA exacto, salida y duración. Si el worktree temporal ya existe, inspeccionarlo antes de reutilizarlo; no eliminarlo ni sobrescribir cambios locales.

### Próximo orden

1. Ejecutar compilación y pruebas focalizadas sobre el HEAD actual.
2. Corregir cualquier fallo reproducible del nuevo contrato antes de continuar.
3. Ejecutar el paquete completo y retomar las restantes categorías del informe de 20 fallos.
4. Mantener PR #51 Draft, sin merge ni Actions, hasta resolver dependencia #22 y validar la rama.


### Corrección de integridad del archivo tras incorporar el contrato — 25/12/2026

Durante la relectura del archivo completo se detectó que la unión de dos segmentos recuperados para la actualización había concatenado la firma de `_objective()` con su primera instrucción. Se corrigió el salto de línea en `packages/scc_governance/src/scc_core/project_director.py` mediante el commit `e6f7b7cc29b0ba4f76f68cf311347f460a10c4df`. Una inspección posterior confirmó la separación correcta del método, la tabla y los tres métodos de baseline, y que el archivo de pruebas contiene cuatro funciones de test completas. Esta es una inspección textual, no una compilación: `compileall` y `pytest` siguen pendientes y no se declara PASS.

## Correcciones tras la ejecución de 17 fallos — 25/12/2026

### Correcciones posteriores al resultado local — 25/12/2026

**Evidencia de entrada:** el usuario ejecutó sobre SHA `340e33c6a56d70c54dfdaa910fcc7bf6e619cc7b`: compilación correcta; suite completa con 17 fallos, 523 pasadas, 1 omitida y 34 subtests. Las pruebas focalizadas baseline/Snapshot reportaron 3 fallos y 7 pasadas. Los tres fallos focalizados convergían en la ausencia de `ProjectMemoryStore.is_current_memory()`.

**Correcciones de código incorporadas después de ese SHA:**
- `ProjectMemoryStore.is_current_memory()`: determina si una memoria sigue vigente mediante la relación append-only `supersedes_memory_id`, con alcance estricto de proyecto y diferenciación entre registro inexistente y registro sustituido. Commit `020f80ff235cf68c61ede70050ca81976a51e022`.
- `ProjectRecommendationEngine.record_decision_outcome()`: traduce `APPROVED` a estado de registro `ACCEPTED` y `REJECTED` a `RESOLVED`, guardando el resultado de decisión original en `payload.decision_outcome`. Commit `dce779c2be20bfe51c9adac08dd537f37c67202c`.
- Autorización por motor: se añadió `allowed_motor_ids` a los límites canónicos, validado como lista no vacía de identidades únicas. Commit `9dff08ac2d2341eefe772fe812b3a7e7d77e1fdf`.
- Despacho preaprobado: `GovernedDispatchCoordinator.dispatch()` admite `authorization_id`, `authorization_request_digest` y `motor_id`; comprueba principal, proyecto, plan, tarea, decisión ALLOW, digest exacto del Snapshot, acción permitida y motor permitido. Esta ruta consume la autorización existente y no crea una segunda ni vuelve a consultar la política. La recuperación de un envío ambiguo conserva la misma autorización y no ejecuta una evaluación de política adicional para la ruta preaprobada. Commits `11faa865e4f9ae66df31131d1e57977578fa4b9c` y `d32a784356f4613c4cf2f465a293661268194995`.

**Ajustes de pruebas al contrato vigente (sin relajar controles):**
- Copilot/QCID: resultado JSON se comprueba como diccionario; estado de asignación no modelada se expresa como `UNASSIGNED`; la lista de herramientas de sesión vinculada al proyecto incluye herramientas de lectura de Project Director dentro del aislamiento de proyecto. Commits `0dcd4d13885a6fa8cb89907fa72355a437866c29` y `598fc4f5422158b7a40f364838cba652f271b1bd`.
- QCID: la prueba suministra el argumento obligatorio con la evidencia exacta de mitigación. Commit `a808c718c000550a41c36f2dbe99f872bf6eb980`.
- Despacho: las pruebas usan `principal_id` como identidad autenticada/autoridad de la autorización; la proyección de eventos filtra por `event_type=cayu.execution_event.projected` sin borrar eventos de auditoría. Commits `ac58b4f71897ff0cae8b61911142ab674cd4831c` y `1701f2c2b0b76113f5349a92a200f87bb5a3852a`.
- Asignación especialista: la expiración vencida se rechaza al crear la autorización, no se persiste para rechazarla después. Commit `740e139d2a5aa4f9aaae9a1f7d1167f8c5b24fec`.
- Reconciliación: dobles de pruebas implementan renovación de lease con fencing token; se corrigió la duplicación accidental del método en el primer doble. Commits `184fa784c8415a30064c3ca893bbbc68a4121d62` y `2fe4a291f54dbbdd86b079cf0dc0a58b78869605`.

**Estado honesto:** las modificaciones anteriores están incorporadas en la rama remota, pero aún no hay una nueva ejecución de `compileall` ni `pytest` sobre el HEAD que las contiene. Por tanto, no se declara que los 17 fallos estén resueltos ni que el PR esté validado. Mantener PR #51 Draft, no fusionar y no iniciar GitHub Actions.

**Validación local obligatoria sobre el HEAD actualizado:**
```bash
cd /home/arki/SCC-CAYU
git fetch origin integration/qcid-copilot-lifecycle-20261225
git rev-parse origin/integration/qcid-copilot-lifecycle-20261225
git -C /tmp/SCC-CAYU-baseline-check status --short
git -C /tmp/SCC-CAYU-baseline-check fetch origin integration/qcid-copilot-lifecycle-20261225
git -C /tmp/SCC-CAYU-baseline-check checkout --detach origin/integration/qcid-copilot-lifecycle-20261225
cd /tmp/SCC-CAYU-baseline-check/packages/scc_governance
uv run --python 3.14.4 --extra test python -m compileall -q src tests
uv run --python 3.14.4 --extra test python -m pytest -q tests/test_project_baseline.py tests/test_project_context_snapshot.py
uv run --python 3.14.4 --extra test python -m pytest -q
```
Antes del checkout, inspeccionar y preservar cualquier cambio local del worktree. Registrar SHA exacto y salida completa. Si aparecen fallos nuevos, corregirlos en el contrato de producción o ajustar pruebas solo cuando contradigan el contrato documentado; repetir la suite completa.

### Corrección de sintaxis detectada en la validación local — 25/12/2026

La ejecución del usuario sobre HEAD `0f9f9f6c96277f9cb776a03c5b12a86590a59898` confirmó que las 10 pruebas de baseline/Snapshot pasan. Sin embargo, `compileall` y la colección de la suite completa fallaron por un error de sintaxis en `tests/test_scc_copilot.py:426`: la lista esperada de herramientas contenía secuencias literales `\n` en vez de saltos de línea Python. Se corrigió el bloque para que sea un set multilínea válido. Commit: `1ef79500c18a01ae30a3ded0a6840ecee4d01bc9`.

El worktree del usuario informó `?? packages/scc_governance/uv.lock`; se debe preservar, no borrar ni sobrescribir. La corrección remota no altera ese archivo local. Estado: sintaxis corregida en la rama; todavía falta repetir `compileall` y suite completa sobre el nuevo HEAD. El resultado de 10 pruebas focalizadas (10 passed) corresponde al HEAD anterior y no debe atribuirse al commit correctivo.

Comandos:
```bash
cd /home/arki/SCC-CAYU
git fetch origin integration/qcid-copilot-lifecycle-20261225
git -C /tmp/SCC-CAYU-baseline-check status --short
git -C /tmp/SCC-CAYU-baseline-check fetch origin integration/qcid-copilot-lifecycle-20261225
git -C /tmp/SCC-CAYU-baseline-check checkout --detach origin/integration/qcid-copilot-lifecycle-20261225
cd /tmp/SCC-CAYU-baseline-check/packages/scc_governance
uv run --python 3.14.4 --extra test python -m compileall -q src tests
uv run --python 3.14.4 --extra test python -m pytest -q
```


## Corrección de tres fallos de validación — 25/12/2026

Evidencia local recibida sobre `bbd48267bbe26bddc53e5fe849304bbc7ef143f6`: `compileall` terminó correctamente; `pytest -q` produjo 537 passed, 1 skipped, 34 subtests passed y 3 failed.

1. `ProjectRecommendationEngine.analyze()` calculaba `post_decision` desde el registro persistido, pero el objeto de recomendación devolvía un bloque fijo `AWAITING_SCC_DECISION`. Se conectó el resultado calculado y se expone `payload.decision_outcome` (`APPROVED`/`REJECTED`) en lugar del estado interno del ledger (`ACCEPTED`/`RESOLVED`).
2. El dispatch preaprobado no inicializaba `policy_decision`, pero el bloque de presupuesto lo consultaba. Se separó la reserva según el origen de la autorización: la ruta evaluada por política usa sus importes reservados; la ruta preaprobada reserva conservadoramente el techo completo de `max_tokens` y/o `max_cost_microunits` persistido en la autorización antes del envío. No se vuelve a evaluar la política ni se crea una segunda autorización.

Commits de corrección: `dfda3c0e4e3cd8f50817a5b790c878f5d190389a` (resultado de recomendación), `baf8494b217c9b560b0d8a6bcfad8ba5326ba849` (reserva presupuestaria en dispatch preaprobado) y `2efde5987bc3d7c17eb60141740e5cf9f61baee2` (vocabulario de decisión SCC).

**Estado:** correcciones publicadas en la rama; falta ejecutar `compileall`, pruebas focalizadas y suite completa sobre el nuevo HEAD. No declarar PASS, E2E ni producción. Mantener `uv.lock` local sin seguimiento; PR #51 continúa Draft/abierto, sin merge ni Actions.

## Validación posterior a las correcciones de recomendación y dispatch — 25/12/2026

HEAD validado: `8d12db2dd96eb4a5e80242dc55d51ce0c2954711`.
El usuario ejecutó desde `/tmp/SCC-CAYU-baseline-check/packages/scc_governance` con Python 3.14.4:
- `uv run --python 3.14.4 --extra test python -m compileall -q src tests` — correcto, sin errores.
- `uv run --python 3.14.4 --extra test python -m pytest -q tests/test_project_recommendations.py tests/test_scc_governed_dispatch.py` — **17 passed** en 0.46 s.
- `uv run --python 3.14.4 --extra test python -m pytest -q` — **540 passed, 1 skipped, 34 subtests passed** en 6.35 s.
Se confirma que los tres fallos reportados en la ejecución anterior no se reproducen en este HEAD. El worktree conserva `?? packages/scc_governance/uv.lock`; el archivo no fue modificado ni eliminado.
Alcance: validación local completa del paquete `scc_governance`. No es prueba E2E contra un runtime CAYU 0.28.0 desplegado, ni valida por sí sola todos los paquetes del monorepo. No se ejecutó Actions, no se fusionó PR #51 y no se habilitó ejecución productiva.


## Hallazgo de auditoría: digest de Snapshot frente a digest de despacho — 25/12/2026

Inspección estática del HEAD `e81a3944750eb962c11bf27aa5413b04a6acf00a` detectó una brecha no cubierta por la suite aprobada: la ruta preaprobada de `GovernedDispatchCoordinator.dispatch()` reutiliza `authorization_request_digest` como digest del intent/link, mientras `PersistedSnapshotResolver` recomputa un digest distinto a partir de la solicitud operativa persistida. El resolver también exige `authorization_id` y `dispatch_intent_ref` en el payload final.

Los 540 tests aprobados validan el paquete en ese HEAD, pero no prueban que la operación generada por dispatch pase por el resolver con una correlación completa. No se declara E2E ni correlación cerrada. La corrección requiere ordenar la generación/persistencia del intent y el payload final sin circularidad, separar ambos digests y añadir pruebas de integración sobre la operación real.


## Alineación normativa y gobierno del cronograma maestro — 2026-12-26

Se adopta el contrato normativo de `docs/PROJECT_MASTER_SCHEDULE_GOVERNANCE.md`. Este documento complementa —no reemplaza ni duplica— los contratos e implementación del presente módulo.

### Estado técnico confirmado en el repositorio

- `ProjectScheduleStore` existe en `scc_core/project_schedule.py` y persiste revisiones de cronograma en la misma base SQLite SCC.
- Exige un plan publicado, pertenencia de proyecto/plan/tarea, entradas no vacías y timestamps con zona horaria.
- Soporta revisiones DRAFT/PUBLISHED, lectura de última revisión publicada y protección SQLite contra UPDATE/DELETE de revisiones publicadas.
- `ProjectMonitoringService` incorpora la última revisión publicada y muestra fechas planificadas por tarea.
- `test_project_schedule.py` cubre creación/publicación/lectura, pertenencia, revisión enlazada, inmutabilidad y rechazo de timestamps sin zona horaria. La existencia de estas pruebas no demuestra que se hayan ejecutado en esta revisión.

### Brechas no cubiertas por la implementación inspeccionada

- No se verificó digest canónico del cronograma ni su inclusión obligatoria en el Design Snapshot y autorización exacta.
- No se verificó change control SCC de extremo a extremo ni gate que impida dispatch sin cronograma aprobado.
- La supervisión devuelve `actual_start` y `actual_finish` como null; faltan hitos de ejecución autenticados y evidencia durable para calcular avance real.
- No se verificó presupuesto temporalizado, costo real, capacidad/calendario laboral completo ni dashboard Gantt alimentado por evidencia.
- No se verificó trazabilidad ejecutable actividad WBS ↔ requisito SRS ↔ prueba ↔ evidencia ↔ aceptación.
- La publicación de una nueva revisión no debe interpretarse como aprobación de cambio de alcance ni como autorización automática de despacho.

### Referencias y criterio

ISO 21502:2020 guía la gestión del proyecto y su planificación/control; ISO/IEC/IEEE 29148:2018 gobierna la ingeniería de requisitos, no sustituye el plan de proyecto. Para productos software aplican los modelos de calidad ISO/IEC 25010:2023/25019:2023; para IA se consideran ISO/IEC 5338:2023, 23894:2023, 42001:2023, 25059:2023 y TS 25058:2024 según alcance. El estado de las revisiones normativas se mantiene en el contrato CMP.

**Regla:** el Project Director mantiene el cronograma y los pronósticos; SCC aprueba y congela la línea base y sus cambios; CAYU solo ejecuta tareas autorizadas y aporta evidencia; QCID verifica. No se asignan fechas ni se declara cronograma operativo hasta cargar y aprobar un CMP real con alcance, dependencias, responsables y estimaciones sustentadas.
