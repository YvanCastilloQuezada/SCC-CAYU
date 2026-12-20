# SCC-CAYU Cockpit — workflow and workspace model

## 1. Purpose

Extend the existing operator-cockpit direction into a unified project workspace. Preserve the established five-zone layout: information rail (left), flexible central workspace (one or two panes), configuration rail (right, inner), and persistent copilot rail (right, outer) with its composer anchored at the bottom.

This is a UI and orchestration surface. It does not replace SCC, CAYU, OpenCode, ECC, or IA-LAB, and it must not become a second execution engine or authority store.

## 2. Permanent workspace geometry

1. **Left information rail** — read-oriented context: selected project, route, current lifecycle stage, stage history, participants, dependencies, activity and evidence links.
2. **Central workspace** — one or two independently selectable surfaces. Support single-pane, split-pane, resize, maximize/restore, and return to previous split.
3. **Right configuration rail** — controls and editable parameters for the currently selected project, stage, agent, task, runtime, or view. Show current value, proposed value, validation, authorization requirement, and apply result.
4. **Right copilot rail** — persistent conversation, plan, tool activity, agent handoffs, approvals requested, errors, and results. Keep the request composer anchored at the bottom.
5. **Top navigation/status** — project switcher, module navigation, active route, lifecycle stage, service connectivity and operator identity.

The rails remain present when navigating between SCC, CAYU, OpenCode/ECC, and IA-LAB views. Their contents are contextual, not fixed to a single subsystem.

## 3. Project entry routes

Every project must be created or opened through an explicit route:

### Route A — New project

1. Capture the request and intended outcome.
2. Create the project record and classify scope.
3. SCC establishes identity, policy context, authorization boundaries, and initial risk constraints.
4. Agents research, analyze, and produce the preliminary proposal (anteproyecto).
5. Review and accept/reject the preliminary proposal.
6. CAYU plans and dispatches approved tasks.
7. OpenCode with its already-installed ECC capabilities performs engineering tasks when required.
8. Validate deliverables, reconcile evidence, and present the stage result for acceptance.

### Route B — Existing project / recovery

1. Identify the project and its authoritative sources.
2. Inventory repositories, branches, worktrees, files, services, databases, artifacts, and current state.
3. Preserve local/uncommitted/unique work; identify backups and dependencies before any destructive action.
4. SCC evaluates provenance, integrity, risks, permissions, and recovery boundaries.
5. Agents produce a gap analysis and recovery proposal.
6. Human/SCC-required approvals are obtained before protected or destructive operations.
7. CAYU schedules and executes approved recovery tasks.
8. OpenCode/ECC performs repairs and integration where appropriate.
9. Reconcile against the captured baseline; test, verify evidence, and report recovered, changed, missing, and unresolved items.

Route B must never assume that a repository is clean, that a branch is disposable, or that a component is already integrated. Destructive cleanup requires explicit evidence of integration, no remaining dependency, and no unique local work.

Each route is a configurable workflow template. Stages may be conditional, repeated, paused, rejected, or sent back for revision. The UI must not imply that all projects have identical stages.

## 4. Stage and result model

The selected project has a lifecycle timeline. Each stage records:

- stable stage ID, name, route, sequence and dependencies;
- owner/responsible subsystem and participating agents;
- entry criteria and authorization decision;
- status: not_started, ready, running, blocked, awaiting_approval, completed, failed, cancelled, or superseded;
- start/end timestamps and source timestamp;
- input references and baseline/version;
- activity/event references;
- output artifacts and evidence;
- validation/test results;
- reviewer/acceptance decision and rationale;
- next-stage eligibility and unresolved blockers.

A stage is not complete merely because a worker exits successfully. Completion requires its defined outputs and validation evidence. The cockpit must distinguish execution status from result acceptance.

## 5. Responsibility and execution composition

For each operation, show the actual participating composition, not a generic label:

- SCC only — governance, classification, policy evaluation, authorization, review or reconciliation.
- CAYU only — an operation executed by CAYU without an OpenCode worker.
- CAYU + OpenCode — CAYU coordinates/dispatches and OpenCode performs the coding work.
- SCC + CAYU — SCC governance decision plus CAYU execution.
- SCC + CAYU + OpenCode/ECC — governed CAYU operation using OpenCode and its existing ECC capabilities.
- Agents + CAYU — research/planning or other agent work coordinated through CAYU, where supported by the actual implementation.

Do not infer participation from a project setting. Derive it from linked authorization, task, worker, session and event records. Show each participant's role, current state, start/end time, and evidence reference.

ECC is a capability set already integrated with OpenCode in the user's environment. Discover and consume it through the existing OpenCode integration; do not clone or recreate its skills/catalog.

## 6. Stage result ledger

Provide a dedicated result view for each stage with separate sections:

1. **SCC result** — classification, governance checks, decisions, approvals, limits, risks and audit evidence.
2. **Agent result** — research, analysis, alternatives, preliminary proposal, assumptions, confidence/limitations and referenced sources.
3. **CAYU result** — plan, task graph, dispatch, execution summary, retries, cancellation/recovery and task outcomes.
4. **OpenCode/ECC result** — repository/worktree, session summary, files changed, diffs, tests, tool/skill usage and engineering evidence.
5. **Integrated stage result** — consolidated deliverables, acceptance criteria, unresolved issues, next-stage recommendation and explicit acceptance state.

Keep subsystem outputs individually attributable. Consolidation must not erase disagreement, provenance, or failed/partial results.

## 7. Central pane contracts

Each central pane is a host for a registered view, not a fixed AI A/AI B slot. Examples include:

- project overview / lifecycle dashboard;
- SCC governance case and decision history;
- CAYU task graph, workflow, worker and execution stream;
- OpenCode session conversation, terminal/log stream, diff and test results;
- IA-LAB model comparison, GPU telemetry and inference stream;
- stage result and artifact review.

The user can select a view independently in Pane A and Pane B. The layout manager supports one pane or two panes, adjustable split ratio, maximize/restore, and saved per-project workspace preferences. IA-LAB remains an independent system accessed through a verified adapter; its model/GPU lab is not reimplemented inside SCC-CAYU.

## 8. Copilot interaction contract

The copilot composer submits an intent with the current project, route, stage, selected pane context and relevant artifact references. The copilot must:

- clarify only genuinely missing critical information;
- produce an inspectable plan before consequential work;
- identify which systems/agents will participate;
- request SCC authorization when required;
- show progress and handoffs from authoritative events;
- expose partial outputs and failures;
- support cancellation through the owning execution system;
- distinguish proposed, running, completed, verified and accepted results.

A conversation message is not proof that an operation ran. A local socket close is not proof that remote work stopped. Use CAYU's native task cancellation lifecycle and SCC governance/revocation semantics.

## 9. Data and integration rules

- SCC is authoritative for governance, identity, policies, authorization, limits, revocation, audit and reconciliation.
- CAYU 0.28.0 is authoritative for execution lifecycle: agents, tasks, workers, workflows, sessions, cancellation and recovery.
- OpenCode is authoritative for its coding sessions and engineering outputs; ECC remains in its existing installation.
- IA-LAB is an independent system and authoritative for its own model-lab/runtime/evaluation capabilities.
- The cockpit consumes typed, authenticated service adapters and source timestamps.
- No direct writes to another subsystem's database.
- No fabricated metrics, activity, statuses, agents, stage results or completion claims.
- Show stale, unavailable, partial and unauthorized states explicitly.
- Never expose service tokens or secrets in browser-delivered code.

## 10. Implementation sequence

1. Inspect and preserve the existing IA-LAB cockpit frontend and its current working tree; do not replace it with the separate static cockpit mockup.
2. Extract its five-zone shell and make central-pane layout stateful and configurable.
3. Add project selector and explicit Route A / Route B intake.
4. Add lifecycle timeline and stage result ledger using typed mock fixtures clearly marked as design fixtures only; do not present them as live service data.
5. Define typed adapter contracts for SCC, CAYU, OpenCode and IA-LAB.
6. Connect read-only data sources and verify provenance/timestamps.
7. Add governed actions only after authorization and cancellation contracts pass tests.
8. Add integration tests for both routes, stage transitions, participant composition, partial failures, cancellation, recovery and acceptance.
9. Preserve independent IA-LAB deployment and reuse its views through integration rather than duplicating its runtime.

## 11. Acceptance criteria

- The five-zone layout remains stable across modules.
- Central workspace supports one/two panes, resize and maximize/restore.
- Every project visibly identifies Route A or Route B.
- The current lifecycle stage and next gate are always visible.
- SCC, agent, CAYU and OpenCode/ECC outputs are separately attributable.
- The actual execution composition is shown from evidence, not guessed.
- Stage completion and stage acceptance are separate states.
- Route B protects existing work and requires evidence before destructive cleanup.
- No subsystem's authority or execution engine is duplicated.
- Unavailable integrations are clearly identified; the UI never fabricates operational truth.
