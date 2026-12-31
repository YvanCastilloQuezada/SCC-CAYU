from __future__ import annotations

import json

import pytest

from scripts.p7_live_model_preflight import run_preflight


class _Response:
    def __init__(self, payload: dict):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def test_live_model_preflight_checks_model_and_performs_inference(monkeypatch):
    monkeypatch.setenv("CAYU_PROVIDER", "ik-llama")
    monkeypatch.setenv("CAYU_MODEL", "local-coder")
    monkeypatch.setenv("IK_LLAMA_BASE_URL", "http://127.0.0.1:11800/v1")
    monkeypatch.delenv("IK_LLAMA_API_KEY", raising=False)
    requests = []

    def opener(request, timeout):
        requests.append((request.full_url, request.method, timeout))
        if request.full_url.endswith("/models"):
            return _Response({"data": [{"id": "local-coder"}]})
        payload = json.loads(request.data.decode("utf-8"))
        assert payload["model"] == "local-coder"
        return _Response({
            "choices": [{"message": {"content": "P7_LIVE_MODEL_PREFLIGHT_OK"}}]
        })

    result = run_preflight(opener=opener)

    assert result == {
        "provider": "ik-llama",
        "model": "local-coder",
        "inference": "PASS",
    }
    assert [item[0] for item in requests] == [
        "http://127.0.0.1:11800/v1/models",
        "http://127.0.0.1:11800/v1/chat/completions",
    ]


def test_live_model_preflight_blocks_when_model_is_not_exposed(monkeypatch):
    monkeypatch.setenv("CAYU_PROVIDER", "ik-llama")
    monkeypatch.setenv("CAYU_MODEL", "missing-model")
    monkeypatch.setenv("IK_LLAMA_BASE_URL", "http://127.0.0.1:11800/v1")

    def opener(_request, timeout):
        return _Response({"data": [{"id": "another-model"}]})

    with pytest.raises(RuntimeError, match="not exposed"):
        run_preflight(opener=opener)


def test_live_model_preflight_requires_explicit_provider_and_model(monkeypatch):
    monkeypatch.delenv("CAYU_PROVIDER", raising=False)
    monkeypatch.delenv("CAYU_MODEL", raising=False)

    with pytest.raises(RuntimeError, match="CAYU_PROVIDER"):
        run_preflight()
