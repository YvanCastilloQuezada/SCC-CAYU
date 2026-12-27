from __future__ import annotations

import unittest

from scc_core.project_optimization_contract import (
    CONTRACT_ID,
    ProjectOptimizationContract,
)


class ProjectOptimizationContractTests(unittest.TestCase):
    def recommendation(self):
        return {
            "recommendation_id": "rec:plan-1:INDEPENDENT_TASKS",
            "problem_detected": "Two tasks can be parallelized.",
            "evidence": {"references": ["task:1", "task:2"]},
            "project_impact": {"schedule": "POTENTIAL", "cost": "NOT_QUANTIFIED"},
            "alternatives": [
                {"option_id": "A1", "is_recommended": True},
                {"option_id": "A2", "is_recommended": False},
            ],
            "comparison": {
                "dimensions": ["time", "cost", "quality", "risk"],
                "basis": "Current plan data; estimates not quantified.",
            },
            "primary_recommendation": "Review parallel execution.",
            "confidence": 0.88,
            "assumptions": ["No resource conflict is assumed."],
            "authorization": {
                "required": True, "authority": "SCC", "status": "PENDING",
            },
            "post_decision_result": {
                "status": "AWAITING_SCC_DECISION",
                "decision_id": None,
                "observed_outcome": None,
                "evidence_refs": [],
            },
        }

    def test_maps_and_validates_all_nine_steps(self):
        contract = ProjectOptimizationContract.from_recommendation(self.recommendation())
        contract.validate()
        self.assertEqual(contract.contract, CONTRACT_ID)
        self.assertEqual(len(contract.evidence_refs), 2)
        self.assertEqual(len(contract.alternatives), 2)
        self.assertEqual(contract.comparison_dimensions, ("time", "cost", "quality", "risk"))
        self.assertTrue(contract.authorization_required)
        self.assertEqual(contract.post_decision_result["status"], "AWAITING_SCC_DECISION")

    def test_rejects_missing_evidence(self):
        payload = self.recommendation()
        payload["evidence"]["references"] = []
        with self.assertRaisesRegex(ValueError, "step 2"):
            ProjectOptimizationContract.from_recommendation(payload)

    def test_rejects_incomplete_comparison(self):
        payload = self.recommendation()
        payload["comparison"]["dimensions"] = ["time", "cost"]
        with self.assertRaisesRegex(ValueError, "step 5"):
            ProjectOptimizationContract.from_recommendation(payload)

    def test_rejects_authorization_outside_scc(self):
        payload = self.recommendation()
        payload["authorization"]["authority"] = "CAYU"
        with self.assertRaisesRegex(ValueError, "step 8"):
            ProjectOptimizationContract.from_recommendation(payload)

    def test_rejects_missing_post_decision_state(self):
        payload = self.recommendation()
        payload["post_decision_result"] = {}
        with self.assertRaisesRegex(ValueError, "step 9"):
            ProjectOptimizationContract.from_recommendation(payload)


if __name__ == "__main__":
    unittest.main()
