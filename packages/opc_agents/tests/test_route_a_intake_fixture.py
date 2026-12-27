from __future__ import annotations

from opc_agents.project_intake import IntakeStatus
from opc_agents.route_a_intake_fixture import (
    build_route_a_intake,
    build_route_a_intake_event,
)

EXPECTED_ROUTE_A_PHASE_NAMES = (
    "RECEPCION_NECESIDAD",
    "DISCOVERY_PRODUCTO",
    "PREFACTIBILIDAD",
    "FACTIBILIDAD",
    "DECISION_INVERSION_SCC",
    "DEFINICION_PRODUCTO_REQUISITOS",
    "DISENO_UX_UI_ARQUITECTURA",
    "SEGURIDAD_INTEGRACION_PRUEBAS",
    "REVISION_FORMAL_DISENO",
    "ESPECIFICACION_LINEA_BASE",
    "AUTORIZACION_SCC_EJECUCION_CAYU",
    "VERIFICACION_ACEPTACION_OPERACION",
)


def test_route_a_intake_event_is_minimal_and_valid():
    event = build_route_a_intake_event(
        project_id="p-calc-1",
        request_id="r-calc-1",
        description="Scientific calculator web app for engineering students",
    )
    assert event["project_id"] == "p-calc-1"
    assert event["request_id"] == "r-calc-1"
    assert event["project_kind"] == "NEW"
    assert event["description"].startswith("Scientific calculator")


def test_route_a_intake_selects_route_a_and_twelve_canonical_phases():
    intake = build_route_a_intake(
        project_id="p-calc-1",
        request_id="r-calc-1",
        description="Scientific calculator web app for engineering students",
    )
    assert intake.project_id == "p-calc-1"
    assert intake.request_id == "r-calc-1"
    assert intake.lifecycle_route == "A"
    assert intake.status is IntakeStatus.ROUTE_SELECTED
    assert intake.initial_stage == 1
    assert intake.initial_stage_name == "preliminary_study"
    assert intake.lifecycle_phases == EXPECTED_ROUTE_A_PHASE_NAMES
    assert intake.initial_agents
    assert intake.execution_preconditions
