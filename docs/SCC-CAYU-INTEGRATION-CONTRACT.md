# SCC–CAYU Integration Contract

**Status:** Logical contract accepted; concrete adapter and end-to-end enforcement not yet accepted  
**Version:** 0.2.0-draft  
**Date:** 2026-12-23  
**Scope:** Governance boundary and capability dispatch for SCC and CAYU 0.28.0

> This document distinguishes the accepted architecture from implementation evidence. Logical operations are not deployed endpoints. Concrete bindings must use verified public CAYU 0.28.0 interfaces and approved SCC interfaces.

## 1. Canonical architecture

**SCC → CAYU → Capabilities.**

- **SCC governs:** identity, project scope, policies, permissions, business authorizations and approvals, limits, governance audit, acceptance and continuity.
- **CAYU operates:** interprets authorized work, selects and composes capabilities, coordinates execution, manages the operational lifecycle, verifies results and emits execution evidence.
- **Capabilities execute:** model providers, inference runtimes, coding tools, agents, frameworks, MCP integrations, APIs and external services.

CAYU is the sole operational engine and selector. A capability is not an independent task engine or governance authority.

## 2. Capability routes

| Route | Capability | Primary responsibility |
|---|---|---|
| A | IK_llama.cpp | Local model inference and GPU-backed execution. |
| B | OpenCode | Coding, code editing, terminal, MCP and development tools. |
| C | Agents and frameworks | Specialist agents, skills and delegated work. |
| D | Other providers and integrations | External models/APIs, services and tools. |

Routes are composable, not mutually exclusive. Examples include CAYU → OpenCode → IK_llama.cpp, CAYU → specialist agent → IK_llama.cpp, CAYU → agent → OpenCode, and CAYU → external provider.

CAYU chooses a route based on task requirements, declared capability, health/availability, constraints, resource budget and SCC authorization. OpenCode is not mandatory for inference; IK_llama.cpp is not the only model backend.

## 3. Responsibility boundary

| Concern | Authority | Rule |
|---|---|---|
| Business/project identity and lifecycle | SCC | Establishes governance context. |
| Policy and business authorization | SCC | Determines permitted scope and effects. |
| Business-impacting human approval | SCC | Decision and evidence remain in SCC. |
| Capability catalog and selection | CAYU | Selects only within the authorized envelope. |
| Capability composition and dispatch | CAYU | Coordinates one or more registered capabilities. |
| Runtime agents, tasks, sessions, workers and tools | CAYU | Uses native CAYU lifecycle and public interfaces. |
| Runtime approval | CAYU | Native CAYU controls remain in force. |
| Capability execution | Selected capability | Executes only the requested bounded work. |
| Governance decisions and business acceptance | SCC | Independently records decision and acceptance. |
| Runtime artifacts and diagnostics | CAYU/capability | Remain sourced to the producing runtime. |

A CAYU runtime approval does not replace an SCC business authorization. An SCC authorization does not bypass CAYU-native runtime approvals or safety controls.

## 4. Required capability contract

A registered capability should declare:
- stable capability ID and version;
- provider/implementation type and owner;
- supported operations and input/output schema;
- model/tool/framework identifiers where applicable;
- requirements, resource profile and execution environment;
- health/availability and timeout behavior;
- security/effect classification and required permissions;
- cancellation, retry, idempotency and recovery semantics;
- evidence and telemetry emitted.

Registration is descriptive, not an authorization grant. CAYU validates the capability contract and current availability before dispatch.

## 5. Selection and composition

CAYU's selection process must:
1. receive an authorized task and its constraints;
2. classify the required operation and expected effects;
3. identify eligible registered capabilities;
4. exclude capabilities that are unavailable, incompatible, over budget or unauthorized;
5. select a single capability or an explicit composition plan;
6. dispatch each step through a supported adapter;
7. correlate all child executions to the parent CAYU operation;
8. verify output contracts and completion conditions;
9. return outcome and evidence to the SCC governance boundary.

A downstream agent or tool cannot silently change the authorized objective, resource scope, model/tool allowlist or effect class. A material scope change requires renewed SCC authorization.

## 6. Security and authority

- SCC remains the source of business authorization and governance policy.
- CAYU may enforce and narrow the authorized envelope but cannot widen it.
- A capability cannot grant itself permissions or dispatch around CAYU.
- Use authenticated service identities, minimum privilege, secret redaction and protected transport outside loopback.
- Fail closed when a required authorization cannot be established.
- Do not expose operator credentials as unrestricted service credentials.
- Do not share or directly open SCC and CAYU databases.
- Do not infer capability authority from installation, registry presence, prompts or metadata.
- Side effects, external writes, financial actions and destructive operations require the relevant SCC decision and native CAYU tool-effect controls.

## 7. Dispatch, correlation and evidence

Every governed operation must retain references to SCC project/request and authorization decision; approved scope and policy revision; CAYU operation/task/session; capability IDs and versions selected; parent/child dispatch relationships; input/output digests where appropriate; executor identity and timestamps; runtime receipts, artifacts and diagnostics; verification result and business acceptance decision.

CAYU is authoritative for runtime state. SCC is authoritative for governance decisions and business acceptance. Neither system fabricates the other's evidence.

Retries must preserve the same operation identity. Do not retry a submission after an unknown acknowledgement unless the selected CAYU interface or adapter can prove safe deduplication. A timeout is not proof that an operation did not execute.

## 8. Failure behavior

| Condition | Required behavior |
|---|---|
| SCC unavailable before required authorization | Do not dispatch. |
| Valid bounded authorization exists while SCC is unavailable | Continue only within that envelope and its validity. |
| CAYU unavailable | Preserve SCC request/decision; report execution unknown or pending. |
| Capability unavailable before dispatch | CAYU selects another eligible authorized capability or reports blocked. |
| Capability fails after dispatch | Preserve failure evidence; recover only with proven idempotency. |
| Authorization expired or mismatched | Block governed action. |
| Runtime status unavailable | Report unknown; never infer success. |

## 9. Integration with CAYU 0.28.0

The generated application currently registers one default model provider per application process and applies that provider to the registered agent. The explicit IK_llama.cpp configuration added in this branch uses CAYU's generic OpenAI-compatible Chat Completions provider.

That change enables one explicitly selected IK_llama.cpp provider configuration. It does not yet implement authenticated SCC authorization projection, catalog population from live adapters, dynamic selection among multiple executable providers, OpenCode invocation, agent-framework adapters, or multi-route composition.

The pinned CAYU 0.28.0 public ResourceAccessPolicy and scoped resource router provide a potential authenticated enforcement seam, but the generated app does not currently mount the resource router or implement an SCC-backed policy callback. The presence of those upstream interfaces is not evidence of an operational SCC adapter.

Implementation must use verified public APIs. Do not depend on private CAYU internals or create a parallel task engine, memory store, approval system or governance database.

## 10. Implementation and acceptance status

| Element | Status |
|---|---|
| SCC → CAYU → Capabilities architecture | Accepted and documented |
| Four composable capability routes | Defined; not all integrated |
| Explicit IK_llama.cpp provider configuration | Added in this branch; tests not yet executed |
| In-process capability catalog and deterministic scoped selector | Implemented as a planning primitive; not wired to authenticated SCC admission or dispatch |
| OpenCode capability adapter | Not implemented/verified |
| Agent/framework capability adapters | Not implemented/verified |
| External provider capability composition | Not implemented/verified |
| SCC-backed CAYU authorization policy | Not implemented |
| Authenticated SCC dispatch adapter | Not implemented |
| Parent/child correlation and receipt contract | Requirements documented; route-wide enforcement not proven |
| End-to-end acceptance | Not run |

Do not mark an individual route operational until tests prove configuration, dispatch, authorization, result verification, cancellation/recovery and evidence correlation for that route.

## 11. Delivery sequence

1. Complete static architecture and documentation alignment.
2. Verify the IK_llama.cpp adapter against the pinned CAYU 0.28.0 public provider API.
3. Design a common capability descriptor and catalog without creating a second task engine.
4. Implement CAYU-owned selection and composition using supported tools/tasks/agents interfaces.
5. Integrate OpenCode, specialist agents/frameworks and external providers through isolated adapters.
6. Wire SCC authorization into the actual authenticated CAYU admission boundary.
7. Prove parent/child correlation, idempotency, cancellation, recovery and receipts.
8. Run unit, integration, security and server acceptance tests before production activation.

No server configuration, active process, model, GPU allocation or production deployment is changed by this repository contract.
