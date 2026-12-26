from configuration.providers import configured_provider
from configuration.settings import (
    configured_model,
    configured_provider_choice,
    configured_provider_name,
)


def test_ik_llama_is_an_explicit_provider_choice(monkeypatch):
    monkeypatch.setenv("CAYU_PROVIDER", "ik-llama")
    monkeypatch.setenv("CAYU_MODEL", "gemma-4-12B-it-Q4_K_M")
    monkeypatch.setenv("IK_LLAMA_BASE_URL", "http://127.0.0.1:11810/v1")
    monkeypatch.setenv("IK_LLAMA_API_KEY", "ci-test-key")

    assert configured_provider_choice() == "ik-llama"
    assert configured_provider_name() == "ik_llama"
    assert configured_model() == "gemma-4-12B-it-Q4_K_M"

    provider = configured_provider()
    assert provider.name == "ik_llama"


def test_ik_llama_requires_explicit_base_url(monkeypatch):
    monkeypatch.setenv("CAYU_PROVIDER", "ik-llama")
    monkeypatch.setenv("CAYU_MODEL", "local-model")
    monkeypatch.delenv("IK_LLAMA_BASE_URL", raising=False)

    provider = configured_provider()
    try:
        provider.preflight_model_target(model="local-model")
    except RuntimeError as error:
        assert "IK_LLAMA_BASE_URL" in str(error)
    else:
        raise AssertionError("missing IK_LLAMA_BASE_URL must block live inference")


def test_ik_llama_requires_explicit_model_id(monkeypatch):
    monkeypatch.setenv("CAYU_PROVIDER", "ik-llama")
    monkeypatch.setenv("IK_LLAMA_BASE_URL", "http://127.0.0.1:11810/v1")
    monkeypatch.delenv("CAYU_MODEL", raising=False)

    provider = configured_provider()
    try:
        provider.preflight_model_target(model="local-model-unconfigured")
    except RuntimeError as error:
        assert "CAYU_MODEL" in str(error)
    else:
        raise AssertionError("missing CAYU_MODEL must block live inference")


def test_cayu_run_performs_live_ik_llama_chat_completion_over_http(monkeypatch):
    """Exercise CAYU's real entry point against an isolated OpenAI-compatible server."""
    import json
    import os
    import subprocess
    import sys
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from pathlib import Path

    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(("GET " + self.path, {}))
            if self.path != "/v1/models":
                self.send_error(404)
                return
            encoded = json.dumps({
                "object": "list",
                "data": [{"id": "ci-model", "object": "model"}],
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length))
            requests.append(("POST " + self.path, payload))
            body = {
                "id": "chatcmpl-ik-llama-ci",
                "object": "chat.completion",
                "created": 1,
                "model": payload.get("model", "ci-model"),
                "choices": [{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "IK_LLAMA_CI_INFERENCE_OK",
                    },
                    "finish_reason": "stop",
                }],
                "usage": {
                    "prompt_tokens": 8,
                    "completion_tokens": 3,
                    "total_tokens": 11,
                },
            }
            self.send_response(200)
            if payload.get("stream"):
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                chunks = [
                    {"id": body["id"], "object": "chat.completion.chunk", "created": body["created"], "model": body["model"], "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}]},
                    {"id": body["id"], "object": "chat.completion.chunk", "created": body["created"], "model": body["model"], "choices": [{"index": 0, "delta": {"content": "IK_LLAMA_CI_INFERENCE_OK"}, "finish_reason": None}]},
                    {"id": body["id"], "object": "chat.completion.chunk", "created": body["created"], "model": body["model"], "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]},
                    {"id": body["id"], "object": "chat.completion.chunk", "created": body["created"], "model": body["model"], "choices": [], "usage": body["usage"]},
                ]
                for chunk in chunks:
                    self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode("utf-8"))
                    self.wfile.flush()
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
                return
            encoded = json.dumps(body).encode("utf-8")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        project = Path(__file__).resolve().parents[1]
        environment = os.environ.copy()
        environment.update({
            "CAYU_PROVIDER": "ik-llama",
            "CAYU_MODEL": "ci-model",
            "IK_LLAMA_BASE_URL": f"http://127.0.0.1:{server.server_port}/v1",
            "IK_LLAMA_API_KEY": "ci-test-key",
        })
        completed = subprocess.run(
            [sys.executable, "run.py", "--show-provider-errors", "--agent", "cayu-app", "--message", "Return the CI inference marker."],
            cwd=project,
            env=environment,
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert completed.returncode == 0, (
        f"CAYU entry point failed (exit={completed.returncode}).\\n"
        f"stdout:\\n{completed.stdout}\\nstderr:\\n{completed.stderr}"
        f"\\nHTTP requests observed by test server: {requests!r}"
    )
    assert "IK_LLAMA_CI_INFERENCE_OK" in completed.stdout
    assert [path for path, _ in requests] == ["GET /v1/models", "POST /v1/chat/completions"]
    _, models_payload = requests[0]
    assert models_payload == {}
    path, payload = requests[1]
    assert path == "POST /v1/chat/completions"
    assert payload["model"] == "ci-model"
    assert payload["stream"] is True
    assert any(message.get("role") == "user" for message in payload["messages"])
