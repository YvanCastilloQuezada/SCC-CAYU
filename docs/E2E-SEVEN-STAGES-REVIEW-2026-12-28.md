# Reconciliación de la prueba E2E de siete etapas — 2026-12-28

## Resultado corregido

La inspección inicial se había fijado en el HEAD `d826862` y concluyó erróneamente que el test de tres procesos no estaba presente en la rama de integración. La comprobación posterior del HEAD `e092d0579cb72bc030f0a671f276a23b5a455003` demuestra que el test sí está incorporado.

Test de aceptación:
`cayu-app/tests/test_opportunity_e2e_support.py::test_three_process_governed_dispatch_executes_worker_and_reconciles`

La función de prueba del HEAD actual es idéntica, línea por línea, a la función que se había ejecutado en el commit histórico `372febec14dff221389c27b25680a16f837f5e19` (112 líneas). No se requiere copiarla, crear una segunda prueba ni fusionar la rama histórica.

## Evidencia del HEAD actual

- Rama: `feature/opc-agent-catalog-v1`.
- HEAD verificado: `e092d0579cb72bc030f0a671f276a23b5a455003`.
- PR #1: abierta, Draft, no fusionada.
- Workflow PR: [52291045810](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52291045810).
- Los cuatro jobs terminaron `success`: `cayu-app`, `scc_governance`, `opc_agents` y `scc-container`.
- Job CAYU: `cayu check` correcto; suite pytest: **131 passed, 1 warning**; adaptador OPC ArtifactStore: **4 passed**.
- El test de tres procesos forma parte de `test_opportunity_e2e_support.py`, que es descubierto por la ejecución general `python -m pytest -q` del job CAYU. Por tanto, el escenario de aceptación se ejecutó dentro de esa suite aprobada en el SHA indicado.

## Qué demuestra el test

El test crea una fixture SCC mediante servicios de dominio antes de iniciar el servidor HTTP. La fixture contiene una única autorización, Snapshot e intent persistidos. Luego levanta tres procesos OS independientes:
1. SCC HTTP con identidad humana de desarrollo y credencial workload para CAYU.
2. CAYU HTTP con la ruta interna de despacho/readback.
3. Worker nativo CAYU.

El escenario llama el despacho gobernado SCC con el intent y payload existentes, repite exactamente la petición, espera la tarea nativa, lee el resultado/artefacto por HTTP y ejecuta la reconciliación SCC. Las aserciones comprueban identidad estable de task en despacho y replay, estado final `SUCCEEDED`, autorización original y existencia de las bases/ArtifactStore aislados.

La implementación usa un proveedor determinista de pruebas; no acredita inferencia GPU real ni ejecución productiva. El test no debe describirse como una prueba de recuperación tras matar y reiniciar los tres procesos durante una misma operación.

## Reconciliación de la divergencia histórica

La comparación de refs `d826862` y `372febec` sigue reportando divergencia (101 commits ahead y 892 behind). Ese dato no justifica integrar toda la rama histórica. El elemento concreto de valor —el test de aceptación— ya está presente en el HEAD actual y es idéntico al test histórico. Los helpers, fixture, runtime y harness requeridos también están presentes en la rama actual y pasan la suite CI.

Decisión:
- **Conservar** el test de tres procesos y su infraestructura actual.
- **No portar** el test otra vez: sería duplicación.
- **No fusionar ni cherry-pickear** la rama histórica completa.
- **No eliminar** el historial de ejecución aprobado; conservarlo como procedencia de la prueba.
- **No crear** otro harness, fixture, autorización, dispatcher o job duplicado.

## Estado de las siete etapas

| # | Etapa | Estado verificado |
|---:|---|---|
| 1 | Fixture SCC de dominio, con Snapshot/autorización/intent persistidos | PASS en test |
| 2 | Arranque de SCC HTTP, CAYU HTTP y worker como procesos independientes | PASS en test |
| 3 | Dispatch gobernado con Snapshot/autorización/intent existentes | PASS en test |
| 4 | Worker nativo CAYU y tarea real del store de tareas | PASS en test |
| 5 | Resultado durable, recibo y lectura del artefacto por HTTP | PASS en test |
| 6 | Reconciliación SCC e intent final `SUCCEEDED` | PASS en test |
| 7 | Reinicio de procesos durante una operación, recuperación durable y replay sin duplicados tras interrupción | PENDIENTE; no queda probado por el test anterior |

## Trabajo que sí queda pendiente

1. Añadir o localizar una prueba separada de interrupción y reinicio controlado de SCC/CAYU/worker, sin duplicar el test E2E ya existente.
2. Demostrar que tras la interrupción se conserva el mismo `authorization_id`, `dispatch_intent_id`, `runtime_execution_id/task_id`, receipt y digest; que el replay no crea otra tarea ni otra autorización.
3. Verificar explícitamente los puntos de fallo entre reserva del runtime ID en SCC, creación de tarea CAYU, ejecución, publicación del artefacto y reconciliación.
4. Ejecutar esa prueba en CI y registrar SHA, workflow, jobs y resultado.
5. Mantener QCID independiente y aceptación humana como gates separados; el PASS técnico E2E no los sustituye.

## Corrección de la auditoría previa

Las afirmaciones de la versión anterior que decían que el test no existía en la rama actual, que el test de tres procesos solo vivía en la rama histórica, o que había que portarlo/reconstruirlo quedan **superadas y no deben usarse como estado vigente**. Se conserva el documento por trazabilidad, pero esta versión es la decisión de reconciliación vigente.

No se habilitó producción ni se fusionó PR #1.
