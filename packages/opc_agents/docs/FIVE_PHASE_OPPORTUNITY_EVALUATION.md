# Five-phase opportunity evaluation — SCC/CAYU

## Five participating agents

This dedicated evaluation workflow does not replace the existing broader OpportunityCommittee.

| Role | Catalog agent | Responsibility |
|---|---|---|
| Strategic evaluator | `opc.strategy` | Strategic alignment, opportunity, objectives and value |
| Technical evaluator | `sdlc.technical_feasibility` | Architecture, technology, dependencies, delivery capacity and technical risk |
| Economic-financial evaluator | `sdlc.financial_feasibility` | Investment, CAPEX/OPEX, revenue, cash flow, profitability and sensitivity |
| Red Team | `sdlc.red_team` | Independent challenge, contradictions, unsupported assumptions and omitted risks |
| Integrator | `sdlc.committee_moderator` | Consolidated recommendation and executive report |

The deterministic verifier is code, not a sixth agent.

## Five phases

1. **Independent assessments:** three separate CAYU workflow steps run in parallel. Each opinion retains its agent identity and source session.
2. **Adversarial review:** Red Team challenges the three original opinions and records objections, affected disciplines, risks and unresolved questions. It cannot edit the originals.
3. **Integration:** the integrator receives the three opinions and Red Team report and produces GO, NO_GO or PIVOT. Original opinions remain separate and digest-bound.
4. **Contract verification:** deterministic code validates agent attribution, required fields, evidence shape, source sessions, opinion digests, Red Team digest, integrator references and final dossier digest. GO is downgraded to PIVOT if any opinion is not SUPPORT, evidence is absent or questions remain.
5. **SCC governance handoff:** CAYU emits a verified dossier event. SCC authenticates the reviewer and records a decision against the exact dossier digest. The handoff is not approval and does not authorize funding or external effects.

## Files

- `src/opc_agents/opportunity_contract.py`: runtime-neutral dossier builder and verifier.
- `src/opc_agents/cayu_opportunity_workflow.py`: optional CAYU 0.28.0 adapter using public `WorkflowBase`, `WorkflowSpec`, `parallel`, `step` and `WorkflowContext`.
- `tests/test_opportunity_contract.py`: structural, digest, Red Team preservation and GO-gate tests.

## Runtime boundary

The CAYU adapter expects a pre-authorized request mapping containing `project_id`,
`plan_id`, `scc_task_id`, `request_id`, `authorization_ref` and `idea`.
The worker supplies a stable workflow session ID derived from the CAYU task ID.
The five agent IDs must be registered in the app. The adapter does not authenticate
SCC users, register agents, select models, grant tools, or perform external effects.

The task worker, not the child agent sessions, owns the CAYU task lease. Do not pass
one task ID/worker lease through `StepRunOptions` to all five steps: each step creates
a distinct child session, while CAYU binds one task to one session. The workflow's
`WorkflowJournal` in the durable session store records completed child sessions and
supports replay. The artifact environment must be a registered environment (the
generated app registers `local`, not `scc-governance`).

The generated CAYU 0.28.0 app now registers the native task type scc.opportunity.evaluate
and a dedicated cayu worker opportunity process. The worker owns the task lease,
uses a stable workflow session ID derived from the CAYU task ID, and settles the task
through complete_managed_task only after the workflow emits its terminal event.
Worker-loss recovery is bounded to two restarts and requires the declared single
worker process. The task input includes project, plan, SCC task, request and
authorization references.

The remaining production boundary is SCC-to-CAYU ingress: an authenticated SCC service
must validate its authorization and then call
enqueue_scc_authorized_opportunity_evaluation. That helper is not an authentication
mechanism and must not be exposed directly to untrusted HTTP callers. The workflow
journal records step progress; SCC must retain the expected dossier digest independently.
SHA-256 is tamper evidence, not proof of authorship or immutable storage.

## Validation

```bash
cd packages/opc_agents
PYTHONPATH=src python -m pytest -q tests/test_opportunity_contract.py
```

Then run the adapter with a scripted provider in the generated CAYU 0.28.0 app.
Do not enable real model providers or production workers before that end-to-end test.
