"""Trusted, digest-bound SCC lifecycle context assembly.

This module composes existing project, plan, task, project-memory and Copilot
records. It does not create memory, approve work, select agents or dispatch tasks.
The principal identifier must come from the authenticated server-side identity
resolver, never from a model-generated prompt or request body.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from dataclasses import asdict, dataclass
from typing import Any

from .copilot_memory import CopilotMemoryStore
from .errors import ValidationError
from .project_director import ProjectDirectorStore
from .project_memory import ProjectMemoryStore
from .store import SQLiteStore
from .lifecycle_stages import LIFECYCLE_STAGE_IDS, require_lifecycle_stage_id


class LifecycleContextError(ValueError):
    """Raised when authoritative lifecycle context is incomplete or inconsistent."""


@dataclass(frozen=True, slots=True)
class AssembledLifecycleContext:
    schema_version: int
    principal_id: str
    request_id: str
    stage_id: str
    project: dict[str, Any]
    objective: dict[str, Any]
    plan_revision: dict[str, Any]
    plan_tasks: tuple[dict[str, Any], ...]
    current_task: dict[str, Any]
    project_memory: tuple[dict[str, Any], ...]
    copilot_session_id: str | None
    copilot_history: tuple[dict[str, str], ...]
    context_digest: str
    route_id: str | None = None
    route_phase_id: str | None = None
    enterprise_stage: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LifecycleContextAssembler:
    """Resolve one consistent project context from canonical SCC stores."""

    SCHEMA_VERSION = 1

    def __init__(
        self,
        *,
        core: SQLiteStore,
        director: ProjectDirectorStore,
        project_memory: ProjectMemoryStore,
        copilot_memory: CopilotMemoryStore,
    ) -> None:
        self.core = core
        self.director = director
        self.project_memory = project_memory
        self.copilot_memory = copilot_memory

    @staticmethod
    def _required(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise LifecycleContextError(f"{field} must be a non-empty string")
        return value.strip()

    @staticmethod
    def _digest(value: dict[str, Any]) -> str:
        encoded = json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    @staticmethod
    def resolve_preparation_route(
        database: str | Path, *, project_id: str, request_id: str
    ) -> dict[str, Any]:
        """Read and digest-verify the immutable OPC project-intake route.

        This is a read-only SCC boundary adapter. It does not import OPC or
        infer progression from the phase catalog.
        """
        project = LifecycleContextAssembler._required(project_id, "project_id")
        request = LifecycleContextAssembler._required(request_id, "request_id")
        db_path = Path(database).expanduser().resolve()
        if not db_path.is_file():
            raise LifecycleContextError("canonical project-intake database is unavailable")
        with closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(
                """SELECT lifecycle_route,status,content_json,content_digest_sha256
                   FROM scc_project_intakes WHERE project_id=? AND request_id=?""",
                (project, request),
            ).fetchall()
        if len(rows) != 1:
            raise LifecycleContextError("exactly one persisted project intake is required for route resolution")
        row = rows[0]
        try:
            content = json.loads(row["content_json"])
        except (TypeError, json.JSONDecodeError):
            raise LifecycleContextError("persisted project intake is malformed") from None
        digest = hashlib.sha256(json.dumps(
            content, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")).hexdigest()
        if digest != row["content_digest_sha256"]:
            raise LifecycleContextError("persisted project intake digest is invalid")
        route = row["lifecycle_route"]
        if (
            row["status"] != "ROUTE_SELECTED" or route not in {"A", "B", "C"}
            or content.get("status") != row["status"]
            or content.get("lifecycle_route") != route
        ):
            raise LifecycleContextError("project intake has no consistent selected A/B/C route")
        phase_by_route = {
            "A": "ESPECIFICACION_LINEA_BASE",
            "B": "ARQUITECTURA_PLAN_OBJETIVO",
            "C": "DESIGN_PACKAGE_BASELINE_INTEGRADA",
        }
        phase = phase_by_route[route]
        phases = content.get("lifecycle_phases")
        if not isinstance(phases, list) or phase not in phases:
            raise LifecycleContextError("selected route catalog does not contain its stage-8 preparation phase")
        if content.get("project_id") != project or content.get("request_id") != request:
            raise LifecycleContextError("persisted project intake identity does not match requested scope")
        return {"route_id": route, "route_phase_id": phase, "enterprise_stage": 8}

    def assemble(
        self,
        *,
        principal_id: str,
        request_id: str,
        stage_id: str,
        project_id: str,
        objective_id: str,
        plan_id: str,
        task_id: str,
        copilot_session_id: str | None = None,
        memory_query: str | None = None,
        memory_limit: int = 20,
        route_context: dict[str, Any] | None = None,
    ) -> AssembledLifecycleContext:
        # principal_id is a trusted identity supplied by the API/authentication
        # boundary. It is not inferred from Copilot content.
        principal = self._required(principal_id, "principal_id")
        request = self._required(request_id, "request_id")
        project_key = self._required(project_id, "project_id")
        objective_key = self._required(objective_id, "objective_id")
        plan_key = self._required(plan_id, "plan_id")
        task_key = self._required(task_id, "task_id")
        stage = self._required(stage_id, "stage_id")
        try:
            require_lifecycle_stage_id(stage, "stage_id")
        except ValidationError as exc:
            raise LifecycleContextError("stage_id is not one of the nine canonical lifecycle stages") from exc
        route_id = route_phase_id = None
        enterprise_stage = None
        if route_context is not None:
            if not isinstance(route_context, dict) or set(route_context) != {
                "route_id", "route_phase_id", "enterprise_stage"
            }:
                raise LifecycleContextError("route_context must contain exactly route_id, route_phase_id and enterprise_stage")
            route_id = route_context["route_id"]
            route_phase_id = route_context["route_phase_id"]
            enterprise_stage = route_context["enterprise_stage"]
            expected_phases = {
                "A": "ESPECIFICACION_LINEA_BASE",
                "B": "ARQUITECTURA_PLAN_OBJETIVO",
                "C": "DESIGN_PACKAGE_BASELINE_INTEGRADA",
            }
            if (
                not isinstance(route_id, str)
                or not isinstance(route_phase_id, str)
                or isinstance(enterprise_stage, bool)
                or not isinstance(enterprise_stage, int)
                or route_id not in expected_phases
                or route_phase_id != expected_phases[route_id]
                or enterprise_stage != 8
            ):
                raise LifecycleContextError("route_context does not match the canonical stage-8 preparation mapping")
        if isinstance(memory_limit, bool) or not isinstance(memory_limit, int) or not 1 <= memory_limit <= 100:
            raise LifecycleContextError("memory_limit must be between 1 and 100")
        if memory_query is not None and (
            not isinstance(memory_query, str) or len(memory_query) > 500
        ):
            raise LifecycleContextError("memory_query must be a string of at most 500 characters")

        try:
            project = self.core.get_project(project_key)
            objective = self.director.get_objective(objective_key)
            plan = self.director.get_plan_revision(plan_key)
            task = self.core.get_task(task_key)
            planned_tasks = self.director.get_plan_tasks(plan_key)
        except Exception as exc:
            raise LifecycleContextError(f"authoritative SCC context could not be resolved: {exc}") from exc

        if project.status != "ACTIVE":
            raise LifecycleContextError("project is not active")
        if objective.status != "ACTIVE":
            raise LifecycleContextError("Project Director objective is not active")
        if objective.project_id != project_key or plan.project_id != project_key:
            raise LifecycleContextError("project, objective and plan revision must share project_id")
        if plan.objective_id != objective_key:
            raise LifecycleContextError("plan revision does not belong to the supplied objective")
        if plan.status != "PUBLISHED":
            raise LifecycleContextError("only an immutable PUBLISHED plan revision can enter preparation")
        if task.project_id != project_key:
            raise LifecycleContextError("current task does not belong to the supplied project")

        task_ids = {item.task_id for item in planned_tasks}
        if task_key not in task_ids:
            raise LifecycleContextError("current task is not a member of the exact published plan revision")

        session_id: str | None = None
        history: tuple[dict[str, str], ...] = ()
        if copilot_session_id is not None:
            session_id = self._required(copilot_session_id, "copilot_session_id")
            try:
                session = self.copilot_memory.get_session(
                    session_id=session_id, principal_id=principal,
                )
                if session.status != "ACTIVE":
                    raise LifecycleContextError("Copilot session is not active")
                if session.project_id != project_key:
                    raise LifecycleContextError("Copilot session is not bound to the supplied project")
                messages = self.copilot_memory.get_history(
                    session_id=session_id, principal_id=principal,
                )
                history = tuple(
                    {"role": item.role, "content": item.content}
                    for item in messages
                )
            except LifecycleContextError:
                raise
            except Exception as exc:
                raise LifecycleContextError(
                    "Copilot session is unavailable to this authenticated principal"
                ) from exc

        try:
            memories = self.project_memory.search_memory(
                project_id=project_key, query=memory_query, limit=memory_limit,
            )
        except Exception as exc:
            raise LifecycleContextError(f"project memory could not be resolved: {exc}") from exc

        project_data = {
            "project_id": project.project_id, "name": project.name,
            "description": project.description, "status": project.status,
            "created_at": project.created_at,
        }
        objective_data = {
            "objective_id": objective.objective_id, "project_id": objective.project_id,
            "title": objective.title, "description": objective.description,
            "status": objective.status, "created_at": objective.created_at,
        }
        plan_data = {
            "plan_id": plan.plan_id, "objective_id": plan.objective_id,
            "project_id": plan.project_id, "revision": plan.revision,
            "status": plan.status, "created_at": plan.created_at,
            "published_at": plan.published_at,
            "ordered_task_ids": list(plan.ordered_task_ids),
            "waves": [list(wave) for wave in plan.waves],
            "dependency_count": plan.dependency_count,
        }
        task_data = {
            "task_id": task.task_id, "project_id": task.project_id,
            "title": task.title, "description": task.description,
            "status": task.status.value, "priority": task.priority,
            "created_at": task.created_at,
        }
        plan_task_data = tuple({
            "task_id": item.task_id,
            "depends_on": list(item.depends_on),
            "priority": item.priority,
        } for item in planned_tasks)
        memory_data = tuple({
            "memory_id": item.memory_id, "project_id": item.project_id,
            "category": item.category, "content": item.content,
            "source_type": item.source_type, "source_ref": item.source_ref,
            "source_digest": item.source_digest,
            "supersedes_memory_id": item.supersedes_memory_id,
            "created_at": item.created_at,
        } for item in memories)

        payload = {
            "schema_version": self.SCHEMA_VERSION,
            "principal_id": principal,
            "request_id": request,
            "stage_id": stage,
            "route_id": route_id,
            "route_phase_id": route_phase_id,
            "enterprise_stage": enterprise_stage,
            "project": project_data,
            "objective": objective_data,
            "plan_revision": plan_data,
            "plan_tasks": list(plan_task_data),
            "current_task": task_data,
            "project_memory": list(memory_data),
            "copilot_session_id": session_id,
            "copilot_history": list(history),
        }
        return AssembledLifecycleContext(
            schema_version=self.SCHEMA_VERSION,
            principal_id=principal,
            request_id=request,
            stage_id=stage,
            project=project_data,
            objective=objective_data,
            plan_revision=plan_data,
            plan_tasks=plan_task_data,
            current_task=task_data,
            project_memory=memory_data,
            copilot_session_id=session_id,
            copilot_history=history,
            context_digest=self._digest(payload),
            route_id=route_id,
            route_phase_id=route_phase_id,
            enterprise_stage=enterprise_stage,
        )
