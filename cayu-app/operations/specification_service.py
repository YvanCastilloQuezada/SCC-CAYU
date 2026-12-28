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
