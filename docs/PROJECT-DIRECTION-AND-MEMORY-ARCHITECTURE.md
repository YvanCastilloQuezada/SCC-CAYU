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

### 6.1 Governed request-to-delivery sequence

For each request, SCC performs project/context recovery, chooses the relevant memory sources and provenance, classifies new-project versus existing-product work, selects Route A or Route B, assesses stage-specific agent roles and prepares the governed work package. The transversal Copilot remains present as the conversational interface across every stage.

A Prompt Engineering responsibility within SCC's project-direction process prepares and quality-checks concise, truthful, source-grounded prompts. Prompts state the task context, inputs, expected outputs, constraints, authorized tools, prohibited actions, stop conditions and acceptance criteria; they are deterministic where appropriate and explicitly expose uncertainty or contradictions. The Prompt Engineering Agent in AGENT-COMPONENTS-LAB is a reusable role/profile, not proof of a deployed runtime agent. Prompt text cannot grant authority or widen permissions.

SCC hands the authorized work package to CAYU. CAYU validates the authorization envelope, decomposes the work and selects native agents, models, tools, workflows and workers. Where technical delegation is justified, CAYU dispatches a bounded assignment to OpenCode. OpenCode may use only the approved models, agents, ECC skills, commands, hooks and MCP tools for that assignment. It returns artifacts and execution evidence to CAYU; CAYU verifies outputs and acceptance criteria before handing the result to SCC. SCC independently performs governance/project acceptance and records the decision. The Cockpit/Copilot then presents the result, evidence, limitations and owner decisions.

The authority chain is therefore **owner → SCC governance and direction → CAYU operational coordination → bounded OpenCode execution (when selected) → CAYU verification → SCC acceptance → owner delivery**. The Copilot accompanies the chain but does not direct workers or approve work. No stage may treat an agent's completion claim as evidence, or treat CAYU task success as SCC acceptance.

### 6.2 Lifecycle responsibility matrix

Use this matrix as the lifecycle-level contract. These capabilities participate in every relevant phase; they are not separate assistants, stores or orchestrators.

| Stage | Project Director and SCC | Memory | Copilot | Agent selection | Director of Prompts | Exit artifact / control |
|---|---|---|---|---|---|---|
| Intake / resume | Bind owner and request to a new or existing project; resume its canonical baseline. | Scoped retrieval of accepted decisions, requirements, artifacts and current state with provenance. | Capture intent, clarify material ambiguity, remain bound to project/session. | Identify candidate capability families only; no activation. | Structure the request brief; do not invent requirements. | Project-bound intake record and known/unknown list. |
| Discovery / route | Classify domain, risk and work type; choose Route A for new project or Route B for existing-product change. | Retrieve relevant knowledge and prior evidence; flag stale/conflicting material. | Explain context, gaps and route implications. | Identify candidate specialist profiles and missing capabilities. | Discovery report and route decision. |
| Definition / approval | Maintain charter, requirements, architecture constraints, scope and acceptance criteria; SCC approves material decisions. | Trace requirements and decisions to canonical sources and revisions. | Support owner review of trade-offs and decisions. | Determine required specialist roles and independent review coverage. | Approved baseline and SCC authorization. |
| Planning | Decompose route stages into work packages, dependencies, milestones and risks. | Supply relevant lessons and project artifacts, not unrestricted transcript dumps. | Explain plan and decision points; support authorized replanning. | Assign stage-specific responsibilities and producer/reviewer boundaries. | Work breakdown, dependency plan and exit criteria. |
| Prompt / work package | SCC fixes authorization, budget, scope and permitted side effects; Project Director aligns stage objective with baseline. | Bind selected context references, revisions and provenance. | Explain the proposed assignment; cannot approve permissions. | Prepare/review concise, truthful prompts with inputs, outputs, constraints, tools, prohibited actions, stop conditions and acceptance tests. | Versioned prompt manifest plus authorization envelope; prompt text grants no authority. |
| Execution | Project Director supervises against approved baseline; SCC handles governance changes. | CAYU uses native Memory/Knowledge/session context scoped to the task. | Track status and assist through permitted interfaces; no direct worker control. | SCC proposes roles; CAYU maps roles to available runtime agents, models, tools and workers. | Native CAYU task/workflow/session records. |
| Supervision / verification | Update project state only from evidence; escalate material changes to SCC. | Preserve artifact, log, test and task references; do not auto-promote generated output to accepted memory. | Explain blockers, failures and evidence gaps. | Reassess assignment/prompt drift; revised instructions require authorized scope. | CAYU verification against stage acceptance criteria. |
| Acceptance / delivery | SCC accepts, rejects or requests remediation; Project Director updates delivery baseline after decision. | Persist verified facts, accepted decisions and lessons with lineage. | Present deliverable, evidence, limitations and owner decisions. | Close assignment record and capture reusable prompt lessons. | SCC decision, evidence links and owner delivery. |
| Replanning / continuity | Resume latest approved baseline and plan next eligible stage; SCC authorizes material changes. | Revalidate currentness and retrieve non-superseded context across sessions/restarts. | Resume context and explain what changed. | Refresh stage prompts when requirements, tools, models or policies change. | Revised baseline, authorization and durable handoff. |

These are lifecycle responsibilities, not claims of implementation. Runtime registration, API wiring, persistent records and end-to-end acceptance must each be verified independently. The Copilot remains transversal; Project Director remains project-level direction; SCC remains governance authority; CAYU remains operational coordinator.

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


## 14. PR #1 implementation evidence — native CAYU opportunity execution

A subsequent review of the open [PR #1](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1) changes the earlier branch-only picture. PR #1's changed-file inventory includes the CAYU application gateway, task contract, worker, GPU registration, workflow adapter, ArtifactStore adapter, runbook and the OPC agent package. This is stronger evidence than the earlier isolated inspection of `integration/scc-cayu-workload-identity-20261220`.

**Important status boundary:** these are PR changes, not proof that the code is already present on `main`. The changed-file list and selected PR patches were inspected. The PR description reports CI run `50472927251` as passing at commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; however, that SHA resolves to a documentation commit and the commit-specific workflow/status lookup did not return runs/status checks. Treat the CI statement as PR-reported, not independently revalidated in this inspection. No local tests or GPU inference were run here.

### 14.1 Concrete implementation files in PR #1

Changed-file inventory confirms these paths are part of PR #1:
- `cayu-app/integrations/ipc_server.py`
- `cayu-app/operations/opportunity_tasks.py`
- `cayu-app/operations/workers.py`
- `cayu-app/agents/opportunity_gpu_registration.py`
- `cayu-app/agents/registration.py`
- `cayu-app/tools/registration.py`
- `cayu-app/configuration/access.py`
- `cayu-app/configuration/storage.py`
- `cayu-app/app.py`
- `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py`
- `packages/opc_agents/src/opc_agents/opportunity_artifacts.py`
- `packages/opc_agents/src/opc_agents/model_usage.py`
- `docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md`
- `docs/SCC_CAYU_OPPORTUNITY_WORKER.md`
- Agent Director, team design, need assessment, lifecycle, competence evaluation, governance gate and delivery lifecycle modules and tests.

The PR file inventory establishes that these paths are changed in the PR. It does not establish that every feature is production-ready or merged.

### 14.2 IPC gateway contract and security boundary

The inspected PR patch for `cayu-app/integrations/ipc_server.py` defines a local Unix-domain socket protocol:
- Protocol name `scc-cayu-ipc`, version 1.
- Operations: `health`, `submit_task`, `inspect_task`, `read_artifact`.
- Bounded message size, request timeout and concurrent-request limit.
- Explicit error codes, including invalid protocol/payload, unauthorized operation, task identity conflict, artifact integrity failure and GPU preflight failure.
- Linux `SO_PEERCRED` peer UID validation.
- Task inspection and artifact retrieval are bound to project, operation, SCC task and actor identity.
- Artifact reads are bounded and verify the task/artifact receipt and content integrity.

**Critical security limitation stated by the code itself:** `SO_PEERCRED` authenticates a Unix UID, not an individual process. Any process running under the allowed UID can connect. The SCC caller must authenticate its user and verify its authorization receipt before submitting. The runbook recommends a dedicated OS service account for a stronger local boundary. Do not describe this as per-process authentication, user authentication or production-grade authorization by itself.

### 14.3 Native CAYU task admission

The inspected `opportunity_tasks.py` patch defines:
- Task type `scc.opportunity.evaluate`.
- Action `opportunity.evaluate`.
- Strict JSON input envelope with separate `scc` identity and `request` payload.
- Canonical SHA-256 digest matching SCC's operation-request digest semantics.
- Project and SCC task identity consistency checks.
- Deterministic CAYU task identity derived from project and operation ID.
- Idempotent duplicate submission when the exact same envelope already exists; conflicting reuse of an operation identity is rejected.
- Native CAYU `TaskCreate` and scoped task access; no direct TaskStore access at the IPC boundary.
- Restartable task configuration with a bounded restart count.

The code comment explicitly assigns caller authentication and authorization-receipt verification to SCC. CAYU applies its own project-scoped resource access before creating the durable task. This preserves the authority split: SCC authorizes; CAYU admits and executes within its runtime scope.

### 14.4 Worker and five-phase workflow

The PR inventory includes a dedicated `opportunity` worker and a CAYU public-workflow adapter. The inspected workflow patch establishes:
1. Three independent assessments (strategy, technical feasibility and financial feasibility) as parallel CAYU workflow steps with separate child sessions.
2. Red Team adversarial review of the original opinions.
3. Integrator synthesis that must preserve disagreement and adversarial findings.
4. Deterministic dossier contract and digest verification.
5. ArtifactStore publication and read-back before governance handoff.

The workflow explicitly does not authenticate SCC users or authorize external side effects. It expects an SCC-authorized request and an existing workflow session. It requires an ArtifactStore; the workflow is not a standalone in-memory result generator.

The task worker owns the durable task lease. Child workflow steps have their own sessions; the task lease must not be propagated as if each child session were the same task. The workflow journal is responsible for replay/recovery of completed child sessions.

### 14.5 Dual-GPU assignment recorded by the PR runbook

The PR runbook records two independent OpenAI-compatible endpoints, not a multi-GPU model:
- RTX 3060 endpoint `127.0.0.1:11810/v1`: Strategy, Financial Feasibility and Integrator on Gemma 4 12B.
- RTX A400 endpoint `127.0.0.1:11811/v1`: Technical Feasibility and Red Team on Gemma 4 E2B.

The runbook states that each endpoint's exact model ID must match its own `GET /v1/models` response and that preflight is performed before task claims. It also states that the three independent assessments are submitted concurrently, with actual scheduling/queuing constrained by the individual model server's parallelism.

These endpoint ports and model assignments are PR-specific documented configuration. They must not be assumed to match the user's current local server configuration without a live host check.

### 14.6 Token accounting and artifact acceptance

The runbook describes per-step usage records for all five roles, including input/output/reasoning/cached-input/total tokens, model calls and unmeasured calls. If usage is missing or unmeasured, the result is marked incomplete and SCC must not settle a token reservation as if usage were complete.

The artifact handoff retains the requirement for human decision and keeps funding/external effects unauthorized. The exact artifact bytes and dossier digest are separate integrity checks. A SHA-256 digest detects content changes relative to a trusted expected digest; it does not prove that the source claims are true.

### 14.7 Scope boundary: this is not yet the transversal Copilot or universal Project Director

PR #1 materially advances one operational workflow: SCC opportunity evaluation through CAYU. It does not, by itself, establish:
- a universal Project Director managing arbitrary projects/domains and all project lifecycle stages;
- a transversal Copilot that accompanies any user workflow across the entire ecosystem;
- canonical SCC project charter/requirements/architecture/schedule/decision records for every project;
- general-purpose dependency-aware master scheduling and cross-project portfolio control;
- a production SCC HTTP/API integration or authenticated human identity service;
- live GPU throughput, recovery under real process failure or end-to-end production acceptance.

The opportunity workflow can become a reusable execution pattern for the Director, but it must not be mistaken for the Director itself. The Copilot should be able to invoke this workflow when the user's task is opportunity evaluation, while using different native CAYU capabilities for other work types.

### 14.8 Corrected evidence matrix

| Capability | Current evidence classification |
|---|---|
| AgentDirector / AgentTeamDesigner / AgentNeedAssessment source | Present in PR #1 changed-file inventory; source-inspected on the earlier integration branch |
| CAYU Unix IPC gateway and task adapter | Present in PR #1 changed-file inventory; IPC and task patches inspected |
| Durable opportunity worker | Present in PR #1 changed-file inventory; detailed implementation requires complete source review |
| Five-phase CAYU workflow | PR #1 source patch inspected |
| ArtifactStore-backed handoff | PR #1 changed-file inventory and runbook/PR description; exact adapter implementation requires separate review |
| Dual-GPU assignment and preflight | PR #1 runbook and PR description; live local endpoints not tested |
| CI validation | PR description reports passing run; not independently confirmed by commit-specific status lookup in this inspection |
| SCC authenticated production API | Not established by the inspected CAYU PR; PR description references a separate SCC repository branch |
| Universal Project Director | Not demonstrated end-to-end |
| Transversal SCC-CAYU Copilot | Not demonstrated end-to-end |

### 14.9 Required follow-up before changing implementation status

1. Identify the exact head branch and head SHA of PR #1; record base/head relationship and current mergeability.
2. Fetch complete source for the worker, GPU registration, ArtifactStore adapter and SCC IPC client contract; inspect all related tests.
3. Independently retrieve the CI run by its run ID and verify job conclusions and tested head SHA.
4. Inspect the corresponding SCC repository branch and verify authorization, operation persistence, artifact verification and token reconciliation on the SCC side.
5. Confirm whether PR #1 is merged; only then update `main` capability claims.
6. Run the real local dual-GPU end-to-end workflow and restart/failure tests before claiming operational qualification.
7. Keep the transversal Copilot and universal Project Director as separate capabilities until their own acceptance criteria pass.

**Correction to earlier sections:** the earlier statement that the native opportunity execution remained only a package-level adapter is superseded for PR #1 scope by this section. The earlier branch-specific evidence remains historically valid for the inspected branch, but PR #1 now provides a broader implementation candidate. None of this changes the fact that PR-only code is not automatically part of `main`.


### 6.3 Existing SCC implementation and integration delta (source inspection, 2026-12-22)

The current implementation candidate is in SCC PR #7, branch `feat/copilot-http-integration-hardening`, head `6dc3902d4711fb0e2a445a5d9b134c8348cb52e7`. It is open and not merged. The companion SCC implementation contract still names an earlier inspected head (`c4df991d827d78c5c803f66865e2629d031c8f80)); its source snapshot metadata is stale relative to the PR head.

**Existing code to reuse:**

- `ProjectDirectorStore` in `src/scc_core/project_director.py` persists objectives and immutable published plan revisions in the canonical SCC SQLite database. It uses the existing dependency planner and SCC task records. It does not yet persist the full project-direction model (charter, requirements/architecture baselines, milestones, risks/issues, resource plan, change control or acceptance evidence).
- `SCCCopilot` in `src/scc_core/copilot.py` composes the existing SCC service, Project Director store and project-memory store. Its tools are read-only; it cannot mutate, authorize or dispatch.
- `create_copilot_http_app` in `src/scc_core/copilot_http.py` composes persistent Copilot sessions and the Project Director/memory stores against the same file-backed SCC database.
- `CopilotMemoryStore` owns principal-scoped conversation sessions/messages. `ProjectMemoryStore` and the project-memory ingestion/candidate/lineage modules own accepted institutional project knowledge. These are distinct data classes and must remain distinct.
- The project-memory query excludes superseded records, while Copilot retrieval remains bounded lexical selection of accepted records and treats them as untrusted historical context.

**Observed limitations:**

- Project-bound Copilot tool exposure currently includes task, operation and objective reads, but excludes plan-revision and plan-task reads that are available in unbound tool scope. Add the missing scoped read exposure to the existing allowlist; do not create a second planning API.
- Project ID binding does not establish membership. Enforce trusted project ACL checks on Copilot session creation/list/read/turn and every project-scoped data access.
- Project Director persistence is partial. Extend the existing store/schema and audit trail incrementally; do not create another project database or copy CAYU sessions, tasks, workers or runtime memory into SCC.
- The architecture still needs a versioned SCC Project Context Snapshot and a versioned SCC→CAYU work-context envelope. These should reference canonical SCC records and approved decisions, while CAYU retains runtime allocation and operational state.

**Implementation order:** (1) define the bounded, versioned Project Context Snapshot using existing IDs and provenance references; (2) extend the existing Project Director lifecycle with revisioned, auditable domain records; (3) enforce project ACLs; (4) expose scoped plan reads in Copilot; (5) map the authorized context into CAYU's existing native task/workflow/session interfaces; (6) connect SCC agent-role proposals and Prompt Engineering outputs to the governed work package. Keep Copilot read-only and transversal. Keep SCC as governance authority and CAYU as sole operational engine.

**Evidence boundary:** source inspection only on the stated open SCC PR branch. No tests were executed in this inspection, no PR was merged, and no new SCC↔CAYU runtime handoff was verified.


### 6.4 Project Context Snapshot v1 — SCC → CAYU boundary contract

This is the proposed versioned exchange contract to be implemented over the existing SCC governance and CAYU 0.28.0 operational interfaces. It is a transport projection, **not** a new database, memory service, session store or orchestration engine.

#### Snapshot envelope

| Field | Requirement | Authority / semantics |
|---|---|---|
| `contract_version` | Required; initially `1.0` | Schema compatibility |
| `snapshot_id` | Required, immutable unique ID | SCC identifies this exact context projection |
| `project_id` | Required | Canonical SCC project identity |
| `objective_id` | Required when bound to an objective | Existing SCC Project Director objective |
| `plan_id`, `plan_revision` | Optional until a plan is published | Existing immutable SCC plan revision; never a mutable draft |
| `route`, `stage_id` | Required | Route A/B and the authorized lifecycle stage |
| `baseline_revision` | Required | Version of the approved project baseline |
| `created_at`, `expires_at` | Required | UTC timestamps; expired snapshots cannot authorize new dispatch |
| `initiator` | Required principal reference | Authenticated SCC principal; not a caller-supplied display name |
| `authorization_ref` | Required for execution | SCC authorization/dispatch receipt; snapshot content itself grants no authority |
| `idempotency_key` | Required for dispatch | Stable identity for one governed work submission |
| `scope` | Required | Included work, exclusions, allowed side effects, stop conditions and resource ceilings |
| `goal`, `requirements`, `constraints` | Required | Approved outcome and baseline only; unresolved assumptions are labeled separately |
| `context_items[]` | Required, may be empty | Bounded accepted memory/fact/decision excerpts with memory ID, category, source revision/ref, digest, timestamp and trust/status label |
| `artifact_refs[]` | Optional | References to source documents, prior deliverables and evidence; include immutable revision/digest and access method |
| `risks[]`, `dependencies[]` | Optional | Current SCC project-direction records with owner/status and source references |
| `agent_role_requirements[]` | Required for staffed work | Role, capability criteria, stage responsibility and review independence; this is an SCC-governed proposal, not worker registration |
| `prompt_work_package_ref` | Required before execution | Versioned prompt/instruction artifact reviewed under the SCC Prompt Engineering responsibility |
| `acceptance_criteria[]` | Required | Verifiable outcomes and evidence expected from CAYU |
| `budget` | Required for metered work | Approved token/cost/time ceilings and accounting reference |

#### Data and authority rules

1. SCC constructs the snapshot from its canonical project, Project Director, accepted-memory, source-lineage and authorization records. Copilot conversation history is not silently promoted into accepted memory.
2. Include only context relevant to the current route/stage. Every factual context item carries provenance and status; accepted, proposed, disputed, superseded and unverified material must never be conflated.
3. The snapshot contains bounded text needed for execution plus immutable references/digests for larger artifacts. It must not expose SCC database paths, SQL, credentials, private service tokens or unrestricted project records.
4. The snapshot is not an authorization token. CAYU must validate the separate SCC authorization reference, expiry, scope, budget, idempotency key and supported contract version before creating operational work.
5. CAYU owns runtime agent/model/provider allocation, task/workflow/session/worker state, runtime memory, execution logs, recovery and operational artifacts. SCC does not write or mirror those records.
6. CAYU returns a receipt containing the snapshot ID/version, SCC operation ID, CAYU task/session identifiers, normalized status, timestamps, usage and artifact/evidence references. SCC verifies that receipt and evidence before governance acceptance.
7. If a dispatch acknowledgement is lost, the caller reconciles using the same idempotency identity and execution reference. It must not create a second side effect by blindly resubmitting.
8. Any change to approved scope, baseline, authorization, budget or acceptance criteria requires a new snapshot revision and the applicable SCC approval. CAYU cannot mutate the SCC baseline.

#### Minimum acceptance tests for v1

- Schema validation rejects unknown major versions, missing required fields, invalid timestamps, expired snapshots and oversized context.
- Context items require project match, accepted/current status, source reference and digest; superseded or proposed items are rejected from the approved context set.
- A snapshot cannot be used with a different project, objective, plan revision, principal, stage or authorization.
- CAYU rejects absent/expired/revoked authorization, scope escalation, budget overrun and conflicting reuse of an idempotency key.
- Repeated delivery of the same authorized envelope resolves to the same operational submission; a different payload under the same idempotency key is rejected.
- CAYU receipts and artifact references can be read back and verified by SCC; runtime success alone does not mark SCC acceptance.
- Copilot remains read-only and can explain snapshot/dispatch status only from canonical SCC/CAYU read evidence.

**Implementation constraint:** map this envelope onto the existing SCC governed-dispatch and CAYU 0.28.0 task/workflow contracts. Do not introduce a new transport, queue, worker, router or context database until the existing adapter is proven incapable of carrying the required fields.

## 6.5 Project Context Snapshot v1 — implementation boundary (2026-12-22)

SCC now has a first implementation of Snapshot v1. It uses approved Project Director baseline revisions, published plan/task identity, explicit project ACL and accepted institutional-memory lineage. Its canonical JSON digest is bound into the existing governed-dispatch payload. The implementation does not introduce a second runtime, scheduler, dispatch mechanism or memory database.

Two authorization references remain separate:
1. `baseline_approval_ref`: the immutable approval of the exact SCC project baseline.
2. `authorization_ref`: the preauthorization registered/verified in CAYU `ExecutionGovernanceStore` for the specific bounded execution.

The latter must be issued by a trusted server-side integration adapter. SCC's API fails closed if that resolver is not configured; it never accepts a caller-supplied string as proof of permission. SCC governed dispatch still makes its own policy/authorization decision.

The current code includes receipt verification for snapshot identity and digest. The deployed CAYU 0.28.0 adapter must still echo these fields in its result/receipt and be verified through live E2E. Do not mark CAYU integration complete until that test passes.


## 6.6 CAYU authorization ownership and native boundary

CAYU 0.28.0 does not own SCC's `ExecutionGovernanceStore`; SCC does. CAYU's native `ToolCallPreauthorizationStore` is narrower: it authorizes one exact tool call for one task, based on tool name and argument digest, and is single-use. Do not use it as a project execution approval.

SCC resolves an already-issued SCC authorization before governed dispatch. CAYU receives the operation through its existing task type and task store APIs using the `scc` + `request` input envelope. Snapshot v1 is carried inside the request payload. Runtime receipt echo and live E2E remain pending.


## 6.7 Snapshot-bound approval lookup

Before dispatch, SCC derives the authorization context from Snapshot identity, the approved baseline reference and accepted memory context. The existing SCC governance store resolves one already-issued ALLOW record by exact request digest. This is read-only: the API never converts a request into an approval. Unknown payload fields, missing authorization, expired/revoked authorization and ambiguous matches fail closed.


---

## 3.3 Transversal Quality & Continuous Improvement Director

In addition to the Copilot, Project Director, Memory Manager, Agent Selector and Prompt Director, the target lifecycle includes a sixth transversal responsibility: **Quality & Continuous Improvement Director (QCID)**.

QCID is present from intake and discovery through architecture, planning, development, verification, release, operations and future replanning. It is not merely a final code reviewer. It establishes quality objectives, reviews testability and risk, monitors defects and engineering metrics, identifies bottlenecks and waste, proposes optimizations, and verifies measured outcomes.

Its mandate includes:
- quality standards, risk-based verification plans and independent review coverage;
- requirement/acceptance-criteria testability;
- product and process quality indicators, including defects, rework, reliability, performance, reproducibility, cost and delivery lead time;
- detection of weak prompts, ineffective agent/model selection, redundant work, flaky tests, unnecessary context and avoidable retries;
- evidence-based proposals to optimize architecture, workflows, prompts, agents, models, runtime settings and infrastructure;
- controlled experiments with baselines, comparable workloads, resource budgets, regression checks and rollback plans;
- a prioritized continuous-improvement backlog and promotion of verified lessons through SCC's governed memory process.

**Independence rule:** the agent or workflow implementing a change must not be the sole reviewer certifying that same change. QCID may recommend remediation or block a quality gate under an approved policy, but cannot alter SCC policy, expand permissions, approve budgets, deploy to production, waive its own findings or accept its own implementation. SCC retains authority for approvals and acceptance.

QCID is a transversal responsibility, not a new runtime or mandatory always-on model. Reuse existing qualified agents and CAYU native capabilities; assign a dedicated specialist only when justified by workload and measurable acceptance criteria.

## 3.4 Six-capability lifecycle matrix

| Lifecycle concern | Memory Manager | Copilot | Project Director | Agent Selector | Prompt Director | QCID |
|---|---|---|---|---|---|---|
| Intake and context recovery | Select relevant, sourced context | Accompany owner and clarify | Bind or resume project | Identify likely competency families | Normalize brief when useful | Check request completeness, ambiguity and risk |
| Discovery and requirements | Retrieve prior evidence and lessons | Explain findings and uncertainty | Maintain scope and requirements baseline | Identify analyst/domain specialists | Prepare research and requirements instructions | Check evidence quality, traceability and testability |
| Architecture and planning | Supply relevant approved decisions | Explain trade-offs and status | Own design baseline, plan and dependencies | Match architecture and engineering roles | Generate bounded design work packages | Challenge risks, complexity and non-functional gaps |
| Team formation and execution | Provide stage-specific context | Maintain continuity and surface blockers | Direct project and change control | Select qualified roles and reviewers | Version prompts and acceptance criteria | Check responsibility separation, prompt quality and resource waste |
| Development and integration | Preserve relevant technical knowledge | Explain progress and assist decisions | Track scope, dependencies and changes | Adapt team to demonstrated gaps | Refine task instructions under change control | Monitor code quality, tests, defects, rework and integration risk |
| Verification and release | Retrieve baselines and prior defects | Explain evidence and unresolved issues | Confirm scope and acceptance baseline | Ensure independent reviewer coverage | Provide test/review instructions | Independently assess evidence, gates, regressions and release readiness |
| Operations and evolution | Capture verified lessons | Support owner and operational decisions | Direct maintenance and roadmap | Select incident/maintenance specialists | Prepare remediation/change prompts | Monitor reliability, cost, defects and improvement realization |

All six responsibilities are governed by SCC and operate through CAYU's native task/workflow lifecycle. This matrix defines participation, not six sequential agents or six independent services.
