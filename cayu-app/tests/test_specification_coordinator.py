from __future__ import annotations

import inspect
from types import SimpleNamespace

from operations.specification_coordinator import (
    SpecificationCoordinationError,
    SpecificationCoordinatorError,
    execute_specification_plan,
    execute_planned_specification_verifications,
    build_service_contract_runner_assignments,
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
        "required_artifact_types",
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



def test_verification_coordinator_requires_exact_runner_assignment_before_enqueue():
    import asyncio
    import pytest
    from opc_agents.specification_test_cases import SpecificationTestCase

    case = SpecificationTestCase(
        test_case_id="SPEC-FR-001-001-0123456789abcdef",
        project_id="PROJECT-1", request_id="REQUEST-1", route="A",
        requirement_id="FR-001", contribution_digest_sha256="a" * 64,
        acceptance_criterion="A declared service contract is met.",
        verification_method="Run the trusted service contract check.",
    )

    class Store:
        async def load_task(self, task_id):
            raise AssertionError("must validate runner assignment before TaskStore access")

    class App:
        task_store = Store()

    with pytest.raises(
        SpecificationCoordinationError,
        match="runner assignments must cover every planned case exactly once",
    ):
        asyncio.run(execute_planned_specification_verifications(
            App(),
            [case],
            runner_ids_by_case={},
            publication_receipt={
                "contract": "scc.specification.publication-receipt.v1",
                "project_id": "PROJECT-1",
                "request_id": "REQUEST-1",
                "route": "A",
                "plan_digest_sha256": "b" * 64,
                "bundle_digest_sha256": "c" * 64,
                "scc_design_artifact_id": "artifact-01",
                "scc_design_artifact_content_digest_sha256": "d" * 64,
                "scc_design_artifact_persisted": True,
                "scc_design_artifact_readback_verified": True,
            },
            scc_client=SimpleNamespace(
                record_specification_verification_receipt=lambda receipt: None,
                get_specification_verification_receipt=lambda receipt_id: None,
            ),
        ))


def test_verification_coordinator_is_separate_from_specification_contribution_and_dispatch():
    import inspect

    source = inspect.getsource(execute_planned_specification_verifications)
    assert "create_specification_verification_task" in source
    assert "validate_verification_case_links" in source
    assert "complete_managed_task" not in source
    assert "execution_authorized" in source
    assert '"execution_authorized": False' in source


def test_verification_coordinator_has_explicit_runner_and_timeout_contract():
    import inspect

    assert inspect.iscoroutinefunction(execute_planned_specification_verifications)
    parameters = inspect.signature(execute_planned_specification_verifications).parameters
    assert tuple(parameters) == (
        "app", "planned_cases", "runner_ids_by_case", "publication_receipt", "scc_client",
        "timeout_seconds", "poll_interval_seconds",
    )


def test_service_contract_runner_assignments_are_deterministic_and_exact():
    from opc_agents.specification_test_cases import SpecificationTestCase, service_contract_runner_id
    case_a = SpecificationTestCase(
        test_case_id="SPEC-FR-001-001-abcdef0123456789", project_id="P1",
        request_id="R1", route="A", requirement_id="FR-001",
        contribution_digest_sha256="a" * 64, acceptance_criterion="returns ready",
        verification_method="trusted HTTPS service contract",
    )
    case_b = SpecificationTestCase(
        test_case_id="SPEC-FR-002-001-abcdef0123456789", project_id="P1",
        request_id="R1", route="A", requirement_id="FR-002",
        contribution_digest_sha256="b" * 64, acceptance_criterion="returns healthy",
        verification_method="trusted HTTPS service contract",
    )
    assignments = build_service_contract_runner_assignments((case_a, case_b))
    assert assignments == {
        case_a.test_case_id: service_contract_runner_id(case_a.test_case_id),
        case_b.test_case_id: service_contract_runner_id(case_b.test_case_id),
    }
    assert build_service_contract_runner_assignments((case_a,)) == {
        case_a.test_case_id: service_contract_runner_id(case_a.test_case_id),
    }


def test_service_contract_runner_assignments_reject_empty_invalid_and_duplicate_cases():
    import pytest
    from operations.specification_coordinator import SpecificationCoordinationError
    from opc_agents.specification_test_cases import SpecificationTestCase
    case = SpecificationTestCase(
        test_case_id="SPEC-FR-001-001-abcdef0123456789", project_id="P1",
        request_id="R1", route="A", requirement_id="FR-001",
        contribution_digest_sha256="a" * 64, acceptance_criterion="returns ready",
        verification_method="trusted HTTPS service contract",
    )
    with pytest.raises(SpecificationCoordinationError, match="non-empty"):
        build_service_contract_runner_assignments(())
    with pytest.raises(SpecificationCoordinationError, match="unique"):
        build_service_contract_runner_assignments((case, case))
    with pytest.raises(SpecificationCoordinationError, match="SpecificationTestCase"):
        build_service_contract_runner_assignments((object(),))

def test_route_adapter_rejection_blocks_incomplete_specification_bundle(monkeypatch):
    import pytest
    from types import SimpleNamespace
    from operations import specification_coordinator as coordinator

    class RejectingAdapter:
        def validate(self, bundle):
            return SimpleNamespace(
                is_valid=False,
                validation_errors=["Secciones faltantes: {'security'}"],
            )

    monkeypatch.setattr(coordinator, "RouteAAdapter", RejectingAdapter)
    with pytest.raises(
        coordinator.SpecificationCoordinationError,
        match="Route A validation failed",
    ):
        coordinator._validate_bundle_for_route(
            SimpleNamespace(route="A"),
            "A",
        )

