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
