# SCC-CAYU — AI Software Factory Operating Standard

**Status:** normative target operating model; design baseline for implementation.
**Architecture:** SCC governs; CAYU 0.28.0 operates; OpenCode executes bounded engineering work.
**Scope:** software product lifecycle, organization, quality, continuous improvement and acceptance.
**Implementation status:** this document defines the target. It does not claim all departments, agents, integrations or quality gates are implemented or production-qualified.

## 1. Objective and definition of success

SCC-CAYU must operate as a professional software engineering organization, not as a prompt-to-code demonstration or an uncoordinated collection of agents. It must repeatedly transform an owner's business request into a secure, maintainable, tested, documented and supportable software product.

Success means:
- the request is understood and traceable to approved requirements;
- project direction, architecture, scope, risks, resources and acceptance criteria are explicit;
- specialists and models are selected for demonstrated capability, not by arbitrary fixed roster;
- work is executed through CAYU 0.28.0 and bounded OpenCode capabilities;
- independent quality controls verify the actual artifacts and behavior;
- release and external side effects remain governed by SCC;
- cost, quality, performance, reliability and delivery time are measured;
- verified lessons improve future work without silently changing policy or accepted records;
- a project can resume after conversation loss, process restart, model change or execution interruption.

This standard is domain-specific to software production. The wider SCC company model remains capable of governing non-software projects and business functions.

## 2. Non-negotiable architecture

### 2.1 SCC — corporate governance and direction

SCC owns organizational identity, mandates, project and product governance, approved scope/baselines, policies, business budgets, approvals, authorization, risk acceptance, institutional memory, evidence review, acceptance/rejection and audit.

SCC does not become a second task runtime, agent framework, model router, worker pool, scheduler or execution memory store.

### 2.2 CAYU 0.28.0 — sole operational engine

CAYU owns operational task/session lifecycle, workflow coordination, worker execution, runtime agent/model/provider allocation, tools, runtime limits, operational memory, retries, recovery, artifacts and execution telemetry. Prefer CAYU's native capabilities; add adapters only for demonstrated gaps.

### 2.3 OpenCode — bounded engineering execution

OpenCode performs delegated engineering work using approved agents, skills, tools, MCP integrations and workspace permissions. It cannot grant authority, change approved scope, approve its own output or bypass SCC/CAYU controls.

### 2.4 Cockpit

SCC-CAYU Cockpit is the unified operator interface. A unified interface does not merge data ownership or authority boundaries.

## 3. Organizational operating model

SCC represents permanent functional areas, mandates, responsibilities, authority limits, service contracts, indicators and escalation paths as governed data/configuration. Do not create a microservice or a permanent agent for every job title.

The software-production organization includes these functional domains:

| Functional domain | Primary responsibility |
|---|---|
| General Management / CEO | Corporate direction, strategy, portfolio, objectives, priorities, executive decisions and accountability |
| Chief of Staff / Executive Coordination | Cross-functional coordination, priority follow-up, executive action register and escalation; does not replace the Project Director |
| Operations Management / COO | Administrative and operational processes, capacity, productivity, service levels and resource coordination |
| Finance / CFO | Financial planning, project budgets, cash flow, cost control, profitability, financial risk and reporting |
| Accounting / Controller | Accounting records, reconciliation, financial controls, tax/compliance coordination and traceable financial reporting |
| Administration | Contracts and document control, procurement workflow, supplier records, administrative support and organizational services; external commitments require SCC authorization |
| Product Management / Business Analysis | Customer problem, product discovery, value, scope and requirements |
| Project & Program Management | Project direction, plans, dependencies, schedule, resources, risks, changes and delivery |
| Requirements Engineering | Functional/non-functional requirements, traceability and acceptance criteria |
| Software Architecture & Design | System boundaries, interfaces, data, technology decisions and architecture records |
| Engineering / Development | Implementation, code review, maintainability and technical documentation |
| Integration Engineering | Interfaces, contracts, dependency compatibility and reproducible integration |
| Quality Engineering & Testing | Test strategy, automation, verification, defect management and release evidence |
| Security, Privacy & Compliance | Threat analysis, secure design, privacy, supply chain and policy controls |
| DevOps / Platform / SRE | Build, CI/CD, environments, observability, reliability, backup, recovery and rollback |
| Documentation & Developer Experience | User, operator, API, architecture and maintenance documentation |
| Operations & Support | Incidents, service requests, maintenance, feedback and product evolution |
| Quality & Continuous Improvement | Independent cross-lifecycle quality oversight, optimization and measurable improvement |

Departments are durable responsibilities. Project teams are temporary, multidisciplinary assignments assembled for a specific product or change. Each work package has one accountable owner, contributors, reviewers, dependencies and acceptance evidence.

## 4. Six transversal capabilities

The six cross-lifecycle capabilities are separate responsibilities: Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director and QCID. Project Director is not absorbed into QCID. Project Director controls project direction and conformance to the approved route; QCID independently controls quality and improvement. CAYU remains the operational manager/foreman for execution. SCC remains the administrative and governance authority.

These capabilities participate across the lifecycle. They are logical responsibilities and may be fulfilled by existing SCC/CAYU components, qualified agents or bounded workflows. They do not imply six new runtimes or six always-on model calls.

### 4.1 Memory Manager

Selects the minimum relevant context for each stage and maintains separation between:
- SCC institutional/governance memory and accepted project knowledge;
- CAYU operational task/session state and runtime memory;
- OpenCode workspace-local engineering context;
- reusable capability knowledge such as skills and instructions.

Every material memory item must retain provenance, source revision, timestamp, trust/status, scope and supersession lineage. Proposed, disputed, stale, unverified and accepted information must not be conflated. Retrieval is selective; do not inject whole transcripts or indiscriminate memory dumps.

### 4.2 Transversal Copilot

Accompanies the owner throughout the lifecycle; recovers context, explains state, surfaces uncertainty, supports clarification and decisions, and invokes only permitted paths. It is an interface and assistant, not an independent authority, second Project Director, scheduler, worker controller or approver.

### 4.3 Project Director

The Project Director is a distinct transversal project-control responsibility, not the Copilot and not QCID. It maintains the authoritative project direction and continuously checks that all work remains aligned with the approved objective, route, stage, scope, plan, dependencies, milestones, budget envelope, risks and acceptance criteria.

Responsibilities:
- maintain the project charter, outcomes, scope, requirements and architecture baselines;
- maintain the work breakdown, work packages, dependency graph, critical path, schedule, milestones, resource/agent plan, risks, issues, assumptions and decision register;
- track every activity from assignment through completion, including accountable owner, contributors, due date, predecessor/successor, status, evidence and blockers;
- compare actual progress with the approved plan and forecast; detect delays, idle work, duplicated work, unauthorized scope drift, skipped gates, dependency violations and agents working outside their assigned package;
- require status/evidence updates and route blockers to the responsible party; recommend pause, reassignment, replanning or escalation when work deviates;
- keep CAYU operational task state reconciled with the SCC project baseline and approved schedule;
- maintain change-impact analysis and submit scope, schedule, resource or budget changes to SCC for the required decision;
- prepare stage-readiness and delivery recommendations, with evidence-linked status and next justified actions.

Authority boundary: SCC owns the authoritative baseline, policy, budget, approvals and acceptance. The Project Director is accountable for project direction and conformance monitoring, but cannot create permissions, approve its own changes, authorize spending or production side effects. CAYU is the operational project foreman: it decomposes authorized work, allocates runtime agents/models/tools, dispatches tasks, monitors workers and returns execution evidence. The Project Director does not directly control workers or create a competing scheduler; it directs through SCC governance and CAYU native coordination interfaces.

The Project Director's conformance control is distinct from QCID: it asks **“Are we doing the approved work, in the right sequence, within scope, schedule and dependencies?”** QCID asks **“Does the work and its process meet quality standards, and how can measurable outcomes improve?”** The Copilot asks **“What does the owner need to understand or decide, and how can the request/context be coordinated?”**

### 4.4 Agent Selector

Matches work packages to required competencies, qualified agent profiles, model/tool capabilities, execution constraints and independent review needs. It records selection rationale, alternatives, confidence/unknowns, responsibility boundaries and expected evidence. It avoids redundant agents and does not register, activate or grant authority to workers merely by proposing them. CAYU performs runtime allocation inside SCC's authorized envelope.

### 4.5 Prompt Director

Transforms approved requirements and work-package context into versioned, stage-specific instructions. Prompts specify objective, trusted inputs and provenance, outputs, constraints, allowed tools, permissions, stop conditions, failure handling and acceptance criteria. They must be truthful, concise without losing requirements, testable and deterministic where possible. A prompt never grants authority or overrides policy. Prompt quality is measured against task outcomes, not stylistic preference alone.

### 4.6 Quality & Continuous Improvement Director (QCID)

A transversal, independent quality and improvement responsibility present from intake through operations and future planning. It is not merely a code reviewer and must not certify its own implementation.

Responsibilities:
- establish and maintain quality objectives, engineering standards and measurable service/product indicators;
- review requirement quality, architecture risks, work-package completeness and testability before execution;
- define risk-based verification depth and independent review coverage;
- monitor code quality, test results, defects, security findings, reliability, performance, reproducibility, accessibility where relevant, documentation and operational readiness;
- measure delivery lead time, rework, escaped defects, failure/recovery rates, resource/token/model cost and utilization;
- detect bottlenecks, duplicated work, weak prompts, ineffective agents, model regressions, unnecessary context, flaky tests and waste;
- propose process, architecture, prompt, agent, model, runtime and infrastructure optimizations with evidence, expected benefit, risk and rollback plan;
- run controlled comparisons/experiments with comparable workloads and resource budgets;
- verify that an accepted improvement produces the claimed result and does not regress other quality dimensions;
- maintain a prioritized improvement backlog and feed verified lessons into future project planning and institutional learning.

Independence and authority:
- QCID may inspect evidence and recommend, block a quality gate under an approved policy, or request remediation within its mandate.
- QCID cannot approve its own code, waive its own findings, alter SCC policy, expand permissions, approve budgets, deploy to production or accept a business deliverable.
- The agent/workflow that implements an improvement must be distinct from the reviewer/verifier that certifies it. Where staffing constraints prevent full separation, record the limitation and require a stronger independent or human review.
- Recommendations become changes only through the existing Project Director, SCC change-control/authorization and CAYU execution path.
- Optimization must preserve security, correctness, maintainability and reproducibility. Faster or cheaper is not automatically better.

## 4.7 SCC administrative and corporate-management functions

SCC's governance boundary includes the administrative organization, not only technical authorization APIs. The OPC organizational catalog already defines opc.ceo, opc.chief_of_staff, opc.coo, opc.cfo, opc.accounting and opc.administration. These are governed roles/responsibilities; they need not each be a permanently running agent.

- **General Manager / CEO:** corporate objectives, strategy, portfolio priorities and executive accountability.
- **Chief of Staff:** follows executive priorities and cross-area actions, coordinates escalations and maintains the management action register.
- **COO:** administrative/operational process coordination, capacity and productivity.
- **CFO / Finance:** budgets, cash flow, cost forecasts, profitability, financial risk and financial reporting.
- **Accounting / Controller:** accounting records, reconciliations, controls and compliance evidence.
- **Administration:** document and contract records, procurement workflow, supplier administration and organizational support.

These functions participate according to project risk and stage. A project may require all of them or only a subset. Financial, legal, procurement and contractual opinions must be evidenced by qualified roles; the existence of an agent profile does not confer professional accreditation or statutory authority. SCC persists decisions, budgets, approvals and audit records. CAYU may prepare calculations or draft documents but cannot approve budgets, sign contracts, place orders, pay invoices or commit the company without the required SCC/human authorization.

## 5. Standard software-product lifecycle and quality gates

The lifecycle is a controlled state model, not a mandatory sequence of model calls. Independent work may run in parallel when dependencies and review independence allow it.

| Stage | Core work | Required output | Gate |
|---|---|---|---|
| 1. Intake | Capture problem, owner, users, desired outcome, constraints and urgency | Intake brief and project binding | G0: authority and request clarity |
| 2. Discovery | Research domain, users, existing systems, constraints and unknowns | Discovery findings, assumptions and evidence | G1: problem and value understood |
| 3. Requirements | Define functional/non-functional requirements, exclusions and priorities | Versioned requirements baseline and traceability | G2: scope and acceptance criteria approved |
| 4. Planning | Decompose work, dependencies, milestones, risks and resources | Work packages, dependency graph and delivery forecast | G3: feasible plan and resource envelope |
| 5. Architecture & Design | Define boundaries, interfaces, data, threat model and decisions | Architecture/design records and prototypes where needed | G4: design and risk review |
| 6. Team & Prompt Design | Select qualified roles, independent reviewers, models/tools and prepare prompts | Team assignment proposal, responsibility matrix and prompt manifest | G5: work packages are executable and bounded |
| 7. Governance & Authorization | Verify identity, scope, budget, policy, approvals and exact Snapshot/digest | SCC-approved baseline and execution authorization | G6: exact work is authorized |
| 8. Development | Implement bounded tasks, code review and technical documentation | Source changes, commits, build artifacts and development evidence | Continuous controls; no unapproved scope change |
| 9. Integration | Integrate modules, dependencies and contracts | Reproducible integrated build and compatibility evidence | G7: integration is stable |
| 10. Verification | Functional, unit, integration, regression, security, performance and usability tests as applicable | Test reports, defects, coverage/traceability and independent review | G8: quality criteria satisfied or exception escalated |
| 11. Release Readiness | Validate provenance, SBOM/dependencies, configuration, migration, backup, monitoring and rollback | Release dossier and deployment plan | G9: release approval |
| 12. Deployment & Operations | Governed rollout, health checks, monitoring, incident response and recovery | Deployment receipt, telemetry and operational runbook | G10: service stable and accepted |
| 13. Maintenance & Evolution | Triage feedback, defects, technical debt and changes | Prioritized product/improvement backlog | Re-enter lifecycle at impacted stage |
| 14. Learning & Optimization | Analyze outcomes and metrics, run controlled experiments, validate improvements | Lessons, improvement proposals and measured outcomes | G11: improvement independently verified |

Gates are risk-based. Low-risk internal changes may use streamlined checks; security-sensitive, financial, customer-visible or production changes require stronger controls and explicit approval. A gate may return work for remediation, reject it, pause it or escalate it. No gate may be marked PASS without evidence.

## 6. Cross-cutting quality controls

Apply proportionate controls throughout, not only at the end:
- requirements-to-tests traceability;
- architecture decision records and change impact;
- secure coding, threat modeling and dependency/supply-chain review;
- least privilege, secret handling and environment isolation;
- code review and separation of implementation from independent verification;
- unit, integration, contract, end-to-end and regression tests as appropriate;
- static analysis, type checks, linting and reproducible builds;
- performance, resource and cost measurement;
- observability, structured logs, traceability and privacy-aware retention;
- documentation, accessibility and usability review where relevant;
- backup, restore, rollback, incident and recovery drills.

The test plan must state what is not tested and why. A green unit-test suite is not proof of production readiness. CI evidence applies only to the exact commit and workflow that ran. Host/GPU inference, live integration and deployment claims require their own evidence.

## 7. Metrics and optimization

QCID maintains a balanced scorecard. Baselines and targets are set per product/risk profile; do not invent universal thresholds.

| Metric | Purpose |
|---|---|
| Requirements coverage | Approved requirements linked to implementation and verification |
| First-pass acceptance | Work accepted without avoidable rework |
| Defect escape rate | Defects discovered after a quality/release gate |
| Change failure rate | Changes causing rollback, incident or degraded service |
| Lead time | Time from accepted request to accepted delivery |
| Recovery time | Time to restore service or reconcile interrupted execution |
| Test reliability | Pass rate, flakiness and repeatability |
| Security exposure | Open findings by severity, age and disposition |
| Reproducibility | Ability to rebuild and reproduce test outcomes |
| Cost per accepted outcome | Compute/model/tool cost relative to accepted value |
| Evidence completeness | Required evidence present, linked and independently verifiable |
| Governance compliance | Executions within identity, scope, authorization and budget constraints |
| Rework and waste | Duplicate effort, failed handoffs, idle resources and avoidable retries |
| Improvement realization | Verified benefit versus forecast, including regressions |

Optimization workflow:
1. observe and establish a baseline;
2. identify a specific bottleneck or quality issue;
3. formulate a falsifiable hypothesis;
4. propose a bounded change with benefit, risk, cost and rollback;
5. obtain the required SCC authorization;
6. execute a controlled comparison using equivalent workloads and budgets;
7. independently verify outcomes and regressions;
8. accept, reject or roll back;
9. record evidence and update the improvement backlog and approved knowledge.

Never optimize solely for tokens, speed or model scores at the expense of correctness, security, maintainability or user value.

## 8. First acceptance product: scientific calculator

The scientific calculator is the first end-to-end acceptance product for the software factory, not the definition of the factory itself.

SCC-CAYU must independently discover and plan a product brief covering:
- target platform and supported environments;
- arithmetic, trigonometric, logarithmic, exponential, power, root and memory functions;
- expression parsing, precedence, precision and numerical tolerances;
- history and memory behavior;
- invalid input, division by zero, domain errors, overflow and boundary values;
- accessibility and usability;
- packaging, installation, documentation and support;
- security and dependency requirements;
- measurable acceptance tests.

SCC/CAYU should make and document technical choices; do not hard-code an assumed framework or implementation language into the test request unless the owner requires it.

Acceptance evidence includes the running artifact, source revision, reproducible build instructions, requirement traceability, automated tests and results, independent code/security/quality review, performance/resource measurements, dependency provenance, user documentation, known limitations, release/rollback instructions and the complete governance/execution evidence chain.

The product is accepted only when SCC records the applicable acceptance decision. CAYU task success or an agent's claim is insufficient.

## 9. Governance and evidence chain

Every governed work package must be attributable to:
- project and approved baseline revision;
- request, requirement and work-package IDs;
- selected agent roles, model/tool/runtime identifiers and selection rationale;
- versioned prompt/work-package manifest;
- exact SCC Snapshot ID, version and digest;
- authorization ID, scope, approver and authenticated execution principal;
- idempotency key, dispatch intent and CAYU task/execution identifiers;
- source commit, build/artifact digests, test runs and reviewer evidence;
- usage/cost and operational telemetry where available;
- SCC acceptance/rejection and any remediation decision.

SCC owns governance truth and acceptance. CAYU owns operational task lifecycle and runtime evidence. OpenCode owns only its bounded workspace/session context. The receipt and reconciliation contract must preserve these distinct identities and owners. Unknown outcomes are reconciled; non-idempotent work is never blindly resubmitted.

## 10. Implementation policy

1. Inspect existing SCC, CAYU 0.28.0, OpenCode and approved component capabilities before proposing code.
2. Reuse native CAYU capabilities first. Do not create duplicate runtimes, queues, schedulers, memory stores, model routers or agent frameworks.
3. Represent departments and responsibilities as configuration/domain records before creating dedicated services or permanent agents.
4. Integrate the six transversal capabilities through existing ownership boundaries.
5. Implement quality gates and evidence contracts before expanding agent count or enabling production side effects.
6. Keep changes incremental, versioned, tested and reversible. Preserve local-only work, unique data and unmerged PR ancestry.
7. Treat design documents, source code, CI, host tests, live E2E and production acceptance as separate evidence levels.
8. No production enablement until identity, authorization, dispatch, recovery, evidence, security and release gates pass.

## 11. Implementation sequence

**D0 — Documentation baseline:** reconcile the enterprise operating model, strategy, Project Director/memory lifecycle, capability inventory and this standard. Identify one canonical document per topic and mark branch/PR status.

**D1 — Inventory and gap map:** map each department, lifecycle stage, six transversal capabilities, gate, metric and deliverable to existing SCC/CAYU/OpenCode/UCE components. Classify each as implemented, partially implemented, proposed, missing or blocked, with source/commit/test evidence.

**D2 — Governance and execution foundation:** close the actual SCC authorization, workload identity, CAYU dispatch, receipt, idempotency, reconciliation and evidence chain before production execution.

**D3 — Lifecycle orchestration:** connect intake, project direction, context selection, team proposal, prompt work packages, CAYU tasks, verification, acceptance and durable learning using existing contracts.

**D4 — Quality and continuous improvement:** establish QCID mandate, independent review, scorecard, defect/improvement backlog, controlled experiments and rollback. Integrate it across stages.

**D5 — First product acceptance:** run the scientific calculator through the complete lifecycle and produce the full evidence dossier.

**D6 — Factory qualification:** repeat with a materially different software product/change to prove the process is reusable, not calculator-specific. Measure quality, time, cost, recovery and reproducibility.

**D7 — Productization:** only after repeatable evidence, harden deployment, security, operations, support and controlled expansion to other project domains.

## 12. Change control

This standard is normative design, not evidence that every capability is implemented. Any change to architecture boundaries, authority, lifecycle gates or acceptance rules requires a recorded decision and impact analysis. Implementation status must be updated only with source, test, CI, host or E2E evidence appropriate to the claim.
