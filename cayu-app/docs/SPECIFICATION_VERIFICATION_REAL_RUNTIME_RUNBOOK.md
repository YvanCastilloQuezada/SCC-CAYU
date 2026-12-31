# Verificación operativa real — worker de especificaciones CAYU 0.28.0

Fecha: 2026-12-29
Rama: `feature/opc-agent-catalog-v1`

## 1. Regla de aceptación

Esta verificación se ejecuta contra una instalación CAYU/SCC desplegada y
configurada, con sus almacenes persistentes reales y endpoints HTTPS reales.
No se permite sustituir el TaskStore, ArtifactStore, runner, identidad de
worker, API SCC ni servicio objetivo por mocks, fakes, fixtures, `tmp_path`,
bases SQLite temporales o servidores de prueba.

La ejecución debe usar un entorno operativo no productivo que tenga la misma
configuración de runtime, identidad, almacenamiento y red que el despliegue
objetivo. No se debe apuntar una prueba que crea tareas a la base de datos
productiva sin una orden de ejecución aprobada y un proyecto/caso de prueba
realmente autorizado.

## 2. Precondiciones obligatorias

Antes de ejecutar:

1. CAYU 0.28.0 debe estar desplegado desde el HEAD que se desea validar.
2. El proceso de aplicación y el worker deben usar la misma configuración
   persistente de `CAYU_DATABASE_URL` (SQLite file-backed conforme al contrato
   actual de SCC-CAYU) y el mismo ArtifactStore persistente.
3. El directorio de datos debe ser el configurado por el despliegue, no una
   carpeta temporal ni una copia nueva creada para el test.
4. El proceso worker debe tener configurado
   `SCC_SPECIFICATION_VERIFICATION_PROBES_JSON` con hosts reales permitidos,
   rutas reales y expected SHA-256 obtenido del servicio objetivo por un
   procedimiento independiente.
5. El servicio objetivo debe estar disponible por HTTPS y pertenecer a la
   allowlist exacta. GET requiere digest esperado; HEAD valida status.
6. El workload de SCC debe tener el permiso de lectura/consulta que le
   corresponde. Este test no crea permisos, Snapshot ni autorizaciones.
7. Se debe seleccionar un proyecto/request real de validación y un caso de
   verificación existente derivado de su especificación aprobada para pruebas.
   No se inventan project_id, request_id, digest, test_case_id ni resultado.

## 3. Inspección de configuración (solo lectura)

En el host del despliegue, desde `cayu-app` y usando el mismo usuario/entorno
del servicio:

```bash
uv run --no-sync cayu inspect --json
uv run --no-sync python -c 'from configuration.storage import configured_database_url; print(configured_database_url())'
```

No imprimir secretos ni volcar el JSON completo de probes en logs compartidos.
Comprobar localmente que aplicación y worker resuelven el mismo destino de
base de datos y el mismo ArtifactStore. Si no se puede verificar esa igualdad,
detener la prueba.

## 4. Arranque del worker real

El worker se ejecuta como proceso separado bajo el supervisor operativo, con
la configuración real de servicio:

```bash
uv run --no-sync cayu worker specification_verification --processes 1
```

No se debe invocar `_run_specification_verification_worker` directamente
desde una prueba, ni inyectar un callable Python como runner. El entrypoint
operativo carga el registry desde
`SCC_SPECIFICATION_VERIFICATION_PROBES_JSON` y falla cerrado si la
configuración está ausente o no es válida.

Confirmar en logs:
- worker iniciado con identidad propia;
- tipo `scc.specification.verify`;
- runner IDs de la configuración confiable;
- ausencia de error de inicialización o de conexión al TaskStore.

## 5. Ejecución desde el flujo real SCC → CAYU

El coordinador real debe tomar el plan de verificación persistido asociado al
proyecto/request seleccionado, asignar los runner IDs deterministas mediante
`build_service_contract_runner_assignments(planned_cases)` y llamar a
`execute_planned_specification_verifications()` con el `CayuApp` construido
por el factory operativo, sin inyectar almacenes.

No crear una tarea manual con datos inventados. No usar una función de test
como trusted runner. El runner debe resolver a una probe HTTPS presente en la
configuración real del proceso worker.

## 6. Evidencia exigida

La ejecución solo se acepta cuando se recupera del TaskStore persistente y se
verifica:

- task ID determinista y tipo exacto `scc.specification.verify`;
- estado terminal CAYU y claim generation;
- executor ID perteneciente al proceso worker real;
- runtime_execution_id igual al task ID según el contrato vigente;
- resultado PASS/FAIL/BLOCKED procedente de la probe real;
- evidencia persistida en ArtifactStore y leída de nuevo;
- igualdad del digest SHA-256 entre bytes observados y evidencia durable;
- link de verificación vinculado al proyecto, request, ruta, requisito,
  contribution digest y test_case_id exactos;
- receipt recuperable en una segunda lectura sin duplicar la tarea;
- `approval_granted=false`, `snapshot_created=false` y
  `execution_authorized=false`.

Un FAIL o BLOCKED es evidencia de resultado, no aceptación. No se debe
convertir en PASS, omitir ni reintentar con una URL distinta para conseguir
un resultado favorable.

## 7. Límites de seguridad

- No cambiar datos de proyecto, fases, aceptación ni autorización para hacer
  pasar esta prueba.
- No usar probes que ejecuten escrituras o efectos laterales. El adapter actual
  solo admite GET/HEAD.
- No registrar tokens, credenciales, cabeceras sensibles ni configuración
  secreta.
- No limpiar ni borrar tareas/evidencias después de ejecutar; la evidencia
  durable forma parte del registro de auditoría.
- No habilitar producción ni mergear PR como consecuencia de una prueba PASS.

## 8. Estado de evidencia

La prueba multiproceso provisional basada en almacenes temporales y runner
callable fue retirada porque no satisfacía esta política.

El CI de GitHub sigue siendo útil para lint, unit tests, regresión de paquetes
y construcción de contenedores, pero sus runners efímeros no demuestran la
ejecución en el entorno operativo real. El workflow #4709 mostró 161 pruebas
CAYU aprobadas y dos fallidas: una referencia a `os` no definida y un timeout
del harness multiproceso temporal. Esas pruebas provisionales se retiraron;
no se declara validación operativa real.

La prueba real queda **pendiente de ejecución en el host desplegado**. Para
cerrarla se requiere evidencia del worker, receipt, TaskStore y ArtifactStore
del mismo entorno. No se deben inventar esos resultados desde CI.

## 8. Runtime artifact and credential hygiene

- SCC and CAYU SQLite databases, WAL/SHM sidecars and local ArtifactStore directories are runtime state. They must not be committed or used as source-controlled fixtures.
- The previous verification-environment initializer was retired: it deleted an existing database by default and pre-marked Route A A1–A10 as accepted, which conflicts with the canonical A10 results/evidence gate.
- The previous operational-evidence recorder was retired. Its historical evidence remains in the handoff/route documentation; the script itself contained hard-coded IDs and pushed a branch, so it was not a verifier and must not be rerun.
- The local HTTPS probe server now requires explicit PROBE_CERT and PROBE_KEY paths. Use a locally trusted certificate (for example, mkcert), keep the private key outside the repository, and restrict it to mode 0600.
- Historical worker evidence from 2026-12-29 does not close the SCC receipt circuit. The operational chain remains incomplete until SCC receives, persists and authenticates the exact verification-execution receipt and the A10 ledger gate is demonstrated.


## 9. P7 live-model preflight (non-destructive)

Before submitting any of the nine specialist assignments, the operator can
verify the explicitly selected OpenAI-compatible provider and model without
creating a CAYU task or writing to SCC/CAYU stores:

```bash
uv run --no-sync python scripts/p7_live_model_preflight.py
```

The process requires `CAYU_PROVIDER` and `CAYU_MODEL`. For the local
IK-llama endpoint, it also requires `IK_LLAMA_BASE_URL` and optionally
`IK_LLAMA_API_KEY`. The script checks that the configured model is actually
listed by `/v1/models`, then performs one minimal chat completion and expects
the exact sentinel `P7_LIVE_MODEL_PREFLIGHT_OK`. It never prints credentials.

A PASS proves only endpoint reachability, model selection and one live inference.
It does **not** prove that nine specialist prompts execute correctly, that their
typed contributions validate, or that A7 assembles/publishes eleven artifacts.
Those claims still require the governed nine-assignment E2E with persisted
TaskStore/ArtifactStore evidence and SCC readback. A BLOCKED result must be
resolved at the provider configuration boundary; do not substitute a simulated
provider and label it a live-model pass.
