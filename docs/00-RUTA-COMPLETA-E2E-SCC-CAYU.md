# 00 — RUTA COMPLETA E2E SCC-CAYU

**Estado:** investigación/documentación en curso; E2E completa NO aprobada.
**Fecha de corte:** 2026-12-23.
**Rama:** test/scc-cross-process-workload-e2e-20261223.
**PR:** https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/32
**Arquitectura:** SCC gobierna y autoriza; CAYU 0.28.0 ejecuta. No crear otro motor, autorización, task store ni ciclo de vida.

Este es el punto de entrada canónico para retomar la validación. Registrar cada cambio, comando, ejecución, SHA, CI, resultado, incidencia y decisión. No declarar una fase superada sin evidencia reproducible.

---

## 1. Objetivo

Demostrar mediante procesos independientes que una única autorización SCC para una operación/Snapshot conduce a una ejecución del worker nativo CAYU 0.28.0 y que SCC conserva la correlación de extremo a extremo.

La E2E completa debe probar:
1. Una autorización SCC existente y única.
2. Un intent ligado a esa autorización y al request_digest exacto.
3. Claim de un worker CAYU autenticado por workload identity.
4. Identidad de worker derivada por SCC de la credencial firmada, nunca del body.
5. Lease y fencing token comprobados en cada transición.
6. Creación/entrega de tarea CAYU nativa con clave idempotente.
7. Ejecución real del worker CAYU y obtención del ID real de tarea/ejecución.
8. Registro de ese ID en el intent original de SCC.
9. Recibo correlacionado con autorización, intent, digest, tarea, ejecución y ejecutor.
10. Recuperación/reconciliación sin tarea duplicada ni segunda autorización.
11. Aislamiento de procesos y bases temporales; cero impacto productivo.

Una prueba HTTP, un mock, una llamada a funciones internas o un 404 deliberado NO son la E2E completa.

## 2. Arquitectura y responsabilidades

| Componente | Responsabilidad | Ruta |
|---|---|---|
| SCC Governance | Autorización, intent, identidad, fencing, estados y auditoría | packages/scc_governance/src/scc_core/ |
| SCC HTTP deployment | API gobernada y validación de principal/token | packages/scc_governance/src/scc_core/server.py y api.py |
| SCCDispatchClient | Cliente HTTP para lifecycle del intent | packages/opc_agents/src/opc_agents/scc_dispatch.py |
| CAYU task store | Persistencia y leasing de tareas nativas | CAYU 0.28.0 |
| CAYU opportunity worker | Ejecutar tarea nativa y completar recibo durable | cayu-app/operations/opportunity_worker.py |
| SCC authorization adapter | Verificación de intent/autorización desde CAYU | packages/opc_agents/src/opc_agents/scc_authorization.py |
| E2E harness | SCC y CAYU en procesos separados y almacenamiento temporal | packages/scc_governance/tests/ y pruebas de integración CAYU |

No confundir identidad del worker, identidad humana aprobadora, autorización de ejecución y lease/fencing.

## 3. Mapa de entrada al código

### 3.1 SCC
- packages/scc_governance/src/scc_core/server.py: create_deployment_app y configuración del deployment.
- packages/scc_governance/src/scc_core/api.py: rutas HTTP; separación principal_resolver/workload_principal_resolver; claim, claim-submission-recovery, submission-started y runtime-submission; permiso execution:worker y binding del motor.
- packages/scc_governance/src/scc_core/workload_auth.py: HMAC, audiencia, issuer, subject, motor, expiración y JTI de un solo uso.
- packages/scc_governance/src/scc_core/motor_registry.py: registro y binding del motor; bootstrap inmutable.
- packages/scc_governance/src/scc_core/execution_governance.py: autorización, intent, claim, lease, fencing, envío, runtime identity y recovery.

### 3.2 Cliente de despacho
packages/opc_agents/src/opc_agents/scc_dispatch.py:
- SCCDispatchClient
- get_intent()
- claim_intent()
- claim_submission_recovery()
- mark_submission_started()
- record_runtime_submission()

Los métodos lifecycle existen, pero la inspección no encontró una llamada desde el worker CAYU que conecte automáticamente el cliente con esas transiciones. Localizar el despachador real antes de crear uno nuevo.

### 3.3 CAYU 0.28.0
- cayu-app/operations/opportunity_worker.py: build_opportunity_authorization_adapter(), opportunity_task_handler(), run_opportunity_worker(); task store, lease, concurrencia 1 y recuperación.
- packages/opc_agents/src/opc_agents/scc_authorization.py: cliente de solo lectura para verificar autorización/intent.
- packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py: flujo ejecutado por CAYU.

### 3.4 Pruebas existentes
- packages/scc_governance/tests/test_scc_workload_api.py: claim, fencing, submission y recovery a nivel API.
- packages/scc_governance/tests/test_scc_cross_process_workload_e2e.py: HTTP entre test runner y proceso SCC independiente. Actualmente prueba autenticación/transporte, no ejecución CAYU completa.
- Revisar pruebas existentes de SCCDispatchClient, SCCAuthorizationAdapter, task store CAYU y opportunity_worker antes de añadir fixtures.

## 4. Flujo completo objetivo

Aprobador/identidad confiable
→ SCC Governance: autorización ALLOW única
→ intent ligado a authorization_id y request_digest
→ despachador gobernado
→ SCCDispatchClient: GET intent
→ SCC claim: token HMAC, worker derivado, lease y fencing_token
→ SCC submission-started con fencing vigente
→ CAYU task store: tarea nativa con operation_id/idempotency key y payload ligado a intent/autorización/digest
→ SCC runtime-submission: runtime_name=cayu y runtime_execution_id igual al ID real de la tarea
→ CAYU native opportunity worker
→ SCCAuthorizationAdapter verifica intent SUBMITTED y runtime_execution_id == task ID
→ ejecución del workflow
→ complete_managed_task con recibo durable
→ SCC readback/reconciliation: correlación y estado final.

Este flujo es el objetivo de integración, no una afirmación de que esté implementado actualmente.

## 5. Orden transaccional y riesgos

Reglas obligatorias:
- Una autorización por operación. El intent referencia esa autorización; dispatch/recovery no vuelve a llamar authorize().
- request_digest idéntico en autorización, intent, payload y recibo.
- worker identity derivada por SCC de issuer + subject verificados; no confiar en worker_id del JSON.
- Claim/transiciones validan owner, fencing y lease.
- submission-started es frontera de I/O externo. Resultado incierto: reconciliar; no reenviar a ciegas.
- Si existe runtime_execution_id, recovery reconcilia esa identidad y no crea otra tarea.
- CAYU verifica intent SUBMITTED y runtime_execution_id igual al ID real de tarea.
- No activar runtime productivo ni modificar _UnavailableRuntime para hacer pasar pruebas.
- Runtime de prueba determinista solo es admisible si el worker nativo CAYU real consume/ejecuta la tarea y el alcance se declara.

Dependencia de orden detectada:
El worker CAYU exige que el intent esté SUBMITTED, con runtime_name=cayu y runtime_execution_id igual al ID de la tarea. El despachador debe coordinar creación/aceptación de tarea y registro de identidad SCC sin permitir ejecución no registrada ni duplicación.

Inyectar fallos:
- antes de crear tarea;
- después de crear tarea y antes de registrar ID en SCC;
- después de registrar ID y antes del claim CAYU;
- durante ejecución;
- después de completar CAYU y antes del readback SCC.

La recuperación debe demostrar que no hay tareas duplicadas y se conserva el vínculo original.

## 6. Evidencia al 2026-12-23

### 6.1 PR #32
- Abierto, draft, no fusionado.
- Rama: test/scc-cross-process-workload-e2e-20261223.
- Head observado: 510b2aa373436d836ee93755aee9e396c38eab9b.
- Test: test_separate_scc_process_authenticates_real_workload_http_requests.
- Inicia proceso SCC WSGI independiente, usa SQLite temporal, bootstrap de motor/principal y credenciales de prueba.
- Token inválido → 403.
- Token válido contra intent inexistente → 404.
- Replay del mismo JTI → 403.
- Acredita frontera HTTP/HMAC y rechazo replay entre procesos. No acredita claim exitoso ni ejecución CAYU.

### 6.2 CI
- Run 51403684920: Tests, conclusión SUCCESS. scc-container, opc_agents, scc_governance y cayu-app reportados exitosos en ese run. Evidencia limitada a esa revisión; no sustituye la E2E completa.
- Run 51389836250:
  - opc_agents SUCCESS.
  - cayu-app SUCCESS.
  - scc_governance SUCCESS.
  - scc-container FAILURE en liveness.
  - La imagen Docker se construyó. El health check falló y el log terminó con “No such container: scc-governance-ci”.
  - El job ejecutado muestra docker run --detach --rm; el contenedor pudo desaparecer al terminar. El log muestra además SCC_WORKLOAD_TOKEN_KEYS con forma distinta de la configuración JSON descrita en el PR.
  - No atribuir causa definitiva hasta reconciliar el workflow exacto ejecutado con el archivo de la rama. Repetir sin --rm prematuro y capturar docker inspect/logs/exit code.
- Run: https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/51389836250

### 6.3 Integración no acreditada
- SCCDispatchClient contiene llamadas de lifecycle.
- opportunity_worker.py usa task store CAYU y SCCAuthorizationAdapter.
- No se acreditó que el worker o un despachador existente invoque SCCDispatchClient para reclamar y registrar envío.
- Esto bloquea la E2E completa; no demuestra que no exista otro punto de orquestación. Buscar referencias en todo el repositorio antes de implementar.

## 7. Fases y criterios de salida

| Fase | Trabajo | Criterio verificable |
|---|---|---|
| 00 | Inventario de entrypoints/referencias | Mapa real de llamadas y punto de orquestación |
| 01 | Autorización → intent | Una autorización, un intent, digest exacto |
| 02 | Cliente SCC → claim | Claim HTTP, worker derivado, lease y fencing |
| 03 | Creación tarea CAYU | Task ID real, idempotency key estable, payload correlacionado |
| 04 | Registro submission SCC | SUBMITTED con runtime ID real y fencing vigente |
| 05 | Worker nativo CAYU | Proceso independiente consume y ejecuta tarea |
| 06 | Verificación CAYU | SCC adapter confirma intent, autorización, digest y runtime ID |
| 07 | Recibo/readback | Recibo con IDs y digest coincidentes |
| 08 | Fallos/recovery | Sin duplicados, sin segunda autorización, fencing correcto |
| 09 | Repetición limpia | Reproducible, logs y resultados conservados |
| 10 | CI/cierre | Jobs verdes, cobertura y límites documentados |

La aceptación final falla si falta o no coincide cualquiera de:
authorization_id, dispatch_intent_id, request_digest, runtime_name, runtime_execution_id, task_id, receipt_id (o identificador durable equivalente), identidad autenticada del ejecutor, fencing_token y digest de artefacto/resultado cuando aplique.

También comprobar: una autorización por operación; una tarea por clave idempotente; mismo intent tras recovery; fencing obsoleto rechazado; replay rechazado; cero ejecución productiva.

## 8. Comandos de reproducción conocidos

Prueba HTTP cross-process actual:
```bash
cd packages/scc_governance
uv run --extra test python -m pytest -q tests/test_scc_cross_process_workload_e2e.py
```

Pruebas lifecycle SCC:
```bash
cd packages/scc_governance
uv run --extra test python -m pytest -q tests/test_scc_workload_api.py
```

Descubrir los nombres exactos de pruebas de cliente/worker antes de ejecutarlas; no inventar nombres. Registrar Python, uv.lock, SHA, comando, exit code y salida resumida.

## 9. Registro de ejecuciones

Añadir una fila por ejecución; nunca sobrescribir resultados anteriores.

| Fecha UTC | SHA/ref | Fase | Run/comando | Resultado | Evidencia |
|---|---|---|---|---|---|
| 2026-12-23 | 510b2aa373436d836ee93755aee9e396c38eab9b | HTTP cross-process | PR #32 | CI previo exitoso; no cubre CAYU | PR #32 |
| 2026-12-23 | e22591fc999ecea7ebf73b8f54cc9c541ea55ecc (merge ref) | Docker liveness | 51389836250 | FAIL: contenedor ausente durante health check | job 158781230253 |

## 10. Próximos trabajos basados en evidencia

1. Buscar todas las referencias de SCCDispatchClient y determinar si existe despachador real.
2. Localizar el punto de creación de tarea CAYU y su idempotency key.
3. Resolver secuencia segura tarea ↔ registro SUBMITTED, incluyendo fallos entre escrituras.
4. Añadir E2E cross-process que ejecute worker nativo CAYU.
5. Añadir recovery/reconciliation y prueba explícita de no duplicación.
6. Corregir y repetir smoke Docker; no inferir causa sin reconciliar workflow y log.
7. Mantener PRs draft y sin merge hasta completar pruebas y recibir autorización.

## 11. Cómo retomar

1. Abrir este documento primero.
2. Confirmar PR, rama y SHA actuales; este registro es una fotografía temporal.
3. Revisar sección 6 para no repetir trabajo.
4. Continuar por la primera fase sin criterio de salida en sección 7.
5. Actualizar este documento con cada hallazgo y evidencia.
6. No reabrir capacidades ya declaradas implementadas; verificar solo contratos concretos requeridos por la E2E.

Regla: todo cambio de código queda asociado a motivo, archivos, SHA/commit, tests, CI, resultado y limitaciones. Toda incidencia registra reproducción, causa demostrada (o hipótesis etiquetada), corrección y prueba de regresión.


---

## 12. Corrección documentada — puente de despacho encontrado

**Actualización posterior a la primera versión de este documento.** La inspección ampliada encontró un puente de despacho ya implementado. Por tanto, la conclusión anterior debe precisarse: no falta el módulo puente; falta acreditar e integrar su invocación desde el entrypoint operativo canónico.

### Archivo canónico encontrado
- cayu-app/operations/opportunity_dispatch.py
- SHA de blob observado: 4896dda043e76e9bdd03d6f59c5758a90411bc70
- Función: submit_opportunity_evaluation()
- Excepción: SCCDispatchSubmissionError

### Comportamiento verificado leyendo el código
1. Calcula opportunity_request_digest y rechaza payload modificado antes del claim.
2. Obtiene el intent SCC y compara authorization_id, project_id, plan_id, task_id y request_digest.
3. Usa un ID determinista: scc-opportunity-{intent_id}.
4. Si ya existe la tarea, verifica tipo e input inmutable; no crea una segunda.
5. Para PREPARED/CLAIMED llama claim_intent; para UNKNOWN/SUBMISSION_STARTED llama claim_submission_recovery.
6. Marca submission-started con fencing token.
7. Registra en SCC runtime_name=cayu y runtime_execution_id igual al ID determinista ANTES de hacer visible la tarea a workers CAYU.
8. Crea o recupera esa misma tarea nativa CAYU.
9. Si el intent ya está SUBMITTED/SUCCEEDED, valida la identidad runtime y recupera la tarea con el mismo ID.

Este orden resuelve la carrera que se había señalado: el worker no ve la tarea hasta que SCC ya registra SUBMITTED y el ID runtime exacto. No hay que diseñar un segundo dispatcher.

### Pruebas existentes del puente
Archivo: cayu-app/tests/test_opportunity_dispatch.py
SHA observado: 7fc21259ba8833b25159cf3d441f6b59d2d5c88a

Contiene cinco pruebas:
- creación de una tarea CAYU y registro de identidad exacta;
- recuperación de tarea existente sin duplicarla;
- recuperación después de reservar identidad SCC antes de crear tarea;
- rechazo de payload alterado antes del claim;
- recuperación de claim expirado.

**Limitación:** estas pruebas usan FakeDispatchClient y FakeApp/FakeTaskStore. Son pruebas unitarias del puente, no una E2E entre SCC y CAYU reales.

### Worker nativo y recibo
Archivo: cayu-app/operations/opportunity_worker.py
SHA observado: 965309cb8ac497164904b0c5c8c39a1b7d7a8dac

Archivo de autorización: packages/opc_agents/src/opc_agents/scc_authorization.py
SHA observado: fcba41a4308d33f5e5a738e6ee01b913399c17d5

Archivo de pruebas worker: cayu-app/tests/test_opportunity_worker.py
SHA observado: e17ea8ae1fa8389a8757ca54e02f8bbca5d2fd70

El worker verifica el intent y autorización mediante el adapter y completa la tarea con un resultado que incluye authorization_id, dispatch_intent_id, runtime_execution_id, project_id, plan_id, scc_task_id, request_digest, policy_version, receipt y usage. Las pruebas del worker usan FakeAuthorizationAdapter y FakeWorkflow; tampoco son E2E de ejecución real.

### Punto de integración que falta demostrar
La búsqueda de referencias en el código indexado encontró un caller histórico:
- cayu-app/scripts/run_cayu_http_server.py importa SCCDispatchClient y submit_opportunity_evaluation.
- Ese script no existe en la rama actual del PR #32 (fetch_file devolvió NOT_FOUND). Además, el servidor HTTP antiguo fue excluido deliberadamente de la línea activa por sus problemas de seguridad/contrato.

Conclusión precisa:
- El puente submit_opportunity_evaluation existe y sus pruebas unitarias cubren idempotencia y recuperación.
- El worker nativo existe y su contrato de recibo está probado unitariamente.
- No está acreditado que un entrypoint activo de la rama actual invoque el puente.
- No reintroducir run_cayu_http_server.py ni revivir el servidor antiguo. Integrar el puente en el entrypoint/canal de orquestación canónico de CAYU 0.28.0, o demostrar que ya está conectado mediante una referencia activa.
- La E2E siguiente debe ejecutar SCC HTTP real + submit_opportunity_evaluation real + task store CAYU real + worker nativo en proceso separado + SCCAuthorizationAdapter real. Solo el proveedor/workflow de inferencia podrá ser determinista de prueba; no sustituir el worker ni los stores por fakes.

### Próxima fase revisada
La siguiente tarea ya no es diseñar el puente. Es:
1. Localizar el entrypoint de orquestación activo de CAYU 0.28.0 y confirmar su contrato de invocación.
2. Conectar ahí submit_opportunity_evaluation si no está conectado.
3. Construir E2E cross-process con SQLite/almacenamiento temporal y secretos efímeros.
4. Ejecutar el worker nativo en un proceso independiente, esperar el recibo durable y comprobar los IDs/digests.
5. Inyectar crash después del registro SUBMITTED y antes de creación/lectura de la tarea; verificar recuperación con el mismo task ID.
6. Añadir la prueba de no duplicación y actualizar este registro con SHA, comando, CI y resultado.


---

## 13. Corrección adicional — entrypoint activo de integración confirmado

La inspección del árbol completo de CAYU 0.28.0 encontró el punto de integración activo que no había aparecido en la búsqueda inicial:

**Archivo:** cayu-app/integrations/http/__init__.py  
**SHA de blob observado:** f42df8318e495a5cef7b585864061baa49500aea

Dentro de build_router(app, ...) están conectados:
- POST /app/internal/scc/opportunity-evaluations
  - autentica Bearer CAYU_SCC_DISPATCH_TOKEN con comparación constante;
  - valida el conjunto exacto de campos del payload;
  - crea SCCDispatchClient.from_environment();
  - llama directamente submit_opportunity_evaluation(app, request=payload, scc_dispatch_client=client, ...);
  - traduce errores de SCC a 503 y conflictos de dispatch a 409;
  - devuelve task_id, task_type, dispatch_intent_ref y SUBMITTED.
- GET /app/internal/scc/opportunity-evaluations/{task_id}
  - consulta la tarea real del task_store;
  - valida type, input y metadata de correlación;
  - devuelve estado, input, metadata y resultado para reconciliation.
- GET /app/internal/scc/opportunity-evaluations/{task_id}/artifacts/{artifact_id}
  - valida receipt, identidad de tarea, autorización, intent, digest y runtime_execution_id;
  - lee el artefacto desde el ArtifactStore configurado;
  - verifica tamaño y SHA-256 del contenido y del dossier.

**Conclusión corregida:** el puente sí está conectado a una ruta activa de CAYU 0.28.0. La conclusión de la sección 12 que decía que no estaba acreditado un entrypoint activo queda supersedida por esta evidencia. El servidor HTTP histórico run_cayu_http_server.py sigue excluido y no debe recuperarse.

### Ruta operativa real consolidada

SCC (API + workload identity)
→ SCCDispatchClient (packages/opc_agents)
→ CAYU POST /app/internal/scc/opportunity-evaluations (integrations/http/__init__.py)
→ submit_opportunity_evaluation (operations/opportunity_dispatch.py)
→ task store nativo CAYU (task ID determinista scc-opportunity-{intent_id})
→ SCC registra runtime_name=cayu y runtime_execution_id antes de publicar tarea
→ run_opportunity_worker (operations/opportunity_worker.py)
→ SCCAuthorizationAdapter verifica autorización e intent SUBMITTED contra task ID
→ workflow y ArtifactStore
→ complete_managed_task / recibo
→ CAYU GET readback de tarea y artefacto
→ SCC reconciliation adapter / verificación de receipt.

La ruta de entrada está implementada en el código; aún falta ejecutar y registrar la E2E completa entre procesos reales.

### Evidencia que falta, redefinida

Ya no se debe trabajar en diseñar ni conectar el dispatcher. La siguiente prueba debe:
1. Levantar SCC deployment real en proceso separado y SQLite temporal.
2. Levantar CAYU 0.28.0 HTTP/API real en otro proceso con task store y ArtifactStore temporales.
3. Crear la autorización/intent canónicos en SCC una sola vez.
4. Invocar la ruta POST CAYU con el token machine-to-machine y payload exacto.
5. Comprobar que SCC claim/submit registra el ID determinista antes de que el worker pueda ver la tarea.
6. Ejecutar run_opportunity_worker en proceso independiente y verificar que el adapter SCC real acepta solo el intent SUBMITTED ligado a esa tarea.
7. Esperar la finalización nativa, consultar GET de readback y validar receipt/artifact SHA-256.
8. Ejecutar recovery/reconciliation y probar que no se duplica la tarea ni la autorización.
9. Inyectar cortes de proceso en las fronteras de persistencia y repetir.

### Pruebas unitarias localizadas y su alcance

- cayu-app/tests/test_opportunity_dispatch.py: cinco tests, todos con FakeDispatchClient/FakeApp/FakeTaskStore.
- cayu-app/tests/test_opportunity_worker.py: pruebas del handler con FakeAuthorizationAdapter/FakeWorkflow.
- No son inútiles: prueban reglas locales e idempotencia; simplemente no sustituyen el recorrido HTTP + SQLite + worker real.

**Próximo punto de entrada técnico:** inspeccionar las pruebas existentes de integrations/http y SCCOpportunityReconciliationAdapter; construir la E2E sobre esos entrypoints, sin crear otro endpoint ni otro dispatcher.


### 13.1 Cobertura de rutas CAYU ya existente

Archivo: cayu-app/tests/test_web_app.py  
SHA observado: 364b7a26aa8eee37b8424f0789129a17e4c43998

La suite construye el router real con FastAPI TestClient y prueba:
- readback de tarea SCC con token machine-to-machine;
- rechazo de token incorrecto;
- proyección de receipt;
- lectura de artefacto y validación de SHA-256.

La prueba usa InMemoryTaskStore, tarea simulada y ArtifactStore de prueba. Es una prueba de integración HTTP in-process para readback, no una ejecución multiproceso.

No encontré en ese archivo una prueba del POST /app/internal/scc/opportunity-evaluations. Por tanto, falta cubrir ese endpoint con el router real y SCCDispatchClient real contra SCC HTTP real. La ruta activa sí existe en integrations/http/__init__.py; no confundir ausencia de test de POST con ausencia de implementación.

### 13.2 Próxima implementación de prueba, sin cambiar runtime

Construir el harness E2E con dos procesos:
- proceso SCC: create_deployment_app, SQLite temporal, bootstrap motor/principal y workload HMAC;
- proceso CAYU: app/build_app, router HTTP real, task store persistente temporal, ArtifactStore temporal, token machine-to-machine y worker nativo.

La prueba debe invocar el POST CAYU real; no llamar directamente submit_opportunity_evaluation desde el test runner. Esto valida la ruta HTTP de producción de CAYU sin usar el servidor antiguo.

Después de recibir task_id, el harness espera el worker nativo, consulta el GET readback y valida receipt/artifact. Un workflow determinista de test puede sustituir inferencia externa, pero no task store, router, dispatcher, SCC adapter ni worker.

## Corrección de wiring — 2026-12-27

La modificación temporal que intentó conectar `build_cayu_scc_integration()` a `create_deployment_app()` fue revertida. El análisis del flujo operativo activo demuestra que ese no es el punto correcto de integración para la E2E de oportunidad y que el transporte genérico `CayuHTTPTransport` (`/api/task-types`, `/api/tasks`) no equivale al contrato SCC-CAYU ya implementado.

La ruta operativa de oportunidad ya existente es:
- CAYU `POST /app/internal/scc/opportunity-evaluations`;
- `submit_opportunity_evaluation()`;
- `SCCDispatchClient` hacia los endpoints de lifecycle/dispatch intent de SCC;
- task store nativo CAYU;
- worker nativo;
- readback autenticado de task y ArtifactStore.

Por tanto, el flujo real de oportunidad usa SCC como autoridad de dispatch/intent y CAYU como motor de ejecución. El runtime genérico de `SCCService` no debe conectarse por conveniencia a un segundo camino de submit que pueda competir con ese protocolo. `create_deployment_app()` conserva `_UnavailableRuntime` para la superficie genérica; esto no invalida por sí mismo el protocolo inverso CAYU→SCC usado por la ruta de oportunidad.

Se retiraron del código y test los cambios de wiring genérico:
- `server.py`: revertido.
- `test_scc_server.py`: prueba de wiring incorrecto retirada.
- La afirmación documental de que el runtime genérico quedó conectado al deployment fue retirada.

**Estado correcto:** el protocolo de dispatch de oportunidad SCC↔CAYU existe en la ruta dedicada. La E2E cross-process sigue pendiente. El siguiente trabajo debe verificar y ejecutar esa ruta dedicada, no conectar `CayuRuntimeAdapter` como un dispatcher paralelo.

## 14. Verificación de CI y delimitación de E2E — 2026-12-26

### CI del HEAD revisado

Commit revisado: `e35eaf8d7ef86c1a63297b284fb5955f0b6013f4`.

Workflow run: `52034945339`.

Resultado observado al consultar GitHub:
- `opc_agents`: SUCCESS.
- `cayu-app`: SUCCESS.
- `scc_governance`: SUCCESS.
- `scc-container`: SUCCESS.

Los cuatro jobs terminaron correctamente. Esto valida la matriz CI configurada para ese commit, no acredita por sí solo la E2E completa de oportunidad entre procesos.

### Qué cubre realmente la prueba cross-process existente

Archivo: `packages/scc_governance/tests/test_scc_cross_process_workload_e2e.py`.

La prueba levanta un proceso HTTP SCC separado, usa SQLite persistente y verifica:
- rechazo de credencial de workload incorrecta;
- aceptación de token válido y consumo de JTI de un solo uso;
- ciclo de dispatch intent PREPARED → CLAIMED → SUBMISSION_STARTED → SUBMITTED;
- fencing token y persistencia de runtime_execution_id, authorization_id y request_digest.

**Límite de cobertura:** el proceso separado es SCC. La segunda prueba ejecuta el lifecycle de dispatch por HTTP, pero no levanta CAYU HTTP, no invoca el POST CAYU de oportunidad, no ejecuta el worker nativo CAYU y no verifica el readback del ArtifactStore. Por tanto, no debe etiquetarse como E2E SCC→CAYU completa.

### Estado de la reconciliación

El adapter `SCCOpportunityReconciliationAdapter.reconcile()`:
- inspecciona la tarea CAYU mediante el runtime inyectado;
- exige que la identidad runtime coincida con el intent SCC persistido;
- vuelve a leer la autorización canónica y comprueba su scope y vigencia en el instante de submission;
- resuelve el Snapshot persistido;
- delega la validación de tarea, receipt, identidad de workload, ejecutor, claim generation, dossier, uso y artefactos a `verify_cayu_opportunity_evidence()`;
- lee artefactos mediante `runtime.read_artifact(task_id, artifact_id)`, renovando el lease de reconciliación antes de cada lectura.

La verificación de contenido se realiza sobre bytes obtenidos por el runtime reader, no solamente sobre un digest declarado en el receipt. Aun así, la E2E debe demostrar que ese reader está conectado al endpoint CAYU autenticado y al ArtifactStore real del proceso CAYU.

### Deuda de dependencias SQLite-only identificada

En `cayu-app/pyproject.toml`, la dependencia declarada continúa siendo:

```toml
"cayu[otel,postgres,server]==0.28.0"
```

El `uv.lock` confirma que el paquete virtual `cayu-app` conserva los extras `otel`, `postgres` y `server`, y que el extra postgres introduce `psycopg` y `psycopg-pool`.

Esto contradice la decisión de arquitectura SQLite-only. No se ha modificado el lock manualmente ni se declara resuelto: quitar el extra exige regenerar `uv.lock` con uv y validar el lock en CI. El siguiente cambio debe retirar solo `postgres`, conservar los extras requeridos `otel` y `server`, regenerar el lock de forma reproducible y verificar que no queden dependencias PostgreSQL transitivas en el entorno de `cayu-app`.

### Próxima secuencia obligatoria

1. Resolver la dependencia PostgreSQL y regenerar/validar `uv.lock`.
2. Crear el harness multiproceso sobre entrypoints existentes: SCC HTTP real, CAYU HTTP real, task store SQLite, ArtifactStore, dispatcher HTTP y worker nativo.
3. Invocar el POST CAYU real; no llamar al dispatcher directamente desde el test.
4. Ejecutar worker en proceso independiente y usar proveedor/workflow determinista solo para aislar inferencia externa, sin sustituir router, dispatcher, stores, autorización ni worker.
5. Hacer readback autenticado de tarea y bytes de artefacto; ejecutar reconciliación SCC y verificar correlación completa.
6. Añadir fallos inyectados en las fronteras de persistencia y probar recuperación idempotente sin duplicar tarea ni autorización.

No habilitar ejecución productiva ni fusionar PR #62 como consecuencia de estos resultados. La condición de salida de esta fase es evidencia reproducible de la ruta completa, no únicamente CI verde.
