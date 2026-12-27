# SCC-CAYU 0.28.0 — dual-GPU opportunity runbook

## Fixed routing

Two independent `ik_llama.cpp` v5413 OpenAI-compatible `llama-server` processes. The established device assignment is:

| GPU | CUDA device | Endpoint | Assigned model | Assigned agents |
|---|---:|---|---|---|
| RTX 3060 12 GB | CUDA0 | `http://127.0.0.1:11810/v1` | Gemma 4 12B Q4_K_M | Strategy, Financial, Integrator |
| RTX A400 4 GB | CUDA1 | `http://127.0.0.1:11811/v1` | Gemma E2B Q6_K | Technical, Red Team, independent SCC reviewer |

Each endpoint has its own provider, exact API model identifier, process, context and VRAM. No multi-GPU model loading or VRAM aggregation is configured. The model-family labels above identify the intended assignment; at startup, CAYU must compare the configured model ID with the exact `data[].id` returned by each server. Do not infer the API model ID from the GGUF filename.

Phase 1 launches Strategy, Technical and Financial as independent workflow steps. Strategy and Financial use the RTX 3060 endpoint; Technical uses the RTX A400 endpoint. The 3060 server controls its own request parallelism. Phase 2 runs Red Team on the A400. Phase 3 runs Integrator on the 3060, followed by the independent SCC reviewer on the A400 before deterministic contract verification.

## 1. Verify both model servers

~~~bash
curl --fail --silent --show-error http://127.0.0.1:11810/health
curl --fail --silent --show-error http://127.0.0.1:11811/health
curl --fail --silent --show-error http://127.0.0.1:11810/v1/models
curl --fail --silent --show-error http://127.0.0.1:11811/v1/models
nvidia-smi
~~~

Copy the exact `data[].id` from each `/v1/models` response. Confirm from `nvidia-smi` that the server process mapped to port 11810 is using the RTX 3060 and the process mapped to port 11811 is using the RTX A400. A healthy HTTP endpoint alone does not prove GPU affinity or successful inference.

## 2. Configure CAYU

From `SCC-CAYU/cayu-app`, configure the two GPU endpoints and the SCC credentials:

~~~bash
export SCC_OPC_GPU3060_BASE_URL="http://127.0.0.1:11810/v1"
export SCC_OPC_GPU3060_MODEL="<exact data[].id from 11810/v1/models>"
export SCC_OPC_GPU_A400_BASE_URL="http://127.0.0.1:11811/v1"
export SCC_OPC_GPU_A400_MODEL="<exact data[].id from 11811/v1/models>"

export CAYU_SCC_DISPATCH_TOKEN="<shared machine-to-machine secret>"
export SCC_API_BASE_URL="http://127.0.0.1:<SCC_API_PORT>"
export SCC_API_BEARER_TOKEN="<CAYU read-only service credential>"
export SCC_API_TIMEOUT_SECONDS="5"

export CAYU_OPERATOR_USERNAME="operator"
export CAYU_OPERATOR_PASSWORD="<strong deployment password>"
~~~

Use HTTPS for non-loopback network connections. Plain HTTP to a non-loopback SCC host requires the explicit internal-network opt-in `SCC_API_ALLOW_INTERNAL_HTTP=true`; do not use that option across an untrusted network.

## 3. Start the CAYU HTTP server

In the first terminal:

~~~bash
cd /path/to/SCC-CAYU/cayu-app
uv run --no-sync cayu serve --host 127.0.0.1
~~~

The CAYU server exposes the authenticated machine route `POST /app/internal/scc/opportunity-evaluations`. It requires `Authorization: Bearer $CAYU_SCC_DISPATCH_TOKEN`. The normal CAYU operator BasicAuth credentials are also required for the non-development server.

## 4. Start the one opportunity worker

In a second terminal, use the same repository, environment and CAYU database:

~~~bash
cd /path/to/SCC-CAYU/cayu-app
uv run --no-sync cayu worker opportunity
~~~

The single worker checks that all six model contributions are registered and both GPU endpoints return the configured exact model IDs before it claims a task. It processes one opportunity at a time, uses a 300-second lease, a one-hour handler timeout and abandoned-task reconciliation after 120 seconds, with at most two restarts.

The server and worker must use the same CAYU database and ArtifactStore. If `CAYU_DATABASE_URL` is set, it must be identical in both processes; otherwise both must resolve to the same local database path.

## 5. Configure SCC dispatch

In the SCC process:

~~~bash
export CAYU_SCC_DISPATCH_URL="http://127.0.0.1:<CAYU_PORT>/app/internal/scc/opportunity-evaluations"
export CAYU_SCC_DISPATCH_TOKEN="<same shared machine-to-machine secret>"
~~~

SCC creates and authorizes the operation, reserves the deterministic CAYU runtime task identity through its fenced dispatch-intent lifecycle, and then submits the task. CAYU independently reads the authorization and intent from SCC before model execution. SCC remains the authority; CAYU does not create or approve authorizations.

## 6. Expected execution

- Both `/v1/models` endpoints are reachable and their model IDs match the configured values.
- The three independent judges, Red Team, integrator and independent SCC reviewer execute in their assigned GPU groups.
- The workflow verifies and publishes the dossier to CAYU ArtifactStore, then reads it back.
- SCC independently verifies the operation, authorization, dispatch intent, artifact identity and digests.
- SCC reconciles actual token usage. Missing or unmeasured usage is incomplete, not zero.
- The dossier remains pending SCC governance review. Funding and external side effects remain unauthorized.

## 7. Failure handling

- GPU preflight failure: do not submit work. Check each model server, port, `/health`, `/v1/models`, exact model ID and `nvidia-smi` device mapping.
- SCC API unavailable or authorization mismatch: the CAYU worker must fail closed; do not bypass the adapter.
- CAYU task failure: inspect the durable task and workflow session. Retry only through the same SCC dispatch intent and deterministic task ID.
- Artifact readback or digest mismatch: SCC must reject the dossier and must not settle the token reservation.
- Timeout: preserve the SCC operation, dispatch intent and CAYU task for reconciliation. Do not delete or reset either database.

A passing GitHub Actions suite validates code contracts only. It does not prove live GPU inference, concurrent throughput, driver stability, structured-output quality or production service isolation. The first live run must be followed by review of worker logs, both model-server logs and `nvidia-smi` telemetry.

## 8. Identidad de workload, claim y ejecutor

No confundir estas identidades:
- `workload principal`: identidad autenticada por SCC para las mutaciones del ciclo de dispatch (claim, submission-started y runtime-submission).
- `CAYU worker_id`: identidad nativa del worker que reclama y ejecuta la Task de CAYU.
- `claim_generation`: generación nativa del claim, necesaria para distinguir una ejecución actual de un claim anterior o sustituido.

El puente usa el Bearer de servicio SCC más un token HMAC de workload de corta duración por petición. Variables requeridas en el proceso de dispatch:
- `SCC_WORKLOAD_KEY_ID`
- `SCC_WORKLOAD_HMAC_SECRET` (mínimo 32 bytes)
- `SCC_WORKLOAD_ISSUER`
- `SCC_WORKLOAD_PRINCIPAL_ID`
- `SCC_WORKLOAD_MOTOR_ID`
- `SCC_WORKLOAD_TOKEN_AUDIENCE` (por defecto `scc-workload-api`)

El binding de Motor Registry debe estar ACTIVE y coincidir con key, issuer, principal y motor configurados en SCC. No generar un principal nuevo por petición. No incluir secretos HMAC en payloads, prompts, logs ni argumentos visibles.

El worker CAYU no debe presentarse ante SCC como si fuera el workload principal. El recibo de ejecución correlaciona la identidad nativa del worker y `claim_generation` con la Task nativa, el resultado durable y el recibo. Si no coinciden, SCC rechaza la evidencia y la reconciliación.

## 9. Revocación, cancelación y evidencia remota

La prueba de revocación/cancelación se ejecuta solo después de que el camino exitoso haya pasado. Debe usar una segunda operación de prueba, identificada por autorización, intent y Task exactos.

1. Iniciar una operación controlada con duración suficiente para observar su fase.
2. Confirmar en SCC y CAYU los IDs exactos de autorización, dispatch intent y Task.
3. Revocar la autorización en SCC y solicitar la cancelación mediante la interfaz nativa de CAYU 0.28.0.
4. Confirmar que el worker observa la cancelación persistida y que el workflow no avanza a una fase posterior.
5. Confirmar el estado terminal durable de la Task y conservar logs del worker y del proveedor de inferencia.
6. Verificar que no se creó una segunda Task para el mismo intent.

**No declarar terminada la inferencia remota solo porque se cerró el stream HTTP del cliente.** Si el proveedor no ofrece evidencia verificable de terminación remota, registrar el resultado como “cancelación del cliente confirmada; terminación remota no demostrada”. No inferir cancelación de generación a partir de la desconexión del cliente.

Los fallos de SCC, expiración/revocación de autorización, identidad incorrecta, lease vencido o discrepancia de recibo deben bloquear la continuación (fail-closed). La recuperación se hace con el mismo intent y la misma identidad de Task; no borrar ni reiniciar los almacenes SQLite para ocultar estados ambiguos.
