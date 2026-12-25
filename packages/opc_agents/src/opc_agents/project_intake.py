"""Deterministic SCC project-intake routing for new and existing projects.

This module selects a lifecycle route and creates a project-scoped initial
assignment plan. It does not execute agents, create CAYU tasks, grant access,
or approve lifecycle gates. SCC authorizes; CAYU executes.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping

from .registry import AgentRegistry
from .trigger import should_invoke_committee


class ProjectIntakeError(ValueError):
    """Invalid or ambiguous project intake."""


class ProjectKind(str, Enum):
    NEW = "NEW"
    EXISTING = "EXISTING"


class IntakeStatus(str, Enum):
    ROUTE_SELECTED = "ROUTE_SELECTED"
    CLARIFICATION_REQUIRED = "CLARIFICATION_REQUIRED"


@dataclass(frozen=True)
class ProjectIntake:
    project_id: str
    request_id: str
    project_kind: ProjectKind
    description: str
    lifecycle_route: str
    initial_stage: int
    initial_stage_name: str
    initial_agents: tuple[str, ...]
    transversal_functions: tuple[str, ...]
    committee_required: bool
    committee_reason: str
    status: IntakeStatus
    missing_information: tuple[str, ...]
    lifecycle_phases: tuple[str, ...]
    execution_preconditions: tuple[str, ...]


# These are initial-stage roles, not a permanent fixed team. The Agent
# Director may propose additional catalog specialists from the project scope.
_INITIAL_ASSIGNMENTS = {
    "A": (1, "preliminary_study", ("sdlc.discovery", "sdlc.customer_discovery")),
    "B": (1, "diagnosis_and_discovery", (
        "sdlc.discovery", "sdlc.solution_architect", "sdlc.security",
        "sdlc.qa", "sdlc.documentation",
    )),
}

_TRANSVERSAL_FUNCTIONS = (
    "SCC Project Director",
    "SCC Memory Manager",
    "SCC Copilot",
    "OPC Agent Director / Agent Selector",
    "OPC Prompt Director",
    "QCID — Calidad Total y Mejora Continua",
)

# Route A is a product lifecycle contract, not an execution schedule. These
# phases describe the ordered work; SCC remains responsible for each decision
# and CAYU receives work only after the exact implementation baseline is
# authorized. No phase is auto-approved by selecting the route.
_ROUTE_A_PHASES = (
    "RECEPCION_NECESIDAD",
    "DISCOVERY_PRODUCTO",
    "PREFactIBILIDAD",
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
_ROUTE_A_EXECUTION_PRECONDITIONS = (
    "INVESTMENT_DECISION_RECORDED",
    "DESIGN_REVIEW_APPROVED_NO_BLOCKING_FINDINGS",
    "ELEVEN_ARTIFACT_DESIGN_PACKAGE_FROZEN",
    "IMPLEMENTATION_BASELINE_SNAPSHOT_DIGEST_VERIFIED",
    "EXACT_SCC_AUTHORIZATION_ACTIVE",
)
_ROUTE_B_PHASES = (
    "DIAGNOSTICO_DESCUBRIMIENTO",
    "EVALUACION_ESTADO_FACTIBILIDAD",
    "ESTRATEGIA_INTERVENCION",
    "ARQUITECTURA_PLAN_OBJETIVO",
    "EJECUCION_CONTROLADA",
    "VALIDACION_ACEPTACION",
    "OPERACION_EVOLUCION",
)


def build_project_intake(
    event: Mapping[str, Any],
    *,
    registry: AgentRegistry | None = None,
) -> ProjectIntake:
    """Select Route A or B from explicit project-kind evidence.

    Never infer NEW versus EXISTING from prose. Ambiguous or missing status
    returns CLARIFICATION_REQUIRED and creates no execution assignment.
    """
    if not isinstance(event, Mapping):
        raise ProjectIntakeError("event must be a mapping")
    project_id = event.get("project_id")
    request_id = event.get("request_id")
    description = event.get("description") or event.get("project_description") or ""
    if not isinstance(project_id, str) or not project_id.strip():
        raise ProjectIntakeError("project_id is required")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ProjectIntakeError("request_id is required")
    if not isinstance(description, str):
        raise ProjectIntakeError("description must be text")

    raw_kind = event.get("project_kind")
    try:
        kind = ProjectKind(raw_kind)
    except (TypeError, ValueError):
        return ProjectIntake(
            project_id=project_id.strip(),
            request_id=request_id.strip(),
            project_kind=ProjectKind.NEW,
            description=description.strip(),
            lifecycle_route="UNDECIDED",
            initial_stage=0,
            initial_stage_name="intake_clarification",
            initial_agents=(),
            transversal_functions=_TRANSVERSAL_FUNCTIONS,
            committee_required=False,
            committee_reason="project_kind_missing_or_invalid",
            status=IntakeStatus.CLARIFICATION_REQUIRED,
            missing_information=("project_kind: NEW or EXISTING",),
            lifecycle_phases=(),
            execution_preconditions=(),
        )

    route = "A" if kind is ProjectKind.NEW else "B"
    stage, stage_name, agents = _INITIAL_ASSIGNMENTS[route]
    catalog = registry or AgentRegistry()
    unknown = tuple(agent_id for agent_id in agents if agent_id not in catalog.ids())
    if unknown:
        raise ProjectIntakeError(
            "initial route assignment references unknown OPC agents: " + ", ".join(unknown)
        )

    intent = "new_product_proposal" if kind is ProjectKind.NEW else str(
        event.get("intent", "")
    ).strip().lower()
    gate = str(event.get("lifecycle_gate", "")).strip().lower()
    committee_event = {
        "committee_requested": event.get("committee_requested") is True,
        "intent": intent,
        "lifecycle_gate": gate,
        "allocate_development_budget": event.get("allocate_development_budget") is True,
    }
    trigger = should_invoke_committee(committee_event)
    return ProjectIntake(
        project_id=project_id.strip(),
        request_id=request_id.strip(),
        project_kind=kind,
        description=description.strip(),
        lifecycle_route=route,
        initial_stage=stage,
        initial_stage_name=stage_name,
        initial_agents=agents,
        transversal_functions=_TRANSVERSAL_FUNCTIONS,
        committee_required=trigger.required,
        committee_reason=trigger.reason,
        status=IntakeStatus.ROUTE_SELECTED,
        missing_information=(),
        lifecycle_phases=_ROUTE_A_PHASES if route == "A" else _ROUTE_B_PHASES,
        execution_preconditions=(
            _ROUTE_A_EXECUTION_PRECONDITIONS if route == "A" else
            ("READ_ONLY_DIAGNOSIS_COMPLETE", "INTERVENTION_BASELINE_APPROVED",
             "EXACT_SCC_AUTHORIZATION_ACTIVE")
        ),
    )


__all__ = [
    "IntakeStatus", "ProjectIntake", "ProjectIntakeError", "ProjectKind",
    "build_project_intake",
]
