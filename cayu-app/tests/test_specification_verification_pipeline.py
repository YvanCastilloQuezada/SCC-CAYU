"""Integration suite for the native CAYU specification-verification pipeline.

Run from cayu-app:
    uv run --no-sync python -m pytest -q tests/test_specification_verification_pipeline.py

The suite uses the real CAYU task store, worker loop, OPC contracts and
filesystem-backed ArtifactStore. Only the external service probe is a test
double; evidence is written to an isolated pytest temporary directory and
read back through CAYU's public ArtifactStore API.
"""
from __future__ import annotations

import asyncio
import hashlib
from types import SimpleNamespace

import pytest
from cayu.artifacts import LocalArtifactStore
from cayu.tasks import InMemoryTaskStore, TaskStatus

from app import build_app
from operations.specification_verification_tasks import (
    SPECIFICATION_VERIFICATION_TASK,
    create_specification_verification_task,
)
from operations.specification_verification_worker import (
    _run_specification_verification_worker,
    run_specification_verification_worker,
)
from opc_agents.specification_test_cases import (
    SpecificationTestCase,
    SpecificationTestCaseError,
    SpecificationVerificationOutcome,
    SpecificationVerificationRunnerRegistry,
    service_contract_runner_id,
)


def planned_case() -> SpecificationTestCase:
    return SpecificationTestCase(
        test_case_id="SPEC-FR-001-001-0123456789abcdef",
        project_id="PROJECT-VERIFY-E2E",
        request_id="REQUEST-VERIFY-E2E",
        route="A",
        requirement_id="FR-001",
        contribution_digest_sha256="a" * 64,
        acceptance_criterion="The service health endpoint returns the expected body.",
        verification_method="Trusted HTTPS service-contract probe",
    )


@pytest.mark.parametrize(
    ("result", "body"),
    [
        ("PASS", b'{"status":"ready","verified":true}'),
        ("FAIL", b'{"status":"degraded","verified":false}'),
    ],
)
def test_native_cayu_worker_executes_verification_and_persists_verified_evidence(
    result, body, tmp_path
):
    """Exercise enqueue -> claim -> trusted runner -> ArtifactStore -> durable result."""
    case = planned_case()
    runner_id = service_contract_runner_id(case.test_case_id)
    calls = []

    def trusted_runner(received_case):
        calls.append(received_case.test_case_id)
        return SpecificationVerificationOutcome(
            contract=SpecificationVerificationOutcome.CONTRACT,
            test_case_id=received_case.test_case_id,
            terminal_status="SUCCEEDED",
            result=result,
            evidence_content=body,
            evidence_content_type="application/json",
        )

    registry = SpecificationVerificationRunnerRegistry({runner_id: trusted_runner})
    artifacts = LocalArtifactStore(
        root=tmp_path / "artifact-store",
        store_id="artifact-store-specification-pipeline-test",
    )

    async def exercise():
        app = build_app(
            task_store=InMemoryTaskStore(),
            artifact_store=artifacts,
        )
        try:
            task = await create_specification_verification_task(
                app, case=case, runner_id=runner_id,
            )
            replay = await create_specification_verification_task(
                app, case=case, runner_id=runner_id,
            )
            assert replay.id == task.id
            assert task.type == SPECIFICATION_VERIFICATION_TASK

            completed = await _run_specification_verification_worker(
                app,
                stop=asyncio.Event(),
                registry=registry,
                max_tasks=1,
            )
            stored = await app.task_store.load_task(task.id)

            assert completed == 1
            assert stored.status is TaskStatus.COMPLETED, (
                "CAYU worker task failed before durable completion; "
                f"task={stored!r}; task_fields={vars(stored)!r}"
            )
            assert calls == [case.test_case_id]

            durable = stored.result
            assert durable["contract"] == "scc.specification.verification-task-result.v1"
            assert durable["task_id"] == task.id
            assert durable["runtime_execution_id"] == task.id
            assert durable["executor_id"].startswith("scc-specification-verification-")
            assert durable["claim_generation"] == 1
            assert durable["result"] == result
            assert durable["terminal_status"] == "SUCCEEDED"

            assert durable["artifact_readback_verified"] is True
            assert durable["artifact_store_id"] == artifacts.id
            assert durable["evidence_digest_sha256"] == hashlib.sha256(body).hexdigest()
            assert durable["verification_link"]["test_case_id"] == case.test_case_id
            assert durable["verification_link"]["result"] == result
            assert durable["verification_link"]["artifact_readback_verified"] is True

            # Verification is evidence, not governance approval or dispatch.
            assert durable.get("approval_granted") is not True
            assert durable.get("snapshot_created") is not True
            assert durable.get("execution_authorized") is not True

            # Readback is performed through the real filesystem-backed
            # ArtifactStore API, not through test-double internals.
            artifact_id = durable["artifact_id"]
            artifact_read = await artifacts.read_bytes(
                artifact_id, max_bytes=len(body)
            )
            assert artifact_read.content == body
            assert artifact_read.total_bytes == len(body)
            assert artifact_read.truncated is False
            assert (
                artifact_read.metadata.metadata["evidence_digest_sha256"]
                == hashlib.sha256(body).hexdigest()
            )
        finally:
            await app.aclose()

    asyncio.run(exercise())


def test_worker_entrypoint_fails_closed_without_trusted_probe_configuration(monkeypatch):
    """A deployment without explicit trusted probe config cannot start this worker."""
    monkeypatch.delenv("SCC_SPECIFICATION_VERIFICATION_PROBES_JSON", raising=False)

    async def exercise():
        app = build_app(task_store=InMemoryTaskStore())
        try:
            with pytest.raises(SpecificationTestCaseError, match="is required"):
                await run_specification_verification_worker(app, asyncio.Event())
        finally:
            await app.aclose()

    asyncio.run(exercise())


def test_runner_registry_rejects_unregistered_runner_before_probe_execution():
    calls = []
    registry = SpecificationVerificationRunnerRegistry()

    with pytest.raises(SpecificationTestCaseError, match="not allowlisted"):
        registry.resolve("scc.verification.runner.untrusted.v1")
    assert calls == []


def test_persist_verification_evidence_rejects_corrupt_readback(tmp_path):
    """The CAYU adapter must reject bytes that differ from the published evidence."""
    from types import SimpleNamespace
    from opc_agents.specification_verification import (
        SpecificationVerificationError,
        persist_specification_verification_evidence,
    )

    task_result = {
        "contract": "scc.specification.verification-task-result.v1",
        "project_id": "PROJECT-VERIFY-E2E",
        "request_id": "REQUEST-VERIFY-E2E",
        "route": "A",
        "requirement_id": "FR-001",
        "contribution_digest_sha256": "a" * 64,
        "task_id": "verification-task-corrupt-readback",
        "test_case_id": "SPEC-FR-001-001-0123456789abcdef",
        "runtime_execution_id": "verification-task-corrupt-readback",
        "executor_id": "cayu-worker-test",
        "claim_generation": 1,
        "terminal_status": "SUCCEEDED",
        "result": "PASS",
    }

    class CorruptArtifactStore:
        id = "artifact-store-corrupt-readback"

        async def put_bytes(self, payload, **kwargs):
            self.metadata = SimpleNamespace(
                id=kwargs["artifact_id"],
                size_bytes=len(payload),
                metadata=kwargs["metadata"],
            )
            return self.metadata

        async def read_bytes(self, artifact_id, *, max_bytes):
            return SimpleNamespace(
                truncated=False,
                content=b"corrupted",
                metadata=self.metadata,
            )

    async def exercise():
        with pytest.raises(SpecificationVerificationError, match="readback differs"):
            await persist_specification_verification_evidence(
                CorruptArtifactStore(),
                task_result=task_result,
                evidence_content=b"valid evidence",
                evidence_content_type="application/octet-stream",
                environment_name="test",
            )

    asyncio.run(exercise())




def test_coordinator_worker_artifact_store_and_receipt_integrate_end_to_end(tmp_path):
    """Exercise coordinator -> native CAYU worker -> ArtifactStore -> receipt."""
    from operations.specification_coordinator import (
        execute_planned_specification_verifications,
    )

    case = planned_case()
    runner_id = service_contract_runner_id(case.test_case_id)
    body = b'{"status":"ready","verified":true}'

    def trusted_runner(received_case):
        return SpecificationVerificationOutcome(
            contract=SpecificationVerificationOutcome.CONTRACT,
            test_case_id=received_case.test_case_id,
            terminal_status="SUCCEEDED",
            result="PASS",
            evidence_content=body,
            evidence_content_type="application/json",
        )

    registry = SpecificationVerificationRunnerRegistry({runner_id: trusted_runner})
    artifacts = LocalArtifactStore(
        root=tmp_path / "coordinator-artifacts",
        store_id="artifact-store-coordinator-e2e",
    )

    async def exercise():
        app = build_app(task_store=InMemoryTaskStore(), artifact_store=artifacts)
        stop = asyncio.Event()
        worker = None
        try:
            worker = asyncio.create_task(
                _run_specification_verification_worker(
                    app, stop, registry=registry, max_tasks=1,
                )
            )
            receipt = await execute_planned_specification_verifications(
                app, [case], runner_ids_by_case={case.test_case_id: runner_id},
                timeout_seconds=10, poll_interval_seconds=0.01,
            )
            assert await worker == 1
            assert receipt["contract"] == "scc.specification.verification-execution-receipt.v1"
            assert receipt["planned_case_count"] == 1
            assert receipt["completed_case_count"] == 1
            assert receipt["verification_execution_status"] == "SUCCEEDED"
            assert receipt["covered_requirement_ids"] == ["FR-001"]
            assert receipt["uncovered_requirement_ids"] == []
            assert receipt["all_cases_passed_with_verified_evidence"] is True
            assert receipt["scc_review_status"] == "PENDING_SCC_REVIEW"
            assert receipt["approval_granted"] is False
            assert receipt["snapshot_created"] is False
            assert receipt["execution_authorized"] is False
            link = receipt["verification_links"][0]
            assert link["executor_id"].startswith("scc-specification-verification-")
            assert link["runtime_execution_id"] == link["task_id"]
            assert link["artifact_readback_verified"] is True
            assert link["artifact_store_id"] == artifacts.id
            assert link["evidence_digest_sha256"] == hashlib.sha256(body).hexdigest()
        finally:
            stop.set()
            if worker is not None and not worker.done():
                await worker
            await app.aclose()

    asyncio.run(exercise())


@pytest.mark.parametrize(
    ("result", "expected_status", "covered"),
    [
        ("FAIL", "COMPLETED_WITH_FAILURES", []),
        ("BLOCKED", "COMPLETED_WITH_FAILURES", []),
    ],
)
def test_coordinator_receipt_preserves_non_passing_verification_without_acceptance(
    result, expected_status, covered, tmp_path
):
    """FAIL/BLOCKED are durable evidence states, never automatic acceptance."""
    from operations.specification_coordinator import (
        execute_planned_specification_verifications,
    )

    case = planned_case()
    runner_id = service_contract_runner_id(case.test_case_id)
    body = (result + ": service did not satisfy the criterion").encode()

    def trusted_runner(received_case):
        return SpecificationVerificationOutcome(
            contract=SpecificationVerificationOutcome.CONTRACT,
            test_case_id=received_case.test_case_id,
            terminal_status="FAILED" if result == "BLOCKED" else "SUCCEEDED",
            result=result,
            evidence_content=body,
            evidence_content_type="text/plain",
        )

    registry = SpecificationVerificationRunnerRegistry({runner_id: trusted_runner})
    artifacts = LocalArtifactStore(
        root=tmp_path / "negative-artifacts",
        store_id="artifact-store-negative-e2e",
    )

    async def exercise():
        app = build_app(task_store=InMemoryTaskStore(), artifact_store=artifacts)
        try:
            stop = asyncio.Event()
            worker = asyncio.create_task(
                _run_specification_verification_worker(
                    app, stop, registry=registry, max_tasks=1,
                )
            )
            receipt = await execute_planned_specification_verifications(
                app, [case], runner_ids_by_case={case.test_case_id: runner_id},
                timeout_seconds=10, poll_interval_seconds=0.01,
            )
            assert await worker == 1
            assert receipt["verification_execution_status"] == expected_status
            assert receipt["covered_requirement_ids"] == covered
            assert receipt["uncovered_requirement_ids"] == ["FR-001"]
            assert receipt["all_cases_passed_with_verified_evidence"] is False
            assert receipt["approval_granted"] is False
            assert receipt["snapshot_created"] is False
            assert receipt["execution_authorized"] is False
        finally:
            await app.aclose()

    asyncio.run(exercise())
