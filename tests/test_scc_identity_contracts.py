"""Structural regression checks for SCC identity and trust contracts.

These tests do not validate cryptographic operations or implement identity enforcement.
"""
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SCCIdentityContractTests(unittest.TestCase):
    def load_schema(self, relative_path):
        path = ROOT / relative_path
        with path.open(encoding="utf-8") as handle:
            schema = json.load(handle)
        self.assertEqual(schema.get("$schema"), "https://json-schema.org/draft/2020-12/schema")
        self.assertIsInstance(schema.get("properties"), dict)
        return schema

    def test_principal_schema_has_separate_identity_and_status(self):
        schema = self.load_schema("schemas/scc-principal.schema.json")
        props = schema["properties"]
        self.assertIn("principal_type", props)
        self.assertIn("status", props)
        self.assertIn("scopes", props)
        self.assertIn("key_bindings", props)
        self.assertFalse(props["status"].get("default") == "active")
        self.assertIn("model_endpoint", props["principal_type"]["enum"])
        self.assertIn("evaluation_runner", props["principal_type"]["enum"])

    def test_model_endpoint_schema_is_provenance_not_authority(self):
        schema = self.load_schema("schemas/scc-model-endpoint-provenance.schema.json")
        props = schema["properties"]
        self.assertIn("endpoint_id", props)
        self.assertIn("model_id", props)
        self.assertIn("observed_at", props)
        self.assertIn("discovery_method", props)
        self.assertNotIn("scopes", props)
        self.assertNotIn("authorization", props)
        self.assertIn("not cryptographic attestation", schema["description"])

    def test_identity_model_preserves_single_scc_authority(self):
        document = (ROOT / "docs/architecture/SCC_IDENTITY_AND_TRUST_MODEL.md").read_text(encoding="utf-8")
        required_terms = (
            "SCC is the sole corporate and governance authority",
            "motor1.cayu-opencode-ecc",
            "motor2.opencode-ecc",
            "ecc.authorization.issue",
            "ecc.authorization.revoke",
            "ecc.run.accept",
            "Model output is untrusted input",
            "atomic",
            "fail closed",
            "PR #7 branch",
            "injected interface",
            "atomic one-time nonce consumption",
        )
        for term in required_terms:
            with self.subTest(term=term):
                self.assertIn(term, document)

    def test_operational_and_ecc_test_authorizations_are_distinct(self):
        document = (ROOT / "docs/architecture/SCC_IDENTITY_AND_TRUST_MODEL.md").read_text(encoding="utf-8")
        self.assertIn("/v1/execution-authorizations/{authorization_id}", document)
        self.assertIn("/v1/ecc/test-authorizations/{authorization_id}", document)
        self.assertIn("not interchangeable", document)
        self.assertIn("Do not reuse an operational opportunity authorization", document)

    def test_runner_and_model_endpoint_have_no_governance_scope(self):
        document = (ROOT / "docs/architecture/SCC_IDENTITY_AND_TRUST_MODEL.md").read_text(encoding="utf-8")
        runner_row = next(line for line in document.splitlines() if line.startswith("| `ecc.authorization.issue`"))
        self.assertIn("SCC governance only", runner_row)
        self.assertIn("| `ecc.authorization.issue` | SCC governance only | no | no | no |", document)
        self.assertIn("| `ecc.authorization.revoke` | SCC governance only | no | no | no |", document)
        self.assertIn("| `ecc.run.accept` | designated SCC authority only | no | no | no |", document)


if __name__ == "__main__":
    unittest.main()
