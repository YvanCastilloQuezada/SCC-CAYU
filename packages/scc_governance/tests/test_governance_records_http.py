from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from scc_core.api import create_app
from scc_core.identity import AuthenticatedPrincipal
from scc_core.service import SCCService
from scc_core.store import SQLiteStore


class _Runtime:
    runtime_name = "test"

    def submit(self, request):
        raise AssertionError("runtime must not be used by governance-record endpoints")

    def inspect(self, execution_id):
        raise AssertionError("runtime must not be used by governance-record endpoints")


class GovernanceRecordsHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        store = SQLiteStore(Path(self.temp.name) / "scc.sqlite3")
        self.service = SCCService(store, _Runtime(), authorizer=None)
        self.app = create_app(
            self.service,
            "test-token",
            principal_resolver=lambda _environ: AuthenticatedPrincipal(
                "verified-governance-user",
                frozenset({"governance:manage", "qcid:review", "governance:decide"}),
                "test-issuer",
            ),
        )
        result, self.project = self.request("POST", "/v1/projects", {"name": "Governance HTTP"})
        self.assertEqual(result["status"], "201 Created")

    def tearDown(self):
        self.temp.cleanup()

    def request(self, method, path, body=None, token="test-token"):
        raw = b"" if body is None else json.dumps(body).encode("utf-8")
        environ = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "QUERY_STRING": "",
            "CONTENT_LENGTH": str(len(raw)),
            "wsgi.input": io.BytesIO(raw),
            "HTTP_AUTHORIZATION": f"Bearer {token}" if token else "",
        }
        captured = {}

        def start_response(status, headers):
            captured["status"] = status

        payload = b"".join(self.app(environ, start_response))
        return captured, json.loads(payload)

    def test_route_discovery_prefactibility_and_feasibility_records_round_trip(self):
        project_id = self.project["project_id"]
        cases = (
            ("/v1/route-decisions", {
                "project_id": project_id, "route": "A",
                "justification": "New software", "evidence_ref": "ev-1",
            }, "decision_id", "route", "A"),
            ("/v1/discovery-reports", {
                "project_id": project_id, "problem": "Problem", "users": "Users",
                "market": "Market", "sources": "Sources", "alternatives": "Alternatives",
            }, "report_id", "problem", "Problem"),
            ("/v1/prefactibility-reports", {
                "project_id": project_id, "commercial": "Commercial",
                "technical": "Technical", "financial": "Financial", "legal": "Legal",
                "operational": "Operational", "verdict": "CONDITIONAL",
            }, "report_id", "verdict", "CONDITIONAL"),
            ("/v1/feasibility-reports", {
                "project_id": project_id, "scenarios": "Scenarios", "costs": "Costs",
                "resources": "Resources", "risks": "Risks", "sensitivity": "Sensitivity",
                "verdict": "VIABLE",
            }, "report_id", "verdict", "VIABLE"),
        )
        for endpoint, payload, id_key, field, expected in cases:
            with self.subTest(endpoint=endpoint):
                created, record = self.request("POST", endpoint, payload)
                self.assertEqual(created["status"], "201 Created")
                self.assertTrue(record[id_key])
                read, persisted = self.request(
                    "GET", f"{endpoint}/{project_id}"
                )
                self.assertEqual(read["status"], "200 OK")
                self.assertEqual(persisted[id_key], record[id_key])
                self.assertEqual(persisted[field], expected)

    def test_qcid_human_decision_and_replanification_round_trip(self):
        project_id = self.project["project_id"]
        cases = (
            ("/v1/qcid-verdicts", {
                "project_id": project_id, "quality_score": 92,
                "compliance_score": 95, "evidence_score": 90,
                "verdict": "APPROVED", "issues": "None",
            }, "verdict_id", "verdict", "APPROVED"),
            ("/v1/human-decisions", {
                "project_id": project_id, "decision": "APPROVE",
                "rationale": "Evidence reviewed", "signed_by": "reviewer-1",
            }, "decision_id", "decision", "APPROVE"),
            ("/v1/replanifications", {
                "project_id": project_id, "previous_decision_id": None,
                "reason": "Scope changed", "new_route": "B",
            }, "replanification_id", "new_route", "B"),
        )
        for endpoint, payload, id_key, field, expected in cases:
            with self.subTest(endpoint=endpoint):
                created, record = self.request("POST", endpoint, payload)
                self.assertEqual(created["status"], "201 Created")
                self.assertTrue(record[id_key])
                read, persisted = self.request("GET", f"{endpoint}/{project_id}")
                self.assertEqual(read["status"], "200 OK")
                self.assertEqual(persisted[id_key], record[id_key])
                self.assertEqual(persisted[field], expected)
                if endpoint == "/v1/human-decisions":
                    self.assertEqual(persisted["signed_by"], "verified-governance-user")

    def test_governance_writes_fail_closed_without_verified_principal(self):
        self.app = create_app(self.service, "test-token")
        denied, body = self.request("POST", "/v1/human-decisions", {
            "project_id": self.project["project_id"], "decision": "APPROVE",
            "rationale": "Must be denied", "signed_by": "spoofed-user",
        })
        self.assertEqual(denied["status"], "403 Forbidden")
        self.assertIn("verified governance principal", body["error"])

    def test_governance_record_endpoints_reject_invalid_values_and_missing_records(self):
        project_id = self.project["project_id"]
        invalid, body = self.request("POST", "/v1/route-decisions", {
            "project_id": project_id, "route": "Z", "justification": "Invalid route",
        })
        self.assertEqual(invalid["status"], "400 Bad Request")
        self.assertIn("route", body["error"])

        invalid, body = self.request("POST", "/v1/qcid-verdicts", {
            "project_id": project_id, "quality_score": 101,
            "compliance_score": 80, "evidence_score": 80,
            "verdict": "APPROVED", "issues": "Invalid score",
        })
        self.assertEqual(invalid["status"], "400 Bad Request")
        self.assertIn("quality_score", body["error"])

        for endpoint in (
            "route-decisions", "discovery-reports", "prefactibility-reports",
            "feasibility-reports", "qcid-verdicts", "human-decisions",
            "replanifications",
        ):
            with self.subTest(endpoint=endpoint):
                missing, body = self.request(
                    "GET", f"/v1/{endpoint}/project-does-not-exist"
                )
                self.assertEqual(missing["status"], "404 Not Found")
                self.assertEqual(body["error"], "not_found")


if __name__ == "__main__":
    unittest.main()
