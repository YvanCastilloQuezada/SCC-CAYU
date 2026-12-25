from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from scc_core.errors import RuntimeUnavailableError, ValidationError
from scc_core.runtime import CayuOpportunityHTTPTransport


@pytest.mark.parametrize(
    "base_url",
    [
        "https://user:password@example.test",
        "https://example.test?token=embedded",
        "https://example.test#fragment",
        "https://example.test:99999",
        "https://example.test/path\nInjected: value",
    ],
)
def test_opportunity_transport_rejects_ambiguous_base_urls(base_url):
    with pytest.raises(ValidationError):
        CayuOpportunityHTTPTransport(base_url=base_url, bearer_token="secret")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"bearer_token": "token\nInjected: value"},
        {"timeout_seconds": True},
        {"timeout_seconds": float("inf")},
        {"timeout_seconds": float("nan")},
        {"max_response_bytes": True},
        {"max_response_bytes": 1.5},
    ],
)
def test_opportunity_transport_rejects_invalid_credentials_and_limits(kwargs):
    options = {"base_url": "http://127.0.0.1:8080", "bearer_token": "secret"}
    options.update(kwargs)
    with pytest.raises(ValidationError):
        CayuOpportunityHTTPTransport(**options)


def test_opportunity_transport_refuses_redirects_without_following_target():
    state = {"target_hits": 0}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", "/target")
                self.end_headers()
                return
            if self.path == "/target":
                state["target_hits"] += 1
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"unexpected": true}')
                return
            self.send_error(404)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        transport = CayuOpportunityHTTPTransport(
            base_url=f"http://127.0.0.1:{server.server_port}",
            bearer_token="scc-test-secret",
        )
        with pytest.raises(RuntimeUnavailableError, match="HTTP 302"):
            transport._get("/redirect")
        assert state["target_hits"] == 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_opportunity_transport_keeps_response_size_limit():
    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self, size):
            assert size == 5
            return b'12345'

    transport = CayuOpportunityHTTPTransport(
        base_url="http://127.0.0.1:8080",
        bearer_token="secret",
        max_response_bytes=4,
    )

    from unittest.mock import patch

    with patch("scc_core.runtime.build_opener", create=True):
        # Exercise the response-size boundary through a minimal opener substitute.
        class Opener:
            def open(self, *_args, **_kwargs):
                return Response()

        with patch("urllib.request.build_opener", return_value=Opener()):
            with pytest.raises(RuntimeUnavailableError, match="response limit"):
                transport._get("/response")
