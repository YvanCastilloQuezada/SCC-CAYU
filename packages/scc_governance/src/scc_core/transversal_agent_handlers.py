"""Read-only adapters from transversal lifecycle events to SCC-owned stores.

These handlers expose real project state without creating objectives, memories,
QCID assessments, assignments, authorizations, or execution side effects.
"""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any, Callable

from .project_director import ProjectDirectorStore
from .project_memory import ProjectMemoryStore
from .quality_director import QualityDirectorStore
from .transversal_agents import (\n    TransversalAgentCoordinator, TransversalAgentError,\n    TransversalAgentEventStore, TransversalLifecycleEvent,\n)


def _plain(value: Any) -> Any:
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, (tuple, list)):
        return [_plain(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _plain(item) for key, item in value.items()}
    return value


def build_transversal_read_handlers(
    *,
    project_director: ProjectDirectorStore,
    project_memory: ProjectMemoryStore,
    quality_director: QualityDirectorStore,
) -> dict[str, Callable[[TransversalLifecycleEvent], dict[str, Any]]]:
    """Build real read-only handlers for the three SCC stores already implemented.

    The remaining roles are intentionally omitted until their owning capabilities
    expose a supported adapter contract. Missing roles stay FAILED in the event
    store; they are never represented as successful no-op handlers.
    """
    for name, store in (
        ("project_director", project_director),
        ("project_memory", project_memory),
        ("quality_director", quality_director),
    ):
        required = {
            "project_director": "list_objectives",
            "project_memory": "search_memory",
            "quality_director": "assess_gate",
        }[name]
        if not callable(getattr(store, required, None)):
            raise TransversalAgentError(f"{name} store must implement {required}()")

    def project_director_handler(event: TransversalLifecycleEvent) -> dict[str, Any]:
        objectives = project_director.list_objectives(event.project_id, limit=100, offset=0)
        return {
            "contract": "scc.transversal.project_director.read.v1",
            "project_id": event.project_id,
            "route_id": event.route_id,
            "enterprise_stage": event.enterprise_stage,
            "objectives": _plain(objectives),
            "count": len(objectives),
            "mode": "READ_ONLY",
        }

    def memory_manager_handler(event: TransversalLifecycleEvent) -> dict[str, Any]:
        query = event.payload.get("memory_query")
        if query is not None and (not isinstance(query, str) or len(query) > 500):
            raise TransversalAgentError("payload.memory_query must be text up to 500 characters")
        items = project_memory.search_memory(
            project_id=event.project_id, query=query, limit=20, offset=0,
        )
        return {
            "contract": "scc.transversal.memory_manager.read.v1",
            "project_id": event.project_id,
            "query": query,
            "items": _plain(items),
            "count": len(items),
            "mode": "READ_ONLY",
        }

    def qcid_handler(event: TransversalLifecycleEvent) -> dict[str, Any]:
        assessment = quality_director.assess_gate(
            project_id=event.project_id, gate=event.lifecycle_stage_id,
        )
        return {
            "contract": "scc.transversal.qcid.gate_read.v1",
            "project_id": event.project_id,
            "lifecycle_stage_id": event.lifecycle_stage_id,
            "assessment": _plain(assessment),
            "mode": "READ_ONLY",
            "authority": "RECOMMENDATION_ONLY_SCC_RETAINS_ACCEPTANCE",
        }

    return {
        "PROJECT_DIRECTOR": project_director_handler,
        "MEMORY_MANAGER": memory_manager_handler,
        "QCID": qcid_handler,
    }


def build_transversal_coordinator(database: str):
    """Compose the durable coordinator with the three available owner adapters.

    COPILOT, AGENT_SELECTOR and PROMPT_DIRECTOR remain unregistered and therefore
    visibly FAILED until their owning APIs provide explicit integration contracts.
    """
    director = ProjectDirectorStore(database)
    memory = ProjectMemoryStore(database)
    qcid = QualityDirectorStore(database)
    event_store = TransversalAgentEventStore(database)
    handlers = build_transversal_read_handlers(
        project_director=director,
        project_memory=memory,
        quality_director=qcid,
    )
    return TransversalAgentCoordinator(event_store, handlers)
