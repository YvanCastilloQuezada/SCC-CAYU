# Auditoría de integración funcional de Ruta A, Ruta B y gobierno operativo

Fecha: 2026-12-25
Base de revisión: ramas y Pull Requests visibles en GitHub en esta fecha.
Alcance: revisión estática de código, contratos, dependencias, metadatos de PR y resultados CI publicados. No se ejecutaron pruebas nuevas ni se accedió a servidores locales.

## Dictamen ejecutivo

Las dos rutas y sus contratos de etapas existen en la línea de trabajo OPC. También existen componentes de selección/preparación de agentes, Project Director, QCID, perfiles administrativos y worker nativo CAYU. Sin embargo, no forman todavía una única cadena de ejecución aceptada de extremo a extremo. La presencia de módulos, PRs abiertos o CI verde de commits anteriores no prueba que todas las responsabilidades estén conectadas en el mismo HEAD ni que la operación completa se ejecute.

La prioridad no es reescribirlos. Es reconciliar las dependencias entre PRs, integrar selectivamente las implementaciones compatibles con CAYU 0.28.0 y cerrar los enlaces funcionales que se detallan abajo.

## Tres pasadas independientes

### Pasada 1 — Modelo organizativo, rutas y comité

Evidencia inspeccionada en SCC-CAYU PR #1:
- Catálogo OPC: 16 roles organizativos, 23 roles de ciclo de vida y 22 especialistas dinámicos.
- Comité de oportunidad con cinco disciplinas/roles mínimos, Red Team, derecho de réplica y moderación.
- Ruta A: A1 estudios preliminares; A2 preinversión; A3 anteproyecto; A4 factibilidad; A5 plan de negocio; A6 desarrollo; A7 implementación; A8 lanzamiento/comercialización; A9 operación/mantenimiento; A10 optimización/evolución.
- Ruta B: B1 diagnóstico/descubrimiento; B2 evaluación de estado/viabilidad; B3 estrategia de intervención; B4 arquitectura/plan objetivo; B5 ejecución controlada; B6 validación/aceptación; B7 operación/evolución.
- Los contratos exigen expedientes, evidencia, digest y aceptación SCC entre etapas; B1 tiene frontera de solo lectura y B5/B6 controlan cambios y verificación.

Conclusión:
- Las rutas están modeladas y tienen contratos especializados.
- Los cinco roles son el mínimo de coordinación, no el máximo de participantes. Los especialistas adicionales deben seleccionarse por dominio, riesgo y complejidad.
- Debe conservarse la independencia de Red Team y moderación.
- Las disciplinas comercial, legal y operativa deben quedar explícitamente cubiertas en los dictámenes requeridos, aunque se incorporen como especialistas adicionales y no como plazas permanentes del comité mínimo.
- Los contratos de etapas no equivalen a ejecución: A6–A10 y B5–B7 requieren conexión al despacho, workers, artefactos, validación y aceptación SCC.

### Pasada 2 — Dirección, selección, preparación y ejecución

Evidencia inspeccionada:
- SCC-CAYU PR #23 añade preparación de agentes vinculada al contexto de ciclo de vida SCC. Reutiliza AgentNeedAnalyzer, AgentDirector/Agent Selector y Prompt Director; produce manifiestos y evidencia de preparación; persiste mediante audit_events de SCC, con digest, idempotencia y lectura de retorno.
- PR #23 expone POST /v1/lifecycle/preparations con principal autenticado y permiso lifecycle:prepare. Rechaza etapas incorrectas y deja el estado PREPARED_PENDING_SCC_APPROVAL.
- PR #23 declara CI SUCCESS en workflow 51267860357 para el HEAD 2e4f502836676567921c020fdd6fc0df5d48b8c4: OPC 259 passed/1 skipped; SCC 453 passed/1 skipped/31 subtests; CAYU app 45 passed/1 warning; ArtifactStore adapter 4 passed; cayu check passed.
- La propia descripción del PR #23 mantiene como límites el proveedor de contexto de dominio autoritativo y el recorrido completo lifecycle → dispatch → receipt.
- PR #20 conecta preparación con SCCGovernedCayuAdmission, valida alcance/digest/manifest, consume fencing/permit y registra recibo. Sin embargo, declara que el enqueuer nativo inyectado aún no está conectado al resource router CAYU 0.28.0.
- PR #1 contiene worker nativo para scc.opportunity.evaluate, workflow de cinco fases, TaskStore/ArtifactStore, leases/recovery y preflight de proveedores. Su PR está abierto, draft, no mergeable y acumula 358 commits/90 archivos; no es seguro fusionarlo como bloque.
- PR #32 aporta pruebas multiproceso y HTTP. La evidencia CI SUCCESS del run 51520540296 corresponde al commit anterior 303fdeea. Los tests añadidos después, hasta 28e4b57a según la descripción del PR, no tienen CI posterior acreditada. El alcance declarado alcanza creación de tarea nativa CAYU y correlación básica, pero no worker independiente, workflow real, artefacto final y reconciliación SCC.

Conclusión:
- Agent Selector y Prompt Director están conectados a la preparación gobernada en PR #23; eso no significa que toda preparación ya se despache.
- CAYU tiene worker y ejecución nativa en una rama amplia, pero la ruta desde preparación aprobada hasta worker real, artefacto y reconciliación no está acreditada en un HEAD integrado.
- Project Director en SCC persiste objetivos, planes versionados, tareas y dependencias; las revisiones publicadas son inmutables. El módulo inspeccionado declara expresamente que no despacha ni ejecuta tareas.
- No se encontró evidencia suficiente de que Project Director consuma de forma continua eventos/estados durables de CAYU para calcular avance, hitos, bloqueos y desviaciones. Esa conexión sigue siendo un cierre técnico concreto, no una razón para crear otro planificador.
- CAYU debe conservar la dirección operativa y la asignación/recuperación de workers. Project Director controla conformidad con el plan publicado. SCC autoriza cambios de baseline, alcance y presupuesto.

### Pasada 3 — Gobierno administrativo, QCID, identidad y aceptación

Evidencia inspeccionada:
- El catálogo OPC contiene perfiles como opc.ceo, opc.chief_of_staff, opc.coo, opc.cfo, opc.accounting y opc.administration.
- La existencia de esos perfiles no acredita por sí sola identidad autenticada, asignación de capacidades SCC, permisos efectivos, límites de presupuesto ni auditoría de su ejercicio.
- SCC PR #19 incorpora QCID: evaluaciones append-only ligadas a proyecto/etapa/artefacto/digest, hallazgos, verificación independiente, mitigaciones y propuestas de mejora. QCID recomienda y aporta evidencia; no autoriza despacho, presupuesto, despliegue ni aceptación empresarial.
- SCC PR #19 incluye una gran incorporación vendor/cayu/0.27.0. Esa rama no debe integrarse como bloque en la línea activa: CAYU 0.27.0 está en cuarentena y no debe reintroducirse.
- SCC-CAYU PR #32 prueba identidad de workload a través de proceso y HTTP, pero su propio alcance limita lo que demuestra: no equivale a aceptación productiva completa del worker.
- SCC PR #22 aparece cerrado/mergeado; sus componentes de Snapshot y despacho no deben volver a copiarse ni reimplementarse sin comparar el estado actual de SCC.

Conclusión:
- QCID y Project Director son funciones distintas y deben permanecer separadas.
- Los perfiles administrativos OPC necesitan una conexión explícita perfil → capacidad → principal autenticado → permiso/ámbito → política/límite → operación auditada. El nombre del cargo nunca debe conceder permiso implícito.
- CFO/contabilidad/administración pueden preparar, registrar y conciliar; aprobación de gastos, contratos y decisiones críticas se mantiene bajo las políticas y aprobaciones SCC correspondientes.
- La identidad multiproceso está parcialmente probada; el ciclo completo de autorización, worker, recibo, artefacto, reconciliación y aceptación sigue siendo una puerta de cierre.

## Matriz consolidada de funcionamiento

| Responsabilidad | Evidencia encontrada | Estado verificable |
|---|---|---|
| Rutas A y B y contratos de etapas | OPC PR #1 y documentación de rutas | Modeladas; integración E2E no acreditada |
| Comité mínimo y especialistas adicionales | OPC catalog/committee en PR #1 | Implementación en rama; no consolidada en main |
| Agent Selector y Prompt Director | PR #23 lifecycle preparation | Preparación gobernada implementada en rama y CI calificada para ese HEAD |
| Project Director: objetivos, planes y dependencias | SCC ProjectDirectorStore | Persistencia/planificación implementada |
| Project Director: seguimiento continuo de ejecución CAYU | No se encontró consumidor de eventos CAYU conectado a proyección de hitos | No acreditado |
| CAYU: worker nativo y workflow de oportunidad | PR #1 | Código en rama no mergeable; no aceptar como integrado |
| Despacho preparado → CAYU nativo | PR #20 y PR #32 | Puentes y tests parciales; enqueuer/worker E2E completo no acreditado |
| QCID | SCC PR #19 | Base implementada en rama; no integrar el vendor CAYU 0.27.0 |
| Perfiles administrativos OPC | Catálogo OPC | Roles definidos; permisos/runtime SCC no acreditados |
| Identidad de workload | SCC-CAYU PR #32 | Prueba multiproceso parcial; último cambio posterior no tiene CI acreditada |
| Recepción final CAYU → SCC → propietario | Contratos de gobierno y evidencia | Contrato existente; cadena completa no acreditada |

## Decisiones de integración

1. No fusionar SCC-CAYU PR #1 como bloque: 358 commits, 90 archivos y estado no mergeable. Extraer selectivamente contratos, agentes y worker nativo después de reconciliar con main y con CAYU 0.28.0.
2. No fusionar PR #19 de SCC como bloque mientras incorpore vendor/cayu/0.27.0. Preservar la implementación QCID separando su código propio del vendor en cuarentena.
3. Mantener PR #23 como fuente de la preparación de ciclo de vida, pero resolver su base divergente antes de integrar: su base feat/scc-lifecycle-context-assembler-20261223 está 467 commits ahead y 34 behind respecto de main en la comparación consultada. No hacer merge directo.
4. No integrar PR #20 aislado: depende de la línea de identidad/dispatch y declara pendiente la conexión al router nativo CAYU.
5. Mantener PR #32 como evidencia de identidad y creación de tarea, sin extrapolar su CI anterior a commits posteriores ni llamarlo E2E completo.
6. No crear otro Project Director, QCID, Agent Director, selector, prompt director, scheduler, dispatcher, worker pool ni store.
7. No habilitar ejecución productiva hasta cerrar la secuencia autenticada y correlacionada: decisión SCC → Snapshot/digest → autorización única → intent/fencing → tarea CAYU → worker → artefacto/recibo → reconciliación SCC → aceptación.

## Siguiente secuencia técnica

1. Rebase/port selectivo de PR #23 sobre la línea canónica actual, preservando preparación, auditoría, identidad y tests; resolver dependencias con SCC PR #22 ya integrado.
2. Conectar estados/eventos nativos de CAYU al Project Director mediante un adaptador idempotente que use el registro de evidencia SCC existente. Correlación obligatoria: project, plan/revision, task, operation, authorization/intent, digest, event sequence, worker identity y artifact/receipt.
3. Conectar perfiles administrativos OPC con capacidades y permisos SCC auditables, empezando por consulta, presupuesto, contabilidad y preparación administrativa; separar explícitamente acciones que requieren aprobación humana.
4. Integrar comité y rutas desde PR #1 por dominios pequeños, eliminando duplicados y conservando CAYU 0.27.0 en cuarentena.
5. Completar la prueba cross-process con worker real, ejecución del workflow, publicación/read-back del artefacto, reintentos idempotentes, recibo y reconciliación final SCC.
6. Actualizar el índice, roadmap y documento rector con el HEAD exacto y los resultados reales de CI. No declarar completado ningún tramo sin evidencia del commit que lo contiene.

## Evidencia y limitaciones de esta auditoría

- Revisión realizada sobre GitHub: PR #1, #20, #23, #32 de SCC-CAYU y PR #19/#22 de SCC; diffs, rutas de código, descripciones de alcance, comparaciones de ramas y resultados CI publicados.
- CI SUCCESS del PR #23 corresponde al SHA especificado arriba, no a la rama principal ni a commits posteriores.
- CI SUCCESS del PR #32 corresponde al commit anterior señalado en su descripción; los tests añadidos después no tienen resultado CI acreditado.
- No se ejecutaron pruebas nuevas en esta revisión.
- No se fusionó ni cerró ningún PR, no se eliminó ninguna rama y no se habilitó producción.


## Addendum — Dependencias reales de las ramas y CI publicada

Fecha de ampliación: 2026-12-25.

La inspección de metadatos de los PR confirma la siguiente cadena de dependencias en SCC-CAYU:

`main` → PR #1 (catálogo OPC) → PR #5 (worker gobernado) → PR #6 (consolidación del núcleo SCC) → PR #22 (ensamblador de contexto de ciclo de vida) → PR #23 (preparación de agentes vinculada al contexto).

Esta cadena es una dependencia de ramas, no una serie de PRs independientes:
- PR #1: base `main`; 358 commits, 90 archivos, draft, no mergeable. No se encontró workflow run para su HEAD consultado.
- PR #5: base `feature/opc-agent-catalog-v1` (PR #1); 58 commits, 28 archivos, draft, mergeable. CI SUCCESS en run 50536148167 para su HEAD consultado.
- PR #6: base `integration/scc-cayu-single-governed-worker-20261219` (PR #5); 51 commits, 114 archivos, draft, mergeable. CI SUCCESS en run 51262851185 para su HEAD consultado.
- PR #22: base `architecture/scc-governance-consolidation-20261219` (PR #6); 3 commits, 3 archivos, draft, mergeable. CI SUCCESS en run 51265006749 para su HEAD consultado.
- PR #23: base `feat/scc-lifecycle-context-assembler-20261223` (PR #22); 67 commits, 14 archivos, draft, mergeable. CI SUCCESS en run 51269505278 para su HEAD consultado.

Los resultados CI son evidencia válida solo para los SHA de cada HEAD consultado. No demuestran que la cadena completa esté integrada en `main`, ni que el último código en otras ramas tenga el mismo resultado.

Comparación de `architecture/scc-governance-consolidation-20261219` con `main`:
- 464 commits ahead y 35 behind.
- 213 rutas diferentes: 198 archivos añadidos y 15 modificados.
- No hay eliminaciones en ese diff.
- Los 15 archivos modificados afectan workflow, README, configuración, composition root de CAYU, registro de agentes, transporte HTTP, workers, políticas, tests y lockfile.

Implicación:
- No se debe fusionar PR #23 directamente contra `main`: perdería dependencias de PR #22, #6, #5 y #1.
- Tampoco es correcto afirmar que los PR #5, #6, #22 y #23 estén integrados en la rama principal solo porque sus pruebas fueron satisfactorias en sus respectivos HEADs.
- La absorción requiere resolver la divergencia con `main`, integrar las 198 rutas nuevas por grupos de dependencia y reconciliar manualmente los 15 archivos modificados con los cambios posteriores de CAYU 0.28.0, IK_llama y la documentación canónica.
- El primer bloqueo de la cadena está en PR #1: es una rama grande y no mergeable, sin CI run visible para su HEAD consultado. Antes de incorporar sus dependencias se debe calificar y reconciliar ese contenido.

No se modifica código en este addendum. No se declara una integración funcional nueva ni se altera la matriz de capacidades que el propietario ya ha confirmado como implementada.
