from pathlib import Path

import pytest

from opc_agents.agent_lifecycle import (
    AgentIntake, AgentLifecycleError, SCCAgentLifecycleService,
    SQLiteAgentLifecycleLedger,
)
from opc_agents.dynamic_agents import AgentDefinition, SQLiteAgentDefinitionStore


class FakeSCC:
    def __init__(self):
        self.calls = []
        self.denied = False

    def assert_authorized(self, **kwargs):
        self.calls.append(kwargs)
        if self.denied:
            raise PermissionError("SCC denied decision")


def definition():
    return AgentDefinition(
        agent_id="opc.specialist.urban-mobility",
        name="Urban Mobility Specialist",
        discipline="Urbanism",
        specialization="Mobility planning",
        purpose="Analyze project mobility requirements",
        project_id="project-a",
        competencies=("transport planning",),
        responsibilities=("mobility analysis",),
        deliverables=("mobility report",),
        acceptance_criteria=("report includes traceable demand assumptions",),
        exclusions=("approve public expenditure",),
        knowledge_sources=("project-approved mobility standards",),
        requested_by="owner:principal-1",
        request_origin="OWNER",
        version="1.0.0",
    )


def test_intake_requires_measurable_success_metric():
    with pytest.raises(AgentLifecycleError):
        AgentIntake("intake-1", "project-a", "owner:1", "OWNER",
            "No mobility baseline exists", "A verified mobility baseline",
            ("transport planning",), ("GIS",), ("mobility data",),
            ("privacy controls",), ("approve procurement",), ())


def test_scc_approval_precedes_definition_mutation(tmp_path: Path):
    definitions = SQLiteAgentDefinitionStore(tmp_path / "defs.db")
    proposal = definitions.propose(definition())
    scc = FakeSCC()
    scc.denied = True
    service = SCCAgentLifecycleService(definitions, SQLiteAgentLifecycleLedger(tmp_path / "life.db"), scc)

    with pytest.raises(PermissionError):
        service.approve(project_id="project-a", agent_id=proposal.definition.agent_id,
            version="1.0.0", decision_ref="decision-1", actor_ref="human-1",
            rationale="approved scope")
    assert definitions.get(proposal.definition.agent_id, "1.0.0").status == "PROPOSED"


def test_agent_operational_lifecycle_is_project_scoped_and_terminal(tmp_path: Path):
    definitions = SQLiteAgentDefinitionStore(tmp_path / "defs.db")
    proposal = definitions.propose(definition())
    scc = FakeSCC()
    service = SCCAgentLifecycleService(definitions, SQLiteAgentLifecycleLedger(tmp_path / "life.db"), scc)

    service.approve(project_id="project-a", agent_id=proposal.definition.agent_id,
        version="1.0.0", decision_ref="decision-approve", actor_ref="human-1",
        rationale="approved scope")
    state = service.activate(project_id="project-a", agent_id=proposal.definition.agent_id,
        version="1.0.0", decision_ref="decision-activate", actor_ref="human-1",
        rationale="enable assignments")
    assert state.state == "ACTIVE"

    with pytest.raises(AgentLifecycleError):
        service.suspend(project_id="project-b", agent_id=proposal.definition.agent_id,
            version="1.0.0", decision_ref="decision-cross-project", actor_ref="human-1",
            rationale="wrong project")

    state = service.suspend(project_id="project-a", agent_id=proposal.definition.agent_id,
        version="1.0.0", decision_ref="decision-suspend", actor_ref="human-1",
        rationale="security review")
    assert state.state == "SUSPENDED"
    state = service.retire(project_id="project-a", agent_id=proposal.definition.agent_id,
        version="1.0.0", decision_ref="decision-retire", actor_ref="human-1",
        rationale="replaced by new role")
    assert state.state == "RETIRED"
    with pytest.raises(AgentLifecycleError):
        service.activate(project_id="project-a", agent_id=proposal.definition.agent_id,
            version="1.0.0", decision_ref="decision-reactivate", actor_ref="human-1",
            rationale="should remain retired")
