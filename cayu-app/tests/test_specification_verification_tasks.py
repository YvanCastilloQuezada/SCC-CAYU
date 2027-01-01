from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from jsonschema import ValidationError, validate

from opc_agents.specification_test_cases import (
    SpecificationTestCase, SpecificationVerificationOutcome,
    SpecificationVerificationRunnerRegistry,
    service_contract_runner_id,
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
        section_id="requirements_specification",
    )


def _input(case):
    return {
        "project_id": case.project_id, "request_id": case.request_id, "route": case.route,
        "requirement_id": case.requirement_id,
        "contribution_digest_sha256": case.contribution_digest_sha256,
        "test_case_id": case.test_case_id,
        "acceptance_criterion": case.acceptance_criterion,
        "verification_method": case.verification_method,
        "section_id": case.section_id,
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
    assert first.input["section_id"] == "requirements_specification"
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


def test_service_contract_runner_uses_only_trusted_config_and_verifies_https_response():
    import hashlib
    import json
    from opc_agents.specification_test_cases import (
        build_service_contract_runner_registry_from_environment,
        execute_specification_test_case,
    )

    body = b'{"status":"ready"}'

    class Response:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self, limit):
            return body

    class Opener:
        def open(self, request, timeout):
            assert request.full_url == "https://service.example.test/health"
            assert request.get_method() == "GET"
            assert timeout == 3
            return Response()

    config = {
        "base_url": "https://service.example.test",
        "allowed_hosts": ["service.example.test"],
        "probes": {
            _case().test_case_id: {
                "method": "GET", "path": "/health", "expected_status": 200,
                "expected_body_sha256": hashlib.sha256(body).hexdigest(),
            }
        },
    }
    registry = build_service_contract_runner_registry_from_environment(
        environ={"SCC_SPECIFICATION_VERIFICATION_PROBES_JSON": json.dumps(config),
                 "SCC_SPECIFICATION_VERIFICATION_TIMEOUT_SECONDS": "3"},
        opener=Opener(),
    )
    runner_id = service_contract_runner_id(_case().test_case_id)
    outcome = execute_specification_test_case(_case(), runner_id=runner_id, registry=registry)
    evidence = json.loads(outcome.evidence_content)
    assert outcome.result == "PASS"
    assert outcome.terminal_status == "SUCCEEDED"
    assert evidence["actual_body_sha256"] == hashlib.sha256(body).hexdigest()


def test_service_contract_runner_fails_closed_for_untrusted_target_and_probe():
    import json
    from opc_agents.specification_test_cases import (
        SpecificationTestCaseError,
        build_service_contract_runner_registry_from_environment,
    )

    base = {
        "base_url": "https://service.example.test",
        "allowed_hosts": ["service.example.test"],
        "probes": {
            _case().test_case_id: {
                "method": "GET", "path": "/health", "expected_status": 200,
                "expected_body_sha256": "a" * 64,
            }
        },
    }
    untrusted = {**base, "base_url": "https://attacker.example.test"}
    with pytest.raises(SpecificationTestCaseError, match="not allowlisted"):
        build_service_contract_runner_registry_from_environment(
            environ={"SCC_SPECIFICATION_VERIFICATION_PROBES_JSON": json.dumps(untrusted)}
        )
    traversal = json.loads(json.dumps(base))
    traversal["probes"][_case().test_case_id]["path"] = "/health/../admin"
    with pytest.raises(SpecificationTestCaseError, match="traversal"):
        build_service_contract_runner_registry_from_environment(
            environ={"SCC_SPECIFICATION_VERIFICATION_PROBES_JSON": json.dumps(traversal)}
        )
    encoded_traversal = json.loads(json.dumps(base))
    encoded_traversal["probes"][_case().test_case_id]["path"] = "/health/%2e%2e/admin"
    with pytest.raises(SpecificationTestCaseError, match="traversal"):
        build_service_contract_runner_registry_from_environment(
            environ={"SCC_SPECIFICATION_VERIFICATION_PROBES_JSON": json.dumps(encoded_traversal)}
        )


def test_service_contract_runner_requires_explicit_process_configuration():
    from opc_agents.specification_test_cases import (
        SpecificationTestCaseError,
        build_service_contract_runner_registry_from_environment,
    )
    with pytest.raises(SpecificationTestCaseError, match="is required"):
        build_service_contract_runner_registry_from_environment(environ={})


def test_service_contract_runner_marks_digest_and_status_mismatches_as_failures():
    import hashlib, json
    from opc_agents.specification_test_cases import (
        build_service_contract_runner_registry_from_environment,
        execute_specification_test_case,
    )
    body = b"actual response"
    class Response:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self, limit): return body
    class Opener:
        def open(self, request, timeout): return Response()
    config = {
        "base_url": "https://service.example.test",
        "allowed_hosts": ["service.example.test"],
        "probes": {_case().test_case_id: {
            "method": "GET", "path": "/health", "expected_status": 201,
            "expected_body_sha256": hashlib.sha256(b"different").hexdigest(),
        }},
    }
    registry = build_service_contract_runner_registry_from_environment(
        environ={"SCC_SPECIFICATION_VERIFICATION_PROBES_JSON": json.dumps(config)},
        opener=Opener(),
    )
    outcome = execute_specification_test_case(
        _case(), runner_id=service_contract_runner_id(_case().test_case_id), registry=registry)
    evidence = json.loads(outcome.evidence_content)
    assert outcome.result == "FAIL"
    assert outcome.terminal_status == "SUCCEEDED"
    assert evidence["actual_body_sha256"] == hashlib.sha256(body).hexdigest()


def test_service_contract_runner_marks_transport_and_oversized_responses_blocked():
    import json
    from opc_agents.specification_test_cases import (
        build_service_contract_runner_registry_from_environment,
        execute_specification_test_case,
    )
    class Response:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self, limit): return b"x" * limit
    class OversizedOpener:
        def open(self, request, timeout): return Response()
    class TimeoutOpener:
        def open(self, request, timeout): raise TimeoutError("probe timeout")
    config = {
        "base_url": "https://service.example.test",
        "allowed_hosts": ["service.example.test"],
        "probes": {_case().test_case_id: {
            "method": "GET", "path": "/health", "expected_status": 200,
            "expected_body_sha256": "a" * 64,
        }},
    }
    env = {"SCC_SPECIFICATION_VERIFICATION_PROBES_JSON": json.dumps(config),
           "SCC_SPECIFICATION_VERIFICATION_MAX_BODY_BYTES": "32"}
    for opener in (OversizedOpener(), TimeoutOpener()):
        registry = build_service_contract_runner_registry_from_environment(
            environ=env, opener=opener)
        outcome = execute_specification_test_case(
            _case(), runner_id=service_contract_runner_id(_case().test_case_id), registry=registry)
        assert outcome.result == "BLOCKED"
        assert outcome.terminal_status == "FAILED"


def test_verification_task_captures_trusted_trace_and_replay_ignores_trace_metadata(monkeypatch):
    import operations.specification_verification_tasks as task_module

    values = iter((
        "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01",
        "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-cccccccccccccccc-01",
    ))
    monkeypatch.setattr(task_module, "capture_current_traceparent", lambda: next(values))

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
    first = asyncio.run(create_specification_verification_task(
        app, case=_case(), runner_id="scc.verification.runner.service-contract.v1"))
    replay = asyncio.run(create_specification_verification_task(
        app, case=_case(), runner_id="scc.verification.runner.service-contract.v1"))
    assert first.id == replay.id
    assert first.input["traceparent"] == "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"
    assert replay.input["traceparent"] == first.input["traceparent"]
    assert len(app.task_store.tasks) == 1
