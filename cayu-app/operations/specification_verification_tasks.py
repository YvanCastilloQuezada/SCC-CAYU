"""Native CAYU task contract for one planned specification verification case."""
from __future__ import annotations
import hashlib
from typing import Any
from cayu import CayuApp
from cayu.tasks import Task, TaskCreate, TaskTypeSpec
from operations.worker_observability import capture_current_traceparent
from opc_agents.specification_test_cases import SpecificationTestCase

SPECIFICATION_VERIFICATION_TASK = "scc.specification.verify"
SPECIFICATION_VERIFICATION_INPUT_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object", "additionalProperties": False,
    "required": ["project_id","request_id","route","requirement_id","contribution_digest_sha256","test_case_id","acceptance_criterion","verification_method","runner_id"],
    "properties": {
        "project_id":{"type":"string","minLength":1,"maxLength":256},
        "request_id":{"type":"string","minLength":1,"maxLength":256},
        "route":{"type":"string","enum":["A","B","C"]},
        "requirement_id":{"type":"string","pattern":"^[A-Z][A-Z0-9]*-[0-9]{3,}$"},
        "section_id":{"type":"string","minLength":1,"maxLength":128},
        "contribution_digest_sha256":{"type":"string","pattern":"^[a-f0-9]{64}$"},
        "test_case_id":{"type":"string","minLength":1,"maxLength":256},
        "acceptance_criterion":{"type":"string","minLength":1,"maxLength":8192},
        "verification_method":{"type":"string","minLength":1,"maxLength":4096},
        "runner_id":{"type":"string","pattern":"^scc\\.verification\\.runner\\.[a-z0-9][a-z0-9.-]{0,127}$"},
        "traceparent":{"type":"string","pattern":"^00-[a-f0-9]{32}-[a-f0-9]{16}-[a-f0-9]{2}$"},
    },
}

def register_specification_verification_task_type(app: CayuApp) -> None:
    app.register_task_type(TaskTypeSpec(
        name=SPECIFICATION_VERIFICATION_TASK,
        description="Execute one immutable planned specification test case through a pre-registered trusted runner and persist evidence.",
        input_schema=SPECIFICATION_VERIFICATION_INPUT_SCHEMA,
    ))

async def create_specification_verification_task(app: CayuApp, *, case: SpecificationTestCase, runner_id: str) -> Task:
    if app.task_store is None:
        raise RuntimeError("CAYU TaskStore is unavailable")
    if not isinstance(case, SpecificationTestCase):
        raise TypeError("case must use SpecificationTestCase")
    if not isinstance(runner_id, str) or not runner_id.startswith("scc.verification.runner."):
        raise ValueError("runner_id must use the trusted verification namespace")
    task_input = {
        "project_id":case.project_id,"request_id":case.request_id,"route":case.route,
        "requirement_id":case.requirement_id,"contribution_digest_sha256":case.contribution_digest_sha256,
        "test_case_id":case.test_case_id,"acceptance_criterion":case.acceptance_criterion,
        "verification_method":case.verification_method,"runner_id":runner_id,
    }
    if case.section_id:
        task_input["section_id"] = case.section_id
    traceparent = capture_current_traceparent()
    if traceparent is not None:
        task_input["traceparent"] = traceparent
    task_id = "specv_" + hashlib.sha256(f"{case.project_id}:{case.request_id}:{case.route}:{case.test_case_id}".encode()).hexdigest()[:32]
    existing = await app.task_store.load_task(task_id)
    if existing is not None:
        existing_input = dict(existing.input) if isinstance(existing.input, dict) else existing.input
        if isinstance(existing_input, dict):
            existing_input.pop("traceparent", None)
        comparable_input = dict(task_input)
        comparable_input.pop("traceparent", None)
        if existing.type != SPECIFICATION_VERIFICATION_TASK or existing_input != comparable_input:
            raise ValueError("deterministic verification task ID exists with different content")
        return existing
    return await app.create_task(TaskCreate(task_id=task_id,type=SPECIFICATION_VERIFICATION_TASK,input=task_input))
