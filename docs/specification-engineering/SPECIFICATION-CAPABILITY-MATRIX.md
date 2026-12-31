# Specification Engineering — matriz de capacidades y brechas

**Estado:** matriz de integración; no declara ejecución runtime no demostrada.  
**Rama de referencia:** `feat/p1-p10-world-class-foundation`  
**Base:** contrato común `scc.specification.contribution.v1`, planificador `scc.specification.prompt_plan.v1`, contratos nativos de A/B/C y catálogo OPC existente.

## 1. Criterio de lectura

- **Cubierto:** existe un contrato, plantilla, validador o mecanismo implementado y comprobable en código.
- **Parcial:** existe una parte del mecanismo, pero falta conexión, cobertura o evidencia operacional.
- **Pendiente:** no existe implementación demostrada en la rama.
- Una habilidad metodológica documentada no equivale a una habilidad autónoma ejecutada por un agente.
- Un prompt compilado no equivale a una invocación de modelo ni a una tarea ejecutada por CAYU.
- Una contribución válida no equivale a un expediente de ruta aceptado por SCC.

## 2. Matriz transversal de capacidades

| Capacidad | Base SCC-CAYU existente | Agentes OPC que pueden cubrirla | Estado comprobable | Brecha |
|---|---|---|---|---|
| Specify / estructurar requisitos | Plantillas A/B/C y `SpecificationRequirement` | `sdlc.business_analyst`, `sdlc.solution_architect` | PARCIAL | Ejecutar especialistas desde CAYU y convertir sus salidas en contribuciones validadas. |
| Baseline / inventario AS-IS | Contrato Route B B1 y plantillas B/C | `sdlc.solution_architect`, especialistas de dominio, `sdlc.documentation` | PARCIAL | Captura verificable de fuentes reales; el contrato por sí solo no inspecciona repositorios ni activos. |
| Clarify / gestión de incertidumbre | Campos assumptions/unknowns, preguntas abiertas y estados de evidencia | `sdlc.business_analyst`, especialistas de dominio | PARCIAL | Ciclo de aclaración con preguntas al solicitante y revalidación de la versión corregida. |
| Analyze / consistencia e impacto | Contrato común valida IDs, referencias y dependencias; Route B modela impacto y regresión | `sdlc.solution_architect`, `sdlc.qa`, `sdlc.security` | PARCIAL | Análisis automatizado de contradicciones, cobertura, compatibilidad y dependencias entre requisitos y componentes. |
| Checklist / calidad | Criterios de aceptación y validadores nativos A/B/C | `sdlc.qa`, `scc.reviewer` | PARCIAL | Orquestar checklist por ruta y producir hallazgos vinculados a campos y evidencias exactas. |
| Converge / ensamblaje | `assemble_specification_bundle` con digest determinista | `sdlc.solution_architect`, `sdlc.documentation` | PARCIAL | Adaptar el bundle al constructor nativo de cada ruta; no generar valores obligatorios que no estén respaldados. |
| Revisión independiente | Revisores y gates SCC existentes en contratos de dominio | `sdlc.qa`, `scc.reviewer`, Red Team existente cuando aplique | PARCIAL | Integrar revisión técnica como etapa del workflow; la decisión SCC sigue siendo externa al agente. |
| Descomposición en encargos | CAYU Task API, `TaskCreate`, TaskStore y worker nativo | Agent Director + especialistas OPC | IMPLEMENTADO INICIAL | Se registra `scc.specification.contribute`; enqueue usa task_id determinista y rechaza colisión de contenido. Falta plan-level batch orchestration. |
| Trazabilidad requisito → prueba → evidencia | `SpecificationVerificationLink`, validación de identidad y digest, resultados PASS/FAIL/BLOCKED | `sdlc.qa`, especialistas técnicos | PARCIAL | Integrar enlaces validados con tareas reales, readback de ArtifactStore y registro durable del expediente; aún no hay cobertura E2E persistida. |

## 3. Especialización por ruta

| Ruta | Contrato canónico que debe conservarse | Especialistas existentes candidatos | Qué debe producir el proceso | Gate que no puede saltarse |
|---|---|---|---|---|
| A — producto nuevo | Product Blueprint / fases A y sus precondiciones | Business Analyst, UX/UI, Solution Architect, Security, QA, DevOps, Documentation y especialistas de dominio | Requisitos de producto, journeys, arquitectura conceptual, interfaces, NFR, pruebas, riesgos y evidencia | Los gates previos de A, incluido el expediente y revisión de preinversión exigidos por Stage 3; revisión SCC separada. |
| B — producto existente | `RouteBInput`, B1–B7 y revisión digest-bound | Solution Architect, QA, Security, DevOps, Documentation y especialistas del activo | Baseline AS-IS, hallazgos con evidencia, alternativas, estrategia, TO-BE, impacto, cambios y regresión | B1 read-only; cada etapa posterior requiere dossier y aceptación exacta del predecesor. B5 no se confunde con diseño. |
| C — encargo híbrido | `RouteCStageInput`, C1–C12 y workstreams persistentes | Business Analyst, Solution Architect, UX/UI, Security, QA, DevOps, Documentation y especialistas por workstream | Especificación integrada, baseline de existentes, capacidades nuevas, contratos entre workstreams y trazabilidad cruzada | Mantener partición NEW/EXISTING/SHARED; decisiones SCC por workstream y Snapshot/autorización exactos en las fases correspondientes. |

Los especialistas listados son roles ya existentes en el catálogo OPC, no una propuesta para crear agentes nuevos. La selección final debe validar el catálogo y el contexto de cada proyecto; no debe asumir que todo rol es necesario en todas las solicitudes.

## 4. Patrones externos y su incorporación

| Referencia | Patrón aprovechado | Ubicación funcional en SCC-CAYU | No incorporar |
|---|---|---|---|
| GitHub Spec Kit | SDD, specify, plan, tasks, analyze, checklist, presets | Plantillas, contrato de contribución, plan de prompts y revisión | CLI y lifecycle paralelo |
| Spec Kitty | Paquetes de trabajo, revisión, trazabilidad y aislamiento | Descomposición en tareas CAYU con scope y evidencia | Coordinador, tablero, worktree manager y runtime paralelo |
| Docker Sandbox Kit Spec | Contratos de capacidades y conformidad | Contratos de entorno y pruebas de conformidad donde una tarea requiera aislamiento | Sandbox runtime dentro del generador de especificaciones |
| Spec Kit Agent Skills | baseline, clarify, analyze, checklist, converge | Instrucciones y tareas de especialistas existentes | Copiar integraciones completas por cada agente/runtime |
| Spec Kit Extensions / MartyBonacci | impact analysis, bugfix, modify, refactor, hotfix, deprecate | Clasificación de intervención y análisis de impacto, principalmente B/C | Comandos/scripts sin adaptación a los contratos y gates SCC |

## 5. Límites de adaptación de los contratos

### Ruta A

El bundle común no contiene por sí solo todos los campos de `BlueprintInput`. No puede inventar usuarios, journeys, arquitectura, viabilidad ni la evidencia/revisión de preinversión requerida. El adaptador A debe exigir esos datos y sus precondiciones; si faltan, debe devolver una brecha estructurada, no fabricar un Blueprint.

### Ruta B

El bundle común no sustituye `RouteBInput`. B exige identidad y versión del producto, deliverables exactos por etapa, registro de evidencia con fecha/método/estado de verificación y cadena de revisiones aceptadas. El adaptador B debe conservar la distinción OBSERVED / INFERRED / ASSUMED / UNKNOWN y nunca declarar VERIFIED una fuente solo porque un agente la cite.

### Ruta C

El bundle común identifica workstreams y requisitos, pero no sustituye `RouteCStageInput`. El adaptador C debe conservar la partición y sus owners, scope, dependencias, deliverables exactos por fase, evidence refs, interfaces, decisiones SCC, Snapshot, autorización e intent según la etapa. No debe convertir la recomendación del agente en una decisión SCC.

## 6. Integración runtime pendiente

La composición actual de `cayu-app/app.py` registra tipos y agentes; `operations/opportunity_worker.py` demuestra el patrón de worker nativo para el tipo de tarea de oportunidades. No se debe reutilizar ese handler especializado para especificaciones ni modificar su semántica.

El siguiente incremento runtime debe:

1. Declarar un tipo de tarea de especificación en el registro nativo de CAYU, con schema estricto y referencias a proyecto, request, ruta, sección, assignment y manifest digest.
2. Encolar una tarea por sección mediante la API nativa de CAYU, con identidad determinista e idempotencia.
3. Invocar al agente asignado mediante el workflow/step API público de CAYU; validar la salida como `SpecificationContribution`.
4. Reunir contribuciones por proyecto/request/ruta y ensamblar el bundle; rechazar IDs, scope, digest o evidencia inconsistentes.
5. Adaptar el bundle al contrato nativo A/B/C únicamente cuando se disponga de todos los datos y gates de entrada.
6. Publicar artefactos/evidencias por los mecanismos existentes y someter el resultado a revisión técnica y decisión SCC.

No se añadirá un nuevo scheduler, worker pool, workflow engine, registry, base de datos ni autoridad de aprobación. La persistencia gobernada seguirá en el Design Standard/SQLite existente.

## 7. Criterios de cierre

Specification Engineering solo podrá declararse integrado cuando CI y E2E demuestren, como mínimo:

- Cada tarea conserva project_id, request_id, route, section_id, agent_id, assignment y manifest digest.
- El agente produce una salida estructurada que valida contra `scc.specification.contribution.v1`.
- Las contribuciones ensambladas conservan un digest reproducible y rechazan mezcla de proyectos/rutas, IDs duplicados y dependencias irresolubles.
- El adaptador nativo de A, B o C invoca el constructor real y supera sus validadores sin omitir gates.
- Cada requisito aprobado queda relacionado con una tarea, una prueba y evidencia verificable.
- Los retries no duplican tareas ni artefactos; la recuperación conserva la identidad y los digests.
- La decisión SCC, Snapshot y autorización permanecen fuera de la autoridad de los agentes.
- La aceptación final está vinculada al digest exacto del resultado y a evidencias de ejecución recuperables.

**Estado final de esta matriz:** describe cobertura existente y brechas. No afirma que invocación automática, persistencia del expediente, trazabilidad completa o E2E estén implementados.

## 8. Primer circuito de ejecución individual incorporado

Se implementaron los siguientes componentes en la rama:

- `cayu-app/operations/specification_tasks.py`: schema y registro del tipo de tarea `scc.specification.contribute`, más enqueue idempotente por ID determinista.
- `packages/opc_agents/src/opc_agents/cayu_specification_workflow.py`: workflow de una asignación; verifica manifest y assignment, invoca al especialista por `step()` y exige salida estructurada.
- `cayu-app/operations/specification_worker.py`: handler y worker nativo con leases, recuperación de abandonadas y validación tipada del resultado.
- `cayu-app/app.py`: registro del tipo de tarea desde el composition root.
- `cayu-app/tests/test_specification_contribution_worker.py`: prueba scripted del registro, enqueue repetido y ejecución individual.

Esto mueve la capacidad de prompt planning a ejecución de una contribución real dentro de CAYU. No completa el ciclo multiagente ni el ensamblaje de bundles. La persistencia durable actual es el resultado de la tarea CAYU; no equivale a persistencia gobernada de expediente en Design Standard.

### Brechas siguientes

1. Ejecutar múltiples asignaciones de un mismo plan y reunir sus resultados con detección de faltantes y duplicados.
2. Ensamblar contribuciones con `assemble_specification_bundle` y persistir el bundle de forma durable usando el mecanismo de artefactos existente, con readback/digest.
3. Implementar adaptadores A/B/C que conviertan los datos suficientes a sus inputs nativos, sin rellenar datos ausentes ni saltar gates.
4. Añadir pruebas de recuperación/retry que demuestren que no se duplica ni se mezcla una contribución de otro digest.
5. Vincular requisito, tarea, prueba y evidencia de ejecución.


## 9. Hallazgo de CI y corrección de compatibilidad JSON

El primer test de ejecución individual falló en TaskCreate porque CAYU valida que todo el input sea JSON-compatible. La validación cayu check había pasado; el fallo se produjo al crear la tarea desde los artefactos tipados del Agent Director. Se añadió normalización recursiva y explícita en operations/specification_tasks.py antes de TaskCreate. La corrección no relaja el schema ni la validación de CAYU y rechaza tipos no soportados. El test de integración existente es la verificación de regresión; el estado solo se considera corregido cuando el job cayu-app del nuevo commit termina SUCCESS.


## 10. Observabilidad del worker de contribución

El run posterior a la normalización JSON mostró que la tarea se creaba pero terminaba FAILED. Se incorporó logging JSONL acotado en el worker para distinguir claim, fallo de ejecución y completion, registrando el tipo y mensaje de excepción sin volcar prompts ni contenido del especialista. El test aporta el estado durable completo cuando falla. El objetivo es diagnosticar la causa real sin debilitar los controles de CAYU.


## 11. Registro del worker en CAYU

La configuración de CAYU ya declaraba el worker de oportunidades, pero no el worker de especificaciones. Se añadió el entry point de run_specification_worker y una instancia en tool.cayu.worker_processes. Esto cubre la integración de configuración que faltaba entre el export Python y el supervisor CAYU. No se afirma despliegue operativo: falta validar en CI y demostrar que el supervisor descubre e inicia ambos workers en el modo de ejecución previsto.

### Durable result serialization correction (2026-12-27)

The first native specialist execution reached result persistence but CAYU rejected the result as non-portable JSON (`invalid_json_type`, path `$ /#11/#7` in the durable diagnostic; the actual payload location is the nested contribution requirements). The cause was `dataclasses.asdict()` preserving tuple-valued contract fields. The worker now recursively normalizes the complete execution result to JSON-native objects before `complete_managed_task`; a regression assertion checks that requirements and their reference arrays are lists after durable readback. This does not alter the contribution contract, task ownership, approval boundary, or persistence backend. CI must still verify the change before this execution path is considered validated.

## 12. Regresión de descubrimiento del worker por CAYU CLI

Se añadió una prueba contra las funciones nativas `resolve_worker_project` y `_load_worker_target` de CAYU 0.28.0. La prueba lee la configuración real del proyecto y verifica nombre, entry point, proceso único y resolución al callable implementado. Evidencia el descubrimiento y la carga del target por el CLI, pero no demuestra aún el arranque de un proceso hijo supervisado ni el despliegue productivo. La ejecución del worker y el readback durable siguen cubiertos por su prueba independiente.

## 13. Ajuste del contrato de entry point del worker

CI mostró que el CLI nativo exige una función async con exactamente dos parámetros requeridos: `(app, stop)`. El entry point anterior exponía opciones internas de prueba (`max_tasks`, `recover_abandoned`) y CAYU lo rechazó correctamente. Se separó el runner acotable de test del entry point público de dos argumentos. Ambos usan el mismo TaskStore y `run_task_worker`; no hay runtime paralelo. El nuevo test verifica que el CLI resuelve el callable con la firma admitida.

## 14. Contrato inicial de trazabilidad requisito–prueba–evidencia

Se añadió `packages/opc_agents/src/opc_agents/specification_verification.py` con el contrato `scc.specification.verification-link.v1`.

Cada enlace exige:
- identidad de proyecto, solicitud y ruta;
- ID estable del requisito y digest de la contribución;
- tarea CAYU, caso de prueba y ejecución runtime;
- artefacto durable y digest SHA-256 de su evidencia;
- resultado explícito `PASS`, `FAIL` o `BLOCKED`.

El validador rechaza enlaces cruzados de proyecto/solicitud/ruta, requisitos desconocidos, IDs de verificación duplicados y pares tarea/caso duplicados. Solo un enlace `PASS` contribuye a cobertura; ausencia de enlace, `FAIL` o `BLOCKED` no se cuentan como requisito cubierto.

Pruebas unitarias añadidas en `packages/opc_agents/tests/test_specification_verification.py` cubren digest estable, cobertura PASS, no cobertura FAIL/BLOCKED, digests inválidos, identidad cruzada, requisito desconocido y duplicados.

**Límite explícito:** esto implementa el contrato de enlace y su validación pura. Todavía no demuestra que el runner de pruebas genere esos enlaces, que se lean artefactos reales desde ArtifactStore ni que se persistan en el expediente gobernado. Por eso la capacidad permanece PARCIAL y no se declara trazabilidad E2E completa.


### Endurecimiento del criterio de cobertura — 2026-12-28

La revisión del primer contrato detectó un riesgo semántico: un registro con resultado `PASS` y campos de identidad/digest no vacíos no demuestra por sí solo que la ejecución haya sido verificada ni que el artefacto se haya recuperado correctamente. Se endureció `SpecificationVerificationLink` para exigir además:

- `execution_identity_verified=true`;
- `terminal_status=SUCCEEDED`;
- `artifact_readback_verified=true`.

La propiedad `satisfies_requirement` solo devuelve verdadero cuando concurren los cuatro criterios: resultado PASS, identidad verificada, ejecución terminal SUCCEEDED y readback de artefacto verificado. Los tests cubren también identidad no verificada, ejecución FAILED/CANCELLED, readback falso, flags no booleanos y estados no terminales.

Estos flags son afirmaciones del adaptador que construya el enlace, no evidencia autónoma. El adaptador futuro debe derivarlos exclusivamente de la verificación SCC y del readback efectivo de ArtifactStore; no debe aceptar valores declarados libremente por el agente. La integración de ese adaptador y la persistencia gobernada siguen pendientes. CI del HEAD endurecido aún debe ejecutarse.


## 15. Derivación determinista de casos de verificación — 2026-12-28

Se añadió `packages/opc_agents/src/opc_agents/specification_test_cases.py` con el contrato `scc.specification.test-case.v1` y la función `derive_specification_test_cases`.

El generador produce un caso por cada criterio de aceptación y conserva:
- proyecto, solicitud y ruta;
- ID del requisito;
- digest exacto de la contribución;
- criterio de aceptación;
- método de verificación;
- ID determinista derivado del contenido y su posición.

Un cambio en el digest de la contribución cambia la identidad del caso, evitando reutilizar silenciosamente un caso de una versión anterior. La derivación falla de forma cerrada si falta el criterio de aceptación, el método de verificación, la identidad de requisito, la ruta o el digest. No inventa criterios ni métodos.

**Límite:** esto genera un plan tipado de casos; no ejecuta pruebas ni genera enlaces de cobertura. La ejecución nativa, la evidencia SCC y el readback real siguen siendo el siguiente incremento. CI debe confirmar la implementación en el HEAD actual.


## 16. Plan de verificación publicado junto al bundle — 2026-12-28

El coordinador nativo `operations.specification_coordinator.execute_specification_plan` ahora deriva casos tipados a partir de cada requisito de cada contribución validada y los incorpora al mismo artefacto durable del bundle.

Contrato del plan: `scc.specification.verification-plan.v1`.

Cada caso conserva requisito, criterio de aceptación, método de verificación, identidad de proyecto/solicitud/ruta y digest de la contribución que lo originó. El recibo de publicación incluye el número de casos y el contrato del plan. El test del coordinador verifica el contenido recuperado del ArtifactStore y la presencia de casos ligados a los dos requisitos del escenario.

Esta decisión mantiene bundle y plan de verificación en una publicación atómica, con el mismo readback y digest de contenido. No crea un almacén ni una tarea adicional para almacenar planes.

**Límite:** los casos quedan derivados y publicados, no ejecutados. Un texto de método de verificación no identifica automáticamente un ejecutor confiable. La ejecución requiere un catálogo explícito de ejecutores admitidos y una correspondencia validada entre método, tipo de prueba, entorno y autoridad de ejecución. Hasta entonces no se generan enlaces PASS ni cobertura de requisitos.


## 17. Análisis estructural de consistencia y gate de convergencia — 2026-12-28

Se añadió `packages/opc_agents/src/opc_agents/specification_analysis.py`. El analizador trabaja sobre un `SpecificationBundle` validado y produce un informe determinista vinculado al digest exacto del bundle.

Controles implementados:
- detección de ciclos en dependencias entre requisitos, clasificados como BLOCKER;
- detección de declaraciones normalizadas idénticas bajo IDs distintos, clasificadas como REVIEW;
- identificadores de hallazgo y digest reproducibles;
- estados CONSISTENT, REVIEW_REQUIRED y BLOCKED.

El coordinador incorpora el informe al mismo artefacto que el bundle y el plan de verificación. La publicación se bloquea ante ciclos de dependencia. Los posibles duplicados no se eliminan automáticamente ni se resuelven por el modelo: requieren revisión independiente. El test del coordinador comprueba que el recibo contiene el estado y digest del análisis.

**Límite:** esto es análisis estructural determinista, no análisis semántico completo de contradicciones. No declara que dos requisitos sean compatibles solo porque no tengan un ciclo o texto duplicado. La revisión semántica y la convergencia aprobada siguen requiriendo revisión especializada y decisión SCC. Los adaptadores nativos A/B/C siguen pendientes.


## 18. Adaptador nativo de Route A — 2026-12-28

Se incorporó `adapt_route_a_blueprint()` en `specification_route_adapters.py`. Traduce requisitos tipados del bundle a `ProductRequirement`, preserva las referencias de evidencia y llama al constructor nativo `build_product_blueprint()`.

El adaptador valida ruta e identidad proyecto/solicitud antes de traducir. Rechaza prioridades y tipos de requisito que no pueda mapear sin pérdida. No sintetiza usuarios, alcance, arquitectura, viabilidad ni aprobación de preinversión: el llamador debe aportar el `BlueprintInput` real, y el constructor nativo mantiene la autoridad de validación de gates.

Se añadieron pruebas negativas para ruta incorrecta, entrada nativa ausente e identidad divergente, y una prueba positiva que usa un expediente de preinversión y una revisión SCC aprobados para construir un blueprint nativo. La prueba verifica digest, requisito traducido, prioridad, evidencia y ausencia de autorización de fondos. La validación de esta ampliación queda sujeta a CI sobre el HEAD actual.

**Estado:** adaptador A con cobertura positiva y negativa. Adaptadores B4 y C7 implementados con alcance acotado; no equivalen a completar las rutas B y C.


## 19. Adaptador nativo de Route B — B4 requirements baseline

Se incorporó `adapt_route_b_dossier()` como adaptador deliberadamente acotado a B4. El bundle común no contiene el baseline AS-IS ni los entregables específicos de B1–B3 y B5–B7; por tanto, no se permite usarlo para fabricar expedientes completos de esas etapas.

El adaptador:
- exige bundle de ruta B e input nativo `RouteBInput` de etapa 4;
- exige identidad coincidente de proyecto, solicitud y activo existente (`product_id`);
- conserva los requisitos en formato estructurado dentro del entregable `requirements_baseline`, sin convertir las prioridades ni eliminar criterios, métodos, dependencias o referencias;
- exige que todas las referencias de evidencia del bundle ya existan en el registro nativo de evidencia B4;
- añade esas referencias al registro de evidencia del entregable y llama al constructor real `build_route_b_dossier()`.

No crea evidencia, no declara una fuente VERIFIED, no modifica el historial de etapas ni autoriza cambios externos. B1–B3 y B5–B7 permanecen fuera del alcance del adaptador.

Se añadieron pruebas para la ruta positiva B1→B4 con revisiones aceptadas, rechazo de etapas distintas de B4 y rechazo de referencias de evidencia ausentes. Estas pruebas quedan pendientes de ejecución CI en el nuevo HEAD.

**Estado:** adaptador B4 implementado y cubierto por prueba positiva y pruebas negativas. CI aprobó el commit `aca723d`; la integración completa de Route B sigue pendiente.



## 20. Adaptador nativo de Route C — C7 requirements traceability

Se incorporó `adapt_route_c_stage7()`, limitado a C7 (integrated requirements architecture). No intenta construir C1–C6 ni C8–C12 desde el bundle común: esas etapas exigen entregables, decisiones y referencias que no están contenidos en las contribuciones de especialistas.

El adaptador:
- exige bundle de ruta C e input nativo `RouteCStageInput` de etapa 7;
- comprueba la identidad de proyecto y solicitud;
- verifica que cada workstream del bundle exista en la partición nativa y conserve el mismo tipo NEW/EXISTING/SHARED;
- exige que las referencias de evidencia del bundle ya estén incluidas en las referencias nativas C7;
- incorpora requisitos, criterios de aceptación, métodos, prioridades, dependencias, componentes, referencias y digests de contribución en `requirements_traceability`;
- conserva decisiones de workstream y el encadenamiento del predecessor C6 mediante el constructor nativo `build_route_c_dossier()`.

**Identidad de activos:** se amplió `RouteCWorkstream` con `existing_asset_id`. Los workstreams EXISTING y SHARED deben declarar un ID de activo; los NEW no pueden declarar uno. El adaptador compara el ID de cada contribución con el ID del workstream nativo correspondiente y rechaza divergencias. Esta comprobación garantiza consistencia entre bundle y contrato nativo, pero no sustituye la resolución del ID contra un catálogo maestro de activos si ese catálogo aún no está conectado.

El adaptador no decide ni cambia workstreams, no genera decisiones SCC, no crea Snapshot, no concede autorización ni ejecuta dispatch. C1–C6 deben existir y C6 debe estar aceptado para que el constructor nativo permita C7.

Se añadieron pruebas de integración positiva sobre una cadena C1–C6 aceptada, rechazo de etapa distinta de C7, rechazo de evidencia ausente y rechazo de identidad de activo divergente. La identidad nativa se valida también en los fixtures de Route C y Route C Store. CI aprobó los ocho checks del commit `fce0093`; los cambios posteriores deben validarse por separado.


## 21. Robustez de inicialización SQLite en procesos concurrentes

La prueba de contenedor de SCC detectó que dos workers Gunicorn podían inicializar simultáneamente el mismo archivo SQLite. Ambos construían `SQLiteStore` y ejecutaban `PRAGMA journal_mode = WAL`; una inicialización podía fallar con `sqlite3.OperationalError: database is locked` antes de que el servicio estuviera disponible.

Se añadió reintento acotado y progresivo exclusivamente alrededor de la activación de WAL cuando el error reporta bloqueo. Otros errores operacionales se propagan inmediatamente; agotados los intentos, el bloqueo también se propaga. No se ignoran errores ni se cambia el modo de journal a un fallback silencioso.

Se añadió `test_store_concurrent_startup.py`, que inicia seis inicializaciones concurrentes sobre el mismo archivo temporal SQLite. La validación CI del cambio está pendiente en el HEAD actual.

Esta corrección aborda el arranque concurrente del store; no sustituye pruebas de concurrencia de transacciones, recuperación ni consistencia de datos bajo carga.


## 22. Trazabilidad completa de requisitos Route A

Se amplió el contrato nativo `ProductRequirement` para representar los campos que ya existen en `SpecificationRequirement` y que antes se perdían al adaptar Route A:

- `verification_method`: método de verificación propuesto por el especialista;
- `component_refs`: componentes arquitectónicos relacionados;
- `depends_on`: IDs de requisitos precedentes.

`adapt_route_a_blueprint()` transfiere ahora estos campos al contrato nativo. `build_product_blueprint()` los conserva en el payload firmado por digest y valida que los requisitos dependan de IDs existentes y que los componentes referidos existan en la arquitectura del blueprint. Las dependencias no se resuelven automáticamente ni se reordenan: solo se preserva y valida la referencia, sin alterar el contenido aprobado por el especialista.

Se añadió aserción de prueba positiva sobre método, componente y dependencias vacías. La validación CI del cambio está pendiente sobre el HEAD actual. Esta ampliación no autoriza financiación ni sustituye revisión SCC.


## 23. Integridad nativa del grafo de requisitos Route A

Además de la detección de ciclos en el análisis del bundle compartido, el constructor nativo `build_product_blueprint()` valida por sí mismo el grafo de dependencias de requisitos. Rechaza referencias a IDs inexistentes y ciclos, incluso si el constructor se invoca fuera del coordinador de especificaciones. Esto evita que la validez del dossier dependa exclusivamente de que un flujo previo haya ejecutado el análisis común.

Se añadieron pruebas nativas para dependencia inexistente y ciclo entre requisitos. La validación no reescribe dependencias ni determina el orden de ejecución de tareas; únicamente verifica que el grafo declarado sea resoluble y acíclico. Los resultados de CI de este incremento aún están pendientes.


## 24. Verificación del digest canónico del bundle — 2026-12-28

Se añadió `verify_specification_bundle()` en `specification_contribution.py`. La verificación reconstruye el payload canónico a partir de las contribuciones actuales, vuelve a calcular SHA-256 y comprueba que el digest, la identidad de proyecto/solicitud/ruta y el conjunto ordenado de IDs de requisitos correspondan al contenido recibido.

El análisis estructural rechaza bundles cuyo contenido o metadatos no coinciden con el digest. Los adaptadores nativos de Route A, B y C aplican la misma verificación antes de traducir o incorporar requisitos. Se añadieron pruebas de manipulación de contenido y metadatos para el analizador y de contenido alterado en el límite del adaptador.

El digest detecta alteraciones respecto al valor esperado, pero no acredita por sí mismo quién produjo el bundle ni protege frente a un actor capaz de reemplazar simultáneamente contenido y digest. La autenticidad continúa dependiendo de la identidad y los límites de confianza del runtime/SCC.

**Estado:** código y pruebas añadidos al PR #1. La aceptación queda pendiente de CI completo sobre el HEAD resultante.


## 25. Readback verificable del blueprint Route A — 2026-12-28

Se añadió `verify_product_blueprint_payload()` para verificar el digest directamente sobre el payload serializado, sin confiar en que el objeto original siga siendo una instancia intacta de `ProductBlueprint`. `blueprint_to_dict()` ahora rechaza serializar un blueprint cuyo digest no verifica.

La prueba construye el blueprint Route A, lo serializa y verifica el payload leído. Después altera individualmente `verification_method`, `component_refs`, `depends_on` y el digest; cada alteración debe invalidar la verificación. Esto demuestra que esos campos están cubiertos por el digest del blueprint y que el payload serializado se puede verificar independientemente.

**Límite:** este control verifica integridad del payload y readback en memoria de la representación serializada. No demuestra todavía persistencia y readback durable a través del ArtifactStore/SQLite para el blueprint Route A ni el encadenamiento E2E de SCC → CAYU → SCC.

**Estado:** implementación y prueba añadidas al PR #1; pendientes de CI sobre el HEAD resultante.


## 26. Persistencia durable del blueprint Route A — 2026-12-28

Se añadió `cayu-app/operations/product_blueprint_artifacts.py` para publicar un `ProductBlueprint` validado en el ArtifactStore de entorno ya existente de CAYU. No crea un almacén adicional ni modifica el contrato de aprobación SCC.

La publicación:
- rechaza el blueprint si su digest nativo no verifica;
- serializa el payload de forma canónica y calcula un digest de contenido;
- utiliza identidad de artefacto determinista vinculada al digest del blueprint;
- escribe en ArtifactStore con identidad de proyecto, solicitud, contrato y ambos digests;
- lee inmediatamente el artefacto, compara bytes, digest de contenido, digest del payload e identidad de metadatos;
- devuelve recibo con `readback_verified=true`, manteniendo explícitamente aprobación, Snapshot y autorización en falso.

Se añadieron pruebas de publicación y readback, replay idempotente del mismo blueprint y rechazo de un blueprint alterado antes de escribir.

Se añadió además una prueba de integración que usa el ArtifactStore real del runtime E2E, cierra la aplicación, vuelve a abrirla sobre el mismo directorio SQLite y recupera el artefacto para verificar digest, proyecto, solicitud y metadatos. Esta prueba aporta evidencia de persistencia entre reaperturas del runtime de pruebas.

**Límite:** la publicación no aprueba el blueprint ni crea Snapshot. La nueva prueba y el helper deben superar CI sobre el HEAD final; después todavía debe demostrarse su encadenamiento con la decisión SCC, Snapshot, autorización y dispatch.


### Corrección de aislamiento de fixture para CI — 2026-12-28

El primer CI del helper de publicación falló durante la colección de tests porque el nuevo test en `cayu-app/tests` importaba `lifecycle_fixtures`, un módulo que pertenece a `packages/opc_agents/tests` y no está en el path de importación de la suite CAYU. No era un fallo de ArtifactStore ni de SQLite: era una dependencia de fixture fuera del paquete de pruebas.

Se eliminó esa dependencia cruzada y se incorporó `cayu-app/tests/blueprint_fixture.py`, con un expediente mínimo Route A construido mediante los contratos nativos. El test de publicación usa ahora ese fixture local. El resultado debe confirmarse con el siguiente CI; no se considera corregido hasta que la suite `cayu-app` termine en SUCCESS.


### Corrección de identidad de artefacto — 2026-12-28

El CI posterior al aislamiento del fixture encontró un segundo problema real en la prueba de persistencia: el identificador `art_blueprint_<sha256 completo>` no cumplía el patrón de IDs aceptado por el ArtifactStore local de CAYU. Se reemplazó por un identificador determinista `art_<sha256(identity)[:32]>`, derivado de proyecto, solicitud y digest del blueprint, siguiendo el patrón ya utilizado por la publicación de dossiers de oportunidad. Se conserva el digest completo en el payload y metadatos; el ID corto no sustituye la verificación criptográfica. Pendiente confirmar el siguiente CI.



## 27. Encadenamiento de bundle Route A con blueprint durable — 2026-12-28

Se añadió `adapt_and_publish_route_a_blueprint()` en `cayu-app/operations/product_blueprint_artifacts.py`. La operación recibe el bundle tipado validado y el `BlueprintInput` nativo, ejecuta `adapt_route_a_blueprint()` y publica el resultado mediante el ArtifactStore existente.

La publicación incorpora `specification_bundle_digest_sha256` en los metadatos del artefacto y lo verifica en el readback. El recibo devuelve el mismo digest. Esto vincula de forma verificable el blueprint publicado con la versión exacta del bundle de especialistas, además de conservar los digests propios del blueprint y del contenido serializado.

Se añadió una prueba de integración que construye un bundle Route A con un requisito de especialista, lo adapta al contrato nativo, publica el blueprint y comprueba el vínculo del digest en el recibo y los metadatos recuperados.

**Límite:** el llamador debe proporcionar un `BlueprintInput` real con expediente y revisión SCC de etapa 2 aprobados y viabilidades coincidentes. El adaptador no fabrica estos datos. Esta operación no ejecuta la revisión SCC de etapa 3, no crea Snapshot ni autoriza ejecución. Tampoco se declara todavía integrado el paso completo del coordinador de especificaciones al workflow de etapa 3: esta función establece el contrato de encadenamiento y la persistencia verificable, pero la invocación desde el orquestador de ciclo de vida requiere conectar la fuente nativa de contexto aprobado.

**Estado:** implementación y prueba añadidas al PR #1; CI del nuevo HEAD pendiente.


## 28. Resolución durable del bundle Route A antes de publicar el blueprint — 2026-12-28

Se incorpora `adapt_and_publish_route_a_blueprint_from_artifact()` en `cayu-app/operations/product_blueprint_artifacts.py`.

### Qué hace

1. Recibe el `artifact_id` y el `bundle_digest_sha256` del recibo de publicación del coordinador.
2. Recupera el artefacto desde el ArtifactStore del entorno CAYU configurado; no confía en un bundle en memoria suministrado por el llamador.
3. Verifica el ID del artefacto, contrato, proyecto, solicitud, ruta A, digest de contenido, digest del bundle y estado de gobierno pendiente.
4. Reconstruye las contribuciones y requisitos tipados y vuelve a ensamblar el bundle.
5. Compara el digest reconstruido y la identidad contra el recibo esperado.
6. Solo entonces adapta el bundle al blueprint nativo y publica el blueprint con el digest del bundle como metadato, seguido de readback.

### Por qué

La función anterior `adapt_and_publish_route_a_blueprint()` aceptaba un objeto bundle en memoria. Eso permitía probar el vínculo de digest, pero no obligaba a consumir el artefacto durable emitido por el coordinador. La nueva entrada cierra esa brecha y permite una continuidad verificable entre recibo del coordinador, ArtifactStore y blueprint.

### Límites preservados

- El `BlueprintInput` debe proceder del expediente y revisión SCC reales de etapa 2, junto con la viabilidad coincidente; no se sintetiza desde el bundle.
- Esta operación no ejecuta la revisión SCC de etapa 3 ni registra su decisión.
- No crea Snapshot, no autoriza ejecución ni crea una segunda autorización.
- No altera el contrato de persistencia SQLite ni incorpora un almacén paralelo.

### Pruebas añadidas

- Resolución de bundle Route A desde artefacto durable, reconstrucción tipada, digest exacto y publicación del blueprint vinculado.
- Rechazo de referencia durable inexistente.
- La aceptación final de este incremento queda condicionada al CI completo del HEAD que contiene estos cambios. Las pruebas locales no se declaran ejecutadas en esta intervención.

### Integración pendiente

La nueva función es una operación explícita y probada por contrato, pero todavía debe ser llamada desde el composition root/orquestador real de Route A. Ese wiring debe obtener el recibo del coordinador y el `BlueprintInput` desde fuentes autoritativas de etapa 2; no debe construir datos sustitutivos ni saltar el gate SCC.


## 29. Composición Route A desde el recibo del coordinador — 2026-12-28

Se incorpora `publish_route_a_blueprint_from_specification_receipt()` en `cayu-app/operations/product_blueprint_artifacts.py`.

### Qué hace

- Recibe el recibo tipado como mapping emitido por `execute_specification_plan()`.
- Exige el contrato `scc.specification.publication-receipt.v1`, Route A, readback verificado y estado `PENDING_SCC_REVIEW`.
- Comprueba que el ArtifactStore referido por el recibo es el mismo ArtifactStore del entorno CAYU.
- Comprueba identidad de proyecto/solicitud contra el `BlueprintInput` nativo.
- Resuelve el bundle por `artifact_id` y valida tanto el digest del bundle como el digest de contenido declarados en el recibo.
- Reconstruye el bundle tipado y publica el blueprint con el vínculo al digest exacto.

### Por qué

La operación durable anterior resolvía el bundle, pero el llamador debía extraer y pasar por separado el ID y los digests. Esta composición reduce el riesgo de mezclar campos de recibos distintos y hace que la frontera de entrada sea el recibo de publicación real del coordinador.

### Controles que no se alteran

- El expediente y la revisión SCC de etapa 2 siguen siendo obligatorios dentro de `BlueprintInput`.
- El wrapper no crea ni simula una aprobación de etapa 2.
- El resultado no autoaprueba etapa 3, no crea Snapshot ni autoriza ejecución.
- El recibo se valida contra el ArtifactStore real del entorno; no se admite un almacén distinto.
- No se incorpora almacenamiento paralelo: el bundle y el blueprint permanecen en el ArtifactStore CAYU existente.

### Pruebas

Se agregan pruebas de composición desde recibo y rechazo de recibo que apunta a otro ArtifactStore. El CI del HEAD correspondiente es la evidencia de validación automatizada.

### Límite pendiente

La composición ya tiene un punto de entrada de alto nivel, pero `app.py` todavía registra el tipo de tarea de contribución sin construir un servicio de ciclo de vida Route A ni invocar el coordinador. El siguiente trabajo es integrar la composición con el propietario real del workflow y la persistencia autoritativa de Stage 2; no añadir una llamada improvisada al composition root general de CAYU.


## 30. Entrada tipada y límite de persistencia Stage 2 para composición Route A — 2026-12-28

### Endurecimiento de la composición

publish_route_a_blueprint_from_specification_receipt() exige ahora una instancia real de BlueprintInput, no un mapping o un objeto genérico que solo exponga project_id y request_id. La identidad sigue comparándose con el recibo del coordinador. Esto evita que un objeto superficial atraviese la frontera de composición y difiera la detección del error a una fase posterior.

Se añade una prueba negativa que entrega un mapping con IDs coincidentes y exige su rechazo.

### Hallazgo de persistencia Stage 2

La inspección de LifecycleGovernanceService.advance() confirma que el gate Route A Stage 2 verifica el expediente y su revisión, y persiste la transición gobernada en SCC SQLite mediante commit_transition(). Sin embargo, en este camino no se observa una operación que persista y recupere el contenido tipado completo de PreinvestmentDossier y PreinvestmentReview desde el almacén canónico.

El contrato Stage 3 necesita ambos objetos completos para construir BlueprintInput; los digests de transición por sí solos no permiten reconstruir sus campos ni sus evidencias. Por ello no se conectará Stage 3 a partir únicamente de un digest o de un estado de transición.

### Decisión técnica

- No se crea un almacén SQLite paralelo dentro de OPC ni de CAYU.
- No se serializan expedientes Stage 2 en el ArtifactStore de CAYU como sustituto de la persistencia autoritativa SCC.
- La siguiente implementación debe localizar o extender el registro canónico de expedientes/evidencias de SCC, con persistencia append-only, digest, readback y vínculo al mismo project_id, request_id y digest exacto.
- El adaptador de Route A debe recuperar el expediente y revisión desde ese registro y construir el BlueprintInput tipado solo tras verificar el gate Stage 2.
- La revisión SCC de Stage 3 continúa siendo una decisión separada. La publicación del blueprint no constituye aprobación.

### Pruebas y validación

Se añade el rechazo de entrada Stage 2 no tipada en cayu-app/tests/test_product_blueprint_artifacts.py. El CI del HEAD posterior a este cambio debe confirmar el incremento. No se declara completada la integración Stage 2 → Stage 3 hasta implementar y probar persistencia, recuperación y readback autoritativos.


## 31. Registro durable y recuperación de Stage 2 Route A — 2026-12-28

Se incorporó `SQLitePreinvestmentStore` en `packages/opc_agents/src/opc_agents/preinvestment_store.py`. El registro persiste el contenido tipado completo de `PreinvestmentDossier` y `PreinvestmentReview` en el mismo archivo SQLite canónico que utiliza `SQLiteGovernanceStore`; rechaza `:memory:` y no crea otra base de datos.

El registro implementa:
- Persistencia append-only de dossier, revisión y vínculo a decisión SCC.
- Verificación del contrato y digest al escribir y al recuperar.
- Vínculo exacto review → dossier_id → project_id/request_id/dossier_digest.
- Idempotencia de replay exacto y rechazo de reutilización de identidad con contenido distinto.
- Rechazo de búsquedas ambiguas por project/request cuando existen varias versiones.
- Binding inmutable entre review_id y decision_id/digest de la decisión humana.

Se conectó `LifecycleGovernanceService` mediante `build_route_a_lifecycle_service()`, `persist_route_a_stage2()`, `bind_route_a_stage2_review_to_decision()` y `resolve_approved_route_a_stage2()`. La recuperación exige la revisión APPROVED, la decisión humana autenticada, el digest exacto y la transición persistida. No se acepta un digest aislado como sustituto del contenido ni una aprobación declarada por el contrato.

Se añadieron pruebas de reapertura SQLite, integridad, rechazo de contenido/revisión discordante y recuperación condicionada al binding exacto de SCC. **Estado:** código y pruebas incorporados; CI del HEAD resultante pendiente. La integración Stage 2 → Stage 3 no se declara terminada hasta que CI pase y el propietario real del workflow consuma el expediente recuperado para construir el `BlueprintInput` tipado.


## 32. Diagnóstico CI y corrección del test de recuperación Stage 2 — 2026-12-28

El workflow `52217053226` terminó con 3/4 trabajos SUCCESS. CAYU (incluido `cayu check`, suite pytest y adaptadores ArtifactStore), SCC container (build/liveness/stop) y SCC Governance pasaron. OPC Agents registró 388 passed, 1 skipped y 1 failed.

El único fallo fue `test_route_a_stage2_is_recovered_only_after_exact_human_transition`. La prueba intentaba persistir la transición Route A Stage 2 sin haber registrado la transición predecesora Stage 1. El ledger de gobierno rechazó correctamente la operación: Stage 2 requiere las etapas anteriores aceptadas. No se trata de un fallo de la persistencia SQLite Stage 2 ni se debe relajar el control de orden del lifecycle.

Se corrigió la prueba para crear una decisión humana Stage 1 y su transición durable exacta antes de ejecutar Stage 2. Así se conserva la invariante de secuencia empresarial y el test se ajusta al contrato real. Commit de corrección: `fd4d9e50f4bfc9e26c5e103df4cb58994e47ca9e`.

**Validación pendiente:** el commit corregido aún no tiene un workflow asociado visible. No se declara verde hasta que el CI ejecute y pase el test corregido y la suite completa. La PR permanece Draft y sin merge.

## 16. Conexión de recuperación Stage 2 → construcción Stage 3 (2026-12-28)

Se añadió `LifecycleGovernanceService.build_route_a_stage3_blueprint(...)`. El método exige identidad de dossier, revisión y decisión SCC; recupera dossier/revisión desde el registro SQLite canónico mediante `resolve_approved_route_a_stage2`; vuelve a verificar la decisión humana y la transición durable exactas; comprueba project/request contra `BlueprintInput`; sustituye los objetos Stage 2 suministrados externamente por los recuperados y llama al adaptador nativo `adapt_route_a_blueprint`, que conserva `build_product_blueprint` como validador final.

**Límite:** el método no crea una decisión ni una autorización, no persiste ni acepta automáticamente Stage 3 y no demuestra todavía un recorrido E2E. La implementación debe pasar CI y requiere pruebas específicas de integración antes de considerarse validada.

## 17. Pruebas de integración Stage 2 → Stage 3 (2026-12-28)

Se añadieron pruebas en `packages/opc_agents/tests/test_lifecycle_service.py` para el nuevo punto de entrada: (a) construcción del Blueprint Stage 3 usando el dossier/review recuperados de SQLite y vinculados a la decisión humana exacta; (b) rechazo de deriva de identidad project/request antes de invocar el constructor. Estas pruebas están incorporadas en el repositorio; su ejecución en CI sigue pendiente. La prueba positiva verifica el digest de Stage 2 referenciado por el Blueprint y que `funding_authorized` permanezca en `False`.


## 18. Persistencia durable del Blueprint de Ruta A — Stage 3

Se incorporó `SQLiteBlueprintStore` en `packages/opc_agents/src/opc_agents/blueprint_store.py`. Persiste el Blueprint nativo de Stage 3, su revisión SCC y el vínculo inmutable con la decisión de gobierno, en la misma base SQLite canónica que el ledger SCC. Rechaza bases `:memory:`, objetos con digest inválido, cambios de contenido bajo una identidad ya usada, revisiones que no correspondan al digest exacto y vínculos de decisión contradictorios. La recuperación verifica nuevamente el Blueprint, la revisión y el binding. El Blueprint mantiene `funding_authorized=false`; la revisión no concede financiación ni habilita ejecución.

`LifecycleGovernanceService` incorpora persistencia, vinculación a decisión humana y recuperación aprobada de Stage 3. La factory canónica Route A ahora compone Stage 2 y Stage 3 en el mismo archivo SQLite. Se añadió `test_blueprint_store.py` con pruebas de reapertura, replay idempotente, integridad, conflicto de identidad, revisión exacta y binding inmutable, además de una prueba de composición de la factory. **Validación CI del HEAD posterior a estos cambios: pendiente de cierre.** No se declara Stage 3 aceptado ni Route A completa.


## 19. Stage 3 → Stage 4: recuperación aprobada como única fuente

Se incorporó `LifecycleGovernanceService.build_route_a_stage4_feasibility`. El método recupera Blueprint y revisión desde el registro SQLite de Stage 3, verifica su vínculo con la decisión humana y transición SCC exactas, y reemplaza los objetos de Stage 3 aportados por el llamador antes de invocar el constructor nativo de factibilidad. La identidad proyecto/solicitud se contrasta antes de construir. El contrato nativo Stage 4 sigue exigiendo aceptación explícita de Stage 3; aceptación condicionada no basta. No se emite una segunda decisión, autorización de financiación ni dispatch.

Se añadió prueba de integración que altera intencionalmente el Blueprint/revisión suministrados al builder Stage 4 y comprueba que se usan los objetos recuperados del registro. **CI del nuevo incremento pendiente.** Stage 4 aún no tiene registro durable propio ni transición SCC de aceptación demostrada en esta iteración.


## 20. Route A Stage 4: persistencia y decisión SCC durable

Se incorporó `SQLiteFeasibilityStore` para persistir el expediente nativo de factibilidad Stage 4, su revisión y el binding inmutable con una decisión SCC, en la misma SQLite canónica. Rechaza `:memory:`, valida digest y flags de autoridad (`human_decision_required=true`, `funding_authorized=false`), conserva la asociación dossier/review exacta, permite replay idempotente y rechaza conflictos de identidad o contenido. Las tablas tienen protección append-only.

`LifecycleGovernanceService` ahora compone el registro Stage 4 con Stage 2 y Stage 3; añade persistencia, persistencia de revisión, binding posterior a una decisión humana aprobada y transición durable exacta, y recuperación aprobada tras reapertura. Se amplió la prueba de integración Stage 4 para cubrir construcción desde Stage 3 recuperado, persistencia de dossier/review, transición SCC, binding y readback tras reabrir SQLite. Se añadió suite específica `test_feasibility_store.py`.

**Estado:** implementación y pruebas incorporadas en la rama; CI del HEAD actual debe cerrar antes de declarar validación. No se ha conectado Stage 5 ni se autoriza financiación, Snapshot, dispatch o producción.

## 21. Punto de entrada operativo de Specification Engineering (2026-12-28)

`cayu-app/app.py` exporta ahora `execute_specification_engineering`, implementado en `cayu-app/operations/specification_service.py`. Recibe el plan tipado producido por el Project Director, obtiene de forma diferida la identidad de workload configurada para SCC mediante `SCCDispatchClient.from_environment()` y llama al coordinador existente `execute_specification_plan()`.

El punto de entrada exige un recibo con `scc_design_artifact_persisted=true` y `scc_design_artifact_id`; también impone que `approval_granted`, `snapshot_created` y `execution_authorized` permanezcan en `false`. Así se cierra la frontera de publicación sin trasladar autoridad de SCC a OPC Agents.

Pruebas nuevas: `cayu-app/tests/test_specification_service.py` cubre construcción diferida del cliente, inyección de cliente, delegación al coordinador y rechazo de recibos que no confirman persistencia o cruzan la frontera de gobierno.

**Estado:** código y pruebas incorporados; CI del HEAD nuevo pendiente. El Project Director aún debe invocar este punto de entrada con el plan generado. El endpoint SCC existente devuelve `artifact_id`, pero no existe todavía un readback autenticado del contenido desde SQLite SCC; por tanto, la persistencia remota se confirma por respuesta de escritura, no por recuperación independiente. No declarar cerrado el recorrido OPC → SCC hasta implementar y probar ese readback.


## 22. Project Director → Specification Engineering: compilación y handoff

`compile_and_execute_specification_engineering()` en `cayu-app/operations/specification_service.py` reutiliza el `AgentDirector` y `compile_specification_prompt_plan()` existentes para generar el plan inmutable a partir de contexto, ruta, secciones y referencias confiables; después pasa el mismo plan a `execute_specification_engineering()`. El composition root exporta la función. Una prueba verifica que no se sustituya ni reconstruya el plan entre compilación y ejecución.

**Estado:** interfaz de handoff implementada; caller automático desde el ciclo de vida aún no identificado/conectado. Readback remoto autenticado SCC SQLite pendiente. CI del HEAD nuevo pendiente; no se declara aceptación E2E.


## 23. Readback remoto autenticado del Design Artifact SCC

SCC incorpora `GET /v1/design/artifacts/{artifact_id}`, protegido por `design:read`. `DesignStandardStore.get_artifact()` recupera el registro SQLite y verifica el digest del contenido persistido. El cliente workload añade token efímero también a la lectura. El servicio compara artifact ID, proyecto, tipo, digest canónico, referencias de evidencia y estado DRAFT contra el recibo del coordinador.

**Estado:** código y pruebas de store/transporte/servicio incorporados. Falta validar el HEAD exacto en CI y configurar explícitamente `design:read` para el principal workload de lectura. No se afirma una prueba HTTP integrada contra un deployment SCC real.


## 24. Publicación y readback SCC mediante identidad workload — 2026-12-28

Se alineó el cliente de Specification Engineering con la frontera real de autorización SCC:

- El coordinador CAYU publica el bundle en el ArtifactStore operativo existente.
- `SCCDispatchClient` envía el Design Package por `POST /v1/design/artifacts` con token HMAC de workload.
- SCC exige `design:submit`, comprueba el binding activo en Motor Registry, permite únicamente `REQUIREMENTS_SPECIFICATION` y fuerza estado `DRAFT`.
- SCC deriva `owner_id` del principal workload verificado; no acepta identidad ni estado de revisión desde el payload.
- El readback `GET /v1/design/artifacts/{artifact_id}` exige `design:read` y vuelve a verificar el digest desde DesignStandardStore/SQLite.
- Las decisiones humanas, revisión, Snapshot, autorización, verificación y aceptación siguen separadas.

Se añadió una prueba de integración que usa SCC HTTP en proceso independiente, el worker nativo CAYU en otro proceso, dos especialistas y la SQLite real de SCC. Debe demostrar identidad, contenido, digest, referencias, owner y estado DRAFT.

**Estado:** implementación y prueba añadidas; CI del HEAD exacto pendiente. No declarar la conexión HTTP validada hasta que CAYU App y los cuatro jobs terminen SUCCESS. La prueba no equivale todavía a caller automático A6/A7 desde el ciclo empresarial.

**Persistencia canónica:** no usar un segundo `SpecificationBundleStore`. El bundle operacional permanece en ArtifactStore CAYU y el Design Package de revisión en DesignStandardStore/SQLite SCC.



## 25. Higiene de E2E y persistencia canónica — 2026-12-28

Se retiró el test heredado `test_specification_engineering_e2e.py`: dependía de `SpecificationBundleStore` y simulaba aceptaciones/recibos sin ejecutar SCC ni CAYU. No se contabiliza como E2E válida.

No existe un segundo almacén de bundles. El flujo operativo utiliza ArtifactStore CAYU y DesignStandardStore/SQLite SCC. La nueva prueba multiproceso cubre exclusivamente la publicación autenticada de `REQUIREMENTS_SPECIFICATION` en DRAFT y su readback; no demuestra todavía aprobación, Snapshot, autorización ni aceptación.


## 9. Restricción de recuperación de tareas CAYU con creación declarada

La integración de recuperación debe respetar una restricción explícita de CAYU 0.28.0:

- `TaskCreationOperation` exige una tarea raíz ordinaria y su digest rechaza `restartable=True`.
- La API de recuperación de worker puede reencolar tareas solo si la tarea fue creada como restartable, pero esa propiedad no puede introducirse en la misma creación declarada/idempotente que conserva el recibo de operación.
- No se permite eludir esta validación, mutar la tarea después de crearla, omitir el recibo nativo ni crear una segunda tarea para simular continuidad.

**Estado:** recuperación después de reinicio completo y replay terminal `SUCCEEDED` aprobada en CI en el corte documentado del expediente E2E. Recuperación de worker perdido durante ejecución activa: BLOQUEADA por falta de un contrato upstream que combine creación declarada exacta e idempotencia con reinicio durable y fencing.

**Criterio para reabrir:** CAYU debe ofrecer un contrato de creación/operación versionado que permita declarar restartability sin perder la semántica de operación exacta, o un mecanismo equivalente de recuperación que conserve el mismo task ID, journal, receipt, generación de claim y digest. La conformidad debe probarse primero contra el TaskStore nativo de CAYU 0.28.x; después se integra en el worker SCC-CAYU y se demuestra en E2E de tres procesos.

Hasta entonces, la matriz mantiene recuperación activa como brecha PARCIAL/PENDIENTE; no se cuenta como capacidad cubierta por la mera existencia de `restart_abandoned=True` en el worker.


## 26. Estado de Impact Analysis, Compatibility y Regression — 2026-12-28

| Capacidad | Estado | Evidencia / límite |
|---|---|---|
| Análisis estructural del bundle | Implementado | IDs, dependencias, ciclos, duplicados y digest determinista. |
| Baseline AS-IS tipado y request-scoped | Parcial | El contrato valida proyecto, solicitud, ruta, aprobación y digests; falta el adaptador de lectura autenticada desde los stores SCC. |
| AS-IS vs. TO-BE de componentes | Implementado | El informe expone versión, dependencias e interfaces existentes frente a las propuestas. |
| Resolución de componentes y activos B/C | Implementado | El activo existente se vincula con un componente único del baseline. |
| Delta de dependencias | Parcial | Se detectan altas, bajas y referencias no resueltas; las bajas exigen migración. La política de migración de datos y rollback por tecnología sigue pendiente. |
| Compatibilidad hacia atrás de interfaces | Pendiente | Sin contrato TO-BE verificable, el resultado permanece UNKNOWN y bloquea convergencia. |
| Derivación de regresión | Parcial | Se recuperan casos de baseline y se exige al menos uno en PASS para cada componente/interfaz existente afectado. Todavía no se ejecutan esos casos desde un runner confiable. |
| Migración y rollback | Parcial | Se exigen pasos para eliminar dependencias, rollback para HOTFIX y migración para DEPRECATE; falta el plan ejecutable y verificable de migración/rollback. |
| Trazabilidad requisito → tarea → prueba → evidencia | Parcial | Existen contratos de plan y enlace; falta generar los enlaces desde ejecuciones reales y persistirlos en el expediente SCC. |

Reglas de convergencia:

1. Baseline ausente, no autorizado o de otra solicitud: BLOCKED.
2. Dependencia TO-BE no resuelta: BLOCKED.
3. Componente/interfaz existente sin regresión PASS: BLOCKED.
4. Dependencias existentes sin conjunto TO-BE declarado: REVIEW_REQUIRED.
5. Compatibilidad de interfaz UNKNOWN: REVIEW_REQUIRED; nunca se interpreta como compatible.
6. Los cinco patrones GitHub continúan absorbidos en OPC Agents, Project Director/CAYU, validación de entornos y QCID. No se añaden plataformas, motores, almacenes ni coordinadores paralelos.

## 9. Reconciliación de implementación en la rama P1–P10 — 2026-12-31

Esta sección prevalece sobre las descripciones históricas de brechas de las secciones 6–8 cuando el código de la rama ya demuestra el incremento. No convierte pruebas no ejecutadas en evidencia de CI.

### Capacidades ya conectadas en código

| Capacidad | Implementación comprobable en la rama | Límite que permanece |
|---|---|---|
| Specify | cayu-app/operations/specification_service.py compila el plan con el Project Director existente y ejecuta el plan inmutable mediante el coordinador CAYU. | La calidad semántica depende de entradas, especialistas y evidencias reales; el plan no inventa contexto. |
| Descomposición y ejecución | cayu-app/operations/specification_tasks.py, operations/specification_worker.py y el registro de CAYU crean y ejecutan contribuciones con identidad de asignación y worker nativo. | La recuperación activa segura continúa condicionada al contrato nativo de restartability/fencing de CAYU. |
| Converge / publicación | cayu-app/operations/specification_coordinator.py reúne contribuciones, valida identidad y trazabilidad, ensambla el bundle y lo publica en el ArtifactStore existente con readback de bytes y digest. | El bundle durable no equivale a aceptación de ruta ni a autorización de ejecución. |
| Analyze / impacto | packages/opc_agents/src/opc_agents/specification_analysis.py exige baseline aprobado/aceptado ligado a proyecto, solicitud, ruta y digest; analiza estructura, impacto, compatibilidad y regresión. | La cobertura depende de que el baseline real y sus fuentes verificadas estén disponibles; no se infiere un baseline desde texto del agente. |
| Checklist / verificación | specification_test_cases.py, specification_verification.py y las tareas nativas de verificación derivan casos, exigen asignación explícita de runner y validan enlaces de ejecución y readback. | El plan de verificación no equivale a que todos los casos hayan sido ejecutados con evidencia válida. |
| Trazabilidad | El coordinador persiste trazabilidad de tareas, contribuciones y requisitos en el bundle; la verificación posterior produce enlaces con identidad y evidencia. | La cobertura E2E solo se demuestra cuando los runners reales completan y el resultado se recupera desde el almacén correspondiente. |
| Clarify / baseline | Los contratos de baseline, assumptions, unknowns y estados de evidencia permiten representar incertidumbre y fuentes. | No se demuestra todavía un ciclo universal de preguntas al solicitante, corrección de respuesta y revalidación para las tres rutas. |
| Revisión independiente | El artefacto publicado en SCC queda en DRAFT / PENDING_SCC_REVIEW; el servicio realiza readback autenticado y verifica identidad/digest. | La decisión de SCC permanece separada; no se declara revisión independiente automática ni aprobación. |

### Corrección de gate de ruta

El coordinador no debe convertir errores de los adaptadores A/B/C en advertencias no bloqueantes. Desde este incremento, cualquier validation_errors o is_valid=false produce SpecificationCoordinationError y detiene la publicación. La prueba test_route_adapter_rejection_blocks_incomplete_specification_bundle cubre explícitamente el rechazo de un bundle incompleto.

Esta corrección alinea el comportamiento del coordinador con los criterios de las plantillas: los campos y secciones obligatorios son precondiciones, no avisos. No cambia los contratos A/B/C ni concede aprobación SCC.

### Estado P6

**P6: PARCIAL AVANZADO — no cerrado.** Las cinco referencias están traducidas a componentes y contratos existentes, y el flujo de contribución → ensamblaje → análisis/verificación → publicación SCC está conectado en código. Aún falta demostrar en CI/E2E, sobre el mismo HEAD, que las capacidades se consumen con datos reales, que los gates de ruta bloquean correctamente y que la evidencia completa puede recuperarse. El patrón Docker Sandbox Kit permanece como contrato/conformidad; no existe ni se debe introducir un sandbox runtime paralelo.

**Evidencia de código:** cayu-app/operations/specification_service.py, cayu-app/operations/specification_coordinator.py, cayu-app/operations/specification_tasks.py, cayu-app/operations/specification_worker.py, packages/opc_agents/src/opc_agents/specification_analysis.py, packages/opc_agents/src/opc_agents/specification_test_cases.py y packages/opc_agents/src/opc_agents/specification_verification.py.

**Validación pendiente:** ejecutar las pruebas focalizadas y el E2E empresarial sobre el HEAD resultante. Hasta entonces, el estado es implementación revisada por código, no certificación de ejecución.

## 12. Expediente de once artefactos

El Design Package tipado contiene exactamente los once tipos persistibles de DesignStandardStore: PRODUCT_BRIEF, REQUIREMENTS_SPECIFICATION, UX_UI_DESIGN, ARCHITECTURE_DESIGN, ADR_REGISTER, THREAT_MODEL, INTEGRATION_CONTRACTS, TEST_STRATEGY, OPERATIONAL_DESIGN, DESIGN_REVIEW_RECORD e IMPLEMENTATION_BASELINE.

Se incorpora publish_design_package_artifacts_from_scc: exige los once tipos y sus campos mínimos antes de escribir, calcula un digest común, publica mediante identidad workload, verifica readback y digest individual, y devuelve un manifiesto correlacionado. La API SCC permite los once tipos bajo design:submit y mantiene DRAFT como único estado de creación. El registro DESIGN_REVIEW_RECORD permanece PENDING; la revisión independiente y decisión SCC siguen separadas.

Esto cierra el contrato de publicación del paquete completo cuando existan propuestas reales y evidencias. No declara generación automática de datos que todavía no hayan sido producidos por especialistas.

El artefacto DESIGN_REVIEW_RECORD se publica al final y conserva dentro de su contenido el inventario/digest de los otros diez artefactos. Así, el manifiesto de composición queda persistido en SCC y puede recuperarse mediante readback; su estado sigue siendo PENDING y no representa una revisión independiente ya realizada.


## Endpoint de publicación del Design Package completo

La frontera HTTP de CAYU expone `POST /app/internal/scc/design-package-publications`, protegida por el token máquina `CAYU_SCC_DISPATCH_TOKEN`. El cuerpo acepta exactamente `project_id`, `request_id`, `route`, `artifact_proposals` y `evidence_refs`. La operación delega en `publish_design_package_artifacts_from_scc`, que exige once propuestas tipadas, valida evidencia y realiza publicación/readback por la identidad de workload SCC existente.

Este endpoint recibe contenido ya producido por especialistas; no lo inventa ni afirma que la orquestación multiagente de los once tipos esté completa. Su recibo permanece DRAFT y no concede revisión, aprobación, Snapshot ni autorización. La ejecución E2E empresarial debe demostrar que el productor real construye el payload y que SCC devuelve los once registros persistidos.
