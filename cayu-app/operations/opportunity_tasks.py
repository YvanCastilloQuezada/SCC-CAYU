"""Native CAYU declaration for SCC-governed OPC opportunity evaluations.

This registers the durable input contract only. It does not start workers or
create an authorization system; SCC remains the sole authority.
"""
from __future__ import annotations

from cayu import CayuApp
from cayu.tasks import TaskTypeSpec

OPPORTUNITY_EVALUATION_TASK = "scc.opportunity.evaluate"

OPPORTUNITY_EVALUATION_INPUT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "operation_id",
        "project_id",
        "plan_id",
        "scc_task_id",
        "request_id",
        "authorization_ref",
        "authorization_id",
        "approved_by",
        "execution_principal",
        "dispatch_intent_ref",
        "request_digest",
        "idea",
    ],
    "properties": {
        "operation_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "project_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "plan_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "scc_task_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "request_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "authorization_ref": {"type": "string", "minLength": 1, "maxLength": 256},
        "authorization_id": {"type": "string", "minLength": 1, "maxLength": 256},
        "approved_by": {"type": "string", "minLength": 1, "maxLength": 256},
        "execution_principal": {"type": "string", "minLength": 1, "maxLength": 256},
        "dispatch_intent_ref": {"type": "string", "minLength": 1, "maxLength": 256},
        "request_digest": {
            "type": "string",
            "pattern": "^[a-f0-9]{64}$",
        },
        "idea": {"type": "string", "minLength": 1, "maxLength": 20000},
        "context": {"type": "object"},
    },
}


def register_opportunity_evaluation_task_type(app: CayuApp) -> None:
    """Declare the OPC evaluation task input to CAYU's native task registry."""
    app.register_task_type(
        TaskTypeSpec(
            name=OPPORTUNITY_EVALUATION_TASK,
            description=(
                "Five-phase OPC opportunity evaluation. SCC authorization is "
                "verified by the task handler before any model inference."
            ),
            input_schema=OPPORTUNITY_EVALUATION_INPUT_SCHEMA,
        )
    )
