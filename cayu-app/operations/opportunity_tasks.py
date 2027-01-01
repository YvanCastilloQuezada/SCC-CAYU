"""Native CAYU task contract for SCC-governed OPC opportunity evaluations.

This module declares the durable task shape only. SCC remains the sole
authorization authority; dispatch and authorization are handled by SCC adapters.
"""
from __future__ import annotations

from typing import Any

from cayu import CayuApp
from cayu.tasks import TaskCreationDefaults, TaskTypeSpec

OPPORTUNITY_EVALUATION_TASK = "scc.opportunity.evaluate"
OPPORTUNITY_TASK_MAX_RESTARTS = 2

OPPORTUNITY_EVALUATION_INPUT_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "project_id", "plan_id", "scc_task_id", "request_id",
        "authorization_ref", "dispatch_intent_ref", "request_digest", "idea",
    ],
    "properties": {
        "project_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "plan_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "scc_task_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "request_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "authorization_ref": {"type": "string", "minLength": 1, "maxLength": 256},
        "authorization_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "authorization_request_digest": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "dispatch_intent_ref": {"type": "string", "minLength": 1, "maxLength": 256},
        "request_digest": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "idea": {"type": "string", "minLength": 1, "maxLength": 20000},
        "context": {"type": "object"},
        "snapshot_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "snapshot_digest_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
        "authorized_workstream_ids": {
            "type": "array",
            "uniqueItems": True,
            "items": {"type": "string", "minLength": 1, "maxLength": 256},
        },
        "project_context_snapshot": {"type": "object"},
    },
}


def register_opportunity_evaluation_task_type(app: CayuApp) -> None:
    """Declare the SCC-governed opportunity task to CAYU's native registry."""
    app.register_task_type(
        TaskTypeSpec(
            name=OPPORTUNITY_EVALUATION_TASK,
            description=(
                "Five-phase OPC opportunity evaluation with six model contributions, including independent SCC review. SCC authorization is "
                "verified before model inference and revalidated at phase boundaries."
            ),
            input_schema=OPPORTUNITY_EVALUATION_INPUT_SCHEMA,
            creation=TaskCreationDefaults(
                restartable=True,
                max_restarts=OPPORTUNITY_TASK_MAX_RESTARTS,
            ),
        )
    )
