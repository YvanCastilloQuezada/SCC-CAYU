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
                "evidence": ["not-an-object", {"source": "valid-shape"}],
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
