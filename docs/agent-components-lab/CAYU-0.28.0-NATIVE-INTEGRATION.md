# CAYU 0.28.0 — native runtime integration contract

**Status:** API surface verified against upstream tag `v0.28.0`; SCC adapter and live execution are NOT yet implemented or validated.

## Immutable upstream reference

- Repository: https://github.com/cayu-dev/cayu
- Tag: `v0.28.0`
- Tag commit: `c4403f0538ee41123dffa1184b633f5084ce968d`
- `pyproject.toml` reports package version `0.28.0`.

## Verified native seams

| Concern | CAYU 0.28.0 source | Verified contract |
|---|---|---|
| Agent identity | `src/cayu/agents.py` | `AgentSpec` has `name`, `model`, optional `provider_name`, `system_prompt`, metadata and provider options. |
| Agent registration | `src/cayu/_application_registration_entrances.py` | `CayuApp.register_agent(spec, *, tools, tool_policy, ...)`; tool policy and tools are arguments to registration, not fields in `AgentSpec`. |
| Task declaration | `src/cayu/tasks/types.py` | `TaskTypeSpec(name, description, agent_name, input_schema)`; input schema is checked as Draft 2020-12 and remote references are rejected. |
| Task registration | `src/cayu/applications.py` | `register_task_type(spec)` declares a task type; it does not start or schedule work. |
| Task creation | `src/cayu/tasks/creation.py` | `TaskCreate` includes task type, input, assigned agent, idempotency/retry and work-contract fields. |
| Worker execution | `src/cayu/tasks/worker.py` | `run_task_worker(app, task_store, handler, *, worker_id, query, ...)`; handlers receive `(app, task, worker_id)`. |
| Session execution | `src/cayu/sessions/requests.py` | `RunRequest` binds agent, messages and optional task id, worker id and exact lease expiry. |

Source references:
- https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/agents.py
- https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/_application_registration_entrances.py
- https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/tasks/types.py
- https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/applications.py
- https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/tasks/creation.py
- https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/tasks/worker.py
- https://github.com/cayu-dev/cayu/blob/v0.28.0/src/cayu/sessions/requests.py

## Intended three-agent mapping

| Logical role | CAYU agent name | Task type | Permission boundary |
|---|---|---|---|
| Prompt Engineering Agent | `acl_prompt_engineer` | `acl.prompt_engineer` | Read inventory/source metadata; write only its prompt artifact. |
| Component Evaluation Agent | `acl_component_evaluator` | `acl.component_evaluate` | Read-only source inspection; write only the component's evaluation artifacts. Functional tests remain disabled unless separately authorized. |
| Evaluation Evidence Reviewer | `acl_evidence_reviewer` | `acl.evidence_review` | Read-only access to submitted evaluation evidence; write only review outputs. Cannot edit evaluator artifacts or source repositories. |

These are proposed stable runtime identifiers, not yet registered names.

## Required task envelope

Every task must carry and validate:
- `schema_version`, `project_id`, `request_id`, `component_id`;
- exact component source URL, commit and local path (identity must already be verified);
- role/task type and immutable prompt/profile version;
- SCC authorization reference, decision digest, scope and expiry;
- input artifact references and output namespace;
- execution mode (`STATIC_READ_ONLY` by default), resource/time limits and correlation ID.

Reject missing, expired, cross-project, mismatched-digest or wrong-role authorization. Do not accept a caller-supplied worker name as proof of identity.

## Dispatch sequence

1. SCC authenticates the principal and authorizes the exact project, component, role, action, input digest and output namespace.
2. The SCC adapter persists the approval/dispatch intent and passes a signed or otherwise trusted, verifiable authorization reference to the CAYU task boundary. The actual SCC authentication endpoint is not yet established in this repository branch.
3. CAYU task creation validates the registered task type and queues the request.
4. A CAYU native `run_task_worker` handler validates the task envelope and rechecks the SCC authorization before constructing a task-bound `RunRequest`.
5. The agent runs under its own `AgentSpec.system_prompt`, model/provider configuration and narrow tool policy.
6. The handler records output artifact references, status, model/runtime identity and evidence digest. SCC records the authoritative decision and lifecycle transition.
7. The reviewer consumes a frozen evaluator submission; reviewer output cannot mutate the submission.

## Stop conditions before live activation

- The local SCC service's trusted principal/authentication and decision endpoint must be identified and verified. A bearer token or body-supplied worker ID alone is not proof of principal identity.
- The local CAYU 0.28.0 installation, app factory, provider/model mapping, task store and worker lifecycle must be verified on the target host.
- The runtime adapter must be tested against the installed CAYU 0.28.0 package and the actual SCC decision service.
- Model routing must use configured CAYU providers; do not assume the model names or API endpoints.
- No functional component tests, source mutations, external network access, or production integration are enabled by this contract.
- Do not activate all 23 queue items. The first run is one identity-verified pilot component.

## Current result

The upstream CAYU 0.28.0 registration and worker APIs are confirmed from source. This document does not claim that the three agents are registered, that a worker is running, or that SCC authorization is wired. The local host must run the read-only API preflight script before implementation/activation proceeds.
