from __future__ import annotations

from unittest.mock import patch

from scc_core.model_gateway_config import ModelGatewayConfig
from scc_core.transversal_agents import AGENT_ROLES, TransversalAgentCoordinator

from opc_agents.transversal_runtime import build_transversal_coordinator_for_database


class FakeModel:
    def check_model_available(self):
        return None

    def complete(self, *, messages, tools):
        from scc_core.copilot import ModelTurn
        return ModelTurn(content="Read-only Copilot response")


def test_canonical_runtime_composes_six_real_handlers_on_one_scc_database(tmp_path):
    database = tmp_path / "scc.sqlite3"
    config = ModelGatewayConfig(
        base_url="http://model.invalid/v1",
        model="test-model",
    )
    with patch.object(ModelGatewayConfig, "from_env", return_value=config):
        with patch.object(ModelGatewayConfig, "build_model", return_value=FakeModel()):
            coordinator = build_transversal_coordinator_for_database(database)

    assert isinstance(coordinator, TransversalAgentCoordinator)
    assert set(coordinator.handlers) == set(AGENT_ROLES)
    assert all(callable(handler) for handler in coordinator.handlers.values())
    assert coordinator.store.database == str(database)


def test_six_handlers_process_one_persisted_event_through_independent_worker(tmp_path):
    import hashlib

    from scc_core.store import SQLiteStore
    from scc_core.transversal_agent_worker import TransversalAgentWorker
    from scc_core.transversal_agents import TransversalLifecycleEvent

    database = tmp_path / "scc.sqlite3"
    config = ModelGatewayConfig(
        base_url="http://model.invalid/v1",
        model="test-model",
    )
    with patch.object(ModelGatewayConfig, "from_env", return_value=config):
        with patch.object(ModelGatewayConfig, "build_model", return_value=FakeModel()):
            coordinator = build_transversal_coordinator_for_database(database)

    project = SQLiteStore(database).create_project("Transversal runtime integration")
    event = TransversalLifecycleEvent.build(
        event_id="evt-six-agent-runtime",
        project_id=project.project_id,
        request_id="request-runtime",
        route_id="A",
        route_phase_id="A4_FACTIBILIDAD",
        enterprise_stage=4,
        lifecycle_stage_id="INVESTIGACION_CLASIFICACION",
        event_type="PHASE_UPDATED",
        correlation_id="request-runtime",
        idempotency_key="runtime-six-agent-once",
        actor_id="scc-test",
        context_digest_sha256=hashlib.sha256(b"runtime-context").hexdigest(),
        payload={
            "memory_query": "requirements",
            "copilot_message": "Summarize this project's current evidence",
            "project_context": {
                "project_id": project.project_id,
                "request_id": "request-runtime",
                "domain": "software",
                "software_kind": "web application",
                "product_typology": "management platform",
                "industry": "technology",
                "jurisdiction": "PE",
                "project_phase": "DISCOVERY",
                "objectives": ["define a governed software specification"],
            },
            "task_description": "Prepare the initial software requirements",
            "requested_agents": ["sdlc.software_engineer"],
            "sections": [{
                "agent_id": "sdlc.software_engineer",
                "priorities": ["traceable requirements"],
                "mandatory_requirements": ["preserve SCC approval boundary"],
                "exclusions": ["no execution or deployment"],
                "deliverables": ["requirements specification"],
                "acceptance_criteria": ["requirements have evidence and acceptance criteria"],
                "source_refs": ["scc:request-runtime"],
            }],
            "model_profile_ref": "model-profile:test-local",
            "policy_ref": "scc-policy:project-runtime",
            "tools_ref": "cayu-tools:read-only",
        },
    )
    coordinator.enqueue(event)
    worker = TransversalAgentWorker(coordinator, worker_id="integration-worker")
    batch = worker.run_once()

    assert batch.scanned == 1
    deliveries = coordinator.store.list_deliveries(event.event_id)
    assert batch.completed == 6, [(item.agent_role, item.state, item.error) for item in deliveries]
    assert {item.agent_role for item in deliveries} == set(AGENT_ROLES)
    assert all(item.state == "SUCCEEDED" for item in deliveries)
    assert all(item.output for item in deliveries)
