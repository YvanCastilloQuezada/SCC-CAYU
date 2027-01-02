"""Native CAYU task contract for one OPC specification contribution.

The task is one bounded specialist assignment. It does not approve a dossier,
create a Snapshot, authorize execution or replace route-specific SCC contracts.
"""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Mapping

from cayu import CayuApp
from cayu.tasks import Task, TaskCreate, TaskTypeSpec
from operations.worker_observability import capture_current_traceparent

SPECIFICATION_CONTRIBUTION_TASK = "scc.specification.contribute"


def _json_value(value: Any, *, path: str = "$") -> Any:
    """Normalize supported Python containers/scalars to strict JSON values."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError(f"non-finite number is not valid JSON at {path}")
        return value
    if isinstance(value, Enum):
        return _json_value(value.value, path=path)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Mapping):
        normalized = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"JSON object key must be a string at {path}")
            normalized[key] = _json_value(item, path=f"{path}/{key}")
        return normalized
    if isinstance(value, (list, tuple)):
        return [_json_value(item, path=f"{path}/{index}") for index, item in enumerate(value)]
    raise TypeError(f"unsupported non-JSON value {type(value).__name__} at {path}")
SPECIFICATION_TASK_MAX_RESTARTS = 2

SPECIFICATION_CONTRIBUTION_INPUT_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": ["project_id", "request_id", "route", "section_id",
                 "agent_id", "prompt_manifest", "assignment"],
    "properties": {
        "project_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "request_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "route": {"type": "string", "enum": ["A", "B", "C"]},
        "section_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "agent_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "traceparent": {"type": "string", "pattern": "^00-[a-f0-9]{32}-[a-f0-9]{16}-[a-f0-9]{2}$"},
        "prompt_manifest": {
            "type": "object",
            "additionalProperties": False,
            "required": ["manifest_id", "project_id", "request_id", "agent_id",
                         "catalog_version", "context_version", "overlay_version",
                         "model_profile_ref", "layers", "prompt_text", "digest_sha256",
                         "created_at", "status", "test_results"],
            "properties": {
                "manifest_id": {"type": "string", "minLength": 1},
                "project_id": {"type": "string", "minLength": 1},
                "request_id": {"type": "string", "minLength": 1},
                "agent_id": {"type": "string", "minLength": 1},
                "catalog_version": {"type": "string", "minLength": 1},
                "context_version": {"type": "string", "minLength": 1},
                "overlay_version": {"type": "string", "minLength": 1},
                "model_profile_ref": {"type": "string", "minLength": 1},
                "layers": {"type": "object", "minProperties": 1},
                "prompt_text": {"type": "string", "minLength": 1},
                "digest_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
                "created_at": {"type": "string", "minLength": 1},
                "status": {"type": "string", "minLength": 1},
                "test_results": {"type": "array", "items": {"type": "string"}},
            },
        },
        "assignment": {
            "type": "object",
            "additionalProperties": False,
            "required": ["project_id", "request_id", "task_id", "agent_id",
                         "context_digest_sha256", "prompt_manifest_id",
                         "prompt_manifest_digest_sha256", "catalog_version",
                         "policy_ref", "tools_ref"],
            "properties": {
                "project_id": {"type": "string", "minLength": 1},
                "request_id": {"type": "string", "minLength": 1},
                "task_id": {"type": "string", "minLength": 1},
                "agent_id": {"type": "string", "minLength": 1},
                "context_digest_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
                "prompt_manifest_id": {"type": "string", "minLength": 1},
                "prompt_manifest_digest_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
                "catalog_version": {"type": "string", "minLength": 1},
                "policy_ref": {"type": "string", "minLength": 1},
                "tools_ref": {"type": "string", "minLength": 1},
            },
        },
    },
}


def register_specification_contribution_task_type(app: CayuApp) -> None:
    """Register the bounded contribution task in CAYU's existing task registry."""
    app.register_task_type(TaskTypeSpec(
        name=SPECIFICATION_CONTRIBUTION_TASK,
        description=(
            "Run one existing OPC specialist assignment and return one validated "
            "scc.specification.contribution.v1 contribution. No SCC approval."
        ),
        input_schema=SPECIFICATION_CONTRIBUTION_INPUT_SCHEMA,
    ))


async def create_specification_contribution_task(
    app: CayuApp, *, route: str, section_id: str, agent_id: str,
    prompt_manifest: Mapping[str, Any], assignment: Mapping[str, Any],
) -> Task:
    """Queue one deterministic assignment; repeated identical enqueue is idempotent.

    The assignment's Director-generated task_id is the native CAYU task ID.
    Reusing that ID with different input is rejected rather than overwriting work.
    """
    if app.task_store is None:
        raise RuntimeError("CAYU task store is unavailable")
    if not isinstance(prompt_manifest, Mapping) or not isinstance(assignment, Mapping):
        raise TypeError("prompt_manifest and assignment must be mappings")
    task_id = assignment.get("task_id")
    project_id = assignment.get("project_id")
    request_id = assignment.get("request_id")
    if not all(isinstance(value, str) and value.strip()
               for value in (task_id, project_id, request_id, route, section_id, agent_id)):
        raise ValueError("specification task identity fields must be non-empty strings")
    task_input_raw = {
        "project_id": project_id,
        "request_id": request_id,
        "route": route,
        "section_id": section_id,
        "agent_id": agent_id,
        "prompt_manifest": dict(prompt_manifest),
        "assignment": dict(assignment),
    }
    traceparent = capture_current_traceparent()
    if traceparent is not None:
        task_input_raw["traceparent"] = traceparent
    task_input = _json_value(task_input_raw)
    existing = await app.task_store.load_task(task_id)
    if existing is not None:
        existing_input = dict(existing.input) if isinstance(existing.input, Mapping) else existing.input
        if isinstance(existing_input, dict):
            existing_input.pop("traceparent", None)
        comparable_input = dict(task_input)
        comparable_input.pop("traceparent", None)
        if existing.type != SPECIFICATION_CONTRIBUTION_TASK or existing_input != comparable_input:
            raise ValueError("deterministic specification task ID already exists with different content")
        return existing
    return await app.create_task(TaskCreate(
        task_id=task_id,
        type=SPECIFICATION_CONTRIBUTION_TASK,
        input=task_input,
    ))
