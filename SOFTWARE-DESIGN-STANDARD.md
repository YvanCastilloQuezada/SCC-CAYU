# SCC-CAYU — World-Class Software Design Standard

**Document ID:** SCC-CAYU-SDS-001  
**Version:** 1.0.0  
**Date:** 2026-12-25  
**Status:** Normative standard for design work; runtime enforcement and complete artifact-generation coverage require separate evidence qualification.  
**Applies to:** Route A (new product), Route B (existing product), Route C (hybrid scope).  
**Governance authority:** SCC  
**Operational engine:** CAYU 0.28.0

## 1. Purpose

This standard defines how SCC-CAYU converts a business or user need into a feasible, approved, technically complete and operable software product before implementation work is dispatched to CAYU.

It establishes one common design discipline and one Design Package of eleven controlled artifacts. Routes A, B and C use the same standard. Their discovery inputs and scope differ; the required rigor, approval authority, traceability and quality controls do not.

This document does not create another lifecycle, project director, quality manager, architecture authority, dispatcher, task engine or worker. Existing SCC-CAYU capabilities remain responsible for their established functions.

## 2. Non-negotiable separation of responsibilities

1. **SCC governs:** business case, project scope, requirements baseline, design decisions, risk acceptance, budget, authorization, approval and acceptance.
2. **CAYU 0.28.0 executes:** the approved, bounded technical work package through its native tasks, workflows and workers.
3. **CAYU must not be asked to discover what the business wants or decide whether an investment is viable.** It receives a sufficiently mature, approved execution package.
4. **A generated specification is not an approval.** A document, model response, test result or agent recommendation cannot self-authorize implementation.
5. **One exact baseline:** the technical execution package is versioned, immutable once approved, and bound to its Snapshot/digest and authorization. Any material change requires impact analysis and a new approval/revision under SCC policy.
6. **No duplicate systems:** reuse Project Director, Agent Selector, Prompt Director, QCID, Memory Manager, Copilot, existing governance and CAYU-native execution.

## 3. Complete product-development route

The following is the normative business-to-production sequence. It maps to the existing nine-stage lifecycle, Route A/B procedures and 14-stage AI Software Factory standard; it does not replace them.

### Phase 0 — Intake and classification

**Purpose:** understand the request and establish ownership and boundaries.

Activities:
- Capture the problem/opportunity, intended users, sponsor, desired outcomes and constraints.
- Clarify what is known, unknown and assumed.
- Identify affected products, systems, data, stakeholders and external dependencies.
- Classify the scope as Route A, B or C.
- Record initial urgency, sensitivity, legal/regulatory exposure and decision authority.

**Exit:** an accepted discovery mandate with a named accountable owner, problem statement, scope boundary and investigation plan. No production authorization is implied.

### Phase 1 — Product discovery and preliminary studies

**Purpose:** establish whether the problem is real and worth solving before committing to a solution.

Activities:
- User/customer research, stakeholder interviews and workflow observation.
- Problem framing, jobs-to-be-done, personas or user classes where useful.
- Market/competitive analysis, demand evidence and alternatives (including buying, partnering or not building).
- Product concept, value proposition, outcomes and measurable success hypotheses.
- UX discovery, journey maps, service blueprint and low-cost prototypes where they reduce uncertainty.
- Technical landscape, data availability, integration constraints and feasibility unknowns.
- Preliminary legal, privacy, security, accessibility and regulatory screening.

**Exit:** Product Brief and discovery evidence; explicit problem/market hypotheses; unresolved assumptions; go/no-go recommendation for pre-investment assessment.

### Phase 2 — Pre-investment: prefeasibility and feasibility

**Purpose:** determine whether investment is justified and under what conditions.

The study must evaluate, proportionately to the product:
- **Market/commercial feasibility:** target segments, demand, competition, positioning, channels, pricing/revenue model and adoption barriers.
- **Technical feasibility:** architecture options, technology maturity, data, integrations, performance constraints, skills, delivery complexity and vendor dependency.
- **Financial feasibility:** development and operating costs, total cost of ownership, cash needs, revenue/savings, scenarios, sensitivity, break-even/payback where relevant, and downside exposure.
- **Operational feasibility:** support model, service ownership, staffing, skills, deployment, maintenance, continuity and incident response.
- **Legal/compliance feasibility:** intellectual property, licensing, contracts, privacy, data residency, accessibility and applicable regulation.
- **Security and risk feasibility:** threat exposure, critical dependencies, safety, abuse cases, supply-chain risks and mitigations.
- **Schedule/resource feasibility:** critical path, capacity, procurement lead times and delivery constraints.

Use prefeasibility to eliminate weak options and focus the deeper feasibility study. Do not present false precision where evidence is weak. Record sources, assumptions, confidence, ranges and sensitivity.

**Investment decision gate:** SCC records one of: reject/stop; defer pending evidence; run a bounded experiment/pilot; approve the next design stage; or approve investment subject to explicit conditions. The decision identifies decision-maker, rationale, budget envelope, constraints, risks accepted and review date.

**Exit:** a documented feasibility/investment decision. A rejected or deferred proposal does not proceed to a production specification.

### Phase 3 — Product definition and requirements baseline

**Purpose:** translate the validated product opportunity into testable requirements.

Activities:
- Define product scope, outcomes, users, journeys, functional capabilities and exclusions.
- Define measurable acceptance criteria and business rules.
- Define non-functional requirements (NFRs) with target, measurement method, workload/context, owner and verification point.
- Establish data classification, lifecycle, ownership, retention and migration requirements.
- Define accessibility, localization, privacy, compliance and security requirements.
- Prioritize requirements (e.g. MoSCoW or risk/value scoring) and identify dependencies.
- Link each requirement to business outcome, design element, implementation work and verification evidence.

NFRs must be measurable where technically possible. Examples include availability/SLO, latency percentiles under a stated workload, throughput, concurrency, recovery time objective (RTO), recovery point objective (RPO), durability, security controls, accessibility conformance, portability, maintainability, observability, cost ceilings and supported environments. “Fast”, “secure”, “scalable” or “user-friendly” alone are not acceptable requirements.

**Exit:** approved requirements baseline with priorities, acceptance criteria, assumptions, exclusions and traceability identifiers.

### Phase 4 — UX/UI and solution architecture

**Purpose:** define the user experience and technical structure before implementation.

Activities:
- UX flows, information architecture, interaction model, wireframes/prototypes and UI states.
- System context, containers/components, deployment topology and trust boundaries.
- Domain model, data model, lifecycle/state transitions and ownership boundaries.
- API/event/interface design, error semantics, versioning, idempotency and compatibility.
- Architecture quality attributes and trade-off analysis.
- Technology selection and alternatives, including build/buy/reuse.
- Capacity, performance, resilience, scaling, backup and recovery design.
- Accessibility, privacy and security by design.

**Exit:** architecture and UX design sufficiently detailed for independent review and implementation planning.

### Phase 5 — Decision records, threat model and integration contracts

**Purpose:** make consequential choices explicit and identify failure/security boundaries.

Required controls:
- Record material architecture decisions as ADRs: context, decision, alternatives, consequences, status, owner, date and supersession links.
- Threat model the system and material changes. Identify assets, trust boundaries, actors, entry points, threats/abuse cases, likelihood/impact, mitigations, residual risk and owner. STRIDE may be used where appropriate; it is not a substitute for domain-specific analysis.
- Define integration contracts: schemas, API/event semantics, authentication/authorization, scopes, timeouts, retries, idempotency, ordering, error behavior, compatibility, rate limits, data classification and contract tests.
- Define third-party/software supply-chain risks, dependency policy, secrets handling and provenance.

**Exit:** ADR register, threat model and integration contracts reviewed; material residual risks explicitly accepted by the authorized SCC role or blocked.

### Phase 6 — Verification, quality and operational design

**Purpose:** prove that the proposed solution can be tested, operated and supported.

Required test strategy:
- Unit, component, contract, integration, system, end-to-end, regression, migration, performance/load, security, accessibility, resilience/recovery and acceptance testing as applicable.
- Test data strategy, environments, deterministic fixtures, isolation, observability and evidence retention.
- Coverage mapped to requirements and risks; negative, boundary and failure-injection cases.
- Independent QCID review and separation between implementer and acceptance verifier.
- Explicit entry/exit criteria, severity policy and defect disposition.

Required operational design:
- Service ownership, support tiers, escalation and incident response.
- SLI/SLOs, dashboards, alerts, logs, traces and audit events.
- Deployment, configuration, secrets, feature flags, rollback and release strategy.
- Backup/restore, disaster recovery, RTO/RPO and continuity.
- Capacity, cost budgets, scaling and resource monitoring.
- Data retention/deletion, privacy operations and access reviews.
- Runbooks, maintenance windows, dependency lifecycle and end-of-life plan.

**Exit:** test strategy and operational design reviewed; no critical operational or testability gap left implicit.

### Phase 7 — Formal design review and approval

**Purpose:** prevent immature or unsafe designs from entering implementation.

The review is proportionate to risk and includes, as relevant, product/business, architecture, engineering, integration, security/privacy, operations/SRE, finance/legal and independent quality reviewers.

Reviewers check:
- Problem and product value are supported by evidence.
- Feasibility and investment decision are current and conditions are satisfied.
- Requirements and NFRs are testable and traceable.
- UX and architecture meet requirements and quality attributes.
- ADRs explain material trade-offs.
- Threat model and residual risks have accountable dispositions.
- Integration contracts are complete and compatible.
- Test strategy can verify requirements and risks.
- Operational design is supportable.
- Cost, schedule, resources and dependencies are credible.
- No unresolved critical/high issue is silently waived.

The Design Review Record contains reviewer identities/roles, artifact versions, comments, dispositions, exceptions, risk acceptances, decision and date.

**Decision outcomes:** Approved; Approved with bounded conditions; Rework required; Rejected; Deferred. Conditional approval must state conditions, owner and due date. A blocking condition prevents dispatch until closed and re-approved.

### Phase 8 — Technical specification and implementation baseline

**Purpose:** package the approved design into an exact execution contract.

The Implementation Baseline contains:
- Approved product and requirements versions.
- Architecture, UX, ADR, threat model and integration-contract versions.
- Work breakdown/packages, dependencies, sequencing and ownership.
- Detailed technical specification, interfaces, schemas, state transitions and constraints.
- Definition of Done and acceptance tests.
- Test environments, data and evidence requirements.
- Deployment/rollback/runbook requirements.
- Cost/time/resource envelope and permitted tools/capabilities.
- Open risks and approved exceptions.
- Snapshot ID, content digest, revision, approver and approval timestamp.

The package must be internally consistent. The baseline is frozen for dispatch. A material scope, requirement, architecture, security or cost change triggers impact analysis, a new revision and the required SCC approval. Do not silently mutate an approved Snapshot.

**Exit:** exact, reviewed and approved implementation baseline with all mandatory traceability links and no unresolved blocking condition.

### Phase 9 — Governed execution by CAYU

Only after Phase 8:
1. SCC validates the exact baseline and creates/uses the applicable authorization and dispatch intent.
2. Authorization is bound to the exact Snapshot/digest and scope.
3. CAYU 0.28.0 receives the bounded execution package through the approved interface.
4. CAYU selects/runs the authorized work using its native task/worker/workflow lifecycle.
5. Evidence, artifacts, receipts and authenticated executor identity are correlated to the original authorization and baseline.
6. Scope changes return to SCC for impact analysis and approval; CAYU does not expand scope on its own.

CAYU is the execution engine, not the investment committee, product discovery team or design approval authority.

### Phase 10 — Verification, acceptance, release and operation

- Verify implementation against the approved baseline and traceability matrix.
- Run independent QCID review and all applicable tests.
- Resolve or formally accept defects and residual risks through authorized SCC decisions.
- Confirm release readiness, rollback, monitoring, support and operational ownership.
- SCC records acceptance/rejection; an agent's completion message is not acceptance.
- Deploy only under explicit release authorization.
- Monitor product outcomes, SLOs, cost, adoption, security and incidents.
- Feed lessons and measured results into the next controlled evolution cycle.

## 4. The 11-artifact Design Package

The package is one coherent, versioned set. Some artifacts may be concise or combined for a low-risk change, but their required content and review outcomes must remain identifiable. High-risk systems require deeper, separately reviewable artifacts.

| # | Artifact | Minimum contents | Primary accountable function |
|---|---|---|---|
| 1 | Product Brief | Problem, users, outcomes, value proposition, evidence, scope, assumptions, alternatives | Product / Business |
| 2 | Requirements Specification | Functional requirements, NFRs, business rules, priorities, acceptance criteria, traceability | Requirements Engineering |
| 3 | UX/UI Design | Journeys, flows, IA, prototypes, interaction and accessibility states | Product Design |
| 4 | Architecture Design | Context, components, data, deployment, quality attributes, interfaces and trade-offs | Architecture |
| 5 | ADR Register | Decisions, context, alternatives, consequences, status and supersession | Architecture |
| 6 | Threat Model | Assets, boundaries, threats, abuse cases, mitigations, residual risks | Security / Privacy |
| 7 | Integration Contracts | API/event schemas, auth, errors, retries, idempotency, compatibility and contract tests | Integration Engineering |
| 8 | Test Strategy | Test levels, risk coverage, environments, data, evidence, gates and acceptance | Quality Engineering / QCID |
| 9 | Operational Design | SLO/SLI, observability, deployment, rollback, backup, recovery, support and cost | Platform / SRE / Operations |
| 10 | Design Review Record | Reviewers, versions, findings, dispositions, risk acceptances and formal decision | SCC governance / independent reviewers |
| 11 | Implementation Baseline | Frozen approved package, work breakdown, technical specification, acceptance, Snapshot/digest and authorization linkage | Project Director / SCC |

**No artifact is “complete” merely because a file exists.** It must have an owner, version, status, evidence/source, review outcome and links to the applicable requirements, risks, decisions and work packages.

## 5. Nine critical controls

| Control | Mandatory proof |
|---|---|
| Product discovery and UX | User/problem evidence, product brief, validated journeys or explicit reason UX validation is not applicable |
| Non-functional requirements | Measurable NFRs, context/workload, measurement and verification owner |
| Architecture Decision Records | ADRs for material choices, alternatives and consequences; accepted/rejected/superseded status |
| Threat modeling | Assets, trust boundaries, threats, mitigations, residual risk disposition |
| Integration contracts | Versioned interfaces/schemas and failure/retry/auth/idempotency semantics; contract verification |
| Test strategy | Requirements/risk-to-test mapping, test levels, entry/exit criteria and independent review |
| Operability by design | SLO/SLI, telemetry, ownership, runbooks, deployment/rollback, backup/recovery |
| Formal approval | Recorded reviewers, decision, conditions, authority and exact artifact versions |
| End-to-end traceability | Need → outcome → requirement → design/ADR/risk → work package → test → evidence → acceptance |

A control may be marked not applicable only with a documented rationale and authorized reviewer disposition. It may not be silently omitted.

## 6. Route-specific application

### Route A — New product

- Begin with problem, user, market and opportunity discovery.
- Perform prefeasibility and feasibility before committing to full product design/build investment.
- Establish a new product brief, requirements and UX.
- Design target architecture and new integration contracts.
- Create the complete Design Package and pass formal design approval.
- Freeze the implementation baseline before CAYU execution.

### Route B — Existing product

- Begin with read-only discovery and a verified as-is baseline.
- Inspect actual code, architecture, dependencies, data, contracts, operations, users, incidents, security and technical debt.
- Separate observed facts from assumptions and undocumented intent.
- Evaluate continue, repair, modernize, transform, replace or retire options.
- Add migration, compatibility, data integrity, rollback and coexistence requirements.
- Preserve valid existing decisions and contracts; supersede them through ADRs rather than erasing history.
- Produce the same 11-artifact package, with explicit as-is/to-be architecture and migration plan.

### Route C — Hybrid product/change

Route C applies when a project combines a new product/capability with an existing platform, legacy subsystem, data estate or integration surface.

- Split scope into **new**, **existing**, and **shared/interface** workstreams.
- Apply Route A discovery and product feasibility to the new value proposition.
- Apply Route B read-only diagnosis and intervention analysis to every existing asset being changed.
- Establish cross-workstream architecture, data, security and integration contracts.
- Produce one coherent Design Package and one traceability model, with separate evidence/acceptance criteria where risks differ.
- Prevent new functionality from bypassing the baseline and prevent existing-system changes from being treated as greenfield.

Route C is a hybrid route classification, not a third engine or independent lifecycle. If a scope is not genuinely hybrid, classify it as A or B.

## 7. Governance gates and CAYU handoff

The minimum hard gates are:

- **G0 — Intake accepted:** sponsor, problem, ownership and scope recorded.
- **G1 — Discovery validated:** evidence and product opportunity reviewed.
- **G2 — Feasibility/investment decision:** go/no-go/conditional decision recorded by SCC.
- **G3 — Requirements baseline:** functional and measurable NFR baseline approved.
- **G4 — Design complete:** all applicable Design Package artifacts ready for review.
- **G5 — Design approved:** formal review passed; blocking findings closed.
- **G6 — Implementation baseline frozen:** technical specification, work packages, traceability and exact Snapshot/digest established.
- **G7 — Execution authorized:** SCC authorization is bound to the exact baseline; only then can CAYU receive the work.
- **G8 — Verification accepted:** evidence satisfies requirements and independent quality review.
- **G9 — Release/operation approved:** operational readiness and release authority confirmed.
- **G10 — Outcome review:** actual product outcomes, cost, quality and incidents feed improvement.

These gates map into the existing AI Software Factory gates G0–G11 and the nine-stage lifecycle. They are control outcomes, not additional lifecycle engines. Existing gate identifiers must be reconciled by semantic mapping; do not create duplicate gate state machines.

**Hard stop:** no implementation dispatch to CAYU before G2 where investment is required, G5 design approval and G6 frozen baseline/G7 exact authorization. Approved discovery prototypes or feasibility experiments may be executed earlier only as separately scoped, time/cost-limited experiments with explicit SCC authorization and no implied production approval.

## 8. Change control

A change is material if it alters product outcome, scope, a requirement/NFR, architecture boundary, data classification, trust boundary, integration contract, risk posture, budget, schedule, deployment or acceptance criterion.

For a material change:
1. Record the change request and reason.
2. Analyze impact on requirements, architecture, ADRs, threat model, integrations, tests, operations, schedule, cost and risks.
3. Identify affected artifacts and work packages.
4. Obtain SCC decision and approval at the required level.
5. Publish a new version/baseline and Snapshot/digest.
6. Dispatch only the newly authorized scope.
7. Preserve links to the superseded baseline and prior evidence.

Non-material editorial corrections may follow controlled versioning without reopening investment approval, provided they do not change meaning or execution scope.

## 9. Roles and existing SCC-CAYU capabilities

This standard assigns responsibilities to existing functional areas; it does not require a new permanent agent for every role.

- **Copilot:** elicits and clarifies needs; communicates status and coordinates within authority.
- **Memory Manager:** retrieves relevant context and preserves provenance/continuity.
- **Project Director:** owns project objectives, plan, dependencies, decisions and baseline coordination.
- **Agent Selector:** proposes specialists/reviewers based on the work and competency requirements.
- **Prompt Director:** prepares bounded, versioned execution instructions from the approved work package.
- **QCID:** reviews quality, evidence, process conformance and continuous improvement; does not self-certify implementation.
- **SCC governance:** records investment, risk, design, scope, authorization and acceptance decisions.
- **CAYU 0.28.0:** executes approved work and produces operational evidence through native mechanisms.

For material or high-risk designs, review independence is mandatory. Where staffing makes full independence impossible, disclose the conflict and require a compensating review/approval.

## 10. Traceability model

Every project must maintain stable identifiers and bidirectional links for:

Need/Opportunity → Product Outcome → Requirement/NFR → UX/Architecture/ADR/Threat/Contract → Work Package → CAYU Task/Execution → Test Case → Evidence/Artifact → QCID Finding → SCC Decision/Acceptance → Release/Operational Outcome

The approved baseline must bind the artifact manifest and content digest. Execution receipts must reference the baseline/Snapshot and relevant task, executor identity, result and evidence digests. A mismatch blocks acceptance and is reconciled through SCC; it is not repaired by editing historical evidence.

## 11. Minimum acceptance checklist

Before design approval:
- [ ] Product Brief and discovery evidence reviewed.
- [ ] Prefeasibility/feasibility and investment decision recorded where applicable.
- [ ] Requirements and measurable NFRs baselined.
- [ ] UX/UI flows and accessibility considered.
- [ ] Architecture and material ADRs reviewed.
- [ ] Threat model and residual risks dispositioned.
- [ ] Integration contracts versioned and testable.
- [ ] Test strategy covers requirements and material risks.
- [ ] Operational design includes ownership, observability, recovery and rollback.
- [ ] Review record has authorized decision and all blocking findings closed.

Before CAYU dispatch:
- [ ] Implementation Baseline contains all eleven artifact references/statuses.
- [ ] Work packages, dependencies, acceptance criteria and resource limits are explicit.
- [ ] Snapshot and digest identify the exact immutable baseline.
- [ ] SCC approval and authorization are valid for that exact scope.
- [ ] CAYU receives no unapproved scope or credentials beyond least privilege.

Before release:
- [ ] Evidence maps to requirements and approved baseline.
- [ ] Independent QCID review is complete.
- [ ] Defects and residual risks have authorized dispositions.
- [ ] Operational readiness, rollback and support ownership are confirmed.
- [ ] SCC acceptance and release authorization are recorded.

## 12. Evidence status and implementation boundary

This document establishes the **normative design method** and the required artifacts/gates. It does not claim that the current runtime already generates, stores, validates or blocks on every artifact or gate.

At adoption:
- Route A and Route B are already defined in the canonical lifecycle documents.
- The 14-stage AI Software Factory standard and 12 existing gates are already documented.
- The nine lifecycle stages and transversal capabilities are owner-confirmed integrated capabilities.
- The current E2E record explicitly distinguishes documented/code-present behavior from complete worker/receipt/recovery evidence.

The following require concrete repository/runtime evidence before being marked enforced:
- Artifact creation and versioning by existing SCC-CAYU managers.
- Required artifact completeness checks at design review.
- Formal approval state consumed as a hard precondition to execution.
- Traceability links persisted from need through test and acceptance.
- Snapshot/digest binding of the full Design Package and dispatch payload.
- Route C classification and workstream-specific evidence in the actual project workflow.

Do not add duplicate managers, lifecycle state machines, registries or approval services to close these gaps. Extend existing SCC governance and lifecycle contracts, and use CAYU only for authorized execution.

## 13. Change history

### 1.0.0 — 2026-12-25
- Established a common 11-artifact Design Package for Routes A, B and C.
- Defined product discovery, prefeasibility, feasibility and investment decision before technical execution specification.
- Defined nine critical control domains, formal design review, implementation baseline and hard handoff to CAYU.
- Defined Route C as a hybrid classification reusing the existing lifecycle and governance.
- Distinguished normative documentation from runtime integration/enforcement evidence.
