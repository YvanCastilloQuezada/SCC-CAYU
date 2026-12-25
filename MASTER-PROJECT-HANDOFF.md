# SCC-CAYU — Master Project Handoff and Technical Investigation Dossier

**Document type:** canonical cross-session handoff / project dossier  
**Snapshot date:** 2026-12-21  
**Repository location:** root of `YvanCastilloQuezada/SCC-CAYU`  
**Companion repository:** [YvanCastilloQuezada/SCC](https://github.com/YvanCastilloQuezada/SCC)  
**Status:** living document; update after every material investigation, decision, implementation, validation or branch/PR change.  
**Important:** this document consolidates evidence and decisions found so far. It does not claim every listed candidate is merged, deployed, tested on the user's host or production-ready.

---

## 0. Purpose — read this before doing anything else

This dossier is the durable handoff for future work on SCC, CAYU and their unified Copilot. Its purpose is to prevent repeated repository searches, repeated audits, lost decisions, contradictory documentation and unsupported claims.

A future assistant or developer must:

1. Read this document first.
2. Read the [Documentation and Evidence Index](docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md) second.
3. Check only whether the recorded branch, PR, commit or file SHA has changed.
4. Reuse prior findings when the source has not changed.
5. Investigate only the unresolved questions listed in the relevant section.
6. Update this dossier and the owning technical document with every material new result.
7. Never report a proposed design, open-PR code, passing CI, local-host execution or production acceptance as if they were the same thing.

**This is not a substitute for source code.** It is the map to the source, the evidence, the decisions and the remaining work.

## 1. What the owner is trying to build

The intended outcome is an AI-operated One Person Company (OPC) and a general-purpose project/work execution ecosystem. One human owner retains legal and ultimate decision authority. A coordinated set of AI agents performs operational, technical, administrative, financial, research and management work within delegated mandates. The owner should intervene primarily for decisions that require human authority, risk acceptance, legal accountability, business commitments or explicit approval.

The ecosystem must be able to receive a goal in ordinary conversation, understand the context, determine what kind of work is required, investigate and plan it, select the appropriate agents and resources, execute through the correct runtime, supervise progress, verify evidence, report results and maintain a durable record so work can continue across sessions and interruptions.

The system is intended to support **many kinds of projects and work**, not only software development:
- software and systems engineering;
- research, product development and technical operations;
- architecture, urbanism, landscape and planning;
- business formation and management;
- finance, administration and compliance;
- other domains added through governed specialist capabilities.

The project is not simply a chatbot, an agent catalog, a collection of scripts or a workflow for evaluating business opportunities. It is a governed, persistent operating system for projects and an AI-supported company.

### 1.1 User-facing experience

The owner interacts through the **SCC-CAYU Cockpit** and a **transversal SCC-CAYU Copilot**. The Copilot must be able to accompany the owner throughout any project lifecycle, recover prior context, explain what is happening, answer questions, help define goals and requirements, expose risks and options, prepare decisions and initiate permitted actions through the governed system.

It must not be limited to one product route, one workflow, one programming task, one project phase or one narrow domain. The same interface should support starting a new project, continuing an old one, asking for a status, changing scope, requesting research, delegating work, reviewing evidence or making a decision.

### 1.2 What success looks like

A project can be resumed after a new chat, a runtime restart or an interruption without reconstructing its history manually. The system can answer:
- What is the objective and why does it exist?
- What has been decided, by whom and under what authority?
- What is the current approved scope and baseline?
- What has been completed, with what evidence?
- What is in progress, blocked, waiting or unknown?
- Which agents, models, tools and resources are involved?
- What are the dependencies, risks, deadlines and budget limits?
- What is the next justified action?
- What needs human approval?
- Which source file, record, task, artifact, test or decision supports the answer?

No agent's statement that work is complete is sufficient by itself. Completion must be backed by verifiable evidence and the applicable acceptance decision.

---

## 2. Adopted system architecture and non-negotiable boundaries

The architecture is deliberately divided into three authorities/capabilities. Do not collapse them into a single application or duplicate their responsibilities.

### 2.1 SCC — governance and institutional authority

SCC is responsible for:
- owner identity and OPC/company governance;
- human principals, roles, mandates and agent authority;
- project and portfolio identity;
- approved objectives, scope and change decisions;
- policy, authorization and approval requirements;
- business and financial budgets;
- strategic decisions, risks and governance records;
- acceptance/rejection of deliverables;
- institutional memory, provenance, lineage and audit;
- oversight of agents, external peers and integrations.

SCC is the authority for whether a business-governed action is permitted. It does not become a second agent runtime.

### 2.2 CAYU 0.28.0 — operational engine

CAYU is responsible for:
- agents and agent loops;
- model providers and inference;
- task and session lifecycle;
- workflows and orchestration;
- workers and execution;
- tools and runtime capabilities;
- runtime approvals and execution controls;
- runtime budgets and usage;
- operational memory and knowledge;
- artifacts, evaluations, recovery and diagnostics.

CAYU selects and coordinates operational resources inside the authorized envelope. It may execute work natively or delegate a bounded technical task to OpenCode. It remains the single operational engine.

Do not create a competing task engine, model router, memory store, agent framework, scheduler, worker pool or privileged executor in SCC.

### 2.3 OpenCode and external tools — bounded execution capabilities

OpenCode, MCP servers, plugins, command-line tools, coding environments and federated peers are capabilities that can be invoked through governed interfaces. They are not new governance authorities or competing runtimes. They must have:
- explicit purpose and ownership;
- minimum required permissions;
- input/output contracts;
- version and dependency tracking;
- provenance and logs;
- time/budget limits where supported;
- a disable/revocation path;
- evidence of successful integration.

CAYU decides when operational work should be handled natively or delegated to OpenCode. SCC governs whether the requested business action is authorized. OpenCode executes the technical work it is given and returns results/evidence.

### 2.4 SCC-CAYU Cockpit and Copilot

- **SCC-CAYU Cockpit:** unified user interface. It does not merge SCC and CAYU data ownership.
- **SCC-CAYU Copilot:** transversal conversational interface. It retrieves context, interprets requests, explains state, helps plan and invokes permitted coordination paths.
- The Copilot is not a second Project Director, policy engine, task engine, worker controller or independent authority.
- The Copilot should use the same canonical project records and evidence interfaces as the Project Director.
- The Copilot must never invent commands, APIs, model capabilities, test results or repository state.

### 2.5 Project Director

The Project Director is a persistent project-direction responsibility, not a new runtime. It maintains and directs the project as a whole:
- charter and desired outcomes;
- scope and requirements baseline;
- architecture/design baseline;
- work breakdown and work packages;
- dependency graph and critical path;
- milestones and schedule forecast;
- resource/agent requirements;
- risks, issues, assumptions and decisions;
- change impact and re-planning;
- acceptance criteria and evidence-linked status;
- current state and next actions.

It coordinates work through SCC governance and CAYU native operational interfaces. It does not control workers directly or bypass approvals.

### 2.6 Authority chain

`Human owner → SCC governance/authorization → CAYU operational coordination → native CAYU execution or bounded OpenCode delegation → evidence → SCC acceptance/audit`

This is a logical responsibility chain, not a claim that every API or production connection has already been implemented.

---

## 3. Project operating model — how a request should become completed work

The target lifecycle is:

1. **Intake:** Copilot captures the request, initiator, desired outcome, constraints and urgency.
2. **Context recovery:** retrieve project records, prior decisions, artifacts, tasks, memory and current state. Preserve provenance and source timestamps.
3. **Classification:** determine project/domain, work type, risk, sensitivity and whether this is a new project or continuation.
4. **Discovery and clarification:** identify missing facts; research authoritative sources; state uncertainty rather than guess.
5. **Project direction:** Project Director establishes or updates charter, requirements, architecture, work packages, dependencies, milestones, risks and acceptance criteria.
6. **Governance:** SCC checks authority, scope, budget, policy and required human approvals.
7. **Need assessment:** determine whether to use an existing specialist, assemble a team or request creation/qualification of a specialist.
8. **Team design:** define roles, responsibilities, interfaces, dependencies, review and verification coverage.
9. **Operational allocation:** CAYU chooses agents, models, providers, tools, workers, context and resources within the authorized envelope.
10. **Execution:** CAYU runs native tasks/workflows or delegates technical work to OpenCode.
11. **Supervision:** observe task state, resource use, deadlines, failures, approvals and dependencies.
12. **Verification:** inspect artifacts, tests, source records, checksums, logs and acceptance criteria. Do not trust self-reported completion.
13. **Acceptance:** SCC records business/project acceptance or rejection, including the responsible authority.
14. **Memory and learning:** store durable decisions, verified facts, source provenance, outcomes and lessons in the correct owner system.
15. **Replanning:** update schedule, dependencies, risk and next work based on verified changes.
16. **Delivery and continuity:** provide the owner a concise result, evidence and outstanding decisions; preserve enough state to resume later.

A failure, timeout or lost acknowledgement must produce an explicit unknown/reconciliation state where the outcome is not known. Never blindly repeat a non-idempotent side effect.

---

## 3.1 Governed execution protocol — request to accepted delivery

The following is the concrete operating sequence for a request such as “build a scientific calculator.” It refines the lifecycle above; it does not introduce another runtime or authority.

1. **Request and Copilot intake.** The owner submits the request through SCC-CAYU Cockpit. The transversal Copilot captures the desired outcome, constraints and urgency, identifies the project or proposes a new one, and remains available throughout the lifecycle. It is an interface and context assistant, not an executor or approver.
2. **SCC direction and context selection.** SCC recovers the authoritative project baseline and relevant prior decisions. It selects only the memory/context sources needed for this request, with provenance and access scope; it does not indiscriminately inject every memory. It classifies the work as a new project or an existing-product change and selects the applicable documented route: Route A for a new project or Route B for improvement/update of an existing product. Route-stage definitions remain in their owning Route A/B documents.
3. **Team and capability design.** SCC's project-direction responsibility assesses which specialist roles are required for each stage, what each role owns, and where independent review is needed. The design identifies the responsible runtime/model/tool capabilities and the Copilot's support points. Agent selection is a proposal within SCC governance; it does not register or activate runtime workers by itself.
4. **Prompt engineering and governed work package.** The Prompt Engineering responsibility, supported by the Prompt Engineering Agent where qualified, prepares and reviews the stage instructions. Each prompt must be concise without dropping requirements; truthful and source-grounded; deterministic where the task permits; explicit about context, inputs, outputs, constraints, permitted tools, side effects, stop conditions and acceptance criteria. It must reject contradictions, unsupported assumptions and attempts to escalate authority. Prompts cannot grant permissions or override SCC policy. SCC packages the approved scope, selected context references, roles, dependencies, budget/authorization references and acceptance criteria into a governed work request for CAYU.
5. **CAYU operational direction.** CAYU receives the governed request, validates its contract and authorization envelope, decomposes it into native tasks/workflows, and selects agents, models, providers, tools, workers and resources using its native capabilities. CAYU remains the sole operational coordinator.
6. **Bounded OpenCode execution.** When coding or another delegated technical capability is appropriate, CAYU dispatches a bounded assignment to OpenCode. OpenCode uses only the agents, models, ECC skills, commands, hooks, MCP tools and workspace permissions allowed for that assignment. OpenCode is an execution environment; it cannot change scope, authorize side effects or bypass CAYU/SCC.
7. **Return and CAYU verification.** OpenCode returns artifacts, source revisions, test output, logs and execution metadata to CAYU. CAYU checks task completion, artifact integrity/read-back, tests, errors, resource use and the defined acceptance criteria. A model or agent saying “done” is not evidence. Failed or uncertain outcomes remain failed/blocked/unknown and follow CAYU recovery/reconciliation rather than blind resubmission.
8. **SCC governance acceptance.** CAYU returns the result and evidence references to SCC. SCC checks compliance with the approved request, scope, authorization, decisions and business/project acceptance criteria, then records acceptance, rejection or required remediation. CAYU task success is not automatically SCC acceptance.
9. **Owner delivery and continuity.** The Cockpit/Copilot presents the deliverable, evidence, limitations, unresolved risks and decisions requiring the owner's authority. SCC preserves governance decisions and project history; CAYU retains its native operational records. The next stage or Route step proceeds only under the applicable authorization and dependency conditions.

**Responsibility rule:** SCC decides what is authorized and what constitutes business/project acceptance; CAYU decides how authorized work is operationally executed; OpenCode performs only bounded delegated work; the Copilot accompanies and explains the process without becoming a parallel director, policy engine, scheduler or worker controller.

**Prompt-role boundary:** “Director of Prompts” is a responsibility within SCC's project-direction/governance process, not a new independent agent platform. The Prompt Engineering Agent defined in AGENT-COMPONENTS-LAB is a reusable role/profile; PR #19 does not prove that it is registered as a live CAYU runtime agent or that it is already deployed across all projects.

## 3.2 Lifecycle integration matrix — capabilities present at every stage

The capabilities below are not optional side workflows or independent products. They are integrated responsibilities in the same project lifecycle. The Project Director maintains continuity and direction; SCC retains governance authority; CAYU retains operational coordination; Copilot remains the transversal interface.

| Lifecycle stage | SCC / Project Director | Memory and context | Copilot participation | Agent selection | Director of Prompts | Gate / durable output |
|---|---|---|---|---|---|---|
| 1. Intake and project binding | SCC identifies owner, project, authority and whether the request creates or changes a project. Project Director opens or resumes the project baseline. | Retrieve only relevant accepted project memories, decisions, requirements, artifacts and current state; preserve source, timestamp, revision and access scope. | Captures intent, asks only material clarifications, summarizes the request and keeps the conversation bound to the same project/session. | No activation yet; identify likely capability families only. | No execution prompt yet; may normalize the request into a structured brief without inventing requirements. | Intake record with owner, project ID, outcome, constraints, unknowns and provenance. |
| 2. Discovery and classification | Project Director classifies domain, work type, risk, sensitivity, new/existing project and applicable Route A or Route B. SCC resolves authority and policy constraints. | Retrieve route-relevant technical knowledge and prior evidence; mark stale, disputed, unverified and missing facts. | Explains recovered context and uncertainty; supports research/clarification through permitted interfaces. | Identify candidate specialist profiles and capability gaps; do not register or launch workers. | Discovery report, route decision, constraints and explicit assumptions. |
| 3. Definition and baseline | Project Director establishes/updates charter, goals, non-goals, requirements, priorities, architecture constraints, dependencies and acceptance criteria. SCC approves material scope/budget/policy decisions. | Link every material requirement/decision to accepted source records; preserve baseline revisions and supersession. | Helps owner review options, requirements and trade-offs; surfaces decisions requiring human authority. | Assess which roles are needed for requirements, architecture, implementation, testing, security and review. | Approved project baseline and traceable requirements; SCC authorization where required. |
| 4. Planning and stage design | Project Director decomposes the route into stages, work packages, dependencies, milestones, risks and exit criteria. | Supply relevant patterns, prior lessons and project artifacts, not unrestricted transcript dumps. | Explains the plan, blockers and decision points; supports authorized replanning. | Produce stage-specific role/agent assignment proposal with responsibilities, interfaces and independent review coverage. | Work breakdown and dependency plan; no task is executable before its prerequisites and authority are satisfied. |
| 5. Prompt design and authorization | SCC confirms scope, risk, budget, tool permissions and required human approvals. Project Director owns alignment between stage objective and project baseline. | Attach selected context references and provenance to each prompt manifest; distinguish trusted requirements from untrusted retrieved material. | Makes the proposed instructions and consequences understandable; does not approve or widen permissions. | Director of Prompts prepares/reviews concise, truthful, source-grounded instructions with inputs, outputs, constraints, allowed tools, prohibited actions, stop conditions and acceptance criteria. | Versioned prompt/work-package manifest and authorization envelope. Prompt text cannot grant authority. |
| 6. Operational allocation and execution | Project Director supervises stage progress against the baseline; SCC handles governance changes. | CAYU receives only the bounded task context it needs through native Memory/Knowledge/session mechanisms. | Tracks progress, answers questions and invokes only permitted coordination paths; never dispatches workers independently. | SCC proposes required roles; CAYU maps them to available native runtime agents/models/tools/workers and schedules execution. | CAYU task/workflow/session IDs, authorized assignment and execution record. |
| 7. Supervision, return and verification | Project Director updates project state from observed evidence, not agent claims. SCC handles escalations and authorization changes. | Store references to artifacts, logs, test results and task/session revisions with provenance; do not promote unreviewed output to accepted project memory. | Explains status, blockers, failures and evidence gaps; helps formulate the next permitted action. | Review prompt/assignment drift when a stage fails or scope changes; prepare a revised prompt only after the change is authorized. | CAYU verifies artifact read-back, tests, integrity, resource use and stage acceptance criteria. |
| 8. SCC acceptance and delivery | SCC independently accepts, rejects or requests remediation. Project Director updates the approved project baseline and release/delivery state only after the decision. | Persist accepted decisions, verified facts, lessons and source lineage in their canonical owner systems; preserve rejected/unverified material as such. | Presents deliverables, evidence, limitations, residual risks and decisions requiring owner authority. | Close the prompt/assignment record and capture reusable lessons without treating generated text as policy. | SCC acceptance/rejection record, evidence links and owner delivery. |
| 9. Replanning, maintenance and resumption | Project Director resumes from the latest approved baseline, re-evaluates dependencies and initiates the next route stage or change request. SCC authorizes material changes. | Retrieve current, non-superseded context; revalidate time-sensitive knowledge and retain memory lineage across sessions/restarts. | Remains available across stages and future sessions, resumes the project context and clearly distinguishes known from stale/unknown. | Reassess prompt templates and stage instructions against changed requirements, tools, models and policy. | Revised baseline, next eligible work, authorization and durable handoff. |

**Lifecycle invariants:** (a) Copilot is present from intake through resumption but is not an authority or worker controller; (b) Project Director maintains project direction and continuity but does not replace SCC governance or CAYU execution; (c) agent selection is a governed proposal followed by CAYU runtime allocation, never implicit worker activation; (d) Director of Prompts is a responsibility in SCC's project-direction process, not a separate engine; (e) Memory retrieval is scoped and provenance-bearing, and generated content is not automatically accepted memory; (f) each stage has an explicit evidence-based exit gate.
## 4. Persistent information model — do not duplicate sources of truth

### 4.1 SCC-owned institutional/project records

SCC should own authoritative project and governance data:
- company/owner identity and agent mandates;
- project charter, objectives, stakeholders and approved scope;
- requirements and change history;
- architecture decisions and approved baselines;
- work packages, dependencies, milestones and schedule commitments;
- business budgets and approvals;
- risks, issues, assumptions and decisions;
- acceptance criteria and final acceptance;
- source registry, provenance, memory lineage and audit events.

**Important unresolved item:** the physical canonical schema/table ownership for every project artifact must be verified in SCC's actual migration and persistence code. A logical data model document is not proof that the corresponding database tables exist.

### 4.2 CAYU-owned operational records

CAYU remains authoritative for:
- native task and session identifiers/state;
- worker execution and runtime events;
- model/provider calls and operational usage;
- runtime approvals;
- tools and execution diagnostics;
- operational memory/knowledge;
- native artifacts and their storage.

SCC should store stable references, source timestamps, integrity metadata and governance projections. It must not copy CAYU's runtime database or pretend that a reference is the underlying artifact.

### 4.3 Memory versus Knowledge

The upstream CAYU memory foundation distinguishes durable canonical Knowledge from broader Memory/retrieval. `AgentWorkContext` is an immutable/revisioned description of a stable task context; it is not a project plan, prompt, task-store replacement or workflow engine.

Consequences:
- CAYU Memory/Knowledge is not a replacement for SCC institutional memory.
- SCC project memory is not a replacement for CAYU operational memory.
- Recalled content is evidence/reference data with provenance, not executable instruction or authority.
- Contradictions must be preserved and resolved through explicit review; do not silently overwrite.
- Project baseline and decision records must be versioned and attributable.
- Copilot should retrieve only within the user's authorized project/principal scope.

See `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md`.

---

## 5. What has been investigated and found

This section records actual investigation results, not assumptions. Each finding is scoped to the branch/PR where it was found.

### 5.1 SCC-CAYU repository — default branch `main`

Repository: [SCC-CAYU](https://github.com/YvanCastilloQuezada/SCC-CAYU)

Root and technical documents inspected:
- `README.md`
- `ARCHITECTURE.md`
- `ROADMAP.md`
- `docs/CAYU-0.28.0-SCC-INTERFACE-MAPPING.md`
- `docs/SCC-CAYU-INTEGRATION-CONTRACT.md`
- `docs/SECURITY.md`
- `docs/INSTALLATION-REGISTER-24-PRODUCTS.md`
- `docs/adr/ADR-0001-cayu-motor-scc-gobierno.md`
- `docs/adr/ADR-0003-governed-external-components.md`
- relevant generated application documentation and configuration paths.

Verified main-branch architecture:
- CAYU is pinned to 0.28.0.
- CAYU owns runtime agents, models, tasks, sessions, tools, workers, memory/knowledge, approvals, recovery and execution.
- SCC is a later governance integration layer in the main-branch baseline.
- SCC must not access CAYU private modules or its database directly.
- The generic SCC-CAYU integration contract is proposed, not operational on main.
- The generated application is intended to be built from the official CAYU 0.28.0 CLI/scaffold, not by copying framework internals.
- Python 3.14 is the preferred host runtime in the project documentation; declared package support remains Python >=3.11.
- A green scaffold check is not evidence of live model inference.
- The current main-branch README/architecture do not demonstrate an end-to-end Project Director or transversal Copilot.

### 5.2 SCC-CAYU — Agent Director and lifecycle modules on integration branch

Inspected branch: `integration/scc-cayu-workload-identity-20261220`.

Files inspected:
- `packages/opc_agents/src/opc_agents/agent_director/__init__.py`
- `packages/opc_agents/src/opc_agents/agent_team.py`
- `packages/opc_agents/src/opc_agents/agent_need_assessment.py`
- `packages/opc_agents/src/opc_agents/agent_lifecycle.py`
- `packages/opc_agents/src/opc_agents/delivery_lifecycle.py`
- `packages/opc_agents/src/opc_agents/cayu_opportunity_workflow.py`
- related registry/service/lifecycle/contract files where found.

Findings:
- AgentDirector compiles a project context and prepares manifests/prompts/recommendations; it explicitly does not execute agents, grant permissions or approve work.
- ProjectContext includes project identity, request, domain/type, goals/users, phase, constraints, risks, assumptions, uncertainties, authorized sources and version.
- AgentNeedAnalyzer considers reuse of an existing specialist, team formation or creation of a new specialist.
- AgentTeamDesigner designs roles, responsibilities, coverage, interfaces, criteria and dependencies.
- AgentLifecycle governs agent lifecycle.
- DeliveryLifecycle defines milestone-like records with owner, dates, acceptance criteria, evidence references, risks and dependencies.
- The opportunity workflow is use-case-specific; it is not a universal Project Director.
- These findings are branch-specific. They must not be represented as integrated into main until the branch/PR is merged and reviewed.

### 5.3 SCC-CAYU PR #1 — OPC agent catalog and opportunity workflow

PR: [SCC-CAYU #1](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1)  
Head branch: `feature/opc-agent-catalog-v1`  
Base: `main`  
Status in the inspected snapshot: open, not merged; GitHub reported not mergeable. Recheck before acting.

Inspected implementation/documentation includes:
- `packages/opc_agents/` agent catalog and lifecycle documentation;
- `agent_director`, `agent_need_assessment`, `agent_team`, lifecycle and delivery modules;
- Route A stages: `docs/STAGE_01_PRELIMINARY_STUDY.md` through `docs/ROUTE_A_STAGES_05_10.md`;
- Route B: `docs/ROUTE_B_EXISTING_PRODUCT.md`;
- `docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md`;
- `docs/SCC_CAYU_OPPORTUNITY_WORKER.md`;
- `packages/opc_agents/docs/FIVE_PHASE_OPPORTUNITY_EVALUATION.md`;
- native CAYU app integration files in `cayu-app/integrations/`, `cayu-app/operations/` and app composition.

Implementation facts found in the PR:
- CAYU task type: `scc.opportunity.evaluate`.
- IPC protocol name: `scc-cayu-ipc`, version 1.
- Operations include `health`, `submit_task`, `inspect_task`, `read_artifact`.
- Local IPC uses a Unix-domain socket and Linux `SO_PEERCRED`.
- `SO_PEERCRED` authenticates a Unix UID, not a unique process or human. Processes running as the same UID can connect. This is a material security boundary; do not describe it as complete human/service authentication.
- SCC must authenticate the caller and verify the authorization receipt before submitting governed work.
- Task input binds SCC operation/project/task/actor and a canonical payload digest.
- Task identity is deterministic from project + operation ID; exact duplicate envelopes return the existing task, conflicting reuse is rejected.
- The opportunity workflow has three independent parallel assessments, then Red Team, integrator, verification and ArtifactStore handoff (the exact implementation sequence is described in the PR's workflow code/docs).
- The runbook treats RTX 3060 and RTX A400 as separate inference endpoints, not combined VRAM.
- A CAYU task completion does not equal SCC acceptance or authorize financial/external side effects.

#### CI evidence for PR #1

Workflow run: [50472927251](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/50472927251).

The run's `opc_agents` and `cayu-app` jobs were independently retrieved and both completed successfully. The CAYU job included `cayu check`, pytest and ArtifactStore adapter tests.

Evidence limits:
- This proves those jobs passed for the commit tested by that run.
- It does not prove live RTX 3060/A400 inference, throughput, real token metering, model quality, process-kill recovery, production IPC security or deployment on the owner's host.
- Later documentation changes on the PR branch occurred after that CI run; a fresh run is required for the latest branch head.
- The PR remains open and not part of main.

### 5.4 SCC repository — default branch and stacked PRs

Companion repository: [SCC](https://github.com/YvanCastilloQuezada/SCC).

The SCC main README was found to describe an older architecture in which SCC itself owned an autonomous software-engineering runtime, agent factory, model gateway, planning engine and code factory. That conflicts with the later adopted SCC-governance/CAYU-runtime separation. A documentation-only correction has been prepared on SCC PR #18; it is not yet merged.

The active implementation is spread across stacked PRs:

| PR | Head/base relationship | Found scope | Key limitation |
|---|---|---|---|
| [#5](https://github.com/YvanCastilloQuezada/SCC/pull/5) | architecture docs → main | Master architecture, runtime contract, domain model, acceptance scenarios | Older CAYU 0.27.0 snapshot |
| [#7](https://github.com/YvanCastilloQuezada/SCC/pull/7) | `feat/copilot-http-integration-hardening` → `feat/f1-scc-core-foundation` | Copilot sessions/HTTP, memory, CAYU IPC/evidence path, project memory and model registry | Not merged; includes vendored CAYU 0.27.0 while summary refers to 0.28.0 |
| [#13](https://github.com/YvanCastilloQuezada/SCC/pull/13) | governance read API branch → PR #7 branch | authorization/read APIs, fenced dispatch intent, artifact evidence, budget settlement/reconciliation | Newer auth/motor-binding tests described as pending |
| [#15](https://github.com/YvanCastilloQuezada/SCC/pull/15) | workload verifier → PR #13 branch | HMAC-signed short-lived workload credentials | Latest tests need commit-specific verification |
| [#16](https://github.com/YvanCastilloQuezada/SCC/pull/16) | negative tests → PR #15 branch | missing-token route tests | PR description says tests not yet executed |
| [#17](https://github.com/YvanCastilloQuezada/SCC/pull/17) | federation/trust → PR #15 branch | peer trust registry and budget attribution projection | PR description says new tests not yet executed |
| [#9](https://github.com/YvanCastilloQuezada/SCC/pull/9) | OPC governance branch | single-owner OPC, agent mandates and approval policy | Must be reconciled with agent catalog and owner authority |
| [#14](https://github.com/YvanCastilloQuezada/SCC/pull/14) | governed dispatch branch | dispatch API/threading fix | GitHub reported not mergeable; overlap with #13 must be reconciled |

These PRs are not part of SCC main unless merged. A downstream PR may contain the changes of its base branch; never interpret a stacked PR as independent or merge it out of order.

#### SCC implementation findings

PR #7:
- principal-scoped Copilot sessions and HTTP operations;
- Copilot memory code;
- project-memory ingestion/source registry/lineage/contradiction-related modules;
- CAYU IPC transport and opportunity evidence verification;
- dual-GPU demo/configuration;
- model registry work.

PR #13:
- authorization and dispatch-intent projections;
- fenced claim/lease/dispatch lifecycle;
- runtime submission receipts;
- artifact readback and evidence verification;
- atomic terminal intent and budget settlement;
- reconciliation worker/poller.

PR #15/#16:
- short-lived HMAC-signed workload credentials;
- server-side binding of issuer/subject/motor/permissions and token constraints;
- one-time `jti` consumption is part of the described design;
- negative tests for missing credentials.

PR #17:
- federated peer trust registry;
- issuer/subject/key ID and credential fingerprint binding;
- scope/endpoint allowlists;
- budget attribution projection;
- provider/model-level attribution remains unavailable until trusted receipts carry those identifiers.

Important: PR descriptions are not sufficient proof of every behavior. Inspect exact source and tests before changing status to verified.

### 5.5 Material version mismatch

SCC PR #7's changed-file inventory includes `vendor/cayu/0.27.0`, while its PR description refers to CAYU 0.28.0 integration. SCC-CAYU PR #1 targets CAYU 0.28.0.

This must be resolved before asserting compatibility:
- inspect the actual imported vendored code;
- inspect dependency declarations and lockfiles;
- inspect application composition and runtime package version;
- inspect which IPC/API implementation is actually invoked;
- identify whether 0.27.0 is an unused historical fixture, active runtime source or compatibility shim.

Never silently relabel vendored 0.27.0 as 0.28.0.

---

## 6. Repository map — where to find each thing

### 6.1 SCC-CAYU repository

| Path | Responsibility | Current interpretation |
|---|---|---|
| `README.md` | project entry point, setup and navigation | main architecture baseline; link to evidence index and project docs |
| `ARCHITECTURE.md` | responsibility boundaries and deployment topology | CAYU runtime / SCC governance / Project Director / Copilot boundaries |
| `ROADMAP.md` | staged delivery and acceptance | F0–F5; Project Director/Copilot in F4 |
| `docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md` | cross-repository audit map | read before any repeat search |
| `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md` | Project Director, lifecycle, memory ownership, acceptance | detailed target architecture and evidence |
| `docs/SCC-CAYU-INTEGRATION-CONTRACT.md` | logical SCC-to-CAYU contract | proposed; not equivalent to deployed adapter |
| `docs/CAYU-0.28.0-SCC-INTERFACE-MAPPING.md` | upstream CAYU public API/resource-router mapping | source-inspected HTTP seam; not proof of mounted integration |
| `docs/SECURITY.md` | deployment/security rules | review against IPC gateway and production threat model |
| `docs/INSTALLATION-REGISTER-24-PRODUCTS.md` | external product/component inventory | currently records 23 identified products and one unresolved slot |
| `docs/adr/ADR-0001-cayu-motor-scc-gobierno.md` | CAYU runtime / SCC governance decision | architecture decision |
| `docs/adr/ADR-0002-e2e-acceptance.md` | E2E acceptance philosophy | acceptance evidence rules |
| `docs/adr/ADR-0003-governed-external-components.md` | external component governance | least privilege and no responsibility duplication |
| `cayu-app/` | generated CAYU application | use official pinned generator/runtime; inspect before extension |
| `cayu-app/app.py` | generated app composition | PR #1 adds integration wiring here; branch-specific |
| `cayu-app/integrations/` | integration adapters/gateways | PR #1 IPC server candidate |
| `cayu-app/operations/` | native task definitions/workers | PR #1 opportunity task and worker |
| `cayu-app/configuration/` | settings/model catalog/config | inspect exact branch before changing |
| `packages/opc_agents/` | OPC agent catalog, need assessment, team design and lifecycle | PR #1 branch candidate, not main |
| `packages/opc_agents/docs/FIVE_PHASE_OPPORTUNITY_EVALUATION.md` | five-phase opportunity workflow | use-case-specific workflow |
| `docs/STAGE_01_PRELIMINARY_STUDY.md` … `docs/ROUTE_A_STAGES_05_10.md` | Route A stages | PR #1 candidate documentation |
| `docs/ROUTE_B_EXISTING_PRODUCT.md` | Route B existing product | PR #1 candidate documentation |
| `docs/SCC_CAYU_OPPORTUNITY_WORKER.md` | opportunity worker and integration | PR #1 candidate |
| `docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md` | separate GPU endpoints/run procedure | PR #1 candidate; host validation required |

### 6.2 SCC repository

| Path | Responsibility | Current interpretation |
|---|---|---|
| `README.md` | SCC project entry point | older main text corrected in open SCC PR #18 |
| `docs/SCC_MASTER_ARCHITECTURE.md` | SCC target architecture | PR #5/#7 ancestry |
| `docs/SCC_RUNTIME_ADAPTER_CONTRACT.md` | runtime adapter contract | older 0.27.0/HTTP snapshot; reconcile |
| `docs/SCC_DOMAIN_DATA_MODEL.md` | logical domain model | verify against physical migrations |
| `docs/SCC_ACCEPTANCE_SCENARIOS.md` | target acceptance scenarios | map every scenario to tests/evidence |
| `docs/SCC_COPILOT.md` | Copilot architecture | PR #7 branch |
| `docs/SCC_HTTP_API.md` | HTTP API | PR #7 plus stacked PR #13/#15 changes |
| `docs/PROJECT_MEMORY_ACCEPTANCE_LINEAGE.md` | project memory/provenance/lineage | PR #7 branch |
| `docs/SCC_CAYU_ADAPTER_CONTRACT.md` | SCC/CAYU adapter contract | PR #7 branch; compare with CAYU 0.28 |
| `docs/SCC_CAYU_COMPATIBILITY_MATRIX.md` | version compatibility | older 0.27 snapshot; update after mismatch resolution |
| `docs/SCC_CAYU_INTEGRATION_RUNBOOK.md` | integration operations | PR #7 branch; reconcile IPC/HTTP and version |
| `docs/SCC_OPPORTUNITY_RECONCILIATION_WORKER.md` | reconciliation worker | PR #13 branch |
| `docs/FEDERATED_TRUST_AND_RUFLO_ADOPTION.md` | federated trust | PR #17 branch; tests pending in recorded description |

The SCC cross-repository status and PR dependency graph are also recorded in SCC's own `docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md` on its documentation PR branch.

---

## 7. Current documents and pull requests

### 7.1 SCC-CAYU documentation PR

[PR #18 — docs: document Project Director and durable project memory](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/18)

Branch: `docs/project-direction-and-memory-architecture-20261221`  
Base: `main`  
Snapshot: open, draft, not merged. It was mergeable at the last verification. Recheck current status.

Files included in the PR at last verification:
- `README.md`
- `ARCHITECTURE.md`
- `ROADMAP.md`
- `docs/CAYU-0.28.0-SCC-INTERFACE-MAPPING.md`
- `docs/SCC-CAYU-INTEGRATION-CONTRACT.md`
- `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md`
- `docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md`

This handoff dossier is to be added at repository root and linked from README.

### 7.2 SCC documentation PR

[SCC PR #18 — docs: reconcile SCC architecture and evidence index](https://github.com/YvanCastilloQuezada/SCC/pull/18)

Branch: `docs/reconcile-architecture-and-evidence-20261221`  
Base: `main`  
Snapshot: open, draft, not merged; mergeable at last verification. Contains README correction and SCC documentation/evidence index.

### 7.3 Runtime PRs

- SCC-CAYU PR #1: opportunity workflow and OPC agent catalog candidate.
- SCC PR #7/#13/#15/#16/#17: stacked Copilot, memory, governed dispatch, authentication and federation candidate.
- SCC PR #9: OPC identity/mandate/governance candidate.
- SCC PR #14: dispatch changes requiring reconciliation.

Do not merge, close, rebase or overwrite these PRs without checking their latest head/base, CI and dependencies. No merge was performed as part of this documentation work.

---

## 8. What is implemented, what is only designed, and what is not proven

| Capability | Evidence/status | What must not be claimed |
|---|---|---|
| CAYU 0.28.0 pinned foundation | documented in SCC-CAYU main | does not prove configured production runtime |
| CAYU native agents/tasks/sessions/workers/memory/knowledge | native CAYU capability and docs | does not prove all are correctly configured on host |
| SCC governance architecture | target docs and SCC PR branches | not fully integrated into SCC-CAYU main |
| Generic SCC-CAYU adapter | logical contract and upstream API mapping | not a complete deployed generic adapter |
| Opportunity IPC task/worker | implemented in SCC-CAYU PR #1 | not merged or host production accepted |
| OPC AgentDirector/team/lifecycle | source in PR/integration branches | not universal Project Director or main-branch integration |
| Five-phase opportunity workflow | PR #1 source/docs and successful recorded CI | not general-purpose project lifecycle |
| Dual-GPU configuration | PR #1 runbook/config candidate | not proof of live model inference or combined VRAM |
| SCC Copilot sessions/HTTP | source in SCC PR #7 branch | not production transversal Copilot |
| SCC project memory/lineage | source/docs in SCC PR #7 branch | physical canonical schema and complete operational acceptance still require verification |
| Governed dispatch/budget settlement | source in SCC PR #13 branch | newer tests and production failure behavior not yet fully verified |
| HMAC workload authentication | source in SCC PR #15 | rotation/revocation/negative test execution must be verified |
| Federated trust | source/docs in SCC PR #17 | tests and production remote trust not accepted |
| Universal Project Director | target architecture only | not E2E implemented |
| Transversal Copilot across all domains/projects | target architecture plus partial SCC PR code | not E2E accepted |
| Durable cross-session project continuity | target requirements and partial memory code | not demonstrated end-to-end across restart/new session |
| Human approval and owner control | architecture and partial SCC mandate code | complete authority chain not yet accepted |
| OPC full autonomous operation | strategic objective | not currently proven as an operational company |

---

## 9. Implementation plan — ordered and dependency-aware

This is the recommended implementation sequence. Do not jump directly to adding more agents or UI before the underlying project records, authorization and evidence lifecycle are sound.

### Phase A — establish one reliable source of truth

1. Reconcile SCC PR #5/#7 architecture and decide which branch becomes the accepted architecture base.
2. Inspect SCC migrations and persistence code to identify canonical tables for owner, agent, project, decisions, approvals, budgets, project memory and audit.
3. Compare the logical domain model with physical schema and migration history.
4. Resolve whether any duplicate project/memory/identity stores exist; retain one authoritative owner for each data domain.
5. Reconcile CAYU 0.27.0 versus 0.28.0 in SCC vendored source, dependency lock and runtime composition.
6. Record exact schema/API versions and migration compatibility.

**Exit gate:** a verified ownership map of every persistent domain, with physical paths/schema, migration owner, API and retention policy.

### Phase B — establish secure SCC-to-CAYU execution

1. Compare SCC PR #7 IPC transport with SCC-CAYU PR #1 IPC gateway: protocol, socket permissions, peer identity, authorization receipt, task envelope, idempotency, artifact retrieval and failure behavior.
2. Resolve the `SO_PEERCRED` same-UID limitation with an authenticated workload identity/authorization design.
3. Inspect and validate SCC PR #13 dispatch fencing, lease expiry, stale claims, retries, runtime submission receipt and atomic budget settlement.
4. Verify PR #15 HMAC token issuer/subject/motor/scope/audience/expiry/jti semantics, key rotation and revocation.
5. Verify PR #16 negative authentication tests and PR #17 peer trust tests on their actual latest commits.
6. Define one canonical versioned integration contract and distinguish the specialized opportunity task from generic project work.
7. Prove no SCC direct database access to CAYU and no ungoverned fallback execution path.

**Exit gate:** authenticated, scoped, idempotent, auditable dispatch with readback and reconciliation; no task can execute outside its approved envelope.

### Phase C — finish Project Director foundation

1. Define the canonical project baseline schema and versioning.
2. Bind project charter, requirements, architecture, work breakdown, dependency graph, milestones, schedule, risks, decisions and acceptance criteria to SCC-owned records.
3. Map each work package to native CAYU task/workflow/session/worker/artifact references.
4. Reuse AgentDirector, AgentNeedAssessment and AgentTeamDesigner only after reviewing their branch implementation, tests and authority boundaries.
5. Define lifecycle states and transition rules: proposed, approved, ready, active, blocked, awaiting decision, verification, accepted, rejected, cancelled, superseded.
6. Implement evidence-based completion and change control.
7. Define recovery/replanning after agent failure, runtime outage, scope change or lost acknowledgement.

**Exit gate:** a non-software project and a software project can each be planned, executed, tracked, replanned and accepted without creating another task engine.

### Phase D — complete the transversal Copilot

1. Inspect SCC PR #7 Copilot routes, session service, principal resolver, memory contract and tests.
2. Bind Copilot to canonical project records and the Project Director interface.
3. Support new project, project continuation, status, research, planning, task delegation, decision preparation, approval requests, evidence review and handoff.
4. Make context recovery source-aware: project, session, decision, task, artifact, document and current branch/commit.
5. Enforce principal/project access boundaries and prompt-injection defenses for retrieved files, memory and external content.
6. Keep Copilot conversational; it should not create duplicate project state or directly command workers.
7. Add explicit uncertainty, conflict and freshness reporting.

**Exit gate:** Copilot can resume multiple project types from durable records and initiate only authorized operations.

### Phase E — operational acceptance

Run reproducible tests for:
- new project creation and continuation after a new chat;
- runtime restart and task recovery;
- project isolation and principal authorization;
- scope change and re-authorization;
- agent/model/tool failure and team reassignment;
- dependency blockage and schedule re-planning;
- evidence traceability from requirement to artifact and acceptance;
- budget reservation, usage receipt, settlement and reconciliation;
- lost acknowledgement and idempotent retry;
- CAYU offline and SCC offline behavior;
- GPU endpoint selection and actual inference on each GPU separately;
- approval-required actions and denial paths;
- backup, restore and audit history.

**Exit gate:** test outputs, CI run IDs, exact commit SHAs and host logs are retained. A feature is not accepted by verbal report or code presence.

### Phase F — production readiness and OPC operations

1. Establish least-privilege service identities, key rotation and incident response.
2. Define backup/restore, retention, deletion and disaster recovery.
3. Add observability for task state, budgets, failures, model health and agent activity.
4. Establish human escalation and approval thresholds.
5. Validate operating costs and capacity with real workloads.
6. Run the OPC with bounded responsibilities, auditable authority and human control.
7. Add new specialist domains only through the same capability qualification and governance process.

---

## 10. Immediate next investigations — do not repeat completed searches

These are the next concrete work items, prioritized by dependency:

1. **SCC PR #7 Copilot and memory source:** inspect exact current code, API routes, session persistence, principal authorization, memory source registry, ingestion, lineage, contradiction review and migrations.
2. **SCC PR #13 dispatch:** inspect all lifecycle mutation routes, fencing/leases, stale-claim recovery, idempotency and atomic settlement.
3. **SCC PR #15/#16 authentication:** inspect HMAC implementation, key lifecycle, replay prevention and test execution.
4. **SCC PR #17 federation:** inspect trust scope, key fingerprint binding, revocation and remote evidence.
5. **CAYU version discrepancy:** identify exactly which 0.27.0 vendored files are imported by SCC PR #7 and whether runtime actually uses 0.28.0.
6. **SCC PR #9 OPC governance:** compare owner/agent identity and mandate records against the OPC agent catalog in SCC-CAYU PR #1; avoid duplicate authority.
7. **SCC-CAYU PR #1 mergeability:** inspect conflicts/branch drift and current CI on latest head; do not solve by overwriting unrelated work.
8. **Physical persistence map:** inspect SCC migrations and models; publish table/schema/path map with blob SHAs.
9. **Acceptance traceability:** map every scenario in `docs/SCC_ACCEPTANCE_SCENARIOS.md` to source, test, CI, host run or PENDING.
10. **Security review:** revisit `SO_PEERCRED`, same-UID access, IPC socket ownership/permissions, signed workload identity and authorization receipt binding.

When each item is complete, update the corresponding SCC/SCC-CAYU topic document and this dossier. Do not run a full repository audit again unless the branch/commit materially changes.

---

## 11. Known risks, contradictions and design constraints

1. **Version drift:** SCC PR #7 includes vendored CAYU 0.27.0 while the target runtime is 0.28.0.
2. **Transport divergence:** generic HTTP resource-router mapping and specialized Unix IPC opportunity integration are distinct paths; do not conflate them.
3. **IPC identity:** `SO_PEERCRED` proves UID, not process or human identity.
4. **Stacked PRs:** SCC PR #7 → #13 → #15 → #16/#17 are dependent; merging out of order can lose or misrepresent changes.
5. **PR status:** open PR code is not main; green CI for an earlier SHA does not validate later commits.
6. **Project Director gap:** agent selection, team design and milestone records alone do not constitute universal project direction.
7. **Copilot gap:** sessions and HTTP routes alone do not establish a safe transversal Copilot with durable context, permissions and project continuity.
8. **Memory ambiguity:** SCC project memory and CAYU operational memory/knowledge must not become competing stores.
9. **Evidence gap:** successful agent response is not acceptance; CI does not prove host GPU or production behavior.
10. **GPU configuration:** RTX 3060 and RTX A400 are separate devices/endpoints; do not sum VRAM or assume multi-GPU model sharding.
11. **External tools:** installation or presence in a component inventory does not prove integration, safe permissions or runtime usability.
12. **OPC authority:** AI agents may execute delegated work but do not become the legal owner or override human approval requirements.

---

## 12. Documentation governance — how this dossier must stay current

Every future research or implementation session must follow this procedure.

### Before research
- Read this dossier and `docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md`.
- Check latest PR head/base SHAs.
- Identify whether the exact source was already inspected and whether its SHA changed.
- State the unanswered question before searching.

### After research
Record:
- repository and full path;
- branch, commit SHA and file/blob SHA where available;
- what was actually read or executed;
- finding and its evidence level;
- implications and architectural decision;
- unresolved risk;
- next action and owner.

### After a change
- update the owning topic document;
- update the repository evidence index;
- update this root handoff dossier;
- link the PR/commit and retain validation scope;
- mark superseded claims with dates and replacement links;
- verify the changed files on the target branch.

### Never
- do not repeat searches just because a new chat begins;
- do not say a feature is implemented because a document describes it;
- do not say tests passed because test files exist;
- do not transfer CI status from one SHA to another;
- do not say a PR is merged when it is open;
- do not erase historical decisions or valuable evidence;
- do not delete branches, worktrees, backups, data or local-only work without identifying their exact contents and dependencies;
- do not add duplicate infrastructure when a native CAYU capability already meets the requirement;
- do not invent paths, APIs, commands, model settings or runtime state.

## 13. Current snapshot and confidence

At the time of this dossier:
- SCC-CAYU main is a CAYU 0.28.0 foundation with documented future SCC governance integration.
- SCC-CAYU PR #1 contains a substantial opportunity/OPC workflow candidate and a successful recorded CI run, but is not merged and still requires mergeability/security/host acceptance.
- SCC-CAYU PR #18 contains the architecture and documentation consolidation, and is open/draft.
- SCC PR #7 and descendants contain substantial Copilot, project-memory, IPC, dispatch, authentication and federation candidates, but remain stacked/open.
- SCC PR #18 corrects the SCC README and adds the companion evidence index; it is open/draft.
- Universal Project Director and production transversal Copilot remain target capabilities, not end-to-end accepted systems.
- No merge, deployment, host GPU inference or production acceptance was performed by this documentation work.

**Confidence rule:** confidence attaches to a specific source, branch, commit and validation result. If any of those changes, reassess only the affected claims.

---

## 14. Canonical links

### SCC-CAYU
- [Repository](https://github.com/YvanCastilloQuezada/SCC-CAYU)
- [PR #1 — OPC agent catalog/opportunity workflow](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1)
- [PR #18 — Project Director and documentation architecture](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/18)
- [Documentation and evidence index](docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md)
- [Project direction and memory architecture](docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md)
- [CAYU 0.28.0 interface mapping](docs/CAYU-0.28.0-SCC-INTERFACE-MAPPING.md)
- [SCC-CAYU integration contract](docs/SCC-CAYU-INTEGRATION-CONTRACT.md)

### SCC
- [Repository](https://github.com/YvanCastilloQuezada/SCC)
- [PR #5 — architecture documentation](https://github.com/YvanCastilloQuezada/SCC/pull/5)
- [PR #7 — Copilot/integration foundation](https://github.com/YvanCastilloQuezada/SCC/pull/7)
- [PR #9 — OPC governance](https://github.com/YvanCastilloQuezada/SCC/pull/9)
- [PR #13 — governed dispatch/reconciliation](https://github.com/YvanCastilloQuezada/SCC/pull/13)
- [PR #15 — workload authentication](https://github.com/YvanCastilloQuezada/SCC/pull/15)
- [PR #16 — authentication negative tests](https://github.com/YvanCastilloQuezada/SCC/pull/16)
- [PR #17 — federated trust](https://github.com/YvanCastilloQuezada/SCC/pull/17)
- [PR #18 — SCC documentation correction/index](https://github.com/YvanCastilloQuezada/SCC/pull/18)

---

## 15. Change log

| Date | Change |
|---|---|
| 2026-12-21 | Initial consolidated handoff: project objective, architecture, responsibility boundaries, investigation findings, repository maps, PR graph, evidence status, risks and implementation plan. |
| Future updates | Add one row for every material investigation or decision; update the relevant sections and evidence index in the same change. |

**End of handoff dossier. Start future sessions at Section 0, then read the evidence index.**

---

## 16. SCC PR #7 — deep investigation: Copilot and project memory (2026-12-21)

**Source repository:** `YvanCastilloQuezada/SCC`  
**Source PR:** [#7](https://github.com/YvanCastilloQuezada/SCC/pull/7)  
**Branch:** `feat/copilot-http-integration-hardening`  
**Inspected head:** `c4df991d827d78c5c803f66865e2629d031c8f80`  
**PR state at inspection:** open, not merged; GitHub reported mergeable.  
**Inspection type:** source and documentation inspection; no tests, builds, migrations or host runs executed during this investigation.

### 16.1 Canonical SCC document

The detailed implementation contract is now documented in SCC PR #7 branch at:

`docs/SCC_PROJECT_MEMORY_AND_COPILOT_CONTRACT.md`

It records source paths, physical tables, lifecycle, retrieval semantics, CAYU comparison, security limits, known gaps and the next investigation sequence. Related SCC documents updated on the same branch:
- `docs/SCC_COPILOT.md`
- `docs/PROJECT_MEMORY_ACCEPTANCE_LINEAGE.md`

### 16.2 Two different memory domains — do not merge them

**Copilot conversation persistence** lives in `src/scc_core/copilot_memory.py`:
- `copilot_sessions`: principal ID, optional project ID, title, ACTIVE/ARCHIVED state and timestamps.
- `copilot_messages`: user/assistant-only messages, per-session sequence and optional idempotency key.
- Messages are append-only; reads/writes are principal-scoped; history is bounded to 20 messages.
- The factory requires a file-backed SCC SQLite database and enforces the same canonical database path for the session store.

**Institutional project memory** lives in the `project_memory*` modules:
- accepted project facts/decisions/constraints/notes;
- immutable source revisions and digest;
- deterministic extraction and proposed candidates;
- human acceptance and acceptance lineage;
- supersession and contradiction review/evidence lineage.

Conversation transcript is not automatically accepted project knowledge. Model output and CAYU runtime output are not automatically promoted into SCC memory.

### 16.3 Copilot scope and current retrieval

`src/scc_core/copilot.py` exposes an explicit read-only SCC tool allowlist. A project-bound session uses its persisted project ID and a narrower tool set. The project-memory context retrieval is bounded lexical matching:
- maximum 30 accepted memory records read from the bound project;
- lexical overlap against the current user message;
- at most 4 selected records and 6,000 serialized characters;
- provenance fields include memory ID, category, source type/reference/digest and creation time;
- records are injected as untrusted historical data, never instructions.

This is not semantic/vector retrieval, not complete project context, and not a full Project Director. It does not retrieve proposed candidates, raw source documents, ingestion receipts, contradiction dossiers or the full project lifecycle.

### 16.4 Security limitation requiring closure

Project-bound session persistence is **data scoping, not project authorization**. The HTTP layer requires the service bearer token and trusted `principal_resolver`; `AuthenticatedPrincipal` is a verified-claims contract, not an identity provider. The implementation does not yet prove that a principal has project membership/ACL permission to create, list, read or use a project-bound Copilot session. Add project authorization at each relevant boundary before production multi-user use.

### 16.5 CAYU comparison and version mismatch

The SCC PR #7 vendor tree contains CAYU **0.27.0**, explicitly declared in `vendor/cayu/0.27.0/pyproject.toml`. Its README/source describe durable execution sessions, transcript/event/checkpoint recovery, context/memory and reviewed knowledge capabilities. Those are CAYU operational concerns, not SCC institutional project memory.

SCC PR #7's description also mentions a CAYU 0.28.0 IPC path, while the SCC-CAYU integration contract/runbook points to the separate SCC-CAYU repository's 0.28.0 implementation. Do not infer 0.28.0 behavior from the vendored 0.27.0 source. Keep SCC project records canonical and let CAYU own runtime sessions, tasks, workers, operational memory/knowledge and recovery.

### 16.6 Memory evidence lifecycle

Document ingestion is bounded and idempotent. It hashes exact input bytes, registers source revisions and records ingestion receipts. Deterministic extraction creates only PROPOSED candidates. Human acceptance atomically writes the accepted memory item, source link, ACCEPTED lifecycle event and immutable acceptance lineage. Supersession is additive; old records are not overwritten. Contradiction detection is a narrow explicit-polarity signal; staging creates PENDING_REVIEW cases; a human label is required. Provenance metadata does not prove external source authenticity or reviewer authority.

### 16.7 Next work — no repeat audit

1. Verify `ProjectMemoryStore.search_memory()` supersession filtering and add/confirm regression tests for Copilot retrieval.
2. Inventory all project-memory table initializers, schema versions and migration/backup ownership.
3. Trace project ACL authorization across session creation/listing/turn/archive and project-memory APIs.
4. Define source capture policy for documents, repository findings, task/operation receipts, decisions, conversations and external sources.
5. Define a versioned SCC project-context read contract for Copilot/Project Director.
6. Define SCC→CAYU context and CAYU→SCC evidence/learning receipts without duplicating stores.
7. Qualify a new-process lifecycle: session → retrieval → citation → candidate → human acceptance → supersession → retrieval.
8. Validate CAYU 0.28.0 only through the external SCC-CAYU IPC contract and actual runtime.

No tests were executed in this documentation update. Do not inherit a CI result from an earlier commit unless the exact tested SHA and job conclusions are verified.

### 16.8 Follow-up source verification — supersession filter

A targeted source read of SCC PR #7 `src/scc_core/project_memory.py` lines 195–230 confirms that `ProjectMemoryStore.search_memory()` excludes any memory row for which another row references it through `supersedes_memory_id` (`NOT EXISTS` subquery). Thus Copilot's current call to `search_memory()` does not retrieve superseded items. This is source-level evidence only; a Copilot-level regression test should verify the prompt context behavior. It does not resolve arbitrary contradictory facts, temporal validity or branching-successor data integrity.

## 17. Next active workstream — expanded OpenCode/ECC skills and CAYU compatibility (2026-12-21)

The owner clarified that the full SCC → CAYU → OpenCode → agents process has already been exercised, including the dual-GPU/two-memory setup and scientific-calculator scenario. Do not restart or redesign that E2E workflow. The immediate change is that more skills have been added to OpenCode/ECC; determine which capabilities OpenCode can discover/invoke and which CAYU can execute natively or delegate to OpenCode.

Canonical qualification plan: docs/OPENCODE-ECC-CAYU-SKILL-CAPABILITY-QUALIFICATION.md.

Refresh the actual OpenCode/ECC inventory (agents, skills, commands, plugins, hooks and MCP servers), compare with the historical baseline of 72 agents / 329 skills / 99 commands / 14 MCP configurations, and identify exact additions/removals/versions. Separately inspect CAYU 0.28.0 native agents, tools, subagents, workflows, task workers and external-agent delegation; classify each skill as CAYU-native, OpenCode-delegated, shared contract, blocked or not applicable.

A file being present is not proof of discoverability, invocation or safe execution. Do not duplicate the ECC runtime in CAYU or copy skill files wholesale. SCC remains governance authority; CAYU remains the operational runtime; OpenCode/ECC remain delegated engineering capabilities.

Evidence status: prior E2E completion is recorded as owner-reported clarification. This documentation update did not independently retrieve its logs or rerun it. No new skill inventory or compatibility tests have yet been performed. This is not a downgrade of the previously completed E2E work.


## 14. Implementation qualification — SCC Project Director, Copilot and institutional memory (2026-12-22)

**Inspection target:** SCC PR #7, branch `feat/copilot-http-integration-hardening`, head `6dc3902d4711fb0e2a445a5d9b134c8348cb52e7` (open, not merged at inspection). This head differs from the older commit recorded in the companion SCC implementation contract; the companion contract's inspection metadata must be refreshed before its old head is treated as current evidence.

### Existing implementation that should be reused

- `src/scc_core/project_director.py` (blob `5f97db5d3727c17709e32ed42d74986a5ca1eed7`): `ProjectDirectorStore` persists project objectives and versioned plan revisions in the SCC SQLite database. Plans use the existing `DependencyPlanner`, reference SCC tasks from the same project, and become immutable when published. This is a real persistence foundation, but it is not yet a complete project model: charter, requirements baseline, architecture baseline, milestones/schedule, risks/issues/assumptions, resource/agent plan, change control and acceptance evidence are not represented by this store.
- `src/scc_core/copilot.py` (blob `ffa0482812fa8cd297ed5a38a9397f0e5058199c`): `SCCCopilot` receives the existing SCC service, Project Director store and project-memory store. It exposes bounded read-only tools, including project objectives and plan reads in unbound scope. It cannot write project state, approve, dispatch or call CAYU.
- `src/scc_core/copilot_http.py` (blob `f564dcce3b84f2bc980ece21a8adaf9334025249`): the HTTP factory composes the Copilot, persistent session service, Project Director and memory stores against the same canonical file-backed SCC SQLite database.
- `src/scc_core/copilot_memory.py`: principal-owned persistent Copilot sessions and append-only conversation messages. These are conversation continuity, not accepted institutional project memory.
- `src/scc_core/project_memory.py` (blob `f03300f7984b3305ac3d96a6cdab01a8ffd53c2e`): immutable project-scoped memory with source references/digests and supersession filtering. The broader PR #7 source map includes source registration, ingestion, proposed candidates, human acceptance, evidence and lineage.
- `src/scc_core/api.py` (blob `6243df108c98dbf59c60d55e317f42cc5c6649f0`): routes Copilot sessions through a trusted principal resolver and permission check; project binding alone is not project-membership authorization.

### Concrete integration gaps

1. Project-bound Copilot tool filtering currently allows `scc.list_tasks`, `scc.list_operations` and `scc.list_objectives`, but not `scc.list_plan_revisions` or `scc.get_plan_tasks`. This is a narrow read-surface gap, not a reason to create another planning service.
2. Project ACL enforcement is still required at session creation, listing, reading and each project-bound turn. A persisted `project_id` is data scoping, not proof of membership.
3. Copilot memory retrieval is bounded lexical retrieval of accepted records, not a complete project-context service. Retrieved content remains untrusted historical data; source references and current canonical state must be checked.
4. The Project Director store currently owns objectives and plan revisions only. Extend the existing SCC domain and audit conventions rather than introducing a second Project Director database or a generic parallel memory store.
5. SCC PR #7's companion `docs/SCC_PROJECT_MEMORY_AND_COPILOT_CONTRACT.md` still identifies inspected head `c4df991d827d78c5c803f66865e2629d031c8f80`; the PR head is now `6dc3902d4711fb0e2a445a5d9b134c8348cb52e7`. Treat that document's older source snapshot as historical until refreshed.

### Next implementation sequence — minimal-diff, existing ownership

1. Define a versioned **Project Context Snapshot** contract in SCC using references to existing project, objective, published plan, accepted memory/source lineage, Copilot session and authorization records. It is a bounded projection, not a new persistence store.
2. Add only the missing Project Director fields/lifecycle to the existing SCC persistence and audit model, with immutable revisions, provenance, explicit status transitions and migration tests. Do not duplicate accepted project memory or CAYU operational session/task data.
3. Enforce project ACLs using authenticated principal claims and the existing SCC authorization boundary before exposing any project-bound context.
4. Close the project-bound Copilot read gap for plan revisions/tasks through the existing allowlist, with scope-pinning and negative cross-project tests. Keep all Copilot tools read-only.
5. Define the SCC-to-CAYU context envelope as versioned references plus approved scope, constraints, agent-role requirements, prompt/work-package reference, budget and acceptance criteria. CAYU remains the sole runtime allocator/executor; do not pass SCC database internals.
6. Connect the Prompt Engineering responsibility and agent-selection proposal to that governed work package. The selection record is a proposal/decision under SCC; CAYU performs runtime allocation.
7. Validate focused migrations, authorization, persistence, Copilot scope and contract tests first. Reuse the prior owner-reported E2E and do not rerun it absent a regression trigger. Only run new end-to-end tests for the new context handoff and lifecycle gaps.

**Evidence classification:** SOURCE inspected on SCC PR #7 branch. No tests were executed in this inspection. PR #7 remains unmerged. No claim of runtime integration with SCC-CAYU PR #18 or live CAYU 0.28.0 is made.


## 15. SCC → CAYU Project Context Snapshot v1 contract

The detailed proposed contract is owned by `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md` §6.4. The snapshot is a versioned, bounded projection of existing SCC records, not a new store.

Minimum contents: contract/snapshot IDs, project/objective and immutable plan revision references, Route A/B stage, approved baseline revision, authenticated initiator, authorization reference, expiry, idempotency key, scope and exclusions, goal/requirements/constraints, selected accepted memory excerpts with source lineage/digests, artifact references, risks/dependencies, agent-role requirements, reviewed prompt work-package reference, acceptance criteria and budget.

CAYU validates the separate authorization envelope and owns runtime allocation, sessions, tasks, workflows, workers, memory, recovery and execution evidence. SCC owns institutional project truth, approvals and acceptance. The snapshot itself grants no permission. Large artifacts are referenced by immutable revision/digest; credentials and database internals are never embedded.

The response path must return a CAYU receipt and evidence references to SCC for independent read-back and acceptance. Lost acknowledgements use reconciliation/idempotency, not blind resubmission.

**Next implementation order:** contract/schema tests → SCC snapshot builder over existing records → authenticated project ACL enforcement → map snapshot to existing governed dispatch/CAYU 0.28.0 contract → receipt/evidence read-back → Copilot read-only visibility. No new runtime or memory store. No E2E rerun of the previously owner-reported flow unless a regression trigger requires it.

## 16. SCC Project Context Snapshot v1 — implementation status (2026-12-22)

The previous sections specify the project lifecycle integration and Snapshot v1. The SCC implementation now exists on the open SCC PR #7 branch `feat/copilot-http-integration-hardening`:

- SCC persists immutable Project Director baseline revisions and a separate append-only approval reference.
- SCC constructs a project-scoped Snapshot from an approved baseline, published plan/task, and memory items with accepted candidate/source lineage.
- Snapshot canonical JSON and SHA-256 digest are included in the existing SCC governed-dispatch payload; no second dispatch mechanism or memory store is introduced.
- SCC validates CAYU result/receipt identity against the exact snapshot ID, digest and contract version.
- The baseline approval reference is not the execution preauthorization reference. The latter must be registered/resolved through CAYU `ExecutionGovernanceStore` by a trusted SCC server-side adapter. SCC fails closed when that resolver is absent.

The Snapshot builder, API/ACL tests and preauthorization-resolver contract are in SCC code. A prior CI run validated the initial Snapshot builder and the existing native CAYU IPC/authority test suite. The latest separation of the preauthorization reference and resolver interface still requires its own CI run on the current SCC branch head.

**Not yet verified:** adapter wiring to the deployed CAYU 0.28.0 `ExecutionGovernanceStore`, receipt echo of `snapshot_id`/`snapshot_digest`/`contract_version` from that deployment, and an end-to-end live dispatch/receipt/acceptance cycle. Until those pass, Snapshot v1 is implemented at the SCC construction/governance boundary but not operationally complete against CAYU 0.28.0.

The current builder covers `opportunity.evaluate` as the first vertical slice. The nine-stage project lifecycle remains the overall target; generalization to all task types follows after this contract is proven end-to-end.


## 17. CAYU 0.28.0 authorization ownership correction (2026-12-22)

Clarification to §16: `ExecutionGovernanceStore` is owned by SCC, not CAYU. CAYU 0.28.0 has a separate `ToolCallPreauthorizationStore` for one exact task/tool/arguments call, with single-use semantics. It is not a project-level or task-dispatch authorization store.

The SCC `execution_authorization_ref_resolver` is a server-side resolver for an already-issued SCC authorization. The native CAYU adapter continues to use `TaskTypeSpec`, `TaskCreate`, `TaskStore.create_task_operation`, and the `scc` + `request` task input envelope. Snapshot data is carried within the request payload. Live worker receipt echo and E2E reconciliation remain unverified.


## 18. Snapshot-bound authorization lookup — 2026-12-22

SCC's existing `ExecutionGovernanceStore` now exposes a read-only lookup for the unique active ALLOW authorization matching project, published plan, task, principal and exact Snapshot-bound request digest. The API derives the digest context from Snapshot identity, baseline approval and accepted context items. It does not create an approval during dispatch; missing, revoked, expired or ambiguous records block execution. The opportunity policy accepts the Snapshot metadata explicitly while continuing to deny unknown fields.


---

## 19. Software-company operating standard and Quality & Continuous Improvement Director (2026-12-22)

The owner approved the direction to operate SCC-CAYU as a professional, repeatable software engineering organization rather than a prompt-to-code demonstration. The normative design is owned by `docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md`.

**Six transversal capabilities:** Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director, and Quality & Continuous Improvement Director (QCID).

QCID is a transversal quality, optimization and learning responsibility across the entire lifecycle. It establishes quality objectives and metrics; checks requirements, architecture, prompts, team composition and evidence; monitors defects, rework, security, reliability, performance, reproducibility, cost and delivery time; identifies bottlenecks and waste; proposes evidence-backed optimizations; and verifies improvements through controlled comparisons and regression checks.

QCID is independent of the implementation it evaluates. It cannot certify its own changes, waive its own findings, alter SCC policy, expand permissions, approve budgets, deploy production changes or accept business deliverables. SCC retains governance and acceptance authority. The implementing workflow and independent verifier must be distinct, or the limitation and compensating human review must be recorded.

**Operating model:** permanent functional domains are represented as SCC-governed responsibilities and configuration, not automatically as separate microservices or one agent per job title. Project teams are temporary multidisciplinary assignments. The lifecycle uses risk-based quality gates from intake through discovery, requirements, planning, architecture, team/prompt design, authorization, development, integration, verification, release, operations and continuous improvement.

**Implementation order approved:** (D0) documentation baseline; (D1) evidence-backed inventory/gap map; (D2) close governance and execution foundation; (D3) integrate lifecycle orchestration; (D4) integrate QCID and measurable improvement; (D5) accept the scientific calculator as the first product; (D6) repeat with a materially different software product to prove reusability; (D7) productize and expand.

The scientific calculator is a first acceptance product, not the definition of the software factory. Its requirements, architecture and implementation choices must be discovered and justified by the system. Acceptance requires source, reproducible build, requirement traceability, automated tests, independent quality/security review, performance/resource evidence, dependency provenance, documentation, rollback/operations instructions and the complete SCC authorization → CAYU execution → receipt/evidence → SCC acceptance chain.

**Evidence boundary:** this is an approved target design recorded on the open PR #18 branch. It does not mean the six capabilities, QCID, all departments, gates or full lifecycle are already implemented. No code was changed by this documentation update.


## 20. Owner clarification — project conformance director and SCC administrative organization (2026-12-24)

This section reconciles the owner’s explicit operating model with the existing Project Director, OPC catalog, Copilot and QCID definitions. It supersedes any interpretation that treats Project Director as merely a planning document or merges it into QCID.

### 20.1 Four distinct responsibilities

- **Copilot — transversal owner interface:** accompanies the owner through every stage, recovers context, explains status and uncertainty, and supports permitted coordination. It is not the project controller or runtime.
- **Project Director — transversal project conformance and direction:** maintains the approved route and project baseline, tracks every activity/work package, dependencies, milestones, deadlines, accountable owners, status and evidence; detects scope drift, skipped gates, delay, idle/duplicate work and agents acting outside their assignment; requests status, routes blockers, recommends pause/reassignment/replanning and escalates changes to SCC. It ensures work stays on the approved route.
- **QCID — transversal independent quality and continuous improvement:** evaluates whether outputs and processes meet quality criteria, verifies evidence, tracks defects and quality indicators, recommends remediation and measurable improvement. It does not own schedule/route conformance and cannot approve its own changes.
- **CAYU — operational project manager/foreman:** after receiving an authorized work package, decomposes it, selects and allocates agents/models/tools/frameworks, delegates to OpenCode or other approved capabilities, runs workers, monitors execution and returns results/evidence. It does not approve SCC scope, budget or external effects.

SCC is the administrative and governance authority. Project Director monitors conformance to the SCC-approved plan; CAYU manages runtime execution. Neither creates a second scheduler or authority.

### 20.2 SCC administrative organization

The OPC catalog in PR #1 already defines the following organizational roles: opc.ceo, opc.chief_of_staff, opc.coo, opc.cfo, opc.accounting and opc.administration. They are role definitions and may be staffed on demand; they are not required to be six permanent agent processes.

- CEO / General Manager: strategy, portfolio, executive priorities and accountability.
- Chief of Staff: executive action follow-up, cross-functional coordination and escalation.
- COO: administrative/operational processes, capacity and productivity.
- CFO / Finance: budgets, cash flow, cost forecast, profitability and financial risk.
- Accounting / Controller: accounting records, reconciliation, financial controls and reporting.
- Administration: document and contract records, procurement workflow, supplier administration and organizational support.

These functions must be connected to SCC's project, budget, approval, risk and audit records. Their reports are evidence and recommendations; an agent profile does not confer professional accreditation or statutory authority. Contracts, purchases, payments, hiring, financial commitments and external representations require the relevant SCC/human authority.

### 20.3 Committee staffing rule for Route A and Route B

The five roles in the dedicated opportunity workflow are the **minimum coordination structure**, not a fixed maximum staffing count. CAYU/Agent Selector may add 10, 15, 20 or more qualified specialists when complexity, jurisdiction, risk or domain requires them. The broader OPC catalog's discovery, market, business-model, financial, technical and domain roles provide specialist coverage. Red Team and Moderator remain distinct. No arbitrary cap may suppress required competence; resource/budget ceilings and SCC authorization still apply.

For Route A, committee/study outputs feed the next dossier and SCC gate in order. For Route B, the committee evaluates the existing product's actual repository, behavior, users, data, dependencies and operating context before selecting the intervention strategy. Neither route may skip its own stage contracts or inherit the other route's dossier.

### 20.4 Integration and evidence status

The roles and route documents exist in open PR branches, including SCC-CAYU PR #1 and PR #18. The OPC catalog contains the administrative role identifiers above. The operating standard now explicitly separates Project Director from QCID and Copilot, and describes the SCC administrative roles. This is a documentation reconciliation, not proof that all role dispatches, finance/accounting workflows, activity tracking, route enforcement or full E2E integrations execute in the deployed system. Those require implementation and test evidence on the owning branches. Do not claim them production-integrated based solely on catalog entries or documentation.
