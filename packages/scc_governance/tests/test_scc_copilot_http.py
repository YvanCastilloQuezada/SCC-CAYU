from __future__ import annotations

import io
import json
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

from scc_core.copilot import ModelTurn
from scc_core.copilot_http import create_copilot_http_app, create_copilot_http_app_from_env
from scc_core.identity import AuthenticatedPrincipal
from scc_core.runtime import RuntimeSubmission
from scc_core.service import SCCService
from scc_core.store import SQLiteStore


class FakeModel:
    def complete(self, *, messages, tools):
        return ModelTurn(content="SCC Copilot conectado.")


class NoopRuntime:
    runtime_name = "test-noop"

    def submit(self, request):
        return RuntimeSubmission("test-noop", "exec-test", "QUEUED")

    def inspect(self, execution_id):
        return {"runtime_execution_id": execution_id, "status": "pending"}


def trusted_resolver(environ):
    subject = environ.get("test.verified_subject")
    if not isinstance(subject, str):
        return None
    return AuthenticatedPrincipal(
        subject, frozenset({"copilot:use"}), "unit-test-issuer"
    )


class CopilotHTTPCompositionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "scc.sqlite3"
        self.service = SCCService(SQLiteStore(self.database), NoopRuntime())

    def tearDown(self):
        self.temp.cleanup()

    def request(self, app, method, path, *, body=None, principal="user-a"):
        raw = b"" if body is None else json.dumps(body).encode("utf-8")
        environ = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "QUERY_STRING": "",
            "CONTENT_LENGTH": str(len(raw)),
            "wsgi.input": io.BytesIO(raw),
            "HTTP_AUTHORIZATION": "Bearer test-service-token",
            "HTTP_X_SCC_USER_AUTHORIZATION": "Bearer test-user-token",
            "test.verified_subject": principal,
        }
        captured = {}

        def start_response(status, headers):
            captured["status"] = status

        payload = b"".join(app(environ, start_response))
        return captured["status"], json.loads(payload)

    def test_factory_composes_persistent_principal_scoped_copilot_http(self):
        app = create_copilot_http_app(
            self.service,
            "test-service-token",
            model=FakeModel(),
            principal_resolver=trusted_resolver,
        )

        status, session = self.request(
            app, "POST", "/v1/copilot/sessions", body={"title": "Integration"}
        )
        self.assertEqual(status, "201 Created")
        self.assertEqual(session["principal_id"], "user-a")

        status, response = self.request(
            app,
            "POST",
            f"/v1/copilot/sessions/{session['session_id']}/turn",
            body={"message": "Comprueba la conexión"},
        )
        self.assertEqual(status, "200 OK")
        self.assertEqual(response["content"], "SCC Copilot conectado.")

        foreign_status, foreign_body = self.request(
            app,
            "POST",
            f"/v1/copilot/sessions/{session['session_id']}/turn",
            body={"message": "Acceso cruzado"},
            principal="user-b",
        )
        self.assertEqual(foreign_status, "404 Not Found")
        self.assertEqual(foreign_body["error"], "Copilot session not found")

    def test_factory_rejects_in_memory_database(self):
        service = SCCService(SQLiteStore(":memory:"), NoopRuntime())
        with self.assertRaisesRegex(ValueError, "file-backed"):
            create_copilot_http_app(
                service,
                "test-service-token",
                model=FakeModel(),
                principal_resolver=trusted_resolver,
            )

    def test_factory_rejects_memory_store_outside_canonical_database(self):
        other_database = Path(self.temp.name) / "other.sqlite3"
        from scc_core.copilot_memory import CopilotMemoryStore

        with self.assertRaisesRegex(ValueError, "canonical SCC SQLite database"):
            create_copilot_http_app(
                self.service,
                "test-service-token",
                model=FakeModel(),
                principal_resolver=trusted_resolver,
                memory=CopilotMemoryStore(other_database),
            )


    def test_factory_builds_real_gateway_from_environment_without_preflight(self):
        environment = {
            "SCC_MODEL_BASE_URL": "http://127.0.0.1:8080/v1",
            "SCC_MODEL_NAME": "local-model",
            "SCC_MODEL_TIMEOUT_SECONDS": "7",
            "SCC_MODEL_MAX_TOKENS": "1024",
        }
        with patch.dict("os.environ", environment, clear=True):
            app = create_copilot_http_app_from_env(
                self.service,
                "test-service-token",
                principal_resolver=trusted_resolver,
                verify_model=False,
            )
        self.assertTrue(callable(app))


if __name__ == "__main__":
    unittest.main()


class DevelopmentIdentityHTTPIntegrationTests(CopilotHTTPCompositionTests):
    SECRET = 'development-only-secret-with-at-least-32-bytes'
    PASSWORD = 'local-development-password'

    def make_provider(self, *, clock=lambda: 1_800_000_000):
        from scc_core.dev_identity import DevelopmentIdentityProvider

        return DevelopmentIdentityProvider(
            secret=self.SECRET,
            users={
                'developer': {
                    'password_hash': DevelopmentIdentityProvider.hash_password(
                        self.PASSWORD, salt=b'0123456789abcdef'
                    ),
                    'principal_id': 'dev:developer',
                    'permissions': ['copilot:use'],
                },
                'observer': {
                    'password_hash': DevelopmentIdentityProvider.hash_password(
                        self.PASSWORD, salt=b'fedcba9876543210'
                    ),
                    'principal_id': 'dev:observer',
                    'permissions': [],
                },
                'outsider': {
                    'password_hash': DevelopmentIdentityProvider.hash_password(
                        self.PASSWORD, salt=b'0123456789abcdeg'
                    ),
                    'principal_id': 'dev:outsider',
                    'permissions': ['copilot:use'],
                },
            },
            issuer='scc-dev-test',
            audience='scc-test',
            token_ttl_seconds=300,
            clock=clock,
        )

    def http_request(self, app, token, method, path, *, body=None):
        raw = b'' if body is None else json.dumps(body).encode('utf-8')
        environ = {
            'REQUEST_METHOD': method,
            'PATH_INFO': path,
            'QUERY_STRING': '',
            'CONTENT_LENGTH': str(len(raw)),
            'wsgi.input': io.BytesIO(raw),
            'HTTP_AUTHORIZATION': 'Bearer test-service-token',
            'HTTP_X_SCC_USER_AUTHORIZATION': 'Bearer ' + token,
        }
        captured = {}

        def start_response(status, headers):
            captured['status'] = status

        payload = b''.join(app(environ, start_response))
        return captured['status'], json.loads(payload)

    def make_app(self, provider):
        return create_copilot_http_app(
            self.service,
            'test-service-token',
            model=FakeModel(),
            principal_resolver=provider.principal_resolver(),
        )

    def test_development_identity_provider_authenticates_real_copilot_request(self):
        provider = self.make_provider()
        token = provider.authenticate('developer', self.PASSWORD)
        app = self.make_app(provider)

        status, payload = self.http_request(
            app, token, 'POST', '/v1/copilot/sessions',
            body={'title': 'Dev identity'},
        )

        self.assertEqual(status, '201 Created')
        self.assertEqual(payload['principal_id'], 'dev:developer')

    def test_real_identity_without_copilot_permission_is_denied(self):
        provider = self.make_provider()
        token = provider.authenticate('observer', self.PASSWORD)
        app = self.make_app(provider)

        status, payload = self.http_request(
            app, token, 'POST', '/v1/copilot/sessions',
            body={'title': 'Must be denied'},
        )

        self.assertEqual(status, '403 Forbidden')
        self.assertIn('permission', payload.get('error', '').lower())

    def test_real_identity_cannot_access_another_principals_session(self):
        provider = self.make_provider()
        developer_token = provider.authenticate('developer', self.PASSWORD)
        outsider_token = provider.authenticate('outsider', self.PASSWORD)
        app = self.make_app(provider)

        create_status, session = self.http_request(
            app, developer_token, 'POST', '/v1/copilot/sessions',
            body={'title': 'Private developer session'},
        )
        self.assertEqual(create_status, '201 Created')

        foreign_status, foreign_payload = self.http_request(
            app, outsider_token, 'POST',
            f"/v1/copilot/sessions/{session['session_id']}/turn",
            body={'message': 'Cross-principal access'},
        )

        self.assertEqual(foreign_status, '404 Not Found')
        self.assertEqual(foreign_payload['error'], 'Copilot session not found')

    def test_expired_real_identity_token_is_denied_by_http_boundary(self):
        now = [1_800_000_000]
        provider = self.make_provider(clock=lambda: now[0])
        token = provider.authenticate('developer', self.PASSWORD)
        app = self.make_app(provider)

        now[0] += 301
        status, payload = self.http_request(
            app, token, 'POST', '/v1/copilot/sessions',
            body={'title': 'Expired token'},
        )

        self.assertEqual(status, '403 Forbidden')
        self.assertEqual(payload.get('error'), 'forbidden')
