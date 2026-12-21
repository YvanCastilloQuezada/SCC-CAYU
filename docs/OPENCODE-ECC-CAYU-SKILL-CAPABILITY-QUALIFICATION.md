# OpenCode + ECC and CAYU Skill Capability Qualification

**Status:** NEXT ACTIVE WORKSTREAM — inventory and compatibility qualification
**Date:** 2026-12-21
**Architecture:** SCC governs; CAYU 0.28.0 executes; OpenCode provides delegated engineering capabilities; ECC extends OpenCode.

## 1. Operating decision

The owner clarified that the complete SCC → CAYU → OpenCode → agents process has already been exercised, including the dual-GPU/two-memory setup and the scientific-calculator scenario. This workstream does not reopen, redesign or repeat that E2E workflow.

The immediate task is to qualify the expanded capability inventory: identify the new skills and determine what OpenCode can discover/invoke and what CAYU can execute natively or delegate to OpenCode.

A skill being present on disk or listed in a catalog does not prove runtime discovery, invocation, execution prerequisites, permission safety or successful qualification.

## 2. Track A — OpenCode + ECC

Inventory agents, skills, commands, plugins, hooks, MCP servers, generated .opencode configuration, scripts and dependencies. For each item distinguish: installed; discoverable; invocable; prerequisites satisfied; permissions understood; bounded execution validated.

Historical ECC baseline, not a current assertion: 72 agents, 329 skills, 99 commands and 14 MCP configurations. Previously recorded default skills: coding-standards, backend-patterns, frontend-patterns, frontend-slides, security-review, tdd-workflow, strategic-compact, eval-harness, verification-loop, api-design and e2e-testing. Refresh all counts and revisions against the actual current installation.

## 3. Track B — CAYU 0.28.0

Inspect native agent registry/specifications and lifecycle, tools and policies, subagents, task types/workers, workflows, external-agent delegation, provider/model execution context, approvals, budgets, artifacts and recovery.

Classify every capability as:
- CAYU-native: existing CAYU primitives can execute it without importing OpenCode runtime assumptions.
- OpenCode-delegated: CAYU delegates through its existing external-agent seam under SCC authorization.
- Shared contract: reusable declarative specification, but distinct runtime adapters are required.
- Blocked: missing dependency, unsupported contract, unsafe permission model or no verified invocation path.
- Not applicable: editor/host-specific capability unavailable to CAYU.

Do not copy the ECC skill tree wholesale into CAYU or create a second skill runtime. Reuse content only after checking licensing, dependencies, tool semantics and permission boundaries.

## 4. Required compatibility matrix

One row per capability: canonical ID/name; exact source path; repository/branch/commit/version/file hash; type; purpose/trigger; input/output; dependencies; exact tools/API/CLI; OpenCode discovery/invocation/execution status; CAYU classification; permissions and side effects; model/runtime constraints; bounded validation and result; decision and owner.

Do not reduce these distinct states to a single supported=true/false flag.

## 5. Qualification sequence

1. Identify the actual OpenCode project root, ECC source/install root, user-level configuration, generated .opencode tree and CAYU 0.28.0 checkout/runtime version. Record exact paths and revisions.
2. Enumerate skill/agent/command/plugin/hook/MCP manifests and files. Compare with the historical ECC baseline; report additions, removals, renames and duplicates.
3. Resolve each skill contract: metadata/frontmatter, triggers, referenced files, tools, scripts, dependencies and side effects. Do not classify from filenames alone.
4. Map actual OpenCode discovery and invocation mechanisms.
5. Map CAYU native execution and public extension points; do not infer 0.28.0 behavior from vendored 0.27.0 code.
6. Build the compatibility matrix with evidence and confidence per capability.
7. Select bounded representative tests by execution pattern and risk class, not one test per file.
8. Run only new-skill qualification tests. Do not repeat the previously completed E2E/calculator flow unless a changed component causes a regression.
9. Publish execution ownership: OpenCode-only, CAYU-native, CAYU-delegated-to-OpenCode, shared contract, blocked or not applicable.
10. Record exact commit/config hashes, test outputs, limitations and next actions in this document, the evidence index and master handoff.

## 6. Governance and security constraints

- SCC remains the sole governance and authorization authority.
- CAYU remains the single operational runtime and owns tasks, agents, workflows, budgets, execution state and recovery.
- OpenCode/ECC remain delegated engineering capabilities; they do not gain independent governance authority.
- A skill's instructions cannot grant permissions. Enforce permissions at the runtime/tool boundary.
- Apply least privilege and explicit approval to shell, filesystem writes, network, credentials, deployment, destructive operations and external side effects.
- Record skill identity/version and execution provenance in task/artifact evidence.
- Avoid duplicate agents/tools when native CAYU capabilities meet the requirement.
- Shared text instructions do not establish runtime compatibility; compare APIs, schemas, context, lifecycle and security semantics.
- Keep RTX 3060 and RTX A400 separate; do not sum VRAM or assume multi-GPU model sharding.

## 7. Current facts not yet established

- Exact current OpenCode root and ECC installation/source revision have not been identified in this documentation pass.
- The expanded skill list and its delta from the historical 329-skill baseline have not yet been enumerated.
- Current agent/command/MCP counts have not been refreshed.
- CAYU 0.28.0 compatibility has not yet been classified skill-by-skill.
- No new skill qualification tests were run in this documentation change.

These are the next research tasks, not evidence that the prior E2E workflow is incomplete.

## 8. Evidence boundary

The prior E2E completion is recorded as owner-reported clarification. This documentation change did not independently retrieve its historical logs, commit SHA, hardware telemetry or acceptance records, and did not rerun the workflow. Do not downgrade the prior work to not implemented merely because this new inventory phase is pending. If existing run reports are found, link the exact artifact and commit without rerunning the tests.

## 9. Change log

| Date | Update |
|---|---|
| 2026-12-21 | Created the OpenCode/ECC and CAYU skill capability qualification workstream; narrowed the next phase to expanded skill discovery, compatibility classification and bounded new-skill validation. |