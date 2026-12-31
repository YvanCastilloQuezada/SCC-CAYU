from __future__ import annotations

import base64
import json
from unittest.mock import patch

import pytest

from opc_agents.scc_dispatch import SCCDispatchAPIError, SCCDispatchClient


SECRET = "unit-test-workload-secret-with-more-than-32-bytes"


def make_client(**overrides):
    values = {
        "base_url": "http://127.0.0.1:11802",
        "bearer_token": "service-token",
        "workload_key_id": "cayu-key",
        "workload_secret": SECRET,
        "workload_issuer": "scc-workloads",
        "workload_principal_id": "cayu-worker",
        "workload_motor_id": "cayu-028",
    }
    values.update(overrides)
    return SCCDispatchClient(**values)


def decode_claims(token):
    segment = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4)))


def test_client_issues_fresh_short_lived_tokens_with_configured_workload_identity():
    client = make_client()
    first, second = client._workload_token(), client._workload_token()
    assert first != second
    claims = decode_claims(first)
    assert claims["iss"] == "scc-workloads"
    assert claims["sub"] == "cayu-worker"
    assert claims["motor_id"] == "cayu-028"
    assert claims["aud"] == "scc-workload-api"
    assert claims["exp"] - claims["iat"] == 60


def test_client_sends_workload_header_and_never_transmits_worker_id():
    client = make_client()
    captured = {}

    class Response:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def read(self):
            return b'{"state":"CLAIMED"}'

    def fake_urlopen(request, timeout):
        captured["headers"] = {key.lower(): value for key, value in request.header_items()}
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return Response()

    with patch("opc_agents.scc_dispatch.urlopen", fake_urlopen):
        result = client._request(
            "POST", "/v1/execution-dispatch-intents/intent-1/claim",
            {"lease_seconds": 30},
        )

    assert result["state"] == "CLAIMED"
    assert captured["headers"]["x-scc-workload-token"].count(".") == 2
    assert captured["headers"]["authorization"] == "Bearer service-token"
    assert captured["body"] == {"lease_seconds": 30}
    assert "worker_id" not in captured["body"]


def test_each_worker_mutation_gets_a_distinct_token():
    client = make_client()
    captured = []

    class Response:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def read(self):
            return b'{"state":"OK"}'

    def fake_urlopen(request, timeout):
        captured.append(request.get_header("X-scc-workload-token"))
        return Response()

    requests = [
        ("/claim", {"lease_seconds": 30}),
        ("/claim-submission-recovery", {"lease_seconds": 30}),
        ("/submission-started", {"fencing_token": 1}),
        ("/runtime-submission", {
            "fencing_token": 1, "runtime_name": "cayu-0.28.0",
            "runtime_execution_id": "exec-1", "status": "QUEUED",
        }),
    ]
    with patch("opc_agents.scc_dispatch.urlopen", fake_urlopen):
        for suffix, body in requests:
            client._request(
                "POST", "/v1/execution-dispatch-intents/intent-1" + suffix, body
            )

    assert len(captured) == 4
    assert len(set(captured)) == 4


def test_lifecycle_request_fails_closed_without_workload_credentials():
    client = SCCDispatchClient(
        base_url="http://127.0.0.1:11802", bearer_token="service-token"
    )
    with pytest.raises(SCCDispatchAPIError, match="identity is not configured"):
        client._request(
            "POST", "/v1/execution-dispatch-intents/intent-1/claim",
            {"lease_seconds": 30},
        )


def test_partial_workload_configuration_is_rejected():
    with pytest.raises(ValueError, match="provided together"):
        make_client(workload_motor_id="")

def test_design_artifact_submission_uses_authenticated_workload_transport():
    import asyncio

    client = make_client()
    captured = {}

    class Response:
        status = 201

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"artifact_id":"design-artifact-01","status":"RECORDED"}'

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["method"] = request.get_method()
        captured["headers"] = {
            key.lower(): value for key, value in request.header_items()
        }
        captured["body"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return Response()

    payload = {
        "project_id": "PROJECT-01",
        "artifact_type": "REQUIREMENTS_SPECIFICATION",
        "content": {"source_bundle_digest_sha256": "a" * 64},
        "evidence_refs": ["evidence:intake-01"],
    }

    with patch("opc_agents.scc_dispatch.urlopen", fake_urlopen):
        result = asyncio.run(client.record_design_artifact(payload))

    assert result == {"artifact_id": "design-artifact-01", "status": "RECORDED"}
    assert captured["url"] == "http://127.0.0.1:11802/v1/design/artifacts"
    assert captured["method"] == "POST"
    assert captured["headers"]["authorization"] == "Bearer service-token"
    assert captured["headers"]["x-scc-workload-token"].count(".") == 2
    assert captured["headers"]["content-type"] == "application/json"
    assert captured["body"] == payload
    assert "owner_id" not in captured["body"]
    assert captured["timeout"] == client.timeout_seconds



@pytest.mark.parametrize("artifact_type", [
    "PRODUCT_BRIEF", "REQUIREMENTS_SPECIFICATION", "UX_UI_DESIGN",
    "ARCHITECTURE_DESIGN", "ADR_REGISTER", "THREAT_MODEL",
    "INTEGRATION_CONTRACTS", "TEST_STRATEGY", "OPERATIONAL_DESIGN",
    "DESIGN_REVIEW_RECORD", "IMPLEMENTATION_BASELINE",
])
def test_design_artifact_client_accepts_each_canonical_design_package_type(artifact_type):
    import asyncio

    client = make_client()
    captured = {}

    class Response:
        status = 201
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def read(self): return b'{"artifact_id":"design-artifact-01"}'

    def fake_urlopen(request, timeout):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return Response()

    payload = {
        "project_id": "PROJECT-01",
        "artifact_type": artifact_type,
        "content": {"source_bundle_digest_sha256": "a" * 64},
        "evidence_refs": ["evidence:design-package:001"],
    }
    with patch("opc_agents.scc_dispatch.urlopen", fake_urlopen):
        result = asyncio.run(client.record_design_artifact(payload))
    assert result["artifact_id"] == "design-artifact-01"
    assert captured["body"] == payload


def test_design_artifact_submission_rejects_payload_outside_opc_contract():
    import asyncio

    client = make_client()
    invalid_payload = {
        "project_id": "PROJECT-01",
        "artifact_type": "REQUIREMENTS_SPECIFICATION",
        "content": {"source_bundle_digest_sha256": "a" * 64},
        "evidence_refs": [],
        "owner_id": "attacker-selected-owner",
    }

    with pytest.raises(SCCDispatchAPIError, match="fields do not match"):
        asyncio.run(client.record_design_artifact(invalid_payload))



def test_design_artifact_readback_uses_workload_authenticated_get():
    import asyncio

    client = make_client()
    captured = {}

    class Response:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def read(self):
            return b'{"artifact_id":"design-artifact-01","content_digest_sha256":"' + b'a' * 64 + b'"}'

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["method"] = request.get_method()
        captured["headers"] = {
            key.lower(): value for key, value in request.header_items()
        }
        captured["body"] = request.data
        return Response()

    with patch("opc_agents.scc_dispatch.urlopen", fake_urlopen):
        result = asyncio.run(client.get_design_artifact("design-artifact-01"))

    assert result["artifact_id"] == "design-artifact-01"
    assert captured["url"] == "http://127.0.0.1:11802/v1/design/artifacts/design-artifact-01"
    assert captured["method"] == "GET"
    assert captured["headers"]["authorization"] == "Bearer service-token"
    assert captured["headers"]["x-scc-workload-token"].count(".") == 2
    assert captured["body"] is None


def test_design_artifact_readback_rejects_empty_id():
    import asyncio

    with pytest.raises(SCCDispatchAPIError, match="ID is required"):
        asyncio.run(make_client().get_design_artifact(" "))



def test_dispatch_client_propagates_active_w3c_trace_context_without_changing_auth(monkeypatch):
    client = make_client()
    captured = {}

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"state":"CLAIMED"}'

    def inject(carrier):
        carrier["traceparent"] = (
            "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
        )
        carrier["tracestate"] = "vendor=value"

    def fake_urlopen(request, timeout):
        captured["headers"] = {
            key.lower(): value for key, value in request.header_items()
        }
        return Response()

    monkeypatch.setattr("opc_agents.scc_dispatch.propagate.inject", inject)
    monkeypatch.setattr("opc_agents.scc_dispatch.urlopen", fake_urlopen)

    result = client._request(
        "POST",
        "/v1/execution-dispatch-intents/intent-1/claim",
        {"lease_seconds": 30},
    )

    assert result["state"] == "CLAIMED"
    assert captured["headers"]["traceparent"] == (
        "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    )
    assert captured["headers"]["tracestate"] == "vendor=value"
    assert captured["headers"]["authorization"] == "Bearer service-token"
    assert captured["headers"]["x-scc-workload-token"].count(".") == 2
