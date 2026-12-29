from __future__ import annotations

import inspect

from operations.specification_coordinator import (
    SpecificationCoordinationError,
    SpecificationCoordinatorError,
    execute_specification_plan,
)


def test_coordinator_exposes_the_native_async_cayu_contract():
    """The coordinator must consume the immutable Director plan through CAYU.

    The previous synchronous ContributionExecutor/ArtifactStore test double
    described a retired parallel execution path. Keep a focused contract test
    here; native worker, durable ArtifactStore and real SCC process behavior are
    exercised by test_specification_contribution_worker.py.
    """
    assert inspect.iscoroutinefunction(execute_specification_plan)
    parameters = inspect.signature(execute_specification_plan).parameters
    assert tuple(parameters) == (
        "app",
        "plan",
        "environment_name",
        "timeout_seconds",
        "poll_interval_seconds",
        "scc_design_client",
        "baseline",
        "change_intent",
    )
    assert SpecificationCoordinatorError is SpecificationCoordinationError


def test_coordinator_does_not_own_a_second_worker_or_authorization_boundary():
    source = inspect.getsource(execute_specification_plan)
    assert "run_task_worker" not in source
    assert "approval_granted" in source
    assert "snapshot_created" in source
    assert "execution_authorized" in source


def test_specification_bundle_persists_task_requirement_and_planned_case_traceability():
    from operations import specification_coordinator

    source = inspect.getsource(specification_coordinator._bundle_payload)
    coordinator_source = inspect.getsource(execute_specification_plan)

    for field in (
        '"task_traceability_contract"',
        '"task_traceability"',
        '"task_traceability_count"',
        '"planned_verification_case_ids"',
        '"verification_execution_status": "NOT_EXECUTED"',
        '"scc_review_status": "PENDING_SCC_REVIEW"',
    ):
        assert field in source
    assert '"task_id": task_id' in coordinator_source
    assert '"contribution_digest_sha256": contribution.digest_sha256' in coordinator_source
    assert 'task_traceability=task_traceability' in coordinator_source
