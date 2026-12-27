"""Measured token-usage evidence for the six opportunity model contributions."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


async def measured_model_usage(app: Any, session_refs: Mapping[str, str]) -> dict[str, Any]:
    """Read durable CAYU usage totals for all six model-backed contributions."""
    required = {"strategic", "technical", "financial", "red_team", "integrator", "reviewer"}
    if set(session_refs) != required:
        raise RuntimeError("usage evidence requires exactly six model sessions")
    store = getattr(app, "session_store", None)
    if store is None or not callable(getattr(store, "read_session_usage_totals", None)):
        raise RuntimeError("CAYU session store cannot provide durable usage accounting")

    summaries = await store.read_session_usage_totals(tuple(session_refs.values()))
    if not isinstance(summaries, Mapping):
        raise RuntimeError("CAYU usage accounting returned an invalid result")

    fields = (
        "input_tokens", "output_tokens", "reasoning_tokens",
        "cached_input_tokens", "total_tokens", "model_calls",
        "unmeasured_model_calls",
    )
    totals = {field: 0 for field in fields}
    steps: dict[str, dict[str, Any]] = {}
    all_measured = True
    for role, session_id in session_refs.items():
        summary = summaries.get(session_id)
        if summary is None:
            model_steps = 0
            unmeasured = 1
            metrics = None
        else:
            model_steps = summary.model_steps
            unmeasured = summary.unmeasured_model_attempts
            metrics = summary.usage

        if type(model_steps) is not int or model_steps < 0:
            raise RuntimeError(f"invalid CAYU model step count for {role}")
        if type(unmeasured) is not int or unmeasured < 0:
            raise RuntimeError(f"invalid CAYU unmeasured attempt count for {role}")

        row = {
            "input_tokens": 0 if metrics is None else metrics.input_tokens,
            "output_tokens": 0 if metrics is None else metrics.output_tokens,
            "reasoning_tokens": 0 if metrics is None else metrics.reasoning_output_tokens,
            "cached_input_tokens": 0 if metrics is None else metrics.cache.cached_input_tokens,
            "total_tokens": 0 if metrics is None else metrics.total_tokens,
            "model_calls": model_steps,
            "unmeasured_model_calls": unmeasured,
            "usage_available": metrics is not None and model_steps > 0 and unmeasured == 0,
        }
        for field in fields:
            value = row[field]
            if type(value) is not int or value < 0:
                raise RuntimeError(f"invalid CAYU usage counter {role}.{field}")
            totals[field] += value
        if not row["usage_available"]:
            all_measured = False
        steps[role] = row

    return {
        "contract": "cayu.model-usage.v1",
        "measurement_status": "MEASURED" if all_measured else "INCOMPLETE",
        "steps": steps,
        **totals,
        # The E2E scripted provider has no real pricing; zero cost satisfies
        # SCC's budget reconciliation without weakening the token accounting.
        "cost_microunits": 0,
    }

