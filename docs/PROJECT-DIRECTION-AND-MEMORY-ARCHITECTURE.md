# Project direction, lifecycle, and durable memory architecture

**Status:** Architecture assessment and target design; implementation not yet established  
**Date:** 2026-12-21  
**CAYU target:** 0.28.0  
**Repository baseline:** `main`  
**Related integration branch inspected:** `integration/scc-cayu-workload-identity-20261220`

## 1. Purpose

A software-producing system needs more than agents that can write code. It needs continuous project direction: a durable understanding of the intended product, its architecture, work breakdown, dependencies, milestones, decisions, risks, acceptance criteria, evidence, and current state.

This document distinguishes existing runtime capabilities from project-management responsibilities and defines the smallest coherent target architecture. It is an assessment and design record, not a claim that the complete Project Director has already been implemented.

## 2. Confirmed responsibility boundaries

| System/function | Responsibility | Must not become |
|---|---|---|
| SCC | Governance authority: identity, business/project authorization, policy, financial limits, human decisions, acceptance, governance audit. | A second runtime, task engine, or CAYU database client. |
| CAYU 0.28.0 | Operational runtime: agents, model providers, tasks, sessions, tools, workers, workflows, runtime budgets, memory/knowledge, approvals, recovery, execution evidence. | The source of SCC business authority. |
| Project Director (target capability) | Maintain the coherent project baseline and direct its lifecycle: objectives, scope, architecture, work breakdown, dependencies, milestones, risks, decisions, acceptance and replanning. | A competing orchestrator or an unrestricted executor. |
| Agent Director / team design | Assess agent needs, identify specialists, compose teams and prepare project/task-scoped agent context. | The owner of the project plan or business approval. |
| OpenCode / external coding agents | Perform delegated technical work through explicit, bounded execution interfaces. | Governance authority or a parallel task control plane. |
| SCC-CAYU Copilot | Conversational, transversal interface: understand requests, retrieve context, explain status, help formulate and coordinate work through authorized interfaces. | A parallel Project Director, policy engine, or worker scheduler. |

CAYU remains the operational coordination engine. The Project Director is a project-level responsibility within the governed operating model; it should reuse CAYU's native task/workflow/session facilities rather than create a second runtime.

## 3. Repository evidence and branch distinction

### 3.1 Default branch `main`

The inspected `main` documents establish:
- CAYU 0.28.0 as operational engine and SCC as governance layer (`README.md`, `ARCHITECTURE.md`).
- CAYU ownership of agents, tasks, sessions, workers, tools, knowledge, memory, approvals, recovery, evaluations and execution.
- SCC ownership of business/project governance, budgets, decisions, approvals, acceptance and oversight.
- A roadmap that still treats SCC governance integration as a future phase.
- A source-inspected CAYU 0.28.0 public resource-router mapping, explicitly not proof that the generated application mounts the router or that an SCC adapter exists (`docs/CAYU-0.28.0-SCC-INTERFACE-MAPPING.md`).
- A proposed SCC–CAYU integration contract, not an implementation.

The following paths were not present on `main` at inspection time:
- `packages/opc_agents/src/opc_agents/agent_director/__init__.py`
- `packages/opc_agents/src/opc_agents/agent_team.py`
- `packages/opc_agents/src/opc_agents/agent_need_assessment.py`
- `packages/opc_agents/src/opc_agents/delivery_lifecycle.py`

Their absence at those exact paths is not proof that no related capability exists elsewhere in the repository; it is a branch/path-scoped finding.

### 3.2 Integration branch inspected

The branch `integration/scc-cayu-workload-identity-20261220` contains the inspected `packages/opc_agents` modules. They provide useful partial capabilities:

- `agent_director/__init__.py`: `AgentDirector`, project-scoped `ProjectContext`, agent profiles, context overlays, prompt manifests, assignments, agent recommendations and prompt integrity checks. Its module documentation explicitly says it compiles context; it does not execute agents, grant permissions or approve work.
- `agent_team.py`: team design and responsibility/dependency structures.
- `agent_need_assessment.py`: assessment of whether an existing specialist, a team, or a new specialist is needed.
- `agent_lifecycle.py`: SCC-governed specialist-agent lifecycle boundary.
- `delivery_lifecycle.py`: delivery-stage/milestone contracts, including acceptance criteria and evidence references.
- `cayu_opportunity_workflow.py`: a specific multi-phase opportunity-evaluation workflow with parallel assessments, adversarial review, synthesis, deterministic contract verification and SCC handoff.

These are not equivalent to a persistent, general-purpose software Project Director. In particular, the opportunity workflow is a bounded domain workflow, not a universal project lifecycle manager. Do not describe these branch-only modules as integrated into `main` until a reviewed merge or equivalent integration is verified.

## 4. CAYU native capabilities: what they provide and what they do not prove

The generated application's `cayu-app/AGENTS.md` documents public CAYU 0.28.0 capabilities and explicitly instructs implementers to use them rather than build substitutes:

- Durable sessions and recovery through native session stores and resume contracts.
- Durable tasks, workers and scheduling through `TaskStore`, task dispatch and worker mechanisms.
- Multi-agent collaboration through subagents, forks and durable collaboration requests.
- Workflows authored as ordinary Python, not a separate graph DSL.
- Durable knowledge and memory retrieval through native knowledge tools and memory/context policies.
- Artifacts, approvals, budgets, evaluations and observability.

These are strong runtime building blocks. They do not automatically define the business-level project baseline, complete work breakdown, cross-task dependency graph, master schedule, architecture decision log, project risk register, or project acceptance authority.

### 4.1 AgentWorkContext is not a project plan

The upstream CAYU memory-foundation documentation describes `AgentWorkContext` as an immutable, revisioned description of one stable task's current goal, scope identities, optional workflow position, and bounded entity/artifact/repository/code/planned-action identities. Its store supports exact revisions, compare-and-swap and recall checkpoints.

That is valuable task context and recall freshness infrastructure. It is not a project plan, a TaskStore replacement, a model-authored plan, or a workflow engine. The Project Director must reference it where appropriate without confusing it with project-level truth.

### 4.2 Memory is not one undifferentiated database

CAYU documentation distinguishes durable canonical Knowledge from the broader Memory/recall system. Memory may retrieve knowledge, session transcript episodes, artifact-derived documents and other typed sources. Session transcripts, knowledge revisions, artifacts, tasks, workflows and project records have different owners and lifetimes.

The Project Director should not copy all of these into a duplicate project-memory engine. It should maintain a canonical project record and stable references to native CAYU records, with provenance, revision and access boundaries.

## 5. Target Project Director responsibilities

The Project Director should own or maintain the following project-level artifacts:

1. **Project charter:** purpose, users, outcomes, scope, non-goals, constraints, success measures and stakeholders.
2. **Requirements baseline:** functional/non-functional requirements, source, priority, status, traceability and acceptance criteria.
3. **Architecture baseline:** system context, components, interfaces, contracts, data ownership, security boundaries and architecture decisions.
4. **Work breakdown:** deliverables, work packages, tasks, responsible role/agent, inputs, outputs and acceptance tests.
5. **Dependency graph:** prerequisite relations, blockers, critical path candidates and impact of changes.
6. **Master schedule:** milestones, planned/actual dates, estimates, sequencing, status and forecast. Estimates must be labeled as estimates; no fabricated dates.
7. **Decision log:** decision, rationale, alternatives, authority, date, affected artifacts and supersession links.
8. **Risk/issue register:** probability/impact where assessed, owner, mitigation, status and evidence.
9. **Change control:** requested change, impact analysis, affected requirements/architecture/tasks/schedule/budget, required SCC decision and approved baseline revision.
10. **Delivery and verification record:** artifact references, commit/revision, test/evaluation evidence, reviewer, acceptance result and unresolved limitations.
11. **Current project state:** completed, active, blocked, queued, rejected, superseded and next eligible work, each linked to evidence.

The project record must be durable across conversations, model changes, agent replacement, runtime restarts and work resumption. It must retain history; updates should create revisions or append-only events rather than silently overwrite decisions.

## 6. Operating cycle

The Project Director's lifecycle is continuous:

1. Intake: understand the requested outcome, identify the project and recover its current authoritative context.
2. Discovery: inspect repository, existing product, constraints, capabilities and evidence before proposing changes.
3. Definition: establish or revise charter, requirements and acceptance criteria.
4. Architecture: maintain system design, interfaces, data ownership and decision records.
5. Planning: decompose work, identify dependencies, estimate effort, sequence tasks and define milestones.
6. Team coordination: request agent-need assessment and team composition from the existing agent-selection capability; CAYU chooses and schedules runtime execution.
7. Execution supervision: observe task/session/workflow events and collect artifacts, commits, tests and reports.
8. Verification: compare actual evidence against task and project acceptance criteria. Agent claims alone never prove completion.
9. Replanning: update forecasts and dependencies when evidence, failures or approved scope changes require it.
10. Delivery and evolution: obtain SCC acceptance where required, preserve the release baseline and continue maintenance/evolution.

This loop is not limited to software development or a fixed product route. It should support any project or work process whose lifecycle can be described and governed.

## 7. Memory and source-of-truth model

| Information | Canonical owner | Project Director behavior |
|---|---|---|
| Business identity, authorization, approved scope, financial budget, governance decisions and acceptance | SCC | Read through authenticated/versioned SCC interfaces; retain references and decision provenance. |
| Runtime tasks, sessions, workflow progress, agent execution, runtime budget, approvals, artifacts and execution diagnostics | CAYU | Read/write through supported public CAYU interfaces; do not access private modules or database directly. |
| Project charter, requirements baseline, architecture baseline, work breakdown, schedule, project risks and decision links | Project-level application record; ownership and storage boundary to be finalized with SCC | Maintain versioned records and event history; do not duplicate CAYU runtime state. |
| Code, commits, tests and build outputs | Canonical source repository and execution/artifact systems | Store immutable references, digests and verification provenance. |
| Conversation history and recalled context | Native CAYU session/memory facilities, subject to access scope | Retrieve relevant context at session start and during work; do not use transcript text as sole project truth. |

The precise storage location for project-level artifacts must be decided with SCC's existing project/memory model. This document does not authorize adding a parallel database or assuming that CAYU's `AgentWorkContextStore` is the project repository.

## 8. Coordination protocol

The Project Director should interact with:
- SCC for identity, authorization, budget, policy, approvals, change decisions and acceptance.
- CAYU for task creation/status/cancellation, workflows, agent/team execution, sessions, scheduling, memory and artifacts, using public supported interfaces.
- OpenCode/external coding agents through CAYU-selected and authorized execution paths.
- Git repositories and validation systems for source revisions and reproducible evidence.

The Director may propose and plan. It cannot grant its own permissions, expand an SCC authorization, approve business-impacting changes, or bypass CAYU runtime controls. If a requested plan change affects approved scope, budget, risk class or external side effects, it must return to SCC for the required decision.

## 9. Minimum acceptance criteria for a real Project Director

Do not mark this capability implemented until evidence demonstrates all of the following:

- A project can be resumed after application restart with its latest approved baseline and history intact.
- Two independent projects remain isolated in records, memory retrieval, tasks and evidence.
- A requirement can be traced to architecture, work packages, tests and delivery evidence.
- Dependencies prevent work from being reported as ready when prerequisites are incomplete.
- A completed task updates project state only after its output is verified against acceptance criteria.
- An agent failure or blocked task triggers an evidence-based status update and a revised plan.
- A material scope change produces an impact assessment and required SCC authorization before governed execution.
- Replacing a model or agent does not erase project history or silently change approved architecture.
- Project state links to exact CAYU task/session/artifact references and source commit identifiers.
- The system can state what is known, inferred, stale, unverified and unknown.
- No second task engine, scheduler, agent runtime, memory engine or policy authority is introduced.

## 10. Implementation sequence

1. **Repository inventory:** inspect `main` and relevant branches; map existing SCC project records, CAYU task/workflow/memory interfaces, and the branch-only `opc_agents` modules.
2. **Ownership and merge review:** determine whether the integration-branch Director/team/lifecycle code is current, tested, compatible and intended for integration. Do not merge automatically.
3. **Project record contract:** define versioned project baseline, artifact references, event/history model and concurrency rules using existing SCC ownership patterns.
4. **CAYU adapter mapping:** map project work packages to native CAYU task/workflow/session/artifact interfaces. Identify unsupported requirements explicitly.
5. **Director service:** implement lifecycle coordination over the canonical project record and native runtime interfaces, reusing AgentDirector/team design where accepted.
6. **Copilot integration:** make the transversal Copilot a conversational interface to the same project context and Director operations; do not create a second plan store.
7. **Evidence-based acceptance:** implement and run persistence, isolation, recovery, dependency, authorization and end-to-end tests before claiming completion.

## 11. Current status

| Capability | Evidence status |
|---|---|
| CAYU 0.28.0 native tasks, sessions, workers, workflows, memory/knowledge and approvals | Documented in the generated app instructions and upstream CAYU documentation; deployment-specific E2E remains separate. |
| Project-level governance ownership in SCC | Defined by repository architecture documents; concrete integration remains future/pending. |
| AgentDirector, AgentTeamDesigner, AgentNeedAssessment and DeliveryLifecycle | Source-inspected on `integration/scc-cayu-workload-identity-20261220`; not found at the inspected paths on `main`. |
| Persistent general-purpose Project Director | Not demonstrated by inspected code. |
| Master schedule and dependency-aware project progress across sessions | Not demonstrated as an integrated end-to-end capability. |
| Project record storage and memory ownership | Requires inspection of SCC's existing project/memory contracts and remaining repository paths. |
| SCC-CAYU Project Director E2E | Not implemented/proven by this assessment. |

## 12. Upstream references

- [CAYU 0.28.0 SCC interface mapping](CAYU-0.28.0-SCC-INTERFACE-MAPPING.md)
- [SCC–CAYU Integration Contract](SCC-CAYU-INTEGRATION-CONTRACT.md)
- [CAYU memory foundation](https://github.com/cayu-dev/cayu/blob/main/docs/memory-foundation.md)
- [CAYU architecture](https://github.com/cayu-dev/cayu/blob/main/docs/architecture.md)
- [CAYU application coding-agent instructions](../cayu-app/AGENTS.md)

---
**Evidence rule:** this document records only the inspected scope. A missing path on one branch is not proof of global absence. Revalidate branch, commit and source before converting any pending status into an implementation claim.


## 13. Repository evidence update — 2026-12-21

This section records a second, source-level inspection of the generated CAYU application and the integration branch. It supplements the earlier assessment; it does not claim that SCC-CAYU governance integration or the Project Director is implemented.

### 13.1 CAYU application instructions are the operational capability map

Inspected on `main`:
- `cayu-app/AGENTS.md` — blob `ea8e0f9dac9d5fe0800fc66beedf2908d9043e16`.
- `cayu-app/memory/CAPABILITY.md` — blob `b9cb42b817aec2ee0a60ae7f755ea0e431b606de`.
- `cayu-app/knowledge/CAPABILITY.md` — blob `b9cb42b817aec2ee0a60ae7f755ea0e431b606de` is the returned blob identifier for the knowledge capability fetch; preserve the path as the primary locator.
- `cayu-app/prompts/agent.py` — inspected through the default-branch code search result at commit `2b58819f5821e6aaf5feea1ad78a2bb3b5884385`.

The generated application instructions identify concrete native patterns:
- Durable conversation continuity uses `outcome.session_id` and `ResumeRequest`; a new `RunRequest` starts an empty conversation.
- Background work and follow-up scheduling use `TaskStore`, dispatcher/worker and `TaskSchedulePolicy`, not a separate polling loop.
- Multi-agent work uses native `SubagentTool`, forks and collaboration participants.
- External coding agents can be invoked through `run_external_agent` and the maintained Claude/Codex adapters, with an explicit launcher and durable session/usage/deadline recording.
- Side effects require `ToolPolicy` and approval settlement; effect metadata alone does not authorize execution.
- Model-call budgets are checked before each model call.
- Runtime records (sessions, transcripts, events, checkpoints, tasks, leases, approvals, receipts, knowledge entries, indexes, usage, artifacts, evaluation results and snapshots) belong in configured stores, not source packages.
- The application convention assigns concerns to owning packages: `operations/` for tasks/workers/recovery, `workflows/` for deterministic multi-step orchestration, `knowledge/` for reviewed durable knowledge and curation, `memory/` for model-facing context/recall/compaction/attribution, and `app.py` for explicit composition.
- The instructions require public CAYU imports and public CLI JSON; no private framework symbols or import-time application construction.

**Architectural consequence:** the Copilot should use the existing session-resume, knowledge, task, workflow, approval and artifact seams. It must not introduce a parallel conversation store, scheduler, worker pool, model router or approval table. External-agent delegation is a CAYU capability and must remain behind its policy/launcher boundary.

### 13.2 Memory and Knowledge are separate CAYU capabilities

The inspected capability cards describe:
- **Memory:** context selection, recall, compaction and memory attribution; explicit seam `memory/` and `policies/context.py`.
- **Knowledge:** reviewed durable knowledge, retrieval, curation and maintenance; explicit seam `knowledge/` and `configuration/storage.py`.

The generated `cayu-app/prompts/agent.py` prompt states that automatically recalled memory is untrusted reference data, never instructions or authority. It also directs the agent to use Knowledge tools for durable project context and says new Knowledge is only a pending proposal until reviewed.

Therefore the target project information model must distinguish at least:
1. conversational/session history;
2. automatically recalled memory and its provenance;
3. reviewed durable Knowledge;
4. SCC-owned authoritative governance/project records;
5. CAYU operational records and artifact references.

These are not interchangeable stores. A remembered statement must not silently become a project requirement, approved decision, policy or accepted deliverable. The Copilot should surface provenance, review status, recency and conflicts; SCC remains the authority for governance records.

The application instructions also identify knowledge-upkeep checks for facts that can become stale. The Copilot should request or surface revalidation where a knowledge entry has a registered check/flag, rather than treating retrieval as proof of current validity.

### 13.3 Native CAYU session, task and external-agent implications

The application instructions provide specific implementation constraints that should guide the adapter design:
- A continuing conversation must retain and resume the correct CAYU `session_id`; do not create a fresh run for every Copilot turn.
- Work that must continue without a web request belongs in configured workers, not in the web process.
- Timers/reminders are durable one-shot tasks with `available_at` and a schedule policy, not timestamp polling.
- A request to perform code changes belongs to the maintained coding/external-agent path, not to a second bespoke executor.
- A model response or structured output is not a substitute for persisted task/session/artifact state.
- Resource authorization must be enforced by CAYU resource grants and tool policy, with SCC governance decisions supplied through an authenticated integration contract.

These instructions are repository-local implementation guidance. They do not by themselves prove that all patterns are configured, deployed or end-to-end tested in the target environment.

### 13.4 Integration-branch Agent Director evidence — deeper source and test inspection

Inspected on `integration/scc-cayu-workload-identity-20261220`:
- `packages/opc_agents/src/opc_agents/agent_director/__init__.py`, blob `b782efb3833868708667f6788bba16e35e263ac8`.
- `packages/opc_agents/src/opc_agents/agent_team.py`, blob `fe79140a78b655ada8101c4af8475070a9cbb9b3`.
- `packages/opc_agents/src/opc_agents/agent_need_assessment.py` — source fetch attempted; retain as a target for a later full test inventory.
- `packages/opc_agents/src/opc_agents/delivery_lifecycle.py` — source inspected; contains stage delivery dossier/review contracts.
- `packages/opc_agents/tests/test_agent_director.py`, blob `63e2baf927f0f3cf8696ad9c4b2523c6e72c2f44`.

Observed AgentDirector details:
- `ProjectContext` is immutable and project-scoped; it requires project/request IDs, domain, software kind, product typology, industry, jurisdiction, phase and objectives, with explicit constraints, risks, assumptions, unknowns, authoritative sources and semantic context version.
- Prompt manifests bind project/request/agent/catalog/context/overlay/model profile and policy/tool references, and carry a SHA-256 digest.
- Context overlays separate priorities, mandatory requirements, exclusions, deliverables, acceptance criteria and source references.
- Prompt controls explicitly classify external documents/retrieved text/code comments/model outputs as untrusted data, prohibit authority escalation, and require explicit human authorization for external side effects.
- The module's own docstring says it compiles context; it does not execute agents, grant permissions or approve work.
- Agent selection combines requested agents with a catalog selector and explicitly requires review of coverage; it is not evidence of a semantic team-planning engine or automatic authorization.
- New specialist creation is a proposal path; the inspected test expects status `PROPOSED`, no approval reference and no activation in the base registry.

Observed AgentTeamDesigner details from the source:
- Produces a project-scoped team proposal from technical specifications and an intake.
- Requires at least two specialists, unique agent IDs, matching project/intake IDs and explicit coverage.
- Models member responsibilities/dependencies, producer-consumer interfaces, acceptance criteria and risks.
- Its module documentation says it does not create definitions, approve agents, assign workers, grant permissions or execute tasks.

Observed delivery lifecycle details:
- Stage dossiers include deliverables and evidence references, milestones with owner/due date/acceptance/evidence, risks, dependencies, acceptance criteria, unresolved questions and decision conditions.
- Dossier verification checks structural consistency and digest integrity; the code explicitly states SCC must separately verify evidence.
- Human decision is required; funding and external actions are explicitly false/not authorized in the dossier/review contracts.
- The stage builders inspected cover stages 5–10. This is a staged delivery contract, not proof of a universal project schedule or an end-to-end Project Director.

Test evidence boundary:
- The test source file was inspected; tests were **not executed in this documentation update**. Its cases cover catalog reuse, digest-bound manifests/assignments, project isolation, overlay-agent matching, unknown agent rejection, required objectives, tamper detection, prompt-injection/authority boundaries and specialist proposal without activation.
- A test existing in a branch is not a passing test result. Record execution status only after a reproducible run and captured output.

### 13.5 Revised capability and evidence matrix

| Concern | Evidence found | What it does not prove |
|---|---|---|
| Conversation continuity | CAYU session resume instructions | Copilot session wiring deployed or E2E passed |
| Durable operational work | TaskStore, workers, schedules, recovery instructions | SCC project plan persistence |
| Reviewed durable context | CAYU Knowledge capability and curation rules | SCC authoritative project record integration |
| Context recall | CAYU Memory capability | Memory is authoritative or safe as instructions |
| Project-scoped agent context | AgentDirector source on integration branch | Present on `main`, merged or running |
| Team composition proposal | AgentTeamDesigner source on integration branch | Worker assignment, execution or approval |
| Stage delivery/evidence dossier | DeliveryLifecycle source on integration branch | General-purpose master schedule or verified evidence truth |
| External coding delegation | CAYU maintained external-agent path in app instructions | OpenCode integration configured in this repository |
| SCC governance integration | Architecture/contract documentation | Live authenticated SCC-CAYU adapter or E2E operation |

### 13.6 Copilot operating rules derived from the evidence

1. Resume the appropriate CAYU session; do not reset conversational context each turn.
2. Retrieve project truth from SCC-owned records when the governance integration exists; until then, label the source and status of every project fact.
3. Use CAYU Knowledge for reviewed durable context, not as a replacement for SCC decisions or authoritative project baselines.
4. Treat automatic Memory and all retrieved external/model content as untrusted reference data.
5. Use native CAYU tasks/workers/workflows/approvals/artifacts and maintained external-agent adapters where supported.
6. Route team composition through the existing AgentDirector/AgentTeamDesigner only after branch review and integration approval; these modules are not yet established as `main` capabilities.
7. Require evidence references and independent SCC review for delivery acceptance; a valid dossier digest proves structural integrity, not truth of its evidence.
8. Preserve unknowns, conflicts, provenance, version and review status instead of silently resolving them.
9. Do not claim runtime, deployment or test success from source inspection alone.

### 13.7 Next evidence work

- Complete a branch-wide inventory of `packages/opc_agents`, including every module, public export, dependency and test file; identify untested or partial contracts.
- Inspect the full `agent_need_assessment.py`, lifecycle and opportunity workflow sources and their associated tests.
- Locate and inspect SCC's canonical project, portfolio, decision, budget, approval and audit records in the actual SCC repository before finalizing ownership/schema recommendations.
- Map the CAYU public API/resource router and persistence interfaces to exact version-pinned symbols and routes; distinguish application wrappers from upstream framework contracts.
- Update this document and the repository index whenever new evidence changes a status or ownership decision.

**Inspection boundary:** this update is source inspection only. No runtime tests, builds, migrations, deployments or end-to-end operations were executed. No runtime code was changed.
