# OPC agent catalog, committee and SCC–CAYU integration

## Design principle

Model organization and responsibilities first; instantiate execution agents only where work requires them. A position need not be a dedicated process. Group low-volume responsibilities initially and activate specialists on demand.

## Boundaries

OPC defines organizational structure, positions and responsibilities. SCC governs portfolio, lifecycle stages, financial budgets, risks, approvals, oversight and acceptance. CAYU owns runtime execution, models/providers, tasks, workers, tools, memory and recovery. Technical execution budgets belong to CAYU; business project budgets belong to SCC.

## Committee workflow

1. Independent analysis by discovery, market, business-model, financial-feasibility, technical-feasibility and selected domain agents.
2. Red Team challenge: contradictions, unsupported assumptions, missing risks and required tests.
3. Right of reply: each specialist can revise its opinion while retaining dissent.
4. Repeat for no more than two rounds.
5. Moderator synthesis: GO, NO_GO or PIVOT, with evidence claims, assumptions, risks and unresolved questions.
6. SCC records the dossier and applies its own decision gate. The human owner retains investment and critical decisions.

The committee can recommend NO_GO. A GO recommendation is downgraded to PIVOT when the moderator supplies no structured evidence or leaves unresolved questions. This is a minimum structural gate, not proof that the evidence is true or sufficient. It cannot authorize funds, publish externally, sign contracts or perform irreversible actions. Model-provided evidence remains unverified until independently checked. SHA-256 digest is a tamper-evidence aid only when the expected digest is retained independently; it is not immutable storage.

## Automatic invocation policy

CAYU should request a committee when:
- the user explicitly requests an evaluation or committee;
- intent is idea evaluation, investment review, business case, prefeasibility or feasibility;
- a project reaches opportunity assessment, pre-investment, prefeasibility, feasibility or development-funding gate;
- a development-budget commitment is about to be made.

Ordinary conversation and implementation questions do not trigger it. This prevents unnecessary committee runs and model-token expenditure.

The package exposes `maybe_enqueue_committee(event, enqueue_task)` and `handle_committee_task(payload, invoke_agent)`. The first delegates enqueueing to a callable supplied by CAYU; the second delegates model/agent calls to CAYU. No private CAYU API is assumed.

## Lifecycle gates

1. Opportunity and problem definition.
2. Preliminary study and alternatives.
3. Prefeasibility: market, operating model and rough economics.
4. Feasibility: validated assumptions, sensitivity and technical proof points.
5. Product definition: PRD, scope, roadmap and acceptance criteria.
6. Design: UX, architecture, data and threat model.
7. Build and QA: implementation, tests and traceability.
8. Release: readiness, rollback and go-live approval.
9. Operation/evolution: metrics, SLO, incidents and maintenance.
10. Closure: migration, retention and decommissioning.

Each gate produces a decision dossier with sources, assumptions, calculations, risks, dissent, recommendation and human decision.

## Integration status

The package now contains the catalog, registry, deterministic specialist selector, committee engine, invocation policy, CAYU enqueue/handler seams and unit tests. The exact CAYU 0.28.0 generated-app extension point has not yet been inspected in this branch. Do not claim auto-invocation in the running CAYU application until the native task registration hook is connected and an end-to-end execution test passes.

## Project intake and two-route assignment — 2026-12-25

The canonical intake contract is now documented in `docs/PROJECT_INTAKE_AND_AGENT_ROUTING.md` and implemented as `packages/opc_agents/src/opc_agents/project_intake.py`.

- Explicit `project_kind=NEW` selects Route A; `EXISTING` selects Route B. Missing/invalid classification requires clarification and produces no agent assignments.
- Route A starts with Discovery and Customer Discovery. Route B starts with a read-only diagnostic team: Discovery, Solution Architect, Security, QA and Documentation.
- The five-agent opportunity committee remains a separate conditional review workflow (Strategy, Technical Feasibility, Financial Feasibility, Red Team and Integrator). It is not the permanent delivery team for all project stages.
- Project Director, Memory Manager, Copilot, Agent Selector/Director, Prompt Director and QCID are transversal governance/orchestration capabilities; they are not interchangeable with the specialist agents that CAYU executes.
- The new intake module returns a deterministic route/initial-assignment proposal. It does not enqueue CAYU tasks or start agents. The native CAYU registration/dispatch seam and full Route A/B stage execution still require integration and E2E verification.

Focused tests were added in `packages/opc_agents/tests/test_project_intake.py`; they have not been run in this environment.
