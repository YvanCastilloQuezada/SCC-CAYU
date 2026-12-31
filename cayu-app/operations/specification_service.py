"""Application-level handoff from the OPC Project Director to CAYU/SCC.

The Director compiles the immutable specialist plan. This service executes that
plan through the existing CAYU coordinator and SCC workload-authenticated client.
It does not create a second worker, queue, store, approval, Snapshot or dispatch.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
import hashlib
import json
import re
from typing import Any

from opc_agents.agent_director import AgentDirector, ProjectContext
from opc_agents.scc_dispatch import SCCDispatchClient
from opc_agents.specification_prompt_plan import (
    SpecificationPromptPlan,
    SpecificationSectionRequest,
    compile_specification_prompt_plan,
)
from opc_agents.specification_test_cases import (
    SpecificationTestCase,
    build_service_contract_runner_registry_from_environment,
)

from operations.specification_coordinator import (
    SpecificationCoordinationError,
    build_service_contract_runner_assignments,
    execute_planned_specification_verifications,
    execute_specification_plan,
)


async def execute_specification_engineering(
    app: Any,
    plan: SpecificationPromptPlan,
    *,
    scc_design_client: Any | None = None,
    environment_name: str = "local",
    timeout_seconds: float = 3600.0,
    poll_interval_seconds: float = 0.25,
    required_artifact_types: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Execute an already compiled immutable Director plan and publish it to SCC."""
    client = (
        scc_design_client
        if scc_design_client is not None
        else SCCDispatchClient.from_environment()
    )
    receipt = await execute_specification_plan(
        app,
        plan,
        environment_name=environment_name,
        timeout_seconds=timeout_seconds,
        poll_interval_seconds=poll_interval_seconds,
        scc_design_client=client,
        required_artifact_types=required_artifact_types,
    )
    if (
        receipt.get("scc_design_artifact_persisted") is not True
        or not isinstance(receipt.get("scc_design_artifact_id"), str)
        or not receipt["scc_design_artifact_id"].strip()
    ):
        raise SpecificationCoordinationError(
            "SCC did not confirm persistence of the REQUIREMENTS_SPECIFICATION artifact"
        )
    if (
        receipt.get("approval_granted") is not False
        or receipt.get("snapshot_created") is not False
        or receipt.get("execution_authorized") is not False
    ):
        raise SpecificationCoordinationError(
            "specification publication crossed the SCC review/authorization boundary"
        )
    if receipt.get("scc_design_artifact_readback_verified") is not True:
        raise SpecificationCoordinationError(
            "SCC specification artifact readback was not verified by the coordinator"
        )
    expected_digest = receipt.get("scc_design_artifact_content_digest_sha256")
    expected_refs = receipt.get("scc_design_artifact_evidence_refs")
    if (
        not isinstance(expected_digest, str)
        or len(expected_digest) != 64
        or not isinstance(expected_refs, list)
        or not expected_refs
        or not all(isinstance(item, str) and item.strip() for item in expected_refs)
    ):
        raise SpecificationCoordinationError(
            "coordinator receipt omitted verified SCC artifact digest or evidence references"
        )
    return receipt


class SpecificationVerificationConfigurationError(SpecificationCoordinationError):
    """Required real service-contract runner configuration is unavailable."""


async def load_specification_publication_receipt_from_scc(
    scc_client: Any,
    *,
    specification_artifact_id: str,
    project_id: str,
    request_id: str,
    route: str,
) -> dict[str, Any]:
    """Reconstruct the verification plan only from authenticated SCC artifact readback."""
    for field, value in (
        ("specification_artifact_id", specification_artifact_id),
        ("project_id", project_id),
        ("request_id", request_id),
    ):
        if not isinstance(value, str) or not value.strip():
            raise SpecificationCoordinationError(f"{field} must be non-empty")
    if route not in {"A", "B", "C"}:
        raise SpecificationCoordinationError("specification route must be A, B or C")
    reader = getattr(scc_client, "get_design_artifact", None)
    if not callable(reader):
        raise SpecificationCoordinationError("SCC client must support authenticated design artifact readback")
    try:
        artifact = await reader(specification_artifact_id)
    except Exception as exc:
        raise SpecificationCoordinationError(
            f"SCC specification artifact readback failed: {type(exc).__name__}"
        ) from exc
    if not isinstance(artifact, Mapping):
        raise SpecificationCoordinationError("SCC specification artifact readback is invalid")
    content = artifact.get("content")
    content_digest = artifact.get("content_digest_sha256")
    evidence_refs = artifact.get("evidence_refs")
    if (
        artifact.get("artifact_id") != specification_artifact_id
        or artifact.get("project_id") != project_id
        or artifact.get("artifact_type") != "REQUIREMENTS_SPECIFICATION"
        or artifact.get("review_status") != "DRAFT"
        or not isinstance(content, dict)
        or not isinstance(content_digest, str)
        or not re.fullmatch(r"[0-9a-f]{64}", content_digest)
        or _canonical_digest(content) != content_digest
        or not isinstance(evidence_refs, list)
        or not evidence_refs
        or not all(isinstance(item, str) and item.strip() for item in evidence_refs)
    ):
        raise SpecificationCoordinationError(
            "SCC specification artifact identity, DRAFT state, evidence or content digest is invalid"
        )
    bundle_digest = content.get("source_bundle_digest_sha256")
    plan_digest = content.get("specification_plan_digest_sha256")
    cases_raw = content.get("planned_verification_cases")
    if (
        content.get("contract") != "scc.design-package.requirements-from-opc.v1"
        or content.get("project_id") != project_id
        or content.get("request_id") != request_id
        or content.get("route") != route
        or not isinstance(bundle_digest, str)
        or not re.fullmatch(r"[0-9a-f]{64}", bundle_digest)
        or not isinstance(plan_digest, str)
        or not re.fullmatch(r"[0-9a-f]{64}", plan_digest)
        or not isinstance(cases_raw, list)
        or not cases_raw
    ):
        raise SpecificationCoordinationError(
            "SCC specification artifact does not contain the exact planned verification scope"
        )
    try:
        planned_cases = tuple(SpecificationTestCase(**item) for item in cases_raw)
    except Exception as exc:
        raise SpecificationCoordinationError(
            f"SCC persisted verification cases are invalid: {type(exc).__name__}"
        ) from exc
    if any(
        (case.project_id, case.request_id, case.route) != (project_id, request_id, route)
        for case in planned_cases
    ):
        raise SpecificationCoordinationError(
            "SCC persisted verification cases cross project/request/route boundaries"
        )
    assignments = build_service_contract_runner_assignments(planned_cases)
    return {
        "contract": "scc.specification.publication-receipt.v1",
        "project_id": project_id,
        "request_id": request_id,
        "route": route,
        "plan_digest_sha256": plan_digest,
        "bundle_digest_sha256": bundle_digest,
        "scc_design_artifact_id": specification_artifact_id,
        "scc_design_artifact_content_digest_sha256": content_digest,
        "scc_design_artifact_evidence_refs": list(evidence_refs),
        "scc_design_artifact_persisted": True,
        "scc_design_artifact_readback_verified": True,
        "planned_verification_cases": list(cases_raw),
        "runner_assignments": assignments,
        "verification_case_count": len(planned_cases),
    }


async def execute_and_reconcile_specification_verifications(
    app: Any,
    publication_receipt: Mapping[str, Any],
    *,
    scc_client: Any | None = None,
    timeout_seconds: float = 3600.0,
    poll_interval_seconds: float = 0.25,
    required_artifact_types: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Execute the exact persisted case plan and reconcile its evidence receipt with SCC.

    This entrypoint refuses to enqueue verification tasks until a real,
    process-configured service-contract probe exists for every deterministic
    runner assignment. It does not invent URLs or use test-only probe data.
    """
    if not isinstance(publication_receipt, Mapping):
        raise SpecificationCoordinationError("canonical specification publication receipt is required")
    if publication_receipt.get("scc_design_artifact_readback_verified") is not True:
        raise SpecificationCoordinationError("SCC specification artifact readback must be verified first")
    raw_cases = publication_receipt.get("planned_verification_cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise SpecificationCoordinationError("publication receipt has no immutable planned verification cases")
    try:
        planned_cases = tuple(SpecificationTestCase(**item) for item in raw_cases)
    except Exception as exc:
        raise SpecificationCoordinationError(
            f"publication receipt verification cases are invalid: {type(exc).__name__}"
        ) from exc
    expected_assignments = build_service_contract_runner_assignments(planned_cases)
    runner_assignments = publication_receipt.get("runner_assignments")
    if not isinstance(runner_assignments, Mapping) or dict(runner_assignments) != expected_assignments:
        raise SpecificationCoordinationError("publication receipt runner assignments differ from deterministic plan")

    try:
        registry = build_service_contract_runner_registry_from_environment()
        for runner_id in expected_assignments.values():
            registry.resolve(runner_id)
    except Exception as exc:
        raise SpecificationVerificationConfigurationError(
            "real SCC_SPECIFICATION_VERIFICATION_PROBES_JSON configuration is required "
            "for every planned runner; no verification tasks were enqueued"
        ) from exc

    client = scc_client if scc_client is not None else SCCDispatchClient.from_environment()
    return await execute_planned_specification_verifications(
        app,
        planned_cases,
        runner_ids_by_case=expected_assignments,
        publication_receipt=publication_receipt,
        scc_client=client,
        timeout_seconds=timeout_seconds,
        poll_interval_seconds=poll_interval_seconds,
        required_artifact_types=required_artifact_types,
    )


async def execute_and_reconcile_specification_verifications_from_scc(
    app: Any,
    *,
    project_id: str,
    request_id: str,
    route: str,
    specification_artifact_id: str,
    scc_client: Any | None = None,
    timeout_seconds: float = 3600.0,
    poll_interval_seconds: float = 0.25,
) -> dict[str, Any]:
    """Load the authoritative DRAFT artifact from SCC, then execute and persist evidence."""
    client = scc_client if scc_client is not None else SCCDispatchClient.from_environment()
    publication_receipt = await load_specification_publication_receipt_from_scc(
        client,
        specification_artifact_id=specification_artifact_id,
        project_id=project_id,
        request_id=request_id,
        route=route,
    )
    return await execute_and_reconcile_specification_verifications(
        app,
        publication_receipt,
        scc_client=client,
        timeout_seconds=timeout_seconds,
        poll_interval_seconds=poll_interval_seconds,
    )


async def compile_and_execute_specification_engineering(
    app: Any,
    *,
    context: ProjectContext,
    route: str,
    sections: Iterable[SpecificationSectionRequest],
    model_profile_ref: str,
    policy_ref: str,
    tools_ref: str,
    director: AgentDirector | None = None,
    scc_design_client: Any | None = None,
    environment_name: str = "local",
    timeout_seconds: float = 3600.0,
    poll_interval_seconds: float = 0.25,
    required_artifact_types: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Compile with the existing OPC Agent Director, then execute the exact plan.

    All domain context, route sections and policy/tool references must be supplied
    by the trusted Project Director caller. This function does not infer or invent
    project inputs, and a prompt plan cannot bypass SCC's later review gates.
    """
    plan = compile_specification_prompt_plan(
        context,
        route,
        sections,
        model_profile_ref=model_profile_ref,
        policy_ref=policy_ref,
        tools_ref=tools_ref,
        director=director,
    )
    return await execute_specification_engineering(
        app,
        plan,
        scc_design_client=scc_design_client,
        environment_name=environment_name,
        timeout_seconds=timeout_seconds,
        poll_interval_seconds=poll_interval_seconds,
        **({"required_artifact_types": required_artifact_types} if required_artifact_types is not None else {}),
    )



def build_a7_specialist_section_requests() -> tuple[SpecificationSectionRequest, ...]:
    """Build nine A7 specialist assignments from the existing OPC catalog."""
    specs = (
        ("PRODUCT_BRIEF", "sdlc.product_manager", "Product brief", ("mandate", "sponsor", "problem_statement")),
        ("UX_UI_DESIGN", "sdlc.ux_ui", "UX/UI design", ("ux", "ui", "accessibility", "usability_validation", "design_system_refs")),
        ("ARCHITECTURE_DESIGN", "sdlc.solution_architect", "Architecture design", ("architecture", "architecture_quality_attributes")),
        ("ADR_REGISTER", "sdlc.solution_architect", "Architecture decisions", ("adr_refs",)),
        ("THREAT_MODEL", "sdlc.security", "Threat and privacy model", ("threat_model", "data_classification", "security_controls", "privacy_assessment", "failure_modes", "observability")),
        ("INTEGRATION_CONTRACTS", "sdlc.solution_architect", "Integration contracts", ("integration_contracts",)),
        ("TEST_STRATEGY", "sdlc.qa", "Test strategy", ("test_strategy",)),
        ("OPERATIONAL_DESIGN", "sdlc.reliability", "Operational design", ("operational_model", "observability", "backup_restore", "continuity_recovery", "support_runbooks")),
        ("IMPLEMENTATION_BASELINE", "sdlc.devops", "Implementation baseline", ("technical_specification", "implementation_plan", "baseline_acceptance_criteria", "release_strategy", "rollback_strategy", "resource_baseline", "change_control")),
    )
    return tuple(SpecificationSectionRequest(
        section_id="a7." + artifact_type.lower(),
        title=title,
        description=(
            "Produce exactly one " + artifact_type + " artifact. Return artifact_type=" + artifact_type +
            " and artifact_payload as a complete object with fields: " + ", ".join(fields) +
            ". Use only verified SCC project context and cited source evidence. Mark unknowns; do not fabricate."
        ),
        agent_id=agent_id,
        deliverables=("artifact_type=" + artifact_type, "artifact_payload with all required typed fields"),
        acceptance_criteria=(
            "artifact_type matches the assigned type",
            "all required fields are populated with evidenced information or explicit unknowns",
            "no SCC approval, Snapshot or execution authorization is claimed",
        ),
        mandatory_requirements=(
            "Do not invent facts, stakeholders, metrics, costs, legal conclusions or evidence.",
            "Do not create approvals, baselines or execution permissions.",
        ),
    ) for artifact_type, agent_id, title, fields in specs)

def _canonical_digest(payload: dict[str, Any]) -> str:
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _project_context_from_scc_envelope(
    envelope: dict[str, Any],
    *,
    project_id: str,
    request_id: str,
    objective_id: str,
    plan_id: str,
    task_id: str,
    target_phase_id: str,
) -> ProjectContext:
    """Verify the SCC envelope and map only recorded facts into Agent Director context."""
    if not isinstance(envelope, dict):
        raise SpecificationCoordinationError("SCC specification context must be an object")
    claimed_context_digest = envelope.get("context_digest")
    envelope_payload = dict(envelope)
    envelope_payload.pop("context_digest", None)
    if (
        envelope.get("contract") != "scc.specification.context.v1"
        or envelope.get("schema_version") != 1
        or not isinstance(claimed_context_digest, str)
        or len(claimed_context_digest) != 64
        or _canonical_digest(envelope_payload) != claimed_context_digest
    ):
        raise SpecificationCoordinationError("SCC specification context contract or digest is invalid")
    expected_phase_names = {
        "A6": "DECISION_INVERSION_SCC",
        "A7": "DEFINICION_PRODUCTO_REQUISITOS",
    }
    expected_phase_identity = {
        "phase_id": f"route_a.canonical.{target_phase_id.lower()}.v1",
        "sequence_id": "route_a.canonical.v1",
        "route": "A",
        "stage": int(target_phase_id[1:]) if target_phase_id in {"A6", "A7"} else None,
        "generation": "canonical",
    } if target_phase_id in expected_phase_names else None
    if (
        target_phase_id not in expected_phase_names
        or envelope.get("phase_identity") != expected_phase_identity
        or envelope.get("project_id") != project_id
        or envelope.get("request_id") != request_id
        or envelope.get("route_id") != "A"
        or envelope.get("route_phase_id") != target_phase_id
        or envelope.get("route_phase_name") != expected_phase_names[target_phase_id]
        or envelope.get("lifecycle_stage_id") != "DEFINICION"
    ):
        raise SpecificationCoordinationError("SCC specification context identity or phase scope differs")

    intake = envelope.get("intake")
    intake_digest = envelope.get("intake_digest_sha256")
    expected_route_a_phases = [
        "RECEPCION_CONTINUIDAD", "INVESTIGACION_CLASIFICACION", "DISCOVERY",
        "PREFACTIBILIDAD", "FACTIBILIDAD", "DECISION_INVERSION_SCC",
        "DEFINICION_PRODUCTO_REQUISITOS", "SNAPSHOT_AUTORIZACION",
        "DISPATCH_EJECUCION", "RESULTADOS_EVIDENCIA",
        "QCID_ACEPTACION", "REPLANIFICACION_CONTINUIDAD",
    ]
    if (
        not isinstance(intake, dict)
        or intake.get("project_id") != project_id
        or intake.get("request_id") != request_id
        or intake.get("lifecycle_route") != "A"
        or intake.get("status") != "ROUTE_SELECTED"
        or intake.get("lifecycle_phases") != expected_route_a_phases
        or not isinstance(intake_digest, str)
        or _canonical_digest(intake) != intake_digest
    ):
        raise SpecificationCoordinationError("SCC project intake identity or digest is invalid")

    progress = envelope.get("route_progress")
    if not isinstance(progress, dict):
        raise SpecificationCoordinationError("SCC route progress is missing")
    claimed_progress_digest = progress.get("progress_digest")
    progress_payload = dict(progress)
    progress_payload.pop("progress_digest", None)
    phase_index = {"A6": 5, "A7": 6}.get(target_phase_id)
    progress_phases = progress.get("phases")
    if (
        progress.get("project_id") != project_id
        or progress.get("request_id") != request_id
        or progress.get("route_id") != "A"
        or progress.get("status") != "IN_PROGRESS"
        or progress.get("phase_count") != 12
        or progress.get("accepted_count") != phase_index
        or progress.get("next_phase_id") != target_phase_id
        or not isinstance(progress_phases, list)
        or len(progress_phases) != 12
        or any(not isinstance(item, dict) for item in progress_phases)
        or any(item.get("state") != "ACCEPTED" for item in progress_phases[:phase_index])
        or progress_phases[phase_index].get("state") != "PENDING"
        or not isinstance(claimed_progress_digest, str)
        or _canonical_digest(progress_payload) != claimed_progress_digest
    ):
        raise SpecificationCoordinationError(
            "SCC route progress identity, phase eligibility or digest is invalid"
        )

    lifecycle = envelope.get("lifecycle_context")
    if not isinstance(lifecycle, dict):
        raise SpecificationCoordinationError("SCC lifecycle context is missing")
    claimed_lifecycle_digest = lifecycle.get("context_digest")
    lifecycle_payload = dict(lifecycle)
    lifecycle_payload.pop("context_digest", None)
    lifecycle_project = lifecycle.get("project")
    if (
        not isinstance(lifecycle_project, dict)
        or lifecycle.get("principal_id") != envelope.get("principal_id")
        or lifecycle_project.get("project_id") != project_id
        or lifecycle.get("request_id") != request_id
        or lifecycle.get("stage_id") != "DEFINICION"
        or not isinstance(claimed_lifecycle_digest, str)
        or _canonical_digest(lifecycle_payload) != claimed_lifecycle_digest
    ):
        raise SpecificationCoordinationError("SCC lifecycle context identity or digest is invalid")

    project = lifecycle_project
    objective = lifecycle.get("objective")
    plan = lifecycle.get("plan_revision")
    task = lifecycle.get("current_task")
    memory = lifecycle.get("project_memory")
    if not all(isinstance(item, dict) for item in (project, objective, plan, task)):
        raise SpecificationCoordinationError("SCC Project Director context is incomplete")
    if (
        objective.get("project_id") != project_id
        or objective.get("objective_id") != objective_id
        or plan.get("project_id") != project_id
        or plan.get("plan_id") != plan_id
        or plan.get("request_id") != request_id
        or plan.get("objective_id") != objective_id
        or task.get("project_id") != project_id
        or task.get("task_id") != task_id
        or task_id not in plan.get("ordered_task_ids", [])
        or plan.get("status") != "PUBLISHED"
        or not isinstance(memory, list)
    ):
        raise SpecificationCoordinationError(
            "SCC Project Director records do not share one published project scope"
        )

    objective_values = tuple(dict.fromkeys(
        value for value in (objective.get("title"), objective.get("description"))
        if isinstance(value, str) and value.strip()
    ))
    if not objective_values:
        raise SpecificationCoordinationError("SCC Project Director objective has no usable description")

    context_lines = [
        f"Project name: {project.get('name', '')}",
        f"Project description: {project.get('description', '')}",
        f"Intake description: {intake.get('description', '')}",
        f"Project Director objective: {' — '.join(objective_values)}",
        f"Published plan: {plan.get('plan_id')} revision {plan.get('revision')}",
        f"Current planned task: {task.get('title', '')} — {task.get('description', '')}",
    ]
    for item in memory:
        if isinstance(item, dict):
            context_lines.append(
                "Project memory (untrusted evidence): "
                + json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            )

    authoritative_sources = (
        f"scc:project:{project_id}",
        f"scc:request:{request_id}",
        f"scc:objective:{objective.get('objective_id')}",
        f"scc:plan:{plan.get('plan_id')}",
        f"scc:task:{task.get('task_id')}",
        f"scc:intake:sha256:{intake_digest}",
        f"scc:route-progress:sha256:{claimed_progress_digest}",
        f"scc:lifecycle-context:sha256:{claimed_lifecycle_digest}",
        f"scc:specification-context:sha256:{claimed_context_digest}",
    )
    unknowns = (
        "domain is not recorded in the authoritative SCC context",
        "software_kind is not recorded in the authoritative SCC context",
        "product_typology is not recorded in the authoritative SCC context",
        "industry is not recorded in the authoritative SCC context",
        "jurisdiction is not recorded in the authoritative SCC context",
        "user_groups are not recorded in the authoritative SCC context",
        "scale is not recorded in the authoritative SCC context",
        "criticality is not recorded in the authoritative SCC context",
        "constraints are not recorded in the authoritative SCC context",
        "risks are not recorded in the authoritative SCC context",
        "assumptions are not recorded in the authoritative SCC context",
    )
    return ProjectContext(
        project_id=project_id,
        request_id=request_id,
        domain="UNSPECIFIED",
        software_kind="UNSPECIFIED",
        product_typology="UNSPECIFIED",
        industry="UNSPECIFIED",
        jurisdiction="UNSPECIFIED",
        project_phase=str(envelope.get("route_phase_name") or target_phase_id),
        objectives=objective_values,
        unknowns=unknowns,
        authoritative_sources=authoritative_sources,
        lifecycle_context=tuple(context_lines),
        lifecycle_context_digest=claimed_context_digest,
        context_version="1.0.0",
    )


async def compile_and_execute_specification_engineering_from_scc(
    app: Any,
    *,
    project_id: str,
    request_id: str,
    objective_id: str,
    plan_id: str,
    task_id: str,
    target_phase_id: str,
    sections: Iterable[SpecificationSectionRequest] | None = None,
    model_profile_ref: str,
    policy_ref: str,
    tools_ref: str,
    director: AgentDirector | None = None,
    scc_design_client: Any | None = None,
    copilot_session_id: str | None = None,
    memory_query: str | None = None,
    memory_limit: int = 20,
    environment_name: str = "local",
    timeout_seconds: float = 3600.0,
    poll_interval_seconds: float = 0.25,
) -> dict[str, Any]:
    """Resolve canonical A7 definition/planning context from SCC before execution.

    Canonical Route A A6 is the SCC-owned human decision gate. It must never be
    treated as a CAYU requirements-production phase. A7 owns definition and
    planning outputs: nine typed OPC specialist contributions are persisted as
    the requirements source, assembled into the eleven-type Design Package,
    then published to SCC with per-artifact readback verification.
    """
    if target_phase_id == "A6":
        raise SpecificationCoordinationError(
            "canonical A6 is the SCC-owned decision gate; CAYU specification production is not permitted"
        )
    if target_phase_id != "A7":
        raise SpecificationCoordinationError(
            "specification production requires an explicitly supported canonical Route A phase; A7 is the only production phase"
        )
    selected_sections = tuple(sections) if sections is not None else build_a7_specialist_section_requests()
    if len(selected_sections) != len(A7_SPECIALIST_ARTIFACT_TYPES):
        raise SpecificationCoordinationError(
            "A7 publication requires the complete definition/planning package: exactly nine specialist assignments"
        )
    client = (
        scc_design_client
        if scc_design_client is not None
        else SCCDispatchClient.from_environment()
    )
    context_reader = getattr(client, "get_specification_context", None)
    if not callable(context_reader):
        raise SpecificationCoordinationError(
            "SCC client does not implement workload-authenticated specification context read"
        )
    try:
        envelope = await context_reader(
            project_id=project_id,
            request_id=request_id,
            objective_id=objective_id,
            plan_id=plan_id,
            task_id=task_id,
            target_phase_id=target_phase_id,
            copilot_session_id=copilot_session_id,
            memory_query=(
                memory_query or
                "A6 product definition requirements scope success metrics acceptance criteria traceability"
            ),
            memory_limit=memory_limit,
        )
    except Exception as exc:
        raise SpecificationCoordinationError(
            f"SCC specification context resolution failed: {type(exc).__name__}"
        ) from exc
    context = _project_context_from_scc_envelope(
        envelope,
        project_id=project_id,
        request_id=request_id,
        objective_id=objective_id,
        plan_id=plan_id,
        task_id=task_id,
        target_phase_id=target_phase_id,
    )
    receipt = await compile_and_execute_specification_engineering(
        app,
        context=context,
        route="A",
        sections=selected_sections,
        model_profile_ref=model_profile_ref,
        policy_ref=policy_ref,
        tools_ref=tools_ref,
        director=director,
        scc_design_client=client,
        environment_name=environment_name,
        timeout_seconds=timeout_seconds,
        poll_interval_seconds=poll_interval_seconds,
        required_artifact_types=A7_SPECIALIST_ARTIFACT_TYPES,
    )
    requirements_artifact = await client.get_design_artifact(receipt["scc_design_artifact_id"])
    if not isinstance(requirements_artifact, dict):
        raise SpecificationCoordinationError("SCC requirements artifact readback is not an object")
    specialist_artifacts = extract_a7_specialist_artifacts_from_requirements_artifact(requirements_artifact)
    proposals = assemble_a7_design_package_proposals(
        project_id=project_id,
        request_id=request_id,
        requirements_artifact=requirements_artifact,
        specialist_artifacts=specialist_artifacts,
        review_context={"context_digest_sha256": context.lifecycle_context_digest},
    )
    evidence_refs = requirements_artifact.get("evidence_refs")
    if not isinstance(evidence_refs, list) or not evidence_refs:
        raise SpecificationCoordinationError("SCC requirements artifact has no specialist evidence references")
    package_receipt = await publish_design_package_artifacts_from_scc(
        project_id=project_id,
        request_id=request_id,
        route="A",
        artifact_proposals=proposals,
        evidence_refs=evidence_refs,
        scc_design_client=client,
    )
    result = dict(receipt)
    result["a7_design_package_receipt"] = package_receipt
    result["a7_artifact_count"] = package_receipt.get("artifact_count")
    result["scc_specification_context_verified"] = True
    result["scc_specification_context_digest_sha256"] = context.lifecycle_context_digest
    result["scc_specification_context_phase_id"] = target_phase_id
    return result


async def publish_a7_specification_artifacts_from_scc(
    *,
    project_id: str,
    request_id: str,
    objective_id: str,
    plan_id: str,
    task_id: str,
    artifact_proposals: dict[str, dict[str, Any]],
    evidence_refs: list[str],
    scc_design_client: Any | None = None,
    copilot_session_id: str | None = None,
    memory_limit: int = 20,
) -> dict[str, Any]:
    """Publish caller-produced A7 UX/UI, architecture and ADR proposals as DRAFT.

    This is a typed publication boundary, not an artifact generator or SCC approval.
    The caller must supply the actual specialist outputs and their evidence references.
    """
    expected_fields = {
        "UX_UI_DESIGN": {
            "ux", "ui", "accessibility", "usability_validation", "design_system_refs",
        },
        "ARCHITECTURE_DESIGN": {
            "architecture", "architecture_quality_attributes",
        },
        "ADR_REGISTER": {"adr_refs"},
    }
    if not isinstance(artifact_proposals, dict) or set(artifact_proposals) != set(expected_fields):
        raise SpecificationCoordinationError(
            "A7 requires exactly UX_UI_DESIGN, ARCHITECTURE_DESIGN and ADR_REGISTER proposals"
        )
    if (
        not isinstance(evidence_refs, list)
        or not evidence_refs
        or not all(isinstance(ref, str) and ref.strip() for ref in evidence_refs)
    ):
        raise SpecificationCoordinationError("A7 publication requires non-empty evidence references")
    normalized_refs = sorted(set(ref.strip() for ref in evidence_refs))
    normalized: dict[str, dict[str, Any]] = {}
    for artifact_type, required in expected_fields.items():
        content = artifact_proposals.get(artifact_type)
        if not isinstance(content, dict) or set(content) != required:
            missing = required - set(content) if isinstance(content, dict) else required
            unsupported = set(content) - required if isinstance(content, dict) else set()
            raise SpecificationCoordinationError(
                f"{artifact_type} proposal fields differ from its typed contract; "
                f"missing={sorted(missing)}, unsupported={sorted(unsupported)}"
            )
        if not all(content.get(field) not in (None, "", [], {}) for field in required):
            raise SpecificationCoordinationError(
                f"{artifact_type} proposal contains empty required fields"
            )
        normalized[artifact_type] = dict(content)

    client = (
        scc_design_client
        if scc_design_client is not None
        else SCCDispatchClient.from_environment()
    )
    context_reader = getattr(client, "get_specification_context", None)
    submit = getattr(client, "record_design_artifact", None)
    readback = getattr(client, "get_design_artifact", None)
    if not all(callable(method) for method in (context_reader, submit, readback)):
        raise SpecificationCoordinationError(
            "SCC client must support context read, typed artifact submission and readback"
        )
    try:
        envelope = await context_reader(
            project_id=project_id,
            request_id=request_id,
            objective_id=objective_id,
            plan_id=plan_id,
            task_id=task_id,
            target_phase_id="A7",
            copilot_session_id=copilot_session_id,
            memory_query="A7 UX UI architecture accessibility ADR design system quality attributes",
            memory_limit=memory_limit,
        )
    except Exception as exc:
        raise SpecificationCoordinationError(
            f"SCC A7 context resolution failed: {type(exc).__name__}"
        ) from exc
    context = _project_context_from_scc_envelope(
        envelope,
        project_id=project_id,
        request_id=request_id,
        objective_id=objective_id,
        plan_id=plan_id,
        task_id=task_id,
        target_phase_id="A7",
    )
    bundle_body = {
        "contract": "cayu.specification.a7-bundle.v1",
        "project_id": project_id,
        "request_id": request_id,
        "context_digest_sha256": context.lifecycle_context_digest,
        "artifact_proposals": normalized,
        "evidence_refs": normalized_refs,
    }
    bundle_digest = _canonical_digest(bundle_body)
    published: list[dict[str, Any]] = []
    for artifact_type in ("UX_UI_DESIGN", "ARCHITECTURE_DESIGN", "ADR_REGISTER"):
        content = {
            **normalized[artifact_type],
            "source_bundle_digest_sha256": bundle_digest,
            "scc_context_digest_sha256": context.lifecycle_context_digest,
            "request_id": request_id,
            "route_id": "A",
            "route_phase_id": "A7",
        }
        try:
            response = await submit({
                "project_id": project_id,
                "artifact_type": artifact_type,
                "content": content,
                "evidence_refs": normalized_refs,
            })
            artifact_id = response.get("artifact_id") if isinstance(response, dict) else None
            if not isinstance(artifact_id, str) or not artifact_id.strip():
                raise SpecificationCoordinationError(
                    f"SCC omitted artifact_id for {artifact_type}"
                )
            persisted = await readback(artifact_id)
        except SpecificationCoordinationError:
            raise
        except Exception as exc:
            raise SpecificationCoordinationError(
                f"SCC A7 {artifact_type} publication/readback failed: {type(exc).__name__}"
            ) from exc
        if (
            not isinstance(persisted, dict)
            or persisted.get("artifact_id") != artifact_id
            or persisted.get("project_id") != project_id
            or persisted.get("artifact_type") != artifact_type
            or persisted.get("content") != content
            or persisted.get("evidence_refs") != normalized_refs
            or persisted.get("review_status") != "DRAFT"
        ):
            raise SpecificationCoordinationError(
                f"SCC A7 {artifact_type} readback differs from the submitted DRAFT"
            )
        persisted_digest = persisted.get("content_digest_sha256")
        expected_digest = _canonical_digest(content)
        if persisted_digest != expected_digest:
            raise SpecificationCoordinationError(
                f"SCC A7 {artifact_type} content digest verification failed"
            )
        published.append({
            "artifact_id": artifact_id,
            "artifact_type": artifact_type,
            "content_digest_sha256": persisted_digest,
            "review_status": "DRAFT",
        })
    return {
        "contract": "scc.specification.a7-publication-receipt.v1",
        "project_id": project_id,
        "request_id": request_id,
        "route_id": "A",
        "route_phase_id": "A7",
        "scc_context_digest_sha256": context.lifecycle_context_digest,
        "source_bundle_digest_sha256": bundle_digest,
        "artifacts": published,
        "publication_status": "DRAFT_PARTIAL",
        "design_package_complete": False,
        "a7_accepted": False,
        "approval_granted": False,
        "snapshot_created": False,
        "execution_authorized": False,
    }



A7_SPECIALIST_ARTIFACT_TYPES: tuple[str, ...] = (
    "PRODUCT_BRIEF", "UX_UI_DESIGN", "ARCHITECTURE_DESIGN", "ADR_REGISTER",
    "THREAT_MODEL", "INTEGRATION_CONTRACTS", "TEST_STRATEGY",
    "OPERATIONAL_DESIGN", "IMPLEMENTATION_BASELINE",
)


def assemble_a7_design_package_proposals(
    *,
    project_id: str,
    request_id: str,
    requirements_artifact: Mapping[str, Any],
    specialist_artifacts: Mapping[str, Mapping[str, Any]],
    review_context: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    """Assemble eleven A7 proposal types from verified upstream records.

    REQUIREMENTS_SPECIFICATION is derived from the canonical coordinator
    artifact. Nine specialist-owned types must be supplied by their producers.
    DESIGN_REVIEW_RECORD is generated only as a pending independent review.
    """
    if not isinstance(project_id, str) or not project_id.strip():
        raise SpecificationCoordinationError("A7 project_id is required")
    if not isinstance(request_id, str) or not request_id.strip():
        raise SpecificationCoordinationError("A7 request_id is required")
    if not isinstance(requirements_artifact, Mapping):
        raise SpecificationCoordinationError("A7 canonical requirements artifact is required")
    if requirements_artifact.get("artifact_type") != "REQUIREMENTS_SPECIFICATION":
        raise SpecificationCoordinationError("A7 source must be REQUIREMENTS_SPECIFICATION")
    if requirements_artifact.get("project_id") != project_id:
        raise SpecificationCoordinationError("A7 requirements project identity differs")
    content = requirements_artifact.get("content")
    digest = requirements_artifact.get("content_digest_sha256")
    if (
        not isinstance(content, Mapping)
        or content.get("contract") != "scc.design-package.requirements-from-opc.v1"
        or (content.get("project_id"), content.get("request_id"), content.get("route")) != (project_id, request_id, "A")
        or not isinstance(digest, str)
        or not re.fullmatch(r"[0-9a-f]{64}", digest)
        or _canonical_digest(dict(content)) != digest
    ):
        raise SpecificationCoordinationError("A7 source requirements identity, scope or content digest is invalid")
    if content.get("verification_status") != "PLANNED_NOT_EXECUTED":
        raise SpecificationCoordinationError("A7 requirements must preserve PLANNED_NOT_EXECUTED")

    expected = set(DESIGN_PACKAGE_ARTIFACT_FIELDS) - {"REQUIREMENTS_SPECIFICATION", "DESIGN_REVIEW_RECORD"}
    if not isinstance(specialist_artifacts, Mapping):
        raise SpecificationCoordinationError("A7 specialist artifact map is required")
    missing, unsupported = expected - set(specialist_artifacts), set(specialist_artifacts) - expected
    if missing or unsupported:
        raise SpecificationCoordinationError(
            f"A7 specialist outputs incomplete; missing={sorted(missing)}, unsupported={sorted(unsupported)}"
        )

    proposals: dict[str, dict[str, Any]] = {
        "REQUIREMENTS_SPECIFICATION": {
            "contract": content["contract"], "project_id": project_id,
            "request_id": request_id, "route": "A",
            "analysis": content.get("analysis"),
            "contributions": content.get("contributions"),
            "planned_verification_cases": content.get("planned_verification_cases"),
            "verification_status": "PLANNED_NOT_EXECUTED",
            "source_requirements_artifact_id": requirements_artifact.get("artifact_id"),
            "source_requirements_content_digest_sha256": digest,
            "source_bundle_digest_sha256": content.get("source_bundle_digest_sha256"),
            "specification_plan_digest_sha256": content.get("specification_plan_digest_sha256"),
        }
    }
    for artifact_type in expected:
        proposal = specialist_artifacts[artifact_type]
        if not isinstance(proposal, Mapping):
            raise SpecificationCoordinationError(f"{artifact_type} specialist output must be an object")
        required = DESIGN_PACKAGE_ARTIFACT_FIELDS[artifact_type]
        absent = required - set(proposal)
        if absent or any(proposal.get(field) in (None, "", [], {}) for field in required):
            raise SpecificationCoordinationError(
                f"{artifact_type} specialist output incomplete; missing={sorted(absent)}"
            )
        proposals[artifact_type] = dict(proposal)

    if not isinstance(review_context, Mapping):
        raise SpecificationCoordinationError("A7 review context is required")
    context_digest = review_context.get("context_digest_sha256")
    if not isinstance(context_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", context_digest):
        raise SpecificationCoordinationError("A7 review context must be bound to a verified SCC context digest")
    reviewer_id = review_context.get("independent_reviewer_id")
    if reviewer_id is not None and (not isinstance(reviewer_id, str) or not reviewer_id.strip()):
        raise SpecificationCoordinationError("independent reviewer identity is invalid")
    proposals["DESIGN_REVIEW_RECORD"] = {
        "review_id": "a7-review-" + hashlib.sha256(
            f"{project_id}:{request_id}:{digest}".encode("utf-8")
        ).hexdigest()[:24],
        "review_scope": "independent review of the exact eleven-type A7 package",
        "findings": [],
        "conditions": ["Independent reviewer must inspect the exact manifest and digest."],
        "review_status": "PENDING",
        "source_requirements_content_digest_sha256": digest,
        "scc_context_digest_sha256": context_digest,
        "independent_reviewer_assigned": bool(reviewer_id),
        "independent_reviewer_id": reviewer_id,
    }
    if set(proposals) != set(DESIGN_PACKAGE_ARTIFACT_FIELDS):
        raise SpecificationCoordinationError("A7 assembly did not produce exactly eleven artifact types")
    return proposals


def extract_a7_specialist_artifacts_from_requirements_artifact(
    requirements_artifact: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    """Extract only specialist-owned typed payloads carried by OPC contributions.

    This is a strict adapter: it never synthesizes design content from generic
    requirements. Each artifact must be explicitly returned by its assigned
    specialist in the contribution's artifact_type/artifact_payload fields.
    """
    if not isinstance(requirements_artifact, Mapping):
        raise SpecificationCoordinationError("A7 requirements artifact must be an object")
    content = requirements_artifact.get("content")
    contributions = content.get("contributions") if isinstance(content, Mapping) else None
    if not isinstance(contributions, list):
        raise SpecificationCoordinationError("A7 requirements artifact has no specialist contributions")
    expected = set(A7_SPECIALIST_ARTIFACT_TYPES)
    extracted: dict[str, dict[str, Any]] = {}
    for contribution in contributions:
        if not isinstance(contribution, Mapping):
            raise SpecificationCoordinationError("A7 specialist contribution must be an object")
        artifact_type = contribution.get("artifact_type")
        payload = contribution.get("artifact_payload")
        if not artifact_type and payload is None:
            continue
        if artifact_type not in expected:
            raise SpecificationCoordinationError("A7 contribution declares an unsupported specialist artifact type")
        if artifact_type in extracted:
            raise SpecificationCoordinationError(f"A7 specialist artifact type was produced more than once: {artifact_type}")
        if not isinstance(payload, Mapping):
            raise SpecificationCoordinationError(f"{artifact_type} specialist contribution has no typed artifact_payload")
        extracted[artifact_type] = dict(payload)
    missing = expected - set(extracted)
    if missing:
        raise SpecificationCoordinationError(
            f"A7 specialist outputs incomplete; missing={sorted(missing)}"
        )
    for artifact_type, payload in extracted.items():
        required = DESIGN_PACKAGE_ARTIFACT_FIELDS[artifact_type]
        missing_fields = required - set(payload)
        if missing_fields or any(payload.get(field) in (None, "", [], {}) for field in required):
            raise SpecificationCoordinationError(
                f"{artifact_type} specialist output incomplete; missing={sorted(missing_fields)}"
            )
    return extracted


def extract_a7_specialist_artifacts_from_requirements_artifact(requirements_artifact: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Extract only explicit typed specialist payloads persisted by OPC/CAYU."""
    if not isinstance(requirements_artifact, Mapping):
        raise SpecificationCoordinationError("A7 requirements artifact must be an object")
    content = requirements_artifact.get("content")
    contributions = content.get("contributions") if isinstance(content, Mapping) else None
    if not isinstance(contributions, list):
        raise SpecificationCoordinationError("A7 requirements artifact has no contribution list")
    expected = set(A7_SPECIALIST_ARTIFACT_TYPES)
    extracted: dict[str, dict[str, Any]] = {}
    for item in contributions:
        if not isinstance(item, Mapping):
            raise SpecificationCoordinationError("A7 specialist contribution must be an object")
        artifact_type, payload = item.get("artifact_type"), item.get("artifact_payload")
        if artifact_type is None and payload is None:
            continue
        if artifact_type not in expected:
            raise SpecificationCoordinationError("A7 contribution declares an unsupported artifact type")
        if artifact_type in extracted:
            raise SpecificationCoordinationError("duplicate A7 specialist artifact type: " + artifact_type)
        if not isinstance(payload, Mapping):
            raise SpecificationCoordinationError(artifact_type + " has no typed artifact_payload")
        extracted[artifact_type] = dict(payload)
    missing = expected - set(extracted)
    if missing:
        raise SpecificationCoordinationError("A7 specialist outputs incomplete; missing=" + str(sorted(missing)))
    for artifact_type, payload in extracted.items():
        required = DESIGN_PACKAGE_ARTIFACT_FIELDS[artifact_type]
        missing_fields = required - set(payload)
        if missing_fields or any(payload.get(key) in (None, "", [], {}) for key in required):
            raise SpecificationCoordinationError(artifact_type + " specialist payload incomplete: " + str(sorted(missing_fields)))
    return extracted


DESIGN_PACKAGE_ARTIFACT_FIELDS: dict[str, frozenset[str]] = {
    "PRODUCT_BRIEF": frozenset({"mandate", "sponsor", "problem_statement"}),
    "REQUIREMENTS_SPECIFICATION": frozenset({"contract", "project_id", "request_id", "route", "analysis", "contributions", "planned_verification_cases", "verification_status"}),
    "UX_UI_DESIGN": frozenset({"ux", "ui", "accessibility", "usability_validation", "design_system_refs"}),
    "ARCHITECTURE_DESIGN": frozenset({"architecture", "architecture_quality_attributes"}),
    "ADR_REGISTER": frozenset({"adr_refs"}),
    "THREAT_MODEL": frozenset({"threat_model", "data_classification", "security_controls", "privacy_assessment", "failure_modes", "observability"}),
    "INTEGRATION_CONTRACTS": frozenset({"integration_contracts"}),
    "TEST_STRATEGY": frozenset({"test_strategy"}),
    "OPERATIONAL_DESIGN": frozenset({"operational_model", "observability", "backup_restore", "continuity_recovery", "support_runbooks"}),
    "DESIGN_REVIEW_RECORD": frozenset({"review_id", "review_scope", "findings", "conditions", "review_status"}),
    "IMPLEMENTATION_BASELINE": frozenset({"technical_specification", "implementation_plan", "baseline_acceptance_criteria", "release_strategy", "rollback_strategy", "resource_baseline", "change_control"}),
}

async def publish_design_package_artifacts_from_scc(*, project_id: str, request_id: str, route: str, artifact_proposals: dict[str, dict[str, Any]], evidence_refs: list[str], scc_design_client: Any | None = None) -> dict[str, Any]:
    """Publish exactly eleven typed Design Package artifacts as DRAFT with SCC readback.
    Caller supplies actual specialist/phase outputs and evidence. This function
    does not invent missing facts or perform review, approval, Snapshot or authorization.
    """
    if route not in {"A", "B", "C"}:
        raise SpecificationCoordinationError("design package route must be A, B or C")
    expected_types = set(DESIGN_PACKAGE_ARTIFACT_FIELDS)
    if not isinstance(artifact_proposals, dict) or set(artifact_proposals) != expected_types:
        missing = expected_types - set(artifact_proposals) if isinstance(artifact_proposals, dict) else expected_types
        unsupported = set(artifact_proposals) - expected_types if isinstance(artifact_proposals, dict) else set()
        raise SpecificationCoordinationError(f"design package must contain exactly eleven artifact types; missing={sorted(missing)}, unsupported={sorted(unsupported)}")
    if not isinstance(evidence_refs, list) or not evidence_refs or not all(isinstance(item, str) and item.strip() for item in evidence_refs):
        raise SpecificationCoordinationError("design package requires non-empty evidence references")
    normalized_refs = sorted(set(item.strip() for item in evidence_refs))
    normalized: dict[str, dict[str, Any]] = {}
    for artifact_type, required in DESIGN_PACKAGE_ARTIFACT_FIELDS.items():
        proposal = artifact_proposals[artifact_type]
        if not isinstance(proposal, dict): raise SpecificationCoordinationError(f"{artifact_type} proposal must be an object")
        missing = required - set(proposal)
        if missing: raise SpecificationCoordinationError(f"{artifact_type} proposal missing typed fields: {sorted(missing)}")
        if not all(proposal.get(field) not in (None, "", {}) for field in required): raise SpecificationCoordinationError(f"{artifact_type} proposal contains empty typed fields")
        normalized[artifact_type] = dict(proposal)
    bundle_body = {
        "contract": "cayu.specification.design-package.v1", "project_id": project_id,
        "request_id": request_id, "route": route, "artifact_proposals": normalized,
        "evidence_refs": normalized_refs,
    }
    bundle_digest = _canonical_digest(bundle_body)
    client = scc_design_client if scc_design_client is not None else SCCDispatchClient.from_environment()
    submit, readback = getattr(client, "record_design_artifact", None), getattr(client, "get_design_artifact", None)
    if not callable(submit) or not callable(readback): raise SpecificationCoordinationError("SCC client must support typed design artifact submission and readback")
    published: list[dict[str, Any]] = []
    publication_order = [
        artifact_type for artifact_type in DESIGN_PACKAGE_ARTIFACT_FIELDS
        if artifact_type != "DESIGN_REVIEW_RECORD"
    ] + ["DESIGN_REVIEW_RECORD"]
    for artifact_type in publication_order:
        content = {**normalized[artifact_type],
            "project_id": project_id, "request_id": request_id, "route": route,
            "source_bundle_digest_sha256": bundle_digest,
            "design_package_contract": "cayu.specification.design-package.v1"}
        if artifact_type == "DESIGN_REVIEW_RECORD":
            content["package_manifest"] = {
                "contract": "cayu.specification.design-package-manifest.v1",
                "project_id": project_id,
                "request_id": request_id,
                "route": route,
                "source_bundle_digest_sha256": bundle_digest,
                "artifacts": list(published),
            }
            content["package_manifest_digest_sha256"] = _canonical_digest(content["package_manifest"])
        try:
            response = await submit({"project_id": project_id, "artifact_type": artifact_type, "content": content, "evidence_refs": normalized_refs})
            artifact_id = response.get("artifact_id") if isinstance(response, dict) else None
            if not isinstance(artifact_id, str) or not artifact_id.strip(): raise SpecificationCoordinationError(f"SCC omitted artifact_id for {artifact_type}")
            persisted = await readback(artifact_id)
        except SpecificationCoordinationError: raise
        except Exception as exc: raise SpecificationCoordinationError(f"SCC {artifact_type} publication/readback failed: {type(exc).__name__}") from exc
        if (not isinstance(persisted, dict) or persisted.get('artifact_id') != artifact_id
            or persisted.get('project_id') != project_id or persisted.get('artifact_type') != artifact_type
            or persisted.get('content') != content or persisted.get('evidence_refs') != normalized_refs
            or persisted.get('review_status') != 'DRAFT' or persisted.get('content_digest_sha256') != _canonical_digest(content)):
            raise SpecificationCoordinationError(f"SCC {artifact_type} persisted readback/digest does not match submitted content")
        published.append({"artifact_id": artifact_id, "artifact_type": artifact_type, "content_digest_sha256": persisted["content_digest_sha256"], "review_status": "DRAFT"})
    manifest_body = {
        "contract": "cayu.specification.design-package-manifest.v1", "project_id": project_id,
        "request_id": request_id, "route": route, "source_bundle_digest_sha256": bundle_digest,
        "artifacts": published,
    }
    return {**manifest_body, "manifest_digest_sha256": _canonical_digest(manifest_body),
        "artifact_count": len(published), "publication_status": "DRAFT_COMPLETE_PENDING_INDEPENDENT_REVIEW",
        "independent_review_completed": False, "approval_granted": False,
        "snapshot_created": False, "execution_authorized": False}

__all__ = [
    "compile_and_execute_specification_engineering",
    "compile_and_execute_specification_engineering_from_scc",
    "execute_specification_engineering",
    "execute_and_reconcile_specification_verifications",
    "execute_and_reconcile_specification_verifications_from_scc",
    "load_specification_publication_receipt_from_scc",
    "SpecificationVerificationConfigurationError",
    "publish_a7_specification_artifacts_from_scc",
    "assemble_a7_design_package_proposals",
    "extract_a7_specialist_artifacts_from_requirements_artifact",
    "A7_SPECIALIST_ARTIFACT_TYPES",
    "build_a7_specialist_section_requests",
    "publish_design_package_artifacts_from_scc",
    "DESIGN_PACKAGE_ARTIFACT_FIELDS",
]
