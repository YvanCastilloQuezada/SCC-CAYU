"""Canonical digest contract for SCC-governed opportunity dispatch.

Keep this serialization byte-for-byte compatible with
scc_core.execution_governance.opportunity_request_digest.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any


def opportunity_request_digest(request: Mapping[str, Any]) -> str:
    """Return the SCC-compatible SHA-256 digest of the authorized request scope."""
    if not isinstance(request, Mapping):
        raise TypeError("request must be a mapping")
    values = {
        "project_id": request.get("project_id"),
        "plan_id": request.get("plan_id"),
        "scc_task_id": request.get("scc_task_id"),
        "request_id": request.get("request_id"),
        "idea": request.get("idea"),
        "context": {} if request.get("context") is None else request.get("context"),
    }
    for key in ("project_id", "plan_id", "scc_task_id", "request_id", "idea"):
        if not isinstance(values[key], str) or not values[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    if not isinstance(values["context"], dict):
        raise ValueError("context must be an object")
    try:
        encoded = json.dumps(
            values,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("Opportunity request context must be canonical JSON") from exc
    return hashlib.sha256(encoded).hexdigest()
