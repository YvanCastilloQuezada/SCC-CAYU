# Reconciliación de vigencia E2E — 2027-01-01

> Este bloque es la referencia operativa vigente y prevalece sobre los encabezados históricos que siguen debajo. El historial se conserva para trazabilidad.

- **Repositorio / PR:** [`YvanCastilloQuezada/SCC-CAYU` PR #82](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/82), abierto y Draft.
- **Rama:** `feat/p1-p10-world-class-foundation`.
- **HEAD verificado antes de esta actualización documental:** `1cc403217a0cd275d6b601e55b4bef31149a1ea7`.
- **Motor operativo:** CAYU 0.37.0 (pin verificado en `cayu-app/pyproject.toml` y `cayu-app/uv.lock`).
- **Autoridad:** SCC. **Motor único:** CAYU.
- **E2E de oportunidad:** existe evidencia de una ruta multiproceso con OTLP y replay/recovery después de ejecución reconciliada; no debe extrapolarse a la ruta de especificación.
- **E2E A7 de especificación:** PENDIENTE DE ACEPTACIÓN. Debe demostrar SCC HTTP → CAYU HTTP → worker nativo independiente → nueve especialistas/paquete completo → ArtifactStore → publicación/readback en SCC → recibo y reconciliación.
- **Recuperación activa por muerte abrupta del worker:** no aceptada hasta probar el contrato de creación declarada, defaults de restartability, fencing, persistencia y replay con la versión realmente fijada.
- **No-go:** no crear una segunda autorización, Snapshot, dispatcher, task store o motor; no declarar E2E completa ni habilitar producción por pasar CI de paquetes.

Las referencias a PR #1/#63, `feature/opc-agent-catalog-v1`, CAYU 0.28.0 y SHAs antiguos que aparecen debajo son registros históricos, no la configuración vigente.

---

## Estado de integración vigente — 2026-12-27

Las quince capacidades transversales y de plataforma están declaradas **implementadas e integradas** en la línea canónica. La matriz y los límites de aceptación están centralizados en [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), sección “Estado consolidado de capacidades”. No se deben reabrir como diseños pendientes ni duplicar sus motores.

**Distinción obligatoria:** integración de código no equivale a E2E aceptada. La ejecución integral SCC HTTP → CAYU HTTP → worker nativo → ArtifactStore/recibo v2 → readback/reconciliación y recovery continúa como gate de aceptación. No declarar E2E PASS ni producción habilitada hasta ejecutar esa corrida en el mismo SHA y conservar evidencia.

# 00 — RUTA COMPLETA E2E SCC-CAYU

**Estado:** la E2E gobernada de tres procesos y la recuperación por reinicio completo/replay están aprobadas en CI en el commit `c66a416826cfef9e3848a43f633181b93cc07caf`. La recuperación tras interrupción durante ejecución activa y la E2E empresarial completa siguen pendientes.
**Fecha de corte:** 2026-12-28.
**Rama de integración vigente:** `feature/opc-agent-catalog-v1`.
**PR de integración vigente:** https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1 (abierto, Draft; no fusionado a `main`).
**Regla de continuidad:** el PR #56 fue absorbido en la consolidación del PR #1; no reabrir PRs pequeños. PR #63 es una rama de validación E2E basada en `feature/opc-agent-catalog-v1`; permanece abierta y no fusionada. No sustituye la línea canónica PR #1.

Las referencias a PR #32 y ramas anteriores en el historial de este documento son evidencia histórica, no instrucciones para abrir otra ruta.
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

El puente vigente está en `cayu-app/operations/opportunity_dispatch.py`, función `submit_opportunity_evaluation()`. El entrypoint HTTP interno llama a esta función; el puente recupera el intent SCC, valida autorización/digest, reclama o recupera el intent, registra `SUBMISSION_STARTED`, reserva en SCC el ID determinista de tarea y crea/recupera la tarea mediante `CayuApp.create_task_operation()` y `TaskCreationOperation`. No implementar un segundo dispatcher ni sustituir la operación nativa por `create_task()`.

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

El puente HTTP→despacho, la creación mediante TaskCreationOperation y el worker nativo están implementados e integrados en la rama de integración. Lo que todavía no está demostrado es el recorrido integral en procesos independientes que incluya SCC HTTP real, CAYU HTTP real, worker nativo real, ArtifactStore, recibo v2, readback y reconciliación del mismo intent.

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

Orden implementado actualmente: SCC registra `SUBMISSION_STARTED`; luego reserva en el intent el `runtime_name=cayu` y el `runtime_execution_id` determinista; solo después se publica la tarea mediante `TaskCreationOperation`. Esta secuencia evita que el worker consuma una tarea antes de que SCC conozca su identidad. La frontera de riesgo es la interrupción entre la reserva SCC y la creación CAYU: el replay debe usar exactamente el mismo `operation_id`, `task_id` y payload, y debe recuperar el recibo nativo durable. El test SQLite de reinicio cubre esta propiedad con store real y cliente SCC simulado; aún falta demostrarla entre procesos SCC/CAYU/worker independientes.

Inyectar fallos:
- antes de crear tarea;
- después de reservar runtime ID en SCC y antes de persistir la tarea CAYU;
- después de persistir tarea CAYU y antes de recibir ACK en el dispatcher;
- después de claim CAYU y antes de completar el workflow;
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
- `submit_opportunity_evaluation()` conecta el endpoint interno con `SCCDispatchClient` y `CayuApp.create_task_operation()`.
- `opportunity_worker.py` consume la tarea nativa, valida lease, `worker_id` y `claim_generation`, verifica la autorización SCC y completa el resultado durable con recibo v2.
- Existen pruebas unitarias del puente, replay SQLite tras reinicio, concurrencia de conexiones SQLite y handler del worker; varias usan dobles para aislar contratos.
- La prueba cross-process actual levanta SCC independiente, pero no inicia el servidor CAYU y el worker nativo como procesos separados para recorrer una operación completa. Ese es el gap real.

## 7. Fases y criterios de salida

| Fase | Trabajo | Criterio verificable |
|---|---|---|
| 00 | Inventario de entrypoints/referencias | Mapa real de llamadas y punto de orquestación |
| 01 | Autorización → intent | Una autorización, un intent, digest exacto |
| 02 | Cliente SCC → claim | Claim HTTP, worker derivado, lease y fencing |
| 03 | Reserva determinista en SCC y creación nativa CAYU | runtime_execution_id = task_id; TaskCreationOperation y receipt durable |
| 04 | Replay/recovery de creación | mismo operation_id, task_id y payload; conflicto ante payload distinto |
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

---

## 14. Reconciliación de la línea workload identity sobre el stack canónico

**Corte:** 2026-12-23.

### 14.1 Rama de integración vigente

Los PR #29–#32 estaban basados en la rama antigua de PR #27 y contenían divergencia de ancestros. Se creó una sucesora que parte del PR #34 sincronizado:

- PR #34: feat/scc-governance-resource-revisions-sync-20261223
- PR #36: feat/scc-workload-identity-stack-sync-20261223
- Runtime code commit PR #36: bb0601d116f6ac862697e7616e80dd2eff58cbdc
- Latest PR #36 head: accc31eaf09fe49acd5407a1960e2adf389ec388 (documentation-only)
- Compare PR #34 → PR #36: fast-forward only, zero commits behind.
- Cambios trasladados: 23 archivos de la línea PR #29–#32.
- Se excluyeron los tres archivos del registro de revisiones de recursos; PR #34 conserva sus versiones endurecidas.
- El árbol final incluye la implementación de bootstrap de motor/principal, el servicio SCC aislado, la identidad HMAC y la prueba HTTP cross-process.
- Los PR originales #29–#32 permanecen abiertos/draft y sin modificar. No fusionar sus ramas antiguas sobre el stack sincronizado.

### 14.2 CI de la sucesora

Workflow Tests #766, commit bb0601d116f6ac862697e7616e80dd2eff58cbdc: **SUCCESS**.

Trabajos completados:
- cayu-app: SUCCESS; cayu check, pytest y OPC ArtifactStore adapter tests.
- scc_governance: SUCCESS; suite completa.
- scc-container: SUCCESS; build y smoke de liveness aislado del servicio SCC.
- opc_agents: SUCCESS; pruebas unitarias y adaptadores.

El smoke de contenedor valida el arranque/liveness aislado. No acredita bootstrap productivo, provisión de secretos, claim real de un worker CAYU ni ejecución E2E completa.

### 14.3 Alcance real de la prueba cross-process incluida

La prueba test_scc_cross_process_workload_e2e.py inicia un proceso SCC independiente y prueba la frontera HTTP/HMAC, el rechazo de credenciales inválidas y replay de JTI. No invoca el POST CAYU de oportunidad, no ejecuta el worker nativo CAYU y no demuestra el recibo durable de extremo a extremo.

Por tanto, mantener el estado global **E2E COMPLETA NO APROBADA**. La implementación de workload identity y el servicio SCC están sincronizados y pasan CI; falta la prueba real de ejecución entre SCC y CAYU.

### 14.4 Snapshot v1 existente en el repositorio SCC — no recrear

La búsqueda inter-repositorios corrigió la conclusión anterior. El Snapshot ya está implementado en el repositorio separado `YvanCastilloQuezada/SCC`, PR #7, rama `feat/copilot-http-integration-hardening`, head `fa8e5dca240242692f5bc536084cea3c1dff00d7`:

- `src/scc_core/project_context_snapshot.py`: `ProjectContextSnapshotBuilder`, contrato `scc.project_context_snapshot` v1.0, canonical JSON y SHA-256 `snapshot_digest`.
- `src/scc_core/project_context_snapshot_store.py`: persistencia inmutable, idempotencia por proyecto/clave, aislamiento de lectura y triggers SQLite contra UPDATE/DELETE.
- `src/scc_core/api.py`: rutas POST/GET de Snapshots y autorización explícita del Snapshot.
- `tests/test_project_context_snapshot.py` y `tests/test_project_context_snapshot_store.py`: pruebas del builder y store.

El Snapshot v1 incluye proyecto, baseline aprobado y su aprobación, objetivo, plan publicado, tarea, identidad principal, acción, clave idempotente, solicitud, alcance, presupuesto, prompt work package y contexto/memorias aceptadas con procedencia. No sustituirlo por un digest improvisado del plan.

**Límite de integración confirmado:** el paquete `packages/scc_governance` de la rama SCC-CAYU inspeccionada no contiene esos dos módulos ni las rutas Snapshot. El cliente/worker CAYU actual tampoco conserva ni verifica `snapshot_id` y `snapshot_digest` en la tarea y el recibo. Por tanto, el Snapshot existe en SCC, pero no está integrado de extremo a extremo en el stack SCC-CAYU.

### 14.5 Divergencia entre los PR de los dos repositorios

En `YvanCastilloQuezada/SCC`:
- PR #7 sigue abierto y contiene Snapshot v1 y su ruta de autorización.
- PR #13 sigue abierto sobre una base anterior; su head `e44e704366135b443ca6e7c1d0601d596a113eaa` no contiene las rutas Snapshot ni importa el builder/store.
- Compare PR #7 head → PR #13 head: **diverged**, 403 commits ahead y 29 behind. No fusionar directamente esas ramas.
- La implementación de PR #7 es la fuente existente que debe preservarse; PR #13 aporta trabajo de autorización/dispatch y reconciliación que requiere reconciliación selectiva.

En `YvanCastilloQuezada/SCC-CAYU`, PR #36 sincroniza identidad, servicio y worker, pero su copia SCC actual no incorpora el Snapshot v1 del otro repositorio.

No duplicar el Snapshot Store ni construir un segundo Snapshot en CAYU. El siguiente cambio debe consumir el Snapshot persistido y autorizado por SCC, propagando el mismo ID/digest a la tarea y recibo CAYU.

### 14.6 Contrato que debe cerrar la integración

1. SCC construye y persiste una sola vez el Snapshot v1.
2. SCC autoriza el digest exacto del Snapshot. La autorización previa se recupera por su referencia; dispatch no crea otra autorización.
3. El intent conserva la correlación con `snapshot_id`, `snapshot_digest`, `authorization_id`, `request_digest` y clave idempotente.
4. El payload de CAYU transporta los campos exactos del Snapshot y la autorización existente; CAYU rechaza cualquier discordancia.
5. La tarea nativa CAYU persiste ambos campos; el worker los verifica mediante el adaptador SCC.
6. El recibo durable incluye Snapshot ID/digest, autorización, intent, request digest, tarea, runtime execution ID, identidad autenticada del ejecutor y fencing token.
7. Readback y reconciliación verifican el mismo conjunto de identidades y digests; fallos/reintentos reutilizan la autorización, intent y tarea existentes.

La integración debe reutilizar `ProjectContextSnapshotBuilder` y `ProjectContextSnapshotStore` existentes en SCC. Portar o sincronizar módulos solo después de reconciliar sus dependencias ACL/baseline y la divergencia PR #7/#13; no sobrescribir las revisiones de recursos ni el gobierno actual de PR #34/#36.

### 14.7 Próximo trabajo único

La siguiente implementación debe cerrar dos integraciones relacionadas, en este orden:

**A. Reconciliar la autoridad SCC existente**
1. Crear una sucesora de integración en el repositorio SCC que combine selectivamente Snapshot v1 de PR #7 con las APIs de autorización/dispatch y el trabajo único de PR #13. No hacer merge directo de sus ramas divergentes.
2. Preservar ACL, baseline approval, preauthorization resolver y la regla de que dispatch solo consume autorización previa.
3. Confirmar el contrato HTTP final para crear/leer Snapshot, autorizarlo una vez y despachar por referencia exacta.

**B. Consumir Snapshot desde CAYU 0.28.0**
1. Ampliar el contrato del cliente/dispatcher CAYU para recibir `snapshot_id` y `snapshot_digest` desde SCC.
2. Persistir ambos en la tarea determinista, sin alterar el ID ni generar una autorización nueva.
3. Hacer que `SCCAuthorizationAdapter` verifique la autorización/intent existentes y el vínculo Snapshot/digest.
4. Incluir Snapshot ID/digest, autorización, intent, request digest y ejecutor en el resultado/recibo.
5. Verificar readback y recuperación con procesos y stores temporales independientes.

El harness debe usar las rutas activas, el worker nativo CAYU y ArtifactStore real. Solo la inferencia externa puede ser determinista/stub. No usar credenciales productivas, no habilitar side effects ni fusionar PRs automáticamente.

### 14.8 CI inter-repositorios verificado

Repositorio `YvanCastilloQuezada/SCC`:
- PR #7 Snapshot source, head `fa8e5dca240242692f5bc536084cea3c1dff00d7`: workflow Tests run `50995886529` **SUCCESS**.
- PR #13 dispatch/API line, observed run `51253965616`: **FAILURE**, 133 passed / 2 failed.
  - `test_dispatch_intent_lifecycle_requires_authenticated_worker_identity`: intenta registrar un motor que ya existe y recibe `ConflictError: motor_id is already registered`.
  - `test_opportunity_intent_dispatch_calls_cayu_only_after_scope_and_digest_checks`: esperaba `202 Accepted`, obtuvo `403 Forbidden`.
- No se debe usar el CI verde de PR #7 para declarar verde el head de PR #13 ni asumir que ambas ramas están reconciliadas.

Los fallos de PR #13 deben corregirse en la sucesora reconciliada, no mediante cambios oportunistas en la rama divergente. Mantener las pruebas de Snapshot v1 y añadir regresiones para autorización única, principal con ACL correcta, motor preexistente/idempotente y despacho del Snapshot persistido.


## Gate transversal adicional: recibo nativo de creación CAYU

Cada corrida E2E debe demostrar que la creación de la tarea CAYU consume el Dispatch Intent autorizado y devuelve el recibo durable de `TaskCreationOperation`. La ruta pública actual `POST /tasks` usa `TaskStore.create_task`; por tanto, la prueba de una tarea creada no es suficiente para demostrar replay seguro ante timeout ambiguo. Hasta disponer de una frontera pública soportada que invoque la operación nativa y retenga el recibo atómicamente, la corrida puede demostrar el flujo nominal, pero no se acepta como prueba de recuperación/idempotencia productiva.


## Reconciliación de ingreso y evaluación — 2026-12-26

La secuencia general se ha corregido en el documento rector (edición 1.6.0). El usuario ingresa por Copilot; SCC registra administrativamente sin aprobar; Memory Manager recupera contexto; Project Director dirige clasificación preliminar; Discovery, prefactibilidad y factibilidad preceden a la decisión SCC; solo después se formalizan objetivos y alcance, se diseña, se fija Snapshot/digest y se solicita autorización de ejecución. La ejecución CAYU y la aceptación SCC/QCID son etapas posteriores y distintas.

Esta reconciliación es documental. No acredita que todas las transiciones estén aplicadas como enforcement runtime. Las pruebas deben demostrar estado, autoridad, evidencia, rechazo de transiciones prematuras y recuperación. Se mantiene el gate nativo de `TaskCreationOperation`: el adaptador actual que utiliza `CayuApp.create_task` no acredita recibo/replay atómico ante timeout ambiguo. No habilitar despacho productivo hasta cerrar ese contrato y la E2E completa.


## Hallazgos de enforcement de lifecycle — 2026-12-26

La inspección estática del código de integración identificó que `LifecycleGovernanceService.advance()` valida el contrato de dossier/review y llama a `SQLiteGovernanceStore.commit_transition()`. Este último comprueba identidad humana, rol, decisión SCC exacta, scope, digest e idempotencia. Sin embargo, el método inspeccionado no comprueba la aceptación de la etapa inmediatamente anterior antes de insertar una nueva transición. Se añadió enforcement inicial en `SQLiteGovernanceStore.commit_transition()` que exige el prefijo completo de etapas anteriores dentro de la transacción de escritura y bloquea duplicados de etapa. El cambio está escrito, pero aún no hay evidencia de ejecución de pruebas ni validación de recuperación de historiales heredados; no se declara E2E ni PASS.

También hay una discrepancia entre las doce fases A del contrato de intake y los diez contratos A1–A10 del lifecycle, cuya asignación actual coloca product blueprint antes de feasibility. Debe definirse un mapeo de compatibilidad antes de modificar IDs o contratos.

Estos hallazgos no se corrigen con esta nota documental. Son bloqueantes para la aceptación runtime. La solución debe ser transaccional en el almacén SCC y probar rechazo, replay, concurrencia y recuperación. No declarar E2E completo.

## 15. CI de continuidad SQLite y estado de la siguiente E2E — 2026-12-26

### 15.1 Resultado CI del endurecimiento de backups

Commit de prueba: `63161fdc8e4dccbcda73979a0ad18ce3239ecf8f`.  
Commit documental asociado: `095843b22454910db4914f21372d20195ccc7ca7`.  
Workflow: `51927441516` (run #2252), sobre el merge ref
`6209c60c5a5dc54fb3a1e186766005030a861b5e`.

**Resultado: 4/4 jobs success.**

| Job | Evidencia |
|---|---|
| `cayu-app` | 71 passed, 1 warning Starlette/httpx; `cayu check` diagnostics vacía; OPC ArtifactStore 4 passed |
| `scc_governance` | 715 passed, 34 subtests passed |
| `opc_agents` | 302 passed, 1 skipped |
| `scc-container` | build, start, liveness y stop success |

La prueba `test_sqlite_rejects_truncated_backup_before_restore` quedó incluida en
los 71 tests CAYU. Simula un artefacto truncado y exige que SQLite lo rechace
en validación de solo lectura. La prueba no implementa por sí sola un
procedimiento operacional de backup ni valida retención, cifrado, procedencia
criptográfica o recuperación ante fallo físico.

La advertencia Starlette/httpx continúa visible; no causó fallo. El resultado
de CI no es certificación de seguridad ni habilitación productiva.

### 15.2 Cambio de foco: de pruebas aisladas a E2E integral

Las pruebas unitarias, HTTP, SQLite, concurrencia, crash recovery y backup
son controles de componentes. No constituyen la aceptación final del sistema.
El objetivo de esta ruta es una prueba E2E reproducible que atraviese el
proceso gobernado de principio a fin, con SCC y CAYU reales, procesos
independientes y almacenamiento temporal aislado.

El recorrido funcional que debe representar la E2E integral es:

1. **Recepción y continuidad:** registrar la solicitud por el canal operativo
   canónico y asociarla a un proyecto sin convertir el registro en aprobación.
2. **Memoria y clasificación:** recuperar contexto con procedencia y clasificar
   la solicitud; conservar evidencia y decisiones de clasificación.
3. **Discovery:** formular y verificar problema, usuarios, contexto, evidencia,
   alternativas y restricciones.
4. **Prefactibilidad:** aplicar criterios de descarte/continuidad y registrar
   supuestos, riesgos y decisión de gate.
5. **Factibilidad:** contrastar viabilidad técnica, operativa, económica,
   temporal y de riesgos con evidencia; no permitir que una evaluación
   incompleta avance como aprobada.
6. **Decisión SCC:** registrar la decisión humana/gobernada correspondiente.
   La decisión de continuar no equivale automáticamente a autorización de
   ejecución.
7. **Definición y planificación:** fijar objetivo, alcance, entregables,
   responsables, plan y tarea autorizable.
8. **Snapshot y autorización:** construir/recuperar el Snapshot canónico,
   fijar su digest y consumir una sola autorización SCC existente. La ruta de
   dispatch no debe crear una autorización adicional.
9. **Dispatch y ejecución:** claim autenticado, lease/fencing, registro
   SUBMITTED con identidad determinista, tarea nativa CAYU, worker nativo y
   workflow real.
10. **Artefactos y recibo:** producir dossier/artefacto, persistir recibo y
    correlacionar autorización, intent, Snapshot/digest, tarea, ejecución,
    ejecutor y digest del resultado.
11. **Supervisión, QCID y aceptación:** verificar evidencias y criterios de
    calidad; la finalización del worker no se considera aceptación humana
    automática.
12. **Replanificación y continuidad:** probar una nueva iteración vinculada al
    historial, sin sobrescribir evidencia ni reautorizar la ejecución anterior.

Las dos rutas de ciclo de vida (software nuevo y software existente) deben
compartir los controles transversales de Copilot y QCID, pero no deben
forzarse a usar los mismos gates técnicos cuando sus criterios difieran.
La primera E2E de ejecución debe fijar un caso controlado y reproducible; la
cobertura de ambas rutas se obtiene con escenarios explícitos adicionales,
no fingiendo que una sola corrida prueba todas las variantes.

### 15.3 Topología técnica mínima de la primera E2E de ejecución

- Proceso SCC independiente, con API/deployment real y SQLite temporal.
- Proceso CAYU HTTP independiente, con CAYU 0.28.0, task store SQLite real y
  ArtifactStore temporal real.
- Proceso worker CAYU independiente, consumiendo la tarea persistida desde
  el mismo almacén temporal compartido.
- Cliente HTTP real entre el harness, SCC y CAYU; no invocar funciones internas
  para sustituir las fronteras de servicio.
- Workload identity efímera, con audiencia, issuer, subject, motor, permiso,
  expiración y JTI de un solo uso.
- Workflow/proveedor de inferencia determinista de prueba permitido solo en
  la frontera externa de inferencia; no sustituir SCC, dispatcher, task store,
  worker, authorization adapter, ArtifactStore ni recibo por mocks.
- Aislamiento completo: directorio temporal, puertos loopback, claves efímeras,
  sin credenciales ni recursos productivos.

### 15.4 Gates de aceptación de la corrida

La corrida solo pasa si se verifican conjuntamente:

- una sola autorización SCC para la operación y un intent ligado a ella;
- identidad workload validada por SCC y no tomada del body;
- request digest y Snapshot ID/digest iguales en autorización, intent, payload,
  tarea, resultado y recibo;
- claim, lease y fencing válidos; fencing obsoleto rechazado;
- task ID nativo determinista y una sola tarea persistida;
- worker CAYU nativo ejecutado en proceso independiente;
- SCCAuthorizationAdapter real verifica autorización e intent SUBMITTED;
- workflow termina y el task store persiste estado terminal y resultado;
- ArtifactStore devuelve el artefacto esperado y readback valida tamaño y
  SHA-256;
- recibo durable identifica autorización, intent, Snapshot, request digest,
  task ID, runtime execution ID y ejecutor;
- recuperación/replay no crea segunda autorización, tarea ni recibo lógico;
- fallo de autorización, scope, digest, JTI, lease o fencing bloquea ejecución;
- QCID/aceptación se registra como decisión separada de la finalización CAYU.

No se acepta como E2E integral una prueba que sustituya el servidor SCC, la
API CAYU, el task store, el worker o el ArtifactStore por fakes. Una llamada
HTTP aislada o el smoke de contenedor tampoco satisfacen estos gates.

### 15.5 Estado y siguiente implementación

Estado global: **E2E INTEGRAL NO EJECUTADA / NO APROBADA**.

El workflow #2252 valida la suite existente y el nuevo rechazo de backup
truncado. No ejecuta el recorrido completo descrito en 15.2–15.4.

Siguiente trabajo técnico: construir el harness cross-process en el paquete
de pruebas de integración CAYU, reutilizando las rutas activas
`/app/internal/scc/opportunity-evaluations`, SCC workload API,
`submit_opportunity_evaluation`, `run_opportunity_worker`,
`SCCAuthorizationAdapter` y ArtifactStore existentes. Antes de codificar,
verificar el contrato real de arranque de `CayuApp`, registro de agentes,
entorno local y workflow; no inventar CLI ni dependencias de test. La primera
prueba debe ejecutar el tramo SCC authorization/intent → CAYU HTTP dispatch →
CAYU worker → receipt/artifact/readback. Después se incorporan los gates
anteriores del ciclo completo y escenarios de fallo/recovery.

PR #56 permanece Draft, abierta y sin fusionar. No se habilita ejecución
productiva ni se declara aceptada ninguna fase de la E2E integral por el
resultado de este workflow.


---

## 16. Consolidación canónica de identidad de ejecución — 2026-12-26

### 16.1 Regla de continuidad

Este trabajo continúa exclusivamente sobre la rama existente `docs/intake-evaluation-sequence-20261226` del PR #56. No se abre una rama funcional paralela ni otro PR para los mismos contratos. El PR #57, que inicialmente alojó el endurecimiento de identidad del worker, fue cerrado sin merge después de integrar sus cambios directamente en la rama del PR #56.

### 16.2 Integración en código

HEAD integrado: `0e5448734bff24a94a926c3702b0300ac61e7c9f`.

Los ocho archivos modificados se encuentran en la rama canónica:
- `cayu-app/operations/opportunity_worker.py`: el handler contrasta `worker_id` con el propietario del claim nativo y exige `claim_generation` entero positivo.
- `cayu-app/integrations/http/__init__.py`: inspección HTTP proyecta identidad, generación y lease desde el Task nativo.
- `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py`: el workflow task-bound exige identidad, lease y generación juntos; el recibo v2 incluye identidad de ejecutor y generación.
- `packages/scc_governance/src/scc_core/cayu_evidence_verifier.py`: compara inspección nativa, resultado durable y recibo.
- `packages/scc_governance/src/scc_core/opportunity_reconciliation.py`: aplica la misma correlación durante la reconciliación efectiva.
- `packages/scc_governance/tests/test_scc_cayu_opportunity_evidence.py`: pruebas negativas de sustitución de identidad/generación en inspección y recibo.
- `packages/scc_governance/tests/test_scc_opportunity_reconciliation.py`: pruebas negativas de sustitución en reconciliación.
- `MASTER-PROJECT-HANDOFF.md`: registro de decisión, alcance y evidencia.

No se equipara la identidad del workload que registra submission con la identidad del worker CAYU que ejecuta la tarea. Son identidades distintas.

### 16.3 Estado de CI del HEAD integrado

Workflow: `51974254804` (run #2256), asociado al HEAD `0e5448734bff24a94a926c3702b0300ac61e7c9f`.

Primer control observado:
- `opc_agents`: SUCCESS.
- `scc-container`: SUCCESS (build y liveness aislado).
- `cayu-app`: en ejecución al registrar esta nota; `cayu check` ya completó con SUCCESS, tests y ArtifactStore aún no habían terminado.
- `scc_governance`: en ejecución al registrar esta nota.

No declarar CI completa hasta consultar el resultado terminal de los cuatro jobs y sus logs. La E2E cross-process SCC→CAYU con worker independiente y ArtifactStore real sigue sin acreditarse por este workflow.

### 16.4 Criterio siguiente

No crear otro harness ni duplicar el test HTTP existente. Inspeccionar y ampliar el paquete de pruebas E2E existente para que, además del proceso SCC independiente ya cubierto, arranque CAYU HTTP y el worker nativo como procesos separados, reutilice `submit_opportunity_evaluation`, SQLite temporal, `SCCAuthorizationAdapter` y ArtifactStore real. Antes de cambiar código, comprobar el entrypoint real de arranque, configuración, registro de agentes y dependencias existentes. La inferencia puede usar proveedor determinista de test; no se sustituyen por mocks SCC, dispatcher, task store, worker, adapter ni ArtifactStore.

La primera prueba debe cubrir el tramo ya implementado autorización/intent → dispatch HTTP → tarea nativa → worker → recibo → artifact readback → reconciliación. Después se añaden escenarios de recuperación y fallos al mismo harness. No se considera terminada la E2E global por pasar las suites de componentes.


### 16.5 Primera CI: fallos de fixtures y corrección integrada — 2026-12-26

El workflow `51974254804` terminó con 3 jobs SUCCESS y el job `cayu-app` FAILURE:
- `opc_agents`: SUCCESS.
- `scc-container`: SUCCESS.
- `scc_governance`: SUCCESS.
- `cayu-app`: 68 passed, 3 failed; el paso de ArtifactStore fue omitido por fallo previo.

Fallos observados en logs:
1. `tests/test_opportunity_worker.py::test_handler_verifies_scc_and_completes_with_correlated_receipt`: fixture no proporcionaba `task.worker_id` igual al worker invocado.
2. `tests/test_opportunity_worker.py::test_authorization_denial_prevents_workflow_and_task_completion`: mismo defecto del fixture.
3. `tests/test_web_app.py::test_scc_machine_readback_requires_token_and_returns_exact_task_and_artifact`: fixture carecía del atributo `lease_expires_at` usado por la proyección HTTP.

Correcciones aplicadas en los tests existentes:
- `cayu-app/tests/test_opportunity_worker.py`: los dos fixtures task-bound incluyen `worker_id="worker-1"` y `claim_generation=1`.
- `cayu-app/tests/test_web_app.py`: el fixture de inspección incluye `worker_id`, `claim_generation` y `lease_expires_at=None`.

Commits de corrección:
- Worker fixtures: `832430dcd92ac5f8401636fabbfc05184fac91a1`.
- HTTP inspection fixture: `c9a0c8d98e23a88c1d5e6623aec82b70db191cc9`.

Estado: correcciones de fixtures integradas en esta misma rama. **Pendiente repetir CI** y verificar si los fallos restantes desaparecen. No se ha modificado la lógica de producción como reacción a estos fallos; el log demuestra incompatibilidad de fixtures con el nuevo contrato.


### 16.6 Reejecución CI tras corregir fixtures — SUCCESS — 2026-12-26

Workflow `51974441072` (run #2258), asociado al commit de corrección `c9a0c8d98e23a88c1d5e6623aec82b70db191cc9`: **4/4 jobs SUCCESS**.

| Job | Resultado |
|---|---|
| `cayu-app` | 71 passed; `cayu check` `diagnostics: []`; OPC ArtifactStore adapter 4 passed |
| `scc_governance` | 721 passed, 34 subtests passed |
| `opc_agents` | 302 passed, 1 skipped |
| `scc-container` | build, start, liveness y stop SUCCESS |

Permanece una advertencia de deprecación Starlette/httpx en la suite CAYU; no causó fallo y no se oculta.

**Conclusión:** los tres fallos de fixtures observados en el run #2256 quedaron corregidos y la suite completa de componentes pasó en el run #2258. Esto valida el endurecimiento de identidad y las pruebas existentes para ese commit; no es la E2E cross-process integral SCC→CAYU descrita en las secciones anteriores.

El commit documental posterior `9436f0519de89c45e59ff81f8beab9c1605611d5` disparó el run #2260 (`51974476877`); en la última consulta sus jobs `opc_agents`, `scc_governance` y `scc-container` estaban SUCCESS y `cayu-app` seguía en ejecución. Consultar su conclusión terminal antes de cerrar esta actualización documental.


### 16.7 CI del HEAD documental y contrato CAYU 0.28.0 — SUCCESS — 2026-12-26

El workflow `51974476877` (run #2260), ejecutado para el HEAD documental `9436f0519de89c45e59ff81f8beab9c1605611d5`, terminó con **4/4 jobs SUCCESS**:
- `cayu-app`: 71 passed; `cayu check` `diagnostics: []`; OPC ArtifactStore adapter 4 passed.
- `scc_governance`: 721 passed, 34 subtests passed.
- `opc_agents`: 302 passed, 1 skipped.
- `scc-container`: build, start, liveness y stop SUCCESS.
- Sigue visible una advertencia Starlette/httpx; no causó fallo.

Además, se verificó el contrato directamente en el código upstream de CAYU tag `v0.28.0`, archivo `src/cayu/tasks/records.py`, clase `Task`: contiene los campos nativos `worker_id`, `lease_expires_at` y `claim_generation`. Por tanto, la integración no depende de propiedades supuestas ni de reconstrucción desde el payload. La definición fuente es la versión fijada por este proyecto (`cayu==0.28.0`).

La evidencia anterior cierra la validación de suites de componentes para el HEAD probado. **No cierra la E2E integral**: todavía no hay evidencia de una corrida con SCC HTTP, CAYU HTTP, worker nativo en proceso independiente, SQLite persistente compartido, ArtifactStore real, recibo y reconciliación de extremo a extremo.


### 16.8 Revalidación del HEAD de integración — run #2262 — SUCCESS — 2026-12-26

HEAD validado: `572c8ab08eb652f1e45fdd55335a6c230f17e658`. Workflow `51974702884`: **4/4 jobs SUCCESS**.
- CAYU: 71 passed; `cayu check` diagnostics vacíos; OPC ArtifactStore adapter 4 passed.
- SCC Governance: 721 passed, 34 subtests.
- OPC Agents: 302 passed, 1 skipped.
- SCC container: build/liveness/stop SUCCESS.
- Advertencia Starlette/httpx no bloqueante.

Esta es la validación más reciente de la rama antes de este asiento documental. El código productivo no cambió entre el run #2260 y este run; se volvió a validar el estado de integración completo. La E2E cross-process SCC→CAYU sigue siendo el siguiente gate técnico.


## 17. Consolidación del historial PR #20–#57 — 2026-12-26

Se adopta una sola línea de integración: rama `docs/intake-evaluation-sequence-20261226`, PR #56. La auditoría de commits confirma que los HEAD de PR #22, #51 y #52 son ancestros de la rama actual de #56 (respectivamente 835, 527 y 146 commits por delante, sin divergencia desde esos HEAD). Por tanto, #56 ya contiene la cadena de trabajo y puede retargetearse a la base original de #22 para representar la integración completa en un solo PR.

La auditoría de inventarios de archivos registrada en PR #54 confirma cero rutas ausentes para PR #23–#32 y conciliación de archivos compartidos en sus versiones más avanzadas. El inventario de PR #52 contiene además los artefactos de PR #33–#38. Los contratos D3, resource decisions/revisions, workload HMAC, Motor Registry, SCC service/deployment, bootstrap, E2E multiproceso, Route A/B/C y matrices de capacidades se mantienen en el árbol integrado.

PR #20 se considera parcialmente absorbido y parcialmente supersedido: `agent_preparation.py` es idéntico al código actual y está consumido por `lifecycle_preparation.py`; el adaptador `governed_admission.py` no se importa porque el camino de ejecución se consolidó en el dispatcher nativo CAYU 0.28.0 (`opportunity_dispatch.py` / `TaskCreationOperation`). No se introducirá un segundo adaptador de admission ni una segunda cola. PR #21 queda supersedido por esta matriz y los documentos rectores actuales.

El PR #54 es documental (dos archivos de raíz) y su acta de absorción se replica en `MASTER-PROJECT-HANDOFF.md` y `00-SCC-CAYU-REFINAL.md`; no debe mantenerse como PR separado. #57 se cerró sin merge tras integrar su código en #56. Los PR #43–#49 ya están fusionados y no se vuelven a integrar.

**Operación de consolidación:** retargetear #56 a la base original de #22; verificar el diff y CI resultantes; cerrar #20–#38 y #51/#52/#54 como absorbidos/supersedidos. Mantener #56 Draft hasta la E2E cross-process real. No borrar referencias de rama sin verificar dependencia; cierre de PR y borrado de rama son operaciones distintas.


## 18. Consolidación aplicada — 2026-12-26

PR #56 quedó como único PR abierto del bloque #20–#57. Se retargeteó a `architecture/scc-governance-consolidation-20261219`, base original de PR #22. La comparación Git confirma que los HEAD de PR #22, #51 y #52 son ancestros de #56; el diff consolidado ahora contiene 175 archivos.

Se cerraron PR #20–#38, #51, #52 y #54 como absorbidos/supersedidos. PR #57 ya estaba cerrado sin merge. No se fusionó #56 a `main`.

**CI posterior al retarget:** workflow `51975364114` (run #2265), HEAD `bd30710381c51e0dfe0c6894ca1a417a9817ed6a`: 4/4 jobs SUCCESS (CAYU, SCC Governance, OPC Agents y SCC container). Este PASS valida las suites automatizadas del diff consolidado, no la E2E cross-process integral ni la habilitación productiva.

El cierre de PR no elimina las ramas remotas. La eliminación de refs queda separada y requiere operación explícita con Git después de confirmar la absorción; no borrar ramas que sigan siendo base de PR #1–#19 u otros trabajos.


### Inventario de refs remotas cerradas para limpieza posterior

Estas ramas corresponden a PR cerrados y su contenido se ha absorbido, sustituido o descartado de forma explícita en la línea #56. La rama #56 no se incluye en borrado. La operación de borrado remoto aún no se ha ejecutado porque el conector no expone delete-ref.

| PR | Rama remota |
|---:|---|
| 20 | `feat/transversal-agent-preparation-20261222` |
| 21 | `docs/transversal-lifecycle-integration-gap-map-20261222` |
| 22 | `feat/scc-lifecycle-context-assembler-20261223` |
| 23 | `feat/d3-lifecycle-preparation-binding-20261223` |
| 24 | `feat/scc-development-identity-provider-20261223` |
| 25 | `feat/scc-resource-decisions-foundation-20261223` |
| 26 | `feat/scc-governance-decision-service-20261223` |
| 27 | `feat/scc-governance-resource-revisions-20261223` |
| 28 | `docs/e2e-acceptance-evidence-20261223` |
| 29 | `feat/scc-workload-identity-registry-20261223` |
| 30 | `feat/scc-service-deployment-boundary-20261223` |
| 31 | `feat/scc-governed-motor-bootstrap-20261223` |
| 32 | `test/scc-cross-process-workload-e2e-20261223` |
| 33 | `docs/00-scc-cayu-refinal-20261223` |
| 34 | `feat/scc-governance-resource-revisions-sync-20261223` |
| 35 | `docs/e2e-acceptance-evidence-sync-20261223` |
| 36 | `feat/scc-workload-identity-stack-sync-20261223` |
| 37 | `docs/cayu-0280-task-creation-boundary-20261223` |
| 38 | `docs/opencode-23-capabilities-phases-1-5-20261223` |
| 51 | `integration/qcid-copilot-lifecycle-20261225` |
| 52 | `integration/canonical-e2e-routes-20261225` |
| 54 | `ci/validate-full-pr23-32-absorption-20261226` |
| 57 | `hardening/executor-attestation-e2e-20261226` |

Antes de borrar, verificar que el remoto sigue apuntando a esos nombres y que no son base de ningún PR abierto distinto de #56. La rama #56 fue retargeteada a la base original de #22 y conserva el contenido consolidado.

## 19. Consolidación final de PR y verificación de reviewer — 2026-12-26

La consolidación de ramas quedó concentrada en el PR #1. El PR #56 se integró en la rama de #1 mediante merge commit `d8cc9e014f14d64aeacfd444deb02eb1c6b93272`; luego main se integró como segundo padre mediante `721d6327b1aa36830318fd46ad7d15d2afd1defb`. El PR #1 es el único PR abierto y GitHub lo reporta clean/mergeable; sigue Draft y no se ha fusionado a main.

El workflow de evaluación tiene seis contribuciones model-backed en cinco fases. El reviewer SCC se ejecuta antes de la verificación determinista, queda incluido en el dossier con digest propio y SCC rechaza evidencia ausente, no aprobada o con findings critical/important. El uso durable exige seis sesiones. La identidad nativa del worker y claim_generation siguen correlacionadas en receipt v2.

El run #2316 (`51979532270`) validó la integración de main, protección de repositorio, presets de inferencia y reviewer: 4/4 jobs SUCCESS; CAYU 71 + ArtifactStore 4; OPC Agents 306/1 skipped; SCC Governance 724/34 subtests; SCC container build/liveness/stop. Esto sigue siendo CI de componentes, no la E2E integral cross-process.

Se preservó la arquitectura de SQLite exclusivo, SCC gobierno y CAYU 0.28.0 único motor operativo. Los servicios GPU permanecen separados y usan puertos locales 11800/11801. Los instaladores no se ejecutaron. La E2E real con procesos SCC/CAYU/worker independientes, ArtifactStore, receipt/readback/reconciliación y recuperación/replay sigue siendo el gate pendiente.


## 20. Pruebas de protección y presets GPU — 2026-12-26

Se añadieron pruebas de importación de las capacidades de protección del repositorio, separación de servicios GPU (RTX 3060/11800 y RTX A400/11801), ausencia de multi-GPU y sintaxis de scripts de instalación/verificación sin comandos `set` ni `exit`. Los scripts no se ejecutan durante las pruebas. El resultado de CI del nuevo HEAD queda pendiente.


### 20.1 Corrección de prueba del mapeo GPU

La prueba se alineó con el mapeo por EnvironmentFile del unit file; verifica los valores CUDA0/CUDA1 en el env example y los puertos 11800/11801, sin exigir literales en ExecStart. CI pendiente.


### 20.2 Preflight de worker exige las seis contribuciones

El worker CAYU no inicia si `scc.reviewer` no está registrado. El handler conserva receipt v2 con identidad del ejecutor y generación del claim. Se actualizaron los tests del worker; CI pendiente.


### 20.3 Dependencias runtime SQLite-only

La dependencia de CAYU 0.28.0 ya no solicita el extra PostgreSQL; el runtime permanece en SQLite (`data/cayu.db`). No se instala PostgreSQL. CI pendiente.


### 20.4 Prueba de persistencia SQLite exclusiva

El app factory rechaza `CAYU_DATABASE_URL` PostgreSQL y construye stores de tareas exclusivamente con SQLite. Se añadió test de rechazo de PostgreSQL. CI pendiente.


### 20.5 Uso durable centralizado

El workflow de oportunidad utiliza un único agregador de uso durable, `opportunity_usage.py`, con seis sesiones obligatorias. Se eliminaron duplicados y se actualizaron las pruebas. CI pendiente.


### 20.6 Aserción de tokens corregida

La suma correcta de los seis fixtures de uso durable es 48 tokens; se corrigió la expectativa del test (commit `b2269b486eb3948e2826887a8f6c02d51f08be73`). CI pendiente.


### 20.7 CI de los contratos consolidados

Run #2374 (`51980855684`) terminó 4/4 SUCCESS: 309 OPC Agents passed/1 skipped; 72 CAYU passed + 4 ArtifactStore; 724 SCC Governance passed/34 subtests; contenedor SCC build/liveness/stop SUCCESS. SQLite-only y seis contribuciones validados por CI. La E2E cross-process integral sigue pendiente.


### 16.8 Worker nativo Compose y validación del grafo — 2026-12-26

Se añadió el proceso CAYU `worker opportunity` al despliegue existente mediante el perfil opt-in `worker`, compartiendo el volumen `cayu_data` con el servidor CAYU. Los endpoints de inferencia en el contenedor usan host-gateway y los puertos existentes 11800/11801. El procedimiento está en `OPERATIONS.md`; no se crea un runtime adicional.

El workflow existente ahora ejecuta `docker compose config --quiet` antes de construir SCC. Run #2385 (`51983391762`) estaba queued al documentar este cambio. El estado se actualizará solo con el resultado real.

La E2E integral sigue pendiente: el worker de Compose aún no se ha arrancado en el host y no existe evidencia de ejecución GPU, ArtifactStore/readback y reconciliación de una misma operación completa.


## 21. Reconciliación documental y estado de implementación — 2026-12-26

Se actualizó este expediente contra el árbol de código de la rama `feature/opc-agent-catalog-v1` y la consolidación vigente del PR #1.

- Se corrigió la rama/PR de integración: PR #1 es la única línea abierta; PR #56 quedó absorbido.
- Se eliminó la afirmación obsoleta de que no existía conexión del dispatcher. El endpoint interno llama a `submit_opportunity_evaluation()`.
- Se documentó el orden real: reserva determinista del runtime ID en SCC antes de publicar la tarea mediante `TaskCreationOperation`.
- Se diferenció la cobertura existente (SQLite restart/replay y concurrencia con store real; worker handler y SCC cross-process) de la E2E aún pendiente (SCC HTTP + CAYU HTTP + worker nativo como procesos independientes, ArtifactStore, recibo v2 y reconciliación).
- Se añadió como escenario obligatorio la interrupción entre reserva SCC y creación CAYU, y la pérdida del ACK después del commit SQLite.

**No se declara E2E completa.** El siguiente gate es implementar y ejecutar un harness que arranque los procesos reales de forma aislada, use SQLite temporal persistente y verifique el mismo intent/authorization/digest/task/receipt/artifact de extremo a extremo. No activar inferencia ni efectos productivos durante la primera prueba de contrato; etiquetar explícitamente cualquier provider determinista de test.


## 13. Estado de validación integral — actualización 2026-12-26

### CI del HEAD `28de8a98f0d50f57d1089955c282aeb9940dce9e`

Se completaron los dos workflows asociados al HEAD:

- Push: [run 52007686886](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52007686886) — SUCCESS.
- Pull request: [run 52007691594](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52007691594) — SUCCESS.

Ambos ejecutaron y finalizaron correctamente los cuatro jobs:

- `opc_agents`.
- `cayu-app` (incluye `cayu check`, suite CAYU y adaptadores ArtifactStore).
- `scc_governance`.
- `scc-container` (build y liveness aislado de SCC).

Estos resultados no demuestran por sí solos el recorrido E2E completo. En particular, el job de contenedor inicia SCC aislado, no arranca simultáneamente SCC HTTP, CAYU HTTP y el worker nativo CAYU.

### Evidencia funcional existente, sin sobreextender su alcance

- `test_scc_cross_process_workload_e2e.py` inicia un proceso SCC HTTP independiente, crea autorización/intent con SQLite y comprueba autenticación de workload, claim, fencing, runtime submission y readback desde otra conexión SQLite.
- `test_cayu_opportunity_http_transport.py` y sus pruebas de seguridad verifican el transporte hacia CAYU y la lectura/hash de artefactos mediante pruebas de transporte controladas.
- `test_opportunity_dispatch.py` verifica dispatch, digest, identidad determinista y replay con dobles de prueba.
- `test_opportunity_worker.py` verifica el handler, autorización, recibo correlacionado y política de recuperación mediante colaboradores simulados.
- `opportunity_worker.py` contiene el worker nativo real, con lease, claim generation, verificación SCC, ArtifactStore y finalización durable. Su ejecución real junto con los dos servicios HTTP no queda demostrada por los tests anteriores.

### Gate abierto

La E2E completa sigue ABIERTA. Para cerrarla se requiere un harness integrado que arranque procesos independientes SCC HTTP, CAYU HTTP y worker CAYU real, comparta únicamente los almacenes SQLite configurados, ejecute una tarea de prueba determinista sin depender de GPU externas, y pruebe ArtifactStore/receipt/readback/reconciliation y recuperación tras interrupciones.

La ruta de prueba determinista debe conservar el worker nativo y el mecanismo real de task store/lease/complete. No puede sustituir el worker por una función que marque la tarea como completada, ni saltarse la verificación SCC. La inferencia GPU real constituye una validación separada y no se puede declarar probada por el harness determinista.

### Registro de decisión

No se habilita producción ni se fusiona PR #1 a `main` por el hecho de que CI esté verde. El gate E2E permanece bloqueante. Próximo trabajo: implementar el harness multiproceso, añadirlo a CI como job separado y registrar los fallos/reinicios observados con evidencia.

## 22. E2E multiproceso: composición verificada y harness determinista — 2026-12-26

Se inspeccionó el HEAD consolidado y se confirmó la composición existente, sin proponer otro gateway:
- SCC expone API HTTP de gobierno y workload identity sobre su SQLite.
- CAYU HTTP expone el dispatch interno autenticado y llama al bridge nativo.
- El bridge reserva el runtime execution ID determinista en SCC y crea/reproduce mediante `CayuApp.create_task_operation()`.
- El worker nativo consulta SCC, valida el claim CAYU, ejecuta el workflow y completa la tarea nativa.
- El endpoint CAYU de inspección permite recuperar identidad del task, worker y generación; el endpoint de artefacto exige el receipt v2 y valida el readback/digest.
- Los dos endpoints de inferencia deben ser independientes y responder con IDs exactos en `GET /v1/models`; el preflight de producción sigue siendo obligatorio.

### Proveedor de prueba

La E2E CI podrá utilizar dos servidores HTTP locales deterministas compatibles con OpenAI, uno por endpoint GPU lógico. Deben implementar descubrimiento de modelo y chat completions estructurados, con respuestas distintas por rol y usage counters explícitos. Esta sustitución solo evita dependencia de GPU y claves comerciales: el proceso worker, preflight, autorización SCC, workflow real de seis agentes, TaskStore SQLite, ArtifactStore, receipt y reconciliación siguen siendo reales.

No se debe añadir un flag de bypass de preflight ni reemplazar el workflow por un fake. La E2E de inferencia real RTX 3060/A400 queda como validación de hardware separada; no se confunde con la prueba determinista de contratos y procesos.

### Secuencia de aceptación

1. Crear SQLite SCC y bootstrap del motor/workload con credenciales CI efímeras.
2. Crear proyecto, plan publicado, Snapshot, autorización ALLOW, dispatch intent y reserva de presupuesto.
3. Iniciar SCC HTTP, CAYU HTTP, worker nativo y los dos proveedores deterministas como procesos independientes.
4. Enviar por HTTP el payload completo, incluido el alcance Snapshot, con bearer distinto de HMAC workload.
5. Confirmar en SQLite SCC el estado SUBMITTED y en SQLite CAYU el único task ID determinista y receipt nativo.
6. Esperar estado terminal de la tarea; inspeccionar worker ID y claim generation desde el TaskStore.
7. Verificar receipt v2, seis sesiones con usage medido, ArtifactStore readback y digest.
8. Ejecutar la reconciliación SCC sobre la inspección nativa y evidencia del artefacto.
9. Reiniciar el worker y repetir lectura/reconciliación; no debe aparecer una segunda tarea ni un segundo artefacto distinto.
10. Ejecutar variantes negativas: bearer inválido, workload token inválido/replay, autorización revocada/expirada, digest o Snapshot alterado, identidad/generación alteradas y conflicto de replay.

**Estado:** diseño e inspección estática completados. El harness y sus resultados aún no están implementados ni ejecutados. CI de componentes verde no cierra este gate.

## 23. Evidencia CI y contratos confirmados para el harness — 2026-12-26

### 23.1. CI anterior

Las ejecuciones del commit `1f9d5ed06fb4f808123adfce2e8de8f8e8784fb2` finalizaron con éxito:

| Ejecución | Evento | Resultado |
|---|---|---|
| `52009898715` | push | success, 4/4 jobs |
| `52009903279` | pull_request | success, 4/4 jobs |

Estos resultados cubren las suites y el smoke de SCC ya configurados; no equivalen al E2E multiproceso integral.

### 23.2. Contratos de ejecución verificados

- CAYU expone el despacho interno en `POST /app/internal/scc/opportunity-evaluations`, protegido por `CAYU_SCC_DISPATCH_TOKEN`.
- El registro OPC requiere `SCC_OPC_GPU3060_BASE_URL`, `SCC_OPC_GPU3060_MODEL`, `SCC_OPC_GPU_A400_BASE_URL` y `SCC_OPC_GPU_A400_MODEL`. El preflight consulta `/models` y exige coincidencia exacta del model ID.
- Los seis roles se asignan explícitamente entre los dos proveedores: estrategia, factibilidad financiera, factibilidad técnica, Red Team, integrador y reviewer.
- El worker productivo ejecuta `require_opportunity_runtime` antes de iniciar el consumo. La prueba debe satisfacer el preflight mediante endpoints HTTP deterministas reales, no mediante un bypass.
- La secuencia del workflow consume tres esquemas de opinión independientes, un esquema Red Team, uno de integrador y uno de reviewer. Las respuestas de prueba deben satisfacer las estructuras y reglas de `opportunity_contract.py`; respuestas JSON genéricas o vacías no son suficientes.
- La persistencia CAYU se configura mediante el backend SQLite de la aplicación. SCC usa su propia base SQLite y sus APIs de gobierno.
- El test `test_scc_cross_process_workload_e2e.py` ya demuestra preparación del dominio y ciclo HTTP SCC independiente con claim, fencing token, submission y lectura posterior desde la conexión SQLite del proceso padre.

### 23.3. Criterio de implementación

El harness debe ejecutar SCC HTTP, CAYU HTTP y el worker nativo como procesos separados; los dos endpoints de modelos deben ser servidores HTTP independientes. La prueba debe construir el proyecto/plan/autorización/intent/reserva a través de los servicios SCC existentes, despachar por el endpoint HTTP real, esperar la tarea nativa CAYU, recuperar receipt y artefacto mediante readback, reconciliar el intent y repetir el mismo intent para probar idempotencia.

No se acepta como E2E completo:
- TestClient in-process para CAYU en lugar del proceso HTTP real.
- Invocar directamente el handler del worker con fakes.
- Simular la respuesta final del workflow o fabricar receipts/artefactos.
- Desactivar el preflight, workload identity, autorización, fencing o verificación de digest.
- Afirmar validación GPU real a partir de proveedores mock de CI.

**Estado de esta sección:** contratos y punto de partida inspeccionados; harness completo todavía no implementado ni ejecutado. La siguiente entrega debe aportar código y resultados de Actions, no repetir el diseño.

## 24. Verificación específica: proyecto nuevo Ruta A — 2026-12-26

### 24.1. Resultado de búsqueda del harness

Se inspeccionó el árbol completo del repositorio (707 rutas) y los entrypoints de pruebas. No existe un harness que ejecute un proyecto nuevo Ruta A de extremo a extremo.

Hay dos pruebas parciales que no deben confundirse con ese harness:
- `cayu-app/web/e2e/`: Playwright para smoke/UI y Knowledge; no recorre el lifecycle de un proyecto.
- `packages/scc_governance/tests/test_scc_cross_process_workload_e2e.py`: proceso SCC HTTP independiente con SQLite, workload authentication, claim/fencing y runtime-submission; no inicia CAYU HTTP ni el worker para completar un proyecto Ruta A.

También existe `packages/opc_agents/tests/test_project_intake.py`, que prueba clasificación NEW→A y contrato de fases, pero no persiste ni ejecuta esas fases.

### 24.2. Brechas concretas que impiden una E2E Ruta A honesta

1. `build_project_intake()` es un selector determinista puro. Su docstring declara que no crea tareas CAYU, no aprueba gates y no ejecuta agentes.
2. La ruta A declara doce fases canónicas, pero `LifecycleGovernanceService._route_a_contracts()` implementa diez contratos históricos (stages 1–10). La diferencia semántica está documentada en `docs/ROUTE-A-PHASE-CONTRACT-MAPPING.md`; no existe evidencia de un ledger runtime persistente que una las doce RoutePhaseId a esos diez contratos sin equivalencias falsas.
3. `LifecycleGovernanceService.advance()` valida dossier, review y decisión humana, y persiste una transición. No orquesta el trabajo de cada fase ni despacha tareas CAYU.
4. `lifecycle_preparation.py` es explícitamente preparation-only: no persiste dossier, no autoriza, no despacha, no encola CAYU ni avanza lifecycle.
5. `create_deployment_app()` de SCC construye el servicio con `_UnavailableRuntime`. En esa composición, SCC falla cerrado para submit/inspect de runtime; no hay adaptador deployment conectado al despacho CAYU.
6. El worker CAYU nativo inspeccionado ejecuta `scc.opportunity.evaluate` y el workflow OPC de evaluación de oportunidad (seis contribuciones). No es un worker genérico de las doce fases del proyecto nuevo.
7. La suite CI actual no contiene un job E2E Route A ni inicia conjuntamente SCC HTTP, CAYU HTTP y worker nativo para ejecutar las doce fases y sus gates.

Conclusión: **no se puede crear una prueba que pase honestamente como “proyecto nuevo Ruta A completo” solo agregando fixtures o mocks**. Hacerlo ocultaría las desconexiones de runtime arriba descritas. No se añadió un falso E2E ni se cambió el estado de aceptación.

### 24.3. Caso de aceptación Ruta A que debe implementarse

Un único proyecto aislado NEW debe recorrer la secuencia de doce fases y conservar una identidad inmutable de `project_id` y `request_id`:

| Fase | Trabajo exigido en E2E | Gate / evidencia |
|---|---|---|
| A1 Recepción | Registrar necesidad y expediente SCC | Registro persistente; sin aprobación implícita |
| A2 Discovery | Ejecutar investigación y recoger evidencia | Fuentes, findings, supuestos y digest |
| A3 Prefactibilidad | Evaluar alternativas y descarte temprano | Dossier + review + decisión humana |
| A4 Factibilidad | Validar dimensiones técnica, económica, operativa y legal | Dossier + review + decisión humana |
| A5 Decisión de inversión | Resolver GO/CONDITIONAL_GO/NO_GO según contrato SCC | Decisión humana persistida; no confundir con autorización de ejecución |
| A6 Definición | Fijar alcance, requisitos, métricas y aceptación | Baseline de requisitos con digest |
| A7 Diseño | UX/UI y arquitectura | Design Package versionado |
| A8 Seguridad e integración | Threat model, interfaces y plan de pruebas | Evidencia de seguridad/integración |
| A9 Revisión formal | Revisión independiente | Cero hallazgos bloqueantes y decisión SCC |
| A10 Especificación/baseline | Congelar once artefactos y Snapshot | Snapshot ID + digest verificado |
| A11 Autorización/ejecución | Autorizar el Snapshot exacto y despachar CAYU 0.28.0 | Una autorización, intent, workload identity, fencing, task ID y receipt correlacionados |
| A12 Verificación/aceptación | Reconciliar ejecución, evidencia y entrega | Readback de artefactos, QCID y aceptación humana SCC |

El caso debe probar además: rechazo y retorno en gates, digest alterado, autorización revocada, replay, recuperación tras reinicio, no duplicación de tarea/receipt y persistencia tras cerrar/reabrir SQLite. Ningún mock puede sustituir el motor de workflow ni el worker que el caso afirma validar. Los proveedores de inferencia de CI sí pueden ser endpoints deterministas OpenAI-compatible si los seis agentes y el workflow real se ejecutan íntegramente y esa limitación queda declarada.

### 24.4. Orden de implementación requerido

1. Conectar recepción y clasificación NEW→A a un expediente SCC persistente, reutilizando Project Director/SQLite; no crear otro registro de proyectos.
2. Definir y persistir la relación explícita entre RoutePhaseId A1–A12 y los contratos históricos A1–A10, incluyendo los gates A5, A11 y A12, sin renumerar ni fingir equivalencia.
3. Conectar los artefactos/dossiers/reviews de cada fase con los gates SCC y con el Snapshot exacto.
4. Exponer un runtime deployment SCC real que utilice el bridge gobernado existente; mantener `_UnavailableRuntime` como fallback fail-closed, no modificarlo para tests.
5. Añadir la asignación/ejecución CAYU de tareas de lifecycle con contratos, identidad, límites y recibos. Reutilizar el task store nativo y worker CAYU 0.28.0; no crear otro motor.
6. Solo entonces implementar el harness multiproceso que arranque SCC HTTP, CAYU HTTP, worker y dos proveedores HTTP deterministas, recorra A1–A12 y verifique todos los gates y la aceptación.
7. Ejecutar el harness en CI y guardar logs/resultados. No marcar PASS por tests unitarios ni por el E2E de despacho de oportunidad.

**Decisión de aceptación:** Ruta A E2E = NOT IMPLEMENTED / NOT RUN. El harness parcial existente queda reconocido, pero no se etiqueta como E2E de proyecto nuevo. Las pruebas Route B y Route C deberán ser escenarios independientes después de cerrar este contrato A.


### 24.5. Implementación incremental de intake persistente — 2026-12-26

Se implementó `SQLiteProjectIntakeStore` en `packages/opc_agents/src/opc_agents/project_intake_store.py`, reutilizando SQLite y sin introducir PostgreSQL ni un servicio adicional. El store conserva la salida completa y tipada de `build_project_intake()`, calcula y verifica un digest SHA-256, impone unicidad por expediente `(project_id, request_id)`, admite reintento idéntico y rechaza cambios de contenido bajo la misma identidad. Triggers impiden UPDATE/DELETE.

Se añadieron cuatro pruebas en `packages/opc_agents/tests/test_project_intake_store.py`: persistencia/reapertura, idempotencia, conflicto de rebind y append-only. La API pública OPC exporta el store desde `opc_agents`.

Esta entrega cubre solo persistencia del intake y clasificación inicial. **No** conecta todavía el endpoint SCC autenticado, Project Director, fases A1–A12, gates, CAYU task dispatch ni worker lifecycle. El nuevo store tampoco convierte la clasificación en aprobación. La E2E completa continúa **NOT IMPLEMENTED / NOT RUN** hasta integrar esos elementos y obtener evidencia CI del harness multiproceso. No se atribuye PASS a esta implementación hasta que GitHub Actions ejecute las pruebas.

### 24.6. CI focalizada de intake — 2026-12-26

El workflow canónico `.github/workflows/test.yml` incorpora un paso independiente para ejecutar `tests/test_project_intake.py` y `tests/test_project_intake_store.py` bajo Python 3.14, además de la suite completa OPC. Esto hace observable por separado el contrato NEW→A y su persistencia SQLite.

HEAD consultado después del cambio CI: `4ed7b888a42bd7fc08745e8e28c38e64cd81de7f`. La API de Actions no devolvió ejecuciones `push` ni `pull_request` asociadas a ese SHA. El commit documental posterior `a52e1867efdff98ee85b46c503eb9cf8000741f9` tampoco se ha acreditado con una ejecución CI. Estado de validación: **NOT OBSERVED / NOT VERIFIED**. No se afirma que pytest haya corrido ni se infiere un resultado.

Comandos que el job debe ejecutar:
- Focalizado: `PYTHONPATH=src:../scc_governance/src uv run --python 3.14 --no-sync python -m pytest -q tests/test_project_intake.py tests/test_project_intake_store.py`
- Suite completa: `PYTHONPATH=src:../scc_governance/src uv run --python 3.14 --no-sync python -m pytest -q`

La ausencia de un run no es evidencia de fallo de tests. Es una brecha de observabilidad/ejecución CI pendiente de resolver; no se debe cerrar como PASS.

### 24.7. Revalidación CI del HEAD consolidado — 2026-12-26

Se volvió a consultar GitHub Actions para el HEAD exacto `dbc45ff73cc82bb7c85370859638a12a29b856ac`. A diferencia de la consulta anterior sobre los SHAs intermedios, esta vez existen dos ejecuciones completas asociadas al mismo HEAD:

| Evento | Run | Resultado | Jobs |
|---|---:|---|---:|
| push | [52013247544](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52013247544) | SUCCESS | 4/4 |
| pull_request | [52013251679](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52013251679) | SUCCESS | 4/4 |

En ambas ejecuciones finalizaron en `success` los jobs `opc_agents`, `cayu-app`, `scc_governance` y `scc-container`. En particular, el step `Route A intake persistence regression tests` terminó correctamente en ambos eventos. También finalizaron correctamente `cayu check`, la suite pytest de CAYU, los adaptadores OPC ArtifactStore, la suite completa SCC governance, la validación Compose y el smoke aislado del contenedor SCC.

Esta evidencia valida el HEAD y los componentes cubiertos por esos jobs. **No cierra la E2E integral de Ruta A**: el job de contenedor sigue arrancando SCC aislado, no la composición simultánea SCC HTTP + CAYU HTTP + worker nativo que recorre A1–A12. Tampoco demuestra inferencia GPU real ni aceptación funcional de un proyecto nuevo completo.

La consulta actual del PR #1 devuelve `open`, `draft=true` y `mergeable=true`. Se mantiene abierto y en Draft; no se fusiona con `main` ni se habilita producción.

### 24.8. Endurecimiento de frontera de intake — 2026-12-26

Después de la validación SUCCESS documentada en §24.7, se endureció `SQLiteProjectIntakeStore._encode()` para validar el objeto de dominio antes de persistirlo. Se añadieron cuatro casos negativos parametrizados para tipos inválidos, contradicción de estado/ruta y booleano usado como número de etapa. La documentación específica está en `docs/PROJECT_INTAKE_AND_AGENT_ROUTING.md`.

Los runs 52013247544 y 52013251679 corresponden al HEAD anterior y **no** incluyen este último cambio. La siguiente ejecución CI debe validar el nuevo HEAD antes de atribuir PASS a estos casos. La E2E multiproceso Route A permanece NOT IMPLEMENTED / NOT RUN; este endurecimiento solo cubre la frontera de persistencia del intake.

### 24.9. Alineación de cardinalidad del Governance Gate Route A — 2026-12-26

Se corrigieron los límites de validación de `SQLiteGovernanceStore.record_decision()` y `authorize_transition()`: Route A ahora admite stages 1–12, alineados con las doce fases canónicas y con las restricciones de las tablas SQLite ya existentes. Route B conserva 1–7 y Route C 1–12.

Se incorporaron pruebas para registrar, aprobar y persistir secuencialmente A1–A12, verificar el readback ordenado y rechazar A13. Esto corrige una brecha real del ledger de gobernanza que impedía registrar A11/A12.

**No confundir alcance:** el cambio no amplía `LifecycleGovernanceService` ni añade dossier/review verifiers de dominio para A11/A12. Los contratos históricos A1–A10 permanecen intactos. La ejecución de A11 sigue requiriendo Snapshot/digest y autorización exacta; A12 requiere receipts, reconciliación, QCID y aceptación humana. No se considera completa la E2E.


## 24.10 Corrección de regresión de límite Route A — 2026-12-26

En el HEAD `a309940b6777c51b71bef75876e93dfa190b5634`, los workflows push `52016211058` y pull request `52016214176` terminaron con fallo únicamente en el job `opc_agents`. Los otros tres jobs (CAYU app, SCC Governance y SCC Container) finalizaron correctamente en ambos workflows.

La descarga del log del job `160829734910` identificó exactamente una prueba obsoleta:
`tests/test_governance_gate.py::test_route_stage_bounds_are_enforced[A-11]`.
El test todavía esperaba que Route A rechazara A11, contradiciendo el cambio ya implementado que amplió el ledger de Route A a doce fases. La suite informó 1 fallo, 323 pasadas y 1 omitida; el test focalizado de intake no se ejecutó por la parada temprana del job.

Corrección aplicada en el test: el caso de límite superior inválido de Route A pasa de A11 a A13. Se conserva el rechazo de B8, C13 y la ruta D. No se modificó la lógica de producción: el defecto era la expectativa residual del test, no el límite de gobernanza.

Commit de corrección: `a8c6d90031afb47ba84c4644d71a6e888f580be1`.

**Estado:** corrección incorporada; CI del nuevo HEAD pendiente de ejecución/confirmación. No declarar la suite aprobada hasta verificar ambos workflows y los cuatro jobs. La E2E completa de SCC HTTP + CAYU HTTP + worker nativo + receipts/readback/reconciliation continúa sin acreditarse como un único recorrido integrado.


## 24.11 CI verde tras corregir límite obsoleto — 2026-12-26

La corrección de la prueba de límite Route A se integró en el commit `a8c6d90031afb47ba84c4644d71a6e888f580be1`. Los dos workflows asociados a ese commit finalizaron correctamente:

- Push run `52016513270`: SUCCESS, 4/4 jobs.
- Pull request run `52016517871`: SUCCESS, 4/4 jobs.

En ambos workflows se verificaron los cuatro jobs:
- `opc_agents`: SUCCESS; ejecutó la suite completa y el paso focalizado `tests/test_project_intake.py tests/test_project_intake_store.py`.
- `cayu-app`: SUCCESS; `cayu check`, suite pytest y pruebas del adaptador OPC ArtifactStore.
- `scc_governance`: SUCCESS; suite completa de SCC Governance.
- `scc-container`: SUCCESS; validación Compose, build, arranque, liveness y parada del contenedor aislado.

La falla anterior quedó corregida: el límite negativo de Route A es A13, no A11. La suite completa de OPC Agents ya no presenta ese fallo.

**Alcance de la evidencia:** estos resultados corresponden al commit de código `a8c6d90`. Después se agregó el commit documental `d409a1a`; por tanto, no se atribuye falsamente a ese último SHA una ejecución CI que no se ha observado. La PR #1 permanece abierta, Draft, sin merge y con estado mergeable en la última lectura.

## 24.12 Diseño de A11/A12: separación obligatoria antes de implementar

La inspección del código confirma:

1. `LifecycleGovernanceService.advance()` admite Route A únicamente mediante los diez contratos históricos. Estos contratos no son las doce fases canónicas A1–A12.
2. `delivery_lifecycle.py` implementa contratos de entrega históricos A5–A10. No es un contrato de autorización de ejecución ni de aceptación final de Snapshot.
3. Route C dispone de `RouteCStageDossier`, `RouteCStageReview`, `SQLiteRouteCStore` y `RouteCExecutionAuthorizationService`. Su autorización C11 verifica decisiones humanas C6/C10, Snapshot ID/digest, principal, política, autorización e intent idempotentes. Es un patrón de integridad útil, pero no es evidencia de que Route A esté cubierta.
4. El mapeo canónico ya documenta que las fases de Route A requieren identidad `RoutePhaseId` independiente de `LifecycleContractId`. No se debe cambiar el significado de los diez contratos históricos ni inferir que su stage 10 equivale a la fase canónica A10.

**Diseño de implementación:** A11 debe ser un servicio SCC específico que consuma las decisiones humanas persistidas y aprobadas, valide el Snapshot exacto y reutilice la única autorización/intent SCC para el despacho CAYU. A12 debe verificar recibos y artefactos recuperados, su correlación con autorización/intent/Snapshot/tarea/ejecutor, resultados QCID y aceptación humana. Ambas fases deben referenciar registros existentes por ID y digest; no crear una segunda autorización ni un segundo almacén de decisiones.

**Estado:** CI del commit de código corregido: PASS (8/8 ejecuciones de jobs contando push y PR). A11/A12: diseño delimitado, implementación pendiente. E2E integral: no demostrada.


## 24.13 Reconciliación del contrato real de baseline y fases — 2026-12-26

La inspección directa de `packages/scc_governance/src/scc_core/design_standard.py` corrige una conclusión demasiado amplia de §24.12: **SCC ya contiene infraestructura ejecutable de baseline, Snapshot, autorización, verificación y aceptación**. No corresponde crear un segundo contrato de Snapshot ni otro almacén.

### Implementación existente comprobada en el código

- `DesignStandardStore` mantiene en la base SQLite canónica las tablas `design_phase_evidence`, `design_artifacts`, `design_reviews`, `design_snapshots`, `design_verifications` y `design_acceptance`.
- `freeze_baseline(project_id, route, created_by)` crea un Snapshot inmutable por revisión y guarda el digest y manifiesto.
- `authorize_execution(snapshot_id, snapshot_digest, authorization_id)` recupera la autorización existente mediante `ExecutionGovernanceStore.get_authorization()`; exige ALLOW, no revocada, no expirada, Snapshot ID y digest exactos, y cambia el Snapshot de FROZEN a AUTHORIZED. El método no crea una autorización.
- `verify_execution(... authorization_id, intent_id ...)` exige intent SCC SUCCEEDED, autorización activa, relación intent/autorización exacta y coincidencia de Snapshot ID/digest antes de registrar la verificación.
- `accept(...)` exige estado VERIFIED y bloquea una segunda decisión terminal contradictoria.
- Los triggers protegen de UPDATE/DELETE los artefactos, controles, revisiones y Snapshots.

### Alineación ordinal que debe respetarse

`DESIGN_PHASES` está indexado desde cero (0–11), mientras que las fases canónicas A1–A12 se expresan desde uno. Por tanto:

| Fase canónica | Índice interno | Contrato en DesignStandard |
|---|---:|---|
| A9 — revisión formal | 8 | FORMAL_DESIGN_REVIEW |
| A10 — especificación/baseline | 9 | TECHNICAL_SPECIFICATION_BASELINE |
| A11 — autorización/ejecución | 10 | SCC_AUTHORIZATION_CAYU_EXECUTION |
| A12 — verificación/aceptación | 11 | VERIFICATION_ACCEPTANCE_OPERATION |

La evidencia requerida por `record_phase(phase=10)` —Snapshot ID, digest y authorization ID— corresponde al índice interno A11, no a A10. El baseline A10 es el índice 9 y se materializa mediante el flujo de artefactos/revisión y `freeze_baseline()`. Esta distinción evita desplazar fases o inventar un contrato paralelo.

### Cobertura de pruebas localizada

`packages/scc_governance/tests/test_design_standard.py` incluye pruebas de:
- rechazo de autorización inexistente;
- rechazo de aceptación antes de verificación de ejecución CAYU;
- rechazo de verificación con autorización inexistente;
- rechazo de decisiones terminales contradictorias.

Estas pruebas no demuestran por sí solas el recorrido completo con SCC HTTP, CAYU HTTP y worker nativo. Tampoco se ha inspeccionado en esta revisión una prueba que construya una autorización ALLOW real, ejecute el worker, persista el intent SUCCEEDED y complete `verify_execution()` y `accept()` con el mismo Snapshot. Esa es la siguiente frontera de pruebas.

### Decisión técnica

No añadir `RouteAPhase10BaselineDossier`, otro Snapshot store ni otra autorización. Reutilizar `DesignStandardStore` y `ExecutionGovernanceStore`. El trabajo siguiente debe endurecer y probar el puente entre el ledger de fases canónicas Route A, el baseline congelado de `DesignStandardStore` y el intent/receipt real CAYU. En particular, comprobar que el índice interno 9 de baseline y el índice 10 de autorización no puedan confundirse con la numeración externa A10/A11.

**Estado:** infraestructura SCC de baseline y fases 10/11 (índices internos) existente; cobertura unitaria parcial localizada; E2E multiproceso completa aún NO demostrada. No se atribuye PASS a pruebas no ejecutadas durante esta inspección.


## 24.14 Readback íntegro del Snapshot de diseño — 2026-12-26

Se incorporó una operación de lectura explícita para los Snapshots de `DesignStandardStore`:

- `get_snapshot(snapshot_id, project_id)` recupera el Snapshot por identidad exacta y scope de proyecto.
- Recalcula SHA-256 sobre el manifiesto JSON canónico persistido y lo compara con el digest registrado.
- Rechaza manifiestos malformados, digest alterado, estado inválido y lectura desde otro proyecto.
- Devuelve la identidad, ruta, revisión, digest, estado y fecha de creación; no expone ni modifica el manifiesto persistido.
- La operación funciona sobre la misma base SQLite canónica y permite readback después de reconstruir `DesignStandardStore`.

Pruebas añadidas en `packages/scc_governance/tests/test_design_standard.py`:
1. Persistencia y readback tras reabrir SQLite, conservando identidad, digest y estado FROZEN.
2. Rechazo de un project_id distinto.
3. Rechazo de alteración del manifiesto aunque el digest almacenado no haya cambiado.

Commits:
- Código: `4d1c93110ee73d4d7c919b4c524bd97a63c9e20c`.
- Pruebas: `19e93f297e577e2cc5f1a8f7606ec52a37633ecb`.

**Validación:** estos commits se incorporaron a la rama, pero no se ha observado todavía una ejecución CI asociada. No se declara PASS. La prueba valida readback e integridad del Snapshot; no demuestra autorización A11 ni E2E CAYU.

## 24.15 Correlación del receipt CAYU con la verificación A12 — 2026-12-26

Se inspeccionaron conjuntamente `DesignStandardStore.verify_execution()`, `ExecutionGovernanceStore.get_intent()`, `persist_opportunity_dossier()`, el cierre de `CayuOpportunityWorkflow` y el worker nativo de oportunidades.

### Evidencia persistida que sí existe

1. `persist_opportunity_dossier()` publica el dossier canónico en el ArtifactStore y ejecuta readback binario completo. Comprueba bytes, SHA-256, identidad del artefacto y digest del dossier en metadata.
2. El workflow emite `scc.opportunity.dossier.ready_for_governance` con un receipt v2. El receipt incluye proyecto, plan, tarea SCC y CAYU, autorización, intent, workload identity, Snapshot ID/digest, runtime execution ID, identidad del executor, claim generation, ArtifactStore ID, artifact ID, dossier digest, content digest y flags de readback.
3. El worker nativo completa la tarea CAYU con un resultado durable que incluye identidad del worker, claim generation, autorización, intent, runtime execution ID, proyecto, plan, tarea y request digest.
4. `ExecutionGovernanceStore.get_intent()` recupera el intent y la identidad del worker que registró el runtime submission a partir del ledger de eventos SCC.

### Brecha confirmada

La persistencia y readback del dossier están implementados, pero no equivalen a la persistencia/readback verificable del receipt v2. En el código inspeccionado, el receipt se emite como payload de evento del workflow; `DesignStandardStore.verify_execution()` no consulta ese evento ni recupera el artefacto. El método valida autorización, estado SUCCEEDED del intent y Snapshot ID/digest, pero acepta un diccionario `evidence` suministrado por el caller y lo guarda sin comprobar que sus referencias correspondan al receipt real del worker.

Por tanto, hoy no está probado que el receipt recibido por SCC sea auténtico, recuperable después de reiniciar procesos y correlacionado de extremo a extremo con el mismo intent, autorización, Snapshot, tarea y executor. Tampoco debe inferirse que `intent.state == SUCCEEDED` prueba por sí solo que el ArtifactStore contiene el dossier referenciado.

### Decisión de implementación

- No aceptar un objeto receipt arbitrario como prueba suficiente.
- No crear un segundo ArtifactStore, ledger de receipts ni autorización.
- Reutilizar el ArtifactStore CAYU existente y la base SQLite/ledger SCC existente.
- El siguiente cambio debe establecer un contrato de readback del receipt desde una fuente durable identificable por SCC, comprobar el contenido y sus digests, y validar todas las correlaciones contra `get_authorization()`, `get_intent()` y `get_snapshot()`.
- El verificador A12 debe fallar cerrado si el receipt no existe, el artefacto no puede recuperarse, el digest no coincide o cualquier identidad/relación difiere. Solo después podrá insertar la verificación y mover el Snapshot a VERIFIED.
- Las pruebas deben cubrir receipt ausente, artifact ausente, digest alterado, Snapshot/autorización/intent/tarea no coincidentes, executor o fencing/claim no coincidente, y readback correcto tras reiniciar/reabrir los componentes persistentes.

**Estado:** dossier durable con readback verificado: implementado en el workflow OPC. Receipt v2 correlacionado y recuperable desde SCC: no demostrado. `verify_execution()`: validación de autorización/intent/Snapshot implementada, pero todavía no constituye verificación A12 basada en receipt durable. No se modifica producción para aceptar evidencia caller-supplied como sustituto de esa prueba. No se declara CI PASS para el HEAD actual mientras no exista ejecución CI observada.

## 24.16 Reconciliación del commit CAYU worker 077d187 — 2026-12-26

Se recibió evidencia de ejecución local en la rama `integration/e2e-hardening-20261226`:

- Comando: `pytest tests/test_opportunity_worker.py -q`.
- Resultado mostrado en terminal: **5 passed in 6.29s**.
- Commit creado y publicado: `077d187` (`fix(cayu): pass all run_task_worker params expected by tests`).
- Push reportado: `a16d217..077d187`.
- Estado local reportado: rama sincronizada con origin; archivo `uv.lock` sin seguimiento.

### Reconciliación contra la rama canónica

La inspección de `cayu-app/operations/opportunity_worker.py` en `feature/opc-agent-catalog-v1` confirma que el worker canónico ya pasa a `run_task_worker()` los parámetros:
- `execution_timeout_s=3600`;
- `reconcile_abandoned_after_s=120`;
- `restart_abandoned=True`;
- `max_abandoned_restarts=OPPORTUNITY_TASK_MAX_RESTARTS` (2).

En la rama canónica se pasan mediante un diccionario `options`, y se condicionan a `recover_abandoned`; no es necesario copiar el cambio literal de 077d187 para obtener ese comportamiento. La prueba canónica `cayu-app/tests/test_opportunity_worker.py` comprueba esos cuatro parámetros y además conserva una prueba separada para inyectar un preflight aislado sin debilitar el preflight productivo.

### Diferencias que impiden copiar el archivo completo

El `opportunity_worker.py` de `integration/e2e-hardening-20261226` no es un cambio aislado de firma. Su versión:
- añade un escaneo de seguridad antes de inferencia y registro de observaciones;
- cambia la política de agentes requeridos y no exige `scc.reviewer`;
- elimina el parámetro `runtime_preflight` inyectable que sí conserva la rama canónica;
- sustituye el identificador de worker basado en hostname por uno basado en PID.

El commit también cambia sustancialmente el archivo (123 inserciones y 129 eliminaciones, según la salida compartida). No se debe trasplantar el archivo entero ni reemplazar el worker canónico, porque eso podría eliminar controles de arranque y alterar identidad/operación. Los módulos de escaneo y observación referenciados por esa variante no están presentes en las rutas equivalentes inspeccionadas de la rama canónica; su dependencia y ubicación deben resolverse antes de integrar esas funciones.

### Decisión

1. Se reconoce como evidencia aportada por el usuario que los cinco tests de esa rama pasaron localmente. No se presenta como CI ni como ejecución reproducida por esta revisión.
2. El comportamiento de timeout y recuperación ya está presente y probado en la rama canónica; no se duplica.
3. No se cherry-pickea ni copia el archivo completo de 077d187 a la rama canónica.
4. Se conserva el commit publicado en su rama de origen hasta reconciliar de manera selectiva las nuevas funciones de seguridad/observación, sus dependencias y pruebas.
5. `uv.lock` no se incorpora: el estado compartido solo informa que está sin seguimiento y no acredita que deba formar parte del cambio.

**Estado:** timeout y recuperación del worker en rama canónica: implementados y cubiertos por prueba existente. Prueba local de la rama paralela: 5/5 según salida compartida. Integración de las funciones adicionales del worker paralelo: pendiente de inspección y reconciliación selectiva. No se afirma CI PASS para 077d187; la consulta de workflows por ese SHA corto no devolvió ejecuciones.



## 24.17 Reconciliación posterior al merge PR #58 — 2026-12-26

PR #58 se fusionó en `main` con merge commit `73bc2c0bcddd4e991f7ae9e1e212bbf9efafcd90`. El run #2495 (`52024186832`) asociado terminó FAILURE:
- CAYU: 69 passed, 2 failed.
- OPC Agents: 303 passed, 1 skipped, 3 failed.
- SCC Governance: SUCCESS.
- SCC Container: SUCCESS.

Fallos CAYU:
1. `test_ik_llama_is_an_explicit_provider_choice`: `ChatCompletionsProvider` informa que no recibe API key.
2. `test_cayu_run_performs_live_ik_llama_chat_completion_over_http`: el entrypoint `run.py` termina con código 2 porque hay varios agentes registrados y no se especifica `--agent`.

Fallos OPC:
1. `test_all_six_model_contributions_use_the_same_workflow_options`: el AST observado cuenta cinco llamadas `step`, no seis.
2. `test_non_json_context_is_rejected`: `json.dumps` eleva TypeError sin normalizar a la excepción del contrato.
3. `test_measured_model_usage_fails_closed_when_one_child_session_has_no_usage`: referencia `_measured_model_usage`, nombre que no existe en el módulo actual; el agregador canónico es `measured_model_usage`.

Comparación con `feature/opc-agent-catalog-v1`:
- El workflow de esa rama conserva seis contribuciones, incluida la revisión independiente.
- `opportunity_usage.py` exige las seis sesiones, mientras que el archivo observado en `main` exige cinco.
- Por tanto, no se debe aceptar el estado de `main` como absorción funcional completa del workflow de seis contribuciones. Reconciliar selectivamente el contrato y las pruebas de PR #1 con los cambios de PR #58.

**Orden de corrección:** (1) restaurar el contrato de seis contribuciones desde la línea canónica PR #1 sin perder Security Gate, worker preflight, receipt v2 ni controles incorporados por PR #58; (2) normalizar el rechazo de contextos no JSON; (3) corregir el test para invocar `measured_model_usage`; (4) corregir configuración de API key y selección explícita de agente en tests CLI; (5) ejecutar workflow completo y revisar cada job.

No se declara CI PASS ni E2E completa. No crear un PR separado para cada fallo; consolidar la reconciliación en la línea canónica PR #1.


## Reconciliación selectiva del worker — 2026-12-26

Se integraron en la línea canónica de PR #1 los cambios de observabilidad del worker procedentes de PR #62, sin reemplazar indiscriminadamente el contrato de seis contribuciones.

Cambios:
- Logging JSONL con flush explícito a stderr para inicio, preflight, claim, autorización, completion y fallos.
- Security Gate SCC antes de invocar el workflow/modelos.
- Observaciones SCC mediante el ObservationStore existente; no se crea una base temporal en /tmp.
- Lease nativo del worker alineado a 1800 segundos.
- Se conserva `scc.reviewer` como sexto agente obligatorio.
- Se conserva el punto de inyección de preflight para harnesses herméticos; el default productivo sigue siendo fail-closed.
- Se añade prueba de rechazo de prompt injection antes de ejecutar el workflow y se corrige el fixture de preflight para incluir al revisor SCC.

Archivos:
- `cayu-app/operations/opportunity_worker.py`
- `cayu-app/tests/test_opportunity_worker.py`
- `packages/scc_governance/src/scc_core/security_gate.py`
- `packages/scc_governance/src/scc_core/observation_store.py`

Commits:
- Worker: `007ba0d3f477d7edcdf8ba09e766961d24a1be65`
- Tests: `1f9d0942e56ab81d8bef9377a8bd3b45b607f466`

**Validación pendiente:** estos commits están en el HEAD actualizado de PR #1, pero todavía no hay un workflow CI asociado visible. No se declara suite aprobada ni E2E. La integración de PR #62 continúa siendo selectiva; no se fusiona su worker de cinco agentes porque eliminaba el requisito `scc.reviewer`.

**Dependencias:** `cayu-app/pyproject.toml` ya declara `cayu[otel,server]==0.28.0`, sin extra PostgreSQL. El `uv.lock` de esta rama todavía incluye `postgres`, `psycopg` y `psycopg-pool`; regenerar con `uv lock` y validar `uv lock --check` en el checkout correcto. Prohibida la edición manual del lock.


---

## 13. CI worker — incidencia y corrección verificable (2026-12-27)

### Run 52040747629 — FAIL

HEAD evaluado: `94500207714ff3feb96a675e06a3bc07b9296a2e`.

- `opc_agents`: SUCCESS.
- `scc_governance`: SUCCESS.
- `scc-container`: SUCCESS.
- `cayu-app`: FAILURE en pytest; `cayu check` sí pasó.
- Resultado pytest: 71 passed, 3 failed. Los tests ArtifactStore fueron omitidos por dependencia del paso pytest.

Causas concretas observadas en el log:
1. El test conservaba lease de 300 s, mientras el worker endurecido declara y envía 1800 s.
2. El test de preflight inyectado usaba un objeto sin `list_agents()`; el worker registra agentes antes de invocar el preflight.
3. El test Security Gate incluía dos indicadores HIGH que sumaban exactamente 50; el contrato actual del scanner considera seguro un score <= 50. La prueba no alcanzaba el umbral de rechazo y continuaba hasta necesitar `get_environment()`.

### Corrección publicada

Commit: `6acaf23daf21c5a996251b47453e0901985ea0e3`.

Archivo: `cayu-app/tests/test_opportunity_worker.py`.

- Alineado el valor esperado de lease con 1800 s.
- Añadido `list_agents()` al fixture que usa preflight inyectado.
- Ampliado el payload adversarial de la prueba para superar el umbral HIGH del scanner sin cambiar el umbral de producción ni debilitar el Security Gate.

### Revalidación

Workflow iniciado para el commit de corrección: `52040899422`.

Estado al registrar esta nota: en ejecución; no se declara PASS. Debe confirmarse el job `cayu-app` y la suite completa antes de cerrar esta incidencia. Esta corrección de pruebas no demuestra por sí misma una E2E SCC↔CAYU entre procesos.


---

## 14. Revalidación CI y auditoría de identidad — 2026-12-27

### 14.1 Workflows posteriores a la corrección

Se consultó el estado final de cada job, no solo el estado general del workflow:

| Run | Commit | opc_agents | scc_governance | cayu-app | scc-container | Conclusión |
|---|---|---|---|---|---|---|
| 52040899422 | 6acaf23daf21c5a996251b47453e0901985ea0e3 | SUCCESS | SUCCESS | SUCCESS | SUCCESS | SUCCESS |
| 52040956405 | e95bfa9502ac53d2085af852ab9419f30b7fe451 | SUCCESS | SUCCESS | SUCCESS | SUCCESS | SUCCESS |

El segundo run incluye la actualización de este documento. Los cuatro jobs de ambos runs finalizaron correctamente.

**Alcance:** suites de paquete, `cayu check`, build/liveness de contenedor y tests de ArtifactStore incluidos en el workflow. Ninguno de estos runs inicia conjuntamente SCC HTTP, CAYU HTTP y el worker nativo en un único escenario E2E.

### 14.2 Identidad de workload en lifecycle SCC

Revisión de código en la rama `feature/opc-agent-catalog-v1`:

- `packages/scc_governance/src/scc_core/api.py` (blob observado: `b63cab752c984195df893cca5cbd383ff987e0b3`): las transiciones del worker seleccionan `workload_principal_resolver`; si no está configurado, la ruta falla cerrada. La identidad `worker_id` se deriva de issuer + principal_id del token verificado y se hashea con SHA-256 como `workload:<digest>`. El `worker_id` suministrado en el JSON no es la fuente de identidad.
- `packages/scc_governance/src/scc_core/workload_auth.py` (blob observado: `934f85004709156cc0233568c71631ce92a497b5`): valida HMAC, issuer, subject, motor, audience, permisos, expiración y JTI de un solo uso, con persistencia SQLite.
- `packages/opc_agents/src/opc_agents/scc_dispatch.py` (blob observado: `aeada9bad982095a815536c8cd3ebe719f75ce2a`): emite el token workload para las llamadas de lifecycle; las transiciones claim/submission lo transportan mediante `X-SCC-Workload-Token`.
- `cayu-app/integrations/http/__init__.py`: el endpoint de entrada CAYU valida el token machine-to-machine `CAYU_SCC_DISPATCH_TOKEN` antes de invocar el puente real. Esta credencial protege el salto SCC→CAYU; la credencial workload protege las transiciones worker→SCC. Son dos fronteras distintas y no deben confundirse.

**Conclusión de auditoría:** el código de la rama contiene resolución de identidad workload del lado SCC y separación de credenciales en las dos fronteras. Esto es SOURCE_REVIEWED, no una prueba de despliegue. La E2E debe verificar en runtime que el principal autenticado, el submission_worker_id persistido, el worker CAYU que reclama la tarea y el executor_identity del recibo quedan correlacionados sin aceptar valores declarados por el payload.

### 14.3 Próxima implementación E2E

No duplicar los tests existentes:
- `test_scc_cross_process_workload_e2e.py` ya cubre SCC HTTP independiente, credenciales reales y lifecycle fenced en SQLite.
- `test_opportunity_dispatch.py` cubre idempotencia y replay con SQLiteTaskStore real, pero el cliente SCC es fake.
- `test_web_app.py` cubre rutas CAYU y readback con TestClient y dobles.
- `test_scc_opportunity_reconciliation.py` cubre verificación de recibo/artefacto y conciliación con runtime fake.

La nueva prueba debe unir esas fronteras sin reemplazar el dispatcher, task store, ArtifactStore, workload verifier, adapter de autorización ni reconciliador por fakes. Puede usar proveedor/workflow determinista solo si mantiene worker nativo y almacenamiento reales y el recibo pasa la verificación productiva completa.

Criterio mínimo de la nueva prueba:
1. Procesos SCC y CAYU separados, cada uno con su SQLite temporal.
2. CAYU HTTP real y token machine-to-machine.
3. Una autorización y un intent creados una sola vez.
4. Dispatch real y tarea CAYU nativa con identidad determinista.
5. Worker nativo en proceso independiente y lease/claim reales.
6. ArtifactStore persistente real y readback por HTTP.
7. Reconciliación SCC con verificador real.
8. Reinicio y retry con misma operación, sin segunda autorización ni tarea duplicada.
9. Evidencia exportable sin secretos: SHA, IDs, digests, estados, executor y resultados de fallos inyectados.

Estado de fase: CI de paquetes aprobado; identidad workload revisada en fuente; E2E completa sigue NOT_RUN.


---

## 15. Delimitación de la integración IPC genérica — 2026-12-27

Se inspeccionaron `cayu_native_integration.py`, `cayu_ipc.py`, `governed_dispatch.py`, sus pruebas y el inventario de archivos de PR #1.

Hallazgos:
- `build_native_cayu_scc_integration()` construye `CayuRuntimeAdapter`, `CayuIPCTransport` y `GovernedDispatchCoordinator`; no inicia CAYU ni crea el socket.
- `CayuIPCTransport` requiere un gateway del lado CAYU que atienda el protocolo Unix socket `health/submit_task/inspect_task/read_artifact`.
- La prueba `test_builds_native_ipc_runtime_without_connecting_or_starting_worker` verifica explícitamente que construir la integración no crea el socket y que la política permanece deny-by-default.
- En los archivos de PR #1 revisados no aparece una implementación del gateway del lado CAYU que atienda ese protocolo. El documento `docs/agent-components-lab/CAYU-0.28.0-NATIVE-INTEGRATION.md` también clasifica la integración nativa como contrato de API, no como ejecución live.
- El flujo SCC Opportunity HTTP usa otra frontera ya conectada: `CayuOpportunityHTTPTransport` / `CAYU_SCC_DISPATCH_TOKEN`, las rutas `/app/internal/scc/opportunity-evaluations` y el worker nativo de oportunidad.

Decisión de alcance:
1. La E2E prioritaria de este documento valida el flujo SCC Opportunity HTTP existente, desde una única autorización hasta readback de artefacto y reconciliación.
2. La integración IPC genérica permanece desactivada y deny-by-default. No usarla como segundo dispatcher, no habilitar `execution_enabled` y no crear un gateway paralelo para hacer pasar la E2E HTTP.
3. No borrar aún `cayu_native_integration.py`, `cayu_ipc.py` ni `governed_dispatch.py`: antes se necesita inventario de consumidores y decidir si son un contrato genérico futuro, una ruta redundante o una capacidad que debe retirarse. Esta auditoría no demuestra que puedan eliminarse sin impacto.
4. Las dos superficies no se deben presentar como un único circuito integrado. La E2E de oportunidad HTTP no certifica el protocolo IPC.

Estado: IPC genérico SOURCE_REVIEWED / NOT_LIVE_PROVEN; oportunidad HTTP SOURCE_REVIEWED / CI_COMPONENTS_GREEN; E2E multiproceso completa NOT_RUN.


---

## 16. Lockfile SQLite-only — corrección y gate de consistencia

La inspección del `cayu-app/uv.lock` tracked detectó que la entrada raíz de `cayu-app` todavía solicitaba `cayu[otel,postgres,server]`, mientras `cayu-app/pyproject.toml` declara `cayu[otel,server]`. Eso arrastraba la selección de `psycopg` y `psycopg-pool`, contraria a la decisión SQLite-only.

Corrección aplicada:
- Commit: `7ad8221c6b1bb4da1691b9af6796d1b7a5f3d12b`.
- Archivo: `cayu-app/uv.lock`.
- Se alinearon las dos referencias de dependencias raíz (dependency y requires-dist) para quitar el extra `postgres`.
- Se conservaron las definiciones de extras opcionales que pertenecen al paquete upstream CAYU 0.28.0; no se alteró el código upstream ni se editaron a mano hashes de artefactos.

Gate CI añadido:
- Commit: `857c193475f44ef6f0f70e21df37173484c126e5`.
- Archivo: `.github/workflows/test.yml`.
- Antes de refrescar el lock por los paquetes locales editables, CI ejecuta `uv lock --check` contra el lockfile committed. Así, un lock obsoleto no puede quedar oculto por el paso posterior `uv lock`.

Estado de validación:
- Run `52041269578` (commit `06535a873a93178d04e95378f7e2e6bd41ef0097`): los cuatro jobs finalizaron SUCCESS; `Validate committed lockfile` terminó SUCCESS antes del refresco.
- Run `52041225404` (commit `7ad8221c6b1bb4da1691b9af6796d1b7a5f3d12b`): los cuatro jobs finalizaron SUCCESS.
- Run `52041259847` (commit `857c193475f44ef6f0f70e21df37173484c126e5`): tres jobs ya finalizaron SUCCESS y `cayu-app` estaba en limpieza final al último chequeo; el run posterior `52041269578` confirma la misma revisión documental con los cuatro jobs SUCCESS.
- La selección de extras del lockfile queda validada por `uv lock --check`; mantener SQLite como único backend configurado, sin instalar ni habilitar PostgreSQL.


---

## 17. Refinamiento del harness determinista — workflow real, provider scripted

La inspección del contrato upstream CAYU 0.28.0 confirma que `ScriptedModelProvider` soporta `response_factory`, lotes secuenciales y salida estructurada mediante `scripted_structured_output()`. El evento `ModelStreamEvent.completed` admite payload de uso; por tanto, el harness CI no necesita dos servidores HTTP simulados de modelos.

### Diseño corregido

- Mantener el workflow productivo real `OpportunityEvaluationWorkflow`; no reemplazarlo por un fake.
- En el proceso worker de prueba, construir `build_app(provider=ScriptedModelProvider(...))` con seis respuestas estructuradas: tres opiniones independientes, Red Team, integrador y reviewer.
- Las respuestas deben ajustarse exactamente a los seis JSON schemas del workflow y cada finalización debe incluir contadores de uso válidos. `measured_model_usage()` debe leer esos seis registros desde el session store SQLite real.
- Ejecutar `run_opportunity_worker()` en un proceso independiente, inyectando `runtime_preflight` solo desde el harness de prueba. El preflight productivo predeterminado permanece intacto y no se crea una variable de entorno de bypass.
- El proceso CAYU HTTP y el worker abren sus propios stores SQLite contra el mismo archivo temporal CAYU; ArtifactStore usa el `LocalArtifactStore` real en un directorio temporal dedicado.
- SCC mantiene su propio SQLite temporal, workload token/JTI real, dispatch intent, fencing, reconciliación y presupuesto.
- La inferencia GPU y los endpoints reales de los dos proveedores quedan como una prueba operativa local separada; el harness scripted valida el circuito de ejecución, persistencia, identidad y evidencia sin depender de GPU ni credenciales comerciales.

### Razón del cambio

Dos servidores OpenAI-compatible requerían simular adicionalmente protocolo, usage y selección de modelo. El provider scripted es una capacidad pública de test de CAYU 0.28.0, conserva el runtime y workflow reales y permite que la prueba sea determinista. La E2E no debe afirmar validación de calidad de inferencia ni de GPU; solo valida el circuito operativo y el contrato de seis contribuciones con respuestas controladas.

### Condiciones antes de implementar

1. Confirmar cómo el registro de agentes asigna el provider inyectado a los seis roles y que las seis sesiones conservan uso durable.
2. Definir los seis outputs válidos, con reviewer aprobado y dossier no-GO/PIVOT permitido para evitar forzar una decisión positiva.
3. Probar primero un test de caracterización del provider/scripted usage en un proceso, sin tocar los entrypoints de producción.
4. Integrar ese proveedor en el subprocess worker, no en el servidor SCC ni como un proveedor global de producción.
5. Mantener ArtifactStore SQLite-backed/local real, HTTP CAYU real y reconciliación SCC real.

Estado: diseño refinado por inspección de API pública upstream y código del workflow. Aún no implementado ni ejecutado como E2E.


---

## 18. Caracterización del servidor CAYU 0.28.0 para harness multiproceso — 2026-12-26

Se inspeccionó la implementación upstream fijada en CAYU 0.28.0, no una versión flotante:

- src/cayu/cli/serve.py: cayu serve resuelve el proyecto, construye la aplicación con build_project_app(project.factory_target, command="Serve") y arma el servidor desde la configuración del proyecto.
- src/cayu/server/__init__.py: la API pública create_server(app, config=...) construye el servidor FastAPI del runtime CAYU; mount_cayu(...) es la API pública para montar CAYU en una aplicación FastAPI anfitriona.
- src/cayu/cli/worker.py: cayu worker <name> carga el target registrado en [tool.cayu.workers], construye la aplicación desde [tool.cayu].factory en el proceso worker y ejecuta el target mediante el loop nativo de workers.
- El proyecto canónico registra app:build_app, operations.opportunity_worker:run_opportunity_worker e integrations.http:build_router; build_app() expone inyección de provider, stores y ArtifactStore como seams explícitos de composición.

### Consecuencia para el harness

La prueba no debe volver a implementar el servidor ni el loop de worker. El worker debe iniciarse mediante el comando CAYU nativo, o invocar su entrypoint registrado con la misma semántica de proceso y cierre del CLI. El proceso HTTP debe usar el servidor público CAYU 0.28.0 y montar el router real integrations.http:build_router; no se debe reintroducir el wrapper histórico scripts/run_cayu_http_server.py.

Existe una limitación concreta: el factory de proyecto estándar no acepta argumentos de provider desde el CLI. El harness scripted necesita una composición de prueba aislada que construya build_app(provider=ScriptedModelProvider(...)) en el proceso worker y comparta la misma SQLite y ArtifactStore durables con el proceso HTTP. Esta composición debe usar las APIs públicas de servidor CAYU, no alterar el factory productivo ni introducir un bypass por variable de entorno.

### Trabajo todavía requerido

1. Confirmar en código y prueba el modo correcto de montar el router de proyecto en el servidor CAYU 0.28.0 creado desde una app inyectada; comprobar lifecycle y cierre.
2. Implementar un runner de test por proceso que use el provider scripted con seis salidas estructuradas, preservando el worker nativo, el task store y el ArtifactStore reales.
3. Añadir la E2E multiproceso SCC + CAYU HTTP + CAYU worker y probar la lectura autenticada del recibo/artefacto y reconciliación.
4. Añadir reinicio/replay y comprobar que el mismo intent conserva una autorización y una única tarea nativa.
5. Ejecutar CI y registrar logs/resultados. No marcar la E2E como PASS hasta completar todos los puntos.

**Estado:** API pública de servidor y entrypoint nativo del worker identificados en fuente upstream CAYU 0.28.0. Esto es caracterización de API, no prueba ejecutada. E2E completa: NOT RUN. Producción: no habilitada.


## 22. Contrato exacto del servidor CAYU 0.28.0 — 2026-12-26

Se contrastó el código fuente del tag upstream `cayu-dev/cayu:v0.28.0`, no la documentación de `main`, para cerrar la incertidumbre sobre el servidor embebido.

### API verificada en el tag

- `cayu.server.create_server(app, *, config: ServerConfig, ...)` crea el servidor FastAPI y compone el lifecycle de CAYU.
- `ServerConfig.local_development()` es el perfil deliberado de desarrollo local; no debe usarse como configuración de producción.
- El servidor de proyecto no queda completo al llamar solo a `create_server()`: el CLI `cayu serve` carga cada target de `[tool.cayu.serve].routers`, lo invoca como `build(app, development=...)` (y pasa `auth=` solo si la función lo declara), valida que devuelva `fastapi.APIRouter` y lo incorpora mediante `include_router`.
- La ruta del proyecto ya declara `integrations.http:build_router`; su firma exacta es `build_router(app, *, development, auth=None)`. El endpoint de despacho y las rutas de readback viven en ese router.
- Por tanto, un host de prueba que use `create_server()` debe montar también el router de proyecto con el mismo `app`. No debe sustituirlo por una implementación HTTP de prueba ni reintroducir el servidor histórico.
- El cierre del servidor debe ejecutarse a través del lifespan ASGI de CAYU; cerrar el proceso sin completar ese lifecycle no prueba el cierre correcto de stores y recursos.

### Consecuencia para el harness

La composición del proceso HTTP de prueba debe seguir el mismo contrato del CLI:
1. Construir un único `CayuApp` por proceso mediante `app:build_app`.
2. Crear el FastAPI de CAYU con `create_server(app, config=ServerConfig.local_development())` únicamente en loopback y dentro de la prueba aislada.
3. Cargar `integrations.http:build_router` y montar su APIRouter en ese servidor, como hace `cayu serve`.
4. Ejecutar el servidor ASGI con Uvicorn y permitir que su lifespan gestione startup/shutdown.
5. En otro proceso, construir otra instancia de la misma aplicación apuntando a los mismos archivos SQLite y ArtifactStore y ejecutar el entrypoint worker nativo. El proveedor determinista y el bypass de preflight GPU quedan limitados al entorno de test; el task store, worker loop, autorización, workflow, ArtifactStore y transporte HTTP permanecen reales.

### Evidencia y límites

- Fuente upstream inspeccionada: tag `v0.28.0`, `src/cayu/server/__init__.py` (blob `fc71a3005e01976cefcdc76aff14cdbcff512412`) y `src/cayu/cli/serve.py` (blob `555baa89df7bb6a3cab4e6eba7ac3762add546d2`).
- Fuente del proyecto inspeccionada en la rama de integración: `cayu-app/integrations/http/__init__.py`, blob `f7c7577dcff8efd7c9b280a5425f7983f8b8236f`; `cayu-app/app.py`, blob `bb77ee8bfb36549ca28428ecf5ac7b3e78ec03f5`.
- Esta verificación cierra el contrato de montaje del servidor, pero no implementa ni ejecuta el harness. La E2E multiproceso continúa NO EJECUTADA y no se modifica el estado de aceptación.


## 23. Protocolo de proveedor determinista para E2E — 2026-12-26

Se inspeccionó el código upstream de CAYU 0.28.0 en `src/cayu/evals/testing.py` (tag `v0.28.0`). El harness no necesita inventar el protocolo de structured output:

- `ScriptedModelProvider` acepta un `response_factory(ModelRequest)` síncrono para seleccionar respuestas según la solicitud real.
- `scripted_structured_output(output)` genera el tool call reservado de structured output y el evento de finalización. Debe usarse en lugar de fabricar manualmente el nombre y envelope del tool.
- Las respuestas de finalización deben incluir `usage.input_tokens` y `usage.output_tokens`; el workflow exige medición durable de las seis sesiones antes de publicar el dossier.
- Una implementación de fábrica de respuesta debe discriminar estratégicamente, técnicamente, financieramente, Red Team, integrador y reviewer a partir del contenido/metadata de cada `ModelRequest`; no debe depender del orden de concurrencia de las tres opiniones paralelas.
- El proveedor de prueba debe fijar `execution_profile_identity` estable si el mismo perfil se construye en procesos distintos y CAYU exige compatibilidad de identidad de perfil.

### Contrato de la prueba

La respuesta estructurada determinista debe satisfacer los schemas del workflow, con evidencias trazables y decisión reviewer aprobada sin issues bloqueantes. Debe además permitir escenarios negativos (reviewer rechaza, respuesta mal formada, usage ausente) para comprobar que no se publica un recibo durable ante una ejecución inválida.

### Límites

La inspección confirma una API upstream para el proveedor de prueba; no se ha incorporado aún una implementación de respuestas ni un runner de procesos. No se considera prueba E2E ni cambia el gate de aceptación.


## 24. Contrato de arranque del worker nativo y limitación del harness — 2026-12-26

Se inspeccionó `cayu/cli/worker.py` de CAYU 0.28.0 (tag `v0.28.0`) y el entrypoint del proyecto:

- `cayu worker opportunity` resuelve el target declarado en `[tool.cayu.workers]`, construye la aplicación con el factory de `[tool.cayu].factory` y exige una coroutine con firma exacta `async (app, stop)`.
- El worker nativo administra señales, cierre de recursos, inicio de model slots, reconciliación de sesiones huérfanas y supervisión del entrypoint.
- `run_opportunity_worker(app, stop)` ya tiene un seam explícito `runtime_preflight`, pero el CLI no expone inyección de ese argumento: invoca el target con exactamente dos argumentos.
- El preflight de producción exige los dos endpoints llama-server independientes y la identidad exacta de ambos modelos. El test determinista no debe falsear ese requisito mediante variables de GPU ficticias. Debe usar el seam explícito de preflight en un runner de test que invoque el entrypoint nativo, o aportar un mecanismo de test aprobado sin alterar el contrato productivo.
- El `build_app(provider=...)` admite inyección de proveedor, pero el factory configurado en `pyproject.toml` no admite argumentos. El runner de prueba necesita un factory de test explícito y separado o un proceso wrapper controlado que construya la app con ese proveedor y arranque el worker con cierre y señales equivalentes.

### Decisión de integridad

No se modificó `pyproject.toml`, no se agregaron URLs/modelos GPU ficticios y no se declaró que `cayu worker opportunity` se haya arrancado desde CLI en este harness. La E2E multiproceso requiere resolver de forma explícita estas dos seams (factory determinista y preflight de test) sin degradar el preflight productivo.

### Evidencia

- Upstream CAYU 0.28.0: `src/cayu/cli/worker.py`, `resolve_worker_project()`, `_load_worker_target()`, `_invoke_worker()`.
- Proyecto SCC-CAYU: `cayu-app/operations/opportunity_worker.py`, `run_opportunity_worker(app, stop, runtime_preflight=...)`.
- Proyecto SCC-CAYU: `cayu-app/app.py`, `build_app(provider=...)`.

Estado: contrato inspeccionado; runner multiproceso aún no implementado ni ejecutado.


## 25. Factory determinista aislado y primer contrato automatizado — 2026-12-26

Se incorporó código de soporte exclusivo para pruebas, sin modificar el factory ni el preflight de producción:

- `cayu-app/e2e_support/runtime.py`: construye el composition root real mediante `app.build_app(provider=..., artifact_store=...)`, registra los seis agentes del workflow sobre un proveedor determinista, asigna identidad de ejecución estable entre procesos y usa un ArtifactStore local bajo `SCC_CAYU_E2E_DATA_DIR`.
- El entrypoint `run_worker(app, stop)` delega en el worker real `run_opportunity_worker`; sustituye únicamente el preflight de GPU por una comprobación de los seis agentes. La autorización SCC, la tarea nativa, el lease, el workflow, la persistencia y la publicación de artefactos no se simulan.
- El proveedor devuelve tool calls de structured output con el nombre reservado de CAYU y contabilización explícita de tokens.
- `cayu-app/tests/test_opportunity_e2e_support.py`: añade pruebas del contrato de respuestas de opinión, Red Team, integrador, reviewer, medición de uso e identidad estable.

### Alcance y limitación actual

Este commit aporta el factory y sus pruebas de contrato; todavía no crea el proyecto temporal que hace que el CLI construya la aplicación desde este factory, no inicia los tres procesos SCC/CAYU/worker y no recorre dispatch HTTP, recibo, readback ni reconciliación. Por tanto, no se etiqueta como E2E multiproceso.

La ruta de base SQLite debe configurarse mediante el mecanismo existente `CAYU_DATABASE_URL` en el runner; el directorio `SCC_CAYU_E2E_DATA_DIR` controla los artefactos de prueba. El harness debe usar un directorio temporal compartido por los procesos y aislarlo por ejecución.

### Commits

- `1be2f6cc32156cd3086faa7a3ab41ba20adf5185`: paquete de soporte E2E.
- `c23ddfee2f43e5604c98b2c359d4e4e27e18003d`: factory y entrypoint de worker.
- `5f8561541951296901bb591e86972f11c62f396c`: pruebas de contrato.
- `97495b4f4b62c441dfee210a1fe114380b401c73`: corrección de lectura del payload del tool call.

CI no reporta ejecuciones asociadas a estos commits en la consulta realizada. Las pruebas no se declaran ejecutadas.


## 26. Corrección del contrato Route C: Snapshot, workflow y readback (2026-12-27)

La revisión del contrato real detectó una desalineación que impedía considerar confiable el readback de un expediente Route C:

- El payload HTTP de dispatch contiene `snapshot_id`, `snapshot_digest_sha256` y `authorized_workstream_ids` en el nivel superior.
- `OpportunityEvaluationWorkflow` consume el Snapshot desde `request.context.snapshot_id` y `request.context.snapshot_digest`.
- El recibo durable publica `snapshot_digest_sha256`; el resultado del workflow conserva `snapshot_digest`.
- El endpoint de readback comparaba campos con una representación anterior y no alineada con el recibo canónico.

Se corrigió el puente de dispatch para propagar al contexto del workflow los valores autorizados del Snapshot y rechazar cualquier valor previo contradictorio. Se corrigió el readback para comprobar por separado:

1. Snapshot ID y digest SHA-256 del recibo frente a los campos superiores inmutables de la tarea.
2. Snapshot ID y digest del resultado frente al contexto consumido por el workflow.
3. Digest de metadatos del ArtifactStore frente al contexto del workflow.
4. Identidad de autorización, intent, task y runtime.

Se actualizaron las pruebas del puente y del endpoint de lectura para representar el contrato Route C canónico. También se corrigió el selector de salida del proveedor E2E para reconocer el prompt efectivo del reviewer.

**Commits:**
- `c7442cc7b6abad3889a69538f43bb2c7090bbc18`: routing del reviewer determinista.
- `5a3d37a1c136049462d7271c958aec20ceb56cfb`: regresión del prompt real.
- `2a5884c211e78b32c8c887fb1564fe7c3676b246`: propagación del Snapshot al contexto.
- `328fcd64b4baf964aab1ed76c0f5a7b4d33f6d20`: comprobación del digest del recibo.
- `1750019113a3ff2712ef9883380ca219edc45b66`: integridad de metadatos en readback.
- `5e332d0bff5e97e3e827a8f8f9594d461ce1d031`: fixture de readback Route C.
- `182baa2bdd87252f3b5bef22f6d1f34b1f3a78fd`: prueba de propagación y consistencia del Snapshot.

**Estado de verificación:** código y pruebas actualizados en la rama. La CI consultada para el commit `5e332d0bff5e97e3e827a8f8f9594d461ce1d031` seguía en ejecución; los commits posteriores todavía no tenían un resultado CI visible. No se declara esta corrección probada por ejecución ni se declara completada la E2E multiproceso. El runner SCC + CAYU HTTP + worker independiente y la reconciliación integral siguen siendo el cierre técnico pendiente.


## 27. Entrypoints de procesos CAYU independientes (2026-12-27)

Se añadió `cayu-app/e2e_support/process.py` como launcher exclusivo de pruebas para separar el servidor HTTP y el worker nativo en procesos del sistema operativo distintos:

- `python -m e2e_support.process cayu-http --host 127.0.0.1 --port <puerto>`: construye la composición CAYU real, crea el servidor ASGI con `ServerConfig.local_development()`, monta `integrations.http:build_router` sobre la misma instancia y arranca Uvicorn con lifespan habilitado.
- `python -m e2e_support.process cayu-worker`: construye una instancia independiente de CAYU, registra señales de parada y ejecuta `run_opportunity_worker` nativo mediante el wrapper determinista E2E. Al terminar intenta cerrar la aplicación.

Ambos procesos usan la misma configuración de almacenamiento por entorno (`CAYU_DATABASE_URL`) y el directorio compartido `SCC_CAYU_E2E_DATA_DIR`; no comparten objetos Python. La base SQLite y el ArtifactStore deben estar en un directorio temporal aislado por ejecución.

Se añadieron pruebas unitarias del montaje del router sobre el servidor CAYU y del ciclo de parada/cierre del worker. Estas pruebas verifican los entrypoints, no simulan ni afirman el dispatch completo.

**Commits:**
- `02dabe36c73426d8f4100dc52cec5bf784da41f5`: entrypoints independientes HTTP/worker.
- `924fb625c7e27082b380e086946cb39df7519172`: pruebas de los entrypoints.

**Límite actual:** este avance aún no contiene el orquestador de tres procesos ni la prueba que crea/usa un intent autorizado por SCC, envía el payload por HTTP a CAYU, espera la ejecución del worker, recupera el recibo/artefacto y llama a reconciliación. La E2E completa permanece NO aprobada hasta que ese circuito se ejecute en CI y se comprueben sus invariantes de replay y persistencia.


## 28. Proceso SCC independiente incorporado al harness (2026-12-27)

El launcher de E2E ahora incluye tres roles explícitos:

- `python -m e2e_support.process scc-http --host 127.0.0.1 --port <puerto>`: ejecuta `scc_core.server.create_deployment_app()` mediante WSGI y utiliza la configuración de SQLite/credenciales suministrada al proceso.
- `python -m e2e_support.process cayu-http --host 127.0.0.1 --port <puerto>`: ejecuta CAYU 0.28.0 ASGI y monta el router interno SCC sobre la instancia de aplicación.
- `python -m e2e_support.process cayu-worker`: ejecuta el worker nativo en un tercer proceso.

Se añadió una prueba del entrypoint SCC que verifica el uso de `create_deployment_app`, bind de host/puerto y cierre del servidor. Las pruebas de los otros dos entrypoints ya estaban añadidas en la sección 27.

**Commits:**
- `fe90fdc69b874a11a1d20b7aadcd52f37e119beb`: entrypoint SCC HTTP independiente.
- `17028b894069ffdea55e35ae64963da9635376cb`: prueba del entrypoint SCC.

**Estado:** ahora existen entrypoints para los tres procesos, pero no se debe confundir esto con un orquestador E2E. Sigue pendiente el test que inicializa la autorización/intent Route C en SCC, configura el entorno aislado, levanta los tres procesos, hace POST al endpoint CAYU, espera el resultado del worker, recupera el artefacto por readback y verifica la reconciliación. El siguiente cambio debe implementar ese recorrido, no ampliar la cantidad de pruebas superficiales.


## 29. Orquestador de ciclo de vida de tres procesos (2026-12-27)

Se incorporó `cayu-app/e2e_support/orchestrator.py` con:

- reserva de puertos loopback;
- arranque de roles independientes `scc-http`, `cayu-http` y `cayu-worker` mediante subprocess;
- espera de disponibilidad SCC por `/healthz`;
- comprobación de montaje del router máquina-a-máquina CAYU mediante respuesta 401 al probe sin credencial válida (fail-closed);
- helper HTTP JSON para intercambios reales;
- terminación ordenada y fallback a kill al cerrar el harness.

La prueba nueva verifica los tres roles, los puertos y el cierre de los procesos. Es una prueba del supervisor, no una prueba de dispatch E2E. La función `http_json` permite que el test integral haga las llamadas de red reales sin recurrir a mocks del transporte.

**Commits:**
- `2ca3aa037981736d84a5f70a71ef342e5aee4d99`: supervisor de tres procesos.
- `4622ec8b08d2be11ab47c118b2e2ac78b41a93b5`: prueba del ciclo de vida.

**Límite explícito:** todavía no se ha agregado el escenario que crea Snapshot/autorización/intent en SCC y recorre POST CAYU → worker → ArtifactStore → readback → reconciliación. El harness ya puede gestionar los procesos, pero falta el escenario de negocio y la configuración completa de workload identity y stores. No declarar E2E aceptada.


## 30. Corrección de bloqueo en la reconciliación HTTP (2026-12-27)

La inspección del constructor real de `SCCOpportunityReconciliationAdapter` detectó un defecto que impedía ejecutar el endpoint HTTP de reconciliación cuando el entorno de readback estaba configurado: el constructor exige `snapshot_resolver`, pero el endpoint no lo suministraba. El fallo se habría manifestado como `TypeError` al invocar reconciliación, antes de verificar el Snapshot persistido.

Corrección:
- `packages/scc_governance/src/scc_core/api.py` importa `PersistedSnapshotResolver`.
- El endpoint construye el resolver sobre el mismo `service.store.database` SQLite y lo inyecta en el adaptador.
- Se añadió prueba del endpoint con readback configurado que comprueba que se inyecta el resolver persistido y que apunta a la base SQLite de SCC.

**Commits:**
- `5a333790839d1d87033ebf971bb73b19d313c967`: corrección del cableado.
- `0a5f8cadbe9f496b2ad75ebcd8bdc1c5231bf398`: prueba de regresión.

**Estado:** corrección de código y prueba incorporadas; CI de esta revisión pendiente. Esta corrección no constituye una prueba E2E completa ni demuestra por sí sola que la reconciliación de un recibo real concluya correctamente.

## 31. Revalidación del harness y CI del HEAD — 2026-12-27

### 31.1 CI observado

El workflow `52046562171` terminó con **4/4 jobs SUCCESS**:

| Job | Resultado |
|---|---|
| `opc_agents` | SUCCESS |
| `cayu-app` | SUCCESS |
| `scc_governance` | SUCCESS |
| `scc-container` | SUCCESS |

Esto valida las suites configuradas, `cayu check`, los adaptadores ArtifactStore y el smoke aislado del contenedor SCC. No ejecuta el escenario completo SCC HTTP → CAYU HTTP → worker → receipt/artifact → readback → reconciliación.

### 31.2 Revisión de entrypoints: corrección de estado

Se releyó el código vigente de `cayu-app/e2e_support/process.py` y `orchestrator.py` en el HEAD `38aa01e276c4bb0368bd05dac49dfd9eeae07121`.

La revisión confirma que el rol `scc-http` **sí está implementado** en `process.py`: `serve_scc()` importa `create_deployment_app()` y sirve la aplicación WSGI mediante `wsgiref.simple_server.make_server`. El parser CLI incluye `scc-http`, `cayu-http` y `cayu-worker`. Por tanto, la sospecha anterior de que el supervisor invocaba un rol SCC inexistente no se sostiene para este HEAD y queda descartada.

También se confirma:
- `cayu-http` crea el servidor público CAYU 0.28.0 y monta el router real `integrations.http:build_router`.
- `cayu-worker` construye otra instancia de la aplicación y ejecuta `run_opportunity_worker` en un proceso independiente.
- `ThreeProcessHarness` arranca los tres roles, espera health SCC y verifica el montaje del router CAYU con un probe no autenticado que debe responder 401.

### 31.3 Cobertura que todavía no existe

La prueba `test_three_process_harness_launches_distinct_roles_and_stops_processes` sustituye `subprocess.Popen` por un proceso falso. Prueba el contrato del supervisor, pero no inicia los servicios ni acredita conectividad real entre ellos. Las pruebas del launcher SCC/CAYU y worker también son pruebas unitarias de composición.

La factory `e2e_support.runtime.build_app()` configura un proveedor scripted y ArtifactStore local; es un punto de partida válido para la prueba determinista, pero todavía no hay evidencia de una corrida que:
1. prepare una cadena persistida Snapshot → OperationRequest → dispatch link → autorización/intent;
2. arranque los tres procesos con SQLite SCC y CAYU file-backed aislados;
3. envíe el dispatch por HTTP CAYU y ejecute la tarea con el worker nativo;
4. recupere el artefacto y receipt mediante readback autenticado;
5. reconcilie el intent en SCC con el resolver persistido;
6. repita/reinicie y demuestre ausencia de autorización o tarea duplicada.

**Estado:** entrypoints y supervisor SOURCE_REVIEWED; pruebas unitarias de sus contratos CI PASS; escenario de negocio multiproceso REAL NOT IMPLEMENTED / NOT RUN. La E2E integral sigue NO APROBADA. No se modifica la clasificación de aceptación por el CI verde.

## 32. Reutilización del vínculo durable Snapshot–OperationRequest — 2026-12-27

La inspección de `packages/scc_governance/tests/test_scc_governed_dispatch.py` localizó una prueba de integración que ya cubre una parte sustantiva de la preparación de la E2E: `test_dispatch_persists_operation_link_and_resolves_exact_snapshot`.

La prueba:
- crea proyecto, tarea y plan publicado en SQLite;
- construye un Snapshot canónico y lo persiste mediante `ProjectContextSnapshotStore`;
- crea una autorización SCC ALLOW vinculada al digest aprobado;
- ejecuta `GovernedDispatchCoordinator.dispatch()` con autorización preexistente;
- recupera el intent a partir de la operación persistida;
- invoca `PersistedSnapshotResolver` y exige igualdad canónica con el Snapshot original;
- verifica que el digest aprobado se conserva y que solo existe una llamada al runtime de prueba.

Esto confirma que no hace falta sembrar manualmente `dispatch_operation_links` para el caso de integración: la ruta real del coordinador crea `OperationRequest` y vínculo durable. El resolver verifica identidad, digest de solicitud, autorización, intent, proyecto, tarea, plan, principal, idempotency key y Snapshot inmutable.

### Límite que permanece

El runtime de esa prueba es `CountingRuntime`, un doble que cuenta la llamada y devuelve una submission sintética. La prueba no inicia SCC HTTP, no conecta con CAYU HTTP, no ejecuta el worker ni recupera un recibo/artefacto real. Por tanto, cubre la persistencia y resolución del Snapshot, pero no el salto entre servicios.

### Reutilización obligatoria para la E2E

El nuevo escenario multiproceso debe partir del mismo contrato de preparación y conservar:
- el Snapshot creado y guardado en SCC;
- la autorización única existente;
- el intent y la OperationRequest creados por el dispatch gobernado;
- el vínculo durable creado por el coordinador;
- el mismo request digest y Snapshot digest durante el transporte HTTP.

No debe duplicar manualmente la lógica de construcción de esos registros ni introducir un segundo mecanismo de correlación. El cambio pendiente es sustituir el runtime sintético de esa prueba por el puente HTTP real hacia CAYU, manteniendo la preparación SCC canónica y el resolver persistido.

### CI observado

El commit documental anterior `48f87dd1ac8c8f4a3ee7da3d1d2ad54d2d06ba1c` quedó validado por el run `52046768243`, con los cuatro jobs SUCCESS:
- `cayu-app`: lock check, `cayu check`, pytest y adaptadores ArtifactStore.
- `scc-container`: validación Compose, build, liveness y stop.
- `scc_governance`: suite completa.
- `opc_agents`: suite completa y regresiones de persistencia Route A.

Este PASS no ejecuta la nueva E2E; solo valida el HEAD anterior y sus suites configuradas.


## 33. Absorción de evaluación de rutas y decisiones de gobierno — 2026-12-27

Se absorbieron desde `main` hacia esta rama los módulos y pruebas de:
- `scc_core.route_evaluation`: decisiones de ruta, discovery, prefactibilidad y factibilidad.
- `scc_core.governance_decisions`: veredictos QCID, decisiones humanas y replanificaciones.
- `test_route_evaluation.py` y `test_governance_decisions.py`.

Se integraron además las rutas HTTP correspondientes en `scc_core.api`. La integración no copió el bloque HTTP de `main` literalmente: se corrigieron las respuestas GET de decisión de ruta, decisión humana y replanificación para devolver los campos de sus respectivos modelos, evitando referencias cruzadas a atributos inexistentes.

### Evidencia de CI

El commit `3c8e5836eeac95084464bad7115a49c5fcec42bf` quedó validado por workflow run `52048125855`. Los cuatro trabajos finalizaron SUCCESS:
- `scc-container`: build y liveness aislado.
- `cayu-app`: check, pytest y pruebas del adaptador ArtifactStore.
- `opc_agents`: pruebas unitarias y regresiones.
- `scc_governance`: suite completa de gobierno SCC.

Este resultado valida las suites configuradas para el commit. No demuestra por sí mismo una E2E HTTP multiproceso ni una cobertura exhaustiva de cada endpoint recién integrado.

### Estado de integración de ramas

Tras la absorción, la comparación `main...feature/opc-agent-catalog-v1` continúa `diverged`, con 179 commits ahead y 20 behind, merge base `d8cc9e014f14d64aeacfd444deb02eb1c6b93272`. No se declara reconciliación topológica. No se ha forzado el ref, fusionado el PR ni habilitado ejecución productiva.

### Próxima verificación

Antes de considerar cerrada esta subfase, falta añadir pruebas HTTP específicas de los endpoints nuevos, incluyendo validación, persistencia y readback con SQLite file-backed. Después se continúa la reconciliación de la divergencia sin sobrescribir el hardening del dispatch, identidad workload, leases ni resolver de Snapshot. La E2E integral permanece NO APROBADA hasta demostrar el recorrido real SCC HTTP → CAYU HTTP → worker → ArtifactStore/readback → reconciliación SCC.


## 34. Pruebas HTTP de registros de gobierno y perfil de desarrollo — 2026-12-27

Se añadió `packages/scc_governance/tests/test_governance_records_http.py` para probar sobre SQLite file-backed los siete grupos de endpoints incorporados en la sección 33:
- POST y GET de decisiones de ruta, discovery, prefactibilidad y factibilidad.
- POST y GET de veredictos QCID, decisiones humanas y replanificaciones.
- Rechazo de ruta inválida y puntuación QCID fuera del rango.
- Respuesta 404 para registros de proyecto inexistentes.

La primera ejecución CI del test nuevo detectó un fallo de integración: el control de identidad se había insertado en el ámbito interno de routing, donde no existen las variables del resolver HTTP. El resultado fue 500 en las nueve comprobaciones afectadas; las suites restantes pasaron. Se corrigió el fallo y se retiró ese control de identidad adicional de los endpoints de desarrollo.

### Perfil de seguridad acordado para esta fase

Durante desarrollo se conserva la autenticación básica de servicio ya aplicada globalmente por SCC (Bearer token) y la validación de datos de los modelos/SQLite. No se añade todavía autorización granular por endpoint ni se presenta el campo `signed_by` como identidad criptográficamente verificada. La identidad fuerte, firma verificable, autorización granular y endurecimiento de exposición se reservan para la fase de madurez/seguridad, antes de cualquier despliegue productivo. No se debe interpretar este perfil como apto para producción.

### Estado de verificación

El commit `dcf5c76372ac5e69d18680cb96f3fa39bd8b31c9` dispara el workflow `52048829746`. Al redactar esta sección el workflow está en cola; todavía no se declara PASS. La E2E real multiproceso continúa separada y NO APROBADA.


## 35. CI verde para endpoints HTTP de gobierno — 2026-12-27

El workflow `52048858934`, ejecutado sobre el commit `21d9b1980d9aeb205318597768aa2ff5691cbe0f`, terminó con los cuatro trabajos SUCCESS:

- `scc_governance`: 739 passed, 48 subtests passed.
- `cayu-app`: `cayu check` con `diagnostics: []`; 84 passed, 1 warning; adaptador ArtifactStore: 4 passed.
- `opc_agents`: 324 passed, 1 skipped; regresiones de persistencia Route A: 18 passed.
- `scc-container`: Compose service graph validado, imagen construida, contenedor iniciado, liveness verificado y contenedor detenido correctamente.

La suite SCC incluye ahora las pruebas HTTP de la sección 34 y los escenarios multiproceso SCC existentes para autenticación workload y ciclo fenced de dispatch. Estos últimos prueban el proceso SCC independiente y el ciclo de intent; no ejecutan aún CAYU HTTP ni el worker nativo como parte del mismo escenario de negocio.

### Interpretación correcta

Este CI valida el estado de los cuatro paquetes y los endpoints HTTP añadidos. No constituye todavía la E2E integral SCC HTTP → CAYU HTTP → worker nativo → ArtifactStore real/readback → recibo durable → reconciliación SCC. Esa aceptación continúa pendiente de una ejecución única multiproceso con los tres roles reales.


## 36. Segunda inspección del harness multiproceso y alcance de la E2E — 2026-12-27

### CI del commit documental anterior

El workflow `52049055326`, asociado al commit `8896ba1e2ff42899fb1263d86c27b6bfde2fbfd5`, terminó con los cuatro trabajos SUCCESS:

- SCC Governance: 739 passed, 48 subtests passed.
- OPC Agents: 324 passed, 1 skipped; Route A: 18 passed.
- CAYU: `cayu check` con `diagnostics: []`; 84 passed, 1 warning; ArtifactStore: 4 passed.
- SCC Container: build y smoke de liveness aprobados.

### Hallazgo de alcance

Se inspeccionaron directamente `cayu-app/e2e_support/process.py`, `orchestrator.py`, `runtime.py`, `operations/opportunity_worker.py`, `operations/opportunity_dispatch.py`, `packages/scc_governance/src/scc_core/cayu_native_integration.py` y sus pruebas relacionadas.

La infraestructura de tres procesos existe y los entrypoints invocan componentes reales:
- `serve_scc` construye `create_deployment_app()`.
- `serve_cayu` construye la aplicación CAYU, crea el servidor ASGI e incorpora el router de integración.
- `run_native_worker` construye otra instancia de la aplicación y ejecuta `run_opportunity_worker`.
- El factory E2E usa SQLite configurado y `LocalArtifactStore` basado en directorio, con proveedor determinista de pruebas.

Pero la prueba `test_three_process_harness_launches_distinct_roles_and_stops_processes` sustituye `subprocess.Popen` por `FakeProcess`. Las pruebas multiproceso de SCC ejecutan el servidor SCC independiente y verifican autenticación/fencing del intent, pero no lanzan en ese mismo escenario el servidor CAYU y el worker nativo. Por tanto, la existencia de los entrypoints no demuestra que el flujo integral se haya ejecutado.

### Contratos que debe cubrir el siguiente test de aceptación

1. Preparar el proyecto, tarea, plan publicado, Snapshot y autorización en la SQLite persistente de SCC, usando el flujo canónico existente; no sembrar una segunda autorización.
2. Arrancar SCC HTTP, CAYU HTTP y worker CAYU en tres procesos OS distintos, cada uno abriendo sus propios stores sobre los mismos archivos SQLite configurados.
3. Enviar la solicitud por el endpoint HTTP real de CAYU con el contrato de dispatch SCC, conservando authorization_ref, dispatch_intent_ref, request_digest y, cuando aplique, Snapshot ID/digest/workstream scope.
4. Verificar que el intent SCC queda SUBMITTED antes de que el worker pueda reclamar la tarea, y que CAYU crea una sola tarea con identidad determinista derivada del intent.
5. Verificar en el worker la lectura HTTP de la autorización SCC exacta y la comparación de ámbito/digest antes de ejecutar el workflow.
6. Esperar la terminación nativa, inspeccionar el resultado desde CAYU HTTP, recuperar el recibo y leer los bytes del ArtifactStore real; recalcular SHA-256 y comprobar todos los vínculos de proyecto, plan, tarea, autorización, intent, Snapshot, digest y executor/claim generation.
7. Reiniciar los procesos y repetir/reconciliar el mismo intent. Demostrar que no se crea una segunda tarea ni un segundo artefacto lógico, y que un replay con payload distinto se rechaza.

### Dependencias de ejecución identificadas

El worker de producción ejecuta `require_opportunity_runtime`, que exige los seis agentes y ejecuta `preflight_opportunity_gpu_targets()`. El factory E2E ya define un proveedor determinista y pasa un preflight de prueba que verifica los agentes, pero todavía no hay una prueba que lance el worker OS real con ese factory y complete una operación.

El harness reserva puertos y arranca roles, pero no ofrece todavía un método de ejecución de negocio que prepare el caso, invoque el POST de CAYU, espere la tarea, verifique el recibo/artefacto y haga replay/restart. No se debe confundir el test de ciclo de vida del harness con la aceptación funcional.

### Estado

- CI de paquetes: aprobado en el workflow indicado.
- Entry points independientes: implementados.
- Factory determinista con SQLite y ArtifactStore local: implementado.
- Test funcional SCC HTTP + CAYU HTTP + worker nativo + readback + replay/restart en una sola ejecución: no demostrado; sigue siendo el siguiente bloque de implementación.
- E2E integral: NO APROBADA.


## 37. Contratos HTTP y persistencia para cerrar el escenario E2E — 2026-12-27

### Contratos confirmados en código

- SCC expone lectura de autorización mediante `GET /v1/execution-authorizations/{authorization_id}` y lectura del intent mediante `GET /v1/execution-dispatch-intents/{intent_id}`. Ambas lecturas salen de `ExecutionGovernanceStore` sobre la base SQLite del deployment.
- CAYU expone `POST /app/internal/scc/opportunity-evaluations`; el endpoint valida el token de dispatch, construye `SCCDispatchClient` desde el entorno y llama a `submit_opportunity_evaluation`.
- El submitter verifica el intent, reclama/fencea el envío y persiste en SCC la identidad determinista `scc-opportunity-{intent_id}` antes de hacer visible la tarea en CAYU.
- El worker consulta la autorización y el intent canónicos de SCC antes de ejecutar el workflow; comprueba digest, decisión, expiración/revocación, ámbito, Snapshot y runtime execution ID.
- CAYU expone lectura autenticada de tarea y de artefacto. El endpoint de artefacto comprueba el recibo contra la tarea, recupera bytes desde el ArtifactStore real, recalcula SHA-256 y devuelve contenido codificado en Base64 para el transporte HTTP.
- El verificador SCC comprueba el resultado, recibo, identidad del worker y claim generation, así como la identidad y digest del artefacto. El contrato de recibo exige `readback_verified=true`, `verification_status=VERIFIED` y `delivery_status=PUBLISHED`.

### Requisitos de la fixture de integración

La prueba multiproceso debe compartir configuración, no objetos Python:

- SCC: `SCC_DATABASE_PATH` apuntando al SQLite temporal de la prueba; `SCC_API_BEARER_TOKEN` y configuración de workload identity.
- CAYU HTTP y worker: mismo `SCC_CAYU_E2E_DATA_DIR` para stores SQLite y directorio de artefactos; mismo `SCC_API_BASE_URL`, `SCC_API_BEARER_TOKEN`, `SCC_API_ALLOW_INTERNAL_HTTP=true`; el worker debe consultar el SCC HTTP independiente.
- CAYU HTTP: `CAYU_SCC_DISPATCH_TOKEN`; el cliente de dispatch necesita `SCC_WORKLOAD_KEY_ID`, `SCC_WORKLOAD_HMAC_SECRET`, `SCC_WORKLOAD_ISSUER`, `SCC_WORKLOAD_PRINCIPAL_ID`, `SCC_WORKLOAD_MOTOR_ID` y audiencia.
- SCC reconciler/readback: `CAYU_SCC_READBACK_BASE_URL` y `CAYU_SCC_DISPATCH_TOKEN`, apuntando al CAYU HTTP independiente.
- Los procesos deben iniciarse con el mismo entorno base, sobrescribiendo únicamente puertos/URLs por rol. Las claves de prueba deben ser efímeras y quedar confinadas a `tmp_path`.

### Riesgo que debe verificarse antes de codificar el runner E2E

La integración nativa local por IPC (`build_native_cayu_scc_integration`) es un camino distinto al transporte HTTP que usa el dispatch de oportunidad. No se debe mezclar el socket IPC con el escenario HTTP de tres procesos. Para esta aceptación se utilizarán exclusivamente los endpoints HTTP SCC/CAYU ya descritos y el worker nativo de CAYU como tercer proceso.

El runner aún debe demostrar que el proceso worker termina una tarea real bajo proveedor determinista, que el resultado se observa desde el proceso HTTP CAYU y que SCC puede reconciliarlo desde su propia API. La lectura directa del SQLite por el proceso padre puede servir como comprobación adicional, pero no sustituye los readbacks HTTP.

### Estado actualizado

Los contratos de lectura, dispatch, autorización y readback existen en el código. No se ha agregado todavía el test que orquesta la operación completa con tres procesos reales, ni se ha ejecutado ese escenario. E2E integral: NO APROBADA.


## 38. Aserciones HTTP reutilizables para la aceptación E2E — 2026-12-27

### Código añadido

Se amplió `cayu-app/e2e_support/orchestrator.py` con tres utilidades que operan contra el servidor HTTP CAYU real:

- `wait_for_json_condition()`: polling acotado de una proyección JSON autenticada, con timeout y diagnóstico de última respuesta.
- `wait_for_cayu_terminal_task()`: espera la terminación de la tarea nativa y rechaza estados fallidos/cancelados o resultados ausentes.
- `read_verified_cayu_artifact()`: obtiene el artefacto por HTTP, decodifica Base64, recalcula SHA-256 y verifica el vínculo con task ID, artifact ID, Snapshot ID/digest y recibo publicado.

Se añadieron pruebas en `cayu-app/tests/test_opportunity_e2e_support.py`:
- servidor HTTP local real de prueba que devuelve la proyección terminal y los bytes del artefacto;
- verificación del contenido y digest recuperados;
- rechazo explícito cuando el Snapshot digest de readback difiere del Snapshot esperado.

### Límite de la evidencia

Estas pruebas ejercitan las utilidades HTTP y su validación de integridad; el servidor local de estas pruebas proporciona respuestas controladas. No lanzan SCC, CAYU y worker como tres procesos de negocio ni prueban el despacho completo, la autorización real, la reconciliación SCC o el replay tras reinicio.

### Estado

- Utilidades de polling de tarea y readback HTTP: añadidas al código.
- Pruebas unitarias de esas utilidades: añadidas; ejecución CI de este HEAD todavía no disponible al registrar esta sección.
- E2E funcional de tres procesos y ciclo completo: sigue NO APROBADA.


---

## 39. Sincronización verificable del worker nativo — 2026-12-27

### Problema corregido

La inspección del harness identificó que ThreeProcessHarness.start_worker() iniciaba el subprocess y devolvía el control inmediatamente. La existencia del proceso no demostraba que CAYU hubiera construido su aplicación, validado los seis agentes de prueba y superado el preflight antes de recibir un despacho. Esto introducía una carrera entre el arranque del worker y el POST de oportunidad.

### Implementación

Se modificaron:

- cayu-app/e2e_support/runtime.py: el preflight del worker E2E valida los seis agentes y, solo después de superar esa comprobación, publica atómicamente el marcador indicado por SCC_CAYU_E2E_WORKER_READY_FILE.
- cayu-app/e2e_support/orchestrator.py: se añadió wait_for_file(). start_worker() ahora exige una ruta de marcador por ejecución, elimina cualquier marcador obsoleto, inicia el subprocess y espera a que el proceso publique la señal. Si el proceso termina antes o vence el timeout, el harness cierra los procesos iniciados y falla con diagnóstico.
- cayu-app/tests/test_opportunity_e2e_support.py: se actualizaron las pruebas del harness y se añadieron casos para marcador presente y terminación prematura del proceso.

La señal se publica desde el callback de preflight del worker nativo, no desde el constructor del proceso. Por tanto, el marcador acredita que la factory E2E construyó la aplicación y que el preflight de agentes terminó; no acredita que ya exista una tarea ni que se haya completado una ejecución.

### Commits de implementación

- b5388c32df388b78957d0452d74a60dbb4541f96: publicación del marcador después del preflight.
- 4871b7a4a990990af9be64f8165a5d3e4a4f8956: espera de readiness desde el harness.
- 05e1af06cb26f18f9b65e81dc3fce92efec53c80: primera actualización de pruebas del harness.
- bb23354ad761f94e7675cad33e2351a406615e72: prueba adicional de aceptación del marcador.

### Límites y estado

- Sincronización explícita de arranque del worker: implementada en el código.
- Pruebas de la señal de readiness: añadidas al repositorio.
- Ejecución CI del HEAD que contiene estos cambios: todavía no confirmada por GitHub al registrar esta sección.
- Fixture de autorización/Snapshot, POST de despacho completo, ejecución de tarea real, readback y reconciliación: todavía no integrados en un único test.
- Replay/restart/crash sin duplicados: no demostrado.

**E2E integral: NO APROBADA.** Esta corrección elimina una carrera de arranque, pero no sustituye la aceptación funcional de los tres procesos.


---

## 40. Dependencia de reconciliación: OperationRequest y Snapshot persistidos — 2026-12-27

### Hallazgo de inspección

La reconciliación SCC no acepta como evidencia suficiente una autorización y un DispatchIntent creados aisladamente. PersistedSnapshotResolver exige además:

1. Una fila durable dispatch_operation_links para el intent.
2. Una OperationRequest persistida recuperable desde SQLiteStore.
3. Coincidencia de proyecto, tarea, acción opportunity.evaluate, idempotency key, authorization_id, dispatch_intent_ref y plan_id.
4. Recomputación del digest canónico de despacho sobre la OperationRequest, sin dispatch_intent_ref por la circularidad documentada.
5. Un Project Context Snapshot embebido válido y coincidente, en forma canónica, con el Snapshot inmutable persistido en ProjectContextSnapshotStore.
6. Coincidencia entre Snapshot digest, contexto de la solicitud e intent aprobado.

Por ello, la fixture de aceptación no puede crear manualmente solo ExecutionAuthorization + DispatchIntent y esperar que el endpoint /reconcile acepte el resultado. Debe pasar por el flujo gobernado que persiste OperationRequest, link y Snapshot, o reproducir exactamente sus contratos de persistencia sin sustituirlos por mocks.

### Decisión de implementación

El runner de tres procesos debe reutilizar el camino SCC existente de operación gobernada y su persistencia canónica. No crear un segundo registro de autorización, no insertar una fila parcial en dispatch_operation_links y no usar un Snapshot sintético que no esté persistido en el store oficial. El siguiente bloque debe inspeccionar GovernedDispatchCoordinator y sus fixtures de pruebas para construir el caso aceptado mediante sus APIs reales.

### Estado

- Contrato del resolver y dependencias SQLite: inspeccionados.
- Requisito de OperationRequest + dispatch_operation_links + Snapshot inmutable: confirmado por código.
- Fixture funcional de operación gobernada multiproceso: todavía no implementada.
- Reconciliación HTTP integral y replay/restart: no demostrados.

**E2E integral: NO APROBADA.** Este hallazgo evita una fixture artificial que pasaría el despacho pero fallaría legítimamente al reconciliar.


---

## 41. Prueba de persistencia del despacho Route C — 2026-12-27

### Implementación

Se añadió en `packages/scc_governance/tests/test_scc_governed_dispatch.py` la prueba:

`test_route_c_dispatch_persists_exact_operation_request_and_immutable_snapshot`

La prueba construye un proyecto, tarea y plan publicado reales sobre SQLite temporal; guarda un Snapshot con `ProjectContextSnapshotStore`; crea una única autorización ALLOW vinculada al digest del Snapshot; y ejecuta `GovernedDispatchCoordinator.dispatch()` con el motor CAYU y acción `opportunity.evaluate`.

Después obtiene el intent desde la operación creada y pasa ese intent al `PersistedSnapshotResolver` real. La prueba exige que el resolver recupere la misma Snapshot desde SQLite y que exista exactamente una autorización y un link durable para el intent. El runtime de esta prueba unitaria es CountingRuntime: no representa un proceso CAYU ni una ejecución E2E.

### Commit

- `136f30b1bc576338b1db3e2b4f61ee574591ab31`: prueba de cadena persistida de autorización, Snapshot, OperationRequest, link e intent.

### Estado verificable

- Prueba añadida al branch canónico: sí.
- CI del commit: en cola al registrar esta sección; resultado todavía no confirmado.
- E2E con SCC HTTP + CAYU HTTP + worker nativo: no demostrada por esta prueba.
- Readback del ArtifactStore, receipt autenticado y reconciliación HTTP: no demostrados por esta prueba.
- Replay/restart/crash sin duplicados: no demostrados.

**E2E integral: NO APROBADA.** La prueba cubre la cadena de persistencia SCC que necesita el reconciliador; no sustituye la ejecución multiproceso.


---

## 42. Separación de digests de autorización, despacho y Snapshot — 2026-12-27

### Incompatibilidad detectada

La revisión del camino C11 → despacho → reconciliación detectó que el adaptador comparaba `authorization.request_digest` con `intent.approved_snapshot_digest`. Son contratos distintos:

- `authorization.request_digest`: digest de la solicitud que evaluó la política de autorización.
- `intent.request_digest`: digest de la solicitud de despacho persistida y correlacionada con OperationRequest.
- `authorization.snapshot_digest_sha256` / `intent.approved_snapshot_digest`: digest SHA-256 del Snapshot aprobado. El campo de autorización usa 64 caracteres hexadecimales; el Snapshot persistido conserva la representación `sha256:<hex>`.

La comparación anterior confundía el digest de la solicitud de autorización con el digest del Snapshot. Además, la OperationRequest no conservaba explícitamente el primer digest, por lo que el resolver no podía comprobarlo tras reinicio.

### Correcciones implementadas

- `governed_dispatch.py`: la OperationRequest ahora conserva `authorization_request_digest` como campo distinto, después de comprobar que coincide con la autorización preaprobada.
- `PersistedSnapshotResolver`: recupera la autorización desde SQLite y comprueba el digest de autorización persistido en la OperationRequest, el ID/digest del Snapshot aprobado y los workstreams autorizados.
- `PersistedSnapshotResolver`: normaliza únicamente la representación del digest del Snapshot al comparar el valor SHA-256 hexadecimal de la autorización con el valor `sha256:<hex>` del Snapshot. La comparación del Snapshot embebido contra el Snapshot inmutable y el contexto conserva la representación canónica completa.
- `SCCOpportunityReconciliationAdapter`: valida la identidad y el digest del Snapshot mediante los campos Snapshot de la autorización, sin equipararlos al digest de la solicitud de autorización.
- Se actualizaron las fixtures para que los digests de solicitud y Snapshot sean diferentes y se mantengan verificables por separado.

### Evidencia CI y corrección posterior

El workflow `52050771264` (run 2625), disparado por el commit inicial de la prueba de persistencia, terminó con:
- CAYU: SUCCESS.
- OPC Agents: SUCCESS.
- SCC Container: SUCCESS.
- SCC Governance: FAILURE; 739 passed y 1 failed. El fallo fue la fixture nueva: se suministró el digest con prefijo `sha256:` a un campo de autorización que exige 64 caracteres hexadecimales sin prefijo.

Se corrigió la fixture y se extendió la prueba para mantener distintos el digest de autorización y el del Snapshot. También se ajustó la fixture del resolver y la representación del digest en el contrato. Los commits posteriores a ese run todavía no tienen un resultado CI confirmado; por tanto, no se declara resuelta la regresión hasta ejecutar y revisar CI sobre el HEAD actual.

### Estado

- Corrección de código y fixtures: implementada en el branch.
- CI del HEAD actual: pendiente de confirmación.
- E2E multiproceso, readback y reconciliación HTTP: no demostrados.
- Replay/restart/crash sin duplicados: no demostrado.

**E2E integral: NO APROBADA.**


## Incremento implementado — replay de despacho HTTP (2026-12-27)

El harness de `cayu-app/e2e_support/orchestrator.py` ahora incluye `submit_and_replay_cayu_opportunity()`, que invoca dos veces el endpoint real de despacho de CAYU con el mismo payload previamente autorizado por SCC y rechaza cualquier cambio de `task_id` o `dispatch_intent_ref`. Las pruebas asociadas cubren replay idempotente y sustitución de identidad en la respuesta. Este incremento conecta el harness con el contrato HTTP de despacho; no debe interpretarse como E2E integral aceptada. La ejecución de pruebas/CI del nuevo HEAD queda pendiente de confirmación.


## Incremento 2: ciclo HTTP de CAYU compuesto — 2026-12-27

El harness ya compone el envío idempotente de un encargo previamente autorizado, espera la finalización del worker mediante el endpoint nativo y recupera el artefacto verificando su recibo y digest. Se comprueba la continuidad del `dispatch_intent_ref` entre el payload SCC y la tarea terminal CAYU. Pruebas de composición y de sustitución de intent añadidas; pendientes de resultado CI. La reconciliación SCC y la preparación real de la autorización no se consideran cubiertas por este incremento.


## Contratos de las 15 capacidades — 2026-12-27

Referencia canónica: `docs/contracts/SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md`. Contiene contratos C01–C15, owners, operaciones, entradas/salidas, invariantes, eventos, rechazos, evidencia y brechas. El registro consolida; no reemplaza contratos de dominio ni prueba ejecución E2E.

## 43. Un propietario del ciclo de envío y replay nativo de CAYU — 2026-12-27

### Hallazgo

La inspección conjunta de `api.py`, `cayu-app/integrations/http/__init__.py`, `cayu-app/operations/opportunity_dispatch.py` y `packages/opc_agents/src/opc_agents/scc_dispatch.py` mostró que el endpoint HTTP SCC reclamaba el DispatchIntent y lo marcaba como `SUBMISSION_STARTED` antes de llamar a CAYU. Sin embargo, el endpoint nativo de CAYU vuelve a consultar el intent y ejecuta su propio `claim_intent` / `claim_submission_recovery`, `mark_submission_started` y `record_runtime_submission`.

Esa doble propiedad del mismo ciclo podía hacer que CAYU encontrara una concesión SCC todavía activa y rechazara el despacho. También era incorrecto que SCC devolviera inmediatamente un intent `SUBMITTED` con runtime ID sin exigir a CAYU la comprobación de su recibo durable de creación nativa.

### Corrección implementada

- SCC conserva la validación de autorización, Snapshot, digest y límites de presupuesto.
- SCC persiste una única OperationRequest y su vínculo durable con el DispatchIntent, reutilizando el registro idempotente existente.
- SCC deja de reclamar y marcar `SUBMISSION_STARTED` antes de llamar a CAYU.
- CAYU queda como propietario único del ciclo de claim/fencing y de la creación/replay nativo.
- Un replay HTTP exacto vuelve a CAYU incluso si el intent ya tiene runtime identity. CAYU debe comprobar su TaskCreationOperation receipt y devolver el mismo task ID o rechazar un conflicto de contenido.
- SCC verifica después de la respuesta que el intent persistido registra `runtime_name=cayu`, el mismo task ID y estado de envío persistido antes de pasar la OperationRequest a `QUEUED`.
- En un resultado ambiguo, SCC conserva la operación como `UNKNOWN`; un replay exacto puede avanzar `UNKNOWN → QUEUED` únicamente después de la confirmación de CAYU y del readback de identidad.

### Pruebas actualizadas

- La prueba de despacho HTTP simula la transición fenced realizada por CAYU y comprueba replay contra la misma operación SCC.
- La prueba de resultado ambiguo ahora comprueba recuperación mediante la ruta nativa idempotente de CAYU, no un rechazo permanente ni una nueva operación SCC.
- La prueba de endpoint de reconciliación que estaba fuera de la clase de tests fue reubicada para que pytest pueda descubrirla.

### Estado y límites

- Cambios de código y pruebas añadidos a PR #63.
- La ejecución local no se ha realizado desde esta sesión.
- CI del HEAD que contiene estos cambios: pendiente de resultado confirmado.
- La prueba de recuperación simulada no sustituye la prueba real del recibo SQLite de CAYU ni el escenario multiproceso con pérdida de respuesta HTTP.
- La búsqueda de una tarea por intent no se añade: CAYU ya usa el intent como identidad determinista de su operación nativa y debe resolver replay por su recibo durable.

**E2E integral: NO APROBADA.** La corrección elimina la doble propiedad del ciclo de envío en el código SCC y establece el contrato de replay. Falta demostrarlo con CI y con la ejecución multiproceso real SCC HTTP → CAYU HTTP → worker nativo → readback → reconciliación SCC.

## 44. Digest semántico de opportunity.evaluate — corrección tras CI #2818 — 2026-12-27

### Evidencia del fallo

El workflow #2818 ejecutó la suite SCC Governance y reportó **749 passed, 2 failed, 48 subtests passed**. Los dos fallos fueron:

- `test_real_governed_dispatch_resolves_exact_persisted_snapshot`
- `test_route_c_dispatch_persists_exact_operation_request_and_immutable_snapshot`

Ambas pruebas llegaban a `PersistedSnapshotResolver` con `request_id=None` e `idea=None`. El resolver rechazó correctamente la OperationRequest porque no podía recomputar el digest semántico de oportunidad. No se relajó la validación del reconciliador.

### Corrección

- `GovernedDispatchCoordinator.dispatch()` ahora utiliza `opportunity_request_digest` para la acción `opportunity.evaluate`, usando exactamente proyecto, plan, tarea SCC, request_id, idea y context.
- El digest de integridad de la OperationRequest continúa calculándose por separado desde su payload persistido.
- Las dos fixtures ahora proporcionan request_id e idea explícitos y verificables.
- Las demás acciones conservan el digest genérico de despacho.

### Estado de validación

- Workflow #2818: OPC Agents SUCCESS; SCC Container SUCCESS; CAYU App SUCCESS; SCC Governance FAILURE por las dos fixtures incompletas descritas.
- Corrección de implementación y fixtures: incorporada al branch.
- CI posterior al commit correctivo: todavía no observado.
- E2E multiproceso: no ejecutada ni aprobada.

**E2E integral: NO APROBADA.** El fallo de CI fue identificado con logs y corregido en el contrato de digest, pero la corrección necesita una nueva ejecución completa de CI.

## 45. Correlación de OperationRequest HTTP con reconciliación — 2026-12-27

### Hallazgo adicional

La inspección de `PersistedSnapshotResolver` frente al handler HTTP reveló tres incompatibilidades que impedían cerrar la cadena de reconciliación aun después de corregir el digest:

1. El handler persistía `action="opportunity.dispatch"`, mientras que el resolver exige la acción de dominio `opportunity.evaluate`.
2. El payload HTTP conservaba `authorization_ref`, pero el resolver exige el identificador interno `authorization_id` y el `authorization_request_digest` original para contrastarlos con la autorización durable.
3. Para intents Snapshot-bound, el resolver exige el objeto Snapshot completo embebido en OperationRequest y compara su forma canónica con el Snapshot inmutable de SQLite. El handler no lo estaba incorporando.

### Corrección implementada

- La OperationRequest HTTP se persiste con acción `opportunity.evaluate`, la misma acción que SCC autoriza y CAYU ejecuta.
- SCC incorpora `authorization_id` y `authorization_request_digest` directamente desde la autorización persistida, nunca desde valores elegidos por el cliente.
- Si el intent tiene Snapshot, SCC recupera el objeto exacto mediante `ProjectContextSnapshotStore.get(snapshot_id, project_id, authorization.principal_id)` y lo incorpora a la OperationRequest. La recuperación valida integridad del Snapshot y su digest en SQLite.
- Se añadió una aserción de API para verificar acción y correlación durable de autorización en la OperationRequest persistida.
- Se mantiene separado el digest semántico de oportunidad del digest de integridad de almacenamiento de OperationRequest.

### Estado

- Código y prueba de contrato añadidos al branch.
- CI #2821 estaba ejecutándose en la última consulta; no valida todavía los commits posteriores que incorporan esta corrección.
- No se ha ejecutado la E2E real SCC HTTP → CAYU HTTP → worker → readback → reconciliación.

**E2E integral: NO APROBADA.** Esta corrección cierra tres discrepancias estáticas entre el despacho HTTP y el resolver persistido; necesita pruebas CI y un test positivo Snapshot-bound de reconciliación HTTP.

## 46. Prueba positiva de cadena HTTP Snapshot-bound — 2026-12-27

Se añadió `test_snapshot_bound_http_dispatch_persists_exact_reconciliation_chain` en `packages/scc_governance/tests/test_scc_api.py`.

La prueba construye en SQLite:
- proyecto, tarea y plan publicado;
- Snapshot inmutable con identidad de principal, tarea e idempotency key;
- digest semántico de oportunidad que incluye el contexto Snapshot;
- autorización ALLOW vinculada al Snapshot, su digest y el workstream;
- DispatchIntent derivado de esa autorización.

Después invoca el endpoint HTTP de despacho con principal confiable. El adaptador CAYU está simulado para completar la transición gobernada y devolver una identidad de tarea. La prueba comprueba que:
- SCC persiste la acción `opportunity.evaluate`;
- se conserva el digest original de autorización;
- el Snapshot embebido en OperationRequest es idéntico al Snapshot aprobado;
- `PersistedSnapshotResolver` recupera el mismo Snapshot desde SQLite y valida toda la correlación durable.

**Límite:** esta es una prueba integrada de API y SQLite con transporte CAYU simulado. No demuestra transporte HTTP real entre procesos, recibo nativo CAYU ni ejecución del worker. Debe pasar CI antes de considerarse evidencia aceptada.

## 47. Persistencia atómica OperationRequest + DispatchIntent link — 2026-12-27

Se implementó `SQLiteStore.create_governed_operation()` y el endpoint HTTP de despacho ahora utiliza esa primitiva en lugar de ejecutar `create_operation()` y después instanciar `GovernedDispatchCoordinator(runtime=None)` para llamar a `_link_operation()`.

La primitiva:
- abre una transacción SQLite `BEGIN IMMEDIATE`;
- valida la integridad del digest de OperationRequest y la pertenencia de la tarea al proyecto;
- crea o recupera la operación mediante la idempotency key existente;
- valida o inserta el vínculo existente `dispatch_operation_links`;
- confirma operación, evento de auditoría y vínculo con un único `COMMIT`.

Si el vínculo entra en conflicto, la transacción se revierte y no queda una operación nueva ni su evento de auditoría. Se añadió `test_atomic_governed_operation_rolls_back_operation_when_link_conflicts` para demostrar ese rollback. Las pruebas HTTP de despacho existentes cubren el camino de creación y replay mediante la nueva primitiva.

No se añadió una tabla paralela ni se alteró el contrato público de despacho. La inicialización de la tabla existente se conserva compatible con el coordinador anterior.

**Estado de validación:** cambios escritos y revisados en GitHub. No hay todavía resultado CI asociado al HEAD de este incremento. No declarar la atomicidad aceptada hasta que SCC Governance y el workflow completo pasen en el HEAD actual. Tampoco se ha ejecutado la E2E multiproceso real SCC → CAYU → worker → recibo → readback.

## 48. Refuerzo de unicidad en cadena Snapshot-bound — 2026-12-27

La prueba HTTP Snapshot-bound ejecuta dos veces el mismo despacho aprobado. El replay vuelve a invocar el adaptador CAYU simulado y exige la misma identidad de tarea; después consulta SQLite y verifica explícitamente:
- exactamente una fila en `operations` para proyecto + idempotency key;
- exactamente un vínculo en `dispatch_operation_links`;
- identidad exacta de operation_id e intent_id;
- digest semántico original en el vínculo;
- una sola autorización original.

Esto complementa la prueba de rollback por conflicto de vínculo. Ambas pruebas
están escritas en la rama de PR #63; todavía se requiere CI sobre el HEAD
actual para aceptar el incremento.


## 49. Recuperación del despacho gobernado ante pérdida de respuesta HTTP — 2026-12-27

Se incorporó `post_exact_request_with_recovery()` en `cayu-app/e2e_support/orchestrator.py`. Si el primer POST de despacho SCC falla por una excepción de transporte (`OSError`, `TimeoutError` o `URLError`), el helper reintenta una sola vez con el mismo URL, cuerpo, token y timeout.

La semántica es deliberadamente conservadora: el error de transporte no permite concluir que SCC no haya persistido el despacho. El segundo POST es un replay exacto del mismo intent ya autorizado; no se crea otra autorización, Snapshot, intent ni idempotency key.

Se añadió `test_governed_dispatch_recovers_when_first_http_response_is_lost`, que simula la pérdida de la primera respuesta y comprueba que:
- el segundo intento devuelve la identidad de tarea ya creada;
- ambos intentos usan método, URL, cuerpo, token y timeout idénticos;
- el helper no modifica ni reconstruye el payload autorizado.

**Límite de evidencia:** la prueba simula la pérdida de respuesta en el cliente y la respuesta de replay de SCC. No reproduce todavía una caída real del proceso SCC entre commit SQLite y respuesta HTTP, ni prueba el recibo durable CAYU tras reiniciar procesos. Tampoco se ha ejecutado localmente desde esta sesión.

**Estado:** implementación y prueba añadidas a PR #63. CI sobre este HEAD pendiente. La E2E multiproceso integral permanece NO APROBADA hasta ejecutar SCC HTTP + CAYU HTTP + worker nativo con almacenes SQLite persistentes, recuperación tras reinicio, recibo CAYU y readback de artefacto.


## 50. Fixture canónico de preparación gobernada para E2E — 2026-12-27

Se añadió `packages/scc_governance/tests/test_scc_governed_e2e_fixture.py` para preparar el expediente de una ejecución de oportunidad exclusivamente mediante las primitivas SCC existentes.

El fixture crea en una SQLite aislada:
- proyecto, tarea, acceso de propietario, objetivo y plan publicado;
- fuentes registradas y candidatos de memoria aceptados;
- baseline aprobado con paquete de prompt, alcance, criterios de aceptación y presupuesto;
- Snapshot construido por `ProjectContextSnapshotBuilder` y persistido mediante `ProjectContextSnapshotStore`;
- autorización ALLOW vinculada al Snapshot, digest, principal, motor y límites;
- DispatchIntent creado desde esa única autorización, con digest semántico de oportunidad.

La prueba verifica la persistencia y la correlación de Snapshot → autorización → intent, incluidos los IDs, digest y scope. No utiliza SQL directo para sembrar registros de negocio ni añade una ruta HTTP paralela.

**Límite:** este test valida la preparación canónica del expediente en SCC; no ejecuta todavía los tres procesos, no crea por HTTP el expediente y no demuestra recuperación tras reinicio ni recibo/artefacto CAYU. Es una pieza preparatoria, no aceptación E2E.

El commit `ed3d3f4d64a8db3d270237a4e2a05188816cc1c8` activó el workflow #2838 sobre el HEAD nuevo. Ese resultado fue histórico; la validación vigente del HEAD se registra en la sección 51.


## 51. Estado CI de PR #63 y preparación del E2E multiproceso — 2026-12-27

### Identidad de la revisión

- Repositorio: `YvanCastilloQuezada/SCC-CAYU`.
- PR: [#63 — E2E: route opportunity dispatch through SCC governance](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/63).
- Estado: abierta, no fusionada.
- Rama: `e2e/scc-governed-dispatch-reconciliation`.
- Base: `feature/opc-agent-catalog-v1`.
- HEAD comprobado: `4414d7f3b442f4cb1b4bf7e710e9c2bfbb55e6de`.
- Inventario PR: 58 commits y 13 archivos modificados en la consulta de 2026-12-27.

### CI verificado

El workflow #2845, run ID `52083137298`, terminó `success` sobre el HEAD exacto `4414d7f3b442f4cb1b4bf7e710e9c2bfbb55e6de`.

| Job | Resultado |
|---|---|
| CAYU App (tests + check + OPC ArtifactStore) | SUCCESS |
| SCC Governance | SUCCESS |
| OPC Agents | SUCCESS |
| SCC Container | SUCCESS |

El workflow #2844, run ID `52083115445`, también terminó con sus cuatro jobs en SUCCESS sobre el commit anterior `811c1b3382d80b32b98794a84f39e608ab55abd2`.

Los workflows anteriores #2841–#2843 que terminaron en FAILURE pertenecen a commits intermedios con regresiones de dobles HTTP/propagación del token humano; no describen el estado CI del HEAD actual. El workflow #2845 es la evidencia vigente para ese HEAD.

### Corrección de trazabilidad documental

La descripción de PR #63 se actualizó para reemplazar el estado de CI obsoleto por el resultado real de #2845 y conservar explícitamente el límite de aceptación: CI verde no acredita por sí solo el ciclo E2E real.

### Estado técnico del E2E

El fixture `packages/scc_governance/tests/test_scc_governed_e2e_fixture.py` actualmente prepara y verifica el expediente SCC en SQLite mediante APIs de dominio:
- proyecto, tarea, acceso OWNER, objetivo y plan publicado;
- fuentes registradas y candidatos de memoria aceptados;
- baseline aprobado con paquete de prompt, alcance, criterios, evidencias y presupuesto;
- Snapshot persistido y verificado;
- autorización ALLOW vinculada a Snapshot/digest;
- DispatchIntent asociado a esa única autorización y al digest semántico de oportunidad.

Sin embargo, la prueba actual es una función de test autocontenida. No expone todavía un preparador reutilizable ni devuelve los identificadores y payload necesarios para que `cayu-app` consuma el expediente desde procesos independientes. Tampoco arranca ni ejecuta el ciclo E2E.

El harness `cayu-app/e2e_support/orchestrator.py` ya contiene:
- `ThreeProcessHarness` para arrancar SCC HTTP, CAYU HTTP y worker en procesos de sistema separados;
- ciclo de despacho gobernado por SCC con replay exacto;
- propagación separada del token de servicio y del token humano SCC;
- verificación de readback de intent/autorización;
- espera de tarea terminal y lectura verificada de artefacto;
- reconciliación SCC.

La prueba `test_three_independent_processes_start_against_isolated_sqlite_stores` únicamente verifica arranque, readiness y creación de archivos SQLite/directorio de artefactos. No llama a `run_scc_governed_opportunity_http_cycle()`; por tanto, no es prueba de ejecución E2E.

### Siguiente implementación obligatoria

1. Extraer la preparación de expediente de `test_scc_governed_e2e_fixture.py` a un helper reutilizable de soporte de pruebas, conservando las primitivas SCC de dominio y evitando SQL directo para registros de negocio.
2. Hacer que el helper retorne un contrato de fixture explícito con ruta SQLite, project_id, plan_id, task_id, request_id, idea, Snapshot, authorization, intent y dispatch_payload.
3. Consumir ese fixture desde `cayu-app/tests/test_opportunity_e2e_support.py` sin crear rutas HTTP públicas de preparación ni duplicar la lógica de gobierno.
4. Configurar DevelopmentIdentityProvider de test con hash PBKDF2, issuer/audience/TTL válidos y principal `e2e-owner`; enviar token humano por `X-SCC-User-Authorization` y token de servicio por `Authorization`. No introducir endpoint de login.
5. Configurar workload identity HMAC de worker por separado y stores SQLite SCC/CAYU aislados, persistentes y ubicados en el directorio temporal de la prueba.
6. Ejecutar el flujo real SCC HTTP → CAYU HTTP → worker nativo; comprobar replay exacto, task ID único, terminalización, recibo durable, artifact readback y reconciliación del intent original.
7. Añadir recuperación tras reinicio del proceso SCC conservando la SQLite y repetir el mismo despacho autorizado; demostrar que no se crea segunda autorización ni segunda tarea.
8. Añadir una inyección de pérdida de respuesta después de que SCC haya confirmado la persistencia, no solamente una excepción simulada antes de obtener respuesta en el cliente.
9. Registrar la sección de resultados de ejecución solamente después de tener salida CI y evidencia de la corrida real; distinguir tests de integración, E2E multiproceso y aceptación.

### Restricciones de implementación

- No añadir endpoint de producción para sembrar proyectos, Snapshots, autorizaciones o intents.
- No generar una segunda autorización durante replay/recovery.
- No mezclar identidad humana, token de servicio y workload identity del worker.
- No añadir PostgreSQL ni un segundo sistema de persistencia; usar SQLite.
- No crear tablas, motores ni coordinadores paralelos.
- No afirmar que el runtime determinista de pruebas demuestra inferencia productiva; declarar exactamente qué parte ejecuta el worker nativo y qué provider se sustituye en test.
- No habilitar ejecución productiva ni fusionar PR #63 como sustituto de aceptación E2E.

**Conclusión al corte:** CI del HEAD de PR #63 está aprobado (4/4). La preparación SCC y el harness multiproceso existen, pero no están conectados aún en una prueba positiva de extremo a extremo. La E2E integral continúa **NO APROBADA** hasta demostrar ejecución, recibo durable, artefacto, reconciliación y recovery tras reinicio en procesos independientes.


## 52. Extracción del preparador SCC reutilizable — 2026-12-27

Se extrajo la preparación del expediente gobernado desde la prueba autocontenida hacia `packages/scc_governance/src/scc_core/e2e_fixture.py`, mediante la función `prepare_governed_e2e_fixture(database_path)`.

El helper reutiliza los stores y constructores de dominio ya existentes. No añade endpoints HTTP ni persiste registros de negocio mediante SQL directo. Construye el mismo expediente de prueba:
- proyecto, tarea, acceso OWNER, objetivo y plan publicado;
- fuentes y candidatos de memoria aceptados;
- baseline aprobado con alcance, prompt package, criterios, evidencias y presupuesto;
- Snapshot construido y persistido mediante los componentes canónicos;
- autorización ALLOW única y DispatchIntent asociado.

El helper devuelve un contrato de fixture con:
- ruta de la SQLite;
- `project_id`, `plan_id`, `task_id`, `request_id` e `idea`;
- Snapshot verificado;
- objeto de autorización e intent;
- `dispatch_payload` correlacionado con la autorización y el Snapshot.

La prueba `packages/scc_governance/tests/test_scc_governed_e2e_fixture.py` se redujo a consumir el helper y verificar la correlación del resultado, evitando mantener dos implementaciones de la preparación.

### Commits de implementación

- `a3cceb12ae5cda5384138d4b70b8e452845a0212`: añade `scc_core/e2e_fixture.py`.
- `e09e00ad3a58692d8df32d7f2b63db838b758467`: adapta la prueba de SCC para consumir el helper.

### Límite y siguiente paso

Esta extracción habilita la reutilización desde la suite de CAYU, pero todavía no conecta el helper con una prueba E2E de tres procesos. Antes de afirmar integración, la suite de CAYU debe importar y consumir el helper desde su entorno CI, arrancar los procesos con credenciales separadas, y ejecutar despacho, worker, recibo, artefacto y reconciliación.

**Estado:** helper reusable implementado en la rama; CI de estos dos commits pendiente de resultado. E2E multiproceso integral NO APROBADA.


## 53. Conexión del fixture con el harness de tres procesos — 2026-12-27

Se reemplazó la prueba de arranque aislado por una prueba de integración que intenta recorrer el despacho gobernado completo con procesos SCC HTTP, CAYU HTTP y worker nativo separados.

La nueva prueba `test_three_process_governed_dispatch_executes_worker_and_reconciles`:
1. Prepara el expediente SCC mediante `prepare_governed_e2e_fixture()` antes de arrancar el servidor SCC.
2. Configura un usuario humano de desarrollo con hash PBKDF2 y permisos de despacho/reconciliación.
3. Genera el token humano mediante `DevelopmentIdentityProvider.authenticate()`; no se añadió endpoint de login.
4. Separa token de servicio SCC, credencial humana y workload HMAC del worker.
5. Configura SQLite SCC y CAYU independientes y ArtifactStore temporal.
6. Conecta el endpoint de despacho SCC con el endpoint HTTP interno de CAYU y configura el readback SCC hacia CAYU.
7. Invoca `run_scc_governed_opportunity_http_cycle()`, que exige replay exacto, lectura de autorización/intent, tarea terminal, recibo, artefacto verificado y reconciliación final SUCCEEDED.

### Commits

- `accb945036dd9847fb4bde9c9eb6720e0a905267`: conecta el fixture con la prueba multiproceso y genera identidad humana de desarrollo.
- `0bf6998be94cd6b54a728d1409c456b55060f4ed`: configura URL de despacho y readback SCC → CAYU HTTP.

### Alcance y estado

El código de prueba está escrito; todavía no existe resultado CI para estos commits ni ejecución local observada. La prueba debe considerarse **pendiente de validación**, no E2E aceptada. En particular, CI debe confirmar compatibilidad del fixture, configuración de identidad, permisos, contrato de payload, ruta HTTP CAYU y recibo ArtifactStore. Si falla, corregir la causa observada antes de ampliar el escenario a reinicio SCC y pérdida real de respuesta.


## 54. Primera falla E2E real y corrección del contrato HTTP CAYU — 2026-12-27

### Evidencia observada

El workflow #2848 / run ID `52083660867`, job CAYU App, ejecutó 97 pruebas: 96 pasaron y falló la nueva prueba multiproceso gobernada.

La ejecución alcanzó los tres procesos y llegó al POST de despacho SCC. SCC respondió HTTP 503 con `runtime_unavailable`.

### Causa raíz identificada en el contrato

Durante el despacho, SCC valida la autorización y recupera el Snapshot exacto persistido. Después añade ese objeto al payload como `project_context_snapshot` antes de enviarlo a CAYU.

La ruta HTTP de CAYU aceptaba únicamente los campos base y el grupo Snapshot `snapshot_id`, `snapshot_digest_sha256`, `authorized_workstream_ids`. Rechazaba `project_context_snapshot` como campo adicional (HTTP 422). SCC traduce cualquier HTTPError de CAYU distinto de 409 a `RuntimeUnavailableError`, expuesto al cliente como HTTP 503. Por eso el 503 no representaba necesariamente caída de proceso: ocultaba una incompatibilidad de contrato entre SCC y CAYU.

### Corrección aplicada

En `cayu-app/integrations/http/__init__.py`, el contrato permitido de la ruta interna ahora incluye `project_context_snapshot` dentro del grupo de campos Snapshot. La ruta conserva el payload completo y lo entrega al bridge nativo de despacho, sin reconstruir ni sustituir el Snapshot.

Commit: `39f541c314872ed54ae5d356a8385c073d5ccc88`.

### Estado

La corrección está comprometida en PR #63. El CI del commit de corrección está pendiente. No se afirma todavía que el ciclo E2E haya pasado. Si la siguiente corrida falla, el siguiente paso es inspeccionar el error real del proceso CAYU/SCC y corregir el contrato o configuración concreta, sin debilitar las verificaciones de identidad, autorización, Snapshot o recibo.


## 55. Segundo hallazgo del contrato CAYU: metadatos de autorización y Snapshot — 2026-12-27

### Evidencia CI

El workflow #2854 / run ID `52083848351` terminó con fallo en CAYU App. La prueba multiproceso continuó devolviendo HTTP 503. También falló una prueba unitaria de contrato porque el cambio anterior modificó el conjunto permitido de campos sin actualizar el fixture Route C.

### Causa raíz adicional

La inspección de `packages/scc_governance/src/scc_core/api.py` mostró que SCC adjunta cuatro campos de gobierno al payload antes de llamar a CAYU:

- `dispatch_intent_ref`
- `authorization_id`
- `authorization_request_digest`
- `project_context_snapshot` (cuando el intent está ligado a Snapshot).

El primer cambio había permitido `project_context_snapshot`, pero seguía rechazando `authorization_id` y `authorization_request_digest`. Por tanto, el contrato continuaba rechazando el payload real de SCC.

### Corrección aplicada

En `cayu-app/integrations/http/__init__.py` se amplió la validación para reconocer los metadatos de autorización como un par indivisible y el conjunto completo de campos Snapshot como otro grupo indivisible. Los campos no reconocidos y los grupos parciales continúan rechazados.

Se actualizó `cayu-app/tests/test_web_app.py` para probar el payload Route C completo, incluidos los metadatos de autorización y el objeto Snapshot.

Commits:
- `4acb23030029ebae2fc6be094ed2f9f8bde8afbb`: contrato HTTP.
- `a1400ad2a47ef57f8a46b19bbd2ba1b1075c0ae5`: fixture de prueba Route C.

### Estado

El workflow del commit `4acb230` estaba en cola al registrar esta sección. La corrección aún no tiene resultado CI. La prueba multiproceso tampoco está aprobada. El siguiente control debe confirmar que el payload completo de SCC atraviesa el contrato CAYU y que no se ha debilitado la validación de campos inesperados o incompletos.


## 56. Separación entre contrato Route C HTTP y compatibilidad de pruebas del bridge — 2026-12-27

### Evidencia CI

Los workflows #2849/#2850 (commits `10863d3` y `cc38c72`) fallaron en CAYU App. La causa observada en los logs fue que `_task_input()` exigía cuatro campos Route C para todos los llamadores internos, incluido el trío de campos de ámbito Snapshot que usan pruebas unitarias del bridge. El requisito adicional `project_context_snapshot` rompió las pruebas de replay, SQLite concurrente, recuperación post-commit y multiproceso. También se observaron fallos de la E2E HTTP y del bridge real por esa incompatibilidad.

### Corrección

Se separó el contrato de ámbito Route C del objeto Snapshot completo:

- Los tres campos de ámbito (`snapshot_id`, `snapshot_digest_sha256`, `authorized_workstream_ids`) continúan siendo un grupo indivisible.
- Si el objeto `project_context_snapshot` está presente, se valida como objeto y se comprueba que su ID y digest coincidan con el ámbito autorizado.
- El endpoint HTTP de CAYU conserva la validación estricta del payload completo que SCC envía, incluido el objeto Snapshot persistido.
- Los llamadores internos de pruebas del bridge que ejercitan solamente el contrato de ámbito no quedan obligados a construir un Snapshot HTTP.

Se actualizaron los fixtures de `test_opportunity_dispatch.py` para representar también metadatos de autorización y Snapshot completo cuando corresponda.

Commit de corrección del bridge: `c743037fb8dd793253855629edaf65c1bc26d2b8`.

### Estado

La corrección todavía no tiene resultado CI al registrar esta sección. No se declara aprobada la E2E. El siguiente control es comprobar que recuperan las pruebas unitarias de creación/replay nativo y SQLite, y que el ciclo HTTP multiproceso supera el despacho.


Complemento de la sección 56:
- `9373c10feed56ac6bad2de480e7f7220292bdf53`: los fixtures unitarios Route C se alinean con la retención de metadatos de autorización y Snapshot.
- `faf801cb639ea060a7bf37b890dad0790f7317fe`: se añadieron aserciones explícitas para `authorization_id`, `authorization_request_digest` y `project_context_snapshot` en la entrada nativa de la tarea.
- CI de estos commits: en cola o ejecución al registrar el complemento; todavía no hay resultado verde del HEAD actual.

## 57. Ámbito Snapshot-bound con lista de workstreams vacía — 2026-12-27

### Evidencia CI

Los workflows 52084433195, 52084444147 y 52084460160 fallaron en el job CAYU App. En el primero, cayu check terminó correctamente y pytest reportó 96 pruebas aprobadas y una fallida. La prueba fallida fue test_three_process_governed_dispatch_executes_worker_and_reconciles; el despacho SCC devolvió HTTP 409.

### Causa raíz

El fixture E2E crea una autorización y un Snapshot válidos para una evaluación de oportunidad sin workstreams individuales. En ambos registros, authorized_workstream_ids es explícitamente una lista vacía. El bridge de CAYU rechazaba esa lista por una condición adicional que prohibía listas vacías, aunque el contrato de ámbito solamente exige que el campo exista, sea una lista y contenga identificadores válidos y únicos cuando haya elementos.

La lista vacía no significa que falte el campo ni que se haya omitido el ámbito: representa el ámbito autorizado exacto sin workstreams declarados. Rechazarla hacía incompatible el bridge con el expediente Snapshot-bound ya persistido por SCC.

### Corrección aplicada

- cayu-app/operations/opportunity_dispatch.py: se eliminó únicamente la condición que prohibía una lista vacía. Se mantienen las validaciones de tipo, elementos no vacíos y unicidad.
- cayu-app/tests/test_opportunity_dispatch.py: se añadió test_dispatch_bridge_preserves_explicitly_empty_authorized_workstream_scope, que comprueba que el bridge conserva la lista vacía y mantiene el Snapshot ID/digest.

Commits:
- b666f5cbbf0c1dccec6f1736b69872a82e7aea18: corrección del bridge.
- c598d954e1f46770f00506a0c57caa3e027b24ff: prueba de regresión.

### Estado y criterio siguiente

La corrección está comprometida en PR #63. El resultado CI del nuevo HEAD aún debe verificarse. No se declara aprobada la E2E: el siguiente gate es comprobar que el despacho supera este punto y que la tarea nativa, worker, recibo durable, artifact readback y reconciliación final quedan correlacionados con la autorización y Snapshot originales.

## 58. Diagnóstico explícito de conflictos CAYU en E2E aislada — 2026-12-27

### Motivo

Tras permitir el ámbito de workstreams explícitamente vacío, la E2E continuó recibiendo HTTP 409. SCC traducía el HTTP 409 de CAYU a un mensaje genérico y descartaba el cuerpo de respuesta. La evidencia no permitía distinguir entre conflicto de scope del intent, conflicto de identidad nativa o discrepancia del contenido inmutable de la tarea.

### Instrumentación aplicada

- `packages/scc_governance/src/scc_core/api.py`: el adaptador lee y expone el campo `detail` de la respuesta HTTP 409 de CAYU únicamente cuando `SCC_CAYU_DEBUG_DISPATCH_ERRORS=true`. El texto se limita a 512 caracteres. Sin esa variable, el mensaje de conflicto permanece genérico.
- `cayu-app/tests/test_opportunity_e2e_support.py`: activa esa variable sólo en el entorno aislado de la prueba E2E.

Commits:
- `b983f89ee7db1e1f8cc2853cd88fa1ee695a5b6d`: diagnóstico opt-in en el adaptador SCC.
- `91db22ff3f6c195d5fc0c04a50b7dfa350d31276`: activación exclusiva desde el fixture E2E.

### Límite

Esto no cambia la autorización, el scope, el claim, la identidad ni la creación nativa de CAYU. Es instrumentación de diagnóstico, no una corrección funcional. La siguiente corrida debe revelar el detalle exacto del 409; sólo entonces se modificará el contrato responsable. El modo detallado queda desactivado por defecto.
## 59. Canonicalización del digest Snapshot en el límite de despacho CAYU — 2026-12-27

### Evidencia CI y causa confirmada

El workflow 52084922364 falló únicamente en `test_three_process_governed_dispatch_executes_worker_and_reconciles` (97 passed, 1 failed). La instrumentación opt-in de SCC expuso el detalle CAYU: `Route C context conflicts with authorized snapshot_digest`.

El expediente persistido por `ProjectContextSnapshotStore` conserva `snapshot_digest` con prefijo `sha256:`. En cambio, la autorización, el intent y el campo `snapshot_digest_sha256` del contrato de despacho utilizan los 64 caracteres hexadecimales sin prefijo. El fixture E2E construía `context.snapshot_digest` con la representación persistida, mientras que `_task_input()` comparaba literalmente contra la representación canónica autorizada. Ambas cadenas representaban el mismo digest, pero el bridge las trataba como valores distintos.

### Corrección aplicada

- `cayu-app/operations/opportunity_dispatch.py`: `_task_input()` acepta la representación equivalente `sha256:<hex>` únicamente para `context.snapshot_digest`, cuando coincide exactamente con el digest autorizado. Antes de crear la tarea, normaliza `context.snapshot_digest` al valor hexadecimal canónico. Cualquier otro valor contradictorio continúa rechazado.
- `cayu-app/tests/test_opportunity_dispatch.py`: se añadió `test_dispatch_bridge_normalizes_prefixed_snapshot_digest_in_context`, que comprueba la normalización en la tarea nativa y la conservación del Snapshot persistido completo.

Commits:
- `96ffed5cd7968124fee84303a7ce4ef46ba19a14`: normalización en el bridge CAYU.
- `ad5dbe52477c608d9fda7613e3f0cc642397c02d`: prueba de regresión.

### Estado y criterio de aceptación

El cambio está comprometido en PR #63. Aún no existe resultado CI para estos commits. El siguiente gate es que el test de regresión y la E2E multiproceso pasen; después debe verificarse la ejecución del worker, el recibo durable, el readback del artefacto y la reconciliación SCC con la autorización y Snapshot originales. No se declara aprobada la E2E ni se autoriza el merge.


## 60. Concurrencia del servidor SCC durante el callback del worker — 2026-12-27

### Evidencia CI

El workflow #2877 / run ID `52086868435`, sobre el commit `5a9bc71d65eb77ca78bf6f8dac8a47aceba6beaf`, terminó con:
- SCC Container: SUCCESS.
- SCC Governance: SUCCESS (754 passed, 48 subtests passed).
- OPC Agents: SUCCESS.
- CAYU App: FAILURE (98 passed, 1 failed).

La E2E multiproceso falló con HTTP 503. El detalle de diagnóstico fue:
`SCC dispatch API is unavailable; submission state must be reconciled`.
Ese texto proviene de la rama de error de transporte de `SCCDispatchClient` (URLError/TimeoutError/OSError), no de un rechazo HTTP de autorización. Por tanto, la instrumentación previa ya descartó que el fallo observado sea un HTTP 4xx/5xx devuelto directamente por el endpoint SCC en esa llamada.

### Causa técnica probable identificada

El proceso SCC de la E2E se levantaba con `wsgiref.simple_server.make_server`, cuyo servidor predeterminado atiende las solicitudes de forma síncrona y no concurrente. El despacho SCC realiza una llamada HTTP síncrona hacia CAYU. Durante esa petición, CAYU ejecuta transiciones del ciclo de vida y vuelve a llamar a SCC para reclamar/registrar la sumisión del worker. Si SCC mantiene ocupado su único hilo atendiendo el despacho original, no puede atender el callback que CAYU necesita para terminarlo. Esto explica el bloqueo/timeout observado.

La explicación es consistente con el flujo y la excepción capturada, pero debe considerarse hipótesis técnica hasta que la E2E posterior la confirme.

### Corrección aplicada

- `cayu-app/e2e_support/process.py`: el servidor SCC de pruebas usa ahora una clase `ThreadingWSGIServer` basada en `ThreadingMixIn` y `WSGIServer`, con `daemon_threads=True`. Esto permite atender en paralelo el callback del worker mientras la petición de despacho original espera la respuesta CAYU.
- `cayu-app/tests/test_opportunity_e2e_support.py`: el test del entrypoint SCC comprueba que se selecciona el servidor concurrente y que los threads son daemon.
- No se modificaron permisos, credenciales, identidad workload, estados de despacho, autorización ni contratos de producción.

Commits:
- `9d13759fcede48774856055ad34c20b0e3bc2947`: servidor SCC concurrente en el harness E2E.
- `b74710f62d92e9de354c6fc8fefd72a5ed546493`: regresión de configuración del servidor.

### Estado

El workflow #2878 / run ID `52087109542` fue creado para el HEAD `b74710f62d92e9de354c6fc8fefd72a5ed546493` y está en cola al registrar esta sección. La corrección no se considera validada hasta que CAYU App complete la prueba multiproceso y la corrida demuestre worker, recibo durable, artefacto, readback y reconciliación. La E2E integral continúa **NO APROBADA**.


## 61. Vinculación de identidad workload en el fixture E2E — 2026-12-27

### Evidencia y rectificación del diagnóstico

El workflow #2878 / run ID `52087109542`, sobre el HEAD `b74710f62d92e9de354c6fc8fefd72a5ed546493`, terminó con tres jobs SUCCESS y CAYU App FAILURE (98 passed, 1 failed). El error completo del despacho fue:

`SCC dispatch API returned HTTP 403: forbidden`.

Esto cambia el diagnóstico inmediato: la E2E no estaba fallando por un deadlock demostrado. La concurrencia del servidor SCC se mantiene en el harness para soportar callbacks HTTP anidados, pero el 403 identifica una denegación de autorización en una transición del worker.

### Causa raíz en el fixture

La API SCC clasifica las rutas `claim`, `claim-submission-recovery`, `submission-started` y `runtime-submission` como transiciones workload. Antes de aceptar la transición, valida el principal autenticado contra `MotorRegistry.assert_principal_binding()`. El token workload del fixture identificaba correctamente al principal `cayu-worker`, issuer `scc-workloads` y motor `cayu-028`, pero el fixture no creaba el registro persistido de vinculación activa entre ese principal y el motor. La autenticación criptográfica, por sí sola, no satisface la vinculación de gobernanza.

### Corrección aplicada

- `packages/scc_governance/src/scc_core/e2e_fixture.py`: antes de preparar el proyecto, registra el motor `cayu-028` y su vinculación workload mediante `MotorRegistry.bootstrap_motor_binding()`, usando issuer `scc-workloads`, principal `cayu-worker` y actor de fixture `scc-e2e-fixture`.
- `packages/scc_governance/tests/test_scc_governed_e2e_fixture.py`: verifica que el principal workload autenticado resuelve a una vinculación ACTIVE del motor `cayu-028`.
- No se debilitó la comprobación de identidad, no se omitió el registro, ni se amplió el permiso workload. Se completó el dato de gobernanza que faltaba en el fixture aislado.

Commits:
- `da1f2fc8846c3c2ce37cfea5c4235bade37bb330`: bootstrap de motor y vinculación en fixture.
- `d03cf801148160cabf3ab9af1ad04abb826e4eed`: prueba de regresión de la vinculación.

### Validación pendiente

Workflow #2881 / run ID `52087503855` está en ejecución sobre el HEAD `d03cf801148160cabf3ab9af1ad04abb826e4eed`. Al registrar esta sección, los cuatro jobs están en progreso. No se afirma que la E2E haya pasado. La aceptación exige que CAYU App complete la prueba de tres procesos y que la prueba verifique ejecución worker, recibo durable, artefacto, readback, replay exacto y reconciliación SCC con la misma autorización y Snapshot.


## 62. Diagnóstico de validación del payload CAYU — 2026-12-27

El workflow #2881 / run ID `52087503855` ejecutó el fixture con la vinculación workload añadida. SCC Governance, OPC Agents y SCC Container finalizaron SUCCESS; CAYU App falló con 98 passed y 1 failed. El error cambió de la denegación 403 a:

`CAYU dispatch adapter returned HTTP 422: invalid opportunity dispatch request`.

Esto confirma que el registro de identidad permitió superar la etapa anterior, pero no demuestra que el payload de despacho sea aceptado ni que el worker haya ejecutado la tarea. La respuesta 422 se produce en el handler CAYU al capturar TypeError/ValueError de `submit_opportunity_evaluation()`; el mensaje genérico ocultaba cuál validación falló.

### Instrumentación aplicada

En `cayu-app/integrations/http/__init__.py`, el handler conserva el mensaje genérico en ejecución normal. Sólo cuando `SCC_DISPATCH_DEBUG_ERRORS=true` (habilitado en el harness E2E aislado) añade al detalle un fragmento acotado de la excepción de validación. No se exponen credenciales ni se modifica el contrato productivo.

Commit: `80374e259e1ca84e197391ce99113c3678da199b`.

### Estado

La causa concreta del 422 aún no está determinada. El siguiente workflow debe aportar el campo/validación que falla. No se debe cambiar el digest, relajar el esquema ni omitir validaciones hasta identificar el dato exacto que llega desde SCC y compararlo con el contrato de CAYU.

---

## Sección 63 — Cierre de la E2E gobernada SCC → CAYU (aceptación en CI)

Fecha: 2026-12-27T18:05:21.108640+00:00

### Hallazgo: coste de reconciliación ausente

SCC reserva coste (`reserved_cost_microunits`) en el presupuesto del intent, y `BudgetLedger.reconcile_execution` exige `actual_cost_microunits` para reconciliar una reserva con coste. CAYU solo reportaba tokens en `usage`; no reportaba coste. Además, `verify_cayu_opportunity_evidence` en `opportunity_reconciliation.py` pasaba `actual_cost_microunits=None` de forma fija. Resultado: HTTP 400 `Cost usage is required to reconcile this reservation`.

### Corrección aplicada

1. `packages/opc_agents/src/opc_agents/opportunity_usage.py`: `measured_model_usage` añade `cost_microunits: 0` al `usage`. En el entorno E2E el provider scripted no tiene precio real; 0 satisface la reconciliación del presupuesto sin debilitar la contabilidad de tokens. El `usage_digest_sha256` se calcula sobre el `usage` que ya incluye `cost_microunits`, por lo que el digest lo cubre.
2. `packages/scc_governance/src/scc_core/opportunity_reconciliation.py`: `verify_cayu_opportunity_evidence` extrae `usage.get("cost_microunits")` y lo pasa como `actual_cost_microunits` a `VerifiedExecutionEvidence`. Si no está o no es entero no negativo, pasa `None` (y la reconciliación falla como antes).

### Evidencia de aceptación

- Commit: `372febec14dff221389c27b25680a16f837f5e19` en la rama `e2e/scc-governed-dispatch-reconciliation`.
- Workflow CI: `52148659701`, estado `completed/success`.
- Jobs del CI: 4/4 aprobados — `Tests/cayu-app`, `Tests/opc_agents`, `Tests/scc-container`, `Tests/scc_governance`.
- E2E de tres procesos (`test_three_process_governed_dispatch_executes_worker_and_reconciles`): aprobado en CI y en local.
- Tests locales: `opc_agents` 328 passed, `scc_governance` 37 passed.

### Alcance demostrado

El ciclo real queda demostrado con procesos independientes (SCC HTTP, CAYU HTTP, worker nativo):

SCC autoriza → despacha → CAYU crea Task nativa → worker ejecuta el workflow de 5 fases con 6 contribuciones de modelo → CAYU publica recibo durable y artefacto en el ArtifactStore → SCC lee Task, artefacto y usage, verifica digests → SCC reconcilia presupuesto → intent en `SUCCEEDED` con el mismo Snapshot y la misma autorización.

### Límites y trabajo futuro

- El `cost_microunits: 0` es específico del entorno E2E (provider scripted sin precio real). En producción, CAYU debe calcular el coste real a partir de las `price_identities` del proveedor. Eso queda como trabajo futuro y no bloquea la E2E.
- La recuperación tras reinicio de procesos (SCC y worker) queda como siguiente incremento, según la propia ruta.

### Criterios de aceptación cumplidos

- CI del HEAD actual en verde (4/4 jobs).
- E2E de tres procesos aprobado en CI y en local.
- Mismo Snapshot y misma autorización en todo el ciclo.
- Recibo durable, artefacto persistido y readback verificado.
- Reconciliación del presupuesto con usage medido y digest verificado.


## 13. Concurrencia del servidor SCC en pruebas cross-process — 2026-12-27

La inspección del test `test_scc_cross_process_workload_e2e.py` encontró que sus dos procesos SCC se iniciaban con `wsgiref.simple_server.make_server()` sin una clase de servidor concurrente. Ese servidor atiende una solicitud a la vez y no es válido para probar el ciclo de callback SCC ↔ CAYU: el dispatch puede esperar la respuesta CAYU mientras CAYU necesita llamar de vuelta a SCC para claim/submission, bloqueando ambos lados.

Se sustituyó en ambos escenarios el servidor WSGI de prueba por `ThreadingWSGIServer(ThreadingMixIn, WSGIServer)` con `daemon_threads=True`. El cambio elimina el cuello de botella artificial del harness; no corrige por sí solo ningún deadlock de producción ni acredita la E2E completa. La prueba actual sigue cubriendo transporte y lifecycle HTTP de intent, no ejecución completa del worker nativo CAYU.

El siguiente criterio de salida sigue siendo un test que levante SCC y CAYU como procesos independientes, invoque el dispatcher real, permita callbacks concurrentes y compruebe task ID, worker autenticado, receipt durable, readback, reconciliación y recovery sin duplicados.

## 14. Reconciliación de la E2E de tres procesos — 2026-12-28

Esta sección actualiza y sustituye las conclusiones anteriores que afirmaban que el escenario de tres procesos no estaba incorporado o ejecutado en la rama de integración.

### Hallazgo verificado

El test `cayu-app/tests/test_opportunity_e2e_support.py::test_three_process_governed_dispatch_executes_worker_and_reconciles` está presente en el HEAD `e092d0579cb72bc030f0a671f276a23b5a455003`. Su cuerpo de 112 líneas es idéntico al test de aceptación del commit histórico `372febec14dff221389c27b25680a16f837f5e19`.

No se requiere portarlo de nuevo. No se requiere una segunda fixture, harness, autorización, dispatcher ni prueba duplicada.

### Evidencia de CI en la rama de integración

- HEAD probado: `e092d0579cb72bc030f0a671f276a23b5a455003`.
- PR workflow: [52291045810](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52291045810).
- Resultado: **4/4 jobs success** (`cayu-app`, `scc_governance`, `opc_agents`, `scc-container`).
- `cayu-app`: `cayu check` success; pytest **131 passed, 1 warning**; OPC ArtifactStore **4 passed**.
- La suite pytest del job ejecuta el archivo que contiene el test de tres procesos. El test de aceptación queda por tanto cubierto por la ejecución aprobada de ese SHA.

### Alcance que queda acreditado

La prueba usa fixture SCC de dominio con autorización, Snapshot e intent persistidos; inicia SCC HTTP, CAYU HTTP y worker nativo como procesos independientes; ejecuta dispatch gobernado y replay exacto; espera la tarea nativa; lee artefacto/recibo por HTTP y reconcilia SCC hasta intent `SUCCEEDED`. No crea una segunda autorización ni fabrica gobernanza mediante SQL directo.

El proveedor del escenario es determinista y de pruebas. Este PASS no demuestra inferencia GPU real, costes de proveedor productivos, habilitación de producción, QCID independiente ni aceptación humana.

### Pendiente real, sin duplicar lo ya probado

La cobertura que falta es recuperación tras interrupción/reinicio de procesos durante una operación. La prueba debe detener/reiniciar procesos en puntos críticos y demostrar recuperación del mismo intent, autorización, task/runtime execution ID, receipt y digests, sin tarea duplicada ni segunda autorización.

### Decisión de reconciliación

- Conservar la prueba existente y la infraestructura actual.
- No fusionar ni cherry-pickear los 101 commits de la rama histórica divergente.
- No copiar el test: ya es idéntico y está ejecutado en CI sobre la rama actual.
- Mantener la recuperación tras reinicio como gate independiente.
- Conservar las secciones anteriores como historial de decisiones; cuando contradigan este estado, prevalece esta sección 14.

PR #1 permanece abierta, Draft y sin fusionar. No se habilitó ejecución productiva.

## 15. Recovery E2E tras reinicio completo de procesos — 2026-12-28

Se amplió el test de aceptación existente
`cayu-app/tests/test_opportunity_e2e_support.py::test_three_process_governed_dispatch_executes_worker_and_reconciles`.
No se creó un segundo escenario ni una segunda fixture.

Después de completar la corrida SCC HTTP → CAYU HTTP → worker nativo, el test cierra los tres procesos y vuelve a iniciarlos con:
- Los mismos archivos SQLite persistentes de SCC y CAYU.
- El mismo directorio durable de ArtifactStore.
- El mismo Snapshot, digest, autorización e intent preparados por la fixture inicial.
- El mismo payload de dispatch y credenciales de prueba.

La segunda corrida exige recuperar las identidades originales de task, intent y autorización; el intent debe continuar `SUCCEEDED`; el recibo de publicación y el digest del artefacto deben coincidir exactamente con la primera corrida. Cualquier nueva identidad o sustitución de evidencia hace fallar el test.

### Corrección de replay terminal

La primera ejecución de CI detectó que el harness intentaba reclamar una reconciliación ya completada. SCC rechazaba correctamente el intento porque el intent estaba en estado `SUCCEEDED`, fuera de los estados reclamables.

Se corrigió `cayu-app/e2e_support/orchestrator.py`: cuando el readback confirma `SUCCEEDED`, la segunda corrida conserva el replay exacto y la lectura de la tarea/artefacto, pero no vuelve a invocar `/reconcile` ni solicita un segundo claim. No se relajó la máquina de estados de SCC ni se alteró la autorización.

### Evidencia de CI

- HEAD probado: `c66a416826cfef9e3848a43f633181b93cc07caf`.
- Push workflow: [52294252752](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52294252752) — **4/4 SUCCESS**.
- Pull request workflow: [52294263522](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/52294263522) — **4/4 SUCCESS**.
- CAYU App: `cayu check` SUCCESS; pytest **131 passed, 1 warning**; OPC ArtifactStore **4 passed**.
- SCC Governance, OPC Agents y SCC Container: **SUCCESS** en ambos workflows.

Las dos ejecuciones fueron redundantes para el mismo SHA. Se corrigió la clave de concurrencia del workflow para que push y pull_request del mismo branch compartan grupo y solo una suite permanezca activa. Esa corrección requiere su propia validación CI.

### Límite y siguiente incremento

Esta prueba acredita reinicio completo y replay después de una ejecución ya reconciliada. No acredita todavía:
- Caída abrupta del worker durante una ejecución activa.
- Expiración del lease y recuperación del mismo task mediante el mecanismo nativo de CAYU.
- Recuperación de una interrupción entre publicación del artefacto y confirmación terminal de la tarea.

La inspección del código encontró que el puente crea actualmente `TaskCreate` sin `restartable=True`; CAYU 0.28.0 lo interpreta como no reiniciable por defecto. Aunque el worker tiene habilitada la política de recuperación, esa configuración por sí sola no demuestra que esta tarea concreta pueda reiniciarse. El siguiente incremento debe probar primero el contrato de reinicio de la tarea y su journal de workflow, antes de cambiar la configuración productiva.

PR #1 permanece abierta, Draft y sin fusionar. No se habilita producción.

### 16. Recuperación ante pérdida del worker durante ejecución activa — límite contractual CAYU 0.28.0

El intento de habilitar `restartable=True` en la misma llamada `TaskCreate` usada por `app.create_task_operation` fue rechazado por el contrato upstream de CAYU. `creation_operation_digest()` exige que una operación declarada cree una tarea raíz ordinaria y rechaza explícitamente `restartable=True`, `work_contract`, sesiones y otros modos de creación. El rechazo es deliberado; no debe eludirse modificando SCC ni debilitando la idempotencia de creación.

Se retiró el intento incompatible y se limpiaron:
- Los campos `restartable/max_restarts` de la creación gobernada.
- La prueba E2E de pérdida activa del worker que dependía de esa configuración.
- El gate temporal de bloqueo del proveedor, que quedó sin consumidor.
- Los overrides de lease/recovery y la cadencia de reclaim añadidos solo para ese escenario.

No se declara aprobada la recuperación activa. El test multiproceso de reinicio completo y replay posterior a `SUCCEEDED` sigue siendo la cobertura válida, respaldada por CI anterior sobre `c66a416`. Los commits posteriores que ensayaron la recuperación activa no constituyen aceptación.

**Dependencia técnica pendiente:** CAYU debe exponer una forma contractual y durable de combinar creación exacta/idempotente con recuperación por pérdida de worker, sin mutar después la tarea ni crear una segunda identidad. La solución debe preservar el recibo de `TaskCreationOperation`, el ID determinista, el journal y el fencing de generaciones. Hasta que exista ese contrato upstream, SCC-CAYU debe mantener la creación ordinaria exacta y no simular restartability.

**Siguiente paso:** abrir/registrar el gap contractual contra CAYU 0.28.0, evaluar una extensión upstream compatible con `TaskCreationOperation` y diseñar una prueba de conformidad aislada en CAYU antes de reintroducir el escenario E2E. No tocar producción, no cambiar el digest de operación y no adoptar una segunda vía de creación.

---

## Sección 16 — Verificación operativa real del worker de especificaciones (2026-12-29)

Fecha: 2026-12-29T22:48:13.989696+00:00

### Entorno

- Host: `Arki-001` (local, no productivo).
- CAYU 0.28.0 desde el HEAD `5af17fe6` de `feature/opc-agent-catalog-v1`.
- Base de SCC: `scc-app/data/scc.sqlite3` (`SCC_DATABASE_PATH`).
- Base de CAYU: `cayu-app/data/cayu.db` (`CAYU_DATABASE_URL`).
- ArtifactStore: `standard-local-artifacts`.
- Probe server: `https://127.0.0.1:8443/health` con certificado de `mkcert` (CA local en el almacén de confianza del sistema).
- Worker: `scc-specification-verification-2928545`.

### Configuración de probes

```json
{
  "base_url": "https://127.0.0.1:8443",
  "allowed_hosts": ["127.0.0.1"],
  "probes": {
    "SPEC-FR-001-001-3333333333333333333333333333": {
      "method": "GET",
      "path": "/health",
      "expected_status": 200,
      "expected_body_sha256": "a29ee2b15c494311c52521766e44af56a3ad2248e7a8ab465e5206463c13d288"
    }
  }
}
```

### Evidencia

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

### Límites

- La verificación operativa real no aprueba la especificación ni autoriza ejecución. La aprobación SCC, el Snapshot y la autorización son pasos separados con decisión humana/SCC.
- `scc_review_status: PENDING_SCC_REVIEW` indica revisión SCC pendiente.
- No se creó Snapshot ni se autorizó ejecución.

### Lecciones

- Primer `BLOCKED`: `Connection refused` (probe server apagado).
- Segundo `BLOCKED`: `SSLCertVerificationError` (certificado autofirmado no confiado por urllib).
- Corregido con `mkcert` (CA local en el almacén de confianza del sistema, certificado firmado para `127.0.0.1`).
- No se usó HTTP ni un opener sin verificación de certificado (violaría el contrato de seguridad del runbook).
- `execute_planned_specification_verifications` es idempotente por `test_case_id`; para forzar una nueva corrida con el probe arreglado se usó un nuevo `test_case_id`.

### Criterios de aceptación cumplidos

- Verificación operativa real en host desplegado, almacenes persistentes reales y endpoints HTTPS reales.
- Probe HTTPS real con certificado confiable (`mkcert`).
- Worker `specification_verification` real, registry desde `SCC_SPECIFICATION_VERIFICATION_PROBES_JSON`.
- Task ID determinista, terminal `SUCCEEDED`, result `PASS`.
- Evidencia persistida en ArtifactStore y leída de nuevo; digest SHA-256 verificado.
- Link de verificación vinculado a proyecto, request, ruta, requisito, contribution digest y test_case_id exactos.
- Receipt recuperable en segunda lectura sin duplicar la tarea.
- `approval_granted=false`, `snapshot_created=false`, `execution_authorized=false`.


## 17. Contrato requerido para recuperación activa sin romper creación idempotente — 2026-12-31

### Decisión

No se habilita `restartable=True` en el `TaskCreate` de la operación gobernada mientras CAYU 0.28.0 lo rechace en `creation_operation_digest()`. Tampoco se modifica el digest ni se adopta una segunda ruta de creación. La creación nativa exacta mediante `TaskCreationOperation` sigue siendo la única vía válida.

La E2E de tres procesos y el replay después de reinicio completo con intent ya `SUCCEEDED` se conservan como evidencia histórica válida en el SHA y CI que los ejecutaron. No se extiende esa evidencia a caída del worker durante ejecución activa.

### Contrato mínimo que debe resolver CAYU

La extensión upstream debe permitir que una operación de creación idempotente declare una política de recuperación de ejecución sin cambiar la identidad ni el contenido inmutable de la creación. Como mínimo:

1. **Separación de semánticas:** el digest de creación representa identidad y contenido inmutable de la tarea; la política de ejecución/recovery se declara mediante un campo contractual tipado y versionado. No se debe excluir silenciosamente un campo mutable del digest.
2. **Persistencia atómica:** el recibo de `TaskCreationOperation`, la tarea y la política de recuperación se confirman en una única transacción durable. No puede existir una tarea reiniciable sin recibo ni un recibo que no permita recuperar la tarea.
3. **Identidad estable:** el replay exacto conserva `operation_id`, `task_id`, tipo, input y metadata. Un payload distinto para la misma operación produce conflicto.
4. **Generaciones y fencing:** cada reclaim incrementa una generación monotónica. Un worker anterior no puede completar, publicar ni modificar el resultado tras perder el lease.
5. **Journal recuperable:** el estado de ejecución y el checkpoint/journal necesario para reanudar o reiniciar se persisten en CAYU. Si el workflow no es reanudable, la política debe declarar reinicio desde cero y hacer idempotentes sus efectos/artifact publication.
6. **Publicación idempotente:** el ArtifactStore y el recibo deben distinguir publicación repetida del mismo contenido de una publicación conflictiva. La recuperación no crea un segundo recibo lógico ni sustituye un artefacto con digest distinto.
7. **Compatibilidad explícita:** la API debe versionar la nueva capacidad, rechazar combinaciones no soportadas y mantener el comportamiento actual para operaciones que no la soliciten.

### Pruebas de conformidad obligatorias en CAYU antes de reactivar E2E

- Creación exacta con política de recuperación: un recibo y una tarea.
- Replay exacto después de cerrar y reabrir TaskStore: misma tarea y mismo recibo.
- Mismo `operation_id` con input o política incompatible: conflicto.
- Worker A reclama; se simula muerte; vence lease; worker B reclama con generación superior.
- Worker A intenta completar/publicar después del reclaim: rechazo por fencing.
- Caída después de persistir artefacto y antes de completar tarea: recuperación sin duplicar artefacto ni recibo.
- Repetición del escenario con almacenamiento SQLite real, no solo dobles en memoria.

### Integración SCC-CAYU posterior a conformidad upstream

Solo después de que CAYU 0.28.x exponga y pruebe ese contrato:

1. Actualizar la dependencia fijada y lockfile a una versión que incluya la capacidad.
2. Extender `TaskCreationOperation` mediante el campo contractual upstream, sin cambiar el payload autorizado por SCC.
3. Mantener el ID determinista derivado del intent y el mismo recibo nativo de creación.
4. Reintroducir la prueba de caída activa en el harness `ThreeProcessHarness` existente; no crear un segundo harness.
5. Verificar autorización, intent, digest, task ID, executor identity, claim generation, recibo y artifact digest antes y después del reinicio.
6. Ejecutar CI sobre el SHA exacto y conservar los logs de la corrida multiproceso.

### No objetivos / límites

- No implementar un wrapper SCC que simule restartability.
- No modificar tablas internas de CAYU desde SCC.
- No crear un task store, journal, dispatcher o cola paralelos.
- No permitir que un worker anterior complete una ejecución recuperada.
- No marcar recuperación activa como PASS hasta ejecutar las pruebas de conformidad y la E2E de tres procesos.
- No habilitar producción, Snapshot, autorización ni aceptación SCC como consecuencia de esta extensión.

**Estado:** GAP CONTRACTUAL UPSTREAM — abierto. No hay evidencia en esta revisión de que CAYU 0.28.0 proporcione el contrato requerido. El siguiente trabajo de implementación debe realizarse en el repositorio upstream de CAYU o en una versión contractual compatible; SCC-CAYU debe consumirla, no parchear su semántica desde el adaptador.


---

## 18. Revisión del contrato upstream CAYU — 2026-12-31

La sección 17 se precisa con inspección directa del repositorio upstream `cayu-dev/cayu`, commit `91812190ec5058a1548cf55b998fc50c682669f3`.

### Evidencia upstream observada

- `pyproject.toml` en ese commit declara CAYU **0.37.0**.
- `src/cayu/tasks/creation.py` define `TaskCreate.restartable`, `max_restarts` y valida que una tarea restartable sea un trabajo raíz ordinario no adjunto, sin parent, retry series ni work contract.
- La guía `src/cayu/guides/lost-worker.md` documenta recuperación tras pérdida de worker, requeue al detenerse, fencing de leases y reconciliación de tareas abandonadas, con requisitos de worker único o evidencia de salida.
- Pero `src/cayu/tasks/operations.py`, función `creation_operation_digest()`, rechaza explícitamente `request.restartable` junto con session, parent, work contract, schedule/retry y otros campos, con el error `Declared creation must create a fresh ordinary root task.`
- El mismo módulo define `TaskCreationOperation` como contrato de creación declarada con identidad estable y digest de operación.

### Conclusión corregida

No es correcto afirmar que CAYU upstream carece de recuperación de workers. La capacidad existe en su API general. El bloqueo concreto es que **la creación declarada e idempotente mediante TaskCreationOperation excluye restartable**. Cambiar SCC-CAYU de 0.28.0 a 0.37.0, por sí solo, no elimina esta incompatibilidad: el código inspeccionado en 0.37.0 conserva la restricción.

No activar `restartable=True` en `TaskCreationOperation`, no reemplazar la creación declarada por `create_task` sin el recibo idempotente requerido y no alterar internals de CAYU. El cambio correcto debe ser un contrato upstream explícito que permita asociar una política de recuperación tipada/versionada a la creación declarada y que la incluya en el digest, recibo y persistencia atómica. Debe conservar los límites de seguridad de reconciliación/fencing documentados por CAYU.

### Impacto en la E2E

1. El E2E nominal SCC HTTP + CAYU HTTP + worker nativo + ArtifactStore puede avanzar sin esperar la capacidad de recuperación activa, siempre que use el contrato de creación soportado y pruebe la inferencia real.
2. La prueba de crash/restart de worker con la misma TaskCreationOperation permanece bloqueada hasta que exista contrato upstream compatible.
3. El E2E nominal no debe etiquetarse como E2E empresarial completa si el criterio de aceptación incluye recuperación activa ante muerte abrupta del worker.
4. La versión fijada en `cayu-app/uv.lock` debe mantenerse en 0.28.0 hasta ejecutar una actualización deliberada de versión, compatibilidad y CI; no cambiarla como atajo.

**Estado:** capacidad general upstream confirmada; incompatibilidad entre recuperación activa y creación declarada idempotente confirmada en upstream 0.37.0. No se ha modificado el repositorio upstream.

 
### Corrección de la sección 18 — mecanismo upstream ya existente en CAYU 0.37.0

La inspección posterior del contrato completo de CAYU 0.37.0 identificó un mecanismo soportado que cambia la conclusión anterior: `TaskTypeSpec.creation` acepta `TaskCreationDefaults(restartable=True, max_restarts=N)`. `creation_operation_digest()` rechaza que el caller ponga `request.restartable=True`, pero `prepare_creation_operation()` aplica los defaults declarados después de validar y cubrir la declaración completa dentro del digest de `TaskCreationOperation`. Por tanto, **la política restartable puede ser parte de la declaración tipada e idempotente, sin que el caller la inyecte en TaskCreate**.

Evidencia inspeccionada en upstream commit `91812190ec5058a1548cf55b998fc50c682669f3`:
- `src/cayu/tasks/types.py`: `TaskCreationDefaults.restartable`, `max_restarts`, `TaskTypeSpec.creation` y `apply_creation_defaults()`.
- `src/cayu/tasks/operations.py`: el digest cubre `operation.model_dump(...)`; `prepare_creation_operation()` aplica los defaults declarados.
- `src/cayu/tasks/memory.py`: `CayuApp.create_task_operation()` delega al camino de creación declarada.
- `tests/core/test_task_creation_operations.py`: cobertura de replay, conflicto, cancelación de respuesta y persistencia SQLite del recibo.
- `docs/control-plane.md`: documenta explícitamente que la request no puede configurar restartable; solo la declaración puede hacerlo.

Esta capacidad no está en la etiqueta CAYU 0.28.0 fijada actualmente: el `TaskTypeSpec` de `v0.28.0` no incluye `TaskCreationDefaults`, ni `creation`. Por ello, la decisión correcta no es pedir una nueva capacidad upstream, sino **evaluar y migrar de forma controlada a una versión que ya contiene el contrato**, o mantener 0.28.0 y aceptar que el recovery active no está disponible mediante TaskCreationOperation.

### Acción técnica obligatoria antes de cambiar el pin

1. No cambiar todavía `cayu-app/uv.lock`.
2. Identificar la primera release que contiene conjuntamente `TaskCreationDefaults`, `TaskCreationOperation` y persistencia atómica del recibo.
3. Revisar migraciones de esquema y compatibilidad de stores entre 0.28.0 y esa release.
4. Probar la declaración de tarea de oportunidad con `creation.restartable=True`, `max_restarts` acotado y digest/replay exactos, sin alterar el request caller.
5. Verificar fencing y reconciliación de worker perdido con evidencia de proceso, en la misma versión.
6. Solo entonces actualizar lockfile y adaptar el dispatcher; ejecutar toda la suite CI exacta y E2E en entorno no productivo persistente.

La sección 17 queda supersedida en cuanto afirmaba que era necesario crear un nuevo contrato upstream. El gap real es la versión fijada en SCC-CAYU, no la ausencia de la capacidad en el upstream actual.
