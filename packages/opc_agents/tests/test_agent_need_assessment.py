import pytest

from opc_agents.agent_lifecycle import AgentIntake
from opc_agents.agent_need_assessment import AgentNeedAnalyzer, AgentNeedAssessmentError
from opc_agents.dynamic_agents import AgentDefinition, AgentDefinitionRecord
from datetime import datetime, timezone


def make_intake(**changes):
    values = dict(
        intake_id="I-1", project_id="P-1", requested_by="owner", request_origin="OWNER",
        problem_statement="Need a specialist for FHIR interoperability conformance validation",
        expected_outcome="Produce traceable FHIR interface requirements and conformance tests",
        required_knowledge=("FHIR", "interoperability conformance"),
        required_integrations=("FHIR test environment",), data_domains=("synthetic clinical data",),
        constraints=("no production patient data",), out_of_scope=("clinical diagnosis",),
        success_metrics=("all requirements have tests",),
    )
    values.update(changes)
    return AgentIntake(**values)


def test_assessment_is_explainable_and_project_scoped():
    result = AgentNeedAnalyzer().assess(make_intake())
    assert result.recommendation in AgentNeedAnalyzer.RECOMMENDATIONS
    assert result.assessment_digest
    assert result.intake_id == "I-1"
    assert all(candidate.matched_terms for candidate in result.candidates)


def test_assessment_rejects_cross_project_dynamic_definition():
    definition = AgentDefinition(
        agent_id="opc.specialist.fhir", name="FHIR Specialist", discipline="Interoperability",
        specialization="FHIR", purpose="Validate FHIR conformance", project_id="P-2",
        competencies=("FHIR",), responsibilities=("validate interfaces",),
        deliverables=("conformance report",), acceptance_criteria=("tests pass",),
        exclusions=("clinical diagnosis",), knowledge_sources=(), requested_by="owner",
        request_origin="OWNER",
    )
    record = AgentDefinitionRecord(definition, "PROPOSED", "0" * 64, None,
                                   datetime.now(timezone.utc).isoformat(),
                                   datetime.now(timezone.utc).isoformat())
    with pytest.raises(AgentNeedAssessmentError, match="cross-project"):
        AgentNeedAnalyzer().assess(make_intake(), project_definitions=(record,))


def test_missing_scope_information_requests_clarification():
    result = AgentNeedAnalyzer().assess(make_intake(constraints=()))
    assert result.recommendation == "REQUEST_CLARIFICATION"
    assert "constraints" in result.missing_information
