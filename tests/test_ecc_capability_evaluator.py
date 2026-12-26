import tempfile
import unittest
from pathlib import Path

from scripts.ecc_capability_evaluator import (
    build_excerpt,
    compare_assessments,
    discover_files,
    extract_json,
    group_capabilities,
)


class EccCapabilityEvaluatorTests(unittest.TestCase):
    def test_skill_files_are_grouped_as_one_logical_capability(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skill = root / "skills" / "example-skill"
            (skill / "references").mkdir(parents=True)
            (skill / "SKILL.md").write_text("# Example", encoding="utf-8")
            (skill / "references" / "guide.md").write_text("Reference", encoding="utf-8")
            files = discover_files(root)
            groups = group_capabilities(files)
            self.assertEqual(len(groups), 1)
            self.assertEqual(groups[0]["category"], "skill")
            self.assertEqual(groups[0]["file_count"], 2)
            self.assertEqual(
                {item["path"] for item in groups[0]["source_files"]},
                {"skills/example-skill/SKILL.md", "skills/example-skill/references/guide.md"},
            )

    def test_excerpt_preserves_file_path_and_hash_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "skills" / "sample" / "SKILL.md"
            source.parent.mkdir(parents=True)
            source.write_text("content", encoding="utf-8")
            capability = group_capabilities(discover_files(root))[0]
            excerpt = build_excerpt(root, capability, 1000)
            self.assertIn("skills/sample/SKILL.md", excerpt)
            self.assertIn(capability["source_files"][0]["sha256"], excerpt)
            self.assertIn("content", excerpt)

    def test_extract_json_rejects_invalid_recommendation(self):
        with self.assertRaises(ValueError):
            extract_json('{"usefulness_score": 3, "correctness_score": 4, "recommendation": "maybe"}')

    def test_extract_json_validates_score_range(self):
        with self.assertRaises(ValueError):
            extract_json('{"usefulness_score": 9, "correctness_score": 4, "recommendation": "needs_test"}')

    def test_comparison_marks_disagreement_for_adjudication(self):
        evaluations = [
            {"status": "completed", "assessment": {"recommendation": "needs_test", "usefulness_score": 4,
             "correctness_score": 3, "security_risk": "medium", "overlap": "low"}},
            {"status": "completed", "assessment": {"recommendation": "retain_candidate", "usefulness_score": 4,
             "correctness_score": 3, "security_risk": "medium", "overlap": "low"}},
        ]
        result = compare_assessments(evaluations)
        self.assertEqual(result["status"], "disagreement")
        self.assertTrue(result["requires_adjudication"])
        self.assertEqual(result["decision_authority"], "SCC")


if __name__ == "__main__":
    unittest.main()
