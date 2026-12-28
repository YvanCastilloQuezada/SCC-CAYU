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
