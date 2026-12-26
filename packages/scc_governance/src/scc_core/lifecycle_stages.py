"""Canonical identifiers for the nine general SCC-CAYU lifecycle stages."""
from __future__ import annotations

from .errors import ValidationError

LIFECYCLE_STAGE_IDS = frozenset({
    "RECEPCION_CONTINUIDAD",
    "INVESTIGACION_CLASIFICACION",
    "DEFINICION",
    "PLANIFICACION",
    "PREPARACION_ENCARGO",
    "EJECUCION",
    "SUPERVISION_VERIFICACION",
    "ACEPTACION_ENTREGA",
    "REPLANIFICACION_CONTINUIDAD",
})


def require_lifecycle_stage_id(value: str, field: str = "lifecycle_stage_id") -> str:
    if not isinstance(value, str) or value not in LIFECYCLE_STAGE_IDS:
        raise ValidationError(f"{field} must be one of the nine canonical lifecycle stage IDs")
    return value


def classify_execution_observation(event: dict) -> dict:
    """Classify explicit lifecycle evidence; never infer a stage from event type.

    CAYU event payloads may opt into the SCC contract by carrying the exact
    canonical lifecycle_stage_id. Missing identity is UNMAPPED; an unknown or
    malformed explicit identity is rejected rather than silently downgraded.
    """
    if not isinstance(event, dict):
        raise ValidationError("event must be an object")
    payload = event.get("payload", {})
    if not isinstance(payload, dict):
        raise ValidationError("event payload must be an object")
    if "lifecycle_stage_id" not in payload:
        return {"stage_status": "UNMAPPED", "lifecycle_stage_id": None}
    stage_id = require_lifecycle_stage_id(payload["lifecycle_stage_id"])
    return {"stage_status": "EXPLICIT", "lifecycle_stage_id": stage_id}
