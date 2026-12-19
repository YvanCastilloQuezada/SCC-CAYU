# SCC-CAYU opportunity worker

## Authority and trust

- SCC is the sole authority for project identity, authorization, budgets, approvals, lifecycle transitions and acceptance.
- CAYU owns durable task execution, worker leases, the five-phase workflow, child sessions and artifact publication.
- CAYU does not approve investment, funding, contracts, purchases, deployments, publication or other external side effects.
- The authorization_ref is a reference supplied by SCC. CAYU validates its presence and binds it to the task; it does not cryptographically validate the SCC receipt. SCC must authenticate the initiating principal and verify the receipt before calling the local gateway.

## Local IPC gateway

The CAYU-side Unix-domain socket gateway is implemented in integrations/ipc_server.py.

- Protocol: newline-delimited JSON, version 1.
- Operations: health, submit_task, and inspect_task.
- Authentication: Linux SO_PEERCRED checks the peer UID against CAYU_IPC_ALLOWED_UID.
- The current implementation requires the allowed UID to equal the CAYU server process UID and creates the socket with mode 0600. Its parent directory must be owned by that UID and must not be group/world writable.
- This authenticates the local Unix account, not an individual process. Any process running under the same UID can connect. For a production trust boundary, run SCC and CAYU under a dedicated OS service account; do not treat same-UID IPC as per-process authentication.
- The gateway does not expose a public HTTP route. Do not expose the socket through a network proxy.

Start the gateway from cayu-app:

~~~bash
CAYU_IPC_SOCKET=/run/scc-cayu/opportunity.sock \
CAYU_IPC_ALLOWED_UID="$(id -u)" \
uv run --no-sync python -m integrations.ipc_server
~~~

The socket parent directory must already be suitable for the configured service UID. A service manager can create it with owner-only permissions before starting the gateway.

SCC submits a task using submit_task. It can query the durable result using inspect_task, which is a polling interface; a push callback/notification channel is not implemented. The SCC client must correlate the returned runtime execution ID with its own operation ID and task ID.

## Task and worker lifecycle

- CAYU task type: scc.opportunity.evaluate.
- The task input binds project, plan, SCC task, request, authorization reference, actor, action and canonical payload digest.
- The CAYU task ID is deterministic from project_id and operation_id. Identical submissions return the existing task; reuse of the same operation identity with different content conflicts.
- Project-scoped CAYU access allows read, create, modify and execute only for the matching project_id; it does not grant task deletion or label mutation.
- The task is restartable with at most two worker-loss restarts.

Run the dedicated worker from cayu-app in a separate process:

~~~bash
uv run --no-sync cayu worker opportunity
~~~

The IPC server and worker must use the same CAYU_DATABASE_URL or the same local data/cayu.db database. The worker is intentionally single-process and claims only the opportunity task type. It uses a 300-second lease, one active opportunity at a time, a one-hour handler timeout, and abandoned-task reconciliation after 120 seconds.

The worker captures EventType.WORKFLOW_COMPLETED and calls complete_managed_task under the claim generation it received. A failed handler is terminalized by CAYU's worker loop. The workflow session ID is stable for a task, allowing CAYU's workflow journal to replay completed child sessions after a restart.

Do not propagate the parent task ID/worker lease through StepRunOptions to the five agent steps. Each step owns a distinct child session; CAYU binds a task to one session. The worker holds the task lease while awaiting the workflow.

## Five-phase workflow and artifacts

1. Three independent assessments run as separate workflow steps.
2. Red Team challenges the immutable original opinions.
3. The integrator synthesizes the opinions while preserving disagreements and adversarial findings.
4. The workflow verifies the dossier contract and canonical digests.
5. The workflow publishes the dossier to the registered CAYU ArtifactStore, reads the exact bytes back, and emits a governance-ready receipt.

The receipt must retain human_decision_required=true, funding_authorized=false, and external_side_effects_allowed=false.

## SCC responsibilities still pending

The CAYU gateway and worker are implemented, but the SCC-side client/service integration is not part of this repository change. SCC must:

1. Authenticate the human/service principal and verify the exact authorization receipt before submit_task.
2. Persist the returned CAYU runtime execution ID against the SCC operation.
3. Poll inspect_task (or later use an explicitly implemented callback) and validate operation, task, project and actor identity.
4. Retrieve the referenced artifact from the configured artifact store and independently verify the dossier digest and exact content.
5. Retain the expected digest independently and record the human decision in SCC's governance ledger.

No end-to-end run against the live RTX 3060/A400 model servers or live SCC API is claimed by the CI suite. The worker unit test uses a fake workflow; ArtifactStore tests use a local test store. Production readiness still requires a real GPU-backed run, an SCC client integration, and recovery testing across process interruption.
