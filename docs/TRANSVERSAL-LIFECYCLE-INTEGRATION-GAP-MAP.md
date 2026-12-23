# Transversal lifecycle integration — evidence and gap map

**Status date:** 2026-12-22  
**Purpose:** distinguish implemented components from verified end-to-end lifecycle integration. This document is an evidence map, not a claim of production readiness.

## Architectural invariants

- SCC is the only governance, identity/authorization, policy, approval, and acceptance authority.
- CAYU 0.28.0 is the only operational execution runtime.
- OPC lifecycle contracts describe Route A (stages 1–10) and Route B (B1–B7); they are not a second runtime or authority.
- Copilot, memory, Project Director, Agent Selector, and Prompt Director are transversal capabilities. Compose existing services; do not duplicate agents, queues, databases, or authorities.
- Preparation does not authorize dispatch. The exact approved SCC request digest, intent, and one-time permit govern admission. CAYU receipts are not business acceptance.

## Evidence matrix

| Capability | Existing implementation evidence | What is actually integrated | Remaining lifecycle gap |
|---|---|---|---|
| Durable memory | SCC PR #6/#7: copilot_memory.py, project_memory.py, SCCCopilotSessionService; append-only session messages and project-scoped, provenance-bearing memory. | Copilot HTTP composition creates the session service on canonical SCC SQLite. Copilot receives project-memory and Project Director stores. | No demonstrated lifecycle coordinator supplies the same approved project context and memory lineage to each lifecycle stage and OPC preparation. |
| Copilot | SCC PR #6/#7: copilot.py, copilot_http.py, authenticated session routes in api.py. | Principal-scoped sessions, bounded read-only tools, persistent history, project-scoped access checks. | No demonstrated invocation from Route A/B lifecycle transition path as coordinator. Copilot remains advisory/read-only; it cannot approve or dispatch. |
| Project Director | SCC PR #6/#7: project_director.py, objective/plan revision APIs and Copilot read-only tools. | Persistent objectives, immutable published plan revisions, ordered tasks/dependencies, Copilot access to these records. | No adapter shown resolving authoritative project/plan/task context and passing exact revision/digest into OPC preparation per stage. |
| Agent Selector | SCC-CAYU PR #1: OPC catalog and selection foundations; PR #20: GovernedAgentPreparation calls AgentNeedAnalyzer and AgentDirector.recommend_agents. | Selector output is composed with prompt preparation in PR #20. Project/request identity and team coverage are checked. | No proof the preparation seam is automatically invoked by central Route A/B lifecycle service at the designated stage. |
| Prompt Director | SCC-CAYU PR #1: AgentDirector.compile_prompt; PR #20: immutable project-scoped manifests, prompt tests, assignment bindings. | PR #20 composes prompt manifests and checks digest/identity/policy/tool references. | No proof the exact manifest is persisted in lifecycle evidence and consumed by authorized CAYU task through deployed native enqueue adapter. |

## Critical integration boundary

The current LifecycleGovernanceService.advance() in packages/opc_agents/src/opc_agents/lifecycle_service.py verifies the stage dossier and review, checks the human SCC Governance Gate decision, and persists the transition. It does not call Copilot, load project memory, resolve Project Director context, or invoke GovernedAgentPreparation.

PR #20 adds a preparation seam and an SCC-fenced admission adapter, but its PR description records two blockers:
1. Tests have been authored but not executed; no CI run is claimed.
2. The injected native enqueuer is not wired to the mounted CAYU 0.28.0 scoped resource router. Deployment must mount create_resource_router, provide SCC-backed authentication/policy resolution, and verify native task creation and deduplication.

PR #18 is documentation-only and explicitly adds no runtime code, schemas, tests, migrations, or deployments. It is normative target architecture, not implementation evidence.

## Required implementation sequence

### D1 — evidence-backed integration map
- Keep this matrix current against exact commit SHAs and PR heads.
- Record implementation, caller, persistence owner, authorization owner, tests, and deployment proof separately.
- Do not mark a capability integrated merely because its module exists or its target behavior is documented.

### D2 — one SCC-owned lifecycle context assembly path
- Resolve authenticated principal, project, approved baseline, objective, published plan revision, task, current stage, and relevant project-memory references from canonical SCC stores.
- Build a versioned, digest-bound context object. Never accept project/plan/task/principal identity from model text or an untrusted payload.
- Expose only bounded, project-scoped context to Copilot and OPC preparation.
- Preserve Copilot as read-only advisory; all writes and transitions remain explicit SCC service operations.

### D3 — lifecycle preparation composition
- Add one adapter that invokes existing AgentNeedAnalyzer and AgentDirector through GovernedAgentPreparation at the designated preparation stage.
- Require project-specific overlays and exact model-profile, policy, and tool references.
- Persist prepared manifests, assignments, test results, context digest, and source references as lifecycle evidence.
- Keep PREPARED_PENDING_SCC_APPROVAL as a hard stop. No preparation method may create an approval or enqueue a task.

### D4 — authorized CAYU admission
- Wire the injected enqueuer to the verified CAYU 0.28.0 public scoped resource router; do not access task-store internals or create a parallel queue.
- Recompute the canonical SCC request digest over the exact prompt manifest and execution bindings.
- Claim the exact SCC dispatch intent, use its fencing token, consume its exact one-time permit, and reuse its persisted idempotency key before native enqueue.
- On ambiguous submission, stop and delegate to SCC recovery/reconciliation; never blindly retry.
- Persist a receipt binding project, plan, task, snapshot/request digest, intent/authorization/permit, manifest digest, CAYU task/execution ID, and trusted worker identity.

### D5 — cross-layer acceptance tests
- Test memory and Copilot session isolation by principal and project.
- Test Project Director plan revision and task identity binding.
- Test selector output, prompt manifest integrity, missing overlays, and project/request mismatch.
- Test that preparation alone cannot dispatch.
- Test denial, wrong digest, wrong manifest, wrong intent, wrong permit, stale fencing token, and duplicate/ambiguous submission.
- Test receipt read-back and SCC reconciliation against the exact original authorization and request digest.
- Run package tests in the target Python environment and record exact commit, command, exit status, and test count. Do not use GitHub Actions as a substitute for local qualification.

## Acceptance criteria

The five capabilities may be marked integrated end-to-end only when:
1. One lifecycle request obtains context from canonical SCC stores.
2. Copilot can explain/consult that context without changing authority.
3. Project Director supplies the exact approved plan/task revision.
4. Agent Selector and Prompt Director prepare digest-bound assignments/manifests.
5. SCC explicitly approves the exact request and manifest-bound digest.
6. CAYU 0.28.0 receives the task only after the exact SCC permit is consumed.
7. The CAYU receipt is read back and independently reconciled by SCC.
8. Resulting dossier/evidence is accepted through the SCC lifecycle governance gate.

Until then, status is: components implemented in their respective layers; complete transversal lifecycle integration not yet proven.