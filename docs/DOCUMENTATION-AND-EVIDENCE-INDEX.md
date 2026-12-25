# Documentation and evidence index — SCC / SCC-CAYU

**Cut-off:** 2026-12-21  
**Purpose:** persistent navigation and status ledger. Read this index before repeating repository searches or audits.  
**Repositories:** [SCC-CAYU](https://github.com/YvanCastilloQuezada/SCC-CAYU) and [SCC](https://github.com/YvanCastilloQuezada/SCC).  
**This document is a repository snapshot, not a claim that open PRs are merged or deployed.**

## 1. Read this first

1. Confirm the exact repository, branch and commit under review.
2. Read this index and the linked source-of-truth document for the topic.
3. Compare current PR/branch state with the snapshot below. Do not re-audit files merely because a new chat starts.
4. Re-open source files only when their blob SHA, owning branch, API contract or implementation status changed, or when a missing acceptance proof is specifically required.
5. Update this index whenever a document is created, superseded, corrected, merged or found stale.

### Evidence labels

- **MAIN-VERIFIED:** source or documentation inspected on the repository's default branch.
- **PR-VERIFIED:** file/patch or PR metadata inspected on an open pull request; not part of main until merged.
- **CI-VERIFIED:** workflow run and job results independently retrieved for the stated commit/run.
- **SOURCE-INSPECTED:** code was read; behavior not executed.
- **PROPOSED:** design/contract only.
- **HOST-PENDING:** requires validation on the user's actual host or GPU environment.
- **STALE-SNAPSHOT:** accurate only for an earlier branch/commit or contradicted by later evidence.

A file's existence is not proof of deployment, successful execution or production acceptance. A test file is not a passing test result.

## 2. Current repository and PR state

### SCC-CAYU

Default branch: `main`. Inspected baseline at commit `2b58819f5821e6aaf5feea1ad78a2bb3b5884385`.

| PR | Branch relationship | Current GitHub state | Scope / evidence |
|---|---|---|---|
| [#1](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1) | `feature/opc-agent-catalog-v1 → main` | Open, not merged, GitHub reports not mergeable | Large OPC catalog, agent lifecycle, Route A/B, committee, CAYU native opportunity gateway/worker, five-agent workflow and dual-GPU configuration. |
| [#17](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/17) | `docs/strategic-foundation-operating-model-20261221 → main` | Open, draft, mergeable | Strategic vision, product portfolio, operating/runtime strategy, capability ecosystem, maturity levels, risks and strategic roadmap. Distinct strategic layer; not a duplicate of the technical handoff. |
| [#18](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/18) | `docs/project-direction-and-memory-architecture-20261221 → main` | Open, draft, mergeable | Canonical continuity handoff, evidence index, architecture, Project Director, memory, Copilot and governed request-to-delivery protocol. |
| [#19](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/19) | `feat/agent-components-lab-inventory → main` | Open, ready for review, mergeable | AGENT-COMPONENTS-LAB inventory, three logical agent roles, prompt templates, evaluation workflow and CAYU 0.28.0 native integration contract. Runtime registration and E2E execution are explicitly pending.

PR #1 is **not** on main. Its head branch is `feature/opc-agent-catalog-v1`; base is `main`. Do not merge it solely because its CI is green: GitHub currently reports it as not mergeable, and host-level GPU/E2E acceptance remains separate.

### SCC

Default branch: `main`. The main README still describes SCC as an autonomous software engineering platform with SCC-owned execution runtime, agent factory, model gateway, planning engine and code factory. That is a legacy architectural description and conflicts with the later SCC/CAYU separation. Do not treat it as current architecture.

The active work is a stacked PR chain; review the base/head relationship before interpreting any PR in isolation:

| PR | Head → base | Current state | Subject |
|---|---|---|---|
| [#5](https://github.com/YvanCastilloQuezada/SCC/pull/5) | docs architecture branch (base main) | Open, mergeable | Master architecture, runtime contract, domain model, acceptance scenarios; records Cayu 0.27.0. |
| [#7](https://github.com/YvanCastilloQuezada/SCC/pull/7) | `feat/copilot-http-integration-hardening → feat/f1-scc-core-foundation` | Open, mergeable | SCC Copilot HTTP/session/memory, CAYU IPC and dual-GPU workflow, model registry and extensive project memory. |
| [#13](https://github.com/YvanCastilloQuezada/SCC/pull/13) | `integration/scc-cayu-governance-read-api-20261219 → feat/copilot-http-integration-hardening` | Open, mergeable | Authenticated authorization and fenced dispatch-intent APIs, CAYU evidence transport, budget settlement and reconciliation worker. |
| [#15](https://github.com/YvanCastilloQuezada/SCC/pull/15) | `fix/scc-authenticated-workload-verifier-20261220 → integration/scc-cayu-governance-read-api-20261219` | Open, mergeable | Short-lived HMAC-signed workload credentials and server-side identity binding. |
| [#16](https://github.com/YvanCastilloQuezada/SCC/pull/16) | stacked on #15 | Open, mergeable | Negative route-level tests for missing signed workload credentials; PR description says tests not yet executed. |
| [#17](https://github.com/YvanCastilloQuezada/SCC/pull/17) | `feat/scc-federated-trust-and-usage-attribution-20261220 → fix/scc-authenticated-workload-verifier-20261220` | Open, mergeable | Federated peer trust registry and budget attribution projection; PR description says new tests not yet executed. |
| [#9](https://github.com/YvanCastilloQuezada/SCC/pull/9) | OPC governance branch | Open, mergeable | Single-owner OPC identity, agent mandates and approvals; authentication limitation remains. |
| [#14](https://github.com/YvanCastilloQuezada/SCC/pull/14) | branch not fully reconciled in this snapshot | Open, not mergeable | Governed dispatch API/threading fix; inspect overlap with #13 before further work. |

Other open SCC PRs (#1, #3, #4, #6, #8, #10, #12) were discovered but are not fully reviewed in this snapshot. PR #10 and #8 are closed. Re-check current states before using this table as a live status.

## 3. Verified CI evidence

### SCC-CAYU PR #1

Workflow run: [50472927251](https://github.com/YvanCastilloQuezada/SCC-CAYU/actions/runs/50472927251).

The run's jobs were independently fetched and both returned `completed / success`:

- `opc_agents`: dependency sync and test step completed successfully.
- `cayu-app`: dependency sync, `cayu check`, pytest and OPC ArtifactStore adapter tests completed successfully.

PR #1 describes the run as covering the five-agent/opportunity integration and mocked GPU model preflight/IPC health contracts. This is CI evidence for that workflow run only. It does not prove real RTX 3060/A400 inference, local server availability, model quality, throughput, exact live token metering, process-kill recovery or production deployment.

The workflow run is associated in the PR description with commit `00f77a6bb43f004c7650bd717055a9f02d26881e`, a documentation commit on the PR #1 branch. The run's two jobs were independently confirmed successful. Subsequent documentation-only corrections were committed after that run to `packages/opc_agents/README.md` and `packages/opc_agents/AGENT_LIFECYCLE.md`; those newer commits have not been covered by this run. A fresh CI run is required before merge. Do not attribute the older run to later branch heads.

### SCC PR validation claims

PR #7 reports 64 passing tests on commit `c4df991d827d78c5c803f66865e2629d031c8f80`, plus the CAYU CI jobs described above. PR #13 reports earlier successful runs `50538154931` and `50538160144` on commit `228a9d3155cb0841551dd15b3494f295f4934890`, but explicitly says newer authentication/motor-binding tests were not yet executed. PR #15, #16 and #17 describe tests added but not yet executed. These are PR-description claims unless their run/job evidence is independently retrieved.

## 4. Canonical topic documents

### SCC-CAYU repository

| Topic | Canonical document | State |
|---|---|---|
| Cross-session continuity / first-read entry point | `MASTER-PROJECT-HANDOFF.md` | PR-VERIFIED on PR #18; canonical handoff dossier |
| Documentation navigation and evidence status | `docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md` | PR-VERIFIED on PR #18; update when branch/PR/evidence changes |
| Strategic vision, portfolio, runtime/capability strategy and strategic roadmap | `docs/strategy/README.md` and linked topic documents | PR-VERIFIED on PR #17; unique strategic material, not superseded by the technical handoff |
| Overall architecture and boundaries | `ARCHITECTURE.md` | MAIN-VERIFIED; extended on PR #18 |\n| Software-company operating model / AI Software Factory | `docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md` | PR-VERIFIED on PR #18; normative target design, not implementation evidence |
| Project Director, lifecycle and durable memory | `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md` | PR-VERIFIED; includes six-capability lifecycle matrix; target design, not E2E implemented |
| SCC/CAYU logical contract | `docs/SCC-CAYU-INTEGRATION-CONTRACT.md` | MAIN-VERIFIED proposed contract; implementation candidates now documented separately |
| CAYU 0.28.0 public API mapping | `docs/CAYU-0.28.0-SCC-INTERFACE-MAPPING.md` | MAIN-VERIFIED upstream source mapping; not a mapping of every PR #1 IPC operation |
| OPC agents and lifecycles | `packages/opc_agents/README.md`, `AGENT_DIRECTOR.md`, `AGENT_LIFECYCLE.md` | PR-VERIFIED in PR #1 |
| Route A stages | `docs/STAGE_01_PRELIMINARY_STUDY.md` through `docs/ROUTE_A_STAGES_05_10.md` | PR-VERIFIED in PR #1 |
| Route B existing product | `docs/ROUTE_B_EXISTING_PRODUCT.md` | PR-VERIFIED in PR #1 |
| Opportunity runtime and worker | `docs/SCC_CAYU_OPPORTUNITY_WORKER.md`, `docs/DUAL_GPU_OPPORTUNITY_RUNBOOK.md` | PR-VERIFIED in PR #1 |
| Security/deployment | `docs/SECURITY.md` | MAIN-VERIFIED generic deployment checklist; update with IPC trust boundary before production |

### SCC repository

| Topic | Canonical document | State |
|---|---|---|
| Master architecture | `docs/SCC_MASTER_ARCHITECTURE.md` | PR-VERIFIED in PR #7 ancestry; target architecture, not production proof |
| Runtime adapter contract | `docs/SCC_RUNTIME_ADAPTER_CONTRACT.md` | PR-VERIFIED older 0.27.0/HTTP snapshot; stale for current CAYU 0.28.0 IPC path unless explicitly retained as historical adapter design |
| Canonical domain model | `docs/SCC_DOMAIN_DATA_MODEL.md` | PR-VERIFIED logical model; compare against current SQLite schemas before treating as physical truth |
| Acceptance scenarios | `docs/SCC_ACCEPTANCE_SCENARIOS.md` | PR-VERIFIED design scenarios; verify which tests/flows now exist |
| Copilot | `docs/SCC_COPILOT.md` | PR-VERIFIED in PR #7; inspect current API and tests before further changes |
| HTTP API | `docs/SCC_HTTP_API.md` | PR-VERIFIED, subsequently extended by PR #13/#15; latest auth contract is stacked, not main |
| Project memory and lineage | `docs/PROJECT_MEMORY_ACCEPTANCE_LINEAGE.md` | PR-VERIFIED in PR #7; contains source/lineage/contradiction model |
| CAYU integration runbook | `docs/SCC_CAYU_INTEGRATION_RUNBOOK.md` | PR-VERIFIED in PR #7; review for 0.27 vs 0.28 and HTTP vs IPC drift |
| Federated trust | `docs/FEDERATED_TRUST_AND_RUFLO_ADOPTION.md` | PR-VERIFIED in PR #17; tests not executed per PR description |

## 5. Known stale or contradictory documentation

1. **SCC main README:** describes SCC as owning an independent execution runtime, agent factory, model gateway, planning engine, code factory and browser/desktop agents. This predates the adopted CAYU-as-runtime boundary. It needs a documentation-only correction on an SCC branch after the stacked architecture PR ancestry is reconciled.
2. **SCC-CAYU main README:** says SCC integration is future/not implemented. This remains true for main, but is incomplete as a project status statement because PR #1 now contains a substantial, CI-tested integration candidate. Add a clear main-vs-PR distinction; do not mark it deployed.
3. **SCC-CAYU integration contract and interface mapping:** the original proposed contract and HTTP resource-router mapping are logical/upstream 0.28.0 references. PR #1 adds a different local Unix IPC opportunity path. Preserve both as distinct integration mechanisms and explicitly mark which has code, which is mounted, and which is not production qualified.
4. **SCC Runtime Adapter Contract and compatibility matrix:** older docs describe CAYU 0.27.0 and HTTP task routes. They are not automatically invalid, but must be labeled as historical/alternative until compared with current SCC PR #7/#13 and CAYU 0.28.0 PR #1.
5. **SCC PR #7 vendored source:** PR #7 file inventory includes `vendor/cayu/0.27.0` while the PR summary refers to CAYU 0.28.0. This is a version discrepancy requiring explicit reconciliation; do not claim the vendored 0.27.0 source is 0.28.0.
6. **Test status prose in PR #1 docs:** some agent/stage documents still say tests are authored but not executed, while PR #1 reports a successful CI run. Replace only after confirming the CI run head SHA covers those exact file versions; retain the distinction between CI and local host tests.
7. **PR #13 / #15 / #16 / #17:** validation statements differ by commit. Newer auth/federation tests are explicitly pending in their PR descriptions; do not inherit older green CI as proof for new tests.

## 6. Reusable implementation facts already established

### SCC-CAYU PR #1
- CAYU task type: `scc.opportunity.evaluate`.
- IPC protocol: `scc-cayu-ipc`, version 1.
- Operations: `health`, `submit_task`, `inspect_task`, `read_artifact`.
- IPC is Unix-domain socket and uses Linux `SO_PEERCRED`; it authenticates UID, not process identity. Same-UID processes can connect.
- SCC must authenticate the caller and verify the authorization receipt before submission.
- Task input binds SCC operation/project/task/actor and a canonical payload digest.
- CAYU task identity is deterministic from project + operation ID; exact duplicate envelopes return existing task; conflicting reuse is rejected.
- Five-phase workflow: three parallel independent assessments, Red Team, integrator, verification and ArtifactStore handoff.
- Two independent GPU endpoints, not combined VRAM: RTX 3060 and RTX A400. Runbook ports are PR-specific and require live verification before host use.
- CAYU completion is not SCC acceptance; funding and external side effects remain unauthorized.

### SCC PR #7 and descendants
- SCC Copilot has principal-scoped session APIs, session creation/list/turn/archive, and memory-related code in the PR #7 branch.
- SCC's CAYU transport, evidence verifier and dual-GPU demo are in PR #7 ancestry.
- PR #13 adds fenced dispatch intent, read API, artifact readback, evidence verification and atomic budget settlement.
- PR #15 adds short-lived HMAC-signed workload credentials; PR #16 adds negative authentication tests.
- PR #17 adds peer trust registry and budget attribution projection; provider/model attribution remains unavailable until trusted receipts provide it.
- These SCC PRs are stacked. A downstream branch includes ancestors by base relationship, but no PR is part of SCC main until its merge chain is integrated.

## 7. Next audit targets — do not repeat completed searches

1. **SCC PR #7**: inspect current Copilot/session code, project-memory ingestion/lineage/contradiction pipeline, API auth and integration transport. Reconcile its vendored CAYU 0.27.0 against CAYU 0.28.0 PR #1.
2. **SCC PR #13**: inspect all four lifecycle mutation routes, fenced claims, runtime submission receipts, reconciliation and budget settlement transactions.
3. **SCC PR #15/#16**: verify signed workload-token claims, key rotation/revocation, jti one-time use and negative test execution.
4. **SCC PR #17**: inspect peer registry trust semantics, key fingerprint binding, scope enforcement and provider attribution limitation.
5. **SCC PR #9**: inspect OPC owner/agent mandate model and compare it with OPC roles/AgentDirector in SCC-CAYU PR #1. Prevent duplicate identity/governance stores.
6. **SCC canonical main**: locate the actual project-memory/project registry and migration/schema owners. Do not infer from the logical data model.
7. **CAYU PR #1**: inspect complete worker/GPU registration/artifact adapter/tests and resolve PR mergeability before recommending integration.
8. **Documentation correction**: update the SCC root README and 0.27.0 adapter docs only on a separate SCC documentation branch after reconciling PR #5/#7 ancestry.

## 8. Latest documentation changes on SCC-CAYU PR #1\n\nOn branch `feature/opc-agent-catalog-v1`, the following documentation corrections were committed after CI run 50472927251:\n- `packages/opc_agents/README.md` — corrected the obsolete claim that the generated CAYU app extension point had not been inspected; records the native IPC/task/worker wiring in this PR and corrects test status.\n- `packages/opc_agents/AGENT_LIFECYCLE.md` — records the successful CI test run while preserving local/E2E limitations.\n\nThese changes are not merged. CI must be rerun on the new branch head. The PR remains reported as not mergeable; do not resolve conflicts by overwriting unrelated work.\n\n## 9. Update protocol

Whenever a search or audit is performed:
- record repository, branch, commit/SHA and date;
- record exact file paths and blob SHAs for key documents;
- summarize verified facts and explicit non-proofs;
- update the owning topic document and this index;
- add the next unanswered question, not repeat a completed audit;
- never change a test status without a workflow/run/host record;
- never describe an open PR as merged or deployed;
- never delete or overwrite historical decisions; mark superseded documents and link the replacement.

This index is the first stop for future sessions. If a future search finds a contradiction, correct the index and the owning document rather than starting a broad audit from zero.

---

## 10. Deep investigation update — SCC Copilot and project memory (2026-12-21)

**Source:** SCC [PR #7](https://github.com/YvanCastilloQuezada/SCC/pull/7), branch `feat/copilot-http-integration-hardening`, head `c4df991d827d78c5c803f66865e2629d031c8f80`. Open, not merged at inspection.

### Canonical SCC source document
- `docs/SCC_PROJECT_MEMORY_AND_COPILOT_CONTRACT.md` — detailed implementation contract, source map, table inventory, memory lifecycle, CAYU comparison, security limitations and next work.
- Companion updates: `docs/SCC_COPILOT.md`, `docs/PROJECT_MEMORY_ACCEPTANCE_LINEAGE.md`.
- The SCC PR #7 files are branch-scoped; they are not in SCC main.

### Verified implementation facts (SOURCE)
- Copilot conversation storage: `src/scc_core/copilot_memory.py`; tables `copilot_sessions` and `copilot_messages`; principal-owned sessions, optional persisted project binding, append-only user/assistant messages, bounded history and idempotent append.
- Composition: `src/scc_core/copilot_http.py`; file-backed SCC database required; Copilot memory database path must match the SCC service database.
- Identity: `src/scc_core/identity.py`; `AuthenticatedPrincipal` is a verified-claims contract, not a credential verifier or identity provider.
- Orchestration: `src/scc_core/copilot.py`; explicit read-only SCC tool allowlist, bounded inputs/outputs and project-scoped tools for bound sessions.
- Project memory: `project_memory.py`, `project_memory_sources.py`, `project_memory_ingestion.py`, `project_memory_extraction.py`, `project_memory_candidates.py`, duplicate/contradiction/evidence/review/lineage/dossier modules.
- Ingestion creates PROPOSED candidates; human acceptance atomically creates the accepted memory, source link, ACCEPTED event and acceptance lineage.
- Copilot memory retrieval is lexical and bounded (30 candidate accepted records read, up to 4 selected, 6,000 serialized chars), not semantic retrieval or full project context.
- Conversation transcript is not automatically promoted to accepted project memory.

### Contract and security findings
- Project ID binding is data scoping, not project-membership authorization. Production project ACL checks remain required at session creation/list/read/turn/archive and relevant memory APIs.
- SCC owns institutional project memory and governance decisions; CAYU owns operational sessions, tasks, workers, runtime memory/knowledge and recovery. Do not duplicate either store.
- SCC PR #7 vendors CAYU **0.27.0**, explicitly declared in `vendor/cayu/0.27.0/pyproject.toml`. The 0.28.0 IPC integration is a separate external SCC-CAYU contract/runtime. Do not infer 0.28 behavior from vendor 0.27 source.
- Contradiction detection is a narrow explicit-polarity detector and human review workflow, not general semantic truth resolution.
- Source references/digests and reviewer strings do not independently prove source authenticity or reviewer authority.

### Evidence boundary
Source and focused test files were inspected; no tests were executed in this investigation. The PR description reports 64 passing tests at the listed head; verify the exact CI run/commit independently before relying on it. No production identity provider, project ACL, live model, semantic retrieval quality or full SCC-CAYU E2E is established.

### Next work — do not repeat completed source mapping
1. Verify `search_memory()` excludes superseded records and add/confirm regression coverage.
2. Map all memory table initializers, schema versions, migrations and backup/restore ownership.
3. Trace project ACL enforcement for every Copilot and project-memory route.
4. Define project-source capture and explicit review policy.
5. Define versioned SCC project-context and SCC↔CAYU context/evidence contracts.
6. Qualify a new-process lifecycle through retrieval, citation, candidate acceptance, supersession and subsequent retrieval.

Update the root `MASTER-PROJECT-HANDOFF.md` section 16 and the SCC canonical document before any new broad search.

### 10.1 Follow-up source verification — supersession filter

Targeted read of SCC PR #7 `src/scc_core/project_memory.py` confirms `search_memory()` uses a `NOT EXISTS` query against `supersedes_memory_id`, excluding superseded records before Copilot ranking. Status: SOURCE. Still require a Copilot-level regression test for prompt-context behavior; this does not solve temporal validity or competing successor integrity.

## 11. New active workstream — OpenCode/ECC skills and CAYU compatibility (2026-12-21)

Canonical document: docs/OPENCODE-ECC-CAYU-SKILL-CAPABILITY-QUALIFICATION.md.

| Area | Current understanding | Next action |
|---|---|---|
| Prior SCC → CAYU → OpenCode → agents E2E | Owner confirms the complete process was exercised, including dual GPU/two memories and scientific calculator. Recorded as owner-reported prior validation; this workstream does not rerun it. | Link exact historical logs/commit if present; do not repeat tests merely to reconfirm. |
| OpenCode + ECC | Historical inventory: 72 agents, 329 skills, 99 commands, 14 MCP configs. Not a current inventory. | Identify current installation/source revision; enumerate expanded skills and compare additions/removals. |
| CAYU 0.28.0 | Native agents/tools/subagents/workflows/external-agent delegation must be evaluated separately from OpenCode. | Map each skill to native CAYU, OpenCode delegation, shared contract, blocked or not applicable. |
| Security/governance | SCC governs; CAYU executes; OpenCode/ECC are delegated engineering capabilities. | Verify tool permissions and side effects at runtime boundaries; skill instructions cannot grant authority. |
| New validation | Not run in this documentation update. | Test only new capability patterns; do not repeat prior E2E/calculator path absent a regression trigger. |

The immediate goal is capability discovery and compatibility qualification for the expanded skills inventory, not another end-to-end architecture audit. Presence in a folder/catalog does not prove discoverability, invocability or safe execution. Preserve exact source/version/hash and test evidence for every compatibility claim.


## 12. Consolidation decision — canonical document ownership

The documentation review of PRs #17, #18 and #19 establishes separate canonical responsibilities:

- `MASTER-PROJECT-HANDOFF.md`: single cross-session entry point and durable project dossier. Do not create another master handoff.
- `docs/DOCUMENTATION-AND-EVIDENCE-INDEX.md`: navigation, branch/PR snapshot, evidence labels and next justified checks.
- `ARCHITECTURE.md` and `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md`: system boundaries and detailed project-direction/memory/request-to-delivery design.
- `docs/strategy/`: strategic vision, product portfolio, maturity model, runtime/capability strategy, risks and strategic roadmap. These files contain unique strategy and are not deleted merely because they overlap at a high level with architecture documents.
- `docs/agent-components-lab/` and `agents/`: component inventory, evaluation methodology, role definitions and prompt artifacts. These do not establish runtime registration or production capability.

No file was deleted in this consolidation: the reviewed PR #17 strategy documents contain distinct strategic content; PR #18 documents have distinct continuity/architecture/evidence roles; PR #19 contains the lab's implementation artifacts. Similar subject matter is not sufficient proof of duplication. Revisit deletion only after a line-level comparison proves that all unique content and references have been migrated and the replacement is authoritative.

The operating protocol now explicitly states the SCC → CAYU → OpenCode → CAYU verification → SCC acceptance chain, transversal Copilot, Route A/B selection, scoped memory retrieval, stage-specific agent selection and prompt-engineering responsibility. These are target operating requirements; do not mark them E2E implemented based on documentation alone.

## 13. Lifecycle integration update

PR #18 now includes an explicit lifecycle responsibility matrix in both canonical design documents:
- `MASTER-PROJECT-HANDOFF.md` §3.2 — lifecycle integration matrix across intake, discovery, definition, planning, prompt/authorization, execution, verification, acceptance, replanning and continuity.
- `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md` §6.2 — corresponding architecture contract and responsibility boundaries.

The matrix integrates, stage by stage: scoped/provenance-bearing memory retrieval; transversal Copilot participation; Project Director continuity and project direction; SCC-governed agent need/team selection followed by CAYU runtime allocation; and Director of Prompts responsibility for stage-specific instructions. It also defines outputs and evidence-based exit controls.

Status remains **target architecture / documentation updated**, not runtime implementation. Do not mark Copilot, universal Project Director, automatic agent selection, prompt-director orchestration or cross-session memory lifecycle as E2E accepted until source wiring, persistence, authorization and end-to-end tests are verified.

## 14. SCC Project Director / Copilot implementation qualification (2026-12-22)

**Source:** SCC PR #7, branch `feat/copilot-http-integration-hardening`, head `6dc3902d4711fb0e2a445a5d9b134c8348cb52e7` (open, unmerged). The SCC companion implementation contract still records an older inspected head `c4df991d827d78c5c803f66865e2629d031c8f80`; refresh its metadata before relying on that snapshot as current.

| Existing capability | Source finding | Remaining gap |
|---|---|---|
| Project Director persistence | Objectives and revisioned/published immutable plans in the same SCC SQLite DB | Full charter/requirements/architecture/milestones/risks/change/acceptance lifecycle |
| Copilot orchestration | Read-only SCC tool allowlist; no direct CAYU calls or project writes | Scoped plan read tools missing from project-bound allowlist |
| Copilot continuity | Principal-owned sessions and append-only messages | Trusted production identity and project ACL enforcement |
| Institutional memory | Accepted records, sources/digests, candidates, review and lineage modules | Governed context projection/freshness/citations; no duplicate store |
| CAYU operational context | Separate runtime ownership defined | Versioned, bounded SCC→CAYU context/work-package envelope |

**Source blobs inspected:** `project_director.py` `5f97db5d3727c17709e32ed42d74986a5ca1eed7`; `copilot.py` `ffa0482812fa8cd297ed5a38a9397f0e5058199c`; `copilot_http.py` `f564dcce3b84f2bc980ece21a8adaf9334025249`; `project_memory.py` `f03300f7984b3305ac3d96a6cdab01a8ffd53c2e`; `api.py` `6243df108c98dbf59c60d55e317f42cc5c6649f0`.

**Next justified step:** define a versioned Project Context Snapshot as a bounded projection over existing SCC IDs/records, then extend the existing Project Director store and Copilot's scoped read allowlist. Add project ACL enforcement before broadening access. Map the authorized snapshot into CAYU's native operational interfaces; do not add a second memory, project, session or task engine.

**Validation:** source inspection only; no tests run in this update. This does not establish that PR #7 is merged, deployed or connected to SCC-CAYU PR #18.


## 15. Project Context Snapshot v1 contract (2026-12-22)

Canonical specification: `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md` §6.4; continuity summary: `MASTER-PROJECT-HANDOFF.md` §15.

The proposed SCC→CAYU exchange is a versioned, bounded projection of existing SCC records. It includes project/objective/immutable plan references, route/stage, approved baseline, principal and authorization references, expiry/idempotency, scope, requirements/constraints, selected accepted memory with provenance, artifact references, risks/dependencies, agent-role requirements, reviewed prompt work-package, acceptance criteria and budget.

It does not create another database or runtime. SCC remains authoritative for project truth and authorization; CAYU remains authoritative for operational tasks, sessions, workers, runtime memory, recovery and execution evidence. The snapshot itself grants no authority.

**Status:** contract specified in documentation; no schema, snapshot builder, CAYU adapter wiring or contract tests implemented yet. Next step is to map the schema to the existing SCC governed-dispatch and CAYU 0.28.0 interfaces before writing code.

## 16. Evidence update — Project Context Snapshot v1 (2026-12-22)

- SCC implementation branch: `feat/copilot-http-integration-hardening`, open PR #7.
- SCC artifacts: `src/scc_core/project_context_snapshot.py`, Project Director baseline revisions/approvals, project ACL, governed-dispatch API binding and CAYU evidence verifier.
- SCC test artifacts: `tests/test_project_context_snapshot.py`, `tests/test_scc_execution_authorization_ref.py`, ACL/Director/memory/Copilot suites and the SCC CI workflow.
- A prior workflow run validated the initial Snapshot builder and existing native CAYU IPC/authority tests. The final preauthorization-resolver separation is a later change and needs a fresh run.
- Pending evidence: the concrete adapter to CAYU 0.28.0 `ExecutionGovernanceStore`, CAYU result/receipt echo of snapshot identity/digest/version, and live end-to-end dispatch and SCC acceptance.

Do not infer integration completion from code presence or unit-test success alone.


## 17. CAYU authorization boundary evidence (2026-12-22)

Source inspection of the public CAYU `v0.28.0` tag confirms:
- no CAYU `ExecutionGovernanceStore` symbol;
- native `ToolCallPreauthorizationStore` records are task/tool/arguments-specific and single-use;
- the SCC native adapter submits via `TaskTypeSpec`, `TaskCreate` and `TaskStore.create_task_operation`, carrying `scc` and `request` in task input;
- SCC's `ExecutionGovernanceStore` remains the authoritative project/task dispatch approval source.

The resolver contract is SCC-side. Deployed worker receipt echo and live end-to-end Snapshot verification remain pending.


## 18. Snapshot-bound authorization lookup evidence (2026-12-22)

- SCC `ExecutionGovernanceStore.find_authorization` resolves one unique active ALLOW record by exact project/plan/task/principal/request digest.
- The API's default resolver is read-only and does not create approvals.
- Snapshot identity, baseline approval and accepted context items are bound into the policy context digest.
- The opportunity policy has an explicit allowlist for Snapshot metadata; arbitrary additional payload fields remain denied.
- New tests cover exact lookup, ambiguity, revocation and Snapshot metadata policy acceptance. CI for the latest head is pending.


## 19. Software-company operating standard — owner-approved design (2026-12-22)

- Canonical design: `docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md` on SCC-CAYU PR #18 branch.
- Companion lifecycle update: `docs/PROJECT-DIRECTION-AND-MEMORY-ARCHITECTURE.md` §3.3–3.4.
- Owner-approved six transversal capabilities: Memory Manager, Copilot, Project Director, Agent Selector, Prompt Director, Quality & Continuous Improvement Director (QCID).
- QCID is independent, cross-lifecycle quality/optimization oversight. The implementation workflow cannot be the sole certifier of its own changes. SCC retains policy, authorization and acceptance authority.
- The standard defines functional domains, project teams, 14 lifecycle stages, risk-based gates, balanced metrics, controlled optimization, evidence chain, scientific calculator acceptance, and D0–D7 implementation sequence.
- The standard is normative design only. Do not mark any department, QCID workflow, gate or E2E lifecycle implemented without source/test/CI/host evidence.
- Next step after documentation review: D1 evidence-backed capability inventory/gap map across SCC, CAYU 0.28.0, OpenCode and UCE. Do not begin feature coding before this mapping and the D2 governance/execution blockers are understood.


## 20. Owner clarification — Project Director, QCID and SCC administrative roles (2026-12-24)

The canonical operating standard now distinguishes four responsibilities: Copilot (owner-facing transversal interface), Project Director (route/scope/schedule/dependency/activity conformance), QCID (independent quality and measurable continuous improvement), and CAYU (operational project manager/foreman that allocates and monitors execution). Do not collapse Project Director into QCID or Copilot, and do not make Project Director a second worker scheduler.

The OPC catalog on SCC-CAYU PR #1 already contains opc.ceo, opc.chief_of_staff, opc.coo, opc.cfo, opc.accounting and opc.administration. These represent SCC-governed corporate/administrative roles; their catalog presence does not prove active runtime dispatch or complete accounting/procurement workflows. The operating standard now maps their responsibilities and authority boundaries.

The dedicated five-agent committee is a minimum role structure, not a maximum team size. Additional market, legal, operational, financial, technical and domain specialists are selected according to project complexity and risk. Red Team and Moderator remain separate roles.

**Change evidence:** SCC-CAYU PR #18 branch docs/project-direction-and-memory-architecture-20261221; operating-standard update commit e3ff76f5a68c2ca56d3af384b097e7991563dbad. The handoff and index addenda record this reconciliation. Documentation-only; no runtime code or tests changed. PR #1 remains a separate open implementation candidate and must not be described as merged or production-qualified.
