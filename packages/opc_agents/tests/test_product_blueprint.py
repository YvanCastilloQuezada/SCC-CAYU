import pytest
from dataclasses import replace
from opc_agents.product_blueprint import (
    ArchitectureComponent, BlueprintInput, BlueprintStatus, GateStatus,
    ProductRequirement, ProductUser, ViabilityAssessment,
    BlueprintValidationError, build_product_blueprint, verify_product_blueprint,
)

def sample_input(**overrides):
    values = dict(
        project_id="PRJ-001", request_id="REQ-001", product_name="SaaS BIM",
        problem_statement="Small practices lack coordinated BIM workflows.",
        value_proposition="Reduce coordination effort with an integrated workspace.",
        target_users=(ProductUser("Small architecture firms", "Fragmented BIM files", "Coordinated delivery"),),
        in_scope=("Project workspace", "Model issue tracking"), out_of_scope=("Native authoring engine",),
        requirements=(ProductRequirement("REQ-F-001", "Create project workspace", "MUST",
            "Core workflow", ("A user can create a project", "Project has an owner")),),
        architecture=(ArchitectureComponent("web", "User interface", ("HTTPS API",), ("api",)),
                      ArchitectureComponent("api", "Application services", ("REST",), ())),
        key_user_journeys=("Create project and invite collaborators",),
        constraints=("Initial release is web-based",), assumptions=("Users have internet access",),
        risks=("Adoption requires onboarding",), open_questions=(),
        viability=ViabilityAssessment(GateStatus.VALIDATED, GateStatus.VALIDATED,
            GateStatus.VALIDATED, GateStatus.VALIDATED, "GO", "SCC-DOSSIER-001"),
        evidence_refs=("market-study:001", "technical-spike:002"))
    values.update(overrides)
    return BlueprintInput(**values)

def test_stage3_ready_requires_all_prerequisites_and_human_acceptance():
    bp = build_product_blueprint(sample_input())
    assert bp.stage == 3
    assert bp.status == BlueprintStatus.READY_FOR_SCC_REVIEW.value
    assert bp.human_acceptance_required is True
    assert bp.funding_authorized is False
    assert verify_product_blueprint(bp)

def test_pivot_requires_revision():
    v = ViabilityAssessment(GateStatus.VALIDATED, GateStatus.VALIDATED,
        GateStatus.VALIDATED, GateStatus.VALIDATED, "PIVOT", "DOSSIER")
    assert build_product_blueprint(sample_input(viability=v)).status == BlueprintStatus.REVISION_REQUIRED.value

def test_no_go_blocks_blueprint():
    v = ViabilityAssessment(GateStatus.VALIDATED, GateStatus.VALIDATED,
        GateStatus.VALIDATED, GateStatus.VALIDATED, "NO_GO", "DOSSIER")
    bp = build_product_blueprint(sample_input(viability=v))
    assert bp.status == BlueprintStatus.BLOCKED.value
    assert bp.funding_authorized is False

def test_conditional_viability_prevents_ready_status():
    v = ViabilityAssessment(GateStatus.CONDITIONAL, GateStatus.VALIDATED,
        GateStatus.VALIDATED, GateStatus.VALIDATED, "GO", "DOSSIER")
    bp = build_product_blueprint(sample_input(viability=v))
    assert bp.status == BlueprintStatus.REVISION_REQUIRED.value

def test_requirement_requires_acceptance_criteria():
    req = ProductRequirement("REQ-X", "Feature", "MUST", "Reason", ())
    with pytest.raises(BlueprintValidationError):
        build_product_blueprint(sample_input(requirements=(req,)))

def test_unknown_architecture_dependency_rejected():
    with pytest.raises(BlueprintValidationError):
        build_product_blueprint(sample_input(architecture=(ArchitectureComponent("web", "UI", (), ("missing",)),)))

def test_duplicate_requirement_ids_rejected():
    req = ProductRequirement("REQ-F-001", "Other feature", "SHOULD", "Reason", ("Works",))
    with pytest.raises(BlueprintValidationError):
        build_product_blueprint(sample_input(requirements=(sample_input().requirements[0], req)))

def test_digest_detects_tampering():
    bp = build_product_blueprint(sample_input())
    assert verify_product_blueprint(bp)
    assert not verify_product_blueprint(replace(bp, product_name="Tampered"))

def test_non_functional_requirements_are_explicitly_typed():
    req = ProductRequirement("NFR-001", "API availability", "MUST", "Reliability",
        ("Monthly availability target is documented",), "NON_FUNCTIONAL")
    bp = build_product_blueprint(sample_input(requirements=(req,)))
    assert bp.requirements[0]["requirement_type"] == "NON_FUNCTIONAL"

def test_architecture_dependency_cycles_are_rejected():
    arch = (
        ArchitectureComponent("web", "UI", (), ("api",)),
        ArchitectureComponent("api", "Services", (), ("web",)),
    )
    with pytest.raises(BlueprintValidationError, match="cycle"):
        build_product_blueprint(sample_input(architecture=arch))
