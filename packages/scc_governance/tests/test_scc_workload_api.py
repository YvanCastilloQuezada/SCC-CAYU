from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scc_core.api import create_app
from scc_core.identity import AuthenticatedPrincipal
from scc_core.motor_registry import MotorRegistry
from scc_core.service import SCCService
from scc_core.store import SQLiteStore
from scc_core.workload_auth import issue_workload_token


class NoopRuntime:
    runtime_name = "test-noop"

    def submit(self, request):
        raise AssertionError("No runtime submission expected in route-boundary tests")

    def inspect(self, execution_id):
        raise AssertionError("No runtime inspection expected in route-boundary tests")


class WorkloadLifecycleHTTPTests(unittest.TestCase):
    SECRET = "unit-test-workload-secret-with-more-than-32-bytes"
    ISSUER = "scc-workloads"
    SUBJECT = "cayu-worker"
    MOTOR = "cayu-028"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.service = SCCService(SQLiteStore(self.database), NoopRuntime())
        registry = MotorRegistry(self.database)
        registry.register_motor(self.MOTOR, "cayu-0.28.0", created_by="test-admin")
        registry.bind_principal(
            self.ISSUER, self.SUBJECT, self.MOTOR, created_by="test-admin"
        )
        self.key_config = {
            "cayu-key": {
                "secret": self.SECRET,
                "issuer": self.ISSUER,
                "principal_id": self.SUBJECT,
                "motor_id": self.MOTOR,
                "permissions": ["execution:worker"],
            }
        }
        self.environment = {
            "SCC_WORKLOAD_TOKEN_KEYS": json.dumps(self.key_config),
            "SCC_WORKLOAD_TOKEN_AUDIENCE": "scc-workload-api",
        }

    def tearDown(self):
        self.temp.cleanup()

    def token(self):
        return issue_workload_token(
            key_id="cayu-key", secret=self.SECRET, issuer=self.ISSUER,
            principal_id=self.SUBJECT, motor_id=self.MOTOR,
        )

    def request(self, app, action, body, token=None, path=None):
        raw = json.dumps(body).encode("utf-8")
        environ = {
            "REQUEST_METHOD": "POST",
            "PATH_INFO": path or f"/v1/execution-dispatch-intents/missing-intent/{action}",
            "QUERY_STRING": "",
            "CONTENT_LENGTH": str(len(raw)),
            "wsgi.input": io.BytesIO(raw),
            "HTTP_AUTHORIZATION": "Bearer service-token",
        }
        if token is not None:
            environ["HTTP_X_SCC_WORKLOAD_TOKEN"] = token
        captured = {}

        def start_response(status, headers):
            captured["status"] = status

        payload = b"".join(app(environ, start_response))
        return captured["status"], json.loads(payload)

    def test_configured_hmac_verifier_overrides_injected_development_resolver(self):
        with patch.dict(os.environ, self.environment, clear=True):
            app = create_app(
                self.service, "service-token",
                principal_resolver=lambda _env: AuthenticatedPrincipal(
                    self.SUBJECT, frozenset({"execution:worker"}), self.ISSUER, self.MOTOR
                ),
            )
            status, payload = self.request(app, "claim", {"lease_seconds": 30})
        self.assertEqual(status, "403 Forbidden")
        self.assertEqual(payload["error"], "forbidden")

    def test_all_four_worker_routes_require_hmac_identity_and_reject_body_worker_id(self):
        cases = {
            "claim": {"lease_seconds": 30},
            "claim-submission-recovery": {"lease_seconds": 30},
            "submission-started": {"fencing_token": 1},
            "runtime-submission": {
                "fencing_token": 1, "runtime_name": "cayu-0.28.0",
                "runtime_execution_id": "exec-test", "status": "QUEUED",
            },
        }
        with patch.dict(os.environ, self.environment, clear=True):
            app = create_app(self.service, "service-token")
            for action, body in cases.items():
                # Missing credentials fail before any body-supplied identity is considered.
                status, payload = self.request(app, action, body)
                self.assertEqual(status, "403 Forbidden", action)
                self.assertEqual(payload["error"], "forbidden", action)

                # A fresh valid token authenticates the workload; the missing intent
                # then produces 404, proving the route accepted the authenticated path.
                status, payload = self.request(app, action, body, self.token())
                self.assertEqual(status, "404 Not Found", action)

                # A caller cannot override the principal-derived fencing owner.
                forged_body = {**body, "worker_id": "attacker-controlled"}
                status, payload = self.request(app, action, forged_body, self.token())
                self.assertEqual(status, "400 Bad Request", action)
                self.assertIn("only", payload["error"], action)


    def test_workload_keys_do_not_replace_human_execution_resolver(self):
        human_principal = AuthenticatedPrincipal(
            "human-operator", frozenset({"execution:dispatch"}), "scc-human-issuer"
        )
        with patch.dict(os.environ, self.environment, clear=True):
            app = create_app(
                self.service, "service-token",
                principal_resolver=lambda _env: human_principal,
            )
            status, payload = self.request(
                app, "unused", {}, path="/v1/operations/dispatch"
            )
        # Reaching request-schema validation proves the human resolver remains
        # active even while workload HMAC keys are configured. A global resolver
        # replacement would incorrectly reject this request with 403.
        self.assertEqual(status, "400 Bad Request")
        self.assertIn("Missing required fields", payload["error"])

    def test_replayed_workload_token_is_rejected_at_http_boundary(self):
        with patch.dict(os.environ, self.environment, clear=True):
            app = create_app(self.service, "service-token")
            token = self.token()
            body = {"lease_seconds": 30}
            first_status, _ = self.request(app, "claim", body, token)
            second_status, second_payload = self.request(app, "claim", body, token)
        self.assertEqual(first_status, "404 Not Found")
        self.assertEqual(second_status, "403 Forbidden")
        self.assertEqual(second_payload["error"], "forbidden")


if __name__ == "__main__":
    unittest.main()
