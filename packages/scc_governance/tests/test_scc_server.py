from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scc_core.errors import ValidationError
from scc_core.server import create_deployment_app


class SCCDeploymentAppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = str(Path(self.temp.name) / "scc.sqlite3")
        self.environment = {
            "SCC_DATABASE_PATH": self.database,
            "SCC_API_BEARER_TOKEN": "scc-api-test-token-with-at-least-32-bytes",
            "SCC_WORKLOAD_TOKEN_KEYS": json.dumps({
                "cayu-key": {
                    "secret": "workload-test-secret-with-at-least-32-bytes",
                    "issuer": "scc-workloads",
                    "principal_id": "cayu-worker",
                    "motor_id": "cayu-028",
                    "permissions": ["execution:worker"],
                }
            }),
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_deployment_requires_persistent_db_and_both_credential_domains(self):
        with patch.dict(os.environ, self.environment, clear=True):
            self.assertTrue(callable(create_deployment_app()))
        for key in ("SCC_DATABASE_PATH", "SCC_API_BEARER_TOKEN", "SCC_WORKLOAD_TOKEN_KEYS"):
            env = dict(self.environment)
            env.pop(key)
            with patch.dict(os.environ, env, clear=True):
                with self.assertRaises(ValidationError):
                    create_deployment_app()

    def test_liveness_is_minimal_and_does_not_expose_database_or_secrets(self):
        with patch.dict(os.environ, self.environment, clear=True):
            app = create_deployment_app()
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
            captured["headers"] = dict(headers)
        response = b"".join(app({
            "REQUEST_METHOD": "GET",
            "PATH_INFO": "/healthz",
        }, start_response))
        self.assertEqual(captured["status"], "200 OK")
        self.assertEqual(json.loads(response), {"status": "ok"})
        self.assertNotIn(self.database.encode(), response)
        self.assertNotIn(self.environment["SCC_API_BEARER_TOKEN"].encode(), response)


if __name__ == "__main__":
    unittest.main()


    def test_deployment_forwards_injected_governed_dispatch_coordinator(self):
        from dataclasses import dataclass
        from scc_core.identity import AuthenticatedPrincipal

        @dataclass
        class Operation:
            operation_id: str
            project_id: str
            status: str

        @dataclass
        class Intent:
            intent_id: str
            authorization_id: str
            snapshot_id: str

        class Coordinator:
            def dispatch(self, **kwargs):
                assert kwargs["principal_id"] == "deployment-principal"
                return Operation("operation-deployment-1", kwargs["project_id"], "QUEUED")

            def get_intent_for_operation(self, operation_id):
                assert operation_id == "operation-deployment-1"
                return Intent("intent-deployment-1", "authorization-deployment-1", "snapshot-deployment-1")

        def resolver(environ):
            if environ.get("scc.authenticated_principal") != "deployment-principal":
                return None
            return AuthenticatedPrincipal(
                "deployment-principal", frozenset({"execution:dispatch"}), "deployment-test"
            )

        coordinator = Coordinator()
        with patch.dict(os.environ, self.environment, clear=True):
            app = create_deployment_app(
                principal_resolver=resolver,
                governed_dispatch_coordinator=coordinator,
            )

        import io
        body = json.dumps({
            "project_id": "project-1",
            "plan_id": "plan-1",
            "task_id": "task-1",
            "action": "code.change",
            "payload": {"snapshot_id": "snapshot-deployment-1"},
            "idempotency_key": "deployment-dispatch-1",
        }).encode()
        captured = {}
        def start_response(status, headers):
            captured["status"] = status
        response = b"".join(app({
            "REQUEST_METHOD": "POST",
            "PATH_INFO": "/v1/governed-dispatch",
            "QUERY_STRING": "",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
            "HTTP_AUTHORIZATION": f"Bearer {self.environment['SCC_API_BEARER_TOKEN']}",
            "scc.authenticated_principal": "deployment-principal",
        }, start_response))
        self.assertEqual(captured["status"], "201 Created")
        result = json.loads(response)
        self.assertEqual(result["operation"]["operation_id"], "operation-deployment-1")
        self.assertEqual(result["intent"]["intent_id"], "intent-deployment-1")
