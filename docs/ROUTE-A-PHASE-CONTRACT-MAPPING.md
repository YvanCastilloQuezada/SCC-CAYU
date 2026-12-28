# Route A — canonical phases and evidence contracts

**Canonical sequence:** exactly twelve phases. This mapping supersedes earlier lifecycle mappings that placed authorization in A11 or QCID acceptance in A12.
**Authority:** SCC governs and authorizes; CAYU 0.28.0 is the sole operational engine.
**Safety:** no second authorization, duplicate dispatch, automatic acceptance from worker output, or production enablement from CI alone.

| Phase | Canonical name | Required outcome and gate |
|---|---|---|
| A1 | Recepción y continuidad | Request, sponsor, mandate and intake evidence persisted. |
| A2 | Investigación y clasificación | Research, user segments, sources, alternatives and limitations. |
| A3 | Discovery | Problem and opportunity evidence consolidated. |
| A4 | Prefactibilidad | Early option and viability assessment. |
| A5 | Factibilidad | Technical, economic, operational, legal and delivery feasibility. |
| A6 | Decisión SCC | Human SCC decision bound to exact project/request and dossier digest. |
| A7 | Definición y planificación | Requirements, scope, UX/UI, architecture, ADRs, plan, acceptance criteria and reviewed design package. |
| A8 | Snapshot y autorización | Immutable Project Context Snapshot; digest verified; one active ALLOW authorization bound to exact project/request/Snapshot/digest. |
| A9 | Dispatch y ejecución | Existing authorization consumed by one SCC intent; CAYU native task completes; runtime identity, worker identity and fencing token match. |
| A10 | Resultados y evidencia | SCC persisted execution verification and durable receipt/evidence references match the exact A9 intent, task and Snapshot. |
| A11 | QCID y aceptación | Independent QCID PASS, independent execution verifier and separate authenticated SCC acceptor; immutable acceptance readback. |
| A12 | Replanificación y continuidad | Explicit CONTINUE, REPLAN or CLOSE decision with evidence references and predecessor A11 digest. |

## Canonical implementation mapping

| Phase | Code contract | Enforcement |
|---|---|---|
| A1–A7 | DesignStandard evidence and SQLiteRouteALedger.accept_design_phase(); A6 has the canonical human decision check. | Evidence digest, request scope, actor independence and sequential predecessor checks. |
| A8 | route_a_a11.authorize_route_a_execution() and SQLiteRouteALedger.accept_authorization_phase(). Historical module/class import remains for compatibility; canonical gate is A8. | A1–A7 accepted; persisted Snapshot digest and request scope; one idempotent SCC ALLOW authorization; A8 evidence recorded. |
| A9 | SQLiteRouteALedger.accept_design_phase() dispatch branch. | Exact accepted A8 authorization; CAYU intent SUCCEEDED; exact runtime/task/request digest; CAYU runtime name; executor and fencing token read from persisted intent. |
| A10 | SQLiteRouteALedger.accept_design_phase() results branch and DesignStandardStore.get_execution_verification(). | Persisted verification matches exact Snapshot, authorization and intent; receipt reference and evidence digest match persisted verification. |
| A11 | QCID/acceptance coordinator in route_a_a12.py (legacy module name retained). | Exact A8 authorization, A10 results record, intent and Snapshot; independent QCID PASS; separate verifier and acceptor; durable acceptance readback. |
| A12 | finalize_route_a_continuity() in route_a_a12.py. | Requires accepted A11; persists explicit continuity decision, evidence references and A11 predecessor digest; exact replay is idempotent. |

## DesignStandard phase indexes

DesignStandard is zero-based while the canonical ledger is one-based:
- index 7 = A8 authorization evidence;
- index 8 = A9 dispatch/execution evidence;
- index 9 = A10 results/evidence;
- index 10 = A11 QCID/acceptance;
- index 11 = A12 continuity.

Formal design review and frozen technical design baseline are A7 package substeps, not substitutes for A9 execution or A10 runtime evidence.

## Non-bypass invariants

1. A8 does not authorize unless A1–A7 are accepted for the exact project/request.
2. A9 cannot be accepted from a CAYU response body alone. It reads the persisted SCC intent and authorization.
3. A10 cannot be accepted from task status alone. It reads persisted SCC verification and requires exact receipt/evidence identity.
4. A11 cannot authorize or dispatch. It only verifies completed execution and accepts independently.
5. A12 cannot create an authorization, task or dispatch. It only records a continuity decision after A11.
6. Changed digests, project/request drift, stale fencing, duplicate identities or mismatched receipts fail closed.
7. Routes B and C retain their own contracts and cardinalities; Route A numbering is not projected onto them.

## Verification status

Source changes and targeted CI are in progress. A successful unit/job suite only proves covered contracts. It does not prove the full independent-process SCC HTTP → CAYU HTTP → native worker → durable receipt → readback → QCID → acceptance → continuity E2E.

Do not declare A8–A12 E2E complete, merge PR #1, or enable production until the full chain is demonstrated on one exact commit SHA with durable evidence and recovery/replay checks.