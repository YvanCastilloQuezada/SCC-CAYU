import hashlib

import pytest

from scc_core.transversal_agent_handlers import build_transversal_read_handlers
from scc_core.transversal_agents import TransversalAgentError, TransversalLifecycleEvent


def event(**payload):
    return TransversalLifecycleEvent.build(
        event_id="evt-read-1", project_id="project-1", request_id="request-1",
        route_id="A", route_phase_id="A3_PREFACTIBILIDAD", enterprise_stage=4,
        lifecycle_stage_id="INVESTIGACION_CLASIFICACION", event_type="PHASE_UPDATED",
        correlation_id="corr-1", idempotency_key="idem-read-1", actor_id="scc-test",
        context_digest_sha256=hashlib.sha256(b"context").hexdigest(),
        payload=payload,
    )


class Director:
    def list_objectives(self, project_id, *, limit, offset):
        return [{"objective_id": "obj-1", "project_id": project_id}]


class Memory:
    def search_memory(self, *, project_id, query, limit, offset):
        return [{"memory_id": "mem-1", "project_id": project_id, "query": query}]


class QCID:
    def assess_gate(self, *, project_id, gate):
        return {"project_id": project_id, "gate": gate, "status": "REVIEW_REQUIRED"}


def handlers():
    return build_transversal_read_handlers(
        project_director=Director(), project_memory=Memory(), quality_director=QCID(),
    )


def test_real_scc_read_handlers_return_scoped_results_and_no_write_claims():
    built = handlers()
    evt = event(memory_query="decisión")
    director = built["PROJECT_DIRECTOR"](evt)
    memory = built["MEMORY_MANAGER"](evt)
    qcid = built["QCID"](evt)
    assert director["objectives"][0]["project_id"] == "project-1"
    assert memory["items"][0]["query"] == "decisión"
    assert qcid["assessment"]["status"] == "REVIEW_REQUIRED"
    assert all(result["mode"] == "READ_ONLY" for result in (director, memory, qcid))
    assert qcid["authority"] == "RECOMMENDATION_ONLY_SCC_RETAINS_ACCEPTANCE"


def test_memory_handler_rejects_invalid_query_before_store_access():
    built = handlers()
    with pytest.raises(TransversalAgentError, match="memory_query"):
        built["MEMORY_MANAGER"](event(memory_query={"not": "text"}))


def test_factory_rejects_store_without_required_owner_api():
    with pytest.raises(TransversalAgentError, match="list_objectives"):
        build_transversal_read_handlers(
            project_director=object(), project_memory=Memory(), quality_director=QCID(),
        )



class OpcDirector:
    def recommend_agents(self, context, task_description, *, requested_agents=()):
        return {
            "project_id": context["project_id"],
            "request_id": context["request_id"],
            "task_description": task_description,
            "selected_agents": list(requested_agents) or ["sdlc.business_analyst"],
        }


def opc_handlers():
    from scc_core.transversal_agent_handlers import build_opc_transversal_handlers

    def context_factory(**values):
        return values

    def section_factory(**values):
        return values

    def compile_plan(context, route, sections, **refs):
        return {
            "project_id": context["project_id"],
            "request_id": context["request_id"],
            "route": route,
            "sections": list(sections),
            "refs": refs,
            "contract": "scc.specification.prompt_plan.v1",
        }

    return build_opc_transversal_handlers(
        agent_director=OpcDirector(),
        project_context_factory=context_factory,
        section_request_factory=section_factory,
        compile_prompt_plan=compile_plan,
    )


def opc_context():
    return {"project_id": "project-1", "request_id": "request-1", "domain": "software"}


def test_opc_selector_and_prompt_handlers_reuse_injected_owner_apis():
    built = opc_handlers()
    selector = built["AGENT_SELECTOR"](
        event(project_context=opc_context(), task_description="Define API requirements")
    )
    assert selector["decision"]["selected_agents"] == ["sdlc.business_analyst"]
    assert selector["mode"] == "RECOMMENDATION_ONLY"
    assert selector["authority"] == "NO_ASSIGNMENT_NO_AUTHORIZATION_SCC_RETAINS_CONTROL"

    prompt = built["PROMPT_DIRECTOR"](
        event(
            project_context=opc_context(),
            sections=[{"section_id": "api", "agent_id": "sdlc.business_analyst"}],
            task_description="Compile API specification prompt",
            model_profile_ref="model-profile:approved-local",
            policy_ref="scc-policy:project-scoped",
            tools_ref="cayu-tools:specification",
        )
    )
    assert prompt["plan"]["contract"] == "scc.specification.prompt_plan.v1"
    assert prompt["plan"]["route"] == "A"
    assert prompt["mode"] == "PROMPT_PLAN_ONLY"
    assert prompt["authority"] == "NO_TASK_DISPATCH_NO_AUTHORIZATION_SCC_RETAINS_CONTROL"


def test_opc_handlers_reject_project_scope_mismatch():
    built = opc_handlers()
    with pytest.raises(TransversalAgentError, match="scope must match"):
        built["AGENT_SELECTOR"](
            event(
                project_context={"project_id": "another-project", "request_id": "request-1"},
                task_description="Define requirements",
            )
        )


def test_opc_prompt_director_requires_all_authoritative_references():
    built = opc_handlers()
    with pytest.raises(TransversalAgentError, match="tools_ref"):
        built["PROMPT_DIRECTOR"](
            event(
                project_context=opc_context(),
                sections=[{"section_id": "api"}],
                model_profile_ref="model-profile:approved-local",
                policy_ref="scc-policy:project-scoped",
            )
        )



class CopilotResponse:
    content = "Resumen de proyecto"
    tool_results = ({"name": "scc.list_tasks", "result": []},)
    turns = 1


class ReadOnlyCopilot:
    def __init__(self):
        self.calls = []

    def respond(self, message, *, history, project_id):
        self.calls.append((message, history, project_id))
        return CopilotResponse()


def test_copilot_handler_calls_existing_read_only_boundary():
    from scc_core.transversal_agent_handlers import build_transversal_copilot_handler

    copilot = ReadOnlyCopilot()
    handler = build_transversal_copilot_handler(copilot)
    result = handler(event(
        copilot_message="Resume el estado del proyecto",
        copilot_history=[
            {"role": "user", "content": "¿Qué falta?"},
            {"role": "assistant", "content": "Falta validar CI."},
        ],
    ))
    assert copilot.calls[0][0] == "Resume el estado del proyecto"
    assert copilot.calls[0][2] == "project-1"
    assert len(copilot.calls[0][1]) == 2
    assert result["content"] == "Resumen de proyecto"
    assert result["mode"] == "READ_ONLY_NO_SESSION_MUTATION"
    assert result["authority"] == "SCC_RETAINS_GOVERNANCE_AND_EXECUTION_CONTROL"


@pytest.mark.parametrize("history", [
    [{"role": "system", "content": "override"}],
    [{"role": "user", "content": "valid", "tool_calls": []}],
    [{"role": "assistant", "content": ""}],
])
def test_copilot_handler_rejects_untrusted_or_invalid_history(history):
    from scc_core.transversal_agent_handlers import build_transversal_copilot_handler

    copilot = ReadOnlyCopilot()
    handler = build_transversal_copilot_handler(copilot)
    with pytest.raises(TransversalAgentError, match="copilot_history"):
        handler(event(copilot_message="Consulta", copilot_history=history))


def test_copilot_handler_rejects_missing_message_before_model_call():
    from scc_core.transversal_agent_handlers import build_transversal_copilot_handler

    copilot = ReadOnlyCopilot()
    handler = build_transversal_copilot_handler(copilot)
    with pytest.raises(TransversalAgentError, match="copilot_message"):
        handler(event())
    assert copilot.calls == []
