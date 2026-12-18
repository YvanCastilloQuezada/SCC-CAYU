import pytest

from opc_agents.dynamic_agents import (
    AgentDefinition, AgentDefinitionError, AgentDefinitionFactory,
    SQLiteAgentDefinitionStore,
)


def definition(project_id="HOSP-01", origin="DIRECTOR"):
    return AgentDefinition(
        agent_id="opc.specialist.hospital-infection-control",
        name="Hospital Infection Control Specialist",
        discipline="Healthcare engineering",
        specialization="Hospital infection prevention systems",
        purpose="Assess software requirements affecting infection prevention workflows",
        project_id=project_id,
        competencies=("infection prevention workflows", "healthcare facility operations"),
        responsibilities=("analyze workflow risks", "define traceable requirements"),
        deliverables=("risk analysis", "requirements specification"),
        acceptance_criteria=("each risk has evidence and an owner",),
        exclusions=("no clinical diagnosis", "no legal certification"),
        knowledge_sources=("source:verified-hospital-guidance",),
        requested_by="director:opc", request_origin=origin,
    )


def test_director_can_create_proposed_specialist_but_not_activate_it(tmp_path):
    store = SQLiteAgentDefinitionStore(tmp_path / "agents.sqlite3")
    factory = AgentDefinitionFactory(store, known_agent_ids={"domain.health"})
    record = factory.create_specialist(definition())
    assert record.status == "PROPOSED"
    assert record.approval_ref is None
    assert record.definition.project_id == "HOSP-01"
    assert store.list_project("HOSP-01", approved_only=True) == ()


def test_owner_or_po_can_be_origin_of_specialist_request(tmp_path):
    store = SQLiteAgentDefinitionStore(tmp_path / "agents.sqlite3")
    factory = AgentDefinitionFactory(store)
    assert factory.create_specialist(definition(origin="OWNER")).status == "PROPOSED"


def test_project_scoped_scc_approval_activates_definition(tmp_path):
    store = SQLiteAgentDefinitionStore(tmp_path / "agents.sqlite3")
    proposed = store.propose(definition())
    approved = store.approve(
        proposed.definition.agent_id, proposed.definition.version,
        approver="human-owner", approval_ref="scc-decision:123", project_id="HOSP-01",
    )
    assert approved.status == "APPROVED"
    assert approved.approval_ref == "scc-decision:123"
    assert len(store.list_project("HOSP-01", approved_only=True)) == 1


def test_wrong_project_cannot_approve_agent(tmp_path):
    store = SQLiteAgentDefinitionStore(tmp_path / "agents.sqlite3")
    proposed = store.propose(definition())
    with pytest.raises(AgentDefinitionError, match="scope mismatch"):
        store.approve(
            proposed.definition.agent_id, "1.0.0", approver="human-owner",
            approval_ref="scc-decision:bad", project_id="OTHER",
        )


def test_existing_catalog_agent_cannot_be_duplicated(tmp_path):
    store = SQLiteAgentDefinitionStore(tmp_path / "agents.sqlite3")
    factory = AgentDefinitionFactory(store, known_agent_ids={"domain.health"})
    duplicate = AgentDefinition(
        **{**definition().__dict__, "agent_id": "domain.health"}
    )
    with pytest.raises(AgentDefinitionError, match="already exists"):
        factory.create_specialist(duplicate)


def test_same_agent_version_cannot_be_redefined(tmp_path):
    store = SQLiteAgentDefinitionStore(tmp_path / "agents.sqlite3")
    store.propose(definition())
    changed = AgentDefinition(
        **{**definition().__dict__, "purpose": "different purpose"}
    )
    with pytest.raises(AgentDefinitionError, match="different content"):
        store.propose(changed)


def test_rejected_definition_cannot_be_approved(tmp_path):
    store = SQLiteAgentDefinitionStore(tmp_path / "agents.sqlite3")
    proposed = store.propose(definition())
    store.reject(
        proposed.definition.agent_id, "1.0.0", reviewer="human-owner",
        decision_ref="scc-decision:reject", project_id="HOSP-01",
    )
    with pytest.raises(AgentDefinitionError, match="only PROPOSED"):
        store.approve(
            proposed.definition.agent_id, "1.0.0", approver="human-owner",
            approval_ref="scc-decision:approve", project_id="HOSP-01",
        )
