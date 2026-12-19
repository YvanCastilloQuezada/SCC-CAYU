# SCC-CAYU opportunity worker

## Execution contract

- SCC remains the authority for whether an opportunity evaluation is authorized.
- CAYU owns the durable task, worker lease, five-phase workflow execution, child sessions and artifact publication.
- The CAYU task type is scc.opportunity.evaluate.
- Its input binds project_id, plan_id, scc_task_id, request_id, authorization_ref, idea and context.
- The task ID is deterministic for project/plan/SCC-task identity. Identical enqueue retries return the existing task; changed content under that identity conflicts.
- The task is a restartable root queue task with a maximum of two worker-loss restarts.

## Worker lifecycle

Run the dedicated worker from cayu-app:

    uv run --no-sync cayu worker opportunity

The worker is intentionally single-process. It uses a 300-second task lease, one active opportunity at a time, a bounded one-hour handler duration, and abandoned-task reconciliation after 120 seconds. A task restart reuses the same workflow session ID, so CAYU's WorkflowJournal can replay completed child sessions. The worker captures EventType.WORKFLOW_COMPLETED and calls complete_managed_task exactly once after the workflow's terminal event.

Do not propagate the parent task ID/worker lease through StepRunOptions to the five agent steps. Each step owns a distinct child session; CAYU binds a task to one session. The worker holds the lease while awaiting the workflow.

## SCC ingress boundary

enqueue_scc_authorized_opportunity_evaluation is an internal CAYU adapter. It does not authenticate SCC and does not decide whether the request is authorized. Only an SCC-authenticated service that has already verified the authorization receipt may call it. Do not expose it directly through a public route. The authenticated SCC-to-CAYU transport and result callback are still pending.

## Artifact and governance boundary

The workflow publishes the verified dossier into the registered local ArtifactStore environment and reads the exact bytes back before emitting the receipt. The receipt states human_decision_required=true, funding_authorized=false and external_side_effects_allowed=false. SCC must retrieve the artifact, independently verify the content/dossier digests, retain the expected digest and record the human decision in its own governance ledger.
