# OPC Agent Catalog and Committee — SCC/CAYU

Defines 16 organizational roles, 23 software lifecycle roles and 22 dynamic domain specialists. It also provides a bounded multi-agent committee and CAYU integration seams.

## Responsibility boundaries

- OPC defines organizational structure, positions and responsibilities.
- SCC governs business objectives, project portfolio, financial budgets, risks, approvals, oversight and acceptance.
- CAYU 0.28.0 owns runtime execution: agents, models/providers, tasks, workers, tools, memory, sessions and recovery.

A catalog entry is not a deployed or authorized runtime agent. The deterministic keyword selector is a routing baseline, not a validated semantic classifier.

## Committee behavior

The initial analyst set excludes the Red Team and moderator control roles. A GO now requires successful independent analysis from all five core disciplines, completion of every Red Team round and a right of reply from every participant, in addition to structured evidence and no unresolved questions. Failure of the Red Team or incomplete replies downgrades GO to PIVOT. These are execution-completeness gates, not proof that model claims are true.


`OpportunityCommittee` performs independent specialist analysis, up to two adversarial rounds, a right of reply for each participant, and moderator synthesis. Output includes individual opinions, disagreements, evidence claims, assumptions, risks, unresolved questions, recommendation (GO/NO_GO/PIVOT), timestamp and SHA-256 digest. Model fields are normalized at the boundary: malformed strings/mappings are not treated as arrays, and evidence records must be objects. A GO recommendation is downgraded to PIVOT when structured evidence is absent or unresolved questions remain.

The digest detects changes only if the expected digest is retained independently; it does not make storage immutable. Evidence returned by models is a claim until its source is independently checked. The committee may recommend NO_GO and cannot approve investment or commit funds.

## When CAYU should invoke it

`should_invoke_committee` triggers only for an explicit committee request, investment/idea evaluation intents, pre-investment lifecycle gates, or immediately before development budget commitment. Ordinary conversation does not trigger the committee.

`maybe_enqueue_committee(event, enqueue_task)` is the integration seam for CAYU's native task queue. `handle_committee_task(payload, invoke_agent)` is the handler seam for CAYU's native agent invocation facility. CAYU must inject these callables through its documented public extension point.

## Validation

From this directory:

```bash
PYTHONPATH=src python -m pytest -q
```

## Integration limitation

The package continues to use CAYU's public 0.28.0 interfaces. The earlier statement that the generated application extension point had not been inspected is superseded by the native application integration candidate in this PR: `cayu-app/integrations/ipc_server.py`, `cayu-app/operations/opportunity_tasks.py`, `cayu-app/operations/workers.py` and the composition in `cayu-app/app.py`. This wiring is PR-only, not part of `main`, and remains subject to PR review and host-level acceptance. The package modules do not authenticate SCC principals or grant governance authority.

## Stage 1 — Preliminary study

The Stage 1 contract is implemented in `preliminary_study.py`. It turns the Stage 0 idea into an early discovery dossier: problem statement, context, target users, current alternatives, hypotheses, findings, evidence register, constraints, preliminary risks, critical unknowns and recommended next steps.

Findings must reference existing evidence when marked SUPPORTED. PARTIALLY_SUPPORTED and UNKNOWN findings, unverified evidence or critical unknowns keep the dossier CONDITIONAL. An UNSUPPORTED finding blocks the stage. Only a complete dossier can be submitted for SCC review and may recommend entry to Stage 2. This is not market validation, legal certification, feasibility or investment approval. Funding remains disabled. The SCC review is digest-bound; reviewer authentication remains outside this package.

See `docs/STAGE_01_PRELIMINARY_STUDY.md`. The OPC-agent package test suite was executed by GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; both package jobs completed successfully. This is CI evidence, not a local host or live-runtime test. Re-run the suite after subsequent branch changes before merge.

## Stage 3 — Product preliminary design

The Stage 3 contract is implemented in `product_blueprint.py`. It builds a versioned product anteproject containing problem, value proposition, target users, scope/exclusions, requirements and acceptance criteria, conceptual architecture, user journeys, constraints, assumptions, risks, open questions and traceable evidence references.

Entry gates require the complete Stage 2 pre-investment dossier and its verified SCC APPROVED review. Stage 3 rejects manually supplied recommendations or viability states that do not exactly match the approved Stage 2 dossier. The entry gate is digest-bound to the exact Stage 2 record. Its four viability statuses come from that record. GO with all four statuses VALIDATED yields READY_FOR_SCC_REVIEW; PIVOT yields REVISION_REQUIRED; NO_GO yields BLOCKED. Conditional, failed or unassessed viability prevents a ready baseline. Validation also enforces collection shapes, unique identifiers, scope consistency, requirement-to-user/evidence traceability, component-to-requirement traceability, valid dependencies and an acyclic conceptual architecture.

SCC approval is a separate `scc.product_blueprint.review.v1` record bound to the exact blueprint digest. It supports acceptance, conditional acceptance, changes requested and rejection. The trusted SCC authorization boundary must supply reviewer_ref; this package does not authenticate reviewers. Neither blueprint nor review authorizes funding. Evidence references remain unverified until checked at source.

See `docs/STAGE_03_PRODUCT_BLUEPRINT.md`. The OPC-agent package test suite was executed by GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; both package jobs completed successfully. This is CI evidence, not a local host or live-runtime test. Re-run the suite after subsequent branch changes before merge.


## Stage 4 — Feasibility

The Stage 4 contract evaluates five mandatory dimensions: commercial, technical, legal, financial and operational. It compares explicit alternatives, records costs and durations, captures dimension methods/findings/assumptions/risks/mitigations, and supports sensitivity cases and financial indicators. Its output is linked to the exact Stage 3 blueprint digest.

A FAILED dimension or CRITICAL finding yields NOT_FEASIBLE. CONDITIONAL or NOT_ASSESSED dimensions prevent a feasible baseline. Only five VALIDATED dimensions without CRITICAL findings yield FEASIBLE_FOR_SCC_REVIEW. This is a dossier status, not SCC investment approval. The contract does not verify external evidence or calculate/validate financial models; financial indicators must be supported by reproducible analysis. SCC review is required, and funding is never authorized by this package.

See `docs/STAGE_04_FEASIBILITY.md`. The OPC-agent package test suite was executed by GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; both package jobs completed successfully. This is CI evidence, not a local host or live-runtime test. Re-run the suite after subsequent branch changes before merge.


## Stage 2 — Pre-investment

The Stage 2 gate consumes a digest-verified committee result, four mandatory viability assessments (commercial, technical, legal and financial), and a traceable evidence register. Evidence distinguishes PRIMARY, SECONDARY, ESTIMATE and ASSUMPTION records, with explicit verification states and source limitations. A validated dimension must reference existing evidence. Unverified evidence, unresolved critical unknowns, conditional assessments or committee questions prevent GO and force PIVOT; a failed dimension or committee NO_GO blocks the opportunity.

SCC records a separate decision bound to the exact dossier digest. The dossier recommendation is not an investment approval, and funding/external side effects remain disabled. Reviewer authentication and authorization remain responsibilities of SCC's trusted boundary.

See `docs/STAGE_02_PREINVESTMENT.md`. The OPC-agent package test suite was executed by GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; both package jobs completed successfully. This is CI evidence, not a local host or live-runtime test. Re-run the suite after subsequent branch changes before merge.

## Route B — Existing product intervention

Route B is a separate seven-stage lifecycle for products that already exist. Its sequence is B1 diagnosis/discovery, B2 condition and viability, B3 intervention strategy, B4 target architecture and plan, B5 controlled execution, B6 validation/acceptance, and B7 operations/evolution.

The lifecycle contract is implemented in `src/opc_agents/route_b.py`, with tests in `tests/test_route_b.py` and the process definition in `../../docs/ROUTE_B_EXISTING_PRODUCT.md`. Every stage has a digest-bound predecessor gate and requires evidence references for each mandatory deliverable. B1 is read-only; B3 requires an explicit strategy; B5 records controlled changes with test and rollback references; B6 validates the accepted B5 change set. External-effect changes require human authorization references and remain unauthorized by this package.

These contracts do not scan repositories, verify evidence authenticity, execute changes, run tests, migrate production data, deploy, authenticate SCC reviewers or persist audit records. Those capabilities must be connected through SCC governance and CAYU's documented runtime APIs before claiming an operational Route B.


### Lifecycle hardening gates

Route A stages 5–10 require every deliverable and milestone evidence reference to resolve in the stage evidence register. Deliverables must contain substantive content, not placeholders. Lifecycle timestamps are timezone-aware.

Route B stages B1–B7 use a separate product-intervention chain. Evidence IDs and source references must be unique and resolvable; timestamps include an explicit timezone; B5 test references must resolve to verified evidence; B6 must enumerate every B5 change through `validated_change_ids`. These are structural controls only: SCC must authenticate reviewers and independently verify evidence provenance, while CAYU performs authorized execution.


## SCC Governance Gate — persistent decision ledger

`governance_gate.py` introduces an SCC-owned SQLite decision ledger and a fail-closed transition authorization query. It persists project/request/route/stage scope, the exact dossier SHA-256, the human decision, rationale, actor reference, timestamp and a record digest. SQLite triggers reject ordinary UPDATE and DELETE statements; idempotency keys prevent duplicate decision writes and reject key reuse with different decision content.

The gate requires an injected `PrincipalResolver`. The resolver is the security boundary: it must validate the actual SCC session/token and return authoritative principal type, roles and project grants. This package does not implement login, token issuance, session revocation, MFA or identity federation. Never construct a Principal from untrusted request-body fields. Agent principals are rejected for human approvals.

`authorize_transition` checks the authenticated transition principal, project grant, decision status, route, stage, request and exact dossier digest. It is a persistence/authorization primitive; lifecycle builders are not yet wired to call it automatically. The SCC API/service layer must invoke it immediately before committing a stage transition. Database file permissions, backups and external tamper-evident replication remain deployment responsibilities; SQLite triggers are not protection against an administrator who can alter the database schema or file.

Nine focused tests are authored for identity rejection, project scope, exact-digest binding, rejected decisions, idempotent retries, append-only SQL guards and route-stage bounds. The OPC-agent package test suite was executed by GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; both package jobs completed successfully. This is CI evidence, not a local host or live-runtime test. Re-run the suite after subsequent branch changes before merge.


### Persisted lifecycle transition gate

The Governance Gate now includes `commit_transition` and `list_transitions`. A transition is written to a separate append-only SQLite table only after `authorize_transition` validates an APPROVED decision bound to the exact project, request, route, stage and dossier digest. The transition record retains the approval-record digest, actor, timestamp and its own SHA-256 digest. Transition idempotency keys prevent duplicate commits; the audit reader recomputes transition digests and fails closed on detected alteration.

This is still a package-level service, not an HTTP endpoint or automatic hook inside every lifecycle operation. The SCC application service must call it within its authoritative transition workflow. It must not mark a stage as advanced before this call succeeds. The SQLite transaction is committed explicitly; tests now cover durable decision writes, tamper detection, transition persistence, idempotency, rejected approvals and append-only transition storage. The OPC-agent package test suite was executed by GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; its package job completed successfully. This is CI evidence, not a local host or live-runtime test. Re-run after subsequent branch changes before merge.


### Central lifecycle governance service

`lifecycle_service.py` composes the existing Route A (stages 1–10) and Route B (stages B1–B7) dossier/review verifiers with `SQLiteGovernanceStore.commit_transition`. Its `LifecycleGovernanceService.advance(...)` operation:

1. Resolves the route and stage to the existing contract verifier.
2. Rejects an invalid dossier or a review that does not verify against that exact dossier.
3. Requires an acceptance decision appropriate to that route/stage (APPROVED for A1/A2; ACCEPTED for A3/A4/A5–A10 and B1–B7; conditional acceptance is retained as a distinct accepted decision).
4. Extracts the dossier's project, request and digest and asks the Governance Gate to verify the separate human SCC APPROVED decision for that exact scope.
5. Persists the transition through the append-only transition ledger. If authorization or persistence fails, the service does not report a successful transition.

The review contract and the Governance Gate decision are deliberately separate records. A review object is not proof of reviewer identity; the injected `PrincipalResolver` remains responsible for authenticating the human principal. This service does not authorize funding, purchases, publication, deployments or other external effects and does not invoke CAYU workers.

Tests in `tests/test_lifecycle_service.py` exercise the orchestration with injected contract verifiers and a real SQLite governance store. The OPC-agent package test suite was executed by GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`; its package job completed successfully. This is CI evidence, not a local host or live-runtime test. Re-run after subsequent branch changes before merge. The service is package-level; it is not yet wired into a live SCC HTTP/API request path or a durable project-state repository.


## Central OPC Agent Director

One OPC-wide Director serves concurrent projects through project-isolated contexts. It reuses the existing organizational, software lifecycle and dynamic specialist catalog; it does not create duplicate specialist agents or a second execution runtime.

The implementation is in `src/opc_agents/agent_director/`. It defines immutable project context, catalog-derived agent profiles, contextual overlays, prompt manifests, assignments, structural prompt test results and director decisions. Prompt compilation composes immutable role identity, project context, specialized directives, task requirements and governance/security controls. Manifests are versioned and SHA-256 content-addressed.

The Director cannot grant permissions, select unauthorized tools, approve work or perform external side effects. SCC remains authoritative for policy and approvals; CAYU remains the only execution runtime. Project-specific context is carried in each manifest and assignment and must not be shared through mutable global prompt state.

See `AGENT_DIRECTOR.md` for usage and limitations. Tests are in `tests/test_agent_director.py`.


### Governed specialist creation
The central Agent Director can propose a new highly specialized role when the catalog has a genuine capability gap; the owner or Product Owner can request one. Definitions remain `PROPOSED` until an independently authenticated, project-scoped SCC human decision is validated. A proposal never starts an agent or grants permissions, tools, models, budgets or external-action authority. See `AGENT_DIRECTOR.md` and `src/opc_agents/dynamic_agents.py`.


## Agent lifecycle and initial formulation

See [AGENT_LIFECYCLE.md](AGENT_LIFECYCLE.md). A specialist request begins with a mandatory
problem/outcome formulation: problem statement, expected outcome, required knowledge,
integrations, data domains, constraints, exclusions and measurable success metrics.
The package exposes this as AgentIntake.

The operational lifecycle journal and SCCDecisionPort are implemented in
agent_lifecycle.py. The adapter is an explicit contract and must be backed by SCC's
real authenticated decision service before production use. No real SCC API adapter or
CAYU 0.28.0 worker registration is claimed yet. The focused tests in
`tests/test_agent_lifecycle.py` is included in the OPC-agent package suite that passed in GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`. This does not prove local host or live-runtime behavior.


### Creation-stage workflow (identity deferred)

The creation phase now starts with a persisted AgentIntake before a specialist definition
can be proposed. AgentCreationWorkflow.formulate() records the problem, expected outcome,
knowledge, integrations, data domains, constraints, exclusions and measurable success
criteria. design_specialist() links the proposal to that intake and enforces matching
project, requester and request origin.

AgentDefinitionFactory.create_revision() creates a new immutable semantic version and
rejects non-increasing versions or project-scope changes. Previous versions remain intact;
a revision is a new PROPOSED definition and is not automatically approved or activated.

Identity/authentication and final SCC approval integration are intentionally deferred to
the later governance stage, as requested. Current creation-stage tests are authored in
`tests/test_agent_creation_workflow.py` is included in the OPC-agent package suite that passed in GitHub Actions run 50472927251 on commit `00f77a6bb43f004c7650bd717055a9f02d26881e`. This does not prove local host or live-runtime behavior.


## Five-phase opportunity evaluation

A separate, narrower opportunity-evaluation workflow is now defined in
`src/opc_agents/opportunity_contract.py` and
`src/opc_agents/cayu_opportunity_workflow.py`. It uses five participating agents:
strategic (`opc.strategy`), technical (`sdlc.technical_feasibility`),
economic-financial (`sdlc.financial_feasibility`), Red Team (`sdlc.red_team`)
and integrator (`sdlc.committee_moderator`).

The phases are: (1) three parallel independent assessments, (2) adversarial Red Team
review, (3) integrator synthesis, (4) deterministic digest and contract verification,
and (5) handoff of the verified dossier to SCC for a human governance decision.
The dedicated workflow does not replace the broader OpportunityCommittee.

The CAYU 0.28.0 app now registers the native scc.opportunity.evaluate task type
and a dedicated worker entrypoint. The worker owns the task lease, uses a stable
workflow session ID for WorkflowJournal replay, and publishes the verified dossier
through the registered local ArtifactStore environment.

The SCC-side authenticated ingress remains separate. SCC must authenticate the
request, verify its authorization receipt, and only then call the CAYU enqueue
adapter. The enqueue function is not an authorization mechanism and must not be
exposed directly to untrusted HTTP callers. See
docs/FIVE_PHASE_OPPORTUNITY_EVALUATION.md and docs/SCC_CAYU_OPPORTUNITY_WORKER.md.


## Specification Engineering (Route A/B/C)

The initial route-specific specification method and templates are maintained in
[`docs/specification-engineering/README.md`](../../docs/specification-engineering/README.md).
Use the matching template only after the canonical intake process has selected
the route:

- Route A: new product specification.
- Route B: existing-product baseline, impact analysis and target-state intervention.
- Route C: integrated specification that preserves NEW/EXISTING/SHARED workstream identity.

OPC specialists may draft and analyze specifications. Their output is a proposal:
it does not constitute SCC approval, a frozen Snapshot, execution authorization,
or dispatch. CAYU 0.28.0 remains the sole operational engine and SCC remains the
governance authority.

The shared Python interchange contract is
src/opc_agents/specification_contribution.py. It validates structured specialist
contributions and assembles a deterministic bundle for one project, request and
route. It enforces requirement/evidence references, cross-contribution dependency
resolution, globally unique requirement IDs and Route C workstream identity.

Route-aware prompt planning is implemented in
src/opc_agents/specification_prompt_plan.py. It uses the existing Agent Director,
catalog and compile_prompt() to compile a project-scoped prompt manifest and
assignment per requested section. It validates catalog membership, route, unique
section IDs and prompt manifests. It does not invoke a model or enqueue a CAYU task.

Both are seams, not a complete runtime workflow. Product-specification persistence,
CAYU task orchestration, route-native dossier adaptation and end-to-end
requirement-to-test evidence traceability remain pending. Tests are in
tests/test_specification_contribution.py and tests/test_specification_prompt_plan.py.


## Exact requirement-verification evidence binding

`specification_verification.py` defines the immutable `scc.specification.verification-link.v1` record. It binds one requirement result to project/request/route, contribution digest, CAYU task, planned test case, runtime execution, durable artifact identity/digest, execution-identity verification, terminal status and artifact readback.

`validate_verification_case_links()` is the stricter gate for a published verification plan: it requires exactly one link per planned `test_case_id`, rejects missing/unplanned/duplicate cases and verifies the contribution digest and full scope against the immutable `SpecificationTestCase`. Requirement-level coverage remains PASS-only and also requires verified execution identity, terminal SUCCEEDED and verified artifact readback.

This is a validation contract, not a runner. It does not launch tests, provision a sandbox, authenticate a process, create ArtifactStore records or submit SCC dispatch verification. Those integrations remain separate implementation work.


The verification-link contract also requires the exact CAYU `executor_id`, positive `claim_generation` and `artifact_store_id`. A boolean assertion that execution identity was checked is not sufficient on its own: the durable worker claim identity and the ArtifactStore namespace must be retained in the link. These fields must be copied from trusted CAYU task/result and ArtifactStore readback metadata, never generated from test input.


### Verification evidence adapter

`specification_verification.py` exposes `build_specification_verification_link()`. It accepts only the explicit `scc.specification.verification-task-result.v1` durable result and `scc.specification.verification-readback.v1` ArtifactStore readback. It binds the immutable planned case to task, runtime execution, CAYU executor/claim generation, ArtifactStore namespace/artifact ID and the SHA-256 of the bytes read back. A specialist contribution result (`scc.specification.execution-result.v1`) is rejected: contribution completion is not test execution. This is a contract adapter, not a runner, task type, API persistence path, cryptographic host attestation or SCC approval. No existing worker is relabeled as a verification runner.


### Trusted verification runner boundary

`specification_test_cases.py` now defines `SpecificationVerificationRunnerRegistry`, `SpecificationVerificationOutcome` and `execute_specification_test_case()`. A caller must inject an explicitly registered callable under the `scc.verification.runner.*` namespace. The case's acceptance criterion and verification method remain data; the registry does not evaluate them as code, import arbitrary modules or launch a shell. Outcomes are typed, tied to the exact planned case, bounded to 1 MiB of evidence and require a runtime execution ID. This is a runner boundary, not a production runner implementation: no concrete API/database/browser runner is registered by default, and no CAYU task/worker invokes it yet.


### Durable verification evidence publication

The existing `specification_verification.py` module now also exposes
`persist_specification_verification_evidence()`. It accepts only the durable
`scc.specification.verification-task-result.v1` contract, bounded evidence bytes
(up to 1 MiB), a content type and a trusted environment name. It derives a
stable artifact ID from the CAYU task/test-case pair, writes the evidence to the
CAYU ArtifactStore with task, case, scope, worker-claim and digest metadata, then
reads the exact artifact back and verifies bytes, identity and metadata before
returning the `scc.specification.verification-readback.v1` projection.

This helper closes only the ArtifactStore publication/readback seam. It does not
create a CAYU verification task, run a test, establish the task result or
authenticate a worker process. A dedicated verification task type/worker and a
trusted concrete runner are still pending; no production runner is registered.


### CAYU-owned verification execution identity

The runner outcome no longer accepts or declares `runtime_execution_id`.
`build_specification_verification_task_result()` creates the durable
`scc.specification.verification-task-result.v1` envelope from the immutable
planned case, runner outcome and trusted CAYU worker context. It binds
`runtime_execution_id` to the native `task.id`, and takes `executor_id` and
`claim_generation` from the active CAYU claim. Binary evidence remains outside
the JSON task result and is passed separately to ArtifactStore publication.
This helper is a contract boundary; the native verification task/worker still
needs implementation and must supply those values from the actual leased Task.


## 2026-12-29 — Native CAYU verification task boundary

Se añadió el primer flujo de ejecución aislado para casos de verificación de especificaciones:

- Contrato CAYU `scc.specification.verify` en `cayu-app/operations/specification_verification_tasks.py`. El schema es cerrado (`additionalProperties=false`) y limita la entrada a identidad de proyecto/solicitud/ruta/requisito, digest de contribución, caso planificado, criterio/método descriptivos y `runner_id`.
- El payload no admite comandos, scripts, URLs, módulos ni credenciales. No se interpreta `acceptance_criterion` ni `verification_method` como código.
- Enqueue idempotente con ID determinista ligado a proyecto, solicitud, ruta y `test_case_id`. Reusar el mismo ID con contenido distinto falla.
- Worker separado en `cayu-app/operations/specification_verification_worker.py`. Exige lease, worker owner y claim generation; resuelve el runner solo desde `SpecificationVerificationRunnerRegistry` inyectado por composición confiable; persiste bytes en ArtifactStore, valida readback y construye `SpecificationVerificationLink` antes de completar la tarea.
- `app.py` registra el nuevo task type. No reemplaza ni reutiliza `scc.specification.contribute`.
- Tests añadidos para schema cerrado, separación del task type, enqueue idempotente y allowlist.

Commits: `2f92b51003115cd59754d169bdb56c9e104daa52` (task contract), `da196c194255b78a8e0e7e7f1b8a65de90040e2f` (worker), `34730e49cf817425374572809fde349b737ddd62` (app registration), `455ce954097b78cf8808e63a53f489986bff6ad7` (focused tests).

### Límites que siguen abiertos

1. No se ha registrado un runner de dominio concreto en la composición del worker. El worker requiere un registry confiable inyectado; no hay fallback permisivo ni carga dinámica. Por ello, el task type está registrado, pero la ejecución productiva permanece deliberadamente cerrada hasta que se configure un runner validado.
2. El coordinador aún no encola automáticamente cada `verification_case` del bundle ni recoge sus links. La integración debe enlazar el plan publicado con una asignación explícita de runner por caso/requisito y correlacionar resultados durables.
3. Los tests añadidos no se han ejecutado localmente ni en CI en este incremento. No se afirma estado verde.
4. Esto no constituye aceptación QCID, aprobación SCC, Snapshot, autorización, dispatch ni E2E empresarial.

No habilitar producción ni fusionar PR #1.
