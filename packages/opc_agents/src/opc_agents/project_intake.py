"""Deterministic SCC project-intake routing for new and existing projects.

This module selects a lifecycle route and creates a project-scoped initial
assignment plan. It does not execute agents, create CAYU tasks, grant access,
or approve lifecycle gates. SCC authorizes; CAYU executes.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any
from collections.abc import Mapping

from .registry import AgentRegistry
from .trigger import should_invoke_committee


class ProjectIntakeError(ValueError):
    """Invalid or ambiguous project intake."""


class ProjectKind(str, Enum):
    NEW = "NEW"
    EXISTING = "EXISTING"
    HYBRID = "HYBRID"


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
    workstreams: tuple[IntakeWorkstream, ...] = ()


@dataclass(frozen=True)
class IntakeWorkstream:
    """Validated intake partition; not an execution assignment or approval."""

    workstream_id: str
    kind: str
    owner: str
    scope: str
    dependencies: tuple[str, ...] = ()
    provider_owner: str | None = None
    consumer_owner: str | None = None


# These are initial-stage roles, not a permanent fixed team. The Agent
# Director may propose additional catalog specialists from the project scope.
_INITIAL_ASSIGNMENTS = {
    "A": (1, "preliminary_study", ("sdlc.discovery", "sdlc.customer_discovery")),
    "B": (1, "diagnosis_and_discovery", (
        "sdlc.discovery", "sdlc.solution_architect", "sdlc.security",
        "sdlc.qa", "sdlc.documentation",
    )),
    "C": (1, "hybrid_intake_and_workstream_partition", (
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
_ROUTE_A_EXECUTION_PRECONDITIONS = (
    "INVESTMENT_DECISION_RECORDED",
    "DESIGN_REVIEW_APPROVED_NO_BLOCKING_FINDINGS",
    "ELEVEN_ARTIFACT_DESIGN_PACKAGE_FROZEN",
    "IMPLEMENTATION_BASELINE_SNAPSHOT_DIGEST_VERIFIED",
    "EXACT_SCC_AUTHORIZATION_ACTIVE",
)
_ROUTE_C_PHASES = (
    "RECEPCION_ENCARGO_HIBRIDO",
    "CLASIFICACION_PARTICION_WORKSTREAMS",
    "DISCOVERY_CAPACIDAD_NUEVA",
    "DIAGNOSTICO_ACTIVOS_EXISTENTES",
    "FACTIBILIDAD_INTEGRADA",
    "DECISION_SCC_POR_WORKSTREAM",
    "REQUISITOS_ARQUITECTURA_INTEGRADA",
    "SEGURIDAD_MIGRACION_INTEGRACION_PRUEBAS",
    "REVISION_FORMAL_MULTIDISCIPLINARIA",
    "DESIGN_PACKAGE_BASELINE_INTEGRADA",
    "AUTORIZACION_EJECUCION_GOBERNADA",
    "VERIFICACION_ACEPTACION_OPERACION",
)
_ROUTE_C_EXECUTION_PRECONDITIONS = (
    "NEW_CAPABILITY_DISCOVERY_COMPLETE",
    "EXISTING_ASSET_READ_ONLY_BASELINE_COMPLETE",
    "WORKSTREAM_PARTITION_COMPLETE_NO_ORPHANS",
    "SHARED_INTERFACE_OWNERS_AND_CONTRACTS_DEFINED",
    "PER_WORKSTREAM_SCC_DECISIONS_RECORDED",
    "INTEGRATED_DESIGN_PACKAGE_AND_SNAPSHOT_VERIFIED",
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



def _validate_hybrid_workstreams(raw: Any) -> tuple[IntakeWorkstream, ...]:
    """Require a complete NEW/EXISTING partition and owned SHARED interfaces."""
    if not isinstance(raw, (list, tuple)) or not raw:
        raise ProjectIntakeError("HYBRID intake requires a non-empty workstreams array")
    normalized: list[IntakeWorkstream] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        if not isinstance(item, Mapping):
            raise ProjectIntakeError(f"workstreams[{index}] must be an object")
        raw_workstream_id = item.get("workstream_id")
        workstream_id = raw_workstream_id.strip() if isinstance(raw_workstream_id, str) else raw_workstream_id
        kind = item.get("kind")
        owner = item.get("owner")
        scope = item.get("scope")
        for field, value in (("workstream_id", workstream_id), ("owner", owner), ("scope", scope)):
            if not isinstance(value, str) or not value.strip():
                raise ProjectIntakeError(f"workstreams[{index}].{field} is required")
        if workstream_id in seen:
            raise ProjectIntakeError("workstream_id values must be unique")
        if kind not in {"NEW", "EXISTING", "SHARED"}:
            raise ProjectIntakeError(f"workstreams[{index}].kind must be NEW, EXISTING or SHARED")
        raw_dependencies = item.get("dependencies", ())
        if not isinstance(raw_dependencies, (list, tuple)) or any(
            not isinstance(value, str) or not value.strip() for value in raw_dependencies
        ):
            raise ProjectIntakeError(f"workstreams[{index}].dependencies must be a string array")
        provider_owner = item.get("provider_owner")
        consumer_owner = item.get("consumer_owner")
        if kind == "SHARED":
            if not all(isinstance(value, str) and value.strip() for value in (provider_owner, consumer_owner)):
                raise ProjectIntakeError(
                    f"workstreams[{index}] SHARED interface requires provider_owner and consumer_owner"
                )
        elif provider_owner is not None or consumer_owner is not None:
            raise ProjectIntakeError("provider_owner/consumer_owner apply only to SHARED workstreams")
        normalized.append(IntakeWorkstream(
            workstream_id=workstream_id.strip(),
            kind=kind,
            owner=owner.strip(),
            scope=scope.strip(),
            dependencies=tuple(value.strip() for value in raw_dependencies),
            provider_owner=provider_owner.strip() if isinstance(provider_owner, str) else None,
            consumer_owner=consumer_owner.strip() if isinstance(consumer_owner, str) else None,
        ))
        seen.add(workstream_id.strip())
    kinds = {item.kind for item in normalized}
    if not {"NEW", "EXISTING"}.issubset(kinds):
        raise ProjectIntakeError("HYBRID route requires at least one NEW and one EXISTING workstream")
    for item in normalized:
        if item.workstream_id in item.dependencies:
            raise ProjectIntakeError("a workstream cannot depend on itself")
        missing = set(item.dependencies) - seen
        if missing:
            raise ProjectIntakeError(
                "workstream dependencies reference unknown IDs: " + ", ".join(sorted(missing))
            )
    return tuple(normalized)


def build_project_intake(
    event: Mapping[str, Any],
    *,
    registry: AgentRegistry | None = None,
) -> ProjectIntake:
    """Select Route A, B or C from explicit project-kind evidence.

    Never infer project kind from prose. Ambiguous or missing status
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
            missing_information=("project_kind: NEW, EXISTING or HYBRID",),
            lifecycle_phases=(),
            execution_preconditions=(),
        )

    if kind is ProjectKind.HYBRID:
        workstreams = _validate_hybrid_workstreams(event.get("workstreams"))
        route = "C"
    else:
        workstreams = ()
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
        lifecycle_phases=(
            _ROUTE_A_PHASES if route == "A" else
            _ROUTE_B_PHASES if route == "B" else _ROUTE_C_PHASES
        ),
        execution_preconditions=(
            _ROUTE_A_EXECUTION_PRECONDITIONS if route == "A" else
            ("READ_ONLY_DIAGNOSIS_COMPLETE", "INTERVENTION_BASELINE_APPROVED",
             "EXACT_SCC_AUTHORIZATION_ACTIVE") if route == "B" else
            _ROUTE_C_EXECUTION_PRECONDITIONS
        ),
        workstreams=workstreams,
    )


__all__ = [
    "IntakeStatus", "IntakeWorkstream", "ProjectIntake", "ProjectIntakeError", "ProjectKind",
    "build_project_intake",
]
