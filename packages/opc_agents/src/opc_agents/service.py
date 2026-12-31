"""CAYU integration seams.

CAYU supplies its documented task enqueue and agent invocation callables.
No Cayu internals are imported here.
"""
from typing import Any
from collections.abc import Callable, Mapping

from .committee import OpportunityCommittee
from .trigger import build_committee_request, should_invoke_committee


def maybe_enqueue_committee(event: Mapping[str, Any], enqueue_task: Callable[..., Any]) -> dict[str, Any]:
    """Called by CAYU orchestration before relevant business lifecycle gates.

    enqueue_task must be an adapter around CAYU's native public task API.
    The callable is injected; this package does not guess its signature.
    """
    decision = should_invoke_committee(event)
    if not decision.required:
        return {"enqueued": False, "reason": decision.reason, "task": None}
    if not callable(enqueue_task):
        raise TypeError("enqueue_task must be supplied by the CAYU runtime adapter")
    payload = build_committee_request(event)
    task_ref = enqueue_task(task_type=decision.task_type, payload=payload)
    return {"enqueued": True, "reason": decision.reason, "task": task_ref}


def handle_committee_task(payload: Mapping[str, Any], invoke_agent: Callable[..., Mapping[str, Any]]) -> dict[str, Any]:
    """CAYU native task handler for scc.opportunity.review."""
    if not isinstance(payload, Mapping):
        raise TypeError("payload must be a mapping")
    result = OpportunityCommittee(invoke_agent=invoke_agent).run(
        project_id=payload["project_id"],
        request_id=payload["request_id"],
        idea=payload["idea"],
        context=payload.get("context"),
    )
    return {
        "contract": result.contract,
        "request_id": result.request_id,
        "project_id": result.project_id,
        "recommendation": result.recommendation,
        "executive_summary": result.executive_summary,
        "opinions": result.opinions,
        "round_summaries": result.round_summaries,
        "evidence": result.evidence,
        "assumptions": result.assumptions,
        "risks": result.risks,
        "unresolved_questions": result.unresolved_questions,
        "human_decision_required": result.human_decision_required,
        "created_at": result.created_at,
        "digest_sha256": result.digest_sha256,
    }
