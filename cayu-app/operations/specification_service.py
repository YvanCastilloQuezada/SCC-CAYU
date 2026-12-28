"""Application-level handoff from the OPC Project Director to CAYU/SCC.

The Director compiles the immutable specialist plan. This service executes that
plan through the existing CAYU coordinator and SCC workload-authenticated client.
It does not create a second worker, queue, store, approval, Snapshot or dispatch.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from opc_agents.agent_director import AgentDirector, ProjectContext
from opc_agents.scc_dispatch import SCCDispatchClient
from opc_agents.specification_prompt_plan import (
    SpecificationPromptPlan,
    SpecificationSectionRequest,
    compile_specification_prompt_plan,
)

from operations.specification_coordinator import (
    SpecificationCoordinationError,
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
    read_artifact = getattr(client, "get_design_artifact", None)
    if not callable(read_artifact):
        raise SpecificationCoordinationError(
            "SCC design client does not implement authenticated artifact readback"
        )
    try:
        persisted = await read_artifact(receipt["scc_design_artifact_id"])
    except Exception as exc:
        raise SpecificationCoordinationError(
            f"SCC design artifact readback failed: {type(exc).__name__}"
        ) from exc
    if not isinstance(persisted, dict):
        raise SpecificationCoordinationError("SCC design artifact readback must be an object")
    expected_request = receipt.get("scc_design_artifact_request")
    if not isinstance(expected_request, dict):
        # The coordinator's durable receipt intentionally carries only IDs/digests;
        # the caller must supply the exact source content for independent comparison.
        expected_content = receipt.get("scc_design_artifact_content")
        expected_refs = receipt.get("scc_design_artifact_evidence_refs")
        expected_project = receipt.get("project_id")
    else:
        expected_content = expected_request.get("content")
        expected_refs = expected_request.get("evidence_refs")
        expected_project = expected_request.get("project_id")
    if not isinstance(expected_content, dict) or not isinstance(expected_refs, list):
        raise SpecificationCoordinationError(
            "coordinator receipt omitted exact SCC artifact content/evidence for readback comparison"
        )
    import hashlib
    import json
    expected_digest = hashlib.sha256(json.dumps(
        expected_content, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()
    if (
        persisted.get("artifact_id") != receipt["scc_design_artifact_id"]
        or persisted.get("project_id") != expected_project
        or persisted.get("artifact_type") != "REQUIREMENTS_SPECIFICATION"
        or persisted.get("content") != expected_content
        or persisted.get("evidence_refs") != sorted(set(expected_refs))
        or persisted.get("content_digest_sha256") != expected_digest
        or persisted.get("review_status") != "DRAFT"
    ):
        raise SpecificationCoordinationError(
            "SCC persisted artifact identity, content, evidence references or digest differs"
        )
    receipt = dict(receipt)
    receipt["scc_design_artifact_readback_verified"] = True
    receipt["scc_design_artifact_content_digest_sha256"] = expected_digest
    return receipt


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
    )


__all__ = [
    "compile_and_execute_specification_engineering",
    "execute_specification_engineering",
]
