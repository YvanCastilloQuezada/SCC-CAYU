"""Native CAYU task contract and enqueue adapter for SCC-authorized evaluations.

This module does not authenticate SCC or decide whether an opportunity may be
evaluated. Its caller must be an SCC-authenticated boundary and supply the
already-authorized request, including authorization_ref.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping
from typing import Any

from cayu import CayuApp
from cayu.tasks import Task, TaskCreate, TaskTypeSpec

OPPORTUNITY_TASK_TYPE = "scc.opportunity.evaluate"
OPPORTUNITY_TASK_MAX_RESTARTS = 2

OPPORTUNITY_INPUT_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "project_id",
        "plan_id",
        "scc_task_id",
        "request_id",
        "authorization_ref",
        "idea",
        "context",
    ],
    "properties": {
        "project_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "plan_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "scc_task_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "request_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "authorization_ref": {"type": "string", "minLength": 1, "maxLength": 512},
        "idea": {"type": "string", "minLength": 1, "maxLength": 20000},
        "context": {"type": "object", "additionalProperties": True},
    },
}


class OpportunityTaskConflict(RuntimeError):
    """An SCC task identity was reused with a different request payload."""


def register_opportunity_task_type(app: CayuApp) -> TaskTypeSpec:
    """Register the public input contract; this does not enqueue or execute work."""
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


def _normalize_authorized_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise TypeError("SCC opportunity request must be a mapping")
    required = (
        "project_id",
        "plan_id",
        "scc_task_id",
        "request_id",
        "authorization_ref",
        "idea",
    )
    allowed = set(required) | {"context"}
    unexpected = set(payload) - allowed
    missing = set(required) - set(payload)
    if unexpected:
        raise ValueError(f"unexpected SCC opportunity fields: {sorted(unexpected)}")
    if missing:
        raise ValueError(f"missing SCC opportunity fields: {sorted(missing)}")
    normalized: dict[str, Any] = {}
    for field in required:
        value = payload[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
        normalized[field] = value.strip()
    context = payload.get("context", {})
    if not isinstance(context, Mapping):
        raise ValueError("context must be an object")
    normalized["context"] = dict(context)
    return normalized


async def enqueue_scc_authorized_opportunity_evaluation(
    app: CayuApp, payload: Mapping[str, Any]
) -> Task:
    """Create or return the one durable CAYU task for an SCC task identity.

    The caller is responsible for authenticating SCC and verifying its
    authorization before invoking this adapter. Repeated identical submissions
    are idempotent; reuse of the same SCC task identity with changed content is
    rejected.
    """
    if app.task_store is None:
        raise RuntimeError("CAYU task_store is required for opportunity evaluation")
    normalized = _normalize_authorized_payload(payload)
    identity = (
        f"{normalized['project_id']}:{normalized['plan_id']}:"
        f"{normalized['scc_task_id']}"
    ).encode("utf-8")
    task_id = "scc-opportunity-" + hashlib.sha256(identity).hexdigest()[:32]

    existing = await app.task_store.load_task(task_id)
    if existing is not None:
        if existing.type != OPPORTUNITY_TASK_TYPE or existing.input != normalized:
            raise OpportunityTaskConflict(
                "SCC task identity already exists with a different opportunity payload"
            )
        return existing

    request = TaskCreate(
        task_id=task_id,
        type=OPPORTUNITY_TASK_TYPE,
        title=f"Opportunity evaluation {normalized['scc_task_id']}"[:256],
        description=normalized["idea"][:4000],
        input=normalized,
        event_id=normalized["request_id"],
        restartable=True,
        max_restarts=OPPORTUNITY_TASK_MAX_RESTARTS,
    )
    try:
        return await app.create_task(request)
    except Exception:
        # A concurrent identical submission may have won the deterministic ID.
        existing = await app.task_store.load_task(task_id)
        if existing is not None and (
            existing.type == OPPORTUNITY_TASK_TYPE and existing.input == normalized
        ):
            return existing
        raise
