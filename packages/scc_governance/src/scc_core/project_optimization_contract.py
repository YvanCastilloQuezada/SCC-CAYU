"""Typed contract for the nine-step Project Director optimization record.

This validates the existing recommendation projection; it does not create a
second recommendation engine, approval store, or execution path.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


CONTRACT_ID = "scc.project_optimization"
CONTRACT_VERSION = "1.0.0"
COMPARISON_DIMENSIONS = ("time", "cost", "quality", "risk")


@dataclass(frozen=True, slots=True)
class ProjectOptimizationContract:
    contract: str
    contract_version: str
    recommendation_id: str
    problem_detected: str
    evidence_refs: tuple[str, ...]
    project_impact: Mapping[str, Any]
    alternatives: tuple[Mapping[str, Any], ...]
    comparison_dimensions: tuple[str, ...]
    comparison_basis: str
    primary_recommendation: str
    confidence: float
    assumptions: tuple[str, ...]
    authorization_required: bool
    authorization_authority: str
    authorization_status: str
    post_decision_result: Mapping[str, Any]

    @classmethod
    def from_recommendation(
        cls, recommendation: Mapping[str, Any]
    ) -> "ProjectOptimizationContract":
        if not isinstance(recommendation, Mapping):
            raise ValueError("recommendation must be an object")
        evidence = recommendation.get("evidence")
        authorization = recommendation.get("authorization")
        comparison = recommendation.get("comparison")
        post_decision = recommendation.get("post_decision_result")
        if not isinstance(evidence, Mapping):
            raise ValueError("evidence must be an object")
        if not isinstance(authorization, Mapping):
            raise ValueError("authorization must be an object")
        if not isinstance(comparison, Mapping):
            raise ValueError("comparison must be an object")
        if not isinstance(post_decision, Mapping):
            raise ValueError("post_decision_result must be an object")
        refs = evidence.get("references")
        alternatives = recommendation.get("alternatives")
        dimensions = comparison.get("dimensions")
        assumptions = recommendation.get("assumptions")
        impact = recommendation.get("project_impact")
        if not isinstance(refs, list) or not refs:
            raise ValueError("step 2 requires traceable evidence references")
        if not isinstance(alternatives, list) or len(alternatives) < 2:
            raise ValueError("step 4 requires at least two alternatives")
        if not isinstance(dimensions, list) or tuple(dimensions) != COMPARISON_DIMENSIONS:
            raise ValueError("step 5 must compare time, cost, quality and risk in order")
        if not isinstance(impact, Mapping):
            raise ValueError("step 3 requires a project impact object")
        if not isinstance(assumptions, list):
            raise ValueError("step 7 assumptions must be a list")
        confidence = recommendation.get("confidence")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise ValueError("step 7 confidence must be between 0 and 1")
        if authorization.get("required") is not True or authorization.get("authority") != "SCC":
            raise ValueError("step 8 must require SCC authorization")
        required_text = {
            "recommendation_id": recommendation.get("recommendation_id"),
            "problem_detected": recommendation.get("problem_detected"),
            "comparison_basis": comparison.get("basis"),
            "primary_recommendation": recommendation.get("primary_recommendation"),
            "authorization_status": authorization.get("status"),
        }
        for field, value in required_text.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be non-empty")
        if not isinstance(post_decision, Mapping) or not post_decision.get("status"):
            raise ValueError("step 9 requires an explicit post-decision state")
        if any(not isinstance(item, Mapping) for item in alternatives):
            raise ValueError("each alternative must be an object")
        result = cls(
            contract=CONTRACT_ID,
            contract_version=CONTRACT_VERSION,
            recommendation_id=required_text["recommendation_id"],
            problem_detected=required_text["problem_detected"],
            evidence_refs=tuple(refs),
            project_impact=dict(impact),
            alternatives=tuple(dict(item) for item in alternatives if isinstance(item, Mapping)),
            comparison_dimensions=tuple(dimensions),
            comparison_basis=required_text["comparison_basis"],
            primary_recommendation=required_text["primary_recommendation"],
            confidence=float(confidence),
            assumptions=tuple(str(item) for item in assumptions),
            authorization_required=True,
            authorization_authority="SCC",
            authorization_status=required_text["authorization_status"],
            post_decision_result=dict(post_decision),
        )
        result.validate()
        return result

    def validate(self) -> None:
        if self.contract != CONTRACT_ID or self.contract_version != CONTRACT_VERSION:
            raise ValueError("unsupported Project Optimization contract version")
        if not self.evidence_refs:
            raise ValueError("step 2 evidence is required")
        if len(self.alternatives) < 2:
            raise ValueError("step 4 requires at least two alternatives")
        if self.comparison_dimensions != COMPARISON_DIMENSIONS:
            raise ValueError("step 5 comparison dimensions are incomplete")
        if not 0 <= self.confidence <= 1:
            raise ValueError("step 7 confidence is invalid")
        if not self.authorization_required or self.authorization_authority != "SCC":
            raise ValueError("step 8 must remain under SCC authority")
        if not self.post_decision_result.get("status"):
            raise ValueError("step 9 post-decision state is required")
