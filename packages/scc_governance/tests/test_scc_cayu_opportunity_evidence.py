from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace

import pytest

from scc_core.cayu_evidence_verifier import (
    _canonical_json,
    build_cayu_opportunity_evidence_verifier,
    verify_cayu_opportunity_evidence,
)
from scc_core.cayu_execution_evidence import CayuEvidenceError


IDENTITY = {
    "operation_id": "operation-001",
    "project_id": "project-001",
    "task_id": "task-001",
    "actor_id": "principal-001",
    "action": "opportunity.evaluate",
    "payload_digest": "d" * 64,
}
RUNTIME_ID = "cayu-runtime-001"
REQUEST_PAYLOAD = {
    "project_id": IDENTITY["project_id"],
    "plan_id": "plan-001",
    "scc_task_id": IDENTITY["task_id"],
    "request_id": "request-001",
    "authorization_ref": "authorization-001",
    "dispatch_intent_ref": "intent-001",
    "idea": "A governed opportunity.",
    "context": {
        "snapshot_id": "snapshot-001",
        "snapshot_digest": "e" * 64,
    },
}


def _intent():
    return SimpleNamespace(
        intent_id=REQUEST_PAYLOAD["dispatch_intent_ref"],
        authorization_id=REQUEST_PAYLOAD["authorization_ref"],
        project_id=IDENTITY["project_id"],
        plan_id=REQUEST_PAYLOAD["plan_id"],
        task_id=IDENTITY["task_id"],
        snapshot_id=REQUEST_PAYLOAD["context"]["snapshot_id"],
        approved_snapshot_digest=REQUEST_PAYLOAD["context"]["snapshot_digest"],
        runtime_name="cayu",
        runtime_execution_id=RUNTIME_ID,
        submission_worker_id="workload:" + "a" * 64,
        state="SUBMITTED",
    )


def _usage():
    step = {
        "usage_available": True,
        "input_tokens": 10,
        "output_tokens": 5,
        "reasoning_tokens": 1,
        "cached_input_tokens": 2,
        "total_tokens": 15,
        "model_calls": 1,
        "unmeasured_model_calls": 0,
    }
    steps = {
        name: dict(step)
        for name in ("strategic", "technical", "financial", "red_team", "integrator", "reviewer")
    }
    return {
        "contract": "cayu.model-usage.v1",
        "measurement_status": "MEASURED",
        "input_tokens": 60,
        "output_tokens": 30,
        "reasoning_tokens": 6,
        "cached_input_tokens": 12,
        "total_tokens": 90,
        "model_calls": 6,
        "unmeasured_model_calls": 0,
        "steps": steps,
    }


def _fixture():
    body = {
        "contract": "scc.opportunity.evaluation.v1",
        "project_id": REQUEST_PAYLOAD["project_id"],
        "plan_id": REQUEST_PAYLOAD["plan_id"],
        "scc_task_id": REQUEST_PAYLOAD["scc_task_id"],
        "request_id": REQUEST_PAYLOAD["request_id"],
        "authorization_ref": REQUEST_PAYLOAD["authorization_ref"],
        "idea": REQUEST_PAYLOAD["idea"],
        "opinions": {
            "strategic": {},
            "technical": {},
            "financial": {},
        },
        "red_team": {},
        "integrator": {"recommendation": "NO_GO"},
        "reviewer": {
            "agent_id": "scc.reviewer",
            "session_ref": "session-reviewer",
            "approved": True,
            "issues": [],
            "suggestions": [],
        },
        "phase_status": {
            "1_independent_assessments": "COMPLETED",
            "2_adversarial_review": "COMPLETED",
            "3_integrator_synthesis": "COMPLETED",
            "4_contract_verification": "VERIFIED",
            "5_scc_governance_handoff": "PENDING_SCC_DECISION",
        },
        "verification_status": "VERIFIED",
        "human_decision_required": True,
        "created_at": "2026-12-19T00:00:00+00:00",
    }
    body["reviewer"]["digest_sha256"] = hashlib.sha256(
        _canonical_json(body["reviewer"])
    ).hexdigest()
    dossier_digest = hashlib.sha256(_canonical_json(body)).hexdigest()
    dossier = {**body, "digest_sha256": dossier_digest}
    content = json.dumps(
        dossier,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    content_digest = hashlib.sha256(content).hexdigest()
    usage = _usage()
    usage_digest = hashlib.sha256(_canonical_json(usage)).hexdigest()
    receipt = {
        "receipt_contract": "scc.opportunity.dossier.receipt.v2",
        "project_id": REQUEST_PAYLOAD["project_id"],
        "plan_id": REQUEST_PAYLOAD["plan_id"],
        "scc_task_id": REQUEST_PAYLOAD["scc_task_id"],
        "request_id": REQUEST_PAYLOAD["request_id"],
        "authorization_ref": REQUEST_PAYLOAD["authorization_ref"],
        "dispatch_intent_ref": REQUEST_PAYLOAD["dispatch_intent_ref"],
        "snapshot_id": REQUEST_PAYLOAD["context"]["snapshot_id"],
        "snapshot_digest_sha256": REQUEST_PAYLOAD["context"]["snapshot_digest"],
        "runtime_execution_id": RUNTIME_ID,
        "workload_identity_ref": "workload:" + "a" * 64,
        "executor_identity": "cayu-host-123-scc-opportunity",
        "claim_generation": 3,
        "task_id": RUNTIME_ID,
        "artifact_store_id": "local-test-store",
        "artifact_id": "art_" + "1" * 32,
        "dossier_digest_sha256": dossier_digest,
        "content_digest_sha256": content_digest,
        "readback_verified": True,
        "verification_status": "VERIFIED",
        "delivery_status": "PUBLISHED",
        "human_decision_required": True,
        "funding_authorized": False,
        "external_side_effects_allowed": False,
        "usage": usage,
        "usage_digest_sha256": usage_digest,
    }
    scc = dict(IDENTITY)
    result = {
        "status": "READY_FOR_SCC_REVIEW",
        "operation_id": IDENTITY["operation_id"],
        "project_id": IDENTITY["project_id"],
        "task_id": IDENTITY["task_id"],
        "actor_id": IDENTITY["actor_id"],
        "payload_digest": IDENTITY["payload_digest"],
        "executor_id": "cayu-host-123-scc-opportunity",
        "claim_generation": 3,
        "receipt": receipt,
        "usage": usage,
        "usage_digest_sha256": usage_digest,
    }
    raw = {
        "id": RUNTIME_ID,
        "runtime_execution_id": RUNTIME_ID,
        "task_type": "scc.opportunity.evaluate",
        "status": "completed",
        "scc_status": "SUCCEEDED",
        "worker_id": "cayu-host-123-scc-opportunity",
        "claim_generation": 3,
        "scc": scc,
        "result": result,
    }
    request = SimpleNamespace(
        operation_id=IDENTITY["operation_id"],
        project_id=IDENTITY["project_id"],
        task_id=IDENTITY["task_id"],
        actor_id=IDENTITY["actor_id"],
        action=IDENTITY["action"],
        payload_digest=IDENTITY["payload_digest"],
        payload=dict(REQUEST_PAYLOAD),
    )
    context = SimpleNamespace(
        runtime_execution_id=RUNTIME_ID,
        **IDENTITY,
    )
    artifact = {
        "runtime_execution_id": RUNTIME_ID,
        **IDENTITY,
        "artifact_id": "art_" + "1" * 32,
        "artifact_store_id": "local-test-store",
        "filename": "opportunity-dossier.json",
        "content_type": "application/json",
        "size_bytes": len(content),
        "content_digest_sha256": content_digest,
        "dossier_digest_sha256": dossier_digest,
        "receipt": receipt,
        "content_bytes": content,
    }
    return raw, context, request, artifact


def _rewrite_dossier(raw, artifact, mutate):
    dossier = json.loads(artifact["content_bytes"].decode("utf-8"))
    mutate(dossier)
    reviewer = dossier.get("reviewer")
    if isinstance(reviewer, dict):
        reviewer_body = dict(reviewer)
        reviewer_body.pop("digest_sha256", None)
        reviewer["digest_sha256"] = hashlib.sha256(
            _canonical_json(reviewer_body)
        ).hexdigest()
    dossier_body = dict(dossier)
    dossier_body.pop("digest_sha256", None)
    dossier["digest_sha256"] = hashlib.sha256(
        _canonical_json(dossier_body)
    ).hexdigest()
    content = json.dumps(
        dossier, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    content_digest = hashlib.sha256(content).hexdigest()
    receipt = raw["result"]["receipt"]
    receipt["dossier_digest_sha256"] = dossier["digest_sha256"]
    receipt["content_digest_sha256"] = content_digest
    artifact["content_bytes"] = content
    artifact["content_digest_sha256"] = content_digest
    artifact["dossier_digest_sha256"] = dossier["digest_sha256"]
    artifact["size_bytes"] = len(content)
    artifact["receipt"] = receipt


def test_verifies_scc_identity_dossier_digest_and_measured_tokens():
    raw, context, request, artifact = _fixture()

    evidence = verify_cayu_opportunity_evidence(
        raw,
        context,
        request=request,
        artifact_reader=lambda runtime_id, artifact_id: artifact,
        intent_reader=lambda intent_id: _intent(),
    )

    assert evidence.actual_tokens == 90
    assert evidence.actual_cost_microunits is None
    assert evidence.usage_digest.startswith("sha256:")
    assert evidence.evidence_digest.startswith("sha256:")


def test_rejects_unmeasured_model_usage():
    raw, context, request, artifact = _fixture()
    raw["result"]["usage"]["measurement_status"] = "INCOMPLETE"
    raw["result"]["receipt"]["usage"]["measurement_status"] = "INCOMPLETE"
    digest = hashlib.sha256(_canonical_json(raw["result"]["usage"])).hexdigest()
    raw["result"]["usage_digest_sha256"] = digest
    raw["result"]["receipt"]["usage_digest_sha256"] = digest
    artifact["receipt"] = raw["result"]["receipt"]

    with pytest.raises(CayuEvidenceError, match="usage is incomplete"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_rejects_artifact_bytes_changed_after_publication():
    raw, context, request, artifact = _fixture()
    artifact["content_bytes"] += b"tampered"

    with pytest.raises(CayuEvidenceError, match="content or metadata digest"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_builder_loads_operation_from_scc_store():
    raw, context, request, artifact = _fixture()
    seen = []

    class FakeStore:
        def get_operation_request(self, operation_id):
            seen.append(operation_id)
            return request

        def get_intent(self, intent_id):
            assert intent_id == REQUEST_PAYLOAD["dispatch_intent_ref"]
            return _intent()

    store = FakeStore()
    verifier = build_cayu_opportunity_evidence_verifier(
        store=store,
        artifact_reader=lambda runtime_id, artifact_id: artifact,
        intent_reader=store.get_intent,
    )
    evidence = verifier(raw, context)

    assert seen == [IDENTITY["operation_id"]]
    assert evidence.actual_tokens == 75


def test_rejects_receipt_with_different_dispatch_intent():
    raw, context, request, artifact = _fixture()
    raw["result"]["receipt"]["dispatch_intent_ref"] = "intent-other"
    artifact["receipt"] = raw["result"]["receipt"]

    with pytest.raises(CayuEvidenceError, match="dispatch_intent_ref"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_rejects_receipt_with_different_snapshot_digest():
    raw, context, request, artifact = _fixture()
    raw["result"]["receipt"]["snapshot_digest_sha256"] = "f" * 64
    artifact["receipt"] = raw["result"]["receipt"]

    with pytest.raises(CayuEvidenceError, match="snapshot_digest_sha256"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_rejects_receipt_without_dispatch_intent_reference():
    raw, context, request, artifact = _fixture()
    raw["result"]["receipt"].pop("dispatch_intent_ref")
    artifact["receipt"] = raw["result"]["receipt"]

    with pytest.raises(CayuEvidenceError, match="dispatch_intent_ref"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_rejects_receipt_with_different_runtime_execution_id():
    raw, context, request, artifact = _fixture()
    raw["result"]["receipt"]["runtime_execution_id"] = "cayu-runtime-other"
    artifact["receipt"] = raw["result"]["receipt"]

    with pytest.raises(CayuEvidenceError, match="runtime_execution_id"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )

@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("authorization_id", "authorization-other"),
        ("snapshot_id", "snapshot-other"),
        ("approved_snapshot_digest", "f" * 64),
        ("runtime_execution_id", "cayu-runtime-other"),
        ("state", "REVOKED"),
    ],
)
def test_rejects_canonical_dispatch_intent_mismatch(field, value):
    from types import SimpleNamespace

    raw, context, request, artifact = _fixture()
    intent_data = vars(_intent())
    intent_data[field] = value
    mismatched_intent = SimpleNamespace(**intent_data)

    with pytest.raises(CayuEvidenceError, match=f"canonical SCC dispatch intent mismatch: {field}"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: mismatched_intent,
        )


def test_rejects_missing_canonical_dispatch_intent():
    raw, context, request, artifact = _fixture()

    with pytest.raises(CayuEvidenceError, match="canonical SCC dispatch intent was not found"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: None,
        )


def test_rejects_verification_without_canonical_dispatch_intent_reader():
    raw, context, request, artifact = _fixture()

    with pytest.raises(CayuEvidenceError, match="canonical SCC dispatch-intent reader is required"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
        )


def test_rejects_receipt_with_different_authenticated_workload_identity():
    raw, context, request, artifact = _fixture()
    raw["result"]["receipt"]["workload_identity_ref"] = "workload:" + "b" * 64
    artifact["receipt"] = raw["result"]["receipt"]

    with pytest.raises(CayuEvidenceError, match="workload_identity_ref"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_rejects_canonical_intent_without_authenticated_workload_owner():
    raw, context, request, artifact = _fixture()
    intent = _intent()
    intent.submission_worker_id = None

    with pytest.raises(CayuEvidenceError, match="authenticated workload submission identity"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: intent,
        )



@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("worker_id", "cayu-host-substituted-scc-opportunity"),
        ("claim_generation", 4),
    ],
)
def test_rejects_native_executor_claim_substitution(field, value):
    raw, context, request, artifact = _fixture()
    raw[field] = value
    with pytest.raises(CayuEvidenceError, match="native task claim identity|receipt identity mismatch"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("executor_identity", "cayu-host-substituted-scc-opportunity"),
        ("claim_generation", 4),
    ],
)
def test_rejects_receipt_executor_claim_substitution(field, value):
    raw, context, request, artifact = _fixture()
    raw["result"]["receipt"][field] = value
    artifact["receipt"] = raw["result"]["receipt"]
    with pytest.raises(CayuEvidenceError, match=f"receipt identity mismatch: {field}"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_rejects_dossier_without_independent_reviewer():
    raw, context, request, artifact = _fixture()
    _rewrite_dossier(raw, artifact, lambda dossier: dossier.pop("reviewer"))
    with pytest.raises(CayuEvidenceError, match="missing independent reviewer"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_rejects_unapproved_independent_reviewer():
    raw, context, request, artifact = _fixture()
    _rewrite_dossier(
        raw, artifact,
        lambda dossier: dossier["reviewer"].update({"approved": False}),
    )
    with pytest.raises(CayuEvidenceError, match="reviewer evidence is invalid or unapproved"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )


def test_rejects_blocking_independent_reviewer_issue():
    raw, context, request, artifact = _fixture()
    _rewrite_dossier(
        raw, artifact,
        lambda dossier: dossier["reviewer"].update({
            "issues": [{"severity": "critical", "description": "Evidence is inconsistent."}]
        }),
    )
    with pytest.raises(CayuEvidenceError, match="reviewer has a blocking issue"):
        verify_cayu_opportunity_evidence(
            raw, context, request=request,
            artifact_reader=lambda runtime_id, artifact_id: artifact,
            intent_reader=lambda intent_id: _intent(),
        )
