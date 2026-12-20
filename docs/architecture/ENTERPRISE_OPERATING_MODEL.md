# Enterprise operating model: SCC, CAYU, OpenCode and ECC

**Status:** proposed canonical architecture, pending review and integration.
**Repository:** SCC-CAYU is the single canonical repository.

## 1. Core decision

SCC is not merely a technical authorization service. SCC is the company's administrative, managerial and institutional operating system. It models the organization, its permanent functional areas, its policies, resources, projects, financial controls, decisions, institutional memory and accountability.

The company has three complementary operating capabilities:

1. **SCC — corporate management engine.** Directs and administers the company, coordinates functional areas, owns business authority and preserves institutional continuity.
2. **Execution engine A — CAYU + OpenCode + ECC.** Executes governed work that benefits from durable tasks, workers, leases, workflows, retries, persistence, recovery and evidence.
3. **Execution engine B — OpenCode + ECC.** Executes direct specialist work that does not require CAYU's durable task orchestration.

These are not three competing task schedulers. SCC manages the company and authorizes work; CAYU and OpenCode execute work through distinct operational modes.

## 2. Company organization inside SCC

SCC must represent a permanent organizational structure, not just a flat collection of agents.

Initial functional domains:

- **General Management:** strategy, objectives, portfolio, priorities, performance, executive decisions and inter-area coordination.
- **Administration:** internal administration, records, procedures, contracts workflow, document control and administrative services.
- **Finance:** cash planning, treasury, financial forecasts, funding, financial risk and financial reporting.
- **Accounting:** chart of accounts, transactions, accounts payable/receivable, reconciliations, tax records and financial statements, subject to local professional and legal requirements.
- **Logistics and Procurement:** requirements, sourcing, supplier records, quotations, purchase requests, purchasing approvals, inventory/assets and delivery tracking.
- **Human Resources / Talent:** role definitions, competency profiles, capacity, assignment, performance and onboarding of human or AI resources.
- **Legal and Compliance:** obligations, contract/legal review workflow, regulatory controls and escalation to qualified human counsel.
- **Technology and Information Systems:** infrastructure, cybersecurity, model/runtime catalog, access administration and technical operations.
- **Project / Operations Management:** project portfolio, planning, scheduling, cost control, deliverables, dependencies, risks and acceptance.
- **Technical divisions and sub-management units:** architecture, engineering, software, urbanism, landscape, research, design, construction or other specialties required by the company's service portfolio.
- **Quality, Risk and Audit:** independent verification, evidence, policy compliance, incident tracking and audit trail.

This is a configurable organizational model. Do not implement every department as an independent microservice or create an agent for every job title. Represent areas, roles, responsibilities, authority limits, workflows and service contracts as data/configuration first. Add specialized agents only where a repeatable workload and measurable acceptance criteria justify them.

## 3. Permanent departments versus temporary project teams

SCC must distinguish two organizational dimensions:

### Permanent functional organization

Each area has a mandate, manager/owner, responsibilities, policies, budget or resource envelope, recurring processes, indicators, records and escalation path. It continues operating between projects.

### Project-based specialist teams

When the company receives an assignment, SCC creates or updates a project, defines scope and deliverables, decomposes it into stages and activities, and assembles a temporary multidisciplinary team from the competency catalog.

Each activity receives:
- objective and expected result;
- inputs and source references;
- required competency and responsible role;
- assigned execution engine and authorized model;
- tools, workspace and permission envelope;
- financial and compute limits;
- dependencies and due dates;
- evidence and acceptance criteria;
- review and approval authority.

A project team may draw specialists from several departments. It does not replace those departments or become a new permanent department.

## 4. Responsibility boundaries

### SCC owns corporate and business authority

SCC is the system of record for:
- organizational structure, roles, delegations and authority limits;
- company strategy, portfolio and business priorities;
- customer/engagement and project governance;
- business cases, commitments, project financial budgets and procurement authorization;
- departmental policies, financial controls and approval decisions;
- institutional memory, approved project decisions and accepted knowledge;
- audit, compliance, risk, evidence review and acceptance decisions;
- assignment of work to an execution engine.

Human ownership and legal authority remain with the owner or explicitly delegated human authority. AI agents may prepare, analyze and execute bounded tasks; they do not acquire legal authority merely by holding an organizational role.

### CAYU owns operational execution lifecycle

CAYU retains its native task/session lifecycle, workers, leases, workflows, retries, runtime persistence, recovery, artifacts and execution telemetry. CAYU enforces the execution constraints and approvals passed to it by SCC. It must not invent or override corporate authorization, financial approval or project acceptance.

### OpenCode + ECC provide specialist execution capabilities

OpenCode is the coding/engineering agent harness; ECC is its capability library (agents, skills, commands, instructions, plugins, hooks and tools). ECC is not a separate authority, company database or task scheduler. ECC capabilities are selected for a task and run under OpenCode's permissions and the authorization envelope established for that work.

### Engine selection

- Use **CAYU + OpenCode + ECC** when work requires durable orchestration, task lifecycle, retries, recovery, multi-step execution or persistent operational tracking.
- Use **OpenCode + ECC** directly for bounded specialist work where CAYU orchestration adds no value.
- SCC may perform management and administrative reasoning and invoke bounded specialist capabilities, but it remains the authority and corporate control plane; it must not duplicate CAYU's execution runtime.

## 5. Memory and knowledge ownership

Separate memory by purpose, not by competing copies:

1. **Institutional and governance memory — SCC:** organization, policies, approved decisions, project objectives, constraints, budgets, stage state, dependencies, accepted deliverables and official knowledge with provenance.
2. **Operational execution state — CAYU:** task/session state, worker progress, retries, leases, runtime context, artifacts and execution events.
3. **Engineering workspace context — OpenCode:** current repository/workspace analysis, code navigation, implementation context and task-local engineering notes.
4. **Auxiliary capability knowledge — ECC:** reusable skills, instructions, prompts and capability references. ECC content is not official company policy until SCC reviews and approves it.

Use stable IDs and references to connect project, task, decision, artifact and evidence records. Do not replicate entire stores or allow ECC/OpenCode to write directly into SCC's official memory without a governed ingestion and validation path.

## 6. Separate financial control from compute control

SCC controls business/project financial budgets, purchasing authority, commitments and financial reporting. CAYU controls execution-level runtime limits such as tokens, timeouts, concurrency and worker leases. Model-provider and GPU capacity are infrastructure resources governed through SCC policies and enforced by runtime configuration. These budgets must be linked for reporting but never conflated.

## 7. Safety and approval model

SCC establishes who may authorize what, for which project, amount, period, supplier, system and risk level. CAYU/OpenCode enforce the resulting bounded permission envelope at execution time. Unknown identity, missing authorization, exceeded budget or ambiguous approval must fail closed.

External, financial, legal, production and customer-visible actions require explicit authorization or a documented bounded delegation. An agent's successful output is not approval, accounting truth or project acceptance.

## 8. Single-repository policy

All canonical development and integration occurs in `YvanCastilloQuezada/SCC-CAYU`. SCC's code belongs inside this repository as an internal package/domain, not as a separately required production repository or competing service. Historical source repositories remain read-only references until migration completeness, data handling and backups are verified. Do not delete or archive source repositories merely because code has been copied.

## 9. Implementation sequence

1. Reconcile the existing CAYU worker integration and SCC governance package branches; resolve divergent histories without dropping commits.
2. Validate the SCC governance package, lockfiles, imports, API, persistence, reconciliation and full test suite.
3. Establish the company/organization domain model in SCC: areas, positions, roles, delegations, workflows, budgets and authority limits.
4. Establish project intake, stage/activity planning, competency matching and engine assignment.
5. Connect project and activity state to CAYU/OpenCode using stable IDs, versioned contracts and evidence references.
6. Integrate ECC into OpenCode and validate its installation and permission boundaries.
7. Prove continuity across process restart and model change using SCC as the authoritative source for project direction.
8. Only after code, tests, data equivalence and operational backups are verified, designate SCC-CAYU main as the complete canonical system.

## 10. Acceptance tests

The architecture is not complete until reproducible tests demonstrate:
- SCC can manage multiple permanent functional areas independently of any project.
- SCC can intake an assignment, create a project plan and assemble a cross-functional specialist team.
- SCC can assign different activities to either execution engine and retain the reason and authorization.
- A CAYU restart does not erase SCC business decisions or project direction.
- A model change does not change project objectives, approved decisions, budgets or acceptance criteria.
- CAYU cannot self-authorize a business action or exceed the SCC authorization envelope.
- Direct OpenCode execution is bounded, attributable and produces evidence for SCC review.
- Finance and compute budgets are distinct, enforceable and reportable.
- Project acceptance and official knowledge promotion require the designated authority.
