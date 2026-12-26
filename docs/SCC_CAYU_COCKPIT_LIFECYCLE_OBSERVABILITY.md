# SCC-CAYU Cockpit — lifecycle, agents, memory and live-work observability

## 1. Source-of-truth and scope

This document extends the existing cockpit workflow model using the Route A, Route B, OPC catalog, agent lifecycle and CAYU workflow contracts found in the governed-dispatch integration work.

- SCC owns project/workspace identity, organizational governance, lifecycle gates, project grants, policy, financial budgets, risk decisions, approvals, acceptance and audit.
- CAYU 0.28.0 owns runtime agents, models/providers, tasks, sessions, workers, tools, memory execution, recovery, execution budgets and runtime evaluations.
- OpenCode owns coding sessions and code-work execution. ECC capabilities are consumed from the existing OpenCode/ECC installation; do not clone them.
- The OPC Agent Director proposes and coordinates agent needs/definitions; SCC approves lifecycle and permissions; CAYU registers and executes authorized agent versions.
- The cockpit is an observability and controlled interaction surface, not a replacement runtime, memory engine, governance store or agent registry.

The route definitions below are grounded in the existing Route A stage documents and Route B contract. Agent assignments shown as role mappings are recommendations/eligibility, not claims that those agents are already registered or currently running. The live UI must display actual runtime assignments separately.

## 2. Canonical lifecycle routes

### Route A — new product (10 stages)

| Stage | Canonical name | Primary purpose | Candidate agent roles (actual assignment is runtime-derived) |
|---|---|---|---|
| A1 | Estudios preliminares | Discover problem, context, users, alternatives, hypotheses, constraints, risks and unknowns; build evidence-backed initial dossier. | `sdlc.discovery`, `sdlc.customer_discovery`, `sdlc.market_research`, `opc.research`, relevant domain specialist |
| A2 | Preinversión | Committee recommendation plus commercial, technical, legal and financial viability opinions; prepare pre-investment dossier. | `opc.strategy`, `sdlc.market_research`, `sdlc.competitor_intel`, `sdlc.business_model`, `sdlc.financial_feasibility`, `sdlc.technical_feasibility`, legal/compliance role when present, `sdlc.red_team`, `sdlc.committee_moderator` |
| A3 | Anteproyecto de producto | Define problem, value proposition, user segments, scope/exclusions, verifiable requirements, conceptual architecture, primary journeys, constraints and evidence. | `opc.product`, `sdlc.product_manager`, `sdlc.business_analyst`, `sdlc.solution_architect`, `sdlc.ux_research`, domain specialists |
| A4 | Factibilidad | Evaluate commercial, technical, legal, financial and operational feasibility, alternatives, cost/time and sensitivity; identify critical findings. | `sdlc.technical_feasibility`, `sdlc.financial_feasibility`, `sdlc.red_team`, `opc.risk`, `opc.audit`, relevant legal/commercial/operational/domain specialists |
| A5 | Plan de negocio | Define market strategy, segments, value, revenue/pricing, cost structure, financial projection, investment/funding strategy, go-to-market and operating model. | `opc.strategy`, `opc.cfo`, `opc.marketing`, `sdlc.business_model`, `sdlc.financial_feasibility`, `opc.sales`, `opc.operations`/COO |
| A6 | Desarrollo | Implement approved requirements/architecture; deliver source/configuration, integration, QA, security/privacy, documentation and release candidate. | `opc.cto`, `sdlc.product_manager`, `sdlc.solution_architect`, `sdlc.software_engineer`, `sdlc.qa`, `sdlc.security`, `sdlc.documentation`; CAYU + OpenCode/ECC where coding is needed |
| A7 | Ejecución e implementación | Prepare controlled transition to target environment: deployment plan, infrastructure, configuration, migration, integration/cutover, training, rollback and operational readiness. | `sdlc.devops`, `sdlc.reliability`, `sdlc.security`, `sdlc.documentation`, `opc.operations`, data/domain specialists |
| A8 | Lanzamiento y comercialización | Prepare market launch, offer, channels, campaigns, sales enablement, onboarding, launch support and metrics. | `opc.marketing`, `opc.sales`, `opc.customer_success`, `sdlc.growth`, `sdlc.metrics`, `opc.legal_compliance` when relevant |
| A9 | Operación y mantenimiento | Operate and support service: SLO/SLA, monitoring, incidents, customer support, preventive maintenance, backup/recovery, security and continuity. | `opc.coo`, `sdlc.reliability`, `sdlc.maintenance`, `sdlc.metrics`, `opc.customer_success`, `sdlc.security`, `opc.audit` |
| A10 | Optimización y evolución | Continuous improvement, customer feedback, roadmap, optimization backlog, technical debt, innovation portfolio, investment priorities and retirement/replacement criteria. | `opc.strategy`, `opc.product`, `opc.cto`, `sdlc.maintenance`, `sdlc.metrics`, `opc.cfo`, `opc.risk`, relevant domain specialists |

A1-A4 contracts and A5-A10 delivery contracts are sequential. Each stage must consume the exact preceding dossier and SCC review digest. Only exact `ACCEPTED` unlocks the next stage; conditional acceptance does not. The model's recommendation is not SCC approval. Stage acceptance does not authorize funding, purchases, contracts, deployment, publication or other external side effects. Human authority remains required for reserved decisions.

Important source nuance: OPC catalog also contains a separate 10-gate enterprise lifecycle description (opportunity/problem definition, preliminary study/alternatives, prefeasibility, feasibility, product definition, design, build/QA, release, operation/evolution, closure). Do not silently conflate that summary with the detailed Route A stage contracts above. Preserve the detailed Route A names in the project lifecycle UI and treat the OPC list as an organizational/gate crosswalk until SCC formally reconciles them.

### Route B — existing product / recovery (7 stages)

| Stage | Canonical name | Primary purpose | Candidate agent roles (actual assignment is runtime-derived) |
|---|---|---|---|
| B1 | Diagnóstico y descubrimiento | Read-only baseline: product identity, repositories/branches, code/dependencies, architecture, features/flows, data, users/permissions, infrastructure, operations, docs/tests, evidence and unknowns. | `sdlc.discovery`, `sdlc.software_engineer` (read-only inspection), `sdlc.solution_architect`, `sdlc.qa`, `sdlc.security`, `opc.audit`, `opc.risk`, relevant domain specialists |
| B2 | Evaluación de estado y viabilidad | Assess code quality/debt, architecture, security, data, tests, operations/recoverability, costs/vendors, commercial value/adoption, feasibility and risk. | `sdlc.technical_feasibility`, `sdlc.financial_feasibility`, `sdlc.security`, `sdlc.qa`, `sdlc.reliability`, `opc.risk`, `opc.audit`, relevant business/domain specialists |
| B3 | Estrategia de intervención | Compare CONTINUE, RECOVER, MODERNIZE, IMPROVE, TRANSFORM, REPLACE or CLOSE; select component dispositions, scope, tradeoffs and success criteria. | `opc.strategy`, `opc.product`, `opc.cto`, `sdlc.solution_architect`, `sdlc.financial_feasibility`, `sdlc.red_team`, `sdlc.committee_moderator` |
| B4 | Arquitectura y plan objetivo | Define current/target architecture, gap matrix, requirements, data migration/rollback, API contracts, work breakdown, owners, tests, transition and resources. | `sdlc.solution_architect`, `sdlc.business_analyst`, `sdlc.devops`, `sdlc.security`, `sdlc.qa`, `sdlc.financial_feasibility`, domain specialists |
| B5 | Ejecución controlada | Execute traceable change units linked to baseline, strategy and plan; record affected assets, baseline/result versions, tests, risk, backup and rollback. | `sdlc.software_engineer`, `sdlc.devops`, `sdlc.qa`, `sdlc.security`, `sdlc.documentation`; CAYU + OpenCode/ECC when engineering work is required |
| B6 | Validación y aceptación | Validate regression, security, data reconciliation, performance, compatibility, backup/recovery/rollback, user acceptance and residual risks; validate every B5 change. | `sdlc.qa`, `sdlc.security`, `sdlc.reliability`, `opc.audit`, `opc.product`/authorized owner |
| B7 | Operación y evolución | Transfer accepted baseline to operations; establish ownership/runbooks, SLO/SLA, monitoring, incidents/support, maintenance/security, backup/recovery, costs and evolution backlog. | `opc.coo`, `sdlc.reliability`, `sdlc.maintenance`, `sdlc.metrics`, `opc.customer_success`, `opc.audit` |

Route B is not a shortened Route A. B1 is read-only; no code, data, repository or infrastructure changes during diagnosis. Existing work, branches, worktrees, backups and data are preserved. B5 is the only stage that records change execution. B6 validates the complete B5 change set and does not introduce new changes. Each stage requires the immediately preceding dossier and exact SCC `ACCEPTED` decision. External effects require explicit SCC authorization and, where reserved, human approval.

## 3. Agent catalog and organizational view

The cockpit must distinguish:
- **Organizational position** — a role in OPC, not necessarily a persistent process.
- **Agent definition** — immutable, versioned, project-scoped definition proposed by the Agent Director and approved by SCC.
- **CAYU runtime agent** — an activated definition registered/assigned for an actual execution.
- **Agent session/run** — one concrete execution with model, tools, memory context, budget, events and outputs.

Show catalog entries in three views: permanent organizational roles, on-demand OPC roles, and on-demand SDLC/domain specialists. Do not instantiate every catalog position as an always-running agent.

Canonical OPC organizational catalog currently includes:
- Permanent: `opc.ceo`, `opc.chief_of_staff`, `opc.coo`, `opc.cfo`, `opc.cto`, `opc.product`, `opc.marketing`.
- On demand: `opc.strategy`, `opc.accounting`, `opc.business_analysis`, `opc.research`, `opc.sales`, `opc.customer_success`, `opc.administration`, `opc.risk`, `opc.audit`.

Canonical SDLC catalog includes discovery/customer discovery, market research/competitor intelligence/business model, financial and technical feasibility, Red Team/moderator, product management/business analysis, UX research/design, solution architecture, software engineering, QA, DevOps, security, documentation, growth, metrics, reliability and maintenance. Domain specialists are selected only when project scope justifies them. The exact full catalog and dynamic specialist list remain in `packages/opc_agents/catalog.json` on the governed-dispatch integration branch and must be loaded from the authoritative catalog, not copied into UI constants.

The opportunity committee is a distinct five-agent committee:
- `opc.strategy`
- `sdlc.technical_feasibility`
- `sdlc.financial_feasibility`
- `sdlc.red_team`
- `sdlc.committee_moderator`

The CAYU deterministic verifier is a control, not a sixth agent. The committee workflow's internal phases are not the Route A/B project phases.

## 4. Agent detail panel

For each agent show:

1. Identity: agent ID, display name, organizational position, discipline, specialization.
2. Definition: semantic version, immutable definition digest, project scope, lifecycle state (DRAFT, PROPOSED, APPROVED, ACTIVE, SUSPENDED, RETIRED, REJECTED).
3. Purpose and boundaries: responsibilities, exclusions, permitted decisions and escalation rules.
4. Competence: knowledge domains, methods, required depth, competence cases, measured outcomes and evidence.
5. Integrations: declared systems/API contracts and actual enabled connections; a declared integration is not permission.
6. Runtime: CAYU registration, assigned task, worker, session, model/provider/runtime, token/compute limits, start/heartbeat/end times.
7. Tools: requested capabilities vs SCC-authorized tools, actual tool invocations, outcomes and denials.
8. Memory: memory items retrieved/written, source, project scope, type, version, retrieval reason, timestamp and evidence references.
9. Work: current action, progress events, input/output references, artifacts, errors, retries and cancellation.
10. Review: author, independent reviewer, SCC approval/denial, exact digest and audit references.

SCC must approve the exact agent definition digest and lifecycle changes. Activation only makes a version eligible for assignment; it does not start a worker. CAYU rejects wrong-project, wrong-version, suspended or retired assignments. A new version is separately reviewed and approved; never mutate an approved definition in place.

## 5. Memory observability and isolation

Memory is not one undifferentiated text box. The cockpit must expose the actual memory sources used by each operation without revealing inaccessible or cross-project content.

For every memory retrieval, expose metadata:
- memory/item ID and source system/store;
- source class (project memory, agent/session memory, knowledge/document source, conversation/session context, or other explicitly declared source);
- project/tenant scope and access decision;
- owning agent/session/task;
- version/digest and source provenance;
- retrieval timestamp, query/purpose and retrieval mechanism;
- selected/rejected status and reason, relevance/rank if returned by the runtime;
- citation/source reference passed to the model;
- whether the item was read, written, updated, summarized or excluded.

Do not assert that CAYU supports a memory subtype until its deployed API/store confirms it. The categories above are UI provenance classes; adapter maps them to actual CAYU memory objects. SCC owns project access policy, project identity, grants and audit; CAYU owns execution of memory retrieval and runtime/session memory. No cross-project retrieval. A memory item may be displayed as used only when the runtime supplies a trace/reference; do not infer usage from mere availability.

Provide a project memory explorer with search/filter, provenance, version history, access scope, linked artifacts, agent usage history and audit. Distinguish authoritative project facts, verified evidence, assumptions, decisions, working notes and generated summaries. Never let an LLM-generated summary silently become an authoritative decision or verified fact.

## 6. Live execution and code observability

The central workspace can host:
- SCC governance timeline and decisions;
- CAYU workflow graph, task/worker state, agent event stream and logs;
- OpenCode live session conversation, terminal/output stream, tool calls and progress;
- code diff/editor view and changed-file list;
- tests/build/lint/security results;
- IA-LAB model comparison and GPU/runtime telemetry;
- stage dossier, artifact and evidence review.

For coding work, show a unified event timeline with timestamps and source identity:
1. SCC request, policy evaluation, authorization and scope.
2. CAYU task creation, queue/claim/lease/heartbeat, workflow step and worker.
3. Agent prompt/response boundaries and tool call metadata, subject to secret redaction.
4. OpenCode session state and streaming text/output.
5. File change events: path, operation, before/after blob or diff reference, authoring session and timestamp.
6. Command/test events: exact safe command metadata, exit status, duration and log/artifact reference.
7. Validation results, reviewer and SCC acceptance decision.

Stream code as generated only if OpenCode or the execution adapter emits reliable file/diff events. Otherwise show the live session output and label filesystem diff as refreshed/polled, not real-time. Never fabricate character-by-character code progress. Secrets, environment values, credentials, private keys and tokens must be redacted before events reach the browser.

CAYU task state, OpenCode session state, SCC authorization state and stage acceptance are separate state machines. A successful worker does not imply stage acceptance. A conversation response does not prove an action executed. Cancellation must call CAYU's native task cancellation path; socket closure is not proof that remote inference stopped.

## 7. Stage result ledger

Every stage has separate, immutable-attribution result tabs:
- **SCC administrative result:** gate checks, policy, risk, authorization/decision, reviewer, conditions, audit and acceptance.
- **Agent result:** agent IDs/versions, opinions, evidence, assumptions, dissent, memory provenance and outputs.
- **CAYU result:** workflow/task graph, dispatch, workers, execution, retries, cancellation/recovery, resource usage and outcomes.
- **OpenCode/ECC result:** sessions, repository/worktree, changed files/diffs, tool use, tests and engineering evidence.
- **Integrated result:** deliverables, acceptance criteria, unresolved blockers, evidence index, next-stage eligibility and human decision requirement.

Retain individual subsystem records; the integrated summary links them and must not erase disagreement or partial/failing results.

## 8. Real-time event contract (adapter target)

Normalize incoming events into an envelope with:
- `event_id`, `event_type`, `occurred_at`, `received_at`, `source_system`, `source_instance`;
- `project_id`, `route_id`, `stage_id`, `operation_id`;
- `principal_id`, `agent_id`, `agent_version`, `task_id`, `worker_id`, `session_id`;
- `correlation_id`, `causation_id`, `sequence`;
- `visibility_class`, `payload_ref`, `redaction_status`, `source_timestamp`.

Event classes: governance decision/authorization/revocation; project/stage transition; agent lifecycle/assignment; memory retrieval/write; CAYU task/worker/workflow/session; OpenCode session/tool/file/diff/test; artifact/evidence creation/verification; GPU/runtime telemetry; error/retry/cancellation; stage review/acceptance.

This is a cockpit adapter contract, not a claim that all providers already emit these events. Preserve original event IDs and timestamps. Mark delayed, polled, missing and stale streams visibly. Deduplicate by source event identity and order by source sequence where available.

## 9. Required cockpit views

- Project selector with explicit Route A or Route B and project baseline/version.
- Lifecycle map showing 10 A stages or 7 B stages, current stage, previous decision, next gate, owner and blockers.
- Participants view showing proposed vs assigned vs executing agents, CAYU/OpenCode composition and verified worker identity.
- SCC administration view: company departments, policies, project grants, approvals, financial/project budgets, risks, acceptance and audit.
- Agent catalog and detail view, including versioned definitions and activation state.
- Memory explorer and per-run memory trace.
- Live execution view: CAYU workflow, OpenCode conversation/terminal, file diffs, tests and tool events.
- Stage results ledger and artifact/evidence vault.
- Event timeline and operational dashboard.

## 10. Security and trust constraints

- Never expose service tokens in HTML/JavaScript delivered to the browser.
- Use backend adapters with server-side secrets and authenticated service identities.
- Separate human identity, SCC service identity, CAYU worker identity, OpenCode worker identity, ECC sandbox identity and model endpoint provenance.
- A supplied worker_id is not caller authentication. Verify caller identity and motor/scope at every mutating lifecycle route.
- Fail closed for unknown/expired/revoked/mismatched authorization.
- Distinguish project financial budgets (SCC) from runtime token/compute budgets (CAYU).
- Keep audit/decision evidence append-only and independently retained.
- No agent approves its own output or its own permissions.
- No deployment, publication, spending, contract, destructive migration or external communication without the required SCC and human authorization.

## 11. Implementation order

1. Preserve the current five-zone frontend and implement project/route context.
2. Load exact A1-A10 and B1-B7 stage definitions from versioned process contracts, not UI literals.
3. Add stage dossier and SCC decision timeline.
4. Connect authoritative OPC agent catalog, definitions and lifecycle.
5. Add per-run memory trace after confirming actual CAYU 0.28.0 memory interfaces.
6. Connect CAYU task/worker/session events.
7. Connect OpenCode streaming and file/diff/test events.
8. Add unified event correlation and redaction backend.
9. Add stage result ledger and artifact/evidence links.
10. Run security and end-to-end acceptance for both routes.

## 12. Verification caveats

The referenced route documents, schemas and agent catalog were found on the governed-dispatch PR branch, not all on `main`. PR #7 is open and non-mergeable with divergent history; do not treat its code as deployed or canonical-main functionality. PR #8 and PR #9 are also open draft integration/documentation work. Before using any branch content in production, reconcile file-by-file, preserve local changes, execute tests in the target Python 3.14.4 environment, and verify live SCC/CAYU/OpenCode contracts. The detailed Route B document explicitly states that its process contract does not itself perform repository inspection, tests, migrations, deployment or SCC authentication.
