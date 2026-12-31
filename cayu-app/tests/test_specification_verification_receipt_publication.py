from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

import operations.specification_coordinator as coordinator
from opc_agents.specification_test_cases import SpecificationTestCase, service_contract_runner_id
from opc_agents.specification_verification import SpecificationVerificationLink
from scc_core.specification_verification_receipt import compute_receipt_digest_sha256


class FakeTaskStore:
    def __init__(self):
        self.tasks = {}

    async def load_task(self, task_id):
        return self.tasks[task_id]


class FakeSCCClient:
    def __init__(self, *, corrupt_readback=False):
        self.submitted = None
        self.stored = None
        self.corrupt_readback = corrupt_readback
        self.record_calls = 0
        self.read_calls = 0

    async def record_specification_verification_receipt(self, receipt):
        self.record_calls += 1
        digest = compute_receipt_digest_sha256(receipt, submitted_by="cayu-spec-worker")
        self.stored = {
            **receipt,
            "receipt_id": "svr_test_001",
            "submitted_by": "cayu-spec-worker",
            "created_at": "2026-12-31T00:00:00+00:00",
            "receipt_digest_sha256": digest,
        }
        self.submitted = self.stored
        return {
            "receipt_id": "svr_test_001",
            "receipt_digest_sha256": digest,
            "idempotent_replay": False,
            "receipt": self.stored,
        }

    async def get_specification_verification_receipt(self, receipt_id):
        self.read_calls += 1
        digest = self.stored["receipt_digest_sha256"]
        return {
            "receipt": self.stored,
            "receipt_digest_sha256": ("0" * 64) if self.corrupt_readback else digest,
        }


def _fixture(monkeypatch, *, corrupt_readback=False):
    case = SpecificationTestCase(
        test_case_id="case-FR-101-001",
        project_id="project-verification-1",
        request_id="request-verification-1",
        route="A",
        requirement_id="FR-101",
        contribution_digest_sha256="c" * 64,
        acceptance_criterion="The service returns a valid result.",
        verification_method="Automated service-contract probe",
        section_id="requirements_specification",
    )
    runner_id = service_contract_runner_id(case.test_case_id)
    task_store = FakeTaskStore()
    app = SimpleNamespace(task_store=task_store)

    async def fake_create_task(current_app, planned_case, *, runner_id):
        task_id = f"task-{planned_case.test_case_id}"
        link = SpecificationVerificationLink(
            verification_id=f"verification-{planned_case.test_case_id}",
            project_id=planned_case.project_id,
            request_id=planned_case.request_id,
            route=planned_case.route,
            requirement_id=planned_case.requirement_id,
            contribution_digest_sha256=planned_case.contribution_digest_sha256,
            task_id=task_id,
            test_case_id=planned_case.test_case_id,
            runtime_execution_id=task_id,
            executor_id="cayu-spec-worker",
            claim_generation=1,
            artifact_store_id="artifact-store-local",
            artifact_id=f"evidence-{planned_case.test_case_id}",
            evidence_digest_sha256="d" * 64,
            execution_identity_verified=True,
            terminal_status="SUCCEEDED",
            artifact_readback_verified=True,
            result="PASS",
            section_id=planned_case.section_id,
        )
        task_result = {
            "contract": "scc.specification.verification-task-result.v1",
            "project_id": planned_case.project_id,
            "request_id": planned_case.request_id,
            "route": planned_case.route,
            "requirement_id": planned_case.requirement_id,
            "section_id": planned_case.section_id,
            "contribution_digest_sha256": planned_case.contribution_digest_sha256,
            "task_id": task_id,
            "test_case_id": planned_case.test_case_id,
            "runtime_execution_id": task_id,
            "executor_id": "cayu-spec-worker",
            "claim_generation": 1,
            "terminal_status": "SUCCEEDED",
            "result": "PASS",
            "artifact_readback_verified": True,
            "verification_link": {
                "contract": link.CONTRACT,
                **link.canonical_payload(),
            },
            "verification_link_digest_sha256": link.digest_sha256,
            "artifact_id": link.artifact_id,
            "artifact_store_id": link.artifact_store_id,
            "evidence_digest_sha256": link.evidence_digest_sha256,
        }
        task_store.tasks[task_id] = SimpleNamespace(
            id=task_id,
            status="completed",
            input={"runner_id": runner_id, "section_id": planned_case.section_id},
            result=task_result,
        )
        return SimpleNamespace(id=task_id)

    monkeypatch.setattr(coordinator, "create_specification_verification_task", fake_create_task)
    publication_receipt = {
        "contract": "scc.specification.publication-receipt.v1",
        "project_id": case.project_id,
        "request_id": case.request_id,
        "route": case.route,
        "plan_digest_sha256": "b" * 64,
        "bundle_digest_sha256": "a" * 64,
        "scc_design_artifact_id": "design-artifact-001",
        "scc_design_artifact_content_digest_sha256": "e" * 64,
        "scc_design_artifact_persisted": True,
        "scc_design_artifact_readback_verified": True,
        "planned_verification_cases": [
            {"section_id": "requirements_specification", "requirement_id": "FR-101", "status": "PLANNED"}
        ],
    }
    client = FakeSCCClient(corrupt_readback=corrupt_readback)
    return app, case, {case.test_case_id: runner_id}, publication_receipt, client


def test_cayu_verification_receipt_is_persisted_and_read_back_from_scc(monkeypatch):
    app, case, assignments, publication, client = _fixture(monkeypatch)
    result = asyncio.run(
        coordinator.execute_planned_specification_verifications(
            app,
            [case],
            runner_ids_by_case=assignments,
            publication_receipt=publication,
            scc_client=client,
        )
    )
    receipt = result["receipt"]
    persistence = result["scc_persistence"]
    assert receipt["contract"] == "scc.specification.verification-execution-receipt.v1"
    assert receipt["planned_case_count"] == 1
    assert receipt["completed_case_count"] == 1
    assert receipt["verification_execution_status"] == "SUCCEEDED"
    assert receipt["covered_requirement_ids"] == ["FR-101"]
    assert publication["planned_verification_cases"][0]["section_id"] == "requirements_specification"
    assert receipt["verification_links"][0]["section_id"] == "requirements_specification"
    assert receipt["approval_granted"] is False
    assert receipt["snapshot_created"] is False
    assert receipt["execution_authorized"] is False
    assert persistence["persisted"] is True
    assert persistence["readback_verified"] is True
    assert client.record_calls == 1
    assert client.read_calls == 1


def test_cayu_verification_receipt_fails_closed_on_scc_readback_digest_mismatch(monkeypatch):
    app, case, assignments, publication, client = _fixture(monkeypatch, corrupt_readback=True)
    with pytest.raises(coordinator.SpecificationCoordinationError, match="readback digest mismatch"):
        asyncio.run(
            coordinator.execute_planned_specification_verifications(
                app,
                [case],
                runner_ids_by_case=assignments,
                publication_receipt=publication,
                scc_client=client,
            )
        )


def test_cayu_verification_receipt_requires_verified_scc_artifact_readback(monkeypatch):
    app, case, assignments, publication, client = _fixture(monkeypatch)
    publication["scc_design_artifact_readback_verified"] = False
    with pytest.raises(coordinator.SpecificationCoordinationError, match="readback has not been verified"):
        asyncio.run(
            coordinator.execute_planned_specification_verifications(
                app,
                [case],
                runner_ids_by_case=assignments,
                publication_receipt=publication,
                scc_client=client,
            )
        )
