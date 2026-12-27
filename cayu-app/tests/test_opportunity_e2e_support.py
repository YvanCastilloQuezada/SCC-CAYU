from __future__ import annotations

from types import SimpleNamespace

from e2e_support.runtime import _CrossProcessScriptedProvider, _structured_result


def _request(text: str):
    return SimpleNamespace(
        messages=[
            SimpleNamespace(
                role=SimpleNamespace(value="user"),
                content=[SimpleNamespace(text=text)],
            )
        ]
    )


def test_deterministic_provider_returns_schema_shaped_opinion():
    result = _structured_result(_request("disciplina: estrategia, alineación y oportunidad"))
    assert result["position"] == "CONDITIONAL"
    assert result["evidence"][0]["source_ref"] == "e2e:request"


def test_deterministic_provider_selects_red_team_integrator_and_reviewer():
    red_team = _structured_result(_request("refuta independientemente los dictámenes"))
    integrator = _structured_result(_request("consolida sin alterar los dictámenes"))
    reviewer = _structured_result(_request(
        "Audita de forma independiente la coherencia del expediente, la "
        "trazabilidad de afirmaciones a evidencias, cobertura de requisitos "
        "y pruebas, riesgos y contradicciones. Devuelve approved=false "
        "si existe cualquier issue critical o important."
    ))

    assert set(red_team) == {
        "summary", "objections", "unresolved_questions", "risks", "affected_opinions"
    }
    assert integrator["recommendation"] == "PIVOT"
    assert reviewer == {"approved": True, "issues": [], "suggestions": []}


def test_provider_emits_structured_output_and_measured_usage():
    events = tuple(_CrossProcessScriptedProvider._respond(_request("independent quality review")))

    assert len(events) == 2
    assert events[0].type.value == "tool_call"
    assert events[0].payload["arguments"]["output"] == {
        "approved": True, "issues": [], "suggestions": []
    }
    usage = events[1].payload["usage"]
    assert usage == {"input_tokens": 32, "output_tokens": 16, "total_tokens": 48}


def test_provider_execution_identity_is_stable_across_instances():
    first = _CrossProcessScriptedProvider().execution_profile_identity
    second = _CrossProcessScriptedProvider().execution_profile_identity

    assert first == second
    assert first.name == "scc_cayu.e2e.scripted_provider"


def test_provider_recognizes_actual_reviewer_prompt_without_role_label():
    prompt = (
        "Audita de forma independiente la coherencia del expediente, la "
        "trazabilidad de afirmaciones a evidencias, cobertura de requisitos "
        "y pruebas, riesgos y contradicciones. Devuelve approved=false "
        "si existe cualquier issue critical o important."
    )
    result = _structured_result(_request(prompt))
    assert result == {"approved": True, "issues": [], "suggestions": []}
