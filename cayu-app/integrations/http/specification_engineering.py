"""HTTP boundary for the SCC-dispatched A6/A7 specification producer.

Reuses the existing CAYU/Agent Director path. Publication stays DRAFT;
this handler never approves, snapshots or authorizes execution.
"""
from __future__ import annotations

import hmac
import os
from typing import Any

from fastapi import HTTPException


async def handle_scc_specification_engineering(
    app: Any,
    payload: dict[str, Any],
    request: Any,
) -> dict[str, Any]:
    """Validate one SCC dispatch and execute the A6 specification producer."""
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
        "target_phase_id", "sections", "model_profile_ref", "policy_ref",
        "tools_ref",
    }
    optional = {
        "copilot_session_id", "memory_query", "memory_limit",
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
    sections_raw = payload["sections"]
    if not isinstance(sections_raw, list) or not sections_raw:
        raise HTTPException(
            status_code=422, detail="sections must be a non-empty list"
        )
    try:
        sections = [SpecificationSectionRequest(**item) for item in sections_raw]
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=f"invalid specification section: {type(exc).__name__}",
        ) from exc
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
