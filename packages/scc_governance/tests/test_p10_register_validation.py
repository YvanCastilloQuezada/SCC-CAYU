from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "p10"))
from validate_assessment_register import validate_register  # noqa: E402


class P10RegisterValidationTests(unittest.TestCase):
    def setUp(self):
        self.register = (
            ROOT / "docs" / "P10_INDEPENDENT_MATURITY_ASSESSMENT_REGISTER.md"
        ).read_text(encoding="utf-8")

    def test_current_register_is_structurally_valid_but_not_assessed(self):
        self.assertEqual(validate_register(self.register), [])
        self.assertIn("NOT ASSESSED", self.register)

    def test_demonstrated_control_requires_independent_evidence(self):
        invalid = self.register.replace(
            "| P10-GOV-01 | SCC authority, separation of duties and authorization boundaries | ISO/IEC 27001; NIST SSDF | SCC governance | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED |",
            "| P10-GOV-01 | SCC authority, separation of duties and authorization boundaries | ISO/IEC 27001; NIST SSDF | SCC governance | PENDING | NOT_ASSIGNED | DEMONSTRATED |",
        )
        errors = validate_register(invalid)
        self.assertTrue(
            any("DEMONSTRATED requires non-placeholder" in error for error in errors)
        )

    def test_invalid_result_is_rejected(self):
        invalid = self.register.replace(
            "| P10-GOV-01 | SCC authority, separation of duties and authorization boundaries | ISO/IEC 27001; NIST SSDF | SCC governance | PENDING | NOT_ASSIGNED | NOT_DEMONSTRATED |",
            "| P10-GOV-01 | SCC authority, separation of duties and authorization boundaries | ISO/IEC 27001; NIST SSDF | SCC governance | PENDING | NOT_ASSIGNED | PASS |",
            1,
        )
        self.assertTrue(
            any("invalid result" in error for error in validate_register(invalid))
        )

    def test_duplicate_control_ids_are_rejected(self):
        row = next(
            line
            for line in self.register.splitlines()
            if line.startswith("| P10-GOV-01 |")
        )
        invalid = self.register.replace(row, row + "\n" + row)
        self.assertTrue(
            any("duplicate control ID" in error for error in validate_register(invalid))
        )

    def test_non_iso_reassessment_date_is_rejected(self):
        invalid = self.register.replace("| NOT_SET |", "| 31/12/2026 |", 1)
        self.assertTrue(
            any("ISO YYYY-MM-DD" in error for error in validate_register(invalid))
        )

    def test_malformed_sha256_digest_is_rejected(self):
        row = next(
            line
            for line in self.register.splitlines()
            if line.startswith("| P10-GOV-01 |")
        )
        invalid_row = row.replace("| PENDING |", "| sha256:abcd |", 1)
        invalid = self.register.replace(row, invalid_row, 1)
        self.assertTrue(
            any("64 hex characters" in error for error in validate_register(invalid))
        )


if __name__ == "__main__":
    unittest.main()
