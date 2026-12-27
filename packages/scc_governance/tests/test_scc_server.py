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

    def test_deployment_wires_configured_cayu_runtime_but_keeps_dispatch_disabled(self):
        with patch.dict(os.environ, {
            **self.environment,
            "CAYU_BASE_URL": "https://cayu.internal",
            "CAYU_AUTH_MODE": "bearer",
            "CAYU_OPERATOR_TOKEN": "cayu-test-token",
            "CAYU_SCC_TASK_TYPE": "scc.execute",
        }, clear=True):
            with patch("scc_core.server.build_cayu_scc_integration") as factory:
                factory.return_value.runtime.runtime_name = "cayu"
                factory.return_value.dispatch = object()
                app = create_deployment_app()
        self.assertTrue(callable(app))
        factory.assert_called_once()
        self.assertFalse(factory.call_args.kwargs["execution_enabled"])
        self.assertIsNone(factory.call_args.kwargs["policy"])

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
