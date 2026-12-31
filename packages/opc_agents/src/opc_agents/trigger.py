"""Policy deciding when CAYU should invoke the opportunity committee.

This is a decision policy, not a Cayu plugin registration. The generated
Cayu 0.28.0 application must call should_invoke_committee() from its native
task/agent orchestration extension point after that exact interface is
inspected.
"""
from dataclasses import dataclass
from typing import Any
from collections.abc import Mapping

COMMITTEE_INTENTS = {
    "evaluate_idea", "investment_review", "prefeasibility",
    "feasibility", "business_case", "new_product_proposal",
}
COMMITTEE_GATES = {
    "opportunity_assessment", "preinvestment", "prefeasibility",
    "feasibility", "development_funding",
}


@dataclass(frozen=True)
class CommitteeTrigger:
    required: bool
    reason: str
    task_type: str | None = None


def should_invoke_committee(event: Mapping[str, Any]) -> CommitteeTrigger:
    """Return a deterministic trigger; ordinary chat must not invoke a committee."""
    if not isinstance(event, Mapping):
        return CommitteeTrigger(False, "invalid_event")
    if event.get("committee_requested") is True:
        return CommitteeTrigger(True, "explicit_user_request", "scc.opportunity.review")
    intent = str(event.get("intent", "")).strip().lower()
    if intent in COMMITTEE_INTENTS:
        return CommitteeTrigger(True, f"business_intent:{intent}", "scc.opportunity.review")
    gate = str(event.get("lifecycle_gate", "")).strip().lower()
    if gate in COMMITTEE_GATES:
        return CommitteeTrigger(True, f"lifecycle_gate:{gate}", "scc.opportunity.review")
    if event.get("allocate_development_budget") is True:
        return CommitteeTrigger(True, "before_development_budget_commitment", "scc.opportunity.review")
    return CommitteeTrigger(False, "no_committee_trigger")


def build_committee_request(event: Mapping[str, Any]) -> dict[str, Any]:
    """Builds the task payload only when policy says the committee is required."""
    trigger = should_invoke_committee(event)
    if not trigger.required:
        raise ValueError(f"committee not required: {trigger.reason}")
    project_id = event.get("project_id")
    request_id = event.get("request_id")
    idea = event.get("idea") or event.get("business_case")
    if not all(isinstance(x, str) and x.strip() for x in (project_id, request_id, idea)):
        raise ValueError("project_id, request_id and idea/business_case are required")
    return {
        "task_type": trigger.task_type,
        "project_id": project_id,
        "request_id": request_id,
        "idea": idea,
        "context": dict(event.get("context") or {}),
        "trigger_reason": trigger.reason,
        "governance": {
            "requested_by_scc": True,
            "human_decision_required": True,
            "financial_commitment_allowed": False,
            "external_side_effects_allowed": False,
        },
    }
