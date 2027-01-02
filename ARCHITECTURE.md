## Estado de integración vigente — 2026-12-27

Las quince capacidades transversales y de plataforma están declaradas **implementadas e integradas** en la línea canónica. La matriz y los límites de aceptación están centralizados en [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), sección “Estado consolidado de capacidades”. No se deben reabrir como diseños pendientes ni duplicar sus motores.

**Distinción obligatoria:** integración de código no equivale a E2E aceptada. La ejecución integral SCC HTTP → CAYU HTTP → worker nativo → ArtifactStore/recibo v2 → readback/reconciliación y recovery continúa como gate de aceptación. No declarar E2E PASS ni producción habilitada hasta ejecutar esa corrida en el mismo SHA y conservar evidencia.

# Architecture Decision Record: SCC-CAYU governance and operational engine

Status: Accepted architecture; integration and production gates remain separately evidenced.
CAYU target: 0.28.0.

## 1. System responsibilities

### SCC — governance authority

SCC owns business/project lifecycle, portfolio and opportunity governance, human decisions, project scope, Snapshot and digest, authorization, policy, workload identity registry, execution intent, evidence correlation, Project Director, Copilot, Memory Manager, Agent Selector, Prompt Director and QCID.

SCC's human authority is distinct from service bearer credentials and workload identity. A development-only identity provider is available for local tests; no production human IdP is claimed by this repository.

### CAYU 0.28.0 — operational authority

CAYU is the sole operational engine for task/session lifecycle, workers, agent execution, tools, model providers, runtime budgets, evaluations, knowledge and execution environments. CAYU does not replace SCC's business approval or acceptance authority.

CAYU internal task/tool approvals remain CAYU runtime controls; they are not SCC business authorization.

### Integration boundary

SCC and CAYU use authenticated, versioned HTTP/IPC contracts. SCC owns authorization and dispatch intent; CAYU receives only the approved scope and performs operational work. The two services do not share SQLite files or private storage APIs.

## 2. Fault and ownership boundaries

- SCC retains governance records when CAYU is offline.
- CAYU may continue only work already authorized and accepted under the agreed execution contract.
- A request from SCC is not an unlimited grant; the exact Snapshot, digest, authorization, project, plan, task, action and approved motor are checked.
- Workload identity is cryptographically verified and bound to an active Motor Registry record.
- Human approver, SCC service identity, CAYU operator and CAYU worker remain distinct principals.
- Runtime budgets and business/financial budgets are separate domains.
- Agent output, task completion and event presence are not automatically QCID PASS or SCC acceptance.

## 3. Deployment topology

The repository contains two isolated services:

- CAYU 0.28.0 application on its own port and persistent `cayu_data` volume.
- SCC Governance API on its own port and persistent `scc_data` volume.

The SCC service has a deployment entry point, Dockerfile, Compose service and liveness check. Its default runtime adapter is deliberately unavailable for productive dispatch. Production human identity, contextual policy, trusted Route C composition and the public native task-creation replay seam remain explicit acceptance gates.

No SQLite database is shared between SCC and CAYU. A single SCC SQLite database is shared by SCC governance modules, including lifecycle preparation, gate decisions, resource decisions, workload registry and evidence.

## 4. Repository strategy

- `cayu-app/` tracks the pinned CAYU 0.28.0 application and only contains reviewed integration glue.
- `packages/scc_governance/` owns SCC governance, identity verification, API and durable records.
- `packages/opc_agents/` owns OPC agent preparation, lifecycle contracts and governance integrations.
- `docs/` contains specialized contracts and evidence; the repository-root `00-SCC-CAYU-REFINAL.md` is the canonical living specification.
- GitHub Actions validates CAYU, SCC, OPC and the SCC container. Historical results are never carried forward as PASS for a different HEAD.
- Do not fork CAYU internals, access private stores, or introduce a second queue, task engine or dispatch ledger.

## 5. Version and migration policy

CAYU 0.28.0 is the sole operational engine target. The repository must verify the exact pinned public API before using a capability. The opportunity dispatch path in `cayu-app/operations/opportunity_dispatch.py` invokes `CayuApp.create_task_operation()` with native `TaskCreationOperation`. This is the implemented integration path for the governed opportunity workflow. The full independent-process E2E, durable receipt readback and interruption/recovery behavior still require acceptance evidence on one exact HEAD.

SCC schema changes are additive and tested against reopened SQLite stores. Resource-scoped decisions and lifecycle gate decisions are distinct records in the same SCC database; they must not collide or create separate database files.

## 6. Security boundary

- Public host bindings remain loopback-only unless authenticated reverse-proxy/TLS is explicitly configured.
- `SCC_API_BEARER_TOKEN`, workload HMAC keys, `CAYU_SCC_DISPATCH_TOKEN` and CAYU operator BasicAuth are separate credentials.
- Workload tokens are short-lived, audience-bound, issuer/subject/motor-bound, single-use and checked against the active Motor Registry binding.
- The human development provider is disabled by default and cannot be used outside `SCC_ENVIRONMENT=development`.
- No secrets, SSH keys, Git credentials or Docker socket are mounted into coding sandboxes.
- Any external side effect requires contextual SCC policy and human authorization.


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


---

## 7.10 Repository-boundary reconciliation — authoritative correction (2026-12-24)

**This subsection supersedes every earlier statement in sections 7.1, 7.3, 7.4, 7.5 and 7.7 that classifies SCC, the Cockpit, protected workflows, governed dispatch, tenant controls or integrated lifecycle capabilities as absent, unverified or incomplete merely because their source is not in this repository's `main` tree.** The previous classification used an invalid single-repository evidence boundary.

SCC-CAYU is a multi-repository system. A component's absence from this repository is not evidence of absence from the system. The correct unit of architecture inspection is the set of canonical repositories, their relevant branches/commits, and the cross-repository interfaces between them.

### 7.10.1 Canonical repository responsibilities

| Repository | Responsibility | Canonical evidence location / branch |
|---|---|---|
| `YvanCastilloQuezada/SCC` | SCC governance authority, core services, governance APIs, project lifecycle, workload identity, dispatch authorization, memory/model registry and related governance capabilities | `main` plus the active integration branches listed below |
| `YvanCastilloQuezada/SCC-CAYU` | Integrated CAYU 0.28.0 operational application, CAYU-native workers, task store, protected integration endpoints, dispatch bridge and runtime artifact/readback paths | `main` |
| `YvanCastilloQuezada/SCC` | SCC-CAYU Cockpit source and presentation/orchestration interface | `cockpit/` in the SCC repository and its merged foundation history; do not search for it only in SCC-CAYU |
| `YvanCastilloQuezada/SCC` | Cross-cutting integration and lifecycle capabilities developed on feature/integration branches | Branch-specific commits and PR history; branch presence alone is not proof of merge into `main` |

The architecture authority remains singular even though implementation is distributed: SCC owns governance truth; CAYU owns runtime execution truth; the Cockpit is an interface and coordination surface, not a third authority.

### 7.10.2 SCC branch and documentation evidence

The SCC repository tree inspected for this reconciliation contains the normative architecture set:
- `docs/SCC_MASTER_ARCHITECTURE.md`
- `docs/SCC_RUNTIME_ADAPTER_CONTRACT.md`
- `docs/SCC_DOMAIN_DATA_MODEL.md`
- `docs/SCC_ACCEPTANCE_SCENARIOS.md`
- `docs/ARCHITECTURE.md`
- `docs/PROJECT_STATUS.md`
- `docs/ROADMAP.md`

The SCC repository also exposes these relevant development lines (the branch list is repository evidence, not a claim that every branch is merged):
- `architecture/scc-master-architecture`
- `integration/scc-cayu-governance-read-api-20261219`
- `integration/scc-governed-dispatch-20261219`
- `integration/snapshot-governed-dispatch-reconciliation-20261223`
- `feat/copilot-http-integration-hardening`
- `feat/qcid-transversal-quality-governance-20261222`
- `feat/scc-federated-trust-and-usage-attribution-20261220`
- `fix/f2489-authorization-digest-binding`
- `fix/scc-authenticated-workload-verifier-20261220`
- `test/scc-workload-lifecycle-auth-coverage-20261220`
- `recovery/reconciliation-worker-20261222`
- `feat/model-registry-v3-v6`

The SCC `main` README and initial architecture/status files contain earlier F0-era statements that describe CAYU as a candidate and SCC as an initial foundation. They are historical baseline documents and are now stale relative to the later integrated architecture and branch history. They must be reconciled against `SCC_MASTER_ARCHITECTURE.md`, the runtime adapter contract, merged implementation evidence and the actual PR/commit state; they must not be used to downgrade already integrated system capabilities.

### 7.10.3 CAYU 0.28.0 integration path already present

The SCC-CAYU repository contains the active integration path in the following code locations:
- `cayu-app/integrations/http/__init__.py`: active CAYU HTTP router and SCC opportunity-evaluation endpoints.
- `cayu-app/operations/opportunity_dispatch.py`: governed, idempotent submission bridge.
- `cayu-app/operations/opportunity_worker.py`: native CAYU worker path.
- `packages/opc_agents/src/opc_agents/scc_authorization.py`: SCC authorization/intent verification adapter.
- `cayu-app/tests/test_opportunity_dispatch.py` and `cayu-app/tests/test_opportunity_worker.py`: focused tests for dispatcher and worker behavior.
- `cayu-app/tests/test_web_app.py`: HTTP readback and artifact-path coverage.

The dispatch path is not a proposed design: it is implemented in the active application router. It uses the deterministic task identity `scc-opportunity-{intent_id}`, verifies the authorization/intent binding and digest, records the CAYU runtime identity in SCC before the task becomes visible to workers, and supports recovery of the same task identity. The native worker verifies the submitted intent and produces correlated result/receipt data.

The existing unit and in-process HTTP tests must be described according to their actual scope. They do not, by themselves, establish a complete multi-process E2E run. This is an evidence-scope distinction, not a missing implementation claim. Do not create a second dispatcher, worker, endpoint or authorization mechanism.

### 7.10.4 Governance and lifecycle capabilities

The SCC architecture and implementation history must be treated as the home of governance capabilities, including:
- SCC Copilot and project-level orchestration;
- Project Director and project lifecycle coordination;
- Memory Manager and project memory;
- Agent Selector and Prompt Director;
- QCID / transversal quality governance;
- workload identity, authorization and governed dispatch;
- snapshot, digest, intent, executor and receipt correlation;
- the nine lifecycle stages and their continuity/replanning behavior.

These capabilities are considered integrated in the system baseline. Their presence must be mapped to the correct SCC paths/branches and contracts during documentation consolidation. Do not label them as pending or propose reimplementation. Verification should be limited to concrete cross-references, interface compatibility, current branch/merge state and reproducible tests where needed.

### 7.10.5 Cockpit boundary

The SCC-CAYU Cockpit is a distinct interface layer hosted in the SCC repository. It must not be conflated with the generated CAYU web application under `cayu-app/web/`. Its previously merged foundation (PR #11) is part of the system history; PR #10 was closed without merge. The Cockpit presents and coordinates SCC governance and CAYU operations without acquiring either system's authority.

### 7.10.6 Correct evidence vocabulary

Use the following classifications consistently:
- **Implemented/integrated:** the user-confirmed system baseline and corresponding implementation are present; cite the canonical repository/path and relevant revision when available.
- **Present in another repository/branch:** source is outside the repository or branch currently being inspected; this is a location fact, not a missing capability.
- **Historical/stale documentation:** a document predates later architecture decisions or implementation and must be reconciled; it is not authoritative evidence of current absence.
- **Tested at unit/in-process level:** only the scope covered by the named tests is claimed.
- **Cross-process E2E evidenced:** only when a concrete test run and its revision/outputs establish that exact path.
- **Not inspected:** use only when the relevant repository, branch or artifact has not yet been examined. Never convert this into “not implemented”.

### 7.10.7 Documentation consolidation rules

1. Keep one authoritative system architecture and link repository-specific implementation maps from it.
2. Keep SCC governance documentation in the SCC repository and CAYU runtime/integration documentation in SCC-CAYU.
3. Maintain cross-repository links with exact branch/commit/PR references; do not duplicate entire specifications.
4. Reconcile stale F0-era SCC README/status/roadmap language with the accepted integrated architecture.
5. Preserve the existing implementation and test suites. This documentation effort must not introduce parallel implementations.
6. Do not describe any system capability as missing solely because its source path is outside the currently inspected repository.
7. Do not claim a multi-process E2E test has passed unless its exact run, commit and result are recorded.

**Inspection boundary:** this correction was based on GitHub repository trees and files available on 2026-12-24, including SCC `main`, SCC's architecture branch tree and SCC-CAYU `main`. It did not inspect uncommitted local workstation state and does not claim to have run tests.


## 7.11 Current integration reconciliation — 2026-12-26

The integration branch absorbs the D3 preparation stack, development-only identity provider, resource-scoped decisions and revisions, HMAC workload identity, Motor Registry, SCC service deployment, CAYU gateway tests and E2E documentation from PR #23–#42 where applicable. The complete branch passed all four CI jobs in workflow 51894564707 before the latest documentation and native-task-boundary reconciliation. Current PR #52 remains Draft and unmerged.

The opportunity dispatch integration now calls `CayuApp.create_task_operation()` and native `TaskCreationOperation`. The remaining critical gap is acceptance of the complete SCC/CAYU/worker process chain, including durable receipt readback, ambiguous-timeout recovery and no-duplicate guarantees. Do not bypass public CAYU boundaries or access private task-store internals.


## 7.12 Provider and capability boundary — 2026-12-26

IK_llama.cpp is an explicitly selected model provider using CAYU's generic OpenAI-compatible adapter. The repository's 23-capability OpenCode matrix is a planning/connection inventory, not proof that every capability is implemented or dynamically routable. No second inference gateway or task engine is introduced.

The pinned CAYU native `TaskCreationOperation` is invoked by the governed opportunity dispatch path. Safe replay and receipt correlation remain acceptance gates until proven by the full independent-process E2E, not merely by unit tests.
