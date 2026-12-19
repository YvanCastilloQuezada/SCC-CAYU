# SCC-CAYU 0.28.0 — dual-GPU opportunity runbook

## Fixed routing

The application uses two independent `ik_llama.cpp` OpenAI-compatible servers:

| GPU | Endpoint | Model family | Assigned agents |
|---|---|---|---|
| RTX 3060 12 GB | `http://127.0.0.1:11810/v1` | Gemma 4 12B | Strategy, Financial, Integrator |
| RTX A400 4 GB | `http://127.0.0.1:11811/v1` | Gemma 4 E2B | Technical, Red Team |

The routing is declared in `cayu-app/agents/opportunity_gpu_registration.py`. Each endpoint has its own provider, model identifier, process, context and VRAM. No multi-GPU model loading or VRAM aggregation is configured.

Phase 1 launches Strategy, Technical and Financial as three independent workflow steps. Strategy and Financial use the 3060 provider; Technical uses the A400 provider. The 3060 server's own parallel limit controls whether its two requests run or queue. Phase 2 runs Red Team on the A400. Phase 3 runs Integrator on the 3060.

## 1. Verify the inference servers

Both llama servers must already be running and bound to loopback. Check each endpoint:

~~~bash
curl --fail --silent --show-error http://127.0.0.1:11810/health
curl --fail --silent --show-error http://127.0.0.1:11811/health
curl --fail --silent --show-error http://127.0.0.1:11810/v1/models
curl --fail --silent --show-error http://127.0.0.1:11811/v1/models
~~~

Copy the exact `data[].id` from each `/v1/models` response. Do not assume it is the GGUF path or filename.

## 2. Configure the CAYU gateway process

From `SCC-CAYU/cayu-app`, in the same Unix account that runs SCC:

~~~bash
export CAYU_IPC_SOCKET="$HOME/.local/run/scc-cayu/opportunity.sock"
export CAYU_IPC_ALLOWED_UID="$(id -u)"
export SCC_OPC_GPU3060_BASE_URL="http://127.0.0.1:11810/v1"
export SCC_OPC_GPU3060_MODEL="<exact data[].id from 11810/v1/models>"
export SCC_OPC_GPU_A400_BASE_URL="http://127.0.0.1:11811/v1"
export SCC_OPC_GPU_A400_MODEL="<exact data[].id from 11811/v1/models>"
uv run --no-sync python -m integrations.ipc_server
~~~

Keep this process running. It creates the Unix socket with mode 0600 and checks the peer UID. The current boundary is per Unix account, not per process; use a dedicated service account for production.

## 3. Start the dedicated CAYU worker

Open a second terminal. Use the same repository, Unix account, socket/GPU environment and CAYU database configuration:

~~~bash
cd /path/to/SCC-CAYU/cayu-app
export CAYU_IPC_SOCKET="$HOME/.local/run/scc-cayu/opportunity.sock"
export CAYU_IPC_ALLOWED_UID="$(id -u)"
export SCC_OPC_GPU3060_BASE_URL="http://127.0.0.1:11810/v1"
export SCC_OPC_GPU3060_MODEL="<exact data[].id from 11810/v1/models>"
export SCC_OPC_GPU_A400_BASE_URL="http://127.0.0.1:11811/v1"
export SCC_OPC_GPU_A400_MODEL="<exact data[].id from 11811/v1/models>"
uv run --no-sync cayu worker opportunity
~~~

The IPC `health` operation preflights both model lists and returns the exact IDs in `gpu_models`; SCC checks this before it asks for the human authorization. The worker repeats the same preflight before claiming work. It requires all five registered agents and one local ArtifactStore. It processes one opportunity task at a time, holds a 300-second lease, and allows up to two abandoned-task restarts.

The gateway and worker must use the same CAYU database and artifact store. If `CAYU_DATABASE_URL` is set, it must be identical in both processes. Otherwise both must resolve to the same `cayu-app/data/cayu.db`.

## 4. Run the SCC-governed example

The SCC branch `feat/copilot-http-integration-hardening` contains:

`examples/run_dual_gpu_opportunity.py`

The example uses a new isolated SCC SQLite database by default. From the SCC checkout:

~~~bash
cd /path/to/SCC
export PYTHONPATH=src
export CAYU_IPC_SOCKET="$HOME/.local/run/scc-cayu/opportunity.sock"
uv run python examples/run_dual_gpu_opportunity.py --principal-id "<authenticated-SCC-owner-principal>"
~~~

The script creates a project, task and published one-task plan. It prints the exact scope and token ceiling, then requires the human operator to type `AUTORIZO`. Only then does SCC persist the time-limited authorization, create the governed operation, submit it to CAYU, wait for terminal completion, independently read/verify the dossier and reconcile measured token usage.

The default demo database is `./var/scc-cayu-dual-gpu-demo.sqlite3`. If it already exists, the script refuses to overwrite or reset it; choose a new `--database` path. It does not modify an existing production SCC database.

## 5. Expected successful result

A successful run must show:

- CAYU IPC health reports task type `scc.opportunity.evaluate`.
- Both `/v1/models` endpoints are reachable and each configured model id matches its own server.
- Three independent first-phase agents complete, followed by Red Team and Integrator.
- CAYU publishes and reads back the exact dossier bytes.
- SCC verifies operation identity, receipt, artifact metadata, content digest, dossier digest and all five usage records.
- Reconciliation returns `RECONCILED` and records actual measured tokens.
- The final dossier remains `PENDING_SCC_DECISION`; human decision is required, funding is not authorized and external side effects are false.

## 6. Failure interpretation

- GPU preflight failure: do not submit work. Check the server process, port, `/health`, `/v1/models`, and exact model id.
- CAYU task failure: inspect the CAYU worker output and task record. Do not resubmit under a new idempotency key until the original operation is understood.
- Missing usage or `measurement_status=INCOMPLETE`: SCC must not settle the token reservation.
- Artifact readback/digest mismatch: SCC must not accept the dossier or settle the reservation.
- Timeout: the script leaves the durable operation and CAYU task intact for inspection; it does not delete or reset either database.

A passing GitHub Actions suite validates code contracts only. It does not prove local GPU inference, concurrent GPU performance, driver stability, actual Gemma structured-output behavior or production service isolation. The first live run must be followed by review of CAYU task logs, both llama-server logs and `nvidia-smi` telemetry.
