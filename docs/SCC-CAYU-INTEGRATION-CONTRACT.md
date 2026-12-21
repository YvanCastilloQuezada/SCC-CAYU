# SCC–CAYU Integration Contract

**Status:** Proposed — not implemented  
**Version:** 0.1.0-draft  
**Date:** 2026-12-21  
**Scope:** Governance-to-runtime boundary for SCC and CAYU 0.28.0

> This document defines a target contract. It does not claim that the operations, endpoints, schemas, authentication mechanism, or event transport described here already exist in either codebase. Concrete bindings must be mapped to the supported public interfaces of the pinned CAYU 0.28.0 application and an approved SCC interface before implementation.

## 1. Purpose

Define a narrow, versioned boundary through which SCC governs work and CAYU executes it.

- **SCC is authoritative** for business identity, project scope, policy decisions, human approvals with business impact, financial limits, acceptance, and governance audit.
- **CAYU is authoritative** for runtime agents, model providers, tasks, sessions, workers, tools, execution state, runtime approvals, artifacts, and execution diagnostics.
- **OpenCode** may provide technical adapters or gateways where justified. It does not become a governance authority or a competing task engine.

The integration must preserve independent operation: CAYU must remain operable when SCC is unavailable; SCC must retain its governance records when CAYU is unavailable.

## 2. Non-goals

This contract does not authorize:

- Reimplementing CAYU tasks, agents, sessions, workers, memory, or runtime approvals in SCC.
- Direct access by SCC to CAYU private modules, internal database tables, SQLite files, or storage internals.
- Direct execution by SCC of shell commands, tools, models, or external side effects.
- Granting an external component authority merely because it is installed in AGENT-COMPONENTS-LAB.
- Assuming a specific HTTP route, payload, webhook, queue, authentication scheme, or status enumeration before inspecting the actual public interface.

## 3. Responsibility boundary

| Concern | Authority | Contract rule |
|---|---|---|
| Business/project identity and lifecycle | SCC | SCC issues or resolves the governance context for a request. |
| Policy and business authorization | SCC | SCC decides whether the requested work is permitted. |
| Human approval for business-impacting actions | SCC | Approval decision and evidence remain in SCC. |
| Runtime task and session lifecycle | CAYU | CAYU creates and manages native runtime objects. |
| Agent/model/tool selection within an authorized envelope | CAYU | CAYU performs runtime selection subject to SCC constraints. |
| Runtime execution approval | CAYU | Native CAYU approval mechanisms remain in CAYU. |
| Runtime artifacts and execution diagnostics | CAYU | CAYU stores and exposes them through supported interfaces. |
| Governance decision and acceptance records | SCC | SCC stores the business decision and references relevant runtime evidence. |
| Technical integration/adaptation | OpenCode or isolated adapter | No independent policy authority; least privilege only. |

**Important distinction:** a CAYU runtime approval does not replace an SCC business authorization. Conversely, an SCC authorization does not bypass a CAYU-native runtime approval or safety control.

## 4. Contract principles

1. **Public interfaces only:** use documented, authenticated, versioned CAYU interfaces. No database or private-module coupling.
2. **Authorize before dispatch:** SCC evaluates the business request before it is submitted for execution.
3. **Constrained execution:** the dispatch envelope carries only the project, resources, tools, models, and limits permitted by the applicable SCC decision.
4. **No privilege escalation:** CAYU or an adapter cannot widen the authority granted by SCC.
5. **Explicit identity:** every request is attributable to a service identity and, where applicable, a human initiator.
6. **Idempotent submission:** retries must not silently create duplicate business operations.
7. **Correlation:** governance and runtime records share stable correlation identifiers without sharing internal database identifiers as authority.
8. **Evidence, not assertions:** SCC records what CAYU reports and the provenance/time of that report; it does not fabricate runtime completion.
9. **Fail closed for governed side effects:** if the required SCC authorization cannot be established, the adapter must not dispatch the governed action.
10. **Reversible integration:** disabling the adapter must not corrupt either system's native state.

## 5. Logical operations

The following are conceptual operations, not existing endpoint names.

### 5.1 Authorize work (SCC)

Input should identify:
- request and initiating principal;
- project/business scope;
- requested outcome and operation class;
- requested resources, tools, and model constraints;
- estimated or maximum runtime budget;
- expected side effects and risk classification;
- idempotency and correlation identifiers.

Output should provide:
- decision: allow, deny, or require human approval;
- decision identifier and policy version;
- authorized scope and explicit constraints;
- expiry or validity window;
- approval evidence reference, when applicable;
- reason code suitable for audit.

An approval is bounded to the stated operation, scope, constraints, and validity. A material change to those fields requires re-authorization.

### 5.2 Submit execution (adapter → CAYU)

The adapter submits a CAYU-native task using the actual supported CAYU interface. The logical envelope should carry:
- contract version;
- SCC decision reference;
- project and operation correlation identifiers;
- authorized task input;
- allowed model/tool/resource constraints, where supported;
- runtime budget and timeout constraints, where supported;
- idempotency key;
- non-secret trace context.

The adapter must not pretend that a constraint is enforced if the selected CAYU interface cannot enforce it. Unsupported mandatory constraints block dispatch until an explicit, safe enforcement mechanism is designed.

### 5.3 Track execution (CAYU → adapter → SCC)

The adapter obtains runtime state through a supported CAYU interface. SCC receives a normalized governance projection containing:
- CAYU task/session reference;
- observed runtime state and source timestamp;
- start/end timestamps when available;
- outcome classification;
- usage/cost measurements when actually reported;
- artifact and diagnostic references;
- structured failure information;
- correlation identifiers.

The normalized projection is not a replacement for CAYU's native task state.

### 5.4 Cancel execution (SCC → adapter → CAYU)

SCC may request cancellation only within the authorized project and task scope. CAYU determines and reports the actual runtime outcome. A cancellation request is not proof that execution stopped. If the task has already completed or cannot be cancelled, the adapter reports that result without rewriting history.

### 5.5 Record result and accept work (CAYU → SCC)

CAYU reports execution results and artifact references. SCC independently evaluates business acceptance against the authorized objective and acceptance criteria. Runtime success does not automatically mean business acceptance.

### 5.6 Reconcile after interruption

When either side is unavailable, the adapter must preserve correlation and idempotency data and reconcile using supported read operations after recovery. It must not replay a non-idempotent side effect merely because an acknowledgement was lost.

## 6. Lifecycle mapping

CAYU owns its native lifecycle and status vocabulary. SCC may maintain a separate, coarse governance projection, for example:

- **Not dispatched**
- **Dispatched / awaiting runtime acknowledgement**
- **In execution**
- **Awaiting required approval or input**
- **Completed**
- **Failed**
- **Cancellation requested**
- **Cancelled**
- **Unknown / reconciliation required**

These are illustrative governance categories, not a claim about CAYU's exact status enum. The implementation must map actual CAYU 0.28.0 states and preserve the raw source state. Unknown future states must not be misclassified as success.

## 7. Identity and authorization requirements

The concrete authentication mechanism remains **TBD after interface inspection**. Regardless of mechanism:

- use a dedicated service identity for the adapter;
- separate human identity from service identity;
- scope credentials to the minimum required operations and project/resource scope;
- keep secrets outside Git and redact them from logs;
- rotate and revoke credentials through an owned operational procedure;
- authenticate service-to-service traffic and protect transport in any non-loopback deployment;
- record the identity, decision reference, and authorization scope for each dispatch;
- reject missing, expired, mismatched, or unverifiable authorization.

Do not assume BasicAuth, API keys, OAuth, mTLS, or a particular token format until the actual CAYU and SCC interfaces are inspected.

## 8. Errors, retries, and idempotency

The adapter should normalize errors into stable categories while retaining the original source code/message in protected diagnostics:

- authentication or authorization failure;
- invalid request or unsupported contract version;
- policy denial or approval required;
- rate limit or capacity exhaustion;
- timeout / acknowledgement unknown;
- runtime execution failure;
- cancellation rejected or too late;
- dependency unavailable;
- reconciliation required.

Retry policy:
- retry transient reads with bounded backoff;
- retry submission only with the same idempotency key and only if the actual CAYU interface provides safe deduplication or the adapter can prove no prior dispatch occurred;
- never retry a business side effect with a new identifier merely because the response was lost;
- do not retry authorization denials, invalid contracts, or expired approvals without a changed decision.

## 9. Evidence and audit

SCC governance records should retain, subject to its retention policy:
- original request digest or immutable request reference;
- initiating principal and adapter service identity;
- authorization decision, policy version, and approval reference;
- dispatch timestamp and CAYU task reference;
- observed state transitions with source timestamps;
- result/artifact references and integrity metadata where available;
- cancellation/reconciliation outcomes;
- business acceptance or rejection decision.

CAYU remains the source of truth for runtime records. SCC stores governance decisions and references to runtime evidence; it should not duplicate full runtime databases or claim custody of artifacts it cannot retrieve.

Logs must avoid credentials, private prompts, sensitive payloads, and unnecessary personal data. Retention and deletion requirements must be reconciled between both systems before production use.

## 10. Availability and failure behavior

| Condition | Required behavior |
|---|---|
| SCC unavailable before authorization | Do not dispatch work requiring SCC governance. |
| SCC unavailable after a valid bounded authorization | CAYU may continue only within the already authorized envelope and native safety controls; no scope expansion. |
| CAYU unavailable | SCC retains the request and decision; mark execution state unavailable/pending reconciliation. |
| Adapter unavailable | No alternate ungoverned execution path. Resume through idempotent reconciliation. |
| Authorization cannot be verified | Fail closed for governed operations. |
| Runtime state cannot be read | Report unknown; never infer success. |

Emergency/manual procedures, if required, must be separately approved, bounded, logged, and reconciled. They are not implicit bypasses.

## 11. Versioning and compatibility

- Version this contract independently from SCC and CAYU release versions.
- Any breaking change to identity, authorization, dispatch envelope, correlation, lifecycle mapping, or evidence semantics requires a new major contract version.
- Additive optional fields may use a minor version when old consumers can safely ignore them.
- Consumers must reject unsupported major versions.
- Pin the CAYU integration mapping to 0.28.0 until an explicit upgrade decision and compatibility review.
- Record the exact interface/schema revision used by each adapter release.

## 12. Implementation sequence

1. Inspect the generated SCC-CAYU application and official CAYU 0.28.0 public API/interface surface. Record exact operations, schemas, authentication, and supported enforcement points.
2. Inspect SCC's existing identity, policy, approval, project, and audit contracts. Reuse them; do not create parallel governance stores.
3. Produce a concrete mapping document from this logical contract to real public interfaces. Mark unsupported constraints explicitly.
4. Design the smallest isolated adapter with no direct database access.
5. Implement read-only status/evidence retrieval first.
6. Implement authorization-bound task submission with idempotency and bounded scope.
7. Add cancellation and reconciliation.
8. Run security, failure-injection, persistence, and end-to-end acceptance tests before enabling production use.

No implementation step should proceed by guessing endpoint names or private CAYU internals.

## 13. Acceptance criteria

The integration is not accepted until evidence demonstrates:

- authenticated service identity and project-scoped authorization;
- denial of dispatch when authorization is absent, expired, or out of scope;
- no duplicate task from a retried submission;
- CAYU-native task/session lifecycle remains authoritative;
- runtime approval and SCC business approval remain distinct;
- unsupported mandatory constraints block dispatch;
- cancellation reports actual outcome;
- lost acknowledgements reconcile without duplicate side effects;
- SCC records decisions and runtime evidence references;
- CAYU remains operational during SCC outage within already authorized bounds;
- no direct SCC access to CAYU private modules or database;
- secrets and sensitive payloads are absent from logs;
- rollback disables the adapter without damaging native records.

## 14. Current implementation status

| Element | Status |
|---|---|
| Responsibility separation | Documented in ADR-0001 and ADR-0003 |
| Logical integration contract | Proposed in this document |
| Concrete CAYU API mapping | Not inspected / not implemented |
| Concrete SCC authorization mapping | Not inspected / not implemented |
| Adapter | Not implemented |
| End-to-end integration | Not implemented |
| Security and failure acceptance | Not run |

**Do not describe SCC–CAYU integration as operational until the relevant acceptance evidence exists.**


## 15. Implementation-path update — 2026-12-21

The status table in section 14 describes the original generic integration contract. It must now be read alongside two implementation candidates that have appeared in open PRs:

### 15.1 Opportunity-specific CAYU IPC path

SCC-CAYU [PR #1](https://github.com/YvanCastilloQuezada/SCC-CAYU/pull/1) adds a local Unix socket gateway and native CAYU task/worker for `scc.opportunity.evaluate`. It includes task submission, task inspection, artifact readback, a five-agent workflow and dual-GPU model preflight. This is a **specific opportunity workflow**, not the generic HTTP resource-router adapter specified by this document.

The PR is open, not merged, and GitHub reports it not mergeable. CI run 50472927251 has successful OPC-agent and CAYU-app jobs, but host-level GPU/E2E acceptance remains pending. Do not mark the generic adapter or integration contract as implemented because this specialized path exists in a PR.

Security limitation: the IPC gateway's `SO_PEERCRED` check authenticates a Unix UID, not a specific process or human. SCC must authenticate the caller and verify the exact authorization receipt before submitting. Same-UID processes can connect.

### 15.2 SCC authenticated Copilot and governed dispatch path

SCC [PR #7](https://github.com/YvanCastilloQuezada/SCC/pull/7) and its stacked descendants #13, #15, #16 and #17 contain a broader SCC-side implementation candidate:
- principal-scoped Copilot sessions and HTTP operations;
- CAYU IPC transport and independent opportunity evidence verification;
- authorization and fenced dispatch-intent lifecycle;
- artifact readback and atomic budget settlement;
- HMAC-signed workload credentials in PR #15 and negative authentication tests in PR #16;
- federated peer trust and budget attribution projection in PR #17.

These are stacked PRs and are not merged into SCC main. PR #13's latest additions and PR #15–#17 tests have explicit pending-validation caveats in their PR descriptions. The older PR #7 CI claim must not be inherited as proof for later commits/tests.

### 15.3 Version and interface reconciliation required

SCC PR #7's changed-file inventory includes `vendor/cayu/0.27.0`, while its PR summary refers to CAYU 0.28.0 and the SCC-CAYU PR #1 targets 0.28.0. This is a material version discrepancy. Resolve it by identifying which vendored source, lockfile, runtime package and adapter are actually used by the SCC branch before declaring compatibility. Do not silently treat vendored 0.27.0 source as 0.28.0.

### 15.4 Revised status

| Element | Status |
|---|---|
| Logical SCC/CAYU responsibility contract | Proposed and documented |
| Upstream CAYU 0.28.0 HTTP resource-router seam | Source-inspected; generated-app mount not proven |
| Opportunity-specific CAYU IPC/task/worker | Implemented in open SCC-CAYU PR #1; not merged; host E2E pending |
| SCC Copilot HTTP/session implementation | Present in open SCC PR #7 branch |
| SCC governed dispatch/evidence/budget reconciliation | Present in stacked open SCC PR #13 branch |
| Signed workload authentication | Present in stacked open SCC PR #15; PR #16 adds negative tests; latest test execution pending |
| Federated peer trust | Present in stacked open SCC PR #17; tests pending per PR description |
| Generic adapter conformance across arbitrary workload types | Not established |
| Transversal Copilot production acceptance | Not established |
| Universal Project Director E2E | Not established |

The canonical cross-repository status and next audit targets are maintained in [DOCUMENTATION-AND-EVIDENCE-INDEX.md](DOCUMENTATION-AND-EVIDENCE-INDEX.md). Read it before repeating repository searches.
