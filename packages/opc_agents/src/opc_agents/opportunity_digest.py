"""Canonical digest contract for SCC-authorized OPC opportunity requests."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

_DIGEST_FIELDS = (
    "project_id",
    "plan_id",
    "scc_task_id",
    "request_id",
    "idea",
    "context",
)


def opportunity_request_digest(request: Mapping[str, Any]) -> str:
    """SHA-256 of the exact business input, excluding transport/authority fields."""
    if not isinstance(request, Mapping):
        raise TypeError("opportunity request must be a mapping")
    canonical: dict[str, Any] = {}
    for field in _DIGEST_FIELDS:
        value = request.get(field)
        if field == "context" and value is None:
            value = {}
        if field != "context" and (
            not isinstance(value, str) or not value.strip()
        ):
            raise ValueError(f"{field} must be a non-empty string")
        if field == "context" and not isinstance(value, dict):
            raise ValueError("context must be an object")
        canonical[field] = value
    try:
        encoded = json.dumps(
            canonical,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("opportunity context must contain only canonical JSON values") from exc
    return hashlib.sha256(encoded).hexdigest()
