#!/usr/bin/env python3
"""Local HTTPS probe server using externally generated TLS credentials.

Set PROBE_CERT and PROBE_KEY to a certificate/key pair generated for the
local probe (for example with mkcert). The private key is never generated in
or written to the repository. On POSIX, the key must have mode 0600.
"""
from __future__ import annotations

import hashlib
import json
import os
import ssl
import stat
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
        sys.stderr.write("%s - %s\\n" % (self.address_string(), format % args))


def main() -> int:
    cert_value = os.environ.get("PROBE_CERT", "").strip()
    key_value = os.environ.get("PROBE_KEY", "").strip()
    if not cert_value or not key_value:
        raise SystemExit(
            "Set PROBE_CERT and PROBE_KEY to an externally generated local TLS pair; "
            "do not commit private keys."
        )
    cert = Path(cert_value).expanduser().resolve()
    key = Path(key_value).expanduser().resolve()
    if not cert.is_file() or not key.is_file():
        raise SystemExit(f"TLS files do not exist: cert={cert}, key={key}")
    if os.name == "posix":
        key_mode = stat.S_IMODE(key.stat().st_mode)
        if key_mode & 0o077:
            raise SystemExit(
                f"Private key permissions are too broad ({oct(key_mode)}); run chmod 600 on {key}"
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
        "certificate_path": str(cert),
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
