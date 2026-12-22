from __future__ import annotations

from types import SimpleNamespace

from opc_agents.model_usage import _aggregate_usage


_FIELDS = {
    "input_tokens": 100,
    "output_tokens": 50,
    "reasoning_tokens": 10,
    "cached_input_tokens": 20,
    "total_tokens": 150,
    "model_calls": 1,
    "unmeasured_model_calls": 0,
}


def _result(**overrides):
    values = {**_FIELDS, **overrides}
    return SimpleNamespace(usage=SimpleNamespace(**values))


def _six_steps(**overrides):
    results = {
        name: _result()
        for name in ("strategic", "technical", "financial", "red_team", "integrator", "reviewer")
    }
    results.update(overrides)
    return results


def test_aggregate_usage_sums_all_six_cayu_step_results():
    usage = _aggregate_usage(_six_steps())

    assert usage["contract"] == "cayu.model-usage.v1"
    assert usage["measurement_status"] == "MEASURED"
    assert usage["input_tokens"] == 600
    assert usage["output_tokens"] == 300
    assert usage["reasoning_tokens"] == 60
    assert usage["cached_input_tokens"] == 120
    assert usage["total_tokens"] == 900
    assert usage["model_calls"] == 6
    assert usage["unmeasured_model_calls"] == 0
    assert set(usage["steps"]) == {
        "strategic", "technical", "financial", "red_team", "integrator", "reviewer"
    }


def test_aggregate_usage_is_incomplete_when_any_provider_usage_is_unmeasured():
    usage = _aggregate_usage(
        _six_steps(financial=_result(unmeasured_model_calls=1, model_calls=2))
    )

    assert usage["measurement_status"] == "INCOMPLETE"
    assert usage["unmeasured_model_calls"] == 1


def test_aggregate_usage_is_incomplete_when_a_step_has_no_usage_record():
    usage = _aggregate_usage(
        _six_steps(reviewer=SimpleNamespace(output={"summary": "red team"}))
    )

    assert usage["measurement_status"] == "INCOMPLETE"
    assert usage["steps"]["reviewer"]["usage_available"] is False
