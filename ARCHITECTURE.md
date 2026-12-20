# Architecture Decision Record: SCC-CAYU enterprise operating model

Status: Accepted as the target responsibility model; implementation and qualification are in progress.
CAYU target: 0.28.0

## 1. System model

The product contains one corporate management engine and two complementary execution engines:

- **SCC — corporate management engine:** company organization, functional departments, authority, administration, finance, accounting, logistics, human resources, legal/compliance, project portfolio, budgets, institutional memory, audit and acceptance.
- **Execution engine A — CAYU + OpenCode + ECC:** durable, governed task execution using CAYU's native lifecycle and OpenCode/ECC specialist capabilities.
- **Execution engine B — OpenCode + ECC:** direct specialist execution for bounded work that does not require CAYU's durable orchestration.

SCC is not merely a technical authorization adapter. It represents the company's permanent organization and administrative processes. Functional departments persist between projects; project teams are temporary, cross-functional groups assembled for each engagement.

## 2. Responsibility boundaries

### SCC — corporate authority and administration

SCC owns the canonical business record for organizational structure, roles, delegations, policies, customer engagements, project portfolio, business cases, project financial budgets, procurement approvals, commitments, institutional/project governance memory, audit and project acceptance.

Human ownership and legal authority remain with the owner or explicitly delegated human authority. An AI role does not create legal authority.

### CAYU — operational execution lifecycle

CAYU owns native tasks, sessions, workers, leases, workflows, retries, runtime persistence, recovery, artifacts and execution telemetry. It enforces bounded execution permissions and approvals established by SCC; it does not create or override corporate authority, financial approval or project acceptance.

### OpenCode + ECC — specialist capability layer

OpenCode is the agent harness for coding and specialist work. ECC supplies reusable OpenCode capabilities. ECC is not a company authority, task scheduler or canonical memory store. Its capabilities are selected per task and constrained by OpenCode permissions and the authorization envelope.

## 3. Memory ownership

- SCC: institutional memory, approved decisions, objectives, constraints, project stage/activity status, business budgets, accepted deliverables and official knowledge.
- CAYU: operational task/session state, worker progress, retries, leases, runtime context, artifacts and execution events.
- OpenCode: task-local engineering/workspace context.
- ECC: auxiliary reusable capability knowledge; never official policy or memory until SCC validates and promotes it.

Use stable IDs and evidence references; do not duplicate stores or permit ungoverned writes into SCC official memory.

## 4. Budget separation

SCC controls company and project financial budgets, commitments and purchasing authority. CAYU enforces runtime limits such as tokens, timeouts, concurrency and leases. Infrastructure capacity is governed through SCC policy and enforced by runtime configuration. Financial and compute budgets are linked for reporting but remain distinct domains.

## 5. Execution selection

Use CAYU + OpenCode + ECC for durable, multi-step work requiring task orchestration, retries, recovery and persistent tracking. Use OpenCode + ECC directly for bounded specialist work where CAYU adds no value. SCC assigns the engine, scope, model, permissions, budget and acceptance criteria.

## 6. Repository strategy

SCC-CAYU is the sole canonical development and integration repository. SCC code is an internal package/domain in this repository, not a separately required production repository or competing service. Historical repositories remain read-only references until migration completeness, data equivalence and backups are verified.

## 7. Security and acceptance

Unknown identity, missing authorization, exceeded budget or ambiguous approval fails closed. External, financial, legal, production and customer-visible actions require explicit authorization or documented bounded delegation. Successful execution is not project acceptance.

See [Enterprise Operating Model](architecture/ENTERPRISE_OPERATING_MODEL.md) for organization domains, department responsibilities, project teams, memory, implementation sequence and acceptance tests.
