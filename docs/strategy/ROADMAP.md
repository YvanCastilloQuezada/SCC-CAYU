# Roadmap

## Phase 0 — Basic foundation and documentation
- [x] Consolidate strategic vision and intended uses.
- [x] Document SCC/CAYU/OpenCode responsibility boundaries.
- [x] Document multi-runtime strategy.
- [x] Document capability ecosystem.
- [x] Document product portfolio and maturity levels.
- [ ] Reconcile this baseline with existing architecture documents.
- [ ] Link strategy documents from repository root README.

## Phase 1 — Runtime and capability qualification

### Kallam
- [ ] Verify source repository and license.
- [ ] Inspect durable thread/run stores, lease implementation and transitions.
- [ ] Test restart and recovery with a harmless local task.
- [ ] Test concurrent ownership and duplicate tool-call behavior.
- [ ] Test local OpenAI-compatible inference.
- [ ] Verify cancellation and uncertain side-effect reconciliation.

### Forge
- [ ] Inspect OpenCode adapter and subprocess boundaries.
- [ ] Determine configuration and workspace isolation.
- [ ] Verify structured result and evidence extraction.
- [ ] Test interrupted execution and recovery.
- [ ] Determine whether stages can be invoked without autonomous parallel authority.

### Animus Forge
- [ ] Inspect provider configuration and local OpenAI-compatible support.
- [ ] Map components against CAYU, Ruflo, Harness² and SCC.
- [ ] Review self-improvement approval and rollback.
- [ ] Select components only for demonstrated gaps.

### Evaluation
- [ ] Use actual Coder Eval executable path and inspect task format.
- [ ] Inspect AgentBench initialization side effects/configuration.
- [ ] Define one canonical task battery and map it to each evaluator.
- [ ] Disable telemetry and external services.
- [ ] Configure Docker isolation before untrusted coding tasks.
- [ ] Compare models with identical tasks and resource budgets.

## Phase 2 — Common runtime and capability contracts
- [ ] Define runtime adapter interface.
- [ ] Define task identity, idempotency and authorization propagation.
- [ ] Define execution state/events.
- [ ] Define output, artifact and evidence contract.
- [ ] Define cancellation and recovery semantics.
- [ ] Define usage/cost metering and unknown-value semantics.
- [ ] Define capability declaration and registry ownership.
- [ ] Check CAYU 0.28.0 native support before implementation.

## Phase 3 — First end-to-end demonstration
Use the scientific calculator task:
- [ ] SCC receives and authorizes the task.
- [ ] CAYU plans and selects OpenCode.
- [ ] Gemma 12B Q6 and Gemma E2B Q6 run separately under equivalent conditions.
- [ ] Agents implement the specified scientific calculator.
- [ ] Tests verify numerical behavior, edge cases and input validation.
- [ ] Independent review examines evidence and risks.
- [ ] Coder Eval and/or AgentBench capture results.
- [ ] SCC receives artifacts, test output, traces and usage evidence.

No GPU performance, model superiority or runtime recovery claim is accepted without an actual run.

## Phase 4 — AI Software Factory basic version
- [ ] Requirements intake.
- [ ] Architecture/planning.
- [ ] OpenCode implementation.
- [ ] Testing and independent review.
- [ ] Security preflight.
- [ ] Artifact/report handoff.
- [ ] Governed release gate.

## Phase 5 — Internal OPC operations
- [ ] Select low-risk, measurable workflows.
- [ ] Establish financial and legal approval boundaries.
- [ ] Introduce commercial and administrative workflows.
- [ ] Measure time saved, errors, cost and owner intervention.
- [ ] Expand only after measured value.

## Phase 6 — Vertical product pilots
- [ ] ARE Project Intelligence.
- [ ] Urban Intelligence.
- [ ] WebAR Station Management.
- [ ] AI Research Operations.

## Phase 7 — Hardening and productization
- [ ] Threat model and attack-surface review.
- [ ] Authentication, authorization and secret management.
- [ ] Runtime isolation and network egress.
- [ ] Backup and recovery drills.
- [ ] Observability, retention and privacy policy.
- [ ] Load, concurrency and failure testing.
- [ ] Upgrade, rollback and support procedures.
- [ ] Commercial and licensing review.

Do not skip qualification and governance gates to accelerate the roadmap.
