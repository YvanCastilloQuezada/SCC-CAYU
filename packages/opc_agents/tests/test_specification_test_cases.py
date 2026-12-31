import pytest

from opc_agents.specification_test_cases import (
    SpecificationTestCaseError,
    derive_specification_test_cases,
    SpecificationVerificationOutcome,
    SpecificationVerificationRunnerRegistry,
    execute_specification_test_case,
)


DIGEST = "a" * 64


def test_derives_deterministic_case_per_acceptance_criterion():
    requirement = {
        "requirement_id": "FR-101",
        "acceptance_criteria": ["The API returns 200", "The response contains an ID"],
        "verification_method": "Automated integration test",
    }
    first = derive_specification_test_cases(
        [requirement], project_id="project-1", request_id="request-1",
        route="A", contribution_digest_sha256=DIGEST,
    )
    second = derive_specification_test_cases(
        [requirement], project_id="project-1", request_id="request-1",
        route="A", contribution_digest_sha256=DIGEST,
    )
    assert first == second
    assert len(first) == 2
    assert first[0].requirement_id == "FR-101"
    assert first[0].acceptance_criterion == "The API returns 200"
    assert first[1].acceptance_criterion == "The response contains an ID"
    assert first[0].test_case_id != first[1].test_case_id


def test_contribution_digest_change_changes_case_identity():
    requirement = {
        "requirement_id": "NFR-101",
        "acceptance_criteria": ["p95 latency is below 300 ms"],
        "verification_method": "Load test",
    }
    first = derive_specification_test_cases(
        [requirement], project_id="p", request_id="r", route="B",
        contribution_digest_sha256="a" * 64,
    )[0]
    second = derive_specification_test_cases(
        [requirement], project_id="p", request_id="r", route="B",
        contribution_digest_sha256="b" * 64,
    )[0]
    assert first.test_case_id != second.test_case_id


@pytest.mark.parametrize(
    "requirement",
    [
        {"requirement_id": "FR-101", "acceptance_criteria": [], "verification_method": "Automated"},
        {"requirement_id": "FR-101", "acceptance_criteria": ["Works"], "verification_method": ""},
    ],
)
def test_missing_acceptance_or_verification_method_fails_closed(requirement):
    with pytest.raises(SpecificationTestCaseError):
        derive_specification_test_cases(
            [requirement], project_id="p", request_id="r", route="A",
            contribution_digest_sha256=DIGEST,
        )


def test_rejects_invalid_route_and_digest():
    requirement = {
        "requirement_id": "FR-101",
        "acceptance_criteria": ["Works"],
        "verification_method": "Manual inspection",
    }
    with pytest.raises(SpecificationTestCaseError, match="route"):
        derive_specification_test_cases(
            [requirement], project_id="p", request_id="r", route="D",
            contribution_digest_sha256=DIGEST,
        )
    with pytest.raises(SpecificationTestCaseError, match="digest"):
        derive_specification_test_cases(
            [requirement], project_id="p", request_id="r", route="A",
            contribution_digest_sha256="not-a-digest",
        )



def _planned_case():
    return derive_specification_test_cases(
        [{
            "requirement_id": "FR-101",
            "acceptance_criteria": ["The API returns 200"],
            "verification_method": "Automated integration test",
        }],
        project_id="project-1", request_id="request-1", route="A",
        contribution_digest_sha256=DIGEST,
    )[0]


def test_allowlisted_runner_executes_typed_case_and_returns_validated_evidence():
    case = _planned_case()
    calls = []

    def runner(received):
        calls.append(received.test_case_id)
        return SpecificationVerificationOutcome(
            contract=SpecificationVerificationOutcome.CONTRACT,
            test_case_id=received.test_case_id,
            terminal_status="SUCCEEDED",
            result="PASS",
            evidence_content=b'{"assertions":1,"passed":1}',
            evidence_content_type="application/json",
        )

    registry = SpecificationVerificationRunnerRegistry({
        "scc.verification.runner.api-contract.v1": runner,
    })
    outcome = execute_specification_test_case(
        case, runner_id="scc.verification.runner.api-contract.v1",
        registry=registry,
    )
    assert calls == [case.test_case_id]
    assert outcome.result == "PASS"
    assert registry.runner_ids() == ("scc.verification.runner.api-contract.v1",)


def test_runner_registry_rejects_unregistered_runner_and_dynamic_code_strings():
    registry = SpecificationVerificationRunnerRegistry()
    case = _planned_case()
    with pytest.raises(SpecificationTestCaseError, match="not allowlisted"):
        execute_specification_test_case(
            case, runner_id="__import__('os').system('id')", registry=registry,
        )


def test_runner_outcome_rejects_detached_case_and_invalid_pass_state():
    case = _planned_case()
    registry = SpecificationVerificationRunnerRegistry({
        "scc.verification.runner.api-contract.v1": lambda _case:
            SpecificationVerificationOutcome(
                contract=SpecificationVerificationOutcome.CONTRACT,
                test_case_id="another-case",
                terminal_status="SUCCEEDED",
                result="PASS",
                evidence_content=b"ok",
                evidence_content_type="text/plain",
            )
    })
    with pytest.raises(SpecificationTestCaseError, match="detached"):
        execute_specification_test_case(
            case, runner_id="scc.verification.runner.api-contract.v1",
            registry=registry,
        )
    with pytest.raises(SpecificationTestCaseError, match="PASS requires"):
        SpecificationVerificationOutcome(
            contract=SpecificationVerificationOutcome.CONTRACT,
            test_case_id=case.test_case_id,
            terminal_status="FAILED",
            result="PASS",
            evidence_content=b"failure",
            evidence_content_type="text/plain",
        )


def test_runner_outcome_enforces_evidence_size_limit():
    case = _planned_case()
    with pytest.raises(SpecificationTestCaseError, match="1 MiB"):
        SpecificationVerificationOutcome(
            contract=SpecificationVerificationOutcome.CONTRACT,
            test_case_id=case.test_case_id,
            terminal_status="SUCCEEDED",
            result="PASS",
            evidence_content=b"x" * (1_048_577),
            evidence_content_type="application/octet-stream",
        )


def test_runtime_execution_identity_is_derived_from_native_cayu_task_not_runner():
    from opc_agents.specification_test_cases import (
        build_specification_verification_task_result,
    )

    case = _planned_case()
    outcome = SpecificationVerificationOutcome(
        contract=SpecificationVerificationOutcome.CONTRACT,
        test_case_id=case.test_case_id,
        terminal_status="SUCCEEDED",
        result="PASS",
        evidence_content=b'{"assertions":1,"passed":1}',
        evidence_content_type="application/json",
    )
    result = build_specification_verification_task_result(
        case, outcome, task_id="cayu-task-900",
        executor_id="cayu-worker-17", claim_generation=4,
    )
    assert result["runtime_execution_id"] == "cayu-task-900"
    assert result["task_id"] == "cayu-task-900"
    assert result["executor_id"] == "cayu-worker-17"
    assert result["claim_generation"] == 4
    assert "evidence_content" not in result
    assert "evidence_content_type" not in result


@pytest.mark.parametrize("generation", [True, 0, -1, "4"])
def test_verification_task_result_rejects_invalid_claim_generation(generation):
    from opc_agents.specification_test_cases import (
        build_specification_verification_task_result,
    )

    case = _planned_case()
    outcome = SpecificationVerificationOutcome(
        contract=SpecificationVerificationOutcome.CONTRACT,
        test_case_id=case.test_case_id,
        terminal_status="SUCCEEDED",
        result="PASS",
        evidence_content=b"ok",
        evidence_content_type="text/plain",
    )
    with pytest.raises(SpecificationTestCaseError, match="claim_generation"):
        build_specification_verification_task_result(
            case, outcome, task_id="task-1", executor_id="worker-1",
            claim_generation=generation,
        )


def test_section_identity_is_preserved_and_changes_case_identity():
    requirement = {
        "requirement_id": "FR-101",
        "section_id": "requirements_specification",
        "acceptance_criteria": ["The requirement is traceable to its section"],
        "verification_method": "Automated integration test",
    }
    requirements = derive_specification_test_cases(
        [requirement], project_id="p", request_id="r", route="A",
        contribution_digest_sha256=DIGEST,
    )[0]
    architecture = derive_specification_test_cases(
        [{**requirement, "section_id": "architecture_design"}],
        project_id="p", request_id="r", route="A",
        contribution_digest_sha256=DIGEST,
    )[0]
    assert requirements.section_id == "requirements_specification"
    assert requirements.canonical_payload()["section_id"] == "requirements_specification"
    assert requirements.test_case_id != architecture.test_case_id


def test_legacy_requirement_inherits_contribution_scope_and_empty_scope_is_omitted():
    requirement = {
        "requirement_id": "FR-101",
        "acceptance_criteria": ["Works"],
        "verification_method": "Manual inspection",
    }
    inherited = derive_specification_test_cases(
        [requirement], project_id="p", request_id="r", route="A",
        contribution_digest_sha256=DIGEST,
        default_section_id="requirements_specification",
    )[0]
    legacy = derive_specification_test_cases(
        [requirement], project_id="p", request_id="r", route="A",
        contribution_digest_sha256=DIGEST,
    )[0]
    assert inherited.section_id == "requirements_specification"
    assert "section_id" not in legacy.canonical_payload()
    assert inherited.test_case_id != legacy.test_case_id


def test_invalid_requirement_section_identity_fails_closed():
    requirement = {
        "requirement_id": "FR-101",
        "section_id": 42,
        "acceptance_criteria": ["Works"],
        "verification_method": "Manual inspection",
    }
    with pytest.raises(SpecificationTestCaseError, match="section_id"):
        derive_specification_test_cases(
            [requirement], project_id="p", request_id="r", route="A",
            contribution_digest_sha256=DIGEST,
        )
