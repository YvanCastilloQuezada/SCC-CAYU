from opc_agents import OpportunityCommittee


class FakeInvoker:
    def __init__(self):
        self.calls = []

    def __call__(self, *, agent_id, task):
        self.calls.append((agent_id, task.get("phase", "initial")))
        if agent_id == "sdlc.red_team":
            if task.get("phase") == "cross_examination_reply":
                return {"position": "CONDITIONAL", "summary": "Respuesta al reto", "evidence": [],
                        "assumptions": ["Supuesto sujeto a validación"], "risks": [], "questions": []}
            return {"summary": "Falta validar disposición de pago",
                    "unresolved_questions": ["¿Existe demanda pagadora?"],
                    "new_risks": ["Demanda no validada"], "material_changes": []}
        if agent_id == "sdlc.committee_moderator":
            return {"recommendation": "PIVOT", "executive_summary": "Validar demanda antes de invertir.",
                    "evidence": [], "assumptions": ["Demanda por validar"],
                    "risks": ["Riesgo comercial"], "unresolved_questions": ["Entrevistar clientes"]}
        return {"position": "CONDITIONAL", "summary": f"Análisis de {agent_id}",
                "evidence": [], "assumptions": [], "risks": [], "questions": []}


def test_committee_runs_independent_analysis_debate_and_synthesis():
    invoker = FakeInvoker()
    result = OpportunityCommittee(invoker, max_rounds=2).run(
        project_id="P-1", request_id="R-1", idea="SaaS BIM para arquitectura"
    )
    assert result.recommendation == "PIVOT"
    assert result.human_decision_required is True
    assert len(result.round_summaries) == 2
    assert any(phase == "cross_examination_reply" for _, phase in invoker.calls)
    assert len(result.digest_sha256) == 64


def test_committee_rejects_unbounded_debate():
    invoker = FakeInvoker()
    try:
        OpportunityCommittee(invoker, max_rounds=3)
    except ValueError:
        return
    raise AssertionError("max_rounds above two must be rejected")



def test_malformed_model_fields_are_normalized_not_split_into_characters():
    invoker = FakeInvoker()

    def malformed(*, agent_id, task):
        if agent_id == "sdlc.red_team":
            return {
                "summary": "Malformed arrays",
                "unresolved_questions": "not-a-list",
                "new_risks": {"not": "a list"},
                "material_changes": None,
            }
        if agent_id == "sdlc.committee_moderator":
            return {
                "recommendation": "GO",
                "executive_summary": "Test",
                "evidence": ["not-an-object"],
                "assumptions": "should-not-be-split",
                "risks": {"unexpected": "mapping"},
                "unresolved_questions": None,
            }
        return {
            "position": "CONDITIONAL",
            "summary": "Malformed agent arrays",
            "evidence": ["not-an-object", {"source": "valid-shape"}],
            "assumptions": "abc",
            "risks": {"unexpected": "mapping"},
            "questions": None,
            "dissent_from": "other-agent",
        }

    result = OpportunityCommittee(malformed, max_rounds=1).run(
        project_id="P-2", request_id="R-2", idea="SaaS BIM para arquitectura"
    )
    assert result.recommendation == "PIVOT"
    assert result.assumptions == []
    assert result.risks == []
    assert result.unresolved_questions == []
    for opinion in result.opinions:
        assert all(isinstance(item, dict) for item in opinion["evidence"])
        assert all(isinstance(item, str) for item in opinion["assumptions"])
        assert all(isinstance(item, str) for item in opinion["risks"])


def test_committee_downgrades_go_when_evidence_is_missing():
    def invoker(*, agent_id, task):
        if agent_id == "sdlc.red_team":
            return {"summary": "No challenge", "unresolved_questions": [], "new_risks": [], "material_changes": []}
        if agent_id == "sdlc.committee_moderator":
            return {"recommendation": "GO", "executive_summary": "Insufficient basis",
                    "evidence": [], "assumptions": [], "risks": [], "unresolved_questions": []}
        return {"position": "CONDITIONAL", "summary": "Review", "evidence": [],
                "assumptions": [], "risks": [], "questions": []}

    result = OpportunityCommittee(invoker, max_rounds=1).run(
        project_id="P-3", request_id="R-3", idea="Nueva plataforma de software"
    )
    assert result.recommendation == "PIVOT"



def test_go_is_downgraded_when_red_team_fails():
    def invoker(*, agent_id, task):
        if agent_id == "sdlc.red_team":
            raise RuntimeError("red team unavailable")
        if agent_id == "sdlc.committee_moderator":
            return {"recommendation": "GO", "executive_summary": "Go",
                    "evidence": [{"claim": "Evidence", "source_ref": "ref"}],
                    "assumptions": [], "risks": [], "unresolved_questions": []}
        return {"position": "SUPPORT", "summary": "Independent analysis",
                "evidence": [{"claim": "Evidence", "source_ref": "ref"}],
                "assumptions": [], "risks": [], "questions": []}

    result = OpportunityCommittee(invoker, max_rounds=1).run(
        project_id="P-4", request_id="R-4", idea="SaaS de gestión"
    )
    assert result.recommendation == "PIVOT"
    assert result.round_summaries[0]["red_team_completed"] is False


def test_red_team_is_not_counted_as_initial_analyst():
    invoker = FakeInvoker()
    OpportunityCommittee(invoker, max_rounds=1).run(
        project_id="P-5", request_id="R-5", idea="SaaS BIM"
    )
    initial_agents = [agent for agent, phase in invoker.calls if phase == "initial"]
    assert "sdlc.red_team" not in initial_agents
    assert "sdlc.committee_moderator" not in initial_agents
    assert len([agent for agent in initial_agents if agent.startswith("sdlc.")]) >= 5



def test_red_team_unresolved_questions_cannot_be_overridden_by_moderator_go():
    def invoker(*, agent_id, task):
        if agent_id == "sdlc.red_team":
            if task.get("phase") == "cross_examination_reply":
                return {"position": "SUPPORT", "summary": "Reviewed challenge",
                        "evidence": [], "assumptions": [], "risks": [], "questions": []}
            return {"summary": "Critical assumption remains unverified",
                    "unresolved_questions": ["Is there independently verified demand?"],
                    "new_risks": ["Demand evidence is absent"], "material_changes": []}
        if agent_id == "sdlc.committee_moderator":
            return {"recommendation": "GO", "executive_summary": "Moderator recommends GO",
                    "evidence": [{"claim": "Evidence", "source_ref": "ref"}],
                    "assumptions": [], "risks": [], "unresolved_questions": []}
        return {"position": "SUPPORT", "summary": "Independent analysis",
                "evidence": [{"claim": "Evidence", "source_ref": "ref"}],
                "assumptions": [], "risks": [], "questions": []}

    result = OpportunityCommittee(invoker, max_rounds=1).run(
        project_id="P-6", request_id="R-6", idea="SaaS de gestión"
    )
    assert result.recommendation == "PIVOT"
    assert "Is there independently verified demand?" in result.unresolved_questions
    assert "Demand evidence is absent" in result.risks


def test_empty_right_of_reply_does_not_satisfy_committee_quorum():
    def invoker(*, agent_id, task):
        if agent_id == "sdlc.red_team":
            if task.get("phase") == "cross_examination_reply":
                return {"position": "SUPPORT", "summary": "",
                        "evidence": [], "assumptions": [], "risks": [], "questions": []}
            return {"summary": "Challenge completed", "unresolved_questions": [],
                    "new_risks": [], "material_changes": []}
        if agent_id == "sdlc.committee_moderator":
            return {"recommendation": "GO", "executive_summary": "GO",
                    "evidence": [{"claim": "Evidence", "source_ref": "ref"}],
                    "assumptions": [], "risks": [], "unresolved_questions": []}
        return {"position": "SUPPORT", "summary": "Independent analysis",
                "evidence": [{"claim": "Evidence", "source_ref": "ref"}],
                "assumptions": [], "risks": [], "questions": []}

    result = OpportunityCommittee(invoker, max_rounds=1).run(
        project_id="P-7", request_id="R-7", idea="SaaS de gestión"
    )
    assert result.recommendation == "PIVOT"
    assert result.round_summaries[0]["replies_completed"] < result.round_summaries[0]["replies_required"]
