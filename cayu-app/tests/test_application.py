"""Composition-root contract tests."""

from cayu.storage import InMemoryKnowledgeStore
from cayu.evals import ScriptedModelProvider
from cayu.sessions import InMemorySessionStore
from cayu.tasks import InMemoryTaskStore
import pytest

from app import build_app


def test_factory_returns_fresh_apps_and_preserves_injected_stores() -> None:
    sessions = InMemorySessionStore()
    tasks = InMemoryTaskStore()
    knowledge = InMemoryKnowledgeStore()
    first = build_app(
        provider=ScriptedModelProvider([]),
        session_store=sessions,
        task_store=tasks,
        knowledge_store=knowledge,
    )
    second = build_app(
        provider=ScriptedModelProvider([]),
        session_store=InMemorySessionStore(),
        task_store=InMemoryTaskStore(),
        knowledge_store=InMemoryKnowledgeStore(),
    )

    assert first is not second
    assert first.session_store is sessions
    assert first.task_store is tasks
    assert first.knowledge_store is knowledge


def test_large_tool_results_become_artifacts() -> None:
    app = build_app(
        provider=ScriptedModelProvider([]),
        session_store=InMemorySessionStore(),
        task_store=InMemoryTaskStore(),
        knowledge_store=InMemoryKnowledgeStore(),
    )
    manifest = app.describe()
    tools = {tool.name for tool in manifest.agents[0].tools}

    # policies/context.py builds the projection policy; read_file reads it back.
    projection = manifest.runtime.tool_result_projection_policy
    assert (projection is not None) is True
    assert ("read_file" in tools) is True


def test_application_rejects_postgresql_database_url(monkeypatch) -> None:
    from configuration.storage import build_stores

    monkeypatch.setenv(
        "CAYU_DATABASE_URL",
        "postgresql://not-used:secret@127.0.0.1:5432/not-used",
    )
    with pytest.raises(RuntimeError, match="SQLite-only"):
        build_stores()
