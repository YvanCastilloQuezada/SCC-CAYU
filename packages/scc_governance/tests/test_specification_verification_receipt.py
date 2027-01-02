from __future__ import annotations

import hashlib
import json

import pytest

from scc_core.design_standard import DesignStandardStore
from scc_core.errors import ConflictError, ValidationError
from scc_core.store import SQLiteStore
from scc_core.specification_verification_receipt import compute_verification_link_digest, compute_verification_plan_digest


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _fixture(tmp_path):
    db = tmp_path / "scc-receipt.sqlite3"
    core = SQLiteStore(db)
    project = core.create_project("Specification verification receipt test")
    store = DesignStandardStore(db)
    contribution_digest = "c" * 64
    criterion = "A valid request receives a valid response."
    method = "Automated integration test"
    identity = {
        "project_id": project.project_id, "request_id": "request-receipt-1", "route": "A",
        "requirement_id": "FR-101", "section_id": "requirements_specification",
        "contribution_digest_sha256": contribution_digest, "criterion_index": 1, "acceptance_criterion": criterion, "verification_method": method,
    }
    suffix = hashlib.sha256(_canonical(identity).encode()).hexdigest()[:16]
    case_id = f"SPEC-FR-101-001-{suffix}"
    case = {
        "test_case_id": case_id, "project_id": project.project_id, "request_id": "request-receipt-1",
        "route": "A", "requirement_id": "FR-101", "section_id": "requirements_specification",
        "contribution_digest_sha256": contribution_digest,
        "acceptance_criterion": criterion, "verification_method": method,
    }
    content = {
        "contract": "scc.design-package.requirements-from-opc.v1",
        "project_id": project.project_id, "request_id": "request-receipt-1", "route": "A",
        "source_bundle_digest_sha256": "a" * 64, "specification_plan_digest_sha256": "b" * 64,
        "analysis": {"status": "REVIEW_REQUIRED"}, "contributions": [],
        "planned_verification_cases": [case], "verification_status": "PLANNED_NOT_EXECUTED",
    }
    artifact_id = store.record_artifact(
        project_id=project.project_id, artifact_type="REQUIREMENTS_SPECIFICATION",
        content=content, evidence_refs=["discovery:source-1"], owner_id="cayu-specification",
    )
    artifact = store.get_artifact(artifact_id=artifact_id)
    assignments = {
        case_id: "scc.verification.runner.service-contract." + hashlib.sha256(case_id.encode()).hexdigest()[:32]
    }
    plan_digest = compute_verification_plan_digest(
        project_id=project.project_id, request_id="request-receipt-1", route="A",
        specification_artifact_id=artifact_id,
        specification_artifact_content_digest_sha256=artifact["content_digest_sha256"],
        source_bundle_digest_sha256="a" * 64, specification_plan_digest_sha256="b" * 64,
        planned_cases=[case], runner_assignments=assignments,
    )
    link = {
        "contract": "scc.specification.verification-link.v1",
        "verification_id": "verification-001", "project_id": project.project_id,
        "request_id": "request-receipt-1", "route": "A", "requirement_id": "FR-101",
        "section_id": "requirements_specification",
        "contribution_digest_sha256": contribution_digest, "task_id": "task-verification-001",
        "test_case_id": case_id, "runtime_execution_id": "runtime-execution-001",
        "executor_id": "cayu-worker-001", "claim_generation": 1,
        "artifact_store_id": "artifact-store-local", "artifact_id": "artifact-verification-001",
        "evidence_digest_sha256": "d" * 64, "execution_identity_verified": True,
        "terminal_status": "SUCCEEDED", "artifact_readback_verified": True, "result": "PASS",
    }
    link["verification_link_digest_sha256"] = compute_verification_link_digest(link)
    receipt = {
        "contract": "scc.specification.verification-execution-receipt.v1",
        "project_id": project.project_id, "request_id": "request-receipt-1", "route": "A",
        "specification_artifact_id": artifact_id,
        "specification_artifact_content_digest_sha256": artifact["content_digest_sha256"],
        "source_bundle_digest_sha256": "a" * 64, "specification_plan_digest_sha256": "b" * 64,
        "verification_plan_digest_sha256": plan_digest, "runner_assignments": assignments,
        "planned_case_count": 1, "completed_case_count": 1, "verification_execution_status": "SUCCEEDED",
        "verification_links": [link], "covered_requirement_ids": ["FR-101"], "uncovered_requirement_ids": [],
        "all_cases_passed_with_verified_evidence": True, "scc_review_status": "PENDING_SCC_REVIEW",
        "approval_granted": False, "snapshot_created": False, "execution_authorized": False,
    }
    return store, receipt


def test_receipt_persists_immutably_and_replays_idempotently(tmp_path):
    store, receipt = _fixture(tmp_path)
    first = store.record_specification_verification_receipt(receipt=receipt, submitted_by="cayu-specification")
    replay = store.record_specification_verification_receipt(receipt=receipt, submitted_by="cayu-specification")
    assert first["receipt_id"] == replay["receipt_id"]
    assert first["receipt_digest_sha256"] == replay["receipt_digest_sha256"]
    assert first["idempotent_replay"] is False
    assert replay["idempotent_replay"] is True
    readback = store.get_specification_verification_receipt(receipt_id=first["receipt_id"])
    assert readback["receipt_digest_sha256"] == first["receipt_digest_sha256"]
    assert readback["verification_plan_digest_sha256"] == receipt["verification_plan_digest_sha256"]
    assert readback["approval_granted"] is False
    assert readback["snapshot_created"] is False
    assert readback["execution_authorized"] is False


def test_receipt_rejects_changed_content_under_same_idempotency_key(tmp_path):
    store, receipt = _fixture(tmp_path)
    store.record_specification_verification_receipt(receipt=receipt, submitted_by="cayu-specification")
    changed = json.loads(json.dumps(receipt))
    link = changed["verification_links"][0]
    link["executor_id"] = "different-worker"
    link["verification_link_digest_sha256"] = compute_verification_link_digest(link)
    with pytest.raises(ConflictError, match="idempotency key"):
        store.record_specification_verification_receipt(receipt=changed, submitted_by="cayu-specification")


def test_receipt_rejects_tampered_link_digest(tmp_path):
    store, receipt = _fixture(tmp_path)
    receipt["verification_links"][0]["verification_link_digest_sha256"] = "0" * 64
    with pytest.raises(ValidationError, match="link digest"):
        store.record_specification_verification_receipt(receipt=receipt, submitted_by="cayu-specification")


def test_receipt_rejects_wrong_artifact_plan_identity(tmp_path):
    store, receipt = _fixture(tmp_path)
    receipt["specification_plan_digest_sha256"] = "f" * 64
    with pytest.raises(ValidationError, match="specification plan digest"):
        store.record_specification_verification_receipt(receipt=receipt, submitted_by="cayu-specification")


def test_receipt_rejects_wrong_contract_version(tmp_path):
    store, receipt = _fixture(tmp_path)
    receipt["contract"] = "scc.specification.verification-execution-receipt.v0"
    with pytest.raises(ValidationError, match="contract version"):
        store.record_specification_verification_receipt(
            receipt=receipt, submitted_by="cayu-specification"
        )


def test_receipt_rejects_verification_link_from_another_section(tmp_path):
    store, receipt = _fixture(tmp_path)
    changed = json.loads(json.dumps(receipt))
    link = changed["verification_links"][0]
    link["section_id"] = "architecture_design"
    link["verification_link_digest_sha256"] = compute_verification_link_digest(link)
    with pytest.raises(ValidationError, match="detached"):
        store.record_specification_verification_receipt(
            receipt=changed, submitted_by="cayu-specification"
        )
