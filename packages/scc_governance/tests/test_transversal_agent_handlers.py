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
