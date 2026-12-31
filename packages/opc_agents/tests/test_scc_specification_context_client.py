from __future__ import annotations

import asyncio
import json

import pytest

from opc_agents import scc_dispatch


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return b'{"contract":"scc.specification.context.v1","route_phase_id":"A6"}'


def test_specification_context_client_uses_workload_identity_and_exact_scope(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(scc_dispatch, "urlopen", fake_urlopen)
    client = scc_dispatch.SCCDispatchClient(
        base_url="http://127.0.0.1:8080",
        bearer_token="service-token",
        workload_key_id="cayu-key",
        workload_secret="x" * 40,
        workload_issuer="scc-test-issuer",
        workload_principal_id="cayu-spec-worker",
        workload_motor_id="motor-spec-test",
    )

    result = asyncio.run(client.get_specification_context(
        project_id="project-1",
        request_id="request-1",
        objective_id="objective-1",
        plan_id="plan-1",
        task_id="task-1",
        target_phase_id="A6",
        memory_limit=15,
    ))

    request = captured["request"]
    assert result["contract"] == "scc.specification.context.v1"
    assert request.full_url == "http://127.0.0.1:8080/v1/specification/context"
    assert request.get_method() == "POST"
    assert request.get_header("Authorization") == "Bearer service-token"
    assert request.get_header("X-scc-workload-token")
    assert captured["timeout"] == 5.0
    assert json.loads(request.data) == {
        "project_id": "project-1",
        "request_id": "request-1",
        "objective_id": "objective-1",
        "plan_id": "plan-1",
        "task_id": "task-1",
        "target_phase_id": "A6",
        "memory_limit": 15,
    }


def test_specification_context_client_rejects_incomplete_scope_before_network(monkeypatch):
    def forbidden_urlopen(*args, **kwargs):
        raise AssertionError("invalid context scope must fail before HTTP")

    monkeypatch.setattr(scc_dispatch, "urlopen", forbidden_urlopen)
    client = scc_dispatch.SCCDispatchClient(
        base_url="http://127.0.0.1:8080",
        bearer_token="service-token",
    )

    with pytest.raises(scc_dispatch.SCCDispatchAPIError, match="identity fields are invalid"):
        asyncio.run(client.get_specification_context(
            project_id="project-1",
            request_id="",
            objective_id="objective-1",
            plan_id="plan-1",
            task_id="task-1",
            target_phase_id="A6",
        ))


def test_specification_context_client_fails_closed_without_workload_credentials(monkeypatch):
    def forbidden_urlopen(*args, **kwargs):
        raise AssertionError("workload authentication must fail before HTTP")

    monkeypatch.setattr(scc_dispatch, "urlopen", forbidden_urlopen)
    client = scc_dispatch.SCCDispatchClient(
        base_url="http://127.0.0.1:8080",
        bearer_token="service-token",
    )

    with pytest.raises(scc_dispatch.SCCDispatchAPIError, match="workload identity is not configured"):
        asyncio.run(client.get_specification_context(
            project_id="project-1",
            request_id="request-1",
            objective_id="objective-1",
            plan_id="plan-1",
            task_id="task-1",
            target_phase_id="A6",
        ))


def test_specification_client_submits_typed_a7_artifact_with_workload_identity(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(scc_dispatch, "urlopen", fake_urlopen)
    client = scc_dispatch.SCCDispatchClient(
        base_url="http://127.0.0.1:8080",
        bearer_token="service-token",
        workload_key_id="cayu-key",
        workload_secret="x" * 40,
        workload_issuer="scc-test-issuer",
        workload_principal_id="cayu-spec-worker",
        workload_motor_id="motor-spec-test",
    )
    payload = {
        "project_id": "project-1",
        "artifact_type": "UX_UI_DESIGN",
        "content": {"ux": "Journeys", "source_bundle_digest_sha256": "a" * 64},
        "evidence_refs": ["evidence:a7:ux"],
    }

    result = asyncio.run(client.record_design_artifact(payload))

    request = captured["request"]
    assert result["contract"] == "scc.specification.context.v1"
    assert request.full_url == "http://127.0.0.1:8080/v1/design/artifacts"
    assert request.get_method() == "POST"
    assert request.get_header("X-scc-workload-token")
    assert json.loads(request.data) == payload
    assert captured["timeout"] == 5.0


def test_specification_client_rejects_non_allowlisted_artifact_type_before_network(monkeypatch):
    def forbidden_urlopen(*args, **kwargs):
        raise AssertionError("unapproved artifact type must fail before HTTP")

    monkeypatch.setattr(scc_dispatch, "urlopen", forbidden_urlopen)
    client = scc_dispatch.SCCDispatchClient(
        base_url="http://127.0.0.1:8080",
        bearer_token="service-token",
        workload_key_id="cayu-key",
        workload_secret="x" * 40,
        workload_issuer="scc-test-issuer",
        workload_principal_id="cayu-spec-worker",
        workload_motor_id="motor-spec-test",
    )
    with pytest.raises(scc_dispatch.SCCDispatchAPIError, match="allowlist"):
        asyncio.run(client.record_design_artifact({
            "project_id": "project-1",
            "artifact_type": "UNREGISTERED_ARTIFACT_TYPE",
            "content": {"source_bundle_digest_sha256": "a" * 64},
            "evidence_refs": ["evidence:security"],
        }))


class JsonResponse(FakeResponse):
    def __init__(self, payload):
        self._payload = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._payload


def test_verification_receipt_client_submits_with_workload_identity(monkeypatch):
    captured = {}
    receipt = {"contract": "scc.specification.verification-execution-receipt.v1", "project_id": "project-1"}
    response_body = {"receipt_id": "svr_123", "receipt_digest_sha256": "a" * 64, "idempotent_replay": False}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return JsonResponse(response_body)

    monkeypatch.setattr(scc_dispatch, "urlopen", fake_urlopen)
    client = scc_dispatch.SCCDispatchClient(
        base_url="http://127.0.0.1:8080", bearer_token="service-token",
        workload_key_id="cayu-key", workload_secret="x" * 40,
        workload_issuer="scc-test-issuer", workload_principal_id="cayu-spec-worker",
        workload_motor_id="motor-spec-test",
    )
    result = asyncio.run(client.record_specification_verification_receipt(receipt))
    request = captured["request"]
    assert result["receipt_id"] == "svr_123"
    assert request.full_url == "http://127.0.0.1:8080/v1/specification/verification-receipts"
    assert request.get_method() == "POST"
    assert request.get_header("X-scc-workload-token")
    assert json.loads(request.data) == {"receipt": receipt}


def test_verification_receipt_client_reads_back_with_workload_identity(monkeypatch):
    captured = {}
    response_body = {"receipt": {"receipt_id": "svr_123"}, "receipt_digest_sha256": "a" * 64}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        return JsonResponse(response_body)

    monkeypatch.setattr(scc_dispatch, "urlopen", fake_urlopen)
    client = scc_dispatch.SCCDispatchClient(
        base_url="http://127.0.0.1:8080", bearer_token="service-token",
        workload_key_id="cayu-key", workload_secret="x" * 40,
        workload_issuer="scc-test-issuer", workload_principal_id="cayu-spec-worker",
        workload_motor_id="motor-spec-test",
    )
    result = asyncio.run(client.get_specification_verification_receipt("svr_123"))
    request = captured["request"]
    assert result["receipt"]["receipt_id"] == "svr_123"
    assert request.full_url == "http://127.0.0.1:8080/v1/specification/verification-receipts/svr_123"
    assert request.get_method() == "GET"
    assert request.get_header("X-scc-workload-token")


def test_verification_receipt_client_fails_closed_without_workload_credentials(monkeypatch):
    def forbidden_urlopen(*args, **kwargs):
        raise AssertionError("receipt calls must require workload identity")

    monkeypatch.setattr(scc_dispatch, "urlopen", forbidden_urlopen)
    client = scc_dispatch.SCCDispatchClient(base_url="http://127.0.0.1:8080", bearer_token="service-token")
    with pytest.raises(scc_dispatch.SCCDispatchAPIError, match="workload identity is not configured"):
        asyncio.run(client.get_specification_verification_receipt("svr_123"))
