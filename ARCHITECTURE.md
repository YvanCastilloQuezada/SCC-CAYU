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

## 2. Fault and ownership boundaries

- Cayu can continue authorized work when SCC is offline.
- SCC retains its own governance records when Cayu is offline.
- A request from SCC is a request, not a grant of unlimited authority.
- Identity, project scope, resource grants, budget limits, tool policy, and human approval are checked at the execution boundary.
- Runtime budget and business/financial budget are separate domains.
- A successful agent response is not automatically a governance approval or project acceptance.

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


---

## 7. Master architecture view — SCC-CAYU

**Architecture baseline:** repository tree inspected on 2026-12-24, branch `main`.  
**Runtime target:** CAYU 0.28.0.  
**Authority rule:** SCC governs; CAYU executes.  
**Purpose:** this section separates the target system architecture from components that are directly evidenced in this repository revision.

### 7.1 System context and authority boundaries

```mermaid
flowchart TB
    USER[Human user / operator]
    COCKPIT[SCC-CAYU Cockpit<br/>Unified management interface]
    SCC[SCC — Governance authority<br/>Project lifecycle · policy · business authorization<br/>Memory Manager · Copilot · Project Director<br/>Agent Selector · Prompt Director · QCID]
    ADAPTER[Authenticated versioned integration<br/>identity · authorization · correlation · idempotency]
    CAYU[CAYU 0.28.0 — Operational authority<br/>CayuApp · agents · providers · tasks · sessions<br/>workers · tools · memory · knowledge · approvals · recovery]
    MODEL[Model providers / inference services]
    STORE[Runtime stores<br/>sessions · tasks · knowledge · artifacts]
    EVIDENCE[Governance evidence and audit records]

    USER --> COCKPIT
    COCKPIT --> SCC
    SCC --> ADAPTER
    ADAPTER -->|authorized bounded work| CAYU
    CAYU --> MODEL
    CAYU --> STORE
    CAYU -->|runtime evidence and references| ADAPTER
    ADAPTER --> SCC
    SCC --> EVIDENCE
    CAYU -.->|independent runtime lifecycle| CAYU
```

The diagram is a logical target view. It does not imply that every box or edge is implemented in the current repository tree. In particular, the repository's current tracked tree does not contain a top-level SCC governance application or a directory implementing the SCC-CAYU Cockpit. Those must not be inferred from names in documentation or from the presence of CAYU's generated web application.

### 7.2 CAYU application composition evidenced in this repository

The generated CAYU application is composed through `cayu-app/app.py:build_app()`. Its current source structure provides these responsibility homes:

| Layer | Canonical code location | Evidenced responsibility |
|---|---|---|
| Composition root | `cayu-app/app.py` | Builds stores, runtime options, provider, environment, agent registration and verified work. |
| Agent registration | `cayu-app/agents/` | Agent definition and registration. |
| Prompts | `cayu-app/prompts/` | Agent prompt composition. |
| Tools | `cayu-app/tools/` | Tool registration. |
| Policies | `cayu-app/policies/` | Context, budgets, egress, execution and retry policies. |
| Environments | `cayu-app/environments/` | Local execution environment and registration. |
| Workflows | `cayu-app/workflows/` | Application workflow package. |
| Operations | `cayu-app/operations/` | Completion, approvals, recovery, tasks, workers and watchers. |
| Knowledge | `cayu-app/knowledge/` | Scoped knowledge retrieval, curation and maintenance. |
| Memory | `cayu-app/memory/` | Context recall and memory integration with CAYU-native facilities. |
| Integrations | `cayu-app/integrations/` | HTTP and MCP integration points. |
| Evaluation | `cayu-app/evals/` | Application evaluation definitions and scoring. |
| Observability | `cayu-app/observability/` | Events and tracing. |
| Web interface | `cayu-app/web/` | Generated conversations, task runs, settings and knowledge UI. |
| Runtime configuration | `cayu-app/configuration/` | Providers, storage and runtime configuration. |

The web application's current HTTP router is `integrations.http:build_router`, configured by `[tool.cayu.serve]` in `cayu-app/pyproject.toml`. It is the application router under `/app`; it must not be confused with CAYU's native `/api` or Developer dashboard `/cayu/`. `cayu-app/scripts/run_cayu_http_server.py` is not the configured active entrypoint.

### 7.3 Protected workflows and OPC security components

The repository also contains a separate package at `packages/opc_agents/`. The inspected tree includes:

- `protected_resurrection_workflow.py`: protected repository recovery workflow.
- `protection/security_orchestrator.py`: coordinator for guard, quarantine, auditor and scanner.
- `protection/security_guard.py`: operation validation and path/risk checks.
- `protection/code_quarantine.py`: quarantine and release operations.
- `protection/change_auditor.py`: change audit records and integrity checks.
- `protection/vulnerability_scanner.py`: vulnerability scanning.

These are OPC agent-package components. They are not CAYU Runtime internals and the inspected `cayu-app/app.py` does not import or register `ProtectedResurrectionWorkflow` in its composition path. Therefore the diagram's Protected Workflows region must be drawn as a separately integrated capability until an explicit registration/dispatch path and executable integration test prove otherwise.

### 7.4 SCC governance capabilities and Cockpit

The system-level design reserves SCC for governance and business/project authority, while CAYU owns operational execution. The intended SCC governance responsibilities include project portfolio and lifecycle, authorization, business decisions, acceptance, financial/schedule constraints, oversight and append-only governance evidence. The lifecycle support roles already defined in the project context—Memory Manager, Copilot, Project Director, Agent Selector and Prompt Director—belong to this governance/orchestration layer; they must not be implemented again as competing CAYU runtimes.

The SCC-CAYU Cockpit is the intended unified interface. It is not the same thing as CAYU's generated agent web UI. The current `main` repository tree inspected for this document contains `cayu-app/web/`, but no separately identifiable Cockpit application/package. Treat Cockpit integration as unverified in this repository revision until its source path, build entrypoint, route wiring and tests are located.

### 7.5 Integration contract and trust boundaries

The integration must preserve four distinct identities:

1. Human identity: authenticated person acting through the approved identity provider.
2. Tenant/project scope: trusted membership and governance context, never a client-editable label.
3. SCC workload identity: machine identity used for authenticated SCC-to-CAYU dispatch.
4. CAYU runtime identity: actual worker/task/session identity recorded by CAYU.

A valid SCC authorization is not a CAYU runtime approval. A CAYU runtime approval is not an SCC business authorization. Both gates apply where the operation requires them.

Every governed dispatch must retain one authorization for the exact approved Snapshot, its digest, a stable dispatch intent/idempotency key, the actual CAYU execution identifier, authenticated executor identity and a durable receipt. Recovery must reconcile the existing operation; it must not silently authorize or dispatch a second operation.

Human Review tenant isolation is a separate access boundary from SCC workload authentication. OIDC or another trusted identity provider must establish human subject and tenant provenance before the CAYU native resource policy and inbox routes can be safely exposed to product users.

### 7.6 Runtime and data flow

```mermaid
sequenceDiagram
    actor Person as Human / operator
    participant UI as SCC-CAYU Cockpit
    participant SCC as SCC governance
    participant Adapter as Authenticated adapter
    participant CAYU as CAYU 0.28.0
    participant Worker as Native CAYU worker
    participant Store as CAYU stores

    Person->>UI: Submit or supervise project work
    UI->>SCC: Project request and governance context
    SCC->>SCC: Validate lifecycle, policy and authorization
    SCC->>Adapter: Authorized Snapshot + digest + intent
    Adapter->>CAYU: Idempotent bounded dispatch
    CAYU->>Store: Persist task/session and execution binding
    CAYU->>Worker: Native task execution
    Worker->>Store: Persist state, artifacts and outcome
    Worker-->>CAYU: Durable completion evidence
    CAYU-->>Adapter: Runtime ID + status + receipt evidence
    Adapter-->>SCC: Correlated runtime projection
    SCC->>SCC: Verify evidence and decide acceptance
    SCC-->>UI: Governance state and audit trail
```

The sequence is the required integration behavior, not a claim that all calls are already connected in the current `main` tree. Actual endpoint and payload names must come from the inspected CAYU 0.28.0 public interfaces and the concrete SCC implementation.

### 7.7 Evidence classification for the inspected repository revision

| Capability | Evidence in current `main` tree | Architecture status |
|---|---|---|
| CAYU 0.28.0 application composition | `cayu-app/app.py`, pinned scaffold and configuration | Present |
| CAYU generated web application | `cayu-app/web/`, configured HTTP router | Present |
| CAYU agents, policies, tools and environments | Corresponding application packages | Present |
| CAYU memory and knowledge integration | `cayu-app/memory/`, `cayu-app/knowledge/` | Present |
| CAYU approvals, tasks, recovery and workers | `cayu-app/operations/` and native runtime contracts | Present at application integration level; verify each flow with its tests |
| OPC protected workflow and security components | `packages/opc_agents/` | Present as a separate package; CAYU registration not evidenced |
| SCC governance application | No top-level SCC application/package in inspected tree | Not evidenced in this revision |
| SCC-CAYU Cockpit | No separate Cockpit source/build package in inspected tree | Not evidenced in this revision |
| Governed SCC-to-CAYU dispatch | Integration contract and workflow code exist; actual complete call path requires targeted code/test verification | Partially evidenced; do not infer end-to-end completion |
| Human Review multi-tenant HTTP boundary | Native CAYU primitives exist upstream; active app composition must supply trusted principal/tenant and policy | Not proven in this revision |
| Production OIDC identity configuration | No concrete issuer/audience/tenant-claim deployment evidence in this tree | Not evidenced |

### 7.8 Architectural rules

- CAYU remains the only operational engine. Do not add a parallel SCC agent/task/session runtime.
- SCC remains the governance authority. Do not move business authorization or acceptance into CAYU.
- The Cockpit is a presentation and coordination surface, not a third authority.
- OPC protected workflows remain separately owned until a documented adapter and test establish their runtime integration.
- Use CAYU public APIs and supported extension points. Do not couple SCC to private CAYU modules or direct database access.
- Preserve independent operation and independent durable records on both sides.
- Keep identity, tenant scope, workload authentication and worker identity separate.
- Every architecture claim must cite a source path and an executable test or explicit status limitation.
- Do not report a component as integrated solely because its package, documentation, or diagram exists.

### 7.9 Reproducible repository inspection

The following commands reproduce the structural inspection from the repository root:

```bash
git rev-parse HEAD
git status --short
find cayu-app -maxdepth 2 -type d | sort
find packages -maxdepth 4 -type f | sort
grep -RInE 'build_router|create_resource_router|resource_access_policy|ProtectedResurrectionWorkflow|SecurityOrchestrator' cayu-app packages
```

The inspection that produced this update was performed against GitHub `main` on 2026-12-24. It did not execute tests or inspect uncommitted files on the user's local workstation. No test result is claimed by this architecture update.
