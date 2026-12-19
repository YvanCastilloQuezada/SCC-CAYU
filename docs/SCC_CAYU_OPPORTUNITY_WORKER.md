# SCC-CAYU opportunity worker

## Authority and trust

- SCC is the sole authority for project identity, authorization, budgets, approvals, lifecycle transitions and acceptance.
- CAYU owns durable task execution, worker leases, the five-phase workflow, child sessions and artifact publication.
- CAYU does not approve investment, funding, contracts, purchases, deployments, publication or other external side effects.
- The authorization_ref is a reference supplied by SCC. CAYU binds it to the durable task and operation digest. SCC independently resolves and verifies the reference against its durable ExecutionGovernanceStore before dispatch.

## Local IPC gateway

The CAYU-side Unix-domain socket gateway is implemented in integrations/ipc_server.py.

- Protocol: newline-delimited JSON, version 1.
- Operations: health, submit_task, inspect_task, and read_artifact. Health also verifies both live GPU model IDs and returns them in `gpu_models`; SCC refuses to authorize the demo if either model endpoint is unavailable or mismatched.
- Authentication: Linux SO_PEERCRED checks the peer UID against CAYU_IPC_ALLOWED_UID.
- The current implementation requires the allowed UID to equal the CAYU server process UID and creates the socket with mode 0600. Its parent directory must be owned by that UID and must not be group/world writable.
- This authenticates the local Unix account, not an individual process. Any process running under the same UID can connect. For a production trust boundary, run SCC and CAYU under a dedicated OS service account; do not treat same-UID IPC as per-process authentication.
- The gateway does not expose a public HTTP route. Do not expose the socket through a network proxy.
- submit_task verifies the SCC operation digest over exactly project_id, task_id, actor_id, action and payload, matching SCC SQLiteStore.digest_operation_request.
- inspect_task requires the persisted project, operation, SCC task and actor identity. The gateway returns the bound SCC envelope with the task result.
- read_artifact requires the same task identity and an artifact_id from the published receipt. CAYU checks the receipt, artifact-store identity, metadata and content SHA-256 before returning base64 content. The current artifact transfer cap is 512 KiB so the response remains within the default 1 MiB IPC frame limit.

Start the gateway from cayu-app:

~~~bash
export CAYU_IPC_SOCKET="$HOME/.local/run/scc-cayu/opportunity.sock"
export CAYU_IPC_ALLOWED_UID="$(id -u)"
uv run --no-sync python -m integrations.ipc_server
~~~

The gateway creates its socket parent directory with owner-only permissions. SCC and CAYU must run under the same Unix UID with the current implementation.

SCC submits a task using submit_task. It polls inspect_task for the durable task result, then calls read_artifact to obtain the exact published bytes. A push callback/notification channel is not implemented. The SCC client must correlate the returned runtime execution ID with its own operation ID and task ID.

## Task and worker lifecycle

- CAYU task type: scc.opportunity.evaluate.
- The task input binds project, plan, SCC task, request, authorization reference, actor, action and the canonical SCC operation payload digest.
- The CAYU task ID is deterministic from project_id and operation_id. Identical submissions return the existing task; reuse of the same operation identity with different content conflicts.
- Project-scoped CAYU access allows read, create, modify and execute only for the matching project_id; it does not grant task deletion or label mutation.
- The task is restartable with at most two worker-loss restarts.

Run the dedicated worker from cayu-app in a separate process:

~~~bash
uv run --no-sync cayu worker opportunity
~~~

The IPC server and worker must use the same CAYU_DATABASE_URL or the same local data/cayu.db database. The worker is intentionally single-process and claims only the opportunity task type. It uses a 300-second lease, one active opportunity at a time, a one-hour handler timeout, and abandoned-task reconciliation after 120 seconds.

The worker captures EventType.WORKFLOW_COMPLETED and calls complete_managed_task under the claim generation it received. A failed handler is terminalized by CAYU's worker loop. The workflow session ID is stable for a task, allowing CAYU's workflow journal to replay completed child sessions after a restart.

## Dual-GPU inference and five-agent assignment

The composition root registers two independent OpenAI-compatible providers and all five agents. It does not combine VRAM or create a multi-GPU model.

| Agent | Provider | Local endpoint | Model |
|---|---|---|---|
| `opc.strategy` | `opc_gpu3060` | `127.0.0.1:11810/v1` | Gemma 4 12B |
| `sdlc.financial_feasibility` | `opc_gpu3060` | `127.0.0.1:11810/v1` | Gemma 4 12B |
| `sdlc.committee_moderator` | `opc_gpu3060` | `127.0.0.1:11810/v1` | Gemma 4 12B |
| `sdlc.technical_feasibility` | `opc_gpu_a400` | `127.0.0.1:11811/v1` | Gemma 4 E2B |
| `sdlc.red_team` | `opc_gpu_a400` | `127.0.0.1:11811/v1` | Gemma 4 E2B |

The three independent assessments are submitted concurrently by CAYU. Two target the RTX 3060 endpoint and one targets the RTX A400 endpoint. The 3060 server may queue its two requests according to its own `--parallel` setting; CAYU does not override the server's GPU scheduling. Red Team then runs on the A400 and the Integrator on the 3060.

Required CAYU environment:

~~~bash
export SCC_OPC_GPU3060_BASE_URL="http://127.0.0.1:11810/v1"
export SCC_OPC_GPU3060_MODEL="<exact id returned by 11810/v1/models>"
export SCC_OPC_GPU_A400_BASE_URL="http://127.0.0.1:11811/v1"
export SCC_OPC_GPU_A400_MODEL="<exact id returned by 11811/v1/models>"
~~~

The model identifier must exactly match the `id` returned by that endpoint's OpenAI-compatible `GET /v1/models`. Do not assume the GGUF filesystem path is the API model id. The worker performs this live preflight for both endpoints before it starts claiming opportunity tasks. If either server is unavailable or a model id is wrong, the worker refuses to start rather than consuming a queued task.

Each model server retains its own independent context, KV cache, VRAM allocation and generation limit. The observed 2,048-token generation cap is per inference request, not the total SCC workflow token budget. SCC reserves the total workflow budget across all five steps.

## Reproducible SCC-to-CAYU demonstration

The SCC repository contains `examples/run_dual_gpu_opportunity.py`. It creates a separate demo SQLite database, creates a one-task project plan, asks the human owner to type `AUTORIZO`, records an exact-scope SCC authorization, submits through the native IPC gateway, waits for the five-agent workflow, reads and verifies the artifact, and reconciles measured token usage.

The script does not self-approve. It does not modify the production SCC database unless that database is explicitly supplied (the default is a new demo database path). It requires the CAYU IPC server and worker to be running, both GPU endpoints to pass the model preflight, and the SCC/CAYU repositories to be checked out at their corresponding integration branches.

The SCC approval is bound to project, published plan, task, principal, request content, allowed action, expiry and token ceiling. CAYU completion is not acceptance or permission for external side effects.

Do not propagate the parent task ID/worker lease through StepRunOptions to the five agent steps. Each step owns a distinct child session; CAYU binds a task to one session. The worker holds the task lease while awaiting the workflow.

## Five-phase workflow, usage and artifacts

1. Three independent assessments run as separate workflow steps.
2. Red Team challenges the immutable original opinions.
3. The integrator synthesizes the opinions while preserving disagreements and adversarial findings.
4. The workflow verifies the dossier contract and canonical digests.
5. The workflow publishes the dossier to the registered CAYU ArtifactStore, reads the exact bytes back, and emits a governance-ready receipt.

The task result includes a per-step usage record for strategic, technical, financial, red_team and integrator. It includes input, output, reasoning, cached-input, total-token, model-call and unmeasured-call counts. If any step has missing or unmeasured usage, measurement_status is INCOMPLETE; SCC must not settle a token reservation from incomplete usage.

The receipt must retain human_decision_required=true, funding_authorized=false, and external_side_effects_allowed=false. The artifact content digest covers the exact published JSON bytes; the dossier digest covers the canonical dossier body without digest_sha256.

## SCC-side integration

The SCC client and evidence-verification implementation is being maintained in the SCC repository branch feat/copilot-http-integration-hardening:

- src/scc_core/cayu_ipc.py resolves the inspection identity from SCC's persisted operation and implements submit_task, inspect_task and read_artifact.
- src/scc_core/cayu_native_integration.py wires the native transport and the opportunity evidence verifier.
- src/scc_core/cayu_evidence_verifier.py independently checks SCC identity, task status, the receipt, five-step measured token usage, artifact bytes and both digests.

That SCC branch is not merged into its base branch yet. The CAYU repository does not own SCC authorization or the human decision.

## Remaining production validation

- Run a real SCC-authorized opportunity through the SCC API, the Unix socket, the CAYU worker and the two local model endpoints.
- Verify that SCC persists the runtime execution ID, polls the terminal task, reads the artifact, recomputes both digests and reconciles measured tokens.
- Kill/restart the worker during an active task and verify lease recovery, stable workflow-session replay and no duplicate artifact acceptance.
- Run SCC and CAYU under a dedicated OS service account before treating the UID check as a production isolation boundary.

CI tests do not prove live GPU inference or the complete SCC-to-CAYU path. The worker unit test uses a fake workflow; ArtifactStore tests use a local test store.
