"""HTTP boundary for the SCC-dispatched A6/A7 specification producer.

Reuses the existing CAYU/Agent Director path. Publication stays DRAFT;
this handler never approves, snapshots or authorizes execution.
"""
from __future__ import annotations

import hmac
import os
from typing import Any

from fastapi import HTTPException
from opentelemetry import context as otel_context, propagate


async def handle_scc_specification_engineering(
    app: Any,
    payload: dict[str, Any],
    request: Any,
) -> dict[str, Any]:
    """Validate one SCC dispatch and execute the canonical A7 specification producer."""
    from operations.specification_coordinator import SpecificationCoordinationError
    from operations.specification_service import (
        compile_and_execute_specification_engineering_from_scc,
    )
    from opc_agents.specification_prompt_plan import SpecificationSectionRequest

    expected_token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
    supplied = request.headers.get("authorization", "")
    if not expected_token:
        raise HTTPException(
            status_code=503, detail="SCC dispatch endpoint is not configured"
        )
    if not hmac.compare_digest(supplied, f"Bearer {expected_token}"):
        raise HTTPException(status_code=401, detail="unauthorized")

    required = {
        "project_id", "request_id", "objective_id", "plan_id", "task_id",
        "target_phase_id", "model_profile_ref", "policy_ref", "tools_ref",
    }
    optional = {
        "sections", "copilot_session_id", "memory_query", "memory_limit",
        "environment_name", "timeout_seconds", "poll_interval_seconds",
    }
    fields = set(payload)
    missing = required - fields
    if missing:
        raise HTTPException(
            status_code=422, detail=f"missing required fields: {sorted(missing)}"
        )
    extra = fields - required - optional
    if extra:
        raise HTTPException(
            status_code=422, detail=f"unsupported fields: {sorted(extra)}"
        )
    sections_raw = payload.get("sections")
    if sections_raw is None:
        sections = None
    else:
        if not isinstance(sections_raw, list) or not sections_raw:
            raise HTTPException(
                status_code=422, detail="sections must be a non-empty list when supplied"
            )
        try:
            sections = [SpecificationSectionRequest(**item) for item in sections_raw]
        except (TypeError, ValueError) as exc:
            raise HTTPException(
                status_code=422,
                detail=f"invalid specification section: {type(exc).__name__}",
            ) from exc
    # W3C context is correlation metadata only. The machine bearer check above
    # remains the authorization boundary; never trust trace headers for identity.
    parent_context = propagate.extract(dict(request.headers))
    context_token = otel_context.attach(parent_context)
    try:
        return await compile_and_execute_specification_engineering_from_scc(
            app,
            project_id=payload["project_id"],
            request_id=payload["request_id"],
            objective_id=payload["objective_id"],
            plan_id=payload["plan_id"],
            task_id=payload["task_id"],
            target_phase_id=payload["target_phase_id"],
            sections=sections,
            model_profile_ref=payload["model_profile_ref"],
            policy_ref=payload["policy_ref"],
            tools_ref=payload["tools_ref"],
            copilot_session_id=payload.get("copilot_session_id"),
            memory_query=payload.get("memory_query"),
            memory_limit=payload.get("memory_limit", 20),
            environment_name=payload.get("environment_name", "local"),
            timeout_seconds=payload.get("timeout_seconds", 3600.0),
            poll_interval_seconds=payload.get("poll_interval_seconds", 0.25),
        )
    except SpecificationCoordinationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        otel_context.detach(context_token)


async def handle_scc_specification_verification_execution(
    app: Any,
    payload: dict[str, Any],
    request: Any,
) -> dict[str, Any]:
    """Execute only the verification plan recovered from an authenticated SCC artifact."""
    from opc_agents.scc_dispatch import SCCDispatchAPIError, SCCDispatchClient
    from operations.specification_coordinator import SpecificationCoordinationError
    from operations.specification_service import (
        SpecificationVerificationConfigurationError,
        execute_and_reconcile_specification_verifications_from_scc,
    )

    expected_token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
    supplied = request.headers.get("authorization", "")
    if not expected_token:
        raise HTTPException(
            status_code=503, detail="SCC specification verification endpoint is not configured"
        )
    if not hmac.compare_digest(supplied, f"Bearer {expected_token}"):
        raise HTTPException(status_code=401, detail="unauthorized")

    required = {"project_id", "request_id", "route", "specification_artifact_id"}
    optional = {"timeout_seconds", "poll_interval_seconds"}
    fields = set(payload)
    missing = required - fields
    extra = fields - required - optional
    if missing:
        raise HTTPException(
            status_code=422, detail=f"missing required fields: {sorted(missing)}"
        )
    if extra:
        raise HTTPException(
            status_code=422, detail=f"unsupported fields: {sorted(extra)}"
        )
    for field in ("project_id", "request_id", "specification_artifact_id"):
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise HTTPException(status_code=422, detail=f"{field} must be non-empty")
    if payload.get("route") not in {"A", "B", "C"}:
        raise HTTPException(status_code=422, detail="route must be A, B or C")

    timeout_seconds = payload.get("timeout_seconds", 3600.0)
    poll_interval_seconds = payload.get("poll_interval_seconds", 0.25)
    if (
        type(timeout_seconds) not in {int, float}
        or timeout_seconds <= 0
        or type(poll_interval_seconds) not in {int, float}
        or poll_interval_seconds <= 0
    ):
        raise HTTPException(status_code=422, detail="verification timeout and poll interval must be positive numbers")

    try:
        client = SCCDispatchClient.from_environment()
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=503, detail="SCC workload client is not configured correctly"
        ) from None
    parent_context = propagate.extract(dict(request.headers))
    context_token = otel_context.attach(parent_context)
    try:
        return await execute_and_reconcile_specification_verifications_from_scc(
            app,
            project_id=payload["project_id"],
            request_id=payload["request_id"],
            route=payload["route"],
            specification_artifact_id=payload["specification_artifact_id"],
            scc_client=client,
            timeout_seconds=float(timeout_seconds),
            poll_interval_seconds=float(poll_interval_seconds),
        )
    except SCCDispatchAPIError:
        raise HTTPException(
            status_code=503, detail="SCC artifact or verification receipt service is unavailable"
        ) from None
    except SpecificationVerificationConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    except SpecificationCoordinationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"invalid verification request: {type(exc).__name__}") from None
    finally:
        otel_context.detach(context_token)



async def handle_scc_design_package_publication(
    app: Any,
    payload: dict[str, Any],
    request: Any,
) -> dict[str, Any]:
    """Publish an already specialist-produced eleven-type Design Package to SCC.

    This boundary validates dispatch identity and delegates typed validation,
    digesting, persistence and readback to the canonical service. It does not
    generate specialist content or grant review/approval/Snapshot/authorization.
    """
    from opc_agents.scc_dispatch import SCCDispatchAPIError, SCCDispatchClient
    from operations.specification_coordinator import SpecificationCoordinationError
    from operations.specification_service import publish_design_package_artifacts_from_scc

    expected_token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
    supplied = request.headers.get("authorization", "")
    if not expected_token:
        raise HTTPException(status_code=503, detail="SCC design package endpoint is not configured")
    if not hmac.compare_digest(supplied, f"Bearer {expected_token}"):
        raise HTTPException(status_code=401, detail="unauthorized")

    required = {"project_id", "request_id", "route", "artifact_proposals", "evidence_refs"}
    fields = set(payload)
    missing, extra = required - fields, fields - required
    if missing or extra:
        raise HTTPException(
            status_code=422,
            detail=f"invalid design package fields; missing={sorted(missing)}, unsupported={sorted(extra)}",
        )
    for field in ("project_id", "request_id"):
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise HTTPException(status_code=422, detail=f"{field} must be non-empty")
    if payload.get("route") not in {"A", "B", "C"}:
        raise HTTPException(status_code=422, detail="route must be A, B or C")
    if not isinstance(payload.get("artifact_proposals"), dict):
        raise HTTPException(status_code=422, detail="artifact_proposals must be an object")
    if not isinstance(payload.get("evidence_refs"), list):
        raise HTTPException(status_code=422, detail="evidence_refs must be a list")

    try:
        client = SCCDispatchClient.from_environment()
    except (TypeError, ValueError):
        raise HTTPException(status_code=503, detail="SCC workload client is not configured correctly") from None
    try:
        return await publish_design_package_artifacts_from_scc(
            project_id=payload["project_id"],
            request_id=payload["request_id"],
            route=payload["route"],
            artifact_proposals=payload["artifact_proposals"],
            evidence_refs=payload["evidence_refs"],
            scc_design_client=client,
        )
    except SCCDispatchAPIError:
        raise HTTPException(status_code=503, detail="SCC Design Package service is unavailable") from None
    except SpecificationCoordinationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
