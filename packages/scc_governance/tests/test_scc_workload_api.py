from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from scc_core.api import create_app
from scc_core.execution_governance import ExecutionGovernanceStore, opportunity_request_digest
from scc_core.budget_ledger import BudgetLedger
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


    def _create_authorized_intent(self, app):
        # Use the canonical project/objective/plan APIs so the intent is backed
        # by a published plan and an exact, previously recorded authorization.
        def post(path, body):
            status, payload = self.request(app, "unused", body, path=path)
            return status, payload

        status, project = post("/v1/projects", {"name": "Workload lifecycle"})
        self.assertEqual(status, "201 Created")
        status, objective = post("/v1/objectives", {
            "project_id": project["project_id"], "title": "Lifecycle objective",
        })
        self.assertEqual(status, "201 Created")
        status, task = post("/v1/tasks", {
            "project_id": project["project_id"], "title": "Lifecycle task",
        })
        self.assertEqual(status, "201 Created")
        status, plan = post(
            f"/v1/objectives/{objective['objective_id']}/plans",
            {"tasks": [{"task_id": task["task_id"]}]},
        )
        self.assertEqual(status, "201 Created")
        status, published = post(
            f"/v1/plan-revisions/{plan['plan_id']}/publish", {}
        )
        self.assertEqual(status, "200 OK")
        self.assertEqual(published["status"], "PUBLISHED")

        request_id = "workload-lifecycle-request-001"
        idea = "Execute the authorized lifecycle test task"
        context = {"source": "test_scc_workload_api"}
        digest = opportunity_request_digest(
            project_id=project["project_id"], plan_id=plan["plan_id"],
            scc_task_id=task["task_id"], request_id=request_id,
            idea=idea, context=context,
        )
        governance = ExecutionGovernanceStore(self.database)
        authorization = governance.authorize(
            project_id=project["project_id"], plan_id=plan["plan_id"],
            task_id=task["task_id"], principal_id="governance-approver",
            decision="ALLOW", policy_version="test-policy-v1",
            limits={"max_tokens": 100}, request_digest=digest,
            expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        )
        intent, created = governance.create_intent(
            authorization.authorization_id,
            idempotency_key="workload-lifecycle-idempotency-001",
            request_digest=digest,
        )
        self.assertTrue(created)
        BudgetLedger(self.database).reserve(intent.intent_id, reserved_tokens=100)
        return governance, intent

    def test_authenticated_worker_claim_submission_and_runtime_receipt(self):
        with patch.dict(os.environ, self.environment, clear=True):
            app = create_app(self.service, "service-token")
            governance, intent = self._create_authorized_intent(app)
            claim_status, claim = self.request(
                app, "claim", {"lease_seconds": 120}, self.token(),
                path=f"/v1/execution-dispatch-intents/{intent.intent_id}/claim",
            )
            self.assertEqual(claim_status, "200 OK")
            self.assertEqual(claim["state"], "CLAIMED")
            expected_worker = "workload:" + hashlib.sha256(
                (self.ISSUER + chr(0) + self.SUBJECT).encode("utf-8")
            ).hexdigest()
            self.assertEqual(claim["claim_owner"], expected_worker)
            self.assertEqual(claim["fencing_token"], 1)

            stale_status, _ = self.request(
                app, "submission-started", {"fencing_token": 2}, self.token(),
                path=f"/v1/execution-dispatch-intents/{intent.intent_id}/submission-started",
            )
            self.assertEqual(stale_status, "409 Conflict")

            started_status, started = self.request(
                app, "submission-started", {"fencing_token": 1}, self.token(),
                path=f"/v1/execution-dispatch-intents/{intent.intent_id}/submission-started",
            )
            self.assertEqual(started_status, "200 OK")
            self.assertEqual(started["state"], "SUBMISSION_STARTED")

            submitted_status, submitted = self.request(
                app, "runtime-submission", {
                    "fencing_token": 1, "runtime_name": "cayu",
                    "runtime_execution_id": "cayu-task-001", "status": "QUEUED",
                }, self.token(),
                path=f"/v1/execution-dispatch-intents/{intent.intent_id}/runtime-submission",
            )
            self.assertEqual(submitted_status, "200 OK")
            self.assertEqual(submitted["state"], "SUBMITTED")
            self.assertEqual(submitted["runtime_name"], "cayu")
            self.assertEqual(submitted["runtime_execution_id"], "cayu-task-001")
            self.assertEqual(submitted["authorization_id"], intent.authorization_id)
            self.assertEqual(governance.get_intent(intent.intent_id).request_digest, intent.request_digest)

    def test_authenticated_worker_submission_recovery_increments_fencing_token(self):
        with patch.dict(os.environ, self.environment, clear=True):
            app = create_app(self.service, "service-token")
            governance, intent = self._create_authorized_intent(app)
            path = f"/v1/execution-dispatch-intents/{intent.intent_id}"
            claim_status, claim = self.request(
                app, "claim", {"lease_seconds": 120}, self.token(),
                path=path + "/claim",
            )
            self.assertEqual(claim_status, "200 OK")
            expected_worker = "workload:" + hashlib.sha256(
                (self.ISSUER + chr(0) + self.SUBJECT).encode("utf-8")
            ).hexdigest()
            started_status, started = self.request(
                app, "submission-started", {"fencing_token": claim["fencing_token"]},
                self.token(), path=path + "/submission-started",
            )
            self.assertEqual(started_status, "200 OK")
            unknown = governance.mark_submission_unknown(
                intent.intent_id, worker_id=expected_worker,
                fencing_token=started["fencing_token"],
            )
            self.assertEqual(unknown.state, "UNKNOWN")

            recovery_status, recovered = self.request(
                app, "claim-submission-recovery", {"lease_seconds": 120},
                self.token(), path=path + "/claim-submission-recovery",
            )
            self.assertEqual(recovery_status, "200 OK")
            self.assertEqual(recovered["state"], "CLAIMED")
            self.assertEqual(recovered["claim_owner"], expected_worker)
            self.assertEqual(recovered["fencing_token"], started["fencing_token"] + 1)

            restart_status, restarted = self.request(
                app, "submission-started",
                {"fencing_token": recovered["fencing_token"]}, self.token(),
                path=path + "/submission-started",
            )
            self.assertEqual(restart_status, "200 OK")
            self.assertEqual(restarted["state"], "SUBMISSION_STARTED")


if __name__ == "__main__":
    unittest.main()
