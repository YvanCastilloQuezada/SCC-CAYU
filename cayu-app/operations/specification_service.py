"""Application-level entry point for governed specification publication.

The Project Director supplies the immutable SpecificationPromptPlan. This seam
uses the existing CAYU coordinator and SCC workload-authenticated client; it
does not create a second worker, queue, store, approval, Snapshot or dispatch.
"""
from __future__ import annotations

from typing import Any

from opc_agents.scc_dispatch import SCCDispatchClient
from opc_agents.specification_prompt_plan import SpecificationPromptPlan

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
    """Run the existing specialist plan and submit its verified bundle to SCC.

    The client is constructed lazily so importing/building a hermetic CAYU app
    does not require deployment credentials. Production callers use the
    configured workload identity from the environment; tests may inject a
    client implementing the same record_design_artifact contract.
    """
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


__all__ = ["execute_specification_engineering"]
