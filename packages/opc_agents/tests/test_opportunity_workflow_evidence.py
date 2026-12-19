from __future__ import annotations

import asyncio
from types import SimpleNamespace

from opc_agents.cayu_opportunity_workflow import _measured_model_usage


def _summary(session_id: str, *, base: int = 10):
    return SimpleNamespace(
        session_id=session_id,
        model_steps=1,
        unmeasured_model_attempts=0,
        usage=SimpleNamespace(
            input_tokens=base,
            output_tokens=base + 1,
            reasoning_output_tokens=base + 2,
            total_tokens=(base * 2) + 1,
            cache=SimpleNamespace(cached_input_tokens=base + 3),
        ),
    )


def test_measured_usage_reads_all_five_durable_child_sessions():
    refs = {
        "strategic": "session-strategic",
        "technical": "session-technical",
        "financial": "session-financial",
        "red_team": "session-red-team",
        "integrator": "session-integrator",
    }

    class Store:
        async def read_session_usage_totals(self, session_ids):
            assert set(session_ids) == set(refs.values())
            return {
                session_id: _summary(session_id, base=index + 1)
                for index, session_id in enumerate(session_ids)
            }

    result = asyncio.run(_measured_model_usage(
        SimpleNamespace(session_store=Store()), refs
    ))

    assert result["contract"] == "cayu.model-usage.v1"
    assert result["measurement_status"] == "MEASURED"
    assert set(result["steps"]) == set(refs)
    assert result["input_tokens"] == 15
    assert result["output_tokens"] == 20
    assert result["reasoning_tokens"] == 25
    assert result["cached_input_tokens"] == 30
    assert result["total_tokens"] == 35
    assert result["model_calls"] == 5
    assert result["unmeasured_model_calls"] == 0
    assert all(step["usage_available"] for step in result["steps"].values())


def test_measured_usage_fails_closed_when_one_child_session_has_no_usage():
    refs = {
        "strategic": "session-strategic",
        "technical": "session-technical",
        "financial": "session-financial",
        "red_team": "session-red-team",
        "integrator": "session-integrator",
    }

    class Store:
        async def read_session_usage_totals(self, session_ids):
            return {
                session_id: _summary(session_id)
                for session_id in session_ids
                if session_id != "session-red-team"
            }

    result = asyncio.run(_measured_model_usage(
        SimpleNamespace(session_store=Store()), refs
    ))

    assert result["measurement_status"] == "INCOMPLETE"
    assert result["steps"]["red_team"]["usage_available"] is False
    assert result["steps"]["red_team"]["unmeasured_model_calls"] == 1
