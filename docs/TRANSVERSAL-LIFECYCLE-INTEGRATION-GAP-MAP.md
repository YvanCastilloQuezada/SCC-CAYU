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



## 2026-12-23 — D2 CI closure and D3 interface verification

### D2 authoritative result

PR #22 head `3116efe10ff57af1f14950d8a637ddfa437d1a25` completed workflow run `51263096450` with conclusion `success`. This supersedes the earlier provisional CI note above: all workflow jobs for this head completed successfully. PR #22 remains open/draft and stacked on PR #6; it is not merged.

### D3 inspection — do not wire by structural guess

A fresh source inspection compared:
- D2 `LifecycleContextAssembler` and `AssembledLifecycleContext` on PR #22.
- PR #20 `GovernedAgentPreparation`, `PreparedAgentWork`, `AgentIntake`, and the existing OPC `ProjectContext` / `AgentDirector` contract.

The two interfaces are not yet directly compatible:

1. D2 emits authoritative `principal_id`, `request_id`, `stage_id`, project/objective/plan-revision/task records, project memory, optional Copilot history and `context_digest`.
2. PR #20 preparation accepts a separately constructed `AgentIntake` and OPC `ProjectContext`. The latter has no field for D2's `context_digest`, exact plan revision, task identity, principal, or canonical lifecycle stage.
3. `AgentDirector.compile_prompt()` currently derives its assignment context digest from `asdict(ProjectContext)`; it does not prove that the D2 context digest was consumed. Passing D2 data as free-form prompt text or `authoritative_sources` would not establish a typed integrity binding.
4. PR #20 is based on `integration/scc-cayu-workload-identity-20261220`, while PR #22 is based on PR #6's `architecture/scc-governance-consolidation-20261219`. PR #20's new preparation module is therefore not present in PR #22's head. A direct import from D2 into PR #20 or vice versa would either fail or silently depend on an unmerged branch.
5. The inspected D2 assembler is read-only, which is correct. No lifecycle evidence persistence adapter has yet been proven to store the prepared assignments/manifests alongside the exact D2 digest.

### D3 implementation contract

D3 must be implemented as one explicit typed adapter, after the dependency branches are reconciled. It must:

- Accept only an `AssembledLifecycleContext` produced by the SCC assembler and a trusted, separately validated preparation request.
- Derive `AgentIntake` and OPC `ProjectContext` from that object through a deterministic mapper; never accept project, plan, task, stage or principal identifiers from model-generated content.
- Carry the exact D2 `context_digest` as a first-class field through preparation, every assignment and every prompt-manifest evidence record. Do not substitute a second digest of a lossy OPC projection.
- Bind exact `plan_id`, `revision`, `task_id`, `request_id`, `stage_id`, `principal_id`, policy/model/tool references and source-memory provenance to the preparation evidence.
- Persist an immutable, versioned preparation record and its digest using the canonical SCC evidence/dossier store; if that store contract is not yet established, stop at a pure tested adapter rather than inventing a second database.
- End only at `PREPARED_PENDING_SCC_APPROVAL`. No authorization, permit consumption, CAYU enqueue, worker start or lifecycle advancement is allowed in D3.
- Reject changed context digest, stale plan revision, cross-project/session context, missing agent overlays, failed prompt tests and manifest tampering.
- Include tests proving the same D2 digest reaches selector and prompt compilation and that preparation cannot authorize or enqueue.

### Branch and evidence discipline

- Do not merge PR #20 or copy its files blindly into the PR #22 line. First reconcile its base/dependency chain so one canonical OPC implementation remains.
- Keep PR #6 -> PR #22 as the governance/context dependency chain until the PR #20 base relationship is resolved.
- Record every implementation commit, exact head SHA, workflow run, test command/count and remaining gap in this map. A green CI run is branch-specific evidence, not production qualification.
- No PR merge, productive execution enablement, or branch deletion is authorized by this work.


## 2026-12-23 — D3-A lifecycle preparation binding opened for CI

### Branch reconciliation

A GitHub compare of PR #20 and PR #22 confirms divergent histories:
- PR #20: 66 commits ahead of the shared merge base.
- PR #22: 111 commits ahead of the shared merge base.
- Status: `diverged`.

A wholesale merge would introduce unrelated changes. PR #23 is therefore stacked on PR #22 and ports only the existing `GovernedAgentPreparation` seam from PR #20.

### PR #23

- PR: https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/23
- Branch: `feat/d3-lifecycle-preparation-binding-20261223`
- Initial head: `44d5a8ce2504984327fabed3627f0a75d712f0e3`
- Base: PR #22 branch `feat/scc-lifecycle-context-assembler-20261223`
- State: open, draft, unmerged.

Implementation is described in `docs/D3-LIFECYCLE-PREPARATION-BINDING.md` on the PR #23 branch.

### CI evidence observed so far

Workflow run `51264958041` on PR #23:
- `opc_agents`: SUCCESS — 255 passed, 1 skipped (Python 3.14.8).
- `scc_governance`: SUCCESS.
- `cayu-app`: still running at last inspection; `cayu check` passed and the full CAYU pytest stage was in progress. Do not mark the complete workflow green until the run concludes.

The OPC suite includes the new lifecycle-preparation tests. The tests assert the same authoritative D2 digest is consumed by AgentDirector selection and prompt compilation, reject tampered context and cross-project scope, and keep the result pending SCC approval without authorization or dispatch.

### Current D3 boundary

D3-A now joins the authoritative SCC context to the existing OPC selector/prompt preparation path and emits an immutable digest-protected evidence envelope. It does not yet persist that envelope to the canonical SCC dossier/evidence store. Persistence/read-back is the next D3 task; do not create a parallel evidence database.

No PR merge or productive execution enablement has occurred.


### PR #23 — final CI result (2026-12-23)

The complete workflow run `51264958041` on head `44d5a8ce2504984327fabed3627f0a75d712f0e3` concluded `success`. All three jobs passed:

- `opc_agents`: **255 passed, 1 skipped** (Python 3.14.8). This includes the new lifecycle preparation binding tests.
- `scc_governance`: **438 passed, 1 skipped, 31 subtests passed** (Python 3.14.8).
- `cayu-app`: **45 passed, 1 warning**; `cayu check --fail-on warning --json` passed; CAYU 0.28.0 OPC ArtifactStore adapter tests: **4 passed**.

The warning is a Starlette TestClient/httpx deprecation warning; it did not fail the test suite. The workflow also emitted Node.js 20 deprecation notices for GitHub Actions dependencies; these are toolchain maintenance notices, not test failures.

PR #23 remains open and draft. Its base is PR #22's feature branch. CI green qualifies the branch's automated tests; it does not prove persistence of the lifecycle preparation evidence envelope, controlled-host integration, GPU execution, or production acceptance.


## 2026-12-23 — D3-B canonical preparation evidence persistence

PR #23 was extended to persist preparation evidence through SCC's existing canonical `SQLiteStore.audit_events` table. No second database or parallel evidence store was created.

### Changes on PR #23 branch

- `LifecyclePreparationEvidence` now has a deterministic `preparation_id` derived from the complete prepared evidence envelope (including selected agents, prompt manifest digests, context digest and policy/model/tool references). A changed preparation result receives a different ID.
- `SQLiteStore.record_lifecycle_preparation()` validates the envelope digest and required scope, requires stage `PREPARACION_ENCARGO`, and rejects any readiness other than `PREPARED_PENDING_SCC_APPROVAL` or any record that does not require SCC approval.
- Persistence is append-only in the existing SCC `audit_events` stream, with a transactionally protected idempotency check. Replaying identical evidence returns the existing event; rebinding the same preparation ID to different evidence raises a conflict.
- `SQLiteStore.get_lifecycle_preparation()` reads back the canonical event and independently verifies the evidence digest and preparation identity.
- Added tests for exact read-back, idempotent replay, conflict on rebinding, rejection of authorization/incorrect lifecycle stage, and tamper detection.
- The OPC preparation adapter is now restricted to the canonical `PREPARACION_ENCARGO` stage.

### Qualification

The previous PR #23 workflow run `51264958041` passed all three jobs before D3-B persistence was added:
- OPC: 255 passed, 1 skipped.
- SCC governance: 438 passed, 1 skipped, 31 subtests passed.
- CAYU app: 45 passed, 1 warning; CAYU check passed; ArtifactStore adapter 4 passed.

The D3-B commits have since advanced the branch, so the earlier green run does **not** qualify the new persistence changes. Record a new completed CI run before calling D3-B qualified.


### D3-B final evidence — CI green

The latest PR #23 implementation head before the documentation-only follow-up is `0e0a5c6d295174353de7d552af94e9e913a636f0`. Workflow run `51265772579` completed with conclusion `success`:

- OPC agents: **255 passed, 1 skipped**.
- SCC governance: **444 passed, 1 skipped, 31 subtests passed**.
- CAYU app: **45 passed, 1 warning**.
- CAYU check: PASS.
- CAYU 0.28.0 OPC ArtifactStore adapter: **4 passed**.

The first D3-B CI attempt exposed a type-validation defect: `plan_revision` is an integer, but the first store validator incorrectly treated it as a non-empty string. The failure was corrected by validating the integer with its own typed contract. The final successful run above includes that correction and the added hardening/tests.

Canonical persistence uses the existing SCC `SQLiteStore.audit_events` table. The store verifies the complete evidence digest, deterministic preparation ID, aligned manifest/assignment/test collections, exact `PREPARACION_ENCARGO` stage and mandatory `PREPARED_PENDING_SCC_APPROVAL` state. It supports idempotent exact replay and verified read-back; no new database was created.

A final documentation-only commit was then added to PR #23:
- `2f3cc902524ad5684022637d1d316be5e03a991b` — D3-B design and CI qualification record.

Because that commit changes documentation only, the recorded green run validates the immediately preceding implementation head. If code changes again, require a new CI run for that code head.


### PR #23 documentation follow-up and D3-C boundary

PR #23's documentation-only follow-up head `2f3cc902524ad5684022637d1d316be5e03a991b` also completed workflow `51265931152` with conclusion `success`. It reran the full three-job suite after the documentation update.

A targeted source inspection of `packages/scc_governance/src/scc_core/api.py` and `packages/opc_agents/src/opc_agents/lifecycle_service.py` confirms the remaining integration gap:
- `create_app()` constructs the Project Director store and routes Copilot and execution-dispatch requests.
- It does not instantiate or invoke `LifecycleContextAssembler`.
- It does not invoke `prepare_lifecycle_work` or persist the resulting preparation evidence from the API lifecycle path.
- `LifecycleGovernanceService` exists, but no call site was found in the SCC API or OPC service inspected.

Therefore, D3-A/D3-B are implemented and test-qualified as composable contracts and persistence primitives, but the production lifecycle request path still does not orchestrate them. **D3-C is the next task:** add a trusted API/application-service boundary that obtains principal identity only from `principal_resolver`, assembles the exact SCC context, maps it to the existing OPC typed contracts, invokes preparation, persists the evidence through the canonical store, and returns only the preparation reference/digest. It must not authorize or dispatch. Add endpoint-level tests for missing identity, foreign principal/session, stale plan revision, context tampering, duplicate request, persisted read-back and absence of CAYU enqueue side effects.

Do not create a new API identity mechanism, parallel lifecycle orchestrator, database or queue. Reuse the existing SCC API principal resolver, context assembler, OPC preparation adapter and SCC SQLiteStore.


## 2026-12-23 — D3-C authenticated API and adapter composition

PR #23 now contains D3-C:
- SCC WSGI endpoint `POST /v1/lifecycle/preparations`, gated by trusted `principal_resolver` and `lifecycle:prepare`.
- Exact canonical context assembly from SCC project, Project Director, project memory and principal-scoped Copilot memory.
- Server-side adapter port with strict scope checks, preparation-stage-only gate, post-adapter context digest revalidation, and canonical evidence persistence/read-back.
- Principal/request idempotency: exact replay returns the original record without rerunning OPC; changed context under the same request ID conflicts.
- Existing `copilot_http.py` composition factories forward the optional adapter. OPC exports `build_lifecycle_preparation_adapter()` and typed `LifecyclePreparationInputs`; it delegates to the already existing AgentNeedAnalyzer, AgentDirector and Prompt Director.
- No new selector, prompt director, DB, queue, authorization, CAYU task or worker was introduced.

CI run `51267494769`, implementation head `a9ed96f0832eaa00d714af68e552349837bb94a3`: OPC **259 passed, 1 skipped**; SCC **451 passed, 1 skipped, 31 subtests**; CAYU app **45 passed, 1 warning**; ArtifactStore adapter **4 passed**; CAYU check passed.

The only CAYU warning is the existing Starlette TestClient/httpx deprecation warning. The final PR #23 head after qualification contains documentation-only follow-up.

**Remaining non-negotiable gate:** no deployment-specific trusted provider has yet been configured to populate `LifecyclePreparationInputs` from authoritative project/domain, overlay, model-profile, policy and tools sources. SCC project records do not establish all OPC classification fields. Do not infer them from memory or model output. D3-C code is test-qualified, but production preparation is not enabled. Next: implement/configure the real provider from verified sources and run the endpoint against the target SCC DB; only then proceed to authorization/dispatch/receipt E2E.


### D3-C final regression CI — 2026-12-23

Latest complete workflow: `51267860357`, head `2e4f502836676567921c020fdd6fc0df5d48b8c4`, all jobs SUCCESS:
- OPC Agents: **259 passed, 1 skipped**.
- SCC Governance: **453 passed, 1 skipped, 31 subtests passed**.
- CAYU app: **45 passed, 1 warning**.
- CAYU 0.28.0 ArtifactStore: **4 passed**.
- CAYU check: PASS.

This run includes least-privilege denial for principals without `lifecycle:prepare` and stale-context rejection when the same request ID is replayed after project memory changes. Exact retries with unchanged context return the original evidence without re-running OPC.


Final D3-C regression additions on the qualified run:
- An authenticated principal with no `lifecycle:prepare` permission is rejected before the adapter runs.
- If project memory changes after a successful preparation, replaying the same `request_id` returns a conflict and does not rerun OPC. A new context requires a new request ID.
- Latest D3-C docs-only follow-up: `e2faecca8fde989c2415316499288d3a9b8669af` (commit ledger and final regression evidence in PR #23).


## D3-D — authoritative project profile (discovery and contract)

The canonical SCC project model has only ID/name/description/status/created_at. Project Director holds objectives, plans and tasks but no OPC classification. OPC requires domain, software kind, product typology, industry, jurisdiction, project phase, objectives, typed intake, per-agent overlays and explicit model/policy/tools refs. Catalog keyword matches cannot be treated as approved classification.

No profile approval path was identified in the inspected SCC API/service. `lifecycle:prepare` is not approval authority. Added `docs/D3-D-AUTHORITATIVE-PROJECT-PROFILE-CONTRACT.md` in PR #23 to define versioned, provenance-bound project profiles and a separately approved preparation bundle, with fail-closed resolver rules and acceptance tests.

**Status:** design contract only. Do not configure an invented provider or infer fields from free text. Next dependency is verification/reuse of SCC's canonical approval/decision contract before implementing the profile store or provider. Production preparation and dispatch remain disabled.


## 2026-12-23 — D3-D SCC approval-authority audit

The SCC governance package was recursively inventoried at PR #23 head `dcb5c959678137e0a3119851f77f489b90e404f0`, including all paths under `packages/scc_governance/src/scc_core/` and its tests. Targeted inspection covered identity/API/service, execution governance and policy, operation authority, recovery approvals, opportunity policy, Project Director, project memory and contradiction review.

**Finding:** no general-purpose SCC business decision/approval service or authenticated approval command was found in that package. Existing approval-like mechanisms are resource-specific:
- execution authorizations bind project + published plan + task + principal + request digest + execution limits/expiry;
- recovery approvals bind exact eligible recovery intent IDs and a recovery-plan digest, with single-use consumption;
- project-memory contradiction review records human evaluation labels, not business decisions;
- plan publication is a lifecycle state transition, not an authenticated approval;
- the API's `principal_resolver` is host-injected and `AuthenticatedPrincipal` is a validated DTO; the package does not define the canonical issuer/role-to-permission mapping or a dedicated profile/bundle approval permission.

These mechanisms must not be repurposed for project profile or preparation bundle approval. The exact evidence and exclusions are documented in PR #23:
`docs/D3-D-SCC-DECISION-APPROVAL-AUDIT.md`.

**Next gate:** establish the trusted identity issuer and least-privilege approval permission contract, then implement one narrow SCC-owned, append-only, resource-scoped decision capability in the existing canonical SCC database. It must bind exact resource type, revision and digest; distinguish `project_profile_revision` from `preparation_bundle_revision`; and never grant preparation or execution authority. No second policy engine, database, identity system or audit subsystem. Profile/provider implementation remains blocked until this gate and its tests pass.

### D3-D follow-up — deployment identity trust root

Inspection of docs/SECURITY.md, docs/governance/SCC_HTTP_API.md, .env.example, compose.yaml, deploy files and scc_core/identity.py confirms that SCC-CAYU defines AuthenticatedPrincipal but does not ship/configure the trusted user identity verifier or claim-to-permission grant mapping. principal_resolver is a deployment-injected callback, explicitly not an identity provider. The shared SCC bearer token is service-to-service authentication only.

**Blocker:** no profile/bundle approval API may be enabled until a trusted issuer/verifier, accepted audience and cryptographic validation, key rotation/expiry checks, allow-listed permission mapping, human-vs-service separation and project/resource scope are configured and tested. Never derive approver identity or permissions from request JSON or unverified headers. See PR #23 docs/D3-D-SCC-DECISION-APPROVAL-AUDIT.md section 7.