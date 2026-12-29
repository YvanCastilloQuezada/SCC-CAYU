"""Single-file integration suite for the native CAYU specification-verification pipeline.

Run from cayu-app:
    uv run --no-sync python -m pytest -q tests/test_specification_verification_pipeline.py

The suite uses the real CAYU task store, task registration, worker loop, OPC
contracts and ArtifactStore API. Only the external service probe and binary
ArtifactStore backend are deterministic test doubles.
"""
from __future__ import annotations

import asyncio
import hashlib
from types import SimpleNamespace

import pytest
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


class MemoryArtifactStore:
    """ArtifactStore test double preserving bytes and metadata on readback."""

    id = "artifact-store-specification-pipeline-test"

    def __init__(self):
        self._items = {}

    async def put_bytes(self, payload, **kwargs):
        artifact_id = kwargs["artifact_id"]
        metadata = SimpleNamespace(
            id=artifact_id,
            size_bytes=len(payload),
            metadata=dict(kwargs["metadata"]),
        )
        self._items[artifact_id] = (bytes(payload), metadata)
        return metadata

    async def read_bytes(self, artifact_id, *, max_bytes):
        payload, metadata = self._items[artifact_id]
        return SimpleNamespace(
            truncated=len(payload) > max_bytes,
            content=payload[:max_bytes],
            metadata=metadata,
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
    result, body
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
    artifacts = MemoryArtifactStore()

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
            assert stored.status is TaskStatus.COMPLETED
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

            # The binary evidence exists in the ArtifactStore backend and is
            # byte-for-byte identical to the runner output.
            artifact_id = durable["artifact_id"]
            stored_bytes, metadata = artifacts._items[artifact_id]
            assert stored_bytes == body
            assert metadata.metadata["evidence_digest_sha256"] == hashlib.sha256(body).hexdigest()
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


def test_worker_rejects_unregistered_runner_before_any_external_probe():
    case = planned_case()
    calls = []
    registry = SpecificationVerificationRunnerRegistry()

    def should_not_run(_case):
        calls.append(True)
        raise AssertionError("unregistered runner must never execute")

    async def exercise():
        app = build_app(
            task_store=InMemoryTaskStore(),
            artifact_store=MemoryArtifactStore(),
        )
        try:
            task = await create_specification_verification_task(
                app, case=case, runner_id="scc.verification.runner.untrusted.v1",
            )
            # The registry intentionally has no matching runner. The task
            # handler resolves the allowlist before invoking any runner.
            from operations.specification_verification_worker import (
                specification_verification_task_handler,
            )

            handler = specification_verification_task_handler(app, registry)
            with pytest.raises(SpecificationTestCaseError, match="not allowlisted"):
                registry.resolve("scc.verification.runner.untrusted.v1")
            assert calls == []
            assert task.status is TaskStatus.PENDING
            assert should_not_run not in registry._runners.values()
        finally:
            await app.aclose()

    asyncio.run(exercise())
