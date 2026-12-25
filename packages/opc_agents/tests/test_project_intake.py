from opc_agents.project_intake import (
    IntakeStatus, ProjectKind, build_project_intake,
)


def test_new_project_selects_route_a_and_opportunity_committee():
    result = build_project_intake({
        "project_id": "p-new",
        "request_id": "r-new",
        "project_kind": "NEW",
        "description": "Create a new digital product",
    })
    assert result.status is IntakeStatus.ROUTE_SELECTED
    assert result.project_kind is ProjectKind.NEW
    assert result.lifecycle_route == "A"
    assert result.initial_stage == 1
    assert result.initial_stage_name == "preliminary_study"
    assert result.initial_agents == ("sdlc.discovery", "sdlc.customer_discovery")
    assert result.committee_required is True


def test_existing_project_selects_route_b_without_forcing_committee():
    result = build_project_intake({
        "project_id": "p-existing",
        "request_id": "r-existing",
        "project_kind": "EXISTING",
        "description": "Recover and modernize the existing system",
    })
    assert result.status is IntakeStatus.ROUTE_SELECTED
    assert result.lifecycle_route == "B"
    assert result.initial_stage == 1
    assert result.initial_stage_name == "diagnosis_and_discovery"
    assert result.committee_required is False
    assert "sdlc.security" in result.initial_agents


def test_existing_project_can_request_committee_at_feasibility_gate():
    result = build_project_intake({
        "project_id": "p-existing",
        "request_id": "r-review",
        "project_kind": "EXISTING",
        "description": "Assess the modernization investment",
        "lifecycle_gate": "feasibility",
    })
    assert result.lifecycle_route == "B"
    assert result.committee_required is True


def test_missing_project_kind_requires_clarification_and_assigns_nobody():
    result = build_project_intake({
        "project_id": "p-unknown",
        "request_id": "r-unknown",
        "description": "Project description is not enough to classify route",
    })
    assert result.status is IntakeStatus.CLARIFICATION_REQUIRED
    assert result.lifecycle_route == "UNDECIDED"
    assert result.initial_agents == ()
    assert result.initial_stage == 0


def test_project_identity_is_mandatory():
    import pytest
    with pytest.raises(ValueError):
        build_project_intake({"request_id": "r", "project_kind": "NEW"})
