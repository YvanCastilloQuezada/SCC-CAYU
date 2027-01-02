# Roadmap

## Version and status note

The current CAYU dependency pinned by `cayu-app/pyproject.toml` is 0.37.0. Any older 0.28.0 reference in this roadmap is historical and must not be used as an implementation target. The checkboxes below remain roadmap items unless supported by current implementation evidence.

## Phase 0 — Basic foundation and documentation
- [x] Consolidate strategic vision and intended uses.
- [x] Document SCC/CAYU/OpenCode boundaries.
- [x] Document multi-runtime strategy.
- [x] Document capability ecosystem.
- [x] Document product portfolio and maturity levels.
- [ ] Reconcile this baseline with existing architecture documents.
- [ ] Link strategy documents from repository root README.

## Phase 1 — Runtime and capability qualification
### Kallam
- [ ] Verify source repository and license.
- [ ] Inspect durable stores, leases and transitions.
- [ ] Test restart/recovery with harmless local task.
- [ ] Test concurrent ownership and duplicate tool-call behavior.
- [ ] Test local OpenAI-compatible inference.
- [ ] Verify cancellation and uncertain side-effect reconciliation.
### Forge
- [ ] Inspect OpenCode adapter and subprocess boundaries.
- [ ] Determine configuration and workspace isolation.
- [ ] Verify structured result and evidence extraction.
- [ ] Test interrupted execution and recovery.
- [ ] Determine whether stages can run without autonomous parallel authority.
### Animus Forge
- [ ] Inspect local provider support.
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
- [ ] Check CAYU 0.37.0 native support before implementation.

## Phase 3 — First end-to-end demonstration
Use the scientific calculator task:
- [ ] SCC receives and authorizes the task.
- [ ] CAYU plans and selects OpenCode.
- [ ] Gemma 12B Q6 and Gemma E2B Q6 run separately under equivalent conditions.
- [ ] Agents implement the specified scientific calculator.
- [ ] Tests verify numerical behavior, edge cases and input validation.
- [ ] Independent review examines evidence and risks.
- [ ] Coder Eval and/or AgentBench capture results.
- [ ] SCC receives artifacts, tests, traces and usage evidence.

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


---

## Alignment with the AI Software Factory Operating Standard

The detailed software-production lifecycle and its acceptance gates are normative in [AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md](https://github.com/YvanCastilloQuezada/SCC-CAYU/blob/docs/project-direction-and-memory-architecture-20261221/docs/AI-SOFTWARE-FACTORY-OPERATING-STANDARD.md) (SCC-CAYU PR #18). This strategic roadmap remains the broader qualification and product roadmap; it must not be interpreted as permission to bypass the standard's D0–D7 sequence.

Before feature implementation:
1. Complete the documentation baseline and reconcile conflicting/stale architecture claims.
2. Build an evidence-backed capability/gap map across SCC, CAYU 0.37.0, OpenCode and UCE.
3. Close the SCC authorization, authenticated workload identity, dispatch, idempotency, receipt, reconciliation and evidence chain.
4. Integrate the six transversal capabilities, including the independent Quality & Continuous Improvement Director.
5. Establish risk-based quality gates, metrics and controlled improvement/rollback.
6. Run the scientific calculator as the first full lifecycle acceptance product.
7. Repeat with a materially different software product/change before claiming a reusable software factory.

The detailed standard owns the software lifecycle and calculator acceptance criteria. This roadmap owns strategic qualification, capability evaluation and broader product sequencing. Neither document claims these target capabilities are already implemented.
