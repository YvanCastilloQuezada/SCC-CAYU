"""Native CAYU task contract and scoped enqueue adapter for SCC opportunity work.

The local IPC gateway admits the configured Unix UID; it does not identify an
individual process or verify SCC authorization receipts. SCC must authenticate
its caller and verify the authorization receipt before submission. CAYU then
applies its native ScopedCayuAccess policy to the project label and creates the
durable task.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

from cayu import CayuApp
from cayu.resource_access import ScopedCayuAccess
from cayu.tasks import Task, TaskCreate, TaskTypeSpec

OPPORTUNITY_TASK_TYPE = "scc.opportunity.evaluate"
OPPORTUNITY_ACTION = "opportunity.evaluate"
OPPORTUNITY_TASK_MAX_RESTARTS = 2

_REQUEST_FIELDS = (
    "project_id",
    "plan_id",
    "scc_task_id",
    "request_id",
    "authorization_ref",
    "idea",
)
_SCC_FIELDS = (
    "operation_id",
    "project_id",
    "task_id",
    "actor_id",
    "action",
    "payload_digest",
)
_HEX_DIGEST = re.compile(r"^[0-9a-f]{64}$")

OPPORTUNITY_INPUT_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": ["scc", "request"],
    "properties": {
        "scc": {
            "type": "object",
            "additionalProperties": False,
            "required": list(_SCC_FIELDS),
            "properties": {
                "operation_id": {"type": "string", "minLength": 1, "maxLength": 256},
                "project_id": {"type": "string", "minLength": 1, "maxLength": 256},
                "task_id": {"type": "string", "minLength": 1, "maxLength": 256},
                "actor_id": {"type": "string", "minLength": 1, "maxLength": 256},
                "action": {"const": OPPORTUNITY_ACTION},
                "payload_digest": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
            },
        },
        "request": {
            "type": "object",
            "additionalProperties": False,
            "required": [*_REQUEST_FIELDS, "context"],
            "properties": {
                "project_id": {"type": "string", "minLength": 1, "maxLength": 256},
                "plan_id": {"type": "string", "minLength": 1, "maxLength": 256},
                "scc_task_id": {"type": "string", "minLength": 1, "maxLength": 256},
                "request_id": {"type": "string", "minLength": 1, "maxLength": 256},
                "authorization_ref": {"type": "string", "minLength": 1, "maxLength": 512},
                "idea": {"type": "string", "minLength": 1, "maxLength": 20000},
                "context": {"type": "object", "additionalProperties": True},
            },
        },
    },
}


class OpportunityTaskConflict(RuntimeError):
    """An SCC operation identity was reused with different request content."""


def normalize_opportunity_request(value: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError("opportunity request must be an object")
    allowed = set(_REQUEST_FIELDS) | {"context"}
    unexpected = set(value) - allowed
    missing = (set(_REQUEST_FIELDS) | {"context"}) - set(value)
    if unexpected:
        raise ValueError(f"unexpected opportunity request fields: {sorted(unexpected)}")
    if missing:
        raise ValueError(f"missing opportunity request fields: {sorted(missing)}")
    normalized: dict[str, Any] = {}
    for field in _REQUEST_FIELDS:
        item = value[field]
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"{field} must be a non-empty string")
        normalized[field] = item
    context = value["context"]
    if not isinstance(context, Mapping):
        raise ValueError("context must be an object")
    normalized["context"] = dict(context)
    return normalized


def canonical_scc_operation_digest(
    scc: Mapping[str, Any], request: Mapping[str, Any]
) -> str:
    """Match SCC SQLiteStore.digest_operation_request exactly."""
    if not isinstance(scc, Mapping):
        raise TypeError("SCC identity must be an object")
    normalized = normalize_opportunity_request(request)
    digest_payload = {
        "project_id": scc["project_id"],
        "task_id": scc["task_id"],
        "actor_id": scc["actor_id"],
        "action": scc["action"],
        "payload": normalized,
    }
    encoded = json.dumps(
        digest_payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def normalize_scc_submission(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise TypeError("SCC submission must be an object")
    allowed = set(_SCC_FIELDS) | {"payload"}
    missing = allowed - set(payload)
    unexpected = set(payload) - allowed
    if missing:
        raise ValueError(f"missing SCC submission fields: {sorted(missing)}")
    if unexpected:
        raise ValueError(f"unexpected SCC submission fields: {sorted(unexpected)}")

    scc: dict[str, Any] = {}
    for field in _SCC_FIELDS:
        value = payload[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
        scc[field] = value
    if scc["action"] != OPPORTUNITY_ACTION:
        raise ValueError("unsupported SCC action")
    if not _HEX_DIGEST.fullmatch(scc["payload_digest"]):
        raise ValueError("payload_digest must be a lowercase SHA-256 digest")

    request = normalize_opportunity_request(payload["payload"])
    if scc["project_id"] != request["project_id"]:
        raise ValueError("SCC project_id does not match opportunity request")
    if scc["task_id"] != request["scc_task_id"]:
        raise ValueError("SCC task_id does not match opportunity request")
    if canonical_scc_operation_digest(scc, request) != scc["payload_digest"]:
        raise ValueError("payload_digest does not match SCC operation request")
    return {"scc": scc, "request": request}


def register_opportunity_task_type(app: CayuApp) -> TaskTypeSpec:
    """Register the strict task input contract; no work is enqueued here."""
    return app.register_task_type(
        TaskTypeSpec(
            name=OPPORTUNITY_TASK_TYPE,
            description=(
                "Evaluate an SCC-authorized opportunity through three independent "
                "assessments, Red Team challenge, deterministic verification and "
                "an artifact-backed SCC governance handoff."
            ),
            input_schema=OPPORTUNITY_INPUT_SCHEMA,
        )
    )


async def enqueue_scc_authorized_opportunity_evaluation(
    access: ScopedCayuAccess, payload: Mapping[str, Any]
) -> Task:
    """Create one durable CAYU task using the caller's project-scoped CAYU access.

    The IPC server derives the scoped subject from authenticated Unix peer
    credentials plus the request's project_id. No direct TaskStore access occurs
    at this boundary.
    """
    envelope = normalize_scc_submission(payload)
    scc = envelope["scc"]
    request_payload = envelope["request"]
    expected_subject = f"scc-service:{scc['project_id']}"
    if access.subject != expected_subject:
        raise PermissionError("CAYU access subject does not match SCC project scope")

    identity = f"{scc['project_id']}:{scc['operation_id']}".encode("utf-8")
    task_id = "scc-opportunity-" + hashlib.sha256(identity).hexdigest()[:32]

    create = TaskCreate(
        task_id=task_id,
        type=OPPORTUNITY_TASK_TYPE,
        title=f"Opportunity evaluation {scc['task_id']}"[:256],
        description=request_payload["idea"][:4000],
        input=envelope,
        event_id=scc["operation_id"],
        restartable=True,
        max_restarts=OPPORTUNITY_TASK_MAX_RESTARTS,
    )
    try:
        return await access.tasks.create(
            create,
            labels={"project_id": scc["project_id"]},
        )
    except Exception as create_error:
        # ScopedTaskAccess.load intentionally denies both missing and invisible
        # resources. A successful read therefore proves an idempotent duplicate.
        try:
            existing = await access.tasks.load(task_id)
        except Exception:
            raise create_error
        if existing.type == OPPORTUNITY_TASK_TYPE and existing.input == envelope:
            return existing
        raise OpportunityTaskConflict(
            "SCC operation identity already exists with different task content"
        ) from create_error
