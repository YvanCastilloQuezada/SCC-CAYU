# SCC–CAYU Integration Contract

**Status:** Historical logical contract — superseded for implementation status by the integrated SCC/CAYU code path documented in PR #32 and the root master plan  
**Version:** 0.1.0-draft  
**Date:** 2026-12-21  
**Scope:** Governance-to-runtime boundary for SCC and CAYU 0.28.0

 > **Precedence notice (2026-12-23):** this file records the original logical contract and is retained as design provenance. Its blanket “not implemented” status is obsolete. The current implementation/evidence baseline is the root `00-SCC-CAYU-REFINAL.md` and PR #32. Do not use this document to recreate a dispatcher, worker, registry, authorization flow, or task lifecycle. Where this contract's generic examples differ from the concrete integrated path, the concrete code and current acceptance evidence govern.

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


## Current-state reconciliation (2026-12-23)

The original draft status is historical. The project has since developed workload identity, governed dispatch, native CAYU worker integration, and receipt correlation in its consolidated implementation line. The current code path and validation boundary are recorded in PR #32 and in the root master plan.

The enduring contract constraints remain:
- SCC is the sole governance authority.
- CAYU 0.28.0 is the sole operational engine.
- Dispatch consumes the single existing authorization tied to the exact Snapshot/digest.
- No second authorization is created during dispatch or recovery.
- The native CAYU task/worker lifecycle remains authoritative.
- Receipt evidence binds Snapshot, digest, authorization, intent, executor identity, native task and runtime execution.
- Retry/recovery reconciles existing execution identity and must not create duplicate work.
- The E2E acceptance boundary is not waived by this update; implementation status and production acceptance remain separate.

The source mapping in this document is not a license to implement a second integration based on generic proposed operations. Follow the current root master plan and PR #32.


## Vigencia de implementación — 2026-12-23

Este documento conserva el contrato lógico de origen y sus ejemplos conceptuales. Su estado histórico no debe confundirse con ausencia de implementación: la integración posterior está descrita en `00-SCC-CAYU-REFINAL.md` y en el expediente `00-RUTA-COMPLETA-E2E-SCC-CAYU.md`. El PR #32 contiene la línea concreta de integración y pruebas cross-process. No crear otro dispatcher, worker, registro de identidad ni autorización para satisfacer los ejemplos de este documento.

El contrato lógico sigue siendo válido en lo que no contradiga la implementación vigente: SCC conserva autoridad de gobierno; CAYU 0.28.0 conserva el runtime; una autorización se vincula al Snapshot/digest exacto; la ejecución y los recibos deben ser idempotentes y correlacionados. La E2E completa y la preparación productiva no se consideran aprobadas hasta contar con la evidencia definida en el expediente vigente.


## Native task-creation operation contract

The SCC adapter must bind the exact authorization, Snapshot digest, Dispatch Intent, approved motor and stable operation ID to CAYU's native `TaskCreationOperation`. The public scoped `POST /tasks` route currently calls `TaskStore.create_task`, not `create_task_operation`; the adapter must not claim durable replay or exactly-once behavior based only on a deterministic task ID. A supported public CAYU host API/route must expose the native receipt, and SCC must correlate it to the original intent. No private-store access or second dispatch ledger is permitted.
