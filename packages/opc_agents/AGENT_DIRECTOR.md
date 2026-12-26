# OPC Agent Director

## Decision and responsibility

There is one OPC-wide Agent Director service. It serves multiple projects concurrently, but every context, overlay, assignment and compiled prompt is bound to one `project_id` and `request_id`. Project-specific content must never be placed in a global mutable prompt or shared project state.

- **SCC** remains the authority for identity, permissions, budgets, approvals, policy and acceptance.
- **Agent Director** analyzes project context, maps existing catalog roles, compiles contextual prompt manifests and evaluates prompt structure.
- **CAYU 0.28.0** remains the only agent/task/worker/model execution runtime.

The Director does not start agents, grant tools, expand permissions, approve lifecycle gates or authorize external effects.

## Prompt composition

The compiler creates five ordered layers:

1. Immutable professional identity from the existing OPC catalog.
2. Project context: domain, software kind, typology, industry, jurisdiction, phase, objectives, users, scale, criticality, constraints, risks, assumptions and unknowns.
3. Specialized overlay: priorities, mandatory requirements, exclusions and authoritative source references.
4. Task, deliverables and acceptance criteria.
5. Security and governance controls: untrusted-input boundary, explicit uncertainty, no permission escalation, and human authorization for sensitive external effects.

Each manifest is content-addressed with SHA-256 and records catalog/context/overlay versions and model profile reference. A digest detects content changes only when the expected digest is retained independently; it is not a digital signature.

## Usage

```python
from opc_agents.agent_director import (
    AgentDirector, ProjectContext, ContextOverlay,
)

director = AgentDirector()
context = ProjectContext(
    project_id="PRJ-001",
    request_id="REQ-001",
    domain="health",
    software_kind="management platform",
    product_typology="hospital",
    industry="healthcare",
    jurisdiction="PE",
    project_phase="DESIGN",
    objectives=("improve operational coordination",),
    constraints=("protect personal data",),
    unknowns=("confirm applicable licensing requirements",),
)
overlay = ContextOverlay(
    agent_id="domain.health",
    priorities=("patient safety", "continuity"),
    mandatory_requirements=("trace data access",),
    exclusions=("no clinical diagnosis",),
    deliverables=("risk assessment",),
    acceptance_criteria=("all risks have owners",),
)
manifest, assignment, tests = director.compile_prompt(
    context, "domain.health", overlay,
    "Review the hospital platform requirements",
    model_profile_ref="model-profile:approved-local",
    policy_ref="scc-policy:PRJ-001",
    tools_ref="cayu-tools:read-only",
)
assert tests.passed
assert director.verify_manifest(manifest)
# Pass assignment and prompt to an adapter using CAYU's documented public API.
# SCC policy, not the prompt, supplies actual permissions and tool authorization.
```

Run tests from `packages/opc_agents`:

```bash
PYTHONPATH=src python -m pytest -q
```

## Current limitations

- Catalog routing remains deterministic keyword matching; it is a baseline, not semantic validation.
- Context extraction from project documents, regulatory source verification, prompt model-based evaluation, runtime agent assignment and CAYU registration are not implemented by this package.
- `policy_ref` and `tools_ref` are references only; SCC/CAYU adapters must resolve them in trusted services.
- Prompt tests are structural safeguards, not proof that an LLM will obey the prompt.
- Jurisdictional standards are not hardcoded. SCC must supply verified sources with jurisdiction, edition, date and provenance.

## Creation of new specialized agents

The Director may identify a capability gap and propose a new specialist. The owner or Product Owner may also request one. This is a governed definition lifecycle, not unrestricted agent spawning.

A specialist definition records its stable ID, discipline, narrow specialization, purpose, project scope, competencies, responsibilities, deliverables, acceptance criteria, exclusions and knowledge-source references. New definitions are stored as `PROPOSED`; they are not automatically active, assigned or executable.

Activation requires an independently validated SCC approval reference scoped to the same project. The SCC adapter must authenticate the human approver and validate the referenced decision; this package's store is not an identity provider and must not be exposed as a public approval endpoint. Director-originated proposals do not self-approve. A new definition grants no model, tool, data, network, budget or external-action permissions.

The implementation is in `src/opc_agents/dynamic_agents.py`:
- `AgentDefinition`: versioned specialist contract.
- `AgentDefinitionFactory`: creates proposals while rejecting duplicate base catalog IDs.
- `SQLiteAgentDefinitionStore`: stores proposal state and append-only decision events.
- `approve(...)`: records the SCC decision reference after trusted SCC authorization.
- `list_project(..., approved_only=True)`: returns approved project-scoped definitions.

A specialist should be created only when the existing catalog cannot cover a stable, distinct responsibility. If the need is temporary or task-specific, use an existing agent with a contextual overlay instead. Avoid proliferating near-duplicate roles.
