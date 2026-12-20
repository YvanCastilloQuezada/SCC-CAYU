"""Structural regression tests for ECC/SCC sandbox contract documents.

These tests use only the Python standard library. They do not authenticate
SCC decisions, verify cryptographic signatures, or execute sandbox workloads.
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_json(relative_path):
    with (ROOT / relative_path).open(encoding="utf-8") as stream:
        return json.load(stream)


class SandboxContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.authorization = load_json("schemas/ecc-scc-authorization.schema.json")
        cls.evidence = load_json("schemas/ecc-execution-evidence.schema.json")
        cls.profiles = load_json("config/ecc-sandbox-profiles.json")["profiles"]

    def test_authorization_schema_requires_single_proposal_binding(self):
        schema = self.authorization
        self.assertEqual(schema["properties"]["decision"], {"const": "approved"})
        self.assertIn("proposal_id", schema["required"])
        self.assertIn("source_hash", schema["required"])
        self.assertIn("nonce", schema["required"])
        self.assertIn("signature", schema["required"])
        self.assertFalse(schema["properties"]["network"].get("enum"))
        self.assertEqual(schema["properties"]["network"]["const"], "deny")
        self.assertEqual(schema["properties"]["credentials"]["const"], "none")

    def test_authorization_profile_allowlist_matches_catalog(self):
        allowed = set(self.authorization["properties"]["sandbox_profile"]["enum"])
        self.assertTrue(allowed.issubset(set(self.profiles)))
        self.assertNotIn("static_read_only", allowed)
        self.assertNotIn("manual_review", allowed)

    def test_all_profiles_are_deny_by_default(self):
        for name, profile in self.profiles.items():
            with self.subTest(profile=name):
                self.assertEqual(profile["network"], "deny")
                self.assertEqual(profile["credentials"], "none")
                self.assertEqual(profile["source_mount"], "read_only")
                self.assertEqual(profile["host_mounts"], [])
                self.assertFalse(profile["device_access"])
                self.assertGreaterEqual(profile["limits"]["cpu_cores"], 1)
                self.assertGreaterEqual(profile["limits"]["memory_mb"], 256)

    def test_non_execution_profiles_cannot_be_authorized_for_execution(self):
        for name in ("static_read_only", "manual_review"):
            with self.subTest(profile=name):
                self.assertFalse(self.profiles[name]["execution_allowed"])

    def test_executable_profile_limits_fit_authorization_schema_ceilings(self):
        limits = self.authorization["properties"]["resource_limits"]["properties"]
        for name, profile in self.profiles.items():
            if not profile["execution_allowed"]:
                continue
            with self.subTest(profile=name):
                for key, value in profile["limits"].items():
                    self.assertLessEqual(value, limits[key]["maximum"])

    def test_evidence_contract_separates_execution_from_acceptance(self):
        required = set(self.evidence["required"])
        self.assertIn("terminal_status", required)
        self.assertIn("authorization_id", required)
        self.assertIn("artifacts", required)
        self.assertIn("model_attribution", required)
        acceptance = self.evidence["properties"]["scc_acceptance"]
        self.assertIn("accepted", acceptance["properties"]["status"]["enum"])
        self.assertNotIn("scc_acceptance", required)

    def test_evidence_requires_network_denial_and_no_credentials(self):
        environment = self.evidence["properties"]["environment"]["properties"]
        self.assertEqual(environment["network_policy"]["const"], "deny")
        self.assertIs(environment["credentials_present"]["const"], False)


if __name__ == "__main__":
    unittest.main()
