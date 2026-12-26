import pytest
from opc_agents import should_invoke_committee, build_committee_request


def test_explicit_request_triggers_committee():
    decision = should_invoke_committee({"committee_requested": True})
    assert decision.required is True
    assert decision.task_type == "scc.opportunity.review"


def test_preinvestment_gate_triggers_committee():
    assert should_invoke_committee({"lifecycle_gate": "prefeasibility"}).required is True


def test_ordinary_chat_does_not_trigger_committee():
    assert should_invoke_committee({"intent": "general_question"}).required is False


def test_request_requires_project_request_and_idea():
    with pytest.raises(ValueError):
        build_committee_request({"committee_requested": True, "project_id": "P1"})


def test_request_payload_disables_financial_commitment():
    payload = build_committee_request({
        "committee_requested": True, "project_id": "P1", "request_id": "R1",
        "idea": "SaaS para revisar modelos BIM"
    })
    assert payload["governance"]["financial_commitment_allowed"] is False
    assert payload["governance"]["human_decision_required"] is True
