import pytest

from opc_agents.specification_verification import (
    SpecificationVerificationError,
    SpecificationVerificationLink,
    covered_requirement_ids,
    validate_verification_links,
)


def link(**overrides):
    values = {
        "verification_id": "verification-001",
        "project_id": "project-001",
        "request_id": "request-001",
        "route": "A",
        "requirement_id": "FR-001",
        "contribution_digest_sha256": "a" * 64,
        "task_id": "task-001",
        "test_case_id": "test-001",
        "runtime_execution_id": "execution-001",
        "artifact_id": "artifact-001",
        "evidence_digest_sha256": "b" * 64,
        "result": "PASS",
    }
    values.update(overrides)
    return SpecificationVerificationLink(**values)


def test_verification_link_has_stable_digest_and_pass_coverage():
    item = link()
    assert item.satisfies_requirement is True
    assert item.digest_sha256 == link().digest_sha256
    grouped = validate_verification_links(
        [item],
        project_id="project-001",
        request_id="request-001",
        route="A",
        requirement_ids=["FR-001", "NFR-001"],
    )
    assert covered_requirement_ids(grouped) == ("FR-001",)


@pytest.mark.parametrize("result", ["FAIL", "BLOCKED"])
def test_failed_or_blocked_verification_does_not_cover_requirement(result):
    item = link(result=result)
    grouped = validate_verification_links(
        [item],
        project_id="project-001",
        request_id="request-001",
        route="A",
        requirement_ids=["FR-001"],
    )
    assert covered_requirement_ids(grouped) == ()


def test_verification_link_rejects_invalid_digest():
    with pytest.raises(SpecificationVerificationError, match="SHA-256"):
        link(evidence_digest_sha256="not-a-digest")


def test_verification_link_rejects_unknown_result():
    with pytest.raises(SpecificationVerificationError, match="result"):
        link(result="ACCEPTED")


def test_verification_set_rejects_cross_request_identity():
    with pytest.raises(SpecificationVerificationError, match="mismatch"):
        validate_verification_links(
            [link(request_id="request-other")],
            project_id="project-001",
            request_id="request-001",
            route="A",
            requirement_ids=["FR-001"],
        )


def test_verification_set_rejects_unknown_requirement():
    with pytest.raises(SpecificationVerificationError, match="unknown requirement"):
        validate_verification_links(
            [link(requirement_id="FR-999")],
            project_id="project-001",
            request_id="request-001",
            route="A",
            requirement_ids=["FR-001"],
        )


def test_verification_set_rejects_duplicate_verification_ids():
    with pytest.raises(SpecificationVerificationError, match="verification IDs"):
        validate_verification_links(
            [link(), link(task_id="task-002", test_case_id="test-002")],
            project_id="project-001",
            request_id="request-001",
            route="A",
            requirement_ids=["FR-001"],
        )


def test_verification_set_rejects_duplicate_task_test_pair():
    with pytest.raises(SpecificationVerificationError, match="task/test case pairs"):
        validate_verification_links(
            [link(), link(verification_id="verification-002")],
            project_id="project-001",
            request_id="request-001",
            route="A",
            requirement_ids=["FR-001"],
        )


def test_missing_verification_does_not_imply_coverage():
    grouped = validate_verification_links(
        [],
        project_id="project-001",
        request_id="request-001",
        route="A",
        requirement_ids=["FR-001"],
    )
    assert covered_requirement_ids(grouped) == ()
