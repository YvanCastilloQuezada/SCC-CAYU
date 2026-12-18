# Stage 3 — Product preliminary design (Anteproyecto de producto)

## Position in the lifecycle

The agreed Qwen/Juweng lifecycle is: 0 idea, 1 preliminary studies, 2 pre-investment, 3 product preliminary design, 4 feasibility, 5 business plan, 6 development, 7 execution, 8 launch, 9 operation, 10 optimization.

Stage 3 converts an opportunity that has passed the pre-investment decision into a bounded, reviewable product concept. It does not replace Stage 4 feasibility or Stage 5 business planning.

## Purpose

Define the product scope and explicit exclusions; value proposition and target user segments; problem statement and desired outcomes; prioritized requirements with acceptance criteria; conceptual architecture, responsibilities, interfaces and dependencies; key user journeys; constraints, assumptions, risks and unresolved questions; and traceable references to evidence and the pre-investment committee dossier.

## Entry conditions

The stage consumes the SCC pre-investment committee dossier and four independent viability assessments: commercial, technical, legal and financial.

The committee recommendation must be GO to be eligible for a reviewable baseline. PIVOT produces REVISION_REQUIRED; NO_GO produces BLOCKED. Any viability status other than VALIDATED prevents READY_FOR_SCC_REVIEW. The code enforces these structural gates; it does not verify that external evidence is authentic or sufficient.

## Deliverable

A versioned scc.product_blueprint.stage3.v1 JSON-compatible dossier containing identifiers, stage/status, problem and value proposition, target users, scope/exclusions, requirements and acceptance criteria, conceptual components/interfaces/dependencies, journeys, constraints, assumptions, risks, open questions, viability assessments, committee dossier and evidence references, decision conditions, human acceptance flag and SHA-256 digest.

## Exit and authority

READY_FOR_SCC_REVIEW means only that the input contract and prerequisite statuses satisfy this package's checks. SCC must still review and accept the deliverable. It does not authorize funding, procurement, contract signature, publication or implementation. funding_authorized is always false.

The digest is a tamper-evidence check only when its expected value is retained independently. It is not immutable storage or a digital signature.

## Code and validation

Implementation: packages/opc_agents/src/opc_agents/product_blueprint.py
Tests: packages/opc_agents/tests/test_product_blueprint.py

Run from packages/opc_agents:

    PYTHONPATH=src python -m pytest -q

The test suite has been authored but must be executed in the target Python 3.14.4 environment before integration.
