# Cierre de revisión de las siete etapas E2E — 2026-12-28

## Alcance y regla de evidencia

Revisión realizada sobre el HEAD `d82686293a65685ed35bb489b7d7115eccdf4d2b` de `feature/opc-agent-catalog-v1`, PR #1. No se habilitó producción, no se fusionó el PR y no se ejecutaron procesos en infraestructura productiva.

Este documento distingue tres hechos que no deben confundirse:
1. CI verde sobre un SHA.
2. E2E multiproceso aprobado sobre otro SHA/otra línea.
3. E2E reproducido sobre el HEAD actual.

## Resultado de las siete etapas

| # | Etapa | Resultado comprobado en HEAD d826862 | Estado |
|---:|---|---|---|
| 1 | Revisar y reutilizar fixture SCC | Existe `prepare_governed_e2e_fixture()`, usa servicios de dominio, persiste Snapshot, autorización e intent en SQLite y devuelve payload correlacionado. | Revisada; no se duplicó |
| 2 | Procesos independientes | Existe `ThreeProcessHarness` para SCC HTTP, CAYU HTTP y worker nativo; SCC usa servidor WSGI concurrente. | Harness presente; arranque conjunto no ejecutado en esta sesión |
| 3 | Despacho con Snapshot/autorización/intent existentes | Existe `run_scc_governed_opportunity_http_cycle()`, recibe intent y payload persistidos, exige Snapshot exacto y hace replay del mismo POST. | Orquestador presente; ciclo HTTP no ejecutado en esta sesión |
| 4 | Worker nativo e identidad | Existe entrypoint `cayu-worker`; el runtime usa CAYU real, proveedor determinista de pruebas y stores persistentes compartidos entre procesos. | Implementación presente; ejecución conjunta no reproducida en esta sesión |
| 5 | Recibo y artefacto | Helpers existentes esperan tarea terminal y leen el artefacto por HTTP, verificando Snapshot y digest. | Helpers presentes; lectura real no reproducida en esta sesión |
| 6 | Reconciliación SCC | El orquestador invoca reconcile y verifica intent final `SUCCEEDED`, autorización, Snapshot, digest y runtime task ID. | Implementación presente; reconciliación real no reproducida en esta sesión |
| 7 | Recovery/replay sin duplicación | Hay cobertura de replay en helpers y pruebas unitarias/SQLite. La fixture y el harness no equivalen por sí solos a una prueba de interrupción/reinicio de los tres procesos durante la misma ejecución. | Cobertura parcial; recovery multiproceso sigue siendo gate |

## CI del HEAD actual

Ejecuciones verificadas en GitHub Actions:

- Push run: https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52290101651
- Pull Request run: https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52290104312

Los cuatro jobs de ambas ejecuciones terminaron `success`:
- `scc-container`
- `cayu-app`
- `scc_governance`
- `opc_agents`

En el job OPC Agents se reportaron 511 passed y 1 skipped. El job CAYU App completó `cayu check`, pytest y pruebas del adaptador OPC ArtifactStore. Esto es CI verde; no prueba que el escenario de tres procesos se haya ejecutado.

## Evidencia E2E histórica en otra línea

La especificación `00-RUTA-COMPLETA-E2E-SCC-CAYU.md` conserva una sección de aceptación del 2026-12-27 que reporta:
- commit `372febec14dff221389c27b25680a16f837f5e19` en la línea `e2e/scc-governed-dispatch-reconciliation`;
- workflow `52148659701`, 4/4 jobs success;
- test `test_three_process_governed_dispatch_executes_worker_and_reconciles` aprobado en CI y local;
- ciclo SCC → CAYU HTTP → worker nativo → receipt/artifact → readback → SCC reconciliation, con intent `SUCCEEDED`.

Esta evidencia es relevante, pero no se puede atribuir al HEAD d826862. La comparación de commits entre d826862 y 372febec reporta ramas divergentes: 101 commits ahead y 892 behind, con cambios en los mismos archivos de E2E, API, stores y reconciliación. No es seguro fusionar esa línea completa ni cherry-pickearla sin reconciliar sus dependencias y contratos.

## Hallazgo de integración que bloquea declarar el E2E actual aprobado

El HEAD d826862 contiene:
- fixture de dominio SCC;
- harness de tres procesos;
- proceso HTTP SCC concurrente;
- proceso HTTP CAYU;
- worker nativo CAYU;
- orquestador SCC-governed dispatch/replay/readback/reconcile.

Pero el workflow `.github/workflows/test.yml` no invoca un test de integración que ensamble esos componentes. El job CAYU ejecuta la suite general y el test de soporte del ArtifactStore; el job SCC ejecuta la suite de gobernanza; el job OPC ejecuta unit tests. El test de tres procesos de aceptación está documentado en la línea E2E separada, no demostrado en d826862.

No se debe presentar la existencia de helpers como ejecución de extremo a extremo.

## Decisión técnica y siguientes acciones

1. Mantener PR #1 abierto y Draft; no fusionar.
2. Reconciliar selectivamente la línea E2E histórica con la rama de integración actual. No mezclar 101 commits ni hacer merge de ramas divergentes sin análisis por archivo y contrato.
3. Portar o reconstruir sobre HEAD actual el test de aceptación de tres procesos, usando la fixture y el harness existentes, sin crear stores, autorizaciones ni dispatchers paralelos.
4. Incorporar ese test como job explícito de CI, con base SQLite temporal y ArtifactStore aislado.
5. Añadir interrupciones/reinicio y demostrar replay con el mismo intent, authorization_id, task_id/operation_id y receipt; verificar que no se duplica la tarea.
6. Capturar manifiesto de evidencia con SHA, run IDs, IDs de proyecto/plan/task/Snapshot/authorization/intent/runtime/receipt, digests, logs y estado final.
7. Solo después de ese resultado, ejecutar QCID independiente y aceptación humana con referencias exactas.

## Conclusión

Las siete etapas fueron inspeccionadas contra la implementación existente. No se reescribieron componentes que ya existen. La infraestructura y el orquestador están presentes, pero la corrida E2E no fue ejecutada sobre HEAD d826862 en esta sesión. Existe evidencia histórica de una E2E aprobada en una rama divergente; su portabilidad al HEAD actual está pendiente. Por tanto, el estado correcto es: **CI actual verde; E2E histórica reportada PASS en otra línea; E2E reproducible en el HEAD actual pendiente de reconciliación y ejecución**.
