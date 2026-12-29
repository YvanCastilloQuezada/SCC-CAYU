from __future__ import annotations

import inspect
from types import SimpleNamespace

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



def _traceability_fixture():
    from operations.specification_coordinator import _normalize_task_traceability

    requirement = SimpleNamespace(requirement_id="FR-001")
    contribution = SimpleNamespace(
        digest_sha256="a" * 64,
        contribution_id="contribution-001",
        requirements=(requirement,),
    )
    bundle = SimpleNamespace(contributions=(contribution,))
    case = SimpleNamespace(
        contribution_digest_sha256="a" * 64,
        requirement_id="FR-001",
        test_case_id="SPEC-FR-001-001-abcdef0123456789",
    )
    link = {
        "task_id": "task-001",
        "executor_id": "scc-specification-1234",
        "claim_generation": 2,
        "section_id": "section-001",
        "agent_id": "agent-001",
        "manifest_id": "manifest-001",
        "manifest_digest_sha256": "b" * 64,
        "contribution_id": "contribution-001",
        "contribution_digest_sha256": "a" * 64,
        "requirement_ids": ["FR-001"],
    }
    return _normalize_task_traceability, bundle, [case], link


def test_task_traceability_normalization_requires_exact_contribution_requirement_coverage():
    normalize, bundle, cases, link = _traceability_fixture()

    result = normalize(bundle, cases, [link])

    assert result == [{
        "task_id": "task-001",
        "executor_id": "scc-specification-1234",
        "claim_generation": 2,
        "section_id": "section-001",
        "agent_id": "agent-001",
        "manifest_id": "manifest-001",
        "manifest_digest_sha256": "b" * 64,
        "contribution_id": "contribution-001",
        "contribution_digest_sha256": "a" * 64,
        "requirement_ids": ["FR-001"],
        "planned_verification_case_ids": ["SPEC-FR-001-001-abcdef0123456789"],
        "verification_execution_status": "NOT_EXECUTED",
        "scc_review_status": "PENDING_SCC_REVIEW",
    }]


def test_task_traceability_rejects_partial_requirement_coverage():
    import pytest
    from operations.specification_coordinator import (
        SpecificationCoordinationError,
    )

    normalize, bundle, cases, link = _traceability_fixture()
    link["requirement_ids"] = []

    with pytest.raises(
        SpecificationCoordinationError,
        match="does not exactly cover its contribution",
    ):
        normalize(bundle, cases, [link])


def test_task_traceability_rejects_contribution_identity_substitution():
    import pytest
    from operations.specification_coordinator import (
        SpecificationCoordinationError,
    )

    normalize, bundle, cases, link = _traceability_fixture()
    link["contribution_id"] = "different-contribution"

    with pytest.raises(
        SpecificationCoordinationError,
        match="detached from its contribution",
    ):
        normalize(bundle, cases, [link])


def test_task_traceability_rejects_missing_or_invalid_executor_claim_identity():
    import pytest
    from operations.specification_coordinator import SpecificationCoordinationError

    normalize, bundle, cases, link = _traceability_fixture()
    link["claim_generation"] = True

    with pytest.raises(
        SpecificationCoordinationError,
        match="executor identity or claim generation is invalid",
    ):
        normalize(bundle, cases, [link])
