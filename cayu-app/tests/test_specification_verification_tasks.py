from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from jsonschema import ValidationError, validate

from opc_agents.specification_test_cases import (
    SpecificationTestCase, SpecificationVerificationOutcome,
    SpecificationVerificationRunnerRegistry,
)
from operations.specification_verification_tasks import (
    SPECIFICATION_VERIFICATION_INPUT_SCHEMA,
    SPECIFICATION_VERIFICATION_TASK,
    create_specification_verification_task,
    register_specification_verification_task_type,
)


def _case():
    return SpecificationTestCase(
        test_case_id="SPEC-FR-001-001-0123456789abcdef",
        project_id="PROJECT-1", request_id="REQUEST-1", route="A",
        requirement_id="FR-001", contribution_digest_sha256="a" * 64,
        acceptance_criterion="The service returns the declared response.",
        verification_method="Use the trusted service-contract runner.",
    )


def _input(case):
    return {
        "project_id": case.project_id, "request_id": case.request_id, "route": case.route,
        "requirement_id": case.requirement_id,
        "contribution_digest_sha256": case.contribution_digest_sha256,
        "test_case_id": case.test_case_id,
        "acceptance_criterion": case.acceptance_criterion,
        "verification_method": case.verification_method,
        "runner_id": "scc.verification.runner.service-contract.v1",
    }


def test_verification_task_schema_rejects_executable_and_network_configuration():
    payload = _input(_case())
    validate(payload, SPECIFICATION_VERIFICATION_INPUT_SCHEMA)
    for forbidden in ("command", "shell", "url", "module", "credentials", "script"):
        invalid = {**payload, forbidden: "untrusted"}
        with pytest.raises(ValidationError):
            validate(invalid, SPECIFICATION_VERIFICATION_INPUT_SCHEMA)


def test_verification_task_registration_is_separate_from_contribution_task():
    registered = []
    app = SimpleNamespace(register_task_type=registered.append)
    register_specification_verification_task_type(app)
    assert len(registered) == 1
    assert registered[0].name == SPECIFICATION_VERIFICATION_TASK
    assert registered[0].name != "scc.specification.contribute"


def test_verification_task_enqueue_is_idempotent_and_rejects_identity_reuse():
    class Store:
        def __init__(self):
            self.tasks = {}
        async def load_task(self, task_id):
            return self.tasks.get(task_id)

    class App:
        def __init__(self):
            self.task_store = Store()
        async def create_task(self, request):
            task = SimpleNamespace(id=request.task_id, type=request.type, input=request.input)
            self.task_store.tasks[request.task_id] = task
            return task

    app = App()
    case = _case()
    first = asyncio.run(create_specification_verification_task(
        app, case=case, runner_id="scc.verification.runner.service-contract.v1"))
    replay = asyncio.run(create_specification_verification_task(
        app, case=case, runner_id="scc.verification.runner.service-contract.v1"))
    assert first.id == replay.id
    assert len(app.task_store.tasks) == 1
    with pytest.raises(ValueError, match="different content"):
        asyncio.run(create_specification_verification_task(
            app, case=case, runner_id="scc.verification.runner.other.v1"))


def test_runner_registry_rejects_unknown_runner_and_accepts_only_registered_callable():
    registry = SpecificationVerificationRunnerRegistry({
        "scc.verification.runner.service-contract.v1":
            lambda case: SpecificationVerificationOutcome(
                contract=SpecificationVerificationOutcome.CONTRACT,
                test_case_id=case.test_case_id, terminal_status="SUCCEEDED",
                result="PASS", evidence_content=b"verified", evidence_content_type="text/plain",
            )
    })
    assert registry.runner_ids() == ("scc.verification.runner.service-contract.v1",)
    with pytest.raises(Exception, match="not allowlisted"):
        registry.resolve("scc.verification.runner.unregistered.v1")
