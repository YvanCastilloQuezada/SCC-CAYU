from __future__ import annotations

import pytest

from opc_agents.specification_contribution import (
    Contribution,
    ContributionError,
    Requirement,
    SourceRef,
    contribution_digest,
    validate_contribution,
)


def _valid_contribution(route: str = "A", workstream_id: str | None = None) -> Contribution:
    sources = (
        SourceRef(source_id="src-1", source_ref="docs/brief.md", content_digest="a" * 64),
        SourceRef(source_id="src-2", source_ref="docs/spec.md", content_digest="b" * 64),
    )
    requirements = (
        Requirement(
            requirement_id="R1",
            text="The calculator must evaluate arithmetic expressions.",
            source_ref="docs/brief.md",
            acceptance_criterion="Arithmetic expressions evaluate to the correct result.",
            verification_method="unit test",
        ),
        Requirement(
            requirement_id="R2",
            text="The calculator must evaluate scientific functions.",
            source_ref="docs/spec.md",
            acceptance_criterion="Scientific functions evaluate to the correct result.",
            verification_method="unit test",
            depends_on=("R1",),
        ),
    )
    return Contribution(
        contribution_id="contrib-1",
        project_id="p-1",
        request_id="r-1",
        route=route,
        section_id="section-1",
        specialist_agent_id="opc.strategy",
        requirements=requirements,
        sources=sources,
        workstream_id=workstream_id,
    )


def test_contribution_validates_unique_requirement_ids():
    c = _valid_contribution()
    broken = Contribution(
        contribution_id=c.contribution_id,
        project_id=c.project_id,
        request_id=c.request_id,
        route=c.route,
        section_id=c.section_id,
        specialist_agent_id=c.specialist_agent_id,
        requirements=(
            Requirement("R1", "x", "docs/brief.md", "y", "unit test"),
            Requirement("R1", "z", "docs/brief.md", "w", "unit test"),
        ),
        sources=c.sources,
    )
    with pytest.raises(ContributionError, match="duplicate requirement_id"):
        validate_contribution(broken)


def test_contribution_requires_acceptance_and_verification():
    c = _valid_contribution()
    bad = Contribution(
        contribution_id=c.contribution_id,
        project_id=c.project_id,
        request_id=c.request_id,
        route=c.route,
        section_id=c.section_id,
        specialist_agent_id=c.specialist_agent_id,
        requirements=(
            Requirement("R1", "text", "docs/brief.md", "", "unit test"),
        ),
        sources=c.sources,
    )
    with pytest.raises(ContributionError, match="acceptance_criterion is required"):
        validate_contribution(bad)


def test_contribution_dependency_must_exist():
    c = _valid_contribution()
    bad = Contribution(
        contribution_id=c.contribution_id,
        project_id=c.project_id,
        request_id=c.request_id,
        route=c.route,
        section_id=c.section_id,
        specialist_agent_id=c.specialist_agent_id,
        requirements=(
            Requirement("R1", "text", "docs/brief.md", "criterion", "unit test", depends_on=("R404",)),
        ),
        sources=c.sources,
    )
    with pytest.raises(ContributionError, match="depends_on unknown requirement"):
        validate_contribution(bad)


def test_contribution_digest_is_deterministic():
    c1 = _valid_contribution()
    c2 = _valid_contribution()
    assert contribution_digest(c1) == contribution_digest(c2)
    c3 = _valid_contribution()
    c3 = Contribution(
        contribution_id=c3.contribution_id,
        project_id=c3.project_id,
        request_id=c3.request_id,
        route=c3.route,
        section_id=c3.section_id,
        specialist_agent_id=c3.specialist_agent_id,
        requirements=c3.requirements,
        sources=c3.sources,
        workstream_id="ws-1",
    )
    assert contribution_digest(c3) != contribution_digest(c1)


def test_contribution_route_c_requires_workstream():
    c = _valid_contribution(route="C", workstream_id=None)
    with pytest.raises(ContributionError, match="Route C contribution requires a workstream_id"):
        validate_contribution(c)


def test_contribution_route_a_does_not_require_workstream():
    c = _valid_contribution(route="A", workstream_id=None)
    validated = validate_contribution(c)
    assert validated.digest_sha256 == contribution_digest(c)
