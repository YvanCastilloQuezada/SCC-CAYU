from __future__ import annotations

import pytest
from jsonschema import Draft202012Validator

from app import build_app
from operations.opportunity_tasks import (
    OPPORTUNITY_EVALUATION_INPUT_SCHEMA,
    OPPORTUNITY_EVALUATION_TASK,
)


def test_build_app_registers_native_opportunity_evaluation_task_type():
    app = build_app()
    try:
        spec = app.get_task_type(OPPORTUNITY_EVALUATION_TASK)
        assert spec.name == OPPORTUNITY_EVALUATION_TASK
        Draft202012Validator.check_schema(spec.input_schema)
        assert spec.input_schema == OPPORTUNITY_EVALUATION_INPUT_SCHEMA
    finally:
        import asyncio
        asyncio.run(app.aclose())


def test_opportunity_task_input_requires_scc_authorization_scope():
    validator = Draft202012Validator(OPPORTUNITY_EVALUATION_INPUT_SCHEMA)
    valid = {
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "dispatch_intent_ref": "intent-1",
        "request_digest": "a" * 64,
        "idea": "Evaluate a new service",
        "context": {},
    }
    assert validator.is_valid(valid)
    assert not validator.is_valid({key: value for key, value in valid.items() if key != "scc_task_id"})
    assert not validator.is_valid({**valid, "request_digest": "not-a-sha256"})
    assert not validator.is_valid({**valid, "unexpected": "not-allowed"})


def test_opportunity_task_input_accepts_explicitly_empty_workstream_scope():
    validator = Draft202012Validator(OPPORTUNITY_EVALUATION_INPUT_SCHEMA)
    valid = {
        "project_id": "project-1",
        "plan_id": "plan-1",
        "scc_task_id": "task-1",
        "request_id": "request-1",
        "authorization_ref": "auth-1",
        "dispatch_intent_ref": "intent-1",
        "request_digest": "a" * 64,
        "idea": "Evaluate a new service",
        "context": {},
        "snapshot_id": "snap-1",
        "snapshot_digest_sha256": "c" * 64,
        "authorized_workstream_ids": [],
    }
    assert validator.is_valid(valid)
