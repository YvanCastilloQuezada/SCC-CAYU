#!/usr/bin/env python3
"""Minimal HTTPS probe server for specification verification.

Generates a self-signed certificate if missing and serves GET/HEAD /health
with a deterministic JSON body. Prints the body SHA-256 and the certificate
path so the probes JSON can reference them.
"""
from __future__ import annotations

import hashlib
import json
import os
import ssl
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BODY = b'{"status":"ok"}'
BODY_SHA256 = hashlib.sha256(BODY).hexdigest()


class Handler(BaseHTTPRequestHandler):
    def _send(self, include_body: bool) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(BODY)))
        self.end_headers()
        if include_body:
            self.wfile.write(BODY)

    def do_GET(self) -> None:
        if self.path != "/health":
            self.send_response(404)
            self.end_headers()
            return
        self._send(True)

    def do_HEAD(self) -> None:
        if self.path != "/health":
            self.send_response(404)
            self.end_headers()
            return
        self._send(False)

    def log_message(self, format: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))


def main() -> int:
    cert = Path(os.environ.get("PROBE_CERT", "scripts/probe-cert.pem"))
    key = Path(os.environ.get("PROBE_KEY", "scripts/probe-key.pem"))
    if not cert.exists() or not key.exists():
        raise SystemExit(
            f"Missing TLS files: {cert}, {key}. Generate them with: "
            "openssl req -x509 -newkey rsa:2048 -nodes -keyout scripts/probe-key.pem "
            "-out scripts/probe-cert.pem -days 365 -subj '/CN=127.0.0.1'"
        )
    port = int(os.environ.get("PROBE_PORT", "8443"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=str(cert), keyfile=str(key))
    server.socket = context.wrap_socket(server.socket, server_side=True)
    print(json.dumps({
        "base_url": f"https://127.0.0.1:{port}",
        "path": "/health",
        "expected_status": 200,
        "expected_body_sha256": BODY_SHA256,
    }, indent=2))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
