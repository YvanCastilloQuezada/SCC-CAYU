# SCC-CAYU 0.28.0 — dual-GPU opportunity runbook

## Fixed routing

Two independent `ik_llama.cpp` OpenAI-compatible servers:

| GPU | Endpoint | Model family | Assigned agents |
|---|---|---|---|
| RTX 3060 12 GB | `http://127.0.0.1:11810/v1` | Gemma 4 12B | Strategy, Financial, Integrator |
| RTX A400 4 GB | `http://127.0.0.1:11811/v1` | Gemma 4 E2B | Technical, Red Team |

Each endpoint has its own provider, model identifier, process, context and VRAM. No multi-GPU model loading or VRAM aggregation is configured.

Phase 1 launches Strategy, Technical and Financial as independent workflow steps. Strategy and Financial use the RTX 3060 endpoint; Technical uses the RTX A400 endpoint. The 3060 server controls its own request parallelism. Phase 2 runs Red Team on the A400. Phase 3 runs Integrator on the 3060.

## 1. Verify both model servers

~~~bash
curl --fail --silent --show-error http://127.0.0.1:11810/health
curl --fail --silent --show-error http://127.0.0.1:11811/health
curl --fail --silent --show-error http://127.0.0.1:11810/v1/models
curl --fail --silent --show-error http://127.0.0.1:11811/v1/models
~~~

Copy the exact `data[].id` from each `/v1/models` response. Do not assume the GGUF filename or filesystem path is the API model ID.

## 2. Configure CAYU

From `SCC-CAYU/cayu-app`, configure the GPU endpoints and the SCC credentials:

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
uv run --no-sync python -m operations.opportunity_worker
~~~

The single worker checks that all five agents are registered and both GPU endpoints return the configured exact model IDs before it claims a task. It processes one opportunity at a time, uses a 300-second lease, a one-hour handler timeout and abandoned-task reconciliation after 120 seconds, with at most two restarts.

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
- The five agents execute in their assigned GPU groups.
- The workflow verifies and publishes the dossier to CAYU ArtifactStore, then reads it back.
- SCC independently verifies the operation, authorization, dispatch intent, artifact identity and digests.
- SCC reconciles actual token usage. Missing or unmeasured usage is incomplete, not zero.
- The dossier remains pending SCC governance review. Funding and external side effects remain unauthorized.

## 7. Failure handling

- GPU preflight failure: do not submit work. Check each model server, port, `/health`, `/v1/models` and exact model ID.
- SCC API unavailable or authorization mismatch: the CAYU worker must fail closed; do not bypass the adapter.
- CAYU task failure: inspect the durable task and workflow session. Retry only through the same SCC dispatch intent and deterministic task ID.
- Artifact readback or digest mismatch: SCC must reject the dossier and must not settle the token reservation.
- Timeout: preserve the SCC operation, dispatch intent and CAYU task for reconciliation. Do not delete or reset either database.

A passing GitHub Actions suite validates code contracts only. It does not prove live GPU inference, concurrent throughput, driver stability, structured-output quality or production service isolation. The first live run must be followed by review of worker logs, both model-server logs and `nvidia-smi` telemetry.
