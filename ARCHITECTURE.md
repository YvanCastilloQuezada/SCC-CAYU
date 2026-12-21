# Architecture Decision Record: CAYU as the operational core

Status: Accepted as the initial architecture  
Cayu target: 0.28.0

## 1. System responsibilities

### CAYU (operational authority)

Cayu is the sole owner of model inference, agents, task/session lifecycle, worker execution, tools, knowledge, memory, approvals, recovery, runtime budgets, evaluations, and execution environments.

The generated upstream application is the source of truth for its own application composition. This repository must not fork framework internals.

### SCC (governance authority; later phase)

SCC will own business concepts and decisions: portfolio, opportunity, project, business case, lifecycle gates, stakeholder decisions, financial budgets, schedule commitments, acceptance, and operational oversight.

SCC will communicate with Cayu over authenticated, versioned public interfaces. It will not import Cayu's private Python modules or read/write Cayu's database.

### Project direction (target capability; not yet implemented end-to-end)

A software-producing system requires a persistent project-level direction function. The Project Director maintains the project charter, requirements baseline, architecture baseline, work breakdown, dependencies, milestones, schedule forecast, decision log, risk register, change impact, acceptance criteria, and evidence-linked current state.

This is a project responsibility, not another runtime:
- It must use SCC for governance decisions, approved scope, financial limits and business acceptance.
- It must use CAYU's native tasks, sessions, workflows, workers, memory/knowledge and artifact interfaces for operational work.
- It may reuse an accepted Agent Director/team-design capability for specialist assessment and composition.
- It must not create a competing task engine, scheduler, worker pool, agent runtime, memory engine or policy authority.
- It must not treat agent statements as proof of completion; delivery state changes require evidence and acceptance checks.

The current `main` branch does not yet demonstrate an integrated persistent Project Director. Related `AgentDirector`, `AgentTeamDesigner`, `AgentNeedAssessment` and `DeliveryLifecycle` modules were inspected on `integration/scc-cayu-workload-identity-20261220`; they are branch-specific evidence and must not be described as integrated into `main` until reviewed and merged.

See [Project direction, lifecycle, and durable memory architecture](docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md) for the detailed evidence, memory ownership, operating cycle and acceptance criteria.

### SCC-CAYU Copilot (transversal conversational interface)

The Copilot is the user's conversational interface across the full lifecycle. It retrieves project context, explains state, helps formulate and revise plans, and invokes authorized coordination paths. It is not a second Project Director, runtime scheduler, governance authority or direct worker controller. It must use the same canonical project records and status/evidence interfaces as the Project Director.

## 2. Fault and ownership boundaries

- Cayu can continue authorized work when SCC is offline.
- SCC retains its own governance records when Cayu is offline.
- A request from SCC is a request, not a grant of unlimited authority.
- Identity, project scope, resource grants, budget limits, tool policy, and human approval are checked at the execution boundary.
- Runtime budget and business/financial budget are separate domains.
- A successful agent response is not automatically a governance approval or project acceptance.
- Project planning may continue as analysis within the available context, but governed execution and scope/budget changes require the relevant SCC decision.
- Project-level records must retain their own history and reference native CAYU task/session/artifact records; they must not duplicate CAYU runtime state.

## 3. Deployment topology

Initial topology is deliberately small:
- one Cayu application service;
- Cayu's generated web application/dashboard;
- persistent Cayu storage;
- optionally one or more separately managed Cayu workers when the generated app explicitly configures them;
- an isolated Docker coding sandbox only when the app requires coding execution.

No database container is added without a verified need. SQLite is retained for a single-node initial deployment if generated project defaults support it. A multi-node deployment requires a deliberate PostgreSQL design and tested migration path.

## 4. Repository strategy

- `cayu-app/` is generated from the exact pinned upstream release.
- `scripts/` and `deploy/` contain deployment glue only.
- No GitHub Actions workflow is enabled by default; local validation is canonical, and Gitea compatibility is preferred.
- Generated application changes are reviewed and must continue to pass the upstream `cayu check` contract.
- Project-direction documentation distinguishes default-branch implementation from capabilities present only on integration branches.

## 5. Version and migration policy

Cayu 0.28.0 release notes say storage remains at revision 169 with compatibility floor 161 and no storage migration is required for 0.27.0 -> 0.28.0. Built-in ModelCompactor and PromptCacheCompactor execution-profile material moved from version 3 to 4; sessions using them require execution-profile adoption or a new session. This clean project creates new sessions and does not import historical sessions.

## 6. Security boundary

- Bind public ingress to loopback until authenticated reverse-proxy/TLS deployment is configured.
- `--dev` is local trusted development only.
- Secrets are environment-injected and never committed.
- Do not mount the whole host home directory.
- Do not mount SSH keys, Git credentials, Docker socket, or model credentials into coding sandboxes.
- Coding execution is not a hostile-code security boundary merely because it uses Docker. Follow Cayu's coding product documentation and use trusted repositories only.
- Any external side effect requires an explicit policy and approval.
