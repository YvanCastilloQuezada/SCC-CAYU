# Specification Engineering — SCC-CAYU

**Estado:** integración básica inicial; metodología y plantillas, no motor ni autoridad nueva.  
**Fecha:** 2026-12-27  
**Ámbito:** especificaciones técnicas para las rutas A, B y C.

## 1. Propósito

Convertir necesidades y expedientes de proyecto en especificaciones funcionales y técnicas completas, trazables y verificables. La especificación es un artefacto propuesto por agentes especialistas; no es una decisión SCC, un Snapshot, una autorización ni una orden de ejecución.

## 2. Arquitectura y autoridad

- **SCC** conserva las decisiones de ruta, alcance, aprobación, baseline, autorización y aceptación.
- **CAYU 0.28.0** orquesta agentes especialistas, revisión, descomposición del trabajo y ejecución posterior.
- **OPC Agents** aporta especialistas y contratos de dominio. No adquiere autoridad de aprobación.
- **Design Standard / Snapshot** sigue siendo el mecanismo canónico para baseline aprobada y digest.
- **SQLite** permanece como persistencia de gobierno. Estos documentos no crean otro almacén.
- La especificación aprobada debe vincularse al proyecto, request, ruta, fase, evidencias y versión/digest que correspondan.

## 3. Selección por ruta

| Ruta | Caso de uso | Método de especificación | Artefacto principal |
|---|---|---|---|
| A | Producto nuevo | Intento → requisitos → arquitectura → criterios medibles | Especificación de producto y técnica |
| B | Intervención de producto/activo existente | Baseline AS-IS → impacto → estado objetivo → migración/regresión | Especificación de intervención |
| C | Encargo híbrido NEW + EXISTING | Baseline de activos + capacidad nueva + contratos entre workstreams | Especificación integrada por workstream |

No se intercambian los contratos de ruta ni se deduce equivalencia por el número de fases. La definición exacta de cada ruta prevalece desde sus documentos canónicos: `ROUTE-A-PHASE-CONTRACT-MAPPING.md`, `ROUTE_B_EXISTING_PRODUCT.md`, y el contrato/código de Ruta C.

### Ruta A

Usar `ROUTE-A-TEMPLATE.md`. Describir problema, usuarios, objetivos, límites, requisitos funcionales/no funcionales, datos, arquitectura, seguridad, interfaces, operación, pruebas, métricas, supuestos y riesgos. No sustituir Discovery, prefactibilidad, factibilidad ni decisión SCC por una especificación redactada.

### Ruta B

Usar `ROUTE-B-TEMPLATE.md`. Comenzar con baseline de solo lectura y evidencia del activo existente. Separar comportamiento AS-IS observado de TO-BE propuesto. Incluir mapa de dependencias, impacto, compatibilidad, migración, reversión y pruebas de regresión. Mantener las siete agrupaciones especializadas y su correspondencia con las fases canónicas descritas en `ROUTE_B_EXISTING_PRODUCT.md`; no reinterpretarlas como una Ruta A abreviada.

### Ruta C

Usar `ROUTE-C-TEMPLATE.md`. Definir y conservar la partición NEW/EXISTING/SHARED; asignar dueño, alcance, dependencias, interfaces, criterios y evidencia por workstream. La especificación integrada debe demostrar coherencia entre workstreams sin colapsar sus identidades ni decisiones SCC.

## 4. Flujo mínimo de Specification Engineering

1. **Intake validado:** recuperar proyecto, request, ruta y alcance; no inferirlos.
2. **Evidence intake:** registrar fuentes, versión/fecha, procedencia, alcance y estado de verificación.
3. **Baseline:** obligatorio para activos existentes; distinguir observación, inferencia y desconocido.
4. **Draft:** agentes especialistas proponen requisitos y diseño dentro del template de la ruta.
5. **Clarification:** marcar incertidumbres como `[NEEDS CLARIFICATION]`; no inventar respuestas ni convertir supuestos en hechos.
6. **Consistency review:** revisar trazabilidad, contradicciones, duplicados, dependencias, omisiones y criterios no medibles.
7. **Independent technical review:** revisar contra evidencia y criterios; el autor no se autoaprueba.
8. **SCC decision:** SCC decide aceptación, devolución o rechazo. La revisión técnica no es aprobación SCC.
9. **Design Standard / Snapshot:** solo el proceso gobernado existente puede congelar baseline y emitir digest.
10. **Execution handoff:** CAYU solo recibe trabajo con los gates, Snapshot y autorización que exige la ruta.

## 5. Estructura mínima de requisitos

Cada requisito debe incluir:
- ID estable y único (por ejemplo `FR-001`, `NFR-001`, `INT-001`, `DATA-001`, `SEC-001`).
- Enunciado verificable y sin ambigüedad.
- Tipo, prioridad y estado (propuesto/aceptado/rechazado/supersedido).
- Justificación y origen (stakeholder, evidencia, decisión o restricción).
- Ruta, fase y workstream aplicables.
- Criterio de aceptación y método de verificación.
- Dependencias y requisitos relacionados.
- Responsable de revisión y referencias de evidencia.

No se acepta “rápido”, “seguro”, “intuitivo”, “escalable” o “robusto” como criterio final sin umbral, contexto y método de medición.

## 6. Calidad y trazabilidad

La revisión mínima comprueba:
- Cobertura de objetivos, alcance y exclusiones.
- Cada requisito tiene origen y criterio verificable.
- No hay contradicciones entre requisitos, arquitectura, datos, interfaces y pruebas.
- Restricciones técnicas, regulatorias, operativas y presupuestarias están identificadas.
- Supuestos, desconocidos, estimaciones y evidencia verificada están diferenciados.
- Cada interfaz tiene productor, consumidor, contrato, versión, errores y comportamiento de fallo.
- Datos tienen propietario, clasificación, retención, integridad y migración cuando aplique.
- Seguridad y privacidad incluyen amenazas, controles y verificación proporcional al riesgo.
- Se definen observabilidad, operación, respaldo y recuperación.
- Cada requisito aceptado se vincula a tarea, prueba y evidencia de resultado durante la ejecución.

El checklist no convierte un documento incompleto en aceptable: cualquier brecha material se devuelve para aclaración.

## 7. Inspiraciones externas y límites de adopción

Se aprovechan patrones, no plataformas paralelas:

| Fuente | Patrón reutilizado | Límite |
|---|---|---|
| GitHub Spec Kit | SDD, specify/clarify/plan/tasks/analyze/checklist, extensiones y presets | No instalar su CLI como segundo lifecycle |
| Spec Kitty | Work packages, estados de revisión, trazabilidad y aislamiento de trabajo | No adoptar su orquestador, tablero o gestor de worktrees |
| Docker Sandbox Kit Spec | Contratos de capacidades y pruebas de conformidad para sandbox | No convertirlo en generador general de requisitos |
| dceoy/speckit-agent-skills | Baseline, clarify, analyze, checklist y converge como habilidades | No duplicar skills por runtime ni copiar layouts generados innecesarios |
| MartyBonacci/spec-kit-extensions | Impact analysis, bugfix, modify, refactor, hotfix y deprecate | Referencia metodológica; no dependencia runtime |

Antes de copiar código se revisan licencia, procedencia, versión, dependencias, seguridad y compatibilidad. La integración inicial usa plantillas propias y patrones documentados, no código de terceros copiado.

## 8. Estado de implementación

**Implementado:** guía canónica y tres plantillas; separación de autoridad; método de evidencia y revisión; contrato Python versionado scc.specification.contribution.v1 en packages/opc_agents/src/opc_agents/specification_contribution.py. El contrato valida contribuciones de especialistas, IDs únicos, fuentes de evidencia, criterios verificables, dependencias entre requisitos, identidad de proyecto/request/ruta y las invariantes de workstream de Ruta C. El ensamblador produce un digest determinista y no aprueba ni persiste el expediente.

**Implementado en el siguiente corte:** planificador de prompts por sección en packages/opc_agents/src/opc_agents/specification_prompt_plan.py. Reutiliza AgentDirector.compile_prompt(), el catálogo OPC y sus manifiestos/assignments existentes para compilar un prompt por especialista y sección, con scope de proyecto, route, task ID y límites de autoridad. Tiene pruebas para A/B/C, agentes desconocidos, secciones duplicadas y límites del prompt.

**Pendiente:** invocación efectiva desde CAYU, selección/validación de cobertura de especialistas por cada sección, adaptación de contribuciones a los dossiers nativos A/B/C, revisión técnica coordinada, persistencia gobernada en el Design Standard existente, trazabilidad automática hasta pruebas y evidencias de ejecución, y E2E. El contrato común no reemplaza los validadores de product_blueprint.py, route_b.py ni route_c.py. El planificador compila prompts; no ejecuta modelos ni crea tareas CAYU.

No declarar generación automática ni integración runtime completa hasta que la orquestación y sus pruebas demuestren esas capacidades.

## 9. Siguiente endurecimiento

1. Conectar el contrato con el Agent Director y las asignaciones de especialistas existentes.
2. Hacer que CAYU invoque y reúna contribuciones mediante sus interfaces nativas, sin crear otro runtime.
3. Adaptar el bundle a los contratos nativos de cada ruta y ejecutar sus validadores.
4. Vincular requisitos con Design Standard/Snapshot y después con tareas, pruebas y evidencia.
5. Verificar el ciclo en E2E antes de declarar cierre.

## 10. Matriz de capacidades y brechas

La matriz de incorporación por ruta, agentes existentes, patrones externos, límites de adaptación y criterios de cierre está en `SPECIFICATION-CAPABILITY-MATRIX.md`. Es la referencia para continuar la integración sin duplicar roles ni declarar capacidades runtime que aún no están demostradas.

## 11. Ejecución de contribuciones mediante CAYU — 2026-12-27

### Qué se incorporó

Se añadió el tipo de tarea nativa `scc.specification.contribute` en `cayu-app/operations/specification_tasks.py`, registrado desde el composition root `cayu-app/app.py`. La tarea representa una asignación acotada: un proyecto, una solicitud, una ruta, una sección y un especialista OPC. Su entrada transporta el PromptManifest y AgentAssignment compilados por el Agent Director.

Se añadió `packages/opc_agents/src/opc_agents/cayu_specification_workflow.py`. El workflow reconstruye y verifica el PromptManifest mediante `AgentDirector.verify_manifest()`, comprueba la correspondencia de identidad entre manifest, assignment y tarea, invoca al agente asignado mediante la API pública de workflow CAYU (`WorkflowBase` y `step()`) y exige una salida estructurada con el schema de `scc.specification.contribution.v1`.

Se añadió `cayu-app/operations/specification_worker.py`, que utiliza el worker nativo de CAYU (`run_task_worker`), la gestión nativa de leases y recuperación de tareas abandonadas. Antes de completar la tarea reconstruye los tipos `SpecificationRequirement` y `SpecificationContribution`, por lo que la validación de Python complementa el JSON Schema y evita tratar la forma JSON como prueba suficiente de validez.

### Para qué se hizo

El objetivo es cerrar la brecha entre planificar un prompt y obtener una contribución real de un especialista. Ahora existe una ruta de ejecución por asignación que conserva el identificador de tarea, proyecto, request, ruta, sección, agente y digest del manifest hasta el resultado durable de CAYU.

### Idempotencia y recuperación

El identificador de tarea es el `task_id` determinista generado por el Agent Director. La función de enqueue consulta primero el TaskStore: si existe la misma tarea con el mismo tipo e input, devuelve el registro existente; si el mismo ID aparece con contenido distinto, rechaza la operación y no sobrescribe el trabajo. La ejecución y recuperación utilizan los leases y la política de tareas abandonadas de CAYU.

### Límites que se conservan

- El workflow produce una contribución, no un expediente A/B/C.
- El agente no aprueba requisitos, no acepta fases y no toma decisiones SCC.
- No se crea Snapshot, autorización ni dispatch.
- No se añade otro scheduler, cola, worker pool, registry ni base de datos.
- La contribución solo queda validada como contrato común; todavía debe ensamblarse con otras contribuciones y adaptarse al constructor nativo de su ruta.

### Prueba incorporada

`cayu-app/tests/test_specification_contribution_worker.py` comprueba el registro del tipo de tarea, el enqueue repetido con identidad determinista y una ejecución con proveedor scripted a través del worker CAYU. El test verifica que el resultado durable contiene una contribución estructurada y el digest exacto del manifest.

**Estado:** implementación inicial del circuito de contribución individual. No declarar E2E integral de Specification Engineering hasta integrar ensamblaje multiagente, adaptadores A/B/C, persistencia gobernada y trazabilidad de requisito a pruebas/evidencia.


### Corrección de serialización del input CAYU — 2026-12-27

La ejecución de CI con Python 3.13 detectó que TaskCreate de CAYU rechaza valores anidados que no sean JSON estrictos. El primer test de ejecución fallaba antes de encolar la tarea: el input derivado de asdict(PromptManifest)/asdict(AgentAssignment) no estaba normalizado completamente a los tipos JSON admitidos por el contrato nativo.

Se corrigió cayu-app/operations/specification_tasks.py con una normalización recursiva y explícita: mappings con claves string, listas/tuplas a arrays, enums a su valor, fechas a ISO-8601 y escalares JSON; valores no admitidos o números no finitos se rechazan con la ruta del campo. La normalización se aplica antes de consultar/crear la tarea, por lo que la comparación de idempotencia usa exactamente el mismo input canónico que recibe CAYU.

Motivo: hacer compatible el contrato de entrada con la validación estricta de CAYU sin debilitarla ni convertir valores arbitrarios silenciosamente. Estado: corrección enviada a CI; pendiente confirmar el resultado del nuevo run.


### Diagnóstico de fallo del worker — 2026-12-27

El siguiente CI confirmó que la serialización JSON ya permitía crear y encolar la tarea, pero la ejecución terminaba en TaskStatus.FAILED. El test anterior solo comprobaba el estado final y no exponía la causa persistida. Se añadió logging JSONL, con datos de identidad de tarea y tipo/mensaje de excepción, al límite de ejecución del worker; no registra prompts ni payloads del modelo. El test ahora incluye la representación del Task recuperado en el mensaje de fallo. Esto permite localizar la excepción real en CI antes de cambiar el workflow o sus contratos. La corrección de serialización no se considera suficiente hasta que el test pase.


### Registro del worker en la configuración de CAYU — 2026-12-27

La inspección de pyproject.toml mostró que el worker de oportunidades estaba declarado en tool.cayu.workers y tool.cayu.worker_processes, pero el worker de especificaciones solo estaba exportado desde operations/workers.py. Exportar una función no la incorpora al supervisor. Se añadió la entrada specification = operations.specification_worker:run_specification_worker y un proceso en tool.cayu.worker_processes. Esto registra la familia de tareas en el mecanismo de workers configurado por CAYU 0.28.0, sin crear un supervisor ni runtime alternativo. La prueba de integración de configuración y el CI deben confirmar la compatibilidad efectiva.

### Durable result serialization correction (2026-12-27)

The first native specialist execution reached result persistence but CAYU rejected the result as non-portable JSON (`invalid_json_type`, path `$ /#11/#7` in the durable diagnostic; the actual payload location is the nested contribution requirements). The cause was `dataclasses.asdict()` preserving tuple-valued contract fields. The worker now recursively normalizes the complete execution result to JSON-native objects before `complete_managed_task`; a regression assertion checks that requirements and their reference arrays are lists after durable readback. This does not alter the contribution contract, task ownership, approval boundary, or persistence backend. CI must still verify the change before this execution path is considered validated.

### Descubrimiento del worker por el CLI nativo — 2026-12-27

Se añadió una regresión que usa `resolve_worker_project("specification")` y `_load_worker_target` de CAYU 0.28.0 sobre el pyproject.toml real del proyecto. Comprueba que el CLI resuelve el nombre `specification`, obtiene el entry point `operations.specification_worker:run_specification_worker`, respeta el proceso único declarado y carga exactamente la función implementada. Esto verifica descubrimiento y resolución de la configuración por el CLI; no simula ni afirma todavía el arranque de un proceso supervisado ni un despliegue. La prueba de ejecución directa del worker continúa separada.

### Corrección del contrato de entrada del worker — 2026-12-27

La prueba de descubrimiento por el CLI nativo encontró que el entry point público aceptaba argumentos opcionales de test además de `(app, stop)`. CAYU 0.28.0 valida estrictamente dos parámetros posicionales requeridos. Se separó el runner acotable de pruebas (`_run_specification_worker`) del entry point público (`run_specification_worker(app, stop)`), que delega al mismo runner y conserva TaskStore, leases y recuperación. El test de ejecución usa el helper interno; la prueba de descubrimiento carga y valida el entry point público. No se añade otro worker runtime.

### Punto de entrada de aplicación OPC → SCC — 2026-12-28

Se añadió `operations/specification_service.py` y se exportó `execute_specification_engineering` desde el composition root `cayu-app/app.py`. Este punto de entrada recibe el `SpecificationPromptPlan` inmutable preparado por el Project Director, construye de forma diferida `SCCDispatchClient.from_environment()` (o acepta un cliente equivalente inyectado para pruebas) y delega en el coordinador nativo existente. El recorrido exige que el recibo confirme `scc_design_artifact_persisted=true` y un `artifact_id`; además rechaza cualquier resultado que conceda aprobación, cree Snapshot o habilite ejecución.

La construcción de `build_app()` sigue siendo hermética: no necesita credenciales SCC al importar ni al crear una app de pruebas. La integración no crea worker, cola, coordinador, store, endpoint ni autoridad adicionales.

**Límite pendiente:** el composition root ahora expone el punto de entrada contractual, pero el Project Director todavía debe invocarlo cuando entregue el plan. El endpoint actual confirma el `artifact_id` de la escritura SCC; aún falta un readback autenticado de SCC SQLite que recupere el artefacto y verifique su digest y referencias. Las pruebas del nuevo punto de entrada deben pasar CI antes de declarar este handoff validado.



### Handoff de Project Director — compilación y ejecución en una sola entrada — 2026-12-28

Se amplió `operations/specification_service.py` con `compile_and_execute_specification_engineering()`. El punto de entrada recibe el `ProjectContext`, ruta, secciones tipadas y referencias de modelo/política/herramientas suministradas por el caller confiable; compila el plan mediante `compile_specification_prompt_plan()` y entrega exactamente ese plan al servicio de ejecución existente. Se admite inyección de `AgentDirector` y cliente SCC para pruebas.

El composition root exporta ambos entrypoints. Se añadió una prueba que verifica orden de compilación → ejecución, identidad del plan transferido y propagación de referencias/cliente/timeout. No se inventan secciones ni contexto de proyecto.

**Límite exacto:** ya existe un handoff callable de extremo a extremo desde los datos tipados del Project Director hasta el coordinador CAYU y la publicación SCC. No se ha localizado ni conectado todavía un caller de ciclo de vida/servicio que invoque automáticamente esta función al alcanzar la etapa correspondiente. Tampoco existe readback autenticado independiente del artefacto en SCC SQLite. El nuevo HEAD debe superar CI antes de considerar validada esta conexión.



### Readback autenticado SCC — 2026-12-28

Se añadió `DesignStandardStore.get_artifact()`, que recupera el registro durable y verifica el SHA-256 del JSON persistido antes de devolver contenido, identidad, versión, propietario, referencias y estado de revisión. SCC expone `GET /v1/design/artifacts/{artifact_id}` con permiso independiente y de solo lectura `design:read`. El cliente OPC/CAYU adjunta un token workload nuevo también en esta operación.

El coordinador incorpora al recibo el digest canónico del contenido SCC y las referencias esperadas. El servicio de especificaciones recupera el artefacto por su ID y compara identidad, proyecto, tipo, digest, referencias y estado DRAFT. Si la lectura falla o difiere, la operación falla cerrada.

La nueva capacidad requiere conceder explícitamente `design:read` al principal workload de lectura en el deployment; no se amplían permisos existentes automáticamente. Las pruebas de store, transporte y servicio están añadidas. **CI del HEAD que contiene estos cambios pendiente.**


## 12. Validación de publicación SCC y replay — 2026-12-28

El commit `4aa5daf5daf641d4e1fa37ccba23fcf8b9bebdf8` pasó el workflow `52317770963` con 4/4 jobs SUCCESS. La prueba multiproceso de `cayu-app/tests/test_specification_contribution_worker.py` valida worker CAYU separado, SCC HTTP separado, dos especialistas, workload HMAC, persistencia SQLite SCC, readback de contenido/digest/evidence refs y replay exacto sin duplicar tareas ni artefactos.

El resultado permanece limitado a la publicación y recuperación de `REQUIREMENTS_SPECIFICATION` en estado DRAFT. No demuestra aprobación, Snapshot, autorización, dispatch ni aceptación.

### Brecha A6/A7 y contrato de contexto SCC — 2026-12-28

- A6 (`PRODUCT_DEFINITION`) requiere `requirements`, `scope`, `success_metrics`, `out_of_scope`, `acceptance_criteria`, `prioritization`, `traceability` y `evidence_refs`.
- A7 (`UX_UI_ARCHITECTURE`) requiere `ux`, `ui`, `architecture`, `adr_refs`, `accessibility`, `usability_validation`, `architecture_quality_attributes`, `design_system_refs` y `evidence_refs`.
- La API de contribución workload permite `REQUIREMENTS_SPECIFICATION` para A6 y `UX_UI_DESIGN`, `ARCHITECTURE_DESIGN`, `ADR_REGISTER` para A7. Los demás tipos siguen fuera del allowlist; la API de fases conserva los permisos SCC especializados. No se amplía la autoridad de los agentes.

Se incorporó el contrato de lectura `scc.specification.context.v1` en el `LifecycleContextAssembler` existente:

1. Lee el intake exacto por `project_id + request_id`, verifica su SHA-256 y conserva la ruta A seleccionada.
2. Comprueba el progreso persistido de las doce fases A. Solo entrega A6 cuando A1–A5 están aceptadas; solo entrega A7 cuando A1–A6 están aceptadas. Una fase rechazada, bloqueada o ya aceptada no se reabre por este endpoint.
3. Ensambla objetivo, revisión publicada del plan, tarea, memoria del proyecto y contexto de ciclo de vida desde los propietarios SCC existentes.
4. Emite un envelope de solo lectura con digest global, digest del intake y digest del progreso. No crea evidencia de fase, no acepta artefactos, no congela Snapshot y no autoriza ejecución.

La API expone `POST /v1/specification/context` mediante identidad HMAC de workload, binding activo de `MotorRegistry` y permiso explícito `specification:context:read`. Ese permiso debe concederse expresamente en la configuración del principal workload; no se añade automáticamente. La lectura utiliza los stores de memoria y Project Director existentes sobre la misma SQLite canónica. No crea un almacén adicional.

En CAYU:

- `SCCDispatchClient.get_specification_context()` consume el endpoint con un token workload nuevo.
- `compile_and_execute_specification_engineering_from_scc()` verifica los digests, la identidad exacta de proyecto/solicitud/objetivo/plan/tarea y las precondiciones de ruta antes de construir el `ProjectContext`.
- Los campos que no constan en SCC se marcan como `UNSPECIFIED` y se registran en `unknowns`; no se inventan dominio, industria, jurisdicción ni grupos de usuarios.
- El entrypoint utiliza el Agent Director y coordinador CAYU existentes. No crea worker, cola, motor ni store paralelo.

### A7 — publicación tipada bajo SCC (2026-12-28)

Se amplió el allowlist de contribución workload, sin ampliar su autoridad, para admitir exclusivamente los tipos A7:

- `UX_UI_DESIGN`: UX, UI, accesibilidad, validación de usabilidad y referencias del sistema de diseño.
- `ARCHITECTURE_DESIGN`: arquitectura y atributos de calidad.
- `ADR_REGISTER`: referencias de decisiones arquitectónicas.

El endpoint `POST /v1/design/artifacts` valida en servidor el tipo permitido, los campos tipados requeridos, el objeto de contenido, las referencias de evidencia y el digest SHA-256 del bundle. El cliente OPC aplica el mismo allowlist. Los artefactos se persisten mediante `DesignStandardStore.record_artifact()` y se leen de vuelta para verificar identidad, contenido, referencias, estado DRAFT y digest.

CAYU expone `publish_a7_specification_artifacts_from_scc()`. Esta frontera exige los tres artefactos tipados y evidencia no vacía, recupera el contexto A7 desde SCC, verifica su digest y la vinculación exacta proyecto/solicitud/objetivo/plan/tarea, calcula un digest común de bundle y publica los tres artefactos en DRAFT. La operación no crea registro de fase, no marca A7 READY, no acepta la fase y no crea Snapshot ni autorización.

La validación A6 del endpoint conserva el payload canónico producido por `build_requirements_artifact_payload()` (`scc.design-package.requirements-from-opc.v1`), en lugar de exigir campos de dominio en el nivel superior que el adaptador no publica. La validación A7 se aplica por tipo y exige el conjunto de campos correspondiente.

**Límite que permanece:** este incremento implementa el contrato de publicación tipada, no la generación de los tres contenidos. El caller debe entregar resultados reales de los especialistas. La conexión automática del caller al ciclo de vida y la generación mediante Agent Director siguen pendientes; no se debe rellenar contenido con valores de ejemplo para aparentar una E2E.

**Alcance todavía parcial:** la entrada de ejecución de especialistas y publicación de `REQUIREMENTS_SPECIFICATION` está habilitada para A6. Para A7 ya existe una frontera de publicación tipada DRAFT para `UX_UI_DESIGN`, `ARCHITECTURE_DESIGN` y `ADR_REGISTER`, pero todavía no está conectada a la generación de los contenidos por Agent Director. No se etiqueta A7 como una especificación de requisitos.

**Integración runtime pendiente:** el entrypoint es callable y está exportado desde `cayu-app/app.py`, pero todavía no se ha conectado un caller de ciclo de vida que lo invoque automáticamente al alcanzar A6. Tampoco se ha demostrado la cadena completa de publicación tipada y vinculación a evidencia A6/A7. SCC conserva revisión, decisión y aceptación. La E2E multiproceso sigue pendiente.



## 13. Impact Analysis: AS-IS/TO-BE, dependencias y regresión — 2026-12-28

Se endureció `specification_analysis.py` para que el análisis de impacto no dependa solo de que un agente declare componentes o dependencias:

- Cada impacto de componente expone el estado **AS-IS** (versión, dependencias e interfaces existentes) y **TO-BE** (dependencias declaradas, interfaces, migración y rollback).
- En B y C, el activo existente se resuelve contra el baseline aprobado y se incorpora al análisis de sus requisitos; no se confía únicamente en que el especialista repita el `component_ref`.
- Las referencias de dependencias TO-BE deben existir en el baseline o entre los componentes declarados por el bundle. Las referencias sin resolver bloquean.
- Una modificación de componente o interfaz existente exige al menos una prueba de regresión de baseline con estado `PASS`, independientemente de que el cambio sea FEATURE, BUGFIX, REFACTOR, HOTFIX o DEPRECATE.
- Eliminar dependencias requiere pasos de migración explícitos. Un conjunto vacío de dependencias solo significa eliminación cuando `component_dependency_set_declared=true`; si no, el estado TO-BE queda sin declarar y requiere revisión.
- Los activos del baseline deben tener una correspondencia inequívoca con un componente.

Para conservar compatibilidad del contrato `scc.specification.contribution.v1`, el nuevo indicador opcional se omite del payload canónico cuando es `false`. Así no altera los digests anteriores. Se conserva cuando es `true`, para declarar explícitamente una eliminación.

**Límite que permanece:** la compatibilidad hacia atrás de interfaces sigue en `UNKNOWN` cuando no existe un contrato TO-BE verificable. El analizador no declara compatibilidad por ausencia de evidencia. La construcción del baseline desde lecturas autenticadas de SCC, la comparación real de contratos de interfaz y la ejecución de pruebas todavía requieren integración. La capacidad no se declara completa ni E2E.


## 14. Trazabilidad durable de asignación a verificación planificada — 2026-12-28

El coordinador nativo CAYU conserva ahora, dentro del bundle publicado en ArtifactStore, un mapa `scc.specification.task-traceability.v1` por asignación real del Agent Director:

- task_id de CAYU;
- section_id y agent_id asignados;
- manifest_id y manifest_digest_sha256;
- contribution_id y contribution_digest_sha256;
- requirement_ids producidos por esa contribución;
- planned_verification_case_ids derivados de los criterios de aceptación de esos requisitos.

El recibo de publicación devuelve la cardinalidad y el digest determinista del mapa. El ensamblador falla si una asignación no tiene requisitos vinculados a casos de verificación o si el mapa no cubre exactamente todas las contribuciones.

**Límite deliberado:** los casos son planificación de verificación, no pruebas ejecutadas. El estado se registra explícitamente como `NOT_EXECUTED`; la revisión SCC permanece `PENDING_SCC_REVIEW`. No se atribuyen ejecución, evidencia runtime ni aceptación. El siguiente enlace debe incorporar el resultado real del runner y su evidencia durable, conservando la identidad de task, requisito y caso.


### Endurecimiento de trazabilidad exacta — 2026-12-28

El normalizador de trazabilidad del coordinador CAYU valida ahora la relación exacta entre cada tarea Director y su contribución especialista: digest de contribución conocido y único, contribution_id coincidente, conjunto completo (sin omisiones ni duplicados) de requisitos de esa contribución, identidad no vacía de sección/agente/manifiesto y al menos un caso planificado asociado al digest y requisito correctos. La cardinalidad final debe cubrir cada contribución exactamente una vez.

Las pruebas añadidas ejercitan el resultado normalizado y rechazan cobertura parcial de requisitos y sustitución de identidad de contribución. Esta capa sigue siendo planificación; no declara ejecución de casos. El contrato scc.specification.verification-link.v1 existente exige por separado identidad de ejecución verificada, estado terminal, digest y readback del artefacto para que un requisito cuente como cubierto. La persistencia y reconciliación de esos enlaces con SCC todavía no queda implementada por este incremento.


### Identidad del worker CAYU en la trazabilidad — 2026-12-28

El resultado durable de la tarea nativa ya contiene executor_id y claim_generation. El coordinador ahora exige ambos campos antes de aceptar la contribución y los incorpora al registro scc.specification.task-traceability.v1. El normalizador vuelve a validar que executor_id sea no vacío y que claim_generation sea un entero positivo (no booleano). Así queda registrado qué identidad de worker CAYU declaró el resultado y bajo qué generación de claim se completó la tarea.

La prueba del worker verifica que el resultado persistido incluya la identidad scc-specification-* y la primera generación de claim; las pruebas del coordinador verifican el binding y rechazan generaciones inválidas.

**Límite de confianza:** estos campos proceden del resultado de tarea persistido por CAYU y de su worker nativo. No equivalen a una atestación criptográfica externa de proceso/host. Tampoco representan la ejecución de los casos de verificación del producto: verification_execution_status permanece NOT_EXECUTED hasta que exista un runner de pruebas real, resultado terminal y artefacto con readback verificado.


### Separación de verificación de requisitos y verificación de dispatch SCC — 2026-12-28

La inspección del contrato vigente de SCC confirma que POST /v1/design/verifications y la tabla design_verifications verifican la ejecución gobernada del Snapshot: enlazan snapshot_id/digest, authorization_id, intent_id y evidencia del dispatch CAYU. No son un almacén genérico para cada test_case_id de la especificación.

Por tanto, no se reutiliza ni se amplía esa tabla para almacenar resultados de pruebas de requisitos. Hacerlo mezclaría dos niveles de control distintos: (1) verificación técnica de requisito/caso y (2) verificación SCC de que el dispatch autorizado del Snapshot terminó correctamente. La integración futura debe persistir los enlaces de verificación de requisitos como evidencia/artefactos del expediente y después referenciarlos en las fases SCC correspondientes, manteniendo intacto el contrato de verificación de dispatch y el gate de aceptación.


### Validación exacta de resultados contra casos planificados — 2026-12-28

Se amplió el contrato existente `scc.specification.verification-link.v1` en `packages/opc_agents/src/opc_agents/specification_verification.py` con `validate_verification_case_links()`.

La nueva puerta exige correspondencia exacta entre el conjunto de `SpecificationTestCase` publicado y los enlaces de resultado: un enlace por caso, sin faltantes, extras ni duplicados. Además compara `test_case_id`, `requirement_id`, `contribution_digest_sha256` y scope project/request/route. La mera coincidencia del requisito ya no basta para declarar trazabilidad.

Se añadieron pruebas para:
- aceptación de un enlace con identidad exacta;
- rechazo de digest de contribución sustituido;
- rechazo de cobertura incompleta;
- rechazo de un caso inventado aunque apunte a un requisito válido.

El validador sigue siendo deliberadamente pasivo: no ejecuta el runner ni crea evidencia. Los enlaces solo podrán construirse después de obtener identidades reales del runner, resultado terminal, ArtifactStore y readback. La verificación SCC del dispatch del Snapshot continúa separada.


La vinculación de evidencia se endureció con tres identidades adicionales obligatorias: `executor_id`, `claim_generation` y `artifact_store_id`. El enlace de verificación debe conservar el worker CAYU y su generación de claim, además del almacén exacto donde se leyó el artefacto. Se rechazan generaciones booleanas, no enteras, cero o negativas. Los valores deben proceder del resultado durable de CAYU y de los metadatos de readback; no deben derivarse del contenido de la prueba.


### Adaptador de evidencia de verificación — 2026-12-29

Se añadió `build_specification_verification_link()` al módulo de contrato existente `packages/opc_agents/src/opc_agents/specification_verification.py`; no se creó un segundo módulo ni un segundo worker. El adaptador exige un resultado durable tipado `scc.specification.verification-task-result.v1` y un readback tipado `scc.specification.verification-readback.v1`. Comprueba que proyecto, request, ruta, requisito, digest de contribución y test case coincidan con el `SpecificationTestCase` planificado; comprueba además task ID, runtime execution ID, executor ID, claim generation, estado terminal y resultado contra los metadatos del artefacto; finalmente calcula SHA-256 sobre los bytes efectivamente leídos.

El resultado de contribución de especialistas `scc.specification.execution-result.v1` se rechaza expresamente: completar una contribución no demuestra ejecutar un caso de prueba. El adaptador tampoco crea tareas, ejecuta comandos, persiste enlaces, atesta criptográficamente el host ni aprueba el expediente. Es la frontera de construcción del enlace una vez que un runner real haya producido resultado y evidencia durable con esos contratos. **Pendiente:** definir/implementar el runner de casos, su task type CAYU y la publicación/readback de cada evidencia; integrar luego los enlaces al bundle de evidencia técnica sin reutilizar `POST /v1/design/verifications`, que sigue reservado a la verificación SCC del dispatch autorizado.


### Contrato de runner confiable — 2026-12-29

Se amplió el módulo existente `specification_test_cases.py` con `SpecificationVerificationRunnerRegistry`, `SpecificationVerificationOutcome` y `execute_specification_test_case()`. El registro solo acepta callables inyectados explícitamente con identificadores `scc.verification.runner.*`; no hace imports dinámicos, no ejecuta shell y no interpreta el criterio de aceptación ni el método de verificación como código. El resultado exige el ID exacto del caso planificado, un `runtime_execution_id`, estado terminal, resultado tipado y evidencia binaria no vacía limitada a 1 MiB.

Esta es una frontera segura para conectar implementaciones confiables, no un runner productivo ya disponible. No se registra ningún ejecutor por defecto, no se ha añadido una tarea CAYU de verificación ni se ha conectado el ArtifactStore. El siguiente paso requiere implementar un runner concreto con interfaz de dominio explícita (por ejemplo, contrato HTTP o pruebas de componente), inyectarlo desde configuración confiable y ejecutarlo mediante una tarea CAYU nativa separada de la tarea de contribución. No se debe convertir texto natural de agentes en comandos ejecutables.


### Publicación y readback de evidencia por caso — 2026-12-29

Se añadió `persist_specification_verification_evidence()` al módulo de contrato
existente `specification_verification.py`. La función recibe un resultado
durable tipado de tarea de verificación CAYU, bytes de evidencia acotados a
1 MiB, content type y entorno confiable. Deriva un artifact_id determinista
del par task_id/test_case_id, publica en ArtifactStore con metadatos de scope,
requisito, contribución, ejecución y claim del worker, y realiza readback del
artefacto exacto. Solo devuelve `scc.specification.verification-readback.v1`
si coinciden bytes, SHA-256, identidad del artefacto y todos los metadatos
relevantes.

Se añadieron pruebas de publicación/readback correcto, alteración de bytes y
rechazo del contrato de contribución como resultado de verificación.

**Límite:** esto no ejecuta pruebas ni crea el resultado durable de CAYU. El
task type/worker nativo de verificación y un runner concreto confiable siguen
pendientes. La evidencia publicada solo podrá vincularse mediante
`build_specification_verification_link()` cuando exista un resultado real
producido por esa tarea. No se reutiliza el worker de contribuciones ni el
endpoint SCC de verificación del dispatch.


### Autoridad de identidad de ejecución — 2026-12-29

Se corrigió la frontera del resultado: `SpecificationVerificationOutcome`
ya no acepta `runtime_execution_id`. El nuevo
`build_specification_verification_task_result()` construye el contrato durable
`scc.specification.verification-task-result.v1` usando el caso planificado,
el resultado del runner y el contexto confiable del worker CAYU. El campo
`runtime_execution_id` queda ligado a `task.id`; `executor_id` y
`claim_generation` proceden del claim activo. La evidencia binaria no se
incluye en el JSON persistido de la tarea: se mantiene separada para su
publicación en ArtifactStore y readback.

Se añadieron pruebas para comprobar que el runner no puede elegir la identidad
de ejecución, que el ID coincide con la tarea CAYU y que la generación de claim
inválida se rechaza. Esto corrige la autoridad del contrato, pero no implementa
todavía el worker: este deberá llamar al constructor con `task.id`,
`worker_id` y `task.claim_generation` reales.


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


## 2026-12-29 — Orquestación de verificación por plan exacto

Se añadió `execute_planned_specification_verifications()` en `cayu-app/operations/specification_coordinator.py` como operación posterior y separada de la publicación del bundle. Recibe los casos tipados del plan inmutable y un mapa explícito `test_case_id -> runner_id`; rechaza asignaciones incompletas o con claves adicionales antes de acceder al TaskStore; encola tareas idempotentes `scc.specification.verify`; espera sus resultados durables; reconstruye enlaces tipados y exige cobertura exacta mediante `validate_verification_case_links()`.

El recibo `scc.specification.verification-execution-receipt.v1` distingue ejecución satisfactoria de ejecución completada con fallos, identifica requisitos cubiertos/no cubiertos y mantiene `PENDING_SCC_REVIEW`, `approval_granted=false`, `snapshot_created=false` y `execution_authorized=false`. No modifica retroactivamente el bundle publicado ni convierte una ejecución técnica en aprobación de gobierno.

Se añadieron pruebas focalizadas para exigir asignación exacta de runners antes de tocar TaskStore, separación del flujo de contribución/dispatch y contrato async explícito. Commit de implementación `669115cdf5fdd4798d9131ecf88ac36c54350d4b`; commit de tests `4c64f06d8add87b699c014f01a69f45394e562b4`.

Límite: el sistema todavía necesita que el supervisor arranque el worker de verificación con un `SpecificationVerificationRunnerRegistry` confiable y que la capa de orquestación proporcione la asignación de runner aprobada. No hay runner de dominio integrado por defecto. No se han ejecutado estos tests ni CI para el HEAD actual.
