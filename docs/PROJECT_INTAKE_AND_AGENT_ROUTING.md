# Recepción de proyectos y enrutamiento de agentes SCC–OPC–CAYU

Fecha: 2026-12-25  
Estado: contrato de enrutamiento inicial implementado; ejecución integral de las rutas no declarada como E2E.

## Decisión arquitectónica

La recepción no debe convertir todos los proyectos en una evaluación de oportunidad ni asignar siempre el mismo equipo de cinco agentes.

- **SCC** conserva identidad, permisos, presupuesto, autorizaciones, decisiones, gates y aceptación.
- **OPC Agent Director** analiza el contexto, recomienda los especialistas del catálogo y compila prompts/manifiestos por proyecto y tarea.
- **CAYU 0.28.0** ejecuta los agentes, workflows, tareas, sesiones y herramientas autorizadas.
- **Project Director** conserva objetivos, planes y continuidad del proyecto.
- **Memory Manager** recupera y registra memoria contextual del proyecto dentro de sus límites de acceso.
- **Copilot** recibe la solicitud, mantiene el diálogo y coordina el trabajo autorizado.
- **Agent Selector** recomienda agentes a partir del catálogo y la cobertura requerida; la coincidencia léxica es una ayuda, no prueba semántica.
- **Prompt Director** compone instrucciones contextualizadas, versionadas y ligadas a proyecto/tarea.
- **QCID** supervisa evidencia, calidad, hallazgos, gates y mejora continua. No autoriza ejecución ni se autoaprueba.

Estas funciones son transversales; no son cinco agentes ejecutores ni sustituyen a los especialistas de OPC/CAYU.

## Las tres rutas de proyecto

La clasificación exige un dato explícito `project_kind`: `NEW`, `EXISTING` o `HYBRID`. No se infiere por lenguaje libre. Si falta o no es válido, la salida solicita aclaración y no asigna agentes.

| Entrada | Ruta | Primera etapa | Objetivo |
|---|---|---|---|
| `NEW` | A | A1 — Estudio preliminar | Formular problema, usuarios, oportunidad, alternativas y evidencia inicial para un producto nuevo. |
| `EXISTING` | B | B1 — Diagnóstico y descubrimiento | Levantar línea base del activo existente sin modificar código, datos ni infraestructura. |\n| `HYBRID` | C | C1 — Recepción híbrida | Crear una capacidad nueva que depende de modificar, integrar o preservar activos existentes. |
| Ausente / inválido | Sin ruta | Aclaración | No asignar ni ejecutar agentes hasta resolver si el activo es nuevo o existente. |

Las tres rutas exponen doce fases canónicas. Los desgloses especializados de Ruta A y B permanecen subordinados; no son ciclos alternativos.

## Secuencia obligatoria de Ruta A — producto nuevo

La salida de `build_project_intake` ahora incluye `lifecycle_phases` y `execution_preconditions`. Seleccionar Ruta A no autoriza ejecución; devuelve la secuencia ordenada que debe gobernar el expediente:

1. Recepción de la necesidad.
2. Discovery del producto.
3. Prefactibilidad.
4. Factibilidad.
5. Decisión de inversión SCC: aprobar, rechazar, aplazar o autorizar piloto limitado.
6. Definición del producto y requisitos.
7. Diseño UX/UI y arquitectura.
8. Seguridad, integración y pruebas.
9. Revisión formal del diseño.
10. Especificación técnica y línea base.
11. Autorización SCC y ejecución CAYU 0.28.0.
12. Verificación, aceptación y operación.

Antes del despacho de implementación, el contrato de intake declara estas precondiciones: decisión de inversión registrada; revisión formal aprobada sin hallazgos bloqueantes; Design Package de once artefactos congelado; Implementation Baseline vinculada al Snapshot/digest exactos; autorización SCC activa para ese alcance. Son precondiciones declaradas por la ruta, no una afirmación de que el runtime ya las haga cumplir automáticamente.

Ruta B expone sus fases canónicas B1–B12; sus siete agrupaciones especializadas se conservan como desglose subordinado. Ruta C expone C1–C12. Si la clasificación no está definida, la salida sigue siendo aclaración requerida y no incluye fases ni asignaciones.

### Ruta C — Iniciativa híbrida

La entrada `project_kind=HYBRID` exige un array `workstreams` no vacío. Cada workstream debe incluir `workstream_id`, tipo `NEW`, `EXISTING` o `SHARED`, owner y scope. Los IDs deben ser únicos; las dependencias deben apuntar a workstreams existentes y no pueden ser autorreferentes. El conjunto debe incluir al menos un workstream NEW y uno EXISTING. Cada workstream SHARED exige `provider_owner` y `consumer_owner`.

El contrato devuelve las doce fases C, las precondiciones de ejecución y los workstreams normalizados. No aprueba decisiones SCC, no valida contratos técnicos de interfaz ni ejecuta tareas. La revisión de compatibilidad, contratos, riesgos, grafo de dependencias, Snapshot integrado y autorización por workstream siguen bajo los controles de diseño/gobierno existentes.

## Asignación inicial

### Ruta A — Producto nuevo

Primera asignación:
- `sdlc.discovery`: problema, usuarios, necesidad, alcance inicial y oportunidad.
- `sdlc.customer_discovery`: hipótesis de usuario, evidencia de demanda, entrevistas/validación y necesidades por segmento.

El comité de oportunidad puede activarse por `new_product_proposal`, solicitud explícita o gate de oportunidad/inversión. No reemplaza las etapas A1–A10.

### Ruta B — Producto existente

Primera asignación:
- `sdlc.discovery`: propósito, usuarios, flujos, alcance y contexto actual.
- `sdlc.solution_architect`: arquitectura, repositorios, servicios, datos e integraciones.
- `sdlc.security`: seguridad, permisos, secretos (solo referencias), privacidad y riesgos.
- `sdlc.qa`: inventario de pruebas, cobertura y confiabilidad de la línea base.
- `sdlc.documentation`: inventario documental y referencias de evidencia.

B1 es estrictamente de solo lectura. No se ejecutan reparaciones, refactorizaciones, migraciones ni despliegues durante diagnóstico. La evaluación de viabilidad y la estrategia de intervención se desarrollan en B2 y B3, sujetas a revisión SCC.

La lista inicial es una propuesta de cobertura, no una asignación de permisos. Agent Director puede recomendar especialistas de dominio adicionales con el contexto real del proyecto. El catálogo y las restricciones de SCC prevalecen.

## El comité de cinco agentes: función y límites

El workflow `scc-opportunity-evaluation-five-phase` es una evaluación de oportunidad/viabilidad, no el equipo fijo para todas las etapas del proyecto.

| Rol | Agente | Responsabilidad |
|---|---|---|
| Estrategia | `opc.strategy` | Alineación, oportunidad, valor, objetivos y escenarios. |
| Viabilidad técnica | `sdlc.technical_feasibility` | Arquitectura, tecnología, dependencias, factibilidad y riesgos técnicos. |
| Viabilidad financiera | `sdlc.financial_feasibility` | CAPEX/OPEX, ingresos, caja, rentabilidad y sensibilidad. |
| Red Team | `sdlc.red_team` | Refutar dictámenes, encontrar contradicciones, supuestos débiles y riesgos omitidos. |
| Integrador | `sdlc.committee_moderator` | Integrar los dictámenes y objeciones; recomendar GO, NO_GO o PIVOT sin ocultar disenso. |

La ejecución existente realiza tres evaluaciones independientes en paralelo, después Red Team y finalmente Integrador. Verifica el dossier y publica el artefacto para revisión SCC. Requiere autorización SCC, Snapshot y medición completa de uso. El resultado exige decisión humana y no autoriza fondos, contratos ni efectos externos.

En proyectos existentes no se ejecuta automáticamente en B1. Puede activarse cuando se solicita expresamente o cuando la evaluación alcance un gate de viabilidad/inversión definido por SCC.

## Implementación de las rutas A/B/C

Nuevo módulo: `packages/opc_agents/src/opc_agents/project_intake.py`

- `build_project_intake(event)` valida `project_id` y `request_id`.
- Selecciona Ruta A/B/C únicamente con `project_kind=NEW|EXISTING|HYBRID`; HYBRID exige partición validada de workstreams.
- Devuelve la etapa inicial, los agentes iniciales existentes en el catálogo y, para C, workstreams validados.
- Calcula por separado si la política existente exige comité.
- Devuelve `CLARIFICATION_REQUIRED` y cero asignaciones cuando falta el tipo de proyecto.
- Expone las funciones transversales como responsabilidades de gobierno/orquestación, no como agentes ejecutores.

Pruebas nuevas: `packages/opc_agents/tests/test_project_intake.py`
- Proyecto nuevo → Ruta A y comité de oportunidad.
- Proyecto existente → Ruta B y diagnóstico sin comité forzado.
- Proyecto existente en gate de viabilidad → comité requerido.
- Tipo ausente → aclaración, sin agentes asignados.
- Identidad de proyecto obligatoria.

## Qué está y qué no está conectado

**Existe en el repositorio:**
- Contratos de Ruta A/B/C de doce fases; los desgloses especializados A/B permanecen subordinados.
- Verificadores de expedientes y revisiones y `LifecycleGovernanceService`.
- Catálogo OPC, selección determinista, Agent Director, especificación de agentes y diseño de equipos.
- Workflow CAYU de cinco agentes para evaluación de oportunidades.
- Project Director, Memory Manager, Copilot, Agent Selector, Prompt Director y QCID como capacidades del ciclo de vida/gobierno.

**Límite de integración:**
- El módulo nuevo selecciona ruta y genera una propuesta inicial de asignación. No encola tareas CAYU ni ejecuta agentes.
- `maybe_enqueue_committee()` y `handle_committee_task()` son seams que requieren callables de CAYU; el trigger documenta que no es un registro nativo de task.
- `LifecycleGovernanceService` verifica y persiste transiciones, pero no ejecuta el trabajo de cada etapa.
- El paquete de Agent Director compila manifiestos y asignaciones, pero su documentación reconoce que el runtime assignment/CAYU registration no está implementado en ese paquete.
- No se afirma todavía una coordinación automática end-to-end que, desde una única recepción, ejecute todas las etapas A/B/C, convoque especialistas, recoja entregables y solicite las revisiones SCC correspondientes.

## Validación

Comando previsto desde `packages/opc_agents`:

```bash
PYTHONPATH=src python -m pytest -q tests/test_project_intake.py
```

Se añadieron pruebas para A/B y para C (partición NEW/EXISTING/SHARED, owners de interfaz, dependencias desconocidas). Los tests no se han ejecutado durante este cambio. No declarar PASS, E2E ni despliegue operativo hasta ejecutar la suite y verificar la conexión con el worker CAYU 0.28.0 y el API SCC real.

## Próximo cierre técnico

1. Conectar la recepción autenticada de SCC a `build_project_intake`, usando el proyecto y Snapshot persistidos.
2. Persistir el plan de ruta/etapa/agentes en el registro canónico SCC, con digest e idempotencia; no crear una autoridad paralela.
3. Resolver agentes y perfiles aprobados mediante Agent Director y política SCC; Prompt Director compila manifiestos exactos.
4. Traducir cada asignación aprobada a tareas CAYU nativas con identidad de proyecto, etapa, tarea, Snapshot, autorización y límites.
5. Hacer que el gate de inversión y la revisión formal de diseño se resuelvan en SCC y se comprueben como precondiciones del despacho de implementación, reutilizando autorización/Snapshot existentes.
6. Recibir resultados/artefactos; Project Director actualiza observaciones, QCID evalúa evidencia y Copilot comunica bloqueos/decisiones.
7. Avanzar solo mediante el gate SCC existente y aceptación del expediente exacto. Nunca por la mera finalización de una tarea CAYU.
8. Probar Ruta A, B y C en escenarios independientes, incluyendo rechazo, workstreams huérfanos, interfaces SHARED incompletas, reintento, recuperación y aislamiento entre proyectos.


## Reconciliación normativa del ingreso — 2026-12-26

La recepción del usuario ocurre por Copilot. El contrato `build_project_intake(event)` es un selector determinista de ruta y propuesta inicial de asignación; **no es por sí solo el registro administrativo SCC**, no valida la necesidad, no decide inversión y no autoriza ejecución. La integración debe preservar la solicitud original y su expediente en SCC.

La secuencia de decisión queda endurecida de la siguiente manera:

1. Copilot recibe la necesidad y distingue solicitud original, hechos, hipótesis y vacíos.
2. SCC registra el encargo en estado recibido/pendiente de evaluación. Registrar no equivale a aprobar.
3. Memory Manager recupera contexto y procedencia.
4. Project Director organiza el expediente y propone la clasificación preliminar A/B/C. La ruta puede revisarse con nueva evidencia.
5. Discovery investiga la necesidad real, problema, usuarios, contexto, causas y alternativas.
6. Prefactibilidad filtra opciones y riesgos.
7. Factibilidad desarrolla escenarios, costos, recursos, arquitectura viable, dependencias y riesgos.
8. SCC decide explícitamente si se avanza a definición, se autoriza un piloto limitado, se devuelve, se aplaza o se rechaza.
9. Solo después de decisión favorable se formalizan objetivos, alcance, requisitos, indicadores y criterios de aceptación.
10. Diseño, revisión formal, Design Package y Snapshot preceden a la autorización exacta de ejecución.
11. CAYU ejecuta únicamente el trabajo autorizado; QCID/SCC verifican y aceptan de forma independiente.

La salida `lifecycle_phases` de intake representa la secuencia de ruta, pero no demuestra que el runtime ejecute automáticamente cada fase ni que sus gates estén aplicados. `execution_preconditions` expresa precondiciones del contrato; se debe verificar que los entrypoints de lifecycle/dispatch las comprueben antes de permitir efectos. El estado `PREPARED_PENDING_SCC_APPROVAL` sigue siendo preparación, nunca aprobación.

### Pruebas de transición requeridas

- Registro inicial no crea una decisión APPROVE ni autorización de ejecución.
- Clasificación ausente/inválida no asigna ni despacha especialistas.
- Prefactibilidad/factibilidad incompletas bloquean decisión favorable según política.
- Decisión SCC REJECT/DEFER/RETURN bloquea definición/dispatch en el alcance correspondiente.
- Decisión favorable no habilita por sí sola CAYU; exige diseño revisado, Snapshot/digest y autorización exacta.
- Snapshot cambiado, digest discrepante o autorización revocada bloquean dispatch.
- Reintentos/recovery conservan la misma identidad de operación y no duplican autorización ni tarea.
- QCID/SCC no aceptan por mera finalización de workflow.

Estas pruebas son requisitos de aceptación, no resultados ejecutados. No se declara enforcement completo hasta comprobarlo contra el servicio SCC y CAYU reales.

## Estado de integración E2E Ruta A — verificación 2026-12-26

La revisión del repositorio confirma que `build_project_intake()` selecciona NEW→Ruta A y devuelve doce fases y asignaciones iniciales, pero es una función de clasificación/propuesta. No persiste el proyecto ni encola trabajo. La prueba `test_project_intake.py` valida ese contrato, no un proyecto ejecutado.

No existe un harness que ejecute A1–A12. Playwright cubre la UI; `test_scc_cross_process_workload_e2e.py` cubre parte del transporte/identidad SCC; las pruebas de `LifecycleGovernanceService` validan contratos históricos A1–A10. Ninguna conecta todos esos elementos en un único proyecto nuevo.

Brechas runtime confirmadas:
- El lifecycle service persiste transiciones A1–A10 y no orquesta tareas CAYU.
- La preparación OPC es preparation-only.
- La API deployment SCC conserva `_UnavailableRuntime` y no está conectada al bridge de despacho CAYU.
- El worker nativo de oportunidad no es un ejecutor genérico de las doce fases de proyecto.
- La relación entre las doce fases Route A y los diez contratos históricos aún no constituye un ledger runtime integrado y probado.

No se debe añadir una prueba con fakes que simule el recorrido y se presente como E2E completo. La especificación de aceptación y el orden de implementación quedan en `00-RUTA-COMPLETA-E2E-SCC-CAYU.md`, §24. Estado: **NOT IMPLEMENTED / NOT RUN**.



## Implementación incremental: persistencia durable de intake — 2026-12-26

Se añadió `packages/opc_agents/src/opc_agents/project_intake_store.py` con `SQLiteProjectIntakeStore`, usando SQLite file-backed y esquema append-only. La implementación:
- persiste la salida completa de `build_project_intake()` con digest SHA-256 canónico;
- impone unicidad por `(project_id, request_id)` e identidad `intake_id`;
- permite reintento idempotente únicamente cuando identidad y contenido coinciden exactamente;
- rechaza rebind de un mismo expediente a contenido distinto;
- bloquea UPDATE/DELETE mediante triggers SQLite;
- permite recuperar el expediente tras cerrar y reabrir la conexión y valida el digest antes de reconstruir el objeto tipado.

Pruebas añadidas en `packages/opc_agents/tests/test_project_intake_store.py`: recuperación Route A tras reopen, idempotencia, conflicto de contenido y append-only.

**Límite explícito:** esto persiste la clasificación/plan inicial de intake en una tabla SCC SQLite, pero todavía no integra la recepción HTTP autenticada, no enlaza con el Project Director como registro maestro, no persiste el ledger A1–A12, no crea tareas CAYU y no ejecuta gates. Por tanto no cambia el estado de aceptación: Route A E2E completa sigue NOT IMPLEMENTED / NOT RUN hasta que se conecten esos componentes y el harness multiproceso.


## Registro de validación y CI — 2026-12-26 (continuación)

Se incorporó un paso independiente al workflow `.github/workflows/test.yml`:

```bash
cd packages/opc_agents
PYTHONPATH=src:../scc_governance/src uv run --python 3.14 --no-sync python -m pytest -q tests/test_project_intake.py tests/test_project_intake_store.py
```

El paso separa visiblemente la regresión de clasificación NEW→A y la persistencia del intake del resto de la suite OPC. La suite general continúa ejecutando todos los tests del paquete; este paso no reemplaza ni reduce cobertura.

**Resultado observado en GitHub:** el HEAD consultado es `4ed7b888a42bd7fc08745e8e28c38e64cd81de7f`. La consulta de ejecuciones asociadas a ese SHA no devolvió runs `push` ni `pull_request`. Por tanto, no hay log de pytest disponible y el estado de ejecución es **NOT OBSERVED / NOT VERIFIED**, no PASS ni FAIL. La causa de la ausencia de runs no está determinada; no se atribuye a un fallo de código.

**Comando reproducible de validación focalizada** (en el checkout de la rama):
`PYTHONPATH=src:../scc_governance/src uv run --python 3.14 --no-sync python -m pytest -q tests/test_project_intake.py tests/test_project_intake_store.py`

**Comando de suite completa OPC**:
`PYTHONPATH=src:../scc_governance/src uv run --python 3.14 --no-sync python -m pytest -q`

No se declara que ninguno de estos comandos haya sido ejecutado por esta sesión. La ejecución debe quedar acreditada por un job CI o log reproducible antes de marcar pruebas como aprobadas.

## Endurecimiento de validación del intake — 2026-12-26

La frontera de persistencia se endureció para rechazar objetos de dominio malformados antes de serializarlos o abrir una transacción de escritura. Ahora valida tipos y presencia de `project_id`, `request_id`, `description` y `lifecycle_route`; enumera los tipos esperados para `project_kind` y `status`; exige una ruta canónica para `ROUTE_SELECTED` y `UNDECIDED` para `CLARIFICATION_REQUIRED`; y valida `initial_stage`, colecciones de roles/fases y workstreams.

Se añadieron cuatro casos parametrizados de regresión: identificador nulo, estado con tipo incorrecto, contradicción entre estado de aclaración y ruta seleccionada, y etapa booleana (que Python trataría como entero si no se excluye expresamente).

**Validación CI:** el commit anterior `dbc45ff73cc82bb7c85370859638a12a29b856ac` sí tiene dos ejecuciones SUCCESS (push y pull_request, cuatro jobs cada una), pero esas ejecuciones preceden a este endurecimiento. Los nuevos casos quedan pendientes de la siguiente ejecución CI; no se les atribuye PASS todavía.
