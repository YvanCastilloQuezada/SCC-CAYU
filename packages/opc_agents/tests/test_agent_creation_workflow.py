import pytest

from opc_agents.agent_lifecycle import (
    AgentCreationWorkflow, AgentIntake, AgentLifecycleError,
    SQLiteAgentIntakeStore,
)
from opc_agents.dynamic_agents import (
    AgentDefinition, AgentDefinitionError, AgentDefinitionFactory,
    SQLiteAgentDefinitionStore,
)


def intake(project="P-01", requester="owner:opc", origin="OWNER"):
    return AgentIntake(
        intake_id="INTAKE-001",
        project_id=project,
        requested_by=requester,
        request_origin=origin,
        problem_statement="The project has no specialist capable of validating clinical workflow interoperability.",
        expected_outcome="A traceable interoperability requirements dossier accepted by the project team.",
        required_knowledge=("HL7 FHIR", "clinical workflow analysis"),
        required_integrations=("project requirements repository", "FHIR test environment"),
        data_domains=("synthetic clinical data",),
        constraints=("no production patient data", "no clinical decisions"),
        out_of_scope=("medical diagnosis", "legal certification"),
        success_metrics=("100% of requirements have source and acceptance test",),
    )


def specialist(project="P-01", requester="owner:opc", origin="OWNER", version="1.0.0"):
    return AgentDefinition(
        agent_id="opc.specialist.fhir-interoperability",
        name="FHIR Interoperability Specialist",
        discipline="Health informatics",
        specialization="FHIR integration",
        purpose="Define and validate interoperability requirements",
        project_id=project,
        competencies=("FHIR profiling", "interface validation"),
        responsibilities=("map requirements", "specify conformance tests"),
        deliverables=("FHIR interoperability dossier",),
        acceptance_criteria=("each requirement maps to a conformance test",),
        exclusions=("clinical diagnosis", "production deployment"),
        knowledge_sources=("project-approved FHIR specification",),
        requested_by=requester,
        request_origin=origin,
        version=version,
    )


def test_initial_intake_is_persisted_and_linked_to_proposed_agent(tmp_path):
    intakes = SQLiteAgentIntakeStore(tmp_path / "intakes.db")
    definitions = SQLiteAgentDefinitionStore(tmp_path / "definitions.db")
    workflow = AgentCreationWorkflow(intakes, AgentDefinitionFactory(definitions))

    record = workflow.formulate(intake())
    assert record.status == "READY_FOR_DESIGN"
    proposed = workflow.design_specialist(record.intake.intake_id, specialist())

    assert proposed.status == "PROPOSED"
    assert intakes.linked_definitions("INTAKE-001") == (
        ("opc.specialist.fhir-interoperability", "1.0.0"),
    )


def test_creation_workflow_rejects_cross_project_or_wrong_requester(tmp_path):
    intakes = SQLiteAgentIntakeStore(tmp_path / "intakes.db")
    definitions = SQLiteAgentDefinitionStore(tmp_path / "definitions.db")
    workflow = AgentCreationWorkflow(intakes, AgentDefinitionFactory(definitions))
    workflow.formulate(intake())

    with pytest.raises(AgentLifecycleError, match="cross-project"):
        workflow.design_specialist("INTAKE-001", specialist(project="P-02"))
    with pytest.raises(AgentLifecycleError, match="requester"):
        workflow.design_specialist("INTAKE-001", specialist(requester="po:other"))


def test_intake_id_cannot_be_reused_with_changed_content(tmp_path):
    store = SQLiteAgentIntakeStore(tmp_path / "intakes.db")
    store.create(intake())
    changed = AgentIntake(
        **{**intake().__dict__, "expected_outcome": "A different outcome that changes the scope."}
    )
    with pytest.raises(AgentLifecycleError, match="different content"):
        store.create(changed)


def test_revision_requires_higher_version_and_preserves_previous(tmp_path):
    store = SQLiteAgentDefinitionStore(tmp_path / "definitions.db")
    factory = AgentDefinitionFactory(store)
    original = factory.create_specialist(specialist())
    revision = factory.create_revision("1.0.0", specialist(version="1.1.0"))

    assert original.definition.version == "1.0.0"
    assert revision.definition.version == "1.1.0"
    assert store.get(original.definition.agent_id, "1.0.0").definition_digest == original.definition_digest
    with pytest.raises(AgentDefinitionError, match="increase monotonically"):
        factory.create_revision("1.1.0", specialist(version="1.0.5"))


def test_definition_rejects_noncanonical_semver():
    with pytest.raises(AgentDefinitionError, match="semantic X.Y.Z"):
        specialist(version="01.2.3")


def test_repeating_intake_definition_link_is_idempotent(tmp_path):
    intakes = SQLiteAgentIntakeStore(tmp_path / "intakes.db")
    definitions = SQLiteAgentDefinitionStore(tmp_path / "definitions.db")
    workflow = AgentCreationWorkflow(intakes, AgentDefinitionFactory(definitions))
    workflow.formulate(intake())
    first = workflow.design_specialist("INTAKE-001", specialist())
    second = workflow.design_specialist("INTAKE-001", specialist())
    assert first.definition_digest == second.definition_digest
    assert intakes.linked_definitions("INTAKE-001") == (
        ("opc.specialist.fhir-interoperability", "1.0.0"),
    )
