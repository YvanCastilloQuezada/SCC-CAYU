from dataclasses import replace

import pytest

from opc_agents.agent_lifecycle import AgentIntake, SQLiteAgentIntakeStore
from opc_agents.dynamic_agents import AgentDefinitionFactory, SQLiteAgentDefinitionStore
from opc_agents.dynamic_agents import AgentDefinition
from opc_agents.agent_specification import (
    AgentSpecificationDesigner, AgentSpecificationError, AgentTestCase,
    DataContract, IntegrationRequirement, KnowledgeRequirement, KnowledgeSource,
    MethodRequirement, QualityMetric, SQLiteAgentSpecificationStore, ToolRequirement,
)


def fixture_pair():
    intake = AgentIntake(
        intake_id="INT-100", project_id="P-100", requested_by="owner", request_origin="OWNER",
        problem_statement="Need a FHIR interoperability specialist to validate interfaces.",
        expected_outcome="Produce a traceable conformance dossier.",
        required_knowledge=("FHIR",), required_integrations=("FHIR test server",),
        data_domains=("synthetic clinical data",), constraints=("no production data",),
        out_of_scope=("clinical diagnosis",), success_metrics=("all requirements tested",),
    )
    definition = AgentDefinition(
        agent_id="opc.specialist.fhir-validation", name="FHIR Validation Specialist",
        discipline="Health Informatics", specialization="FHIR Conformance",
        purpose="Validate interface conformance", project_id="P-100",
        competencies=("FHIR profiling",), responsibilities=("validate profiles",),
        deliverables=("conformance dossier",), acceptance_criteria=("all tests pass",),
        exclusions=("clinical diagnosis",), knowledge_sources=("FHIR specification",),
        requested_by="owner", request_origin="OWNER",
    )
    return intake, definition


def specification():
    intake, definition = fixture_pair()
    source = KnowledgeSource("FHIR R4", "STANDARD", "International", "R4", "2019-10-30",
                             "HL7 publication", "VERIFIED", "Interface conformance")
    return AgentSpecificationDesigner().design(
        definition, intake,
        knowledge=(KnowledgeRequirement("FHIR", "ADVANCED", "Validate profiles", (source,)),),
        methods=(MethodRequirement("Conformance testing", "Check profiles",
                                   ("parse profile", "run test cases"), "Test report"),),
        tools=(ToolRequirement("FHIR validator", "Validate resources", ("validate",),
                               "synthetic test payloads", "manual schema review"),),
        integrations=(IntegrationRequirement("FHIR test server", "Submit test resources",
                        "BIDIRECTIONAL", "FHIR R4 REST API", "fail closed and report outage"),),
        inputs=(DataContract("FHIR Bundle", "Synthetic bundle", "schemas/fhir-bundle.json",
                             ("valid resourceType",), "SYNTHETIC"),),
        outputs=(DataContract("Test report", "Conformance results", "schemas/report.json",
                              ("all assertions traceable",), "INTERNAL"),),
        quality_metrics=(QualityMetric("traceability", "Requirements with evidence",
                          "100%", "automated coverage report", "per release"),),
        competence_tests=(AgentTestCase("T-01", "Valid resource", "fixtures/valid.json",
                           "accept resource", "validator returns pass", "LOW"),),
        dependencies=("sdlc.qa",),
        responsibility_boundaries=("Does not certify clinical safety",),
    )


def test_designer_builds_complete_specification():
    spec = specification()
    assert spec.agent_id == "opc.specialist.fhir-validation"
    assert spec.knowledge[0].sources[0].verification_status == "VERIFIED"
    assert spec.tools[0].required_operations == ("validate",)
    assert spec.competence_tests[0].test_id == "T-01"


def test_designer_rejects_cross_project_definition():
    intake, definition = fixture_pair()
    with pytest.raises(AgentSpecificationError, match="project mismatch"):
        AgentSpecificationDesigner().design(
            replace(definition, project_id="P-OTHER"), intake,
            knowledge=(), methods=(), tools=(), integrations=(), inputs=(), outputs=(),
            quality_metrics=(), competence_tests=(),
        )


def test_store_round_trips_nested_specification_and_digest(tmp_path):
    store = SQLiteAgentSpecificationStore(tmp_path / "specs.db")
    saved = store.save(specification())
    loaded = store.get(saved.specification.agent_id, "1.0.0", "1.0.0")
    assert loaded.digest == saved.digest
    assert loaded.specification == saved.specification
    assert loaded.status == "DRAFT"


def test_identical_save_is_idempotent_and_changed_content_rejected(tmp_path):
    store = SQLiteAgentSpecificationStore(tmp_path / "specs.db")
    spec = specification()
    first = store.save(spec)
    assert store.save(spec).digest == first.digest
    changed = replace(spec, purpose="Different purpose")
    with pytest.raises(AgentSpecificationError, match="different content"):
        store.save(changed)


def test_revision_requires_existing_spec_and_increasing_version(tmp_path):
    store = SQLiteAgentSpecificationStore(tmp_path / "specs.db")
    spec = specification()
    store.save(spec)
    revision = replace(spec, version="1.1.0", purpose="Refined purpose")
    assert store.save(revision).status == "DRAFT"
    with pytest.raises(AgentSpecificationError, match="increase"):
        store.save(replace(spec, version="1.0.1"))


def test_review_accepts_technical_spec_without_scc_approval(tmp_path):
    store = SQLiteAgentSpecificationStore(tmp_path / "specs.db")
    spec = specification()
    store.save(spec)
    review = store.review(spec.agent_id, spec.agent_version, spec.version,
                          reviewer="technical-reviewer", decision="ACCEPT",
                          findings=("All ten design areas have evidence.",))
    record = store.get(spec.agent_id, spec.agent_version, spec.version)
    assert review.reviewed_digest == record.digest
    assert record.status == "TECHNICALLY_READY"
    assert not record.specification  is None


def test_revision_request_requires_actionable_changes(tmp_path):
    store = SQLiteAgentSpecificationStore(tmp_path / "specs.db")
    spec = specification()
    store.save(spec)
    with pytest.raises(AgentSpecificationError, match="required_changes"):
        store.review(spec.agent_id, spec.agent_version, spec.version,
                     reviewer="reviewer", decision="REVISION_REQUIRED")


def test_reviewed_spec_cannot_be_reviewed_twice(tmp_path):
    store = SQLiteAgentSpecificationStore(tmp_path / "specs.db")
    spec = specification()
    store.save(spec)
    store.review(spec.agent_id, spec.agent_version, spec.version,
                 reviewer="reviewer", decision="ACCEPT")
    with pytest.raises(AgentSpecificationError, match="already reviewed"):
        store.review(spec.agent_id, spec.agent_version, spec.version,
                     reviewer="reviewer2", decision="ACCEPT")


def test_spec_requires_sources_for_each_knowledge_domain():
    spec = specification()
    with pytest.raises(AgentSpecificationError, match="at least one source"):
        replace(spec, knowledge=(KnowledgeRequirement("FHIR", "ADVANCED", "Validate", ()),))


def test_tool_requirement_is_not_an_authorization_grant():
    spec = specification()
    assert spec.tools[0].name == "FHIR validator"
    assert not hasattr(spec.tools[0], "permissions")


def test_canonical_workflow_requires_technical_review_before_proposal(tmp_path):
    intake, definition = fixture_pair()
    intake_store = SQLiteAgentIntakeStore(tmp_path / "intakes.db")
    intake_store.create(intake)
    definition_store = SQLiteAgentDefinitionStore(tmp_path / "definitions.db")
    spec_store = SQLiteAgentSpecificationStore(tmp_path / "specifications.db")
    from opc_agents.agent_specification import AgentProposalWorkflow
    workflow = AgentProposalWorkflow(
        intake_store, AgentDefinitionFactory(definition_store), spec_store
    )
    spec = specification()
    spec_store.save(spec)
    with pytest.raises(AgentSpecificationError, match="must be reviewed ACCEPT"):
        workflow.submit(definition, "1.0.0")
    workflow.review(definition.agent_id, definition.version, "1.0.0",
                    reviewer="technical-reviewer", decision="ACCEPT",
                    findings=("All required specification sections reviewed.",))
    proposed = workflow.submit(definition, "1.0.0")
    assert proposed.status == "PROPOSED"
    assert intake_store.linked_definitions(intake.intake_id) == (
        (definition.agent_id, definition.version),
    )


def test_proposal_rejected_if_definition_changes_after_review(tmp_path):
    intake, definition = fixture_pair()
    intake_store = SQLiteAgentIntakeStore(tmp_path / "intakes.db")
    intake_store.create(intake)
    definition_store = SQLiteAgentDefinitionStore(tmp_path / "definitions.db")
    spec_store = SQLiteAgentSpecificationStore(tmp_path / "specifications.db")
    from opc_agents.agent_specification import AgentProposalWorkflow
    workflow = AgentProposalWorkflow(intake_store, AgentDefinitionFactory(definition_store), spec_store)
    spec_store.save(specification())
    workflow.review(definition.agent_id, definition.version, "1.0.0",
                    reviewer="reviewer", decision="ACCEPT")
    changed = replace(definition, purpose="Changed after review")
    with pytest.raises(AgentSpecificationError, match="changed after"):
        workflow.submit(changed, "1.0.0")
