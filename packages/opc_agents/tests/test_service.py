from opc_agents import maybe_enqueue_committee, handle_committee_task


def test_cayu_enqueues_only_when_triggered():
    calls = []
    def enqueue_task(*, task_type, payload):
        calls.append((task_type, payload))
        return "TASK-42"

    ignored = maybe_enqueue_committee({"intent": "general_question"}, enqueue_task)
    assert ignored["enqueued"] is False
    assert calls == []

    queued = maybe_enqueue_committee({
        "committee_requested": True, "project_id": "P1", "request_id": "R1",
        "idea": "SaaS BIM for architecture"
    }, enqueue_task)
    assert queued["enqueued"] is True
    assert queued["task"] == "TASK-42"
    assert calls[0][0] == "scc.opportunity.review"


def test_cayu_task_handler_returns_decision_dossier():
    def fake_invoke(*, agent_id, task):
        if agent_id == "sdlc.red_team":
            return {"summary": "Need evidence", "unresolved_questions": [], "new_risks": [], "material_changes": []}
        if agent_id == "sdlc.committee_moderator":
            return {"recommendation": "NO_GO", "executive_summary": "No validated demand.",
                    "evidence": [], "assumptions": [], "risks": ["Demand"], "unresolved_questions": []}
        return {"position": "OPPOSE", "summary": "Insufficient evidence",
                "evidence": [], "assumptions": [], "risks": [], "questions": []}

    result = handle_committee_task({
        "project_id": "P1", "request_id": "R1", "idea": "SaaS BIM"
    }, fake_invoke)
    assert result["recommendation"] == "NO_GO"
    assert result["human_decision_required"] is True
    assert len(result["digest_sha256"]) == 64
