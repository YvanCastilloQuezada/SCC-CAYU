# SCC–CAYU 0.28.0 — runbook de preparación y prueba gobernada

> Estado: guía de ejecución para la rama `integration/scc-cayu-test-readiness-20261220`.
> No afirma que se haya completado una prueba E2E real. Las pruebas unitarias, la conectividad, la inferencia GPU y la reconciliación SCC son evidencias distintas.

## 1. Arquitectura que corresponde al código de esta rama

- **SCC** conserva la autoridad: identidad del workload, autorización, intent de despacho, permiso de motor, revocación, auditoría y reconciliación.
- **CAYU 0.28.0** es el único motor de ejecución: TaskStore, worker nativo, lease, workflow, pasos hijos, recuperación y ArtifactStore.
- El puente HTTP de CAYU recibe el despacho autorizado de SCC. No crea autorizaciones ni decide permisos.
- `SCCDispatchClient` ejecuta las mutaciones de ciclo de vida de despacho con Bearer de servicio más un token HMAC de workload nuevo por petición.
- `SCCAuthorizationAdapter` es de solo lectura: el worker consulta la autorización y el intent antes de inferir y antes de pasar a las fases posteriores.
- No se usa el antiguo IPC gateway/Unix socket ni `cayu worker opportunity` de runbooks anteriores. En esta rama el entrypoint del puente es `scripts/run_cayu_http_server.py` y el worker nativo es `operations.opportunity_worker`.

## 2. Topología de inferencia

Los servidores deben estar ya levantados por el operador y permanecer independientes. La configuración de la aplicación espera dos endpoints OpenAI-compatible:

| Variable | Endpoint esperado | Modelo esperado según el despliegue |
|---|---|---|
| `SCC_OPC_GPU3060_BASE_URL` | `http://127.0.0.1:11810/v1` | Gemma 4 12B Q6 |
| `SCC_OPC_GPU_A400_BASE_URL` | `http://127.0.0.1:11811/v1` | Gemma 4 E2B Q6 |

No sumar VRAM ni combinar los modelos. La afinidad de dispositivo pertenece a cada proceso `ik_llama.cpp`, no a CAYU. Antes de la prueba confirmar con `nvidia-smi` qué GPU física corresponde a CUDA0/CUDA1 y que el comando de cada proceso apunta al GGUF esperado.

Los agentes se enrutan en `cayu-app/agents/opportunity_gpu_registration.py`. La aplicación comprueba que cada modelo configurado coincide exactamente con un ID devuelto por el endpoint `/v1/models`.

## 3. Preflight no destructivo

Desde `SCC-CAYU/cayu-app`:

```bash
printf '\\n===== RUNTIMES =====\\n'
for port in 11810 11811; do
  printf '\\n--- %s health ---\\n' "$port"
  curl --fail --silent --show-error --max-time 5 "http://127.0.0.1:$port/health"
  printf '\\n--- %s models ---\\n' "$port"
  curl --fail --silent --show-error --max-time 5 "http://127.0.0.1:$port/v1/models"
  printf '\\n'
done

printf '\\n===== CAYU HTTP =====\\n'
curl --fail --silent --show-error --max-time 5 http://127.0.0.1:8000/debug/health
printf '\\n'

printf '\\n===== CAYU CLI HELP =====\\n'
uv run --no-sync cayu task --help
uv run --no-sync cayu task cancel --help
```

El último bloque solo consulta ayuda. No cancela ninguna tarea. No ejecutar cancelación hasta tener una tarea de prueba identificada y aprobada.

Registrar los IDs exactos de `data[].id` de cada `/v1/models`. No asumir que el nombre del GGUF es el ID servido.

## 4. Variables de entorno

No guardar secretos en Git, archivos de ejemplo versionados, logs ni argumentos visibles de procesos.

### Puente HTTP de CAYU

El proceso que ejecuta `scripts/run_cayu_http_server.py` necesita:

- `CAYU_SCC_DISPATCH_TOKEN`: secreto compartido del endpoint interno CAYU, distinto del Bearer de SCC.
- `SCC_API_BASE_URL`
- `SCC_API_BEARER_TOKEN`
- `SCC_WORKLOAD_KEY_ID`
- `SCC_WORKLOAD_HMAC_SECRET` (mínimo 32 bytes)
- `SCC_WORKLOAD_ISSUER`
- `SCC_WORKLOAD_PRINCIPAL_ID`
- `SCC_WORKLOAD_MOTOR_ID`
- `SCC_WORKLOAD_TOKEN_AUDIENCE` (opcional; default `scc-workload-api`)
- `SCC_API_TIMEOUT_SECONDS` (opcional; default 5)
- `SCC_API_ALLOW_INTERNAL_HTTP` solo si la política de red interna exige HTTP no-loopback.

El tuple `(key_id, issuer, principal_id, motor_id)` y el secreto deben coincidir con la configuración protegida del verificador SCC y el binding ACTIVE del Motor Registry. El `principal_id` es estable; no generar UUID por petición.

### Worker nativo de CAYU

El worker necesita:

- `SCC_API_BASE_URL`
- `SCC_API_BEARER_TOKEN`
- La misma configuración de almacenamiento CAYU y ArtifactStore que el puente.
- Las dos variables `SCC_OPC_GPU*_BASE_URL` y `SCC_OPC_GPU*_MODEL` completas.

El worker usa `SCCAuthorizationAdapter` para consultas de solo lectura. No necesita reutilizar el token HMAC del puente para esas consultas GET. No pasar secretos HMAC al modelo ni a los prompts.

### Servidores de inferencia

No reiniciar ni reconfigurar los servidores para esta prueba. Deben continuar en loopback y conservar los límites de contexto, paralelismo y GPU ya validados por el operador.

## 5. Arranque de los dos procesos CAYU

Usar dos terminales, la misma revisión del repositorio, el mismo usuario de sistema y exactamente la misma configuración de TaskStore/ArtifactStore.

Terminal A — puente HTTP:

```bash
cd /ruta/real/SCC-CAYU/cayu-app
uv run --no-sync python scripts/run_cayu_http_server.py
```

Por defecto escucha en `127.0.0.1:8000`. Mantenerlo en loopback. No exponer `/debug/tasks/{task_id}` a una red no confiable: esa ruta de diagnóstico no implementa autenticación propia.

Terminal B — worker nativo:

```bash
cd /ruta/real/SCC-CAYU/cayu-app
uv run --no-sync python -m operations.opportunity_worker
```

El worker filtra por el task type `scc.opportunity.evaluate`, concurrency 1 y lease 300 segundos. No iniciar un segundo worker para la misma cola durante la prueba.

## 6. Camino de despacho válido

La prueba debe iniciarse desde SCC, no con una petición manual directa al puente.

Secuencia esperada:

1. SCC crea y autoriza una única operación con alcance, digest, límite de tokens, expiración y motor explícitos.
2. SCC crea/expone el dispatch intent y el dispatch permit correspondiente.
3. SCC llama al endpoint interno CAYU `POST /app/internal/scc/opportunity-evaluations`, autenticado con `CAYU_SCC_DISPATCH_TOKEN`.
4. El puente valida el contrato exacto del payload, crea `SCCDispatchClient` y exige `SCC_WORKLOAD_PRINCIPAL_ID`.
5. `SCCDispatchClient` consulta el intent y ejecuta claim, fencing, submission-started, runtime-submission y consumo del permiso. Las mutaciones llevan Bearer de servicio y `X-SCC-Workload-Token` HMAC nuevo.
6. El puente crea/recupera la misma tarea determinista en el TaskStore nativo de CAYU.
7. El worker toma la tarea con su lease y ejecuta el workflow. No se debe confundir su `worker_id` local de CAYU con el `principal_id` autenticado ante SCC.
8. El workflow consulta la autorización SCC antes de la inferencia y vuelve a verificarla tras la fase 1 y antes de las fases siguientes.
9. CAYU persiste el dossier en ArtifactStore. SCC debe recuperar y verificar el artefacto y reconciliar el uso medido.
10. El resultado final es `READY_FOR_SCC_REVIEW`, no aprobación financiera. La decisión humana sigue siendo obligatoria.

No sustituir el despacho de SCC por un POST manual: hacerlo omitiría la autoridad y evidencia que se pretende probar.

## 7. Prueba inicial: camino exitoso sin efectos externos

Antes de probar revocación, ejecutar una sola operación de bajo riesgo:

- Una autorización SCC de un solo uso y con límite de tokens conservador.
- Un proyecto y una tarea de prueba identificables.
- Cinco agentes configurados y ambos endpoints verificados.
- Ninguna herramienta de escritura externa, compra, publicación o efecto fuera del ArtifactStore autorizado.
- Un único worker activo.
- Capturar IDs de autorización, intent, permit, tarea CAYU, sesiones de los cinco pasos y artefacto final.

Criterios de aceptación:

- Claim y fencing aceptados por SCC con workload identity válida.
- El permiso de despacho se consume una sola vez.
- Una sola tarea CAYU determinista, sin duplicados tras reintento.
- Tres dictámenes independientes de fase 1, Red Team en fase 2 e integrador en fase 3.
- Verificación determinista y publicación/readback del dossier.
- Cinco registros de uso medido, sin completar la operación si faltan métricas obligatorias.
- Reconciliación SCC consistente con el recibo, digest, artefacto y consumo.
- Sin aprobación automática de inversión ni efectos externos.

## 8. Prueba de revocación/cancelación — solo después del camino exitoso

La prueba de cancelación debe ser una segunda operación, también aislada y de un solo uso.

1. Iniciar una operación con inferencia suficientemente larga para observar la fase 1.
2. Confirmar en SCC y CAYU el ID exacto de autorización, intent y task.
3. Revocar la autorización en SCC y solicitar la cancelación de la tarea CAYU mediante la interfaz nativa de CAYU 0.28.0.
4. Confirmar que el worker detecta la solicitud persistida, cancela el workflow y espera el cierre de los pasos hijos.
5. Confirmar que la fase 2 no comienza y que el estado terminal de la tarea es `cancelled`.
6. Observar los slots y logs de ambos `ik_llama.cpp` antes y después.

**No declarar la inferencia remota cancelada solo porque el cliente HTTP cerró el stream.** La revisión instalada de `ik_llama.cpp` debe ser contrastada con el mecanismo de cancelación que contiene el servidor local; una recepción de cierre local no es recibo de cancelación remota. Si el runtime no ofrece evidencia verificable de que dejó de generar, registrar el resultado como “cancelación del cliente confirmada; terminación remota no demostrada”.

Criterios negativos obligatorios:

- La autorización revocada no puede reactivarse por reintento accidental.
- Ninguna fase posterior comienza después de la revocación/cancelación.
- Ningún worker crea una segunda tarea con un ID nuevo para el mismo intent.
- SCC conserva el estado y evidencia de revocación; CAYU conserva el resultado terminal y los diagnósticos de cancelación.
- Un fallo de SCC, timeout o respuesta inválida bloquea la continuación (fail closed).

## 9. Estado real de la validación

| Evidencia | Estado |
|---|---|
| Contrato de autorización y digest en código | Implementado en la rama de integración; requiere ejecución de pruebas |
| Token HMAC por mutación de ciclo de vida | Implementado en PR #13; pruebas añadidas, no ejecutadas según el PR |
| Worker CAYU nativo y workflow de cinco fases | Implementado; pruebas unitarias existentes |
| Conectividad local de GPU | Debe verificarse en el host al iniciar |
| Inferencia dual-GPU real desde esta revisión | Pendiente |
| E2E SCC → puente → task CAYU → dossier → reconciliación | Pendiente |
| Revocación durante fase 1 y cancelación de todos los pasos | Pendiente |
| Detención remota confirmada de generación en ik_llama.cpp | Pendiente; no asumir por cierre de stream |

## 10. Límites de seguridad

- Mantener CAYU HTTP en `127.0.0.1` durante las pruebas.
- No compartir Bearer de SCC, token de despacho CAYU ni HMAC de workload.
- No introducir credenciales en payloads, prompts, repositorio o capturas.
- No ejecutar pruebas contra una base de datos de producción.
- No iniciar múltiples workers ni crear operaciones de prueba sin revisar primero las tareas existentes.
- No fusionar esta rama a `main` hasta que las pruebas unitarias, la E2E exitosa, la reconciliación y la revocación/cancelación tengan evidencia reproducible.
