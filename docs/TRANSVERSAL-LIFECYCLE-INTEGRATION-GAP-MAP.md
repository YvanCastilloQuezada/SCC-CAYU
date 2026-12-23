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

---

## 2026-12-23 — technical continuity audit

This section records a live GitHub review of the relevant PR heads, changed-file inventories, workflow runs, and canonical branch documents. It supersedes no historical evidence; it distinguishes current branch evidence from merged/default-branch state.

### Repository and PR state

- Canonical target repository: `YvanCastilloQuezada/SCC-CAYU`, default branch `main`.
- The native CAYU 0.28.0 worker baseline is SCC-CAYU PR #5, head `73e986415c3d2fa555e66f2df103cb8fbef5cd06`. Its PR workflow run `50536148167` completed successfully. The PR records native TaskStore/leases, abandoned-task recovery, deterministic task identity, immutable-input recovery, durable receipts, receipt-bound ArtifactStore readback and measured usage. It explicitly does not claim live GPU inference, production credentials, process-kill recovery or full SCC-to-CAYU E2E.
- SCC-CAYU PR #6 consolidates the SCC governance package over PR #5. Its workflow run `50553648469` failed in `scc_governance`; the `opc_agents` and `cayu-app` jobs passed. Failure is test collection, not an assertion failure: two copied tests import `integration.cayu.scc_task_worker`, but that module is absent from the consolidated package, producing `ModuleNotFoundError: No module named 'integration'`. Do not mask this with a broad PYTHONPATH change. Decide whether those tests belong in the CAYU worker package or whether the corresponding implementation is to be ported through a supported package boundary; preserve their coverage.
- SCC PR #13 head `e44e704366135b443ca6e7c1d0601d596a113eaa` remains open. Its latest worker-authentication, motor-binding and registry hardening tests are explicitly unexecuted; no workflow run is associated with this head. Earlier successful CI belongs to an earlier SHA and does not validate this head.
- SCC-CAYU PR #20 head `3f5bf1f962a90992609caa1a59d579217f884cd6` remains draft and has no workflow run. Its preparation/admission tests are authored but not executed.
- SCC PR #19 (QCID) head `cdcfa02f547fd52898fcecee22b24ee389b2b0fb` remains draft and has no CI run. Its tests are authored but not executed.
- SCC-CAYU PR #21 is an open documentation-only evidence map. It is not runtime implementation and is not merged.

### Capability status

| Capability | Evidence-backed state | Remaining gap |
|---|---|---|
| Memory Manager | SCC governance branch contains principal-scoped, append-only Copilot sessions/messages and project-scoped project-memory storage/search. PR #6 imports the memory modules and tests into the monorepo branch. | No demonstrated lifecycle context assembler passes the same authoritative project/memory lineage into every stage and OPC preparation. The imported suite has not passed collection yet. |
| Copilot | Persistent principal-scoped sessions, bounded tools, project context retrieval and Project Director read-only access exist in the governance code. | It is not invoked as the coordinator by the central Route A/B lifecycle transition path. Keep it advisory; do not grant approval or dispatch authority. |
| Project Director | Persistent project objectives/plans/tasks and plan revision APIs exist in the SCC source and are included in PR #6's imported package. | The lifecycle adapter does not resolve the exact published plan revision/task/digest and supply it to preparation. The project-direction architecture document is explicitly a target/assessment, not proof of full integration. |
| Agent Selector | PR #20 composes existing `AgentNeedAnalyzer` and `AgentDirector.recommend_agents` through `GovernedAgentPreparation`. | The preparation seam is not called by the central lifecycle service; PR #20 tests have not run. |
| Prompt Director | PR #20 compiles project-scoped manifests, verifies them and binds agent, model profile, policy and tool references. | The exact manifest is not yet proven persisted as lifecycle evidence and consumed through the deployed CAYU 0.28.0 native enqueuer. |
| Nueve etapas | The approved conceptual nine-stage sequence remains a project requirement. | The code inspected in `LifecycleGovernanceService` validates Route A stages 1–10 and Route B stages 1–7, verifies dossier/review and records SCC-approved transitions. It does not invoke the five transversal capabilities. The Project Direction document on PR #18 describes a different 10-step continuous loop (Intake through Delivery/Evolution) and labels it target design. Do not conflate these models or mark the nine-stage runtime path complete. |
| SCC Governance | PR #13 contains authorization, dispatch intents, fencing, workload identity, motor binding/registry foundations, reconciliation and atomic budget settlement. | Current head tests are unexecuted; production credential resolver/bootstrap and host deployment are not proven. PR #6 monorepo consolidation is blocked by the governance test-collection failure. |
| CAYU 0.28.0 | PR #5 native worker baseline passes its recorded GitHub PR CI. It owns TaskStore, workers, leases, workflow execution, abandoned-task recovery and ArtifactStore. | No full live SCC↔CAYU deployment acceptance, process-kill recovery, measured dual-GPU inference and final budget settlement evidence. |
| QCID | SCC PR #19 adds `quality_director.py`: append-only assessments/findings/verifications/mitigations/improvement proposals, artifact-digest binding, independent reviewer separation and project-bound read-only Copilot gate tool. | Tests unexecuted; no CI; not yet imported into SCC-CAYU PR #6 governance package or connected to each lifecycle stage. QCID emits evidence/recommendations only; it cannot authorize, deploy or accept. |
| Memory Feedback | Existing session append-only storage and project-memory add/search/ingestion primitives are present. | No dedicated feedback/learning service or verified closed loop was found that turns accepted/rejected outcomes and QCID findings into reviewed, provenance-bearing memory updates. Do not infer this from message persistence. |

### Lifecycle and dispatch findings

1. `LifecycleGovernanceService.advance()` is a transition gate, not the transversal orchestrator. It verifies stage dossier/review, checks the human SCC governance decision and persists the transition. It does not assemble Copilot/Memory/Project Director context or invoke `GovernedAgentPreparation`.
2. PR #20's `SCCGovernedCayuAdmission` correctly checks the canonical request digest, exact manifest, project/plan/task/motor scope, fencing token, exact permit consumption and persisted idempotency key before invoking an injected native enqueuer. However, its own PR description says the enqueuer is not wired to the mounted CAYU 0.28.0 scoped resource router. An ambiguous submission deliberately stops and leaves recovery to SCC; that recovery contract still needs to be connected and proven on this path.
3. PR #5 is the stronger tested CAYU-native worker baseline. Consolidation should adapt the selector/prompt-manifest seam to this one native worker/dispatch path, not create a second queue or a parallel admission implementation.
4. Receipt acceptance must bind at minimum: project, plan, task, approved Snapshot/request digest, authorization/intent/permit, manifest digest, CAYU task/execution ID, trusted worker identity, artifact references and measured usage. Runtime receipt is not business acceptance.
5. PR #6 CI failure is precisely scoped to two tests importing a missing legacy `integration.cayu` package. Resolve the package ownership and test placement without dropping those tests or creating a second worker implementation.

### CAYU 0.27.0 quarantine exception

The default `main` README pins CAYU 0.28.0, and PR #5 is the 0.28.0 native-worker path. However, the open SCC-CAYU PR #7 changed-file inventory still contains a large `vendor/cayu/0.27.0/` tree; SCC PR #19's branch also contains `vendor/cayu/0.27.0/`. These are open historical branches, not proof that 0.27.0 is the selected runtime, but they contradict a claim that every active PR/reference has been purged. Keep them out of the consolidation path and quarantine/close/archive only after preserving their unique changes and confirming no dependency. Do not merge either branch into the canonical line.

### Consolidation sequence — next executable work

- **D1 — complete:** preserve this evidence map and update it only when relevant PR heads or test results change.
- **D2 — next:** implement one SCC-owned lifecycle context assembler. It must resolve trusted principal, project, approved baseline, published plan revision, task, stage and project-memory references from canonical SCC stores; produce a versioned digest-bound context. No model-supplied identity.
- **D3:** connect the existing Agent Selector + Prompt Director preparation seam at the designated preparation boundary; persist context digest, assignments, exact prompt manifests and prompt-test evidence as the lifecycle dossier. Preserve `PREPARED_PENDING_SCC_APPROVAL`.
- **D4:** adapt that prepared work to the single PR #5 CAYU-native worker path. Consume the exact SCC authorization/permit before native enqueue; preserve idempotency and deterministic task identity; connect lost-ack recovery to the same intent/task identity; read back the durable CAYU receipt and artifacts.
- **D5:** run the focused imported governance suite after resolving the two collection imports, then targeted cross-layer tests for context isolation, exact plan revision, manifest/digest tampering, denied permit, duplicate/ambiguous submission, stale fencing, receipt readback, reconciliation, budget settlement and human acceptance.
- Integrate QCID as a read-only quality-evidence gate and Memory Feedback as an explicit reviewed memory-write path only after their ownership and evidence contracts are included in the monorepo. Do not let either grant authority.
- Keep productive execution disabled until the exact branch heads pass target-environment tests and the controlled host E2E acceptance gates. Do not merge PRs or delete branches as part of this audit.



---

## 2026-12-23 — consolidation execution update

### PR #6: SCC governance package test ownership and CI repair

The first consolidation CI failure was caused by two tests under `packages/scc_governance/tests` importing the legacy path `integration.cayu.scc_task_worker`, which was not part of the package. The worker is a CAYU-native task handler and its tests belong with the CAYU application.

Changes committed to PR #6 branch `architecture/scc-governance-consolidation-20261219`:
- Moved the handler to `cayu-app/operations/scc_task_worker.py`.
- Moved its two tests to `cayu-app/tests/` and updated imports.
- Removed the misplaced copies from the SCC governance test package.
- Replaced the implicit `/home/arki/SCC/var/cayu/cayu.sqlite3` fallback with a required explicit `CAYU_DB_PATH`. This prevents CI and production from silently writing to an unrelated developer-specific path.
- Isolated result-store paths in tests using temporary databases.
- Corrected the budget reconciliation test to provide the required worker identity and fencing token.

**Verified CI:** PR #6 head `08859d2efd90e7daab3ff2a73775c257fdc180c5`, workflow run `51262844341`, all three jobs PASS:
- `opc_agents`: success
- `cayu-app`: success, including `cayu check`, pytest and CAYU 0.28.0 ArtifactStore adapter tests
- `scc_governance`: success, 429 tests passed in the prior detailed run (415 passed before the final import correction; final green run is authoritative)

PR #6 remains open and unmerged; its base integration PR #5 remains a dependency.

### D2: trusted lifecycle context assembler

Created stacked draft PR #22, based on PR #6:
- `packages/scc_governance/src/scc_core/lifecycle_context.py`
- `packages/scc_governance/tests/test_lifecycle_context.py`

The assembler resolves project, active objective, exact immutable published plan revision, task membership, project memory with provenance, and optional Copilot history scoped to authenticated principal and project. It emits a canonical SHA-256 context digest. It rejects cross-project references, unpublished plans, tasks outside the selected revision, foreign Copilot sessions and noncanonical lifecycle stage identifiers.

It is intentionally read-only: it does not create memories, select agents, authorize, dispatch or start workers. The authenticated principal must be supplied by the trusted API identity resolver, never by model content.

PR #22 CI run `51263096450`:
- `opc_agents`: PASS
- `scc_governance`: PASS
- `cayu-app`: `cayu check` PASS; full pytest was still running at the time of this update, so the PR is not yet declared green.

Next: wait for PR #22's complete CI result, then connect this assembler to the existing lifecycle preparation boundary. Do not merge the stacked PR until the full chain passes.
