import pytest

from opc_agents.specification_test_cases import (
    SpecificationTestCaseError,
    derive_specification_test_cases,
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
