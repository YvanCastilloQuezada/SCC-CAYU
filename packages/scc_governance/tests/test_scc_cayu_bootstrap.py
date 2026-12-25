from __future__ import annotations

from scc_core.cayu_integration import build_cayu_scc_integration
from scc_core.governed_dispatch import DenyByDefaultExecutionPolicy
from scc_core.store import SQLiteStore


def test_cayu_028_adapter_bootstrap_is_disabled_and_does_not_start_workers(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("CAYU_BASE_URL", "http://127.0.0.1:8000")
    monkeypatch.setenv("CAYU_OPERATOR_TOKEN", "test-token-not-real")
    monkeypatch.setenv("CAYU_SCC_TASK_TYPE", "scc.execute.test")

    store = SQLiteStore(tmp_path / "scc.sqlite3")
    integration = build_cayu_scc_integration(store)

    assert integration.runtime.runtime_name == "cayu"
    assert integration.runtime.transport.task_type == "scc.execute.test"
    assert integration.dispatch.execution_enabled is False
    assert isinstance(integration.dispatch.policy, DenyByDefaultExecutionPolicy)
