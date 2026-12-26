import unittest

from scripts.ecc_test_plan_manager import build_proposals


class EccTestPlanManagerTests(unittest.TestCase):
    def test_model_test_becomes_pending_scc_proposal_not_authorization(self):
        records = [{
            "capability": {
                "id": "cap-001", "source_hash": "sha256-example",
                "logical_path": "skills/example", "category": "skill",
            },
            "evaluations": [{
                "status": "completed", "evaluator_id": "gpu-a",
                "model_reported": "model-a", "prompt_version": "v2",
                "assessment": {"proposed_tests": [{
                    "title": "Check documentation structure",
                    "test_type": "static_analysis",
                    "objective": "Validate required documentation files",
                    "procedure": "Inspect required paths and headings",
                    "acceptance_criteria": "All required files and headings exist",
                    "risk_level": "low",
                    "required_environment": "Read-only repository checkout",
                }]},
            }],
        }]
        proposals = build_proposals(records)
        self.assertEqual(len(proposals), 1)
        proposal = proposals[0]
        self.assertEqual(proposal["status"], "pending_scc_review")
        self.assertFalse(proposal["execution"]["authorized"])
        self.assertFalse(proposal["execution"]["executed"])
        self.assertEqual(proposal["execution"]["network"], "deny")
        self.assertEqual(proposal["execution"]["credentials"], "none")
        self.assertEqual(proposal["execution"]["command_allowlist"], [])
        self.assertEqual(proposal["decision_authority"], "SCC")

    def test_incomplete_source_identity_is_not_promoted_to_test_plan(self):
        records = [{
            "capability": {"id": "cap-001"},
            "evaluations": [{
                "status": "completed",
                "assessment": {"proposed_tests": [{
                    "test_type": "unit_test",
                }]},
            }],
        }]
        self.assertEqual(build_proposals(records), [])

    def test_failed_model_assessment_is_not_used(self):
        records = [{
            "capability": {"id": "cap-001", "source_hash": "hash"},
            "evaluations": [{
                "status": "error",
                "assessment": {"proposed_tests": [{
                    "test_type": "unit_test",
                }]},
            }],
        }]
        self.assertEqual(build_proposals(records), [])


if __name__ == "__main__":
    unittest.main()
