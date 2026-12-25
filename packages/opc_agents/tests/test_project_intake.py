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
    assert result.lifecycle_phases == (
        "RECEPCION_NECESIDAD", "DISCOVERY_PRODUCTO", "PREFACTIBILIDAD",
        "FACTIBILIDAD", "DECISION_INVERSION_SCC",
        "DEFINICION_PRODUCTO_REQUISITOS", "DISENO_UX_UI_ARQUITECTURA",
        "SEGURIDAD_INTEGRACION_PRUEBAS", "REVISION_FORMAL_DISENO",
        "ESPECIFICACION_LINEA_BASE", "AUTORIZACION_SCC_EJECUCION_CAYU",
        "VERIFICACION_ACEPTACION_OPERACION",
    )
    assert result.execution_preconditions == (
        "INVESTMENT_DECISION_RECORDED",
        "DESIGN_REVIEW_APPROVED_NO_BLOCKING_FINDINGS",
        "ELEVEN_ARTIFACT_DESIGN_PACKAGE_FROZEN",
        "IMPLEMENTATION_BASELINE_SNAPSHOT_DIGEST_VERIFIED",
        "EXACT_SCC_AUTHORIZATION_ACTIVE",
    )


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
    assert result.lifecycle_phases == (
        "DIAGNOSTICO_DESCUBRIMIENTO", "EVALUACION_ESTADO_FACTIBILIDAD",
        "ESTRATEGIA_INTERVENCION", "ARQUITECTURA_PLAN_OBJETIVO",
        "EJECUCION_CONTROLADA", "VALIDACION_ACEPTACION",
        "OPERACION_EVOLUCION",
    )
    assert "EXACT_SCC_AUTHORIZATION_ACTIVE" in result.execution_preconditions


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
    assert result.lifecycle_phases == ()
    assert result.execution_preconditions == ()


def test_project_identity_is_mandatory():
    import pytest
    with pytest.raises(ValueError):
        build_project_intake({"request_id": "r", "project_kind": "NEW"})
