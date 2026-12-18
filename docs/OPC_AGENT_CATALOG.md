# OPC agent catalog and SCC–CAYU integration

## Design principle
Model organization and responsibilities first; instantiate execution agents only where work requires them. A position need not be a dedicated process. Group low-volume responsibilities initially and activate specialists on demand.

## Boundaries
OPC defines organizational structure, positions and responsibilities. SCC governs portfolio, lifecycle stages, financial budgets, risks, approvals, oversight and acceptance. CAYU owns runtime execution, models/providers, tasks, workers, tools, memory and recovery. Technical execution budgets belong to CAYU; business project budgets belong to SCC.

## Pre-investment workflow
Idea → problem/user discovery → market and competitor evidence → business model → financial feasibility → technical feasibility → independent Red Team → bounded committee debate → SCC decision gate.

The committee must be able to recommend NO-GO. It distinguishes evidence, estimates and assumptions, records dissent and limits debate to two rounds. The owner makes the final investment decision.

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
This commit adds a catalog and task-envelope foundation only. It does not register agents in CAYU or modify CAYU internals. Runtime integration requires inspection of the checked-out 0.28.0 interfaces and real execution acceptance tests.
