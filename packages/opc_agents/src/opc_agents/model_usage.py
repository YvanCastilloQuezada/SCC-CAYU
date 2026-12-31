"""CAYU workflow token-usage aggregation without a CAYU runtime dependency."""

from __future__ import annotations

import hashlib
import json
from typing import Any
from collections.abc import Mapping


_USAGE_FIELDS = (
    "input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "cached_input_tokens",
    "total_tokens",
    "model_calls",
    "unmeasured_model_calls",
)


def _step_usage(result: Any) -> dict[str, Any]:
    raw = getattr(result, "usage", None)
    if raw is None:
        return {"usage_available": False, **dict.fromkeys(_USAGE_FIELDS, 0)}
    values: dict[str, Any] = {"usage_available": True}
    for field in _USAGE_FIELDS:
        value = getattr(raw, field, None)
        if type(value) is not int or value < 0:
            raise RuntimeError(
                f"workflow usage field {field} must be a non-negative integer"
            )
        values[field] = value
    return values


def _aggregate_usage(results: Mapping[str, Any]) -> dict[str, Any]:
    required_steps = {"strategic", "technical", "financial", "red_team", "integrator"}
    if set(results) != required_steps:
        raise RuntimeError("usage aggregation requires all five opportunity steps")
    steps = {name: _step_usage(result) for name, result in results.items()}
    totals = {
        field: sum(step_usage[field] for step_usage in steps.values())
        for field in _USAGE_FIELDS
    }
    complete = all(
        step_usage["usage_available"]
        and step_usage["model_calls"] > 0
        and step_usage["unmeasured_model_calls"] == 0
        for step_usage in steps.values()
    )
    return {
        "contract": "cayu.model-usage.v1",
        "measurement_status": "MEASURED" if complete else "INCOMPLETE",
        **totals,
        "steps": steps,
    }


def _canonical_digest(value: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
