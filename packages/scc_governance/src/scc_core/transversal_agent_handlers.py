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
from .transversal_agents import (
    TransversalAgentCoordinator, TransversalAgentError,
    TransversalAgentEventStore, TransversalLifecycleEvent,
)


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




def build_transversal_copilot_handler(copilot: Any) -> Callable[[TransversalLifecycleEvent], dict[str, Any]]:
    """Adapt SCC Copilot's existing read-only respond() boundary to lifecycle events.

    The event store persists the result. This adapter does not create or mutate
    principal-owned Copilot sessions and cannot grant execution authority.
    """
    if not callable(getattr(copilot, "respond", None)):
        raise TransversalAgentError("copilot must implement respond()")

    def handle(event: TransversalLifecycleEvent) -> dict[str, Any]:
        from .copilot import CopilotMessage

        message = event.payload.get("copilot_message")
        if not isinstance(message, str) or not message.strip() or len(message) > 12000:
            raise TransversalAgentError(
                "payload.copilot_message must contain 1..12000 characters"
            )
        raw_history = event.payload.get("copilot_history", [])
        if not isinstance(raw_history, list) or len(raw_history) > 20:
            raise TransversalAgentError("payload.copilot_history must be an array of at most 20 messages")
        history = []
        for index, item in enumerate(raw_history):
            if not isinstance(item, dict) or set(item) - {"role", "content"}:
                raise TransversalAgentError(
                    f"payload.copilot_history[{index}] must contain only role and content"
                )
            role, text = item.get("role"), item.get("content")
            if role not in {"user", "assistant"} or not isinstance(text, str) or not text.strip():
                raise TransversalAgentError(
                    f"payload.copilot_history[{index}] has an invalid role or content"
                )
            history.append(CopilotMessage(role, text))
        try:
            response = copilot.respond(
                message, history=tuple(history), project_id=event.project_id,
            )
        except Exception as exc:
            # Provider errors may contain prompts, credentials or retrieved data.
            # Preserve the failure class without copying provider text into durable delivery records.
            raise TransversalAgentError(
                f"SCC Copilot response failed: {type(exc).__name__}"
            ) from None
        return {
            "contract": "scc.transversal.copilot.read_only_response.v1",
            "project_id": event.project_id,
            "request_id": event.request_id,
            "content": getattr(response, "content", ""),
            "tool_results": _plain(getattr(response, "tool_results", ())),
            "turns": getattr(response, "turns", 0),
            "mode": "READ_ONLY_NO_SESSION_MUTATION",
            "authority": "SCC_RETAINS_GOVERNANCE_AND_EXECUTION_CONTROL",
        }

    return handle

def build_opc_transversal_handlers(
    *,
    agent_director: Any,
    project_context_factory: Callable[..., Any],
    section_request_factory: Callable[..., Any],
    compile_prompt_plan: Callable[..., Any],
) -> dict[str, Callable[[TransversalLifecycleEvent], dict[str, Any]]]:
    """Adapt the existing OPC Agent Director and prompt planner without importing OPC in SCC.

    OPC types and compiler are injected by the composition root. This keeps the
    governance package free of a runtime dependency on the OPC package while
    ensuring the handlers call the canonical OPC implementation.
    """
    required_callables = {
        "project_context_factory": project_context_factory,
        "section_request_factory": section_request_factory,
        "compile_prompt_plan": compile_prompt_plan,
    }
    for name, value in required_callables.items():
        if not callable(value):
            raise TransversalAgentError(f"{name} must be callable")
    if not callable(getattr(agent_director, "recommend_agents", None)):
        raise TransversalAgentError("agent_director must implement recommend_agents()")

    def project_context(event: TransversalLifecycleEvent) -> Any:
        raw = event.payload.get("project_context")
        if not isinstance(raw, dict):
            raise TransversalAgentError("payload.project_context must be an object")
        supplied_project = raw.get("project_id")
        supplied_request = raw.get("request_id")
        if supplied_project != event.project_id or supplied_request != event.request_id:
            raise TransversalAgentError(
                "payload.project_context scope must match event project_id and request_id"
            )
        try:
            return project_context_factory(**raw)
        except (TypeError, ValueError) as exc:
            raise TransversalAgentError(
                f"payload.project_context does not satisfy the OPC ProjectContext contract: {exc}"
            ) from exc

    def agent_selector_handler(event: TransversalLifecycleEvent) -> dict[str, Any]:
        context = project_context(event)
        task_description = event.payload.get("task_description")
        if not isinstance(task_description, str) or not task_description.strip():
            raise TransversalAgentError("payload.task_description must be non-empty text")
        requested = event.payload.get("requested_agents", ())
        if not isinstance(requested, (list, tuple)) or any(
            not isinstance(item, str) or not item.strip() for item in requested
        ):
            raise TransversalAgentError("payload.requested_agents must be a collection of agent IDs")
        try:
            decision = agent_director.recommend_agents(
                context, task_description, requested_agents=requested,
            )
        except Exception as exc:
            raise TransversalAgentError(
                f"OPC Agent Director recommendation failed: {type(exc).__name__}"
            ) from None
        return {
            "contract": "scc.transversal.agent_selector.opc_recommendation.v1",
            "project_id": event.project_id,
            "request_id": event.request_id,
            "route_id": event.route_id,
            "decision": _plain(decision),
            "mode": "RECOMMENDATION_ONLY",
            "authority": "NO_ASSIGNMENT_NO_AUTHORIZATION_SCC_RETAINS_CONTROL",
        }

    def prompt_director_handler(event: TransversalLifecycleEvent) -> dict[str, Any]:
        context = project_context(event)
        raw_sections = event.payload.get("sections")
        if not isinstance(raw_sections, list) or not raw_sections:
            raise TransversalAgentError("payload.sections must be a non-empty array")
        sections = []
        for index, raw in enumerate(raw_sections):
            if not isinstance(raw, dict):
                raise TransversalAgentError(f"payload.sections[{index}] must be an object")
            try:
                sections.append(section_request_factory(**raw))
            except (TypeError, ValueError) as exc:
                raise TransversalAgentError(
                    f"payload.sections[{index}] does not satisfy the OPC section contract: {exc}"
                ) from exc

        refs = {}
        for name in ("model_profile_ref", "policy_ref", "tools_ref"):
            value = event.payload.get(name)
            if not isinstance(value, str) or not value.strip():
                raise TransversalAgentError(f"payload.{name} must be a non-empty reference")
            refs[name] = value.strip()
        task_description = event.payload.get("task_description")
        if not isinstance(task_description, str) or not task_description.strip():
            raise TransversalAgentError("payload.task_description must be non-empty text")
        try:
            plan = compile_prompt_plan(
                context, event.route_id, tuple(sections),
                model_profile_ref=refs["model_profile_ref"],
                policy_ref=refs["policy_ref"],
                tools_ref=refs["tools_ref"],
                task_description=task_description.strip(),
                director=agent_director,
            )
        except Exception as exc:
            raise TransversalAgentError(
                f"OPC specification prompt compilation failed: {type(exc).__name__}"
            ) from None
        return {
            "contract": "scc.transversal.prompt_director.opc_plan.v1",
            "project_id": event.project_id,
            "request_id": event.request_id,
            "route_id": event.route_id,
            "plan": _plain(plan),
            "mode": "PROMPT_PLAN_ONLY",
            "authority": "NO_TASK_DISPATCH_NO_AUTHORIZATION_SCC_RETAINS_CONTROL",
        }

    return {
        "AGENT_SELECTOR": agent_selector_handler,
        "PROMPT_DIRECTOR": prompt_director_handler,
    }

def build_transversal_coordinator(
    database: str, *, opc_handlers: dict[str, Callable] | None = None,
    copilot_handler: Callable | None = None,
):
    """Compose the durable coordinator with SCC read adapters and injected OPC/Copilot owners.

    Roles without an injected owner handler remain explicitly FAILED; they are never
    reported as successful or executed through a substitute implementation.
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
    if opc_handlers is not None:
        if set(opc_handlers) != {"AGENT_SELECTOR", "PROMPT_DIRECTOR"}:
            raise TransversalAgentError(
                "opc_handlers must provide exactly AGENT_SELECTOR and PROMPT_DIRECTOR"
            )
        handlers.update(opc_handlers)
    if copilot_handler is not None:
        if not callable(copilot_handler):
            raise TransversalAgentError("copilot_handler must be callable")
        handlers["COPILOT"] = copilot_handler
    return TransversalAgentCoordinator(event_store, handlers)
