from __future__ import annotations

import json
import unittest
from unittest.mock import Mock, patch

from opc_agents.opportunity_digest import opportunity_request_digest
from opc_agents.scc_authorization import (
    SCCAuthorizationAdapter,
    SCCAuthorizationError,
)


class SCCAuthorizationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "authorization_ref": "auth-123",
            "dispatch_intent_ref": "intent-123",
            "task_id": "cayu-task-1",
            "project_id": "project-1",
            "plan_id": "plan-1",
            "scc_task_id": "scc-task-1",
            "request_id": "request-1",
            "idea": "Evaluate a new service",
            "context": {"sector": "software"},
        }
        self.request["request_digest"] = opportunity_request_digest(self.request)
        self.record = {
            "authorization_id": "auth-123",
            "project_id": "project-1",
            "plan_id": "plan-1",
            "task_id": "scc-task-1",
            "principal_id": "scc-api-service",
            "decision": "ALLOW",
            "policy_version": "opc-v1",
            "limits": {"max_concurrency": 1, "max_tokens": 10000},
            "request_digest": self.request["request_digest"],
            "decided_at": "2026-12-19T10:00:00+00:00",
            "expires_at": "2099-01-01T00:00:00+00:00",
            "revoked_at": None,
            "revocation_reason": None,
        }
        self.intent = {
            "intent_id": "intent-123",
            "authorization_id": "auth-123",
            "project_id": "project-1",
            "plan_id": "plan-1",
            "task_id": "scc-task-1",
            "request_digest": self.request["request_digest"],
            "state": "SUBMITTED",
            "fencing_token": 1,
            "attempt_number": 1,
            "runtime_name": "cayu",
            "runtime_execution_id": "cayu-task-1",
            "submission_worker_id": "workload:" + "a" * 64,
            "updated_at": "2026-12-19T10:00:00+00:00",
        }
        self.adapter = SCCAuthorizationAdapter(
            base_url="http://127.0.0.1:8080",
            bearer_token="internal-test-token",
        )

    def _response(self, record=None, status=200):
        response = Mock()
        response.status = status
        response.read.return_value = json.dumps(
            self.record if record is None else record
        ).encode("utf-8")
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        return response

    @patch("opc_agents.scc_authorization.urlopen")
    def test_valid_authorization_is_returned_as_verified_snapshot(self, urlopen):
        urlopen.side_effect = [self._response(), self._response(self.intent)]
        verified = self.adapter.verify(self.request)
        self.assertEqual(verified.authorization_id, "auth-123")
        self.assertEqual(verified.dispatch_intent_id, "intent-123")
        self.assertEqual(verified.workload_identity_ref, "workload:" + "a" * 64)
        self.assertEqual(verified.runtime_execution_id, "cayu-task-1")
        self.assertEqual(verified.project_id, "project-1")
        self.assertEqual(verified.plan_id, "plan-1")
        self.assertEqual(verified.task_id, "scc-task-1")
        self.assertEqual(verified.request_digest, self.request["request_digest"])
        self.assertEqual(verified.policy_version, "opc-v1")
        self.assertEqual(verified.limits["max_tokens"], 10000)
        authorization_call, intent_call = urlopen.call_args_list
        self.assertIn("/v1/execution-authorizations/auth-123", authorization_call.args[0].full_url)
        self.assertIn("/v1/execution-dispatch-intents/intent-123", intent_call.args[0].full_url)
        self.assertEqual(
            authorization_call.args[0].get_header("Authorization"), "Bearer internal-test-token"
        )

    @patch("opc_agents.scc_authorization.urlopen")
    def test_route_c_requires_exact_snapshot_and_workstream_scope(self, urlopen):
        snapshot_digest = "a" * 64
        request = dict(
            self.request,
            snapshot_id="snapshot-c10-001",
            snapshot_digest_sha256=snapshot_digest,
            authorized_workstream_ids=["new-api", "shared-auth"],
        )
        authorization = dict(
            self.record,
            snapshot_id="snapshot-c10-001",
            snapshot_digest_sha256=snapshot_digest,
            authorized_workstream_ids=["new-api", "shared-auth"],
        )
        intent = dict(
            self.intent,
            approved_snapshot_digest=snapshot_digest,
            snapshot_id="snapshot-c10-001",
            authorized_workstream_ids=["new-api", "shared-auth"],
        )
        urlopen.side_effect = [self._response(authorization), self._response(intent)]
        verified = self.adapter.verify(request)
        self.assertEqual(verified.snapshot_id, "snapshot-c10-001")
        self.assertEqual(verified.snapshot_digest_sha256, snapshot_digest)
        self.assertEqual(verified.authorized_workstream_ids, ("new-api", "shared-auth"))

    @patch("opc_agents.scc_authorization.urlopen")
    def test_route_c_workstream_scope_mismatch_is_rejected(self, urlopen):
        request = dict(
            self.request,
            snapshot_id="snapshot-c10-001",
            snapshot_digest_sha256="a" * 64,
            authorized_workstream_ids=["new-api", "shared-auth"],
        )
        authorization = dict(
            self.record,
            snapshot_id="snapshot-c10-001",
            snapshot_digest_sha256="a" * 64,
            authorized_workstream_ids=["new-api"],
        )
        urlopen.return_value = self._response(authorization)
        with self.assertRaisesRegex(SCCAuthorizationError, "Snapshot or workstream scope mismatch"):
            self.adapter.verify(request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_unsubmitted_dispatch_intent_is_rejected(self, urlopen):
        urlopen.side_effect = [
            self._response(),
            self._response(dict(self.intent, state="PREPARED")),
        ]
        with self.assertRaisesRegex(SCCAuthorizationError, "has not been submitted"):
            self.adapter.verify(self.request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_dispatch_intent_runtime_identity_mismatch_is_rejected(self, urlopen):
        urlopen.side_effect = [
            self._response(),
            self._response(dict(self.intent, runtime_execution_id="another-task")),
        ]
        with self.assertRaisesRegex(SCCAuthorizationError, "does not match"):
            self.adapter.verify(self.request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_scope_mismatch_is_rejected(self, urlopen):
        record = dict(self.record, project_id="another-project")
        urlopen.return_value = self._response(record)
        with self.assertRaisesRegex(SCCAuthorizationError, "scope mismatch"):
            self.adapter.verify(self.request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_digest_mismatch_is_rejected(self, urlopen):
        record = dict(self.record, request_digest="b" * 64)
        urlopen.return_value = self._response(record)
        with self.assertRaisesRegex(SCCAuthorizationError, "request_digest"):
            self.adapter.verify(self.request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_modified_idea_is_rejected_before_network_call(self, urlopen):
        request = dict(self.request, idea="Different, unauthorized idea")
        with self.assertRaisesRegex(SCCAuthorizationError, "does not match its authorized"):
            self.adapter.verify(request)
        urlopen.assert_not_called()

    @patch("opc_agents.scc_authorization.urlopen")
    def test_non_allow_decision_is_rejected(self, urlopen):
        urlopen.return_value = self._response(dict(self.record, decision="REQUIRES_APPROVAL"))
        with self.assertRaisesRegex(SCCAuthorizationError, "not ALLOW"):
            self.adapter.verify(self.request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_revoked_authorization_is_rejected(self, urlopen):
        record = dict(self.record, revoked_at="2026-12-19T11:00:00+00:00")
        urlopen.return_value = self._response(record)
        with self.assertRaisesRegex(SCCAuthorizationError, "revoked"):
            self.adapter.verify(self.request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_expired_authorization_is_rejected(self, urlopen):
        record = dict(self.record, expires_at="2000-01-01T00:00:00+00:00")
        urlopen.return_value = self._response(record)
        with self.assertRaisesRegex(SCCAuthorizationError, "expired"):
            self.adapter.verify(self.request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_missing_scc_task_id_is_rejected_before_network_call(self, urlopen):
        request = dict(self.request)
        request.pop("scc_task_id")
        with self.assertRaisesRegex(SCCAuthorizationError, "scc_task_id"):
            self.adapter.verify(request)
        urlopen.assert_not_called()

    @patch("opc_agents.scc_authorization.urlopen")
    def test_scc_unavailable_fails_closed(self, urlopen):
        from urllib.error import URLError
        urlopen.side_effect = URLError("connection refused")
        with self.assertRaisesRegex(SCCAuthorizationError, "execution is blocked"):
            self.adapter.verify(self.request)

    def test_plain_http_remote_endpoint_requires_explicit_opt_in(self):
        with self.assertRaisesRegex(ValueError, "explicit internal-network opt-in"):
            SCCAuthorizationAdapter(
                base_url="http://scc:8080",
                bearer_token="internal-test-token",
            )


if __name__ == "__main__":
    unittest.main()

    @patch("opc_agents.scc_authorization.urlopen")
    def test_dispatch_intent_without_authenticated_workload_owner_is_rejected(self, urlopen):
        intent = dict(self.intent)
        intent.pop("submission_worker_id")
        urlopen.side_effect = [self._response(), self._response(intent)]
        with self.assertRaisesRegex(SCCAuthorizationError, "authenticated workload claim owner"):
            self.adapter.verify(self.request)

    @patch("opc_agents.scc_authorization.urlopen")
    def test_dispatch_intent_with_malformed_workload_owner_is_rejected(self, urlopen):
        intent = dict(self.intent, submission_worker_id="worker:cayu")
        urlopen.side_effect = [self._response(), self._response(intent)]
        with self.assertRaisesRegex(SCCAuthorizationError, "authenticated workload claim owner"):
            self.adapter.verify(self.request)
