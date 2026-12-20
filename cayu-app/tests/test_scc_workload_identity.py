from __future__ import annotations
import base64
import hashlib
import hmac
import json
import os
from unittest.mock import patch

from opc_agents.scc_dispatch import SCCDispatchClient, SCCDispatchAPIError


def _decode(token):
    return json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "=" * (-len(token.split(".")[1]) % 4)))


def test_workload_token_is_fresh_and_contains_configured_identity():
    client = SCCDispatchClient(
        base_url="http://127.0.0.1:11802",
        bearer_token="service-token",
        workload_key_id="cayu-key",
        workload_secret="a-secret-with-at-least-32-bytes-long",
        workload_issuer="scc-workloads",
        workload_principal_id="cayu-worker",
        workload_motor_id="motor-cayu-01",
    )
    first = client._workload_token()
    second = client._workload_token()
    assert first != second
    claims = _decode(first)
    assert claims["iss"] == "scc-workloads"
    assert claims["sub"] == "cayu-worker"
    assert claims["motor_id"] == "motor-cayu-01"
    assert claims["aud"] == "scc-workload-api"
    assert claims["exp"] - claims["iat"] == 60


def test_lifecycle_http_request_sends_signed_workload_header():
    client = SCCDispatchClient(
        base_url="http://127.0.0.1:11802",
        bearer_token="service-token",
        workload_key_id="cayu-key",
        workload_secret="a-secret-with-at-least-32-bytes-long",
        workload_issuer="scc-workloads",
        workload_principal_id="cayu-worker",
        workload_motor_id="motor-cayu-01",
    )
    captured = {}
    class Response:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self): return b'{"state":"CLAIMED"}'
    def fake_urlopen(request, timeout):
        captured["headers"] = {k.lower(): v for k, v in request.header_items()}
        return Response()
    with patch("opc_agents.scc_dispatch.urlopen", fake_urlopen):
        result = client._request("POST", "/v1/execution-dispatch-intents/i-1/claim", {"worker_id":"cayu-worker","lease_seconds":60})
    assert result["state"] == "CLAIMED"
    assert captured["headers"]["x-scc-workload-token"].count(".") == 2
    assert captured["headers"]["authorization"] == "Bearer service-token"


def test_lifecycle_request_fails_closed_without_workload_identity():
    client = SCCDispatchClient(base_url="http://127.0.0.1:11802", bearer_token="service-token")
    try:
        client._request("POST", "/v1/execution-dispatch-intents/i-1/claim", {"worker_id":"w","lease_seconds":60})
    except SCCDispatchAPIError as exc:
        assert "identity is not configured" in str(exc)
    else:
        raise AssertionError("lifecycle call without workload credentials must fail closed")
