# SCC–CAYU Dispatch Lifecycle, Receipt and Reconciliation Contract

**Contract ID:** scc.cayu.dispatch_lifecycle_receipt  
**Version:** 1.0.0  
**Status:** implementation-aligned integration contract; full cross-process acceptance open  
**Owners:** SCC Governance (authorization/reconciliation), CAYU 0.28.0 (task/worker/receipt)  
**Related contracts:** C13–C15 in SCC-CAYU-15-CAPABILITY-CONTRACT-REGISTRY.md; SCC-WORKLOAD-IDENTITY-CONTRACT.md

## 1. Purpose

Define one governed operation from SCC authorization through CAYU native task execution and back to SCC reconciliation. This contract closes the interface between Snapshot/authorization/intent, workload identity, dispatch adapter, native worker, receipt and evidence verifier.

It does not define a second task engine, authorization, approval, receipt store or memory store. SQLite remains the persistence technology. SCC and CAYU keep separate authoritative databases; neither opens the other's database directly.

## 2. Authority and lifecycle

| Concern | Authority |
|---|---|
| Project/request scope, Snapshot and digest | SCC |
| Human decision and original execution authorization | SCC |
| Dispatch intent, expiry, revocation and policy | SCC |
| Workload identity and motor binding | SCC |
| Claim lease and fencing ownership | SCC |
| Native task/session/worker state | CAYU 0.28.0 |
| Artifact bytes and CAYU execution receipt | CAYU 0.28.0 |
| Receipt verification and business reconciliation | SCC |

Lifecycle:
1. SCC persists exact project Snapshot and digest.
2. SCC issues the original authorization bound to that Snapshot/digest/scope and creates the dispatch intent.
3. CAYU dispatcher consumes the existing intent and original authorization. It must not create a second authorization.
4. Verified workload claims the intent using the SCC workload identity contract.
5. Dispatcher marks submission started and records runtime submission with fencing token.
6. CAYU creates or replays one deterministic native task with immutable input.
7. Independent CAYU worker verifies SCC authorization before inference/execution.
8. CAYU persists terminal task, artifact and receipt.
9. SCC performs authenticated readback, independently verifies receipt/artifact/usage and reconciles the intent.
10. If acknowledgement is ambiguous, recovery uses the same intent, original authorization and deterministic task identity.

## 3. Correlation envelope

The operation must preserve a single correlation chain:
- project_id, request/operation ID and run_id;
- snapshot_id and snapshot_digest_sha256;
- original authorization_id or canonical authorization reference;
- dispatch_intent_id and request digest;
- verified issuer, principal_id, motor_id and SCC-derived workload identity reference;
- claim generation/fencing token and runtime submission identity;
- CAYU task ID and runtime execution ID;
- receipt ID/version and receipt digest;
- artifact ID, content digest and verified bytes;
- measured input/output/total usage and usage provenance;
- reconciliation decision, evidence digest and timestamps.

No correlation field may be reconstructed from untrusted task content if the authoritative SCC or CAYU record exists. Receipt and artifact references must agree across intent, task result, artifact projection and SCC verifier.

## 4. Dispatch idempotency

- Stable dispatch intent and operation identity are used for initial submission and replay.
- Exact replay returns the same CAYU task ID and does not create a duplicate task or authorization.
- Reusing an operation ID with a changed payload/digest is rejected.
- Timeout or lost response means submission state is unknown, not failed.
- Recovery claims use the existing intent, lease and fencing protocol.
- A stale claim generation cannot mutate current intent state.
- A second authorization is prohibited as a recovery shortcut.

## 5. Workload execution

CAYU worker is a separate OS process from CAYU HTTP and SCC HTTP. It opens the same file-backed CAYU SQLite stores and ArtifactStore directory as CAYU HTTP; SCC uses its own persistent SQLite database.

Before model/tool execution, the worker must validate exact SCC authorization and intent, Snapshot ID/digest, request/resource scope, worker claim/fencing generation, verified workload identity reference and executor identity, policy/expiry and capability/model constraints.

Test-only scripted providers may make the workflow deterministic. They must be clearly marked as test fixtures and must not be described as real model inference or GPU execution.

## 6. Receipt v2 minimum binding

The durable receipt must bind at minimum: CAYU task/runtime execution identity; dispatch intent and original authorization reference; Snapshot ID and digest; workload identity reference and executor identity derived from SCC-authenticated claim; artifact ID, content digest and publication status; measured usage and provenance; receipt schema/version and creation time.

SCC verifies the receipt against persisted intent, immutable authorization, append-only runtime-submission evidence and artifact bytes read back from CAYU. A mutable claim-owner field alone is insufficient where recovery may overwrite it; verifier must use durable submission identity/event evidence.

## 7. Reconciliation

Reconciliation is performed by SCC using a human/governance principal with required reconciliation permission. Worker identity is not human acceptance authority.

SCC verifies exact intent; unchanged Snapshot/digest/authorization; CAYU task equals recorded runtime submission; claim generation and executor identity match durable SCC evidence; receipt fields/digest match; artifact bytes match content digest; dossier evidence is complete; measured usage is within authorized limits; and no duplicate authorization/task/settlement exists.

Reconciliation records a durable result. Worker completion is not business acceptance; artifact publication is not SCC reconciliation.

## 8. Process and persistence requirements

The acceptance harness uses three independent OS processes: SCC HTTP service, CAYU HTTP service and CAYU native worker.

It uses isolated file-backed SQLite databases for SCC and CAYU and a persistent CAYU artifact directory. Tests prove processes do not share Python objects and records remain readable after restart.

Do not use PostgreSQL. Do not open the other system's SQLite file as a shortcut. Cross-system communication is through authenticated APIs.

## 9. Recovery and crash matrix

Test interruption after SCC authorization/intent persistence; after CAYU accepts dispatch but before acknowledgement; after claim; after submission-started; after runtime-submission; after artifact publication; and after readback but before SCC reconciliation commit.

For each point, restart relevant processes against same SQLite files and verify no second authorization, no duplicate task, stale fencing generation rejected, same task/intent/receipt correlation retained, and eventual reconciliation or explicit durable blocked/unknown state.

## 10. Acceptance criteria

C15 is accepted only when one automated reproducible test executes the complete lifecycle through real HTTP endpoints and an independent worker process, then records process IDs/roles and startup evidence; SCC/CAYU SQLite paths and readback evidence; Snapshot/auth/intent/task/claim/receipt/artifact IDs and digests; exact replay returning same task ID; terminal worker outcome; authenticated artifact readback and digest verification; SCC reconciliation result; restart/recovery evidence.

Mocked helper tests and three-process startup tests are necessary component tests, not C15 acceptance. Passing CI for unit/component tests does not replace this run.

## 11. Failure semantics

Any missing or mismatched authorization, Snapshot, digest, workload identity, fencing token, task, receipt, artifact, usage or evidence blocks reconciliation. An unavailable service yields pending/unknown, never inferred success. Preserve durable diagnostics and do not mint replacement authorization automatically.

## 12. Implementation mapping

- SCC API and workload verifier: packages/scc_governance/src/scc_core/api.py and workload_auth.py.
- Motor registry: packages/scc_governance/src/scc_core/motor_registry.py.
- CAYU client: packages/opc_agents/src/opc_agents/scc_dispatch.py.
- CAYU dispatch: cayu-app/operations/opportunity_dispatch.py.
- CAYU worker: cayu-app/operations/opportunity_worker.py.
- SCC evidence verifier: cayu-app/operations/opportunity_reconciliation.py.
- Three-process harness: cayu-app/e2e_support/.

This mapping identifies implementation locations; it is not a claim that the entire contract has passed E2E.