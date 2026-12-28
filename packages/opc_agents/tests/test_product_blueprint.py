import pytest
from dataclasses import replace
from lifecycle_fixtures import approved_stage2
from opc_agents.product_blueprint import (
    ArchitectureComponent, BlueprintInput, BlueprintStatus, GateStatus,
    ProductRequirement, ProductUser, ViabilityAssessment,
    BlueprintValidationError, ReviewDecision, build_product_blueprint, verify_product_blueprint,
    record_blueprint_review, verify_blueprint_review,
    blueprint_to_dict, verify_product_blueprint_payload,
)

def sample_input(**overrides):
    stage2_dossier, stage2_review = approved_stage2()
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
        preinvestment_dossier=stage2_dossier, preinvestment_review=stage2_review,
        viability=ViabilityAssessment(GateStatus.VALIDATED, GateStatus.VALIDATED,
            GateStatus.VALIDATED, GateStatus.VALIDATED, "GO", stage2_dossier.digest_sha256),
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

def test_stage3_cannot_override_stage2_pivot_recommendation():
    data = sample_input()
    v = ViabilityAssessment(GateStatus.VALIDATED, GateStatus.VALIDATED,
        GateStatus.VALIDATED, GateStatus.VALIDATED, "PIVOT", data.preinvestment_dossier.digest_sha256)
    with pytest.raises(BlueprintValidationError, match="recommendation differs from approved Stage 2"):
        build_product_blueprint(replace(data, viability=v))

def test_stage3_cannot_override_stage2_no_go_recommendation():
    data = sample_input()
    v = ViabilityAssessment(GateStatus.VALIDATED, GateStatus.VALIDATED,
        GateStatus.VALIDATED, GateStatus.VALIDATED, "NO_GO", data.preinvestment_dossier.digest_sha256)
    with pytest.raises(BlueprintValidationError, match="differs from approved Stage 2"):
        build_product_blueprint(replace(data, viability=v))

def test_stage3_cannot_override_stage2_viability_status():
    data = sample_input()
    v = ViabilityAssessment(GateStatus.CONDITIONAL, GateStatus.VALIDATED,
        GateStatus.VALIDATED, GateStatus.VALIDATED, "GO", data.preinvestment_dossier.digest_sha256)
    with pytest.raises(BlueprintValidationError, match="viability differs from approved Stage 2 assessment"):
        build_product_blueprint(replace(data, viability=v))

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


def test_malformed_collection_shapes_are_rejected_cleanly():
    with pytest.raises(BlueprintValidationError, match="list or tuple"):
        build_product_blueprint(sample_input(target_users="not-a-user-list"))
    with pytest.raises(BlueprintValidationError, match="list or tuple"):
        build_product_blueprint(sample_input(requirements="not-a-requirement-list"))


def test_invalid_nested_record_type_is_rejected():
    with pytest.raises(BlueprintValidationError, match="ProductUser"):
        build_product_blueprint(sample_input(target_users=("not-a-user",)))


def test_requirement_user_and_evidence_traceability_is_serialized():
    req = ProductRequirement(
        "REQ-F-001", "Create workspace", "MUST", "Core workflow",
        ("Workspace is created",), source_user_segments=("Small architecture firms",),
        evidence_refs=("interview:004",),
    )
    bp = build_product_blueprint(sample_input(requirements=(req,)))
    assert bp.requirements[0]["source_user_segments"] == ["Small architecture firms"]
    assert bp.requirements[0]["evidence_refs"] == ["interview:004"]


def test_unknown_requirement_user_segment_is_rejected():
    req = ProductRequirement(
        "REQ-F-001", "Create workspace", "MUST", "Core workflow",
        ("Workspace is created",), source_user_segments=("Unknown segment",),
    )
    with pytest.raises(BlueprintValidationError, match="unknown user segments"):
        build_product_blueprint(sample_input(requirements=(req,)))


def test_architecture_requirement_traceability_rejects_unknown_ids():
    arch = (ArchitectureComponent("web", "UI", (), (), ("REQ-MISSING",)),)
    with pytest.raises(BlueprintValidationError, match="unknown requirements"):
        build_product_blueprint(sample_input(architecture=arch))


def test_scope_cannot_overlap():
    with pytest.raises(BlueprintValidationError, match="both in and out"):
        build_product_blueprint(sample_input(
            in_scope=("Project workspace",), out_of_scope=("Project workspace",)
        ))


def test_scc_acceptance_is_separate_and_bound_to_exact_blueprint_digest():
    bp = build_product_blueprint(sample_input())
    review = record_blueprint_review(
        bp, review_id="REV-001", decision=ReviewDecision.ACCEPTED,
        reviewer_ref="scc-user:123", reviewed_digest_sha256=bp.digest_sha256,
    )
    assert review.funding_authorized is False
    assert verify_blueprint_review(review, bp)
    assert not verify_blueprint_review(review, replace(bp, product_name="Changed"))


def test_scc_acceptance_rejects_stale_blueprint_digest():
    bp = build_product_blueprint(sample_input())
    with pytest.raises(BlueprintValidationError, match="not bound"):
        record_blueprint_review(
            bp, review_id="REV-002", decision=ReviewDecision.ACCEPTED,
            reviewer_ref="scc-user:123", reviewed_digest_sha256="stale",
        )


def test_scc_cannot_accept_blueprint_that_did_not_pass_entry_gates():
    data = sample_input()
    v = ViabilityAssessment(
        GateStatus.CONDITIONAL, GateStatus.VALIDATED, GateStatus.VALIDATED,
        GateStatus.VALIDATED, "GO", data.preinvestment_dossier.digest_sha256,
    )
    with pytest.raises(BlueprintValidationError, match="viability differs from approved Stage 2"):
        build_product_blueprint(replace(data, viability=v))


def test_conditional_scc_acceptance_requires_conditions():
    bp = build_product_blueprint(sample_input())
    with pytest.raises(BlueprintValidationError, match="requires at least one condition"):
        record_blueprint_review(
            bp, review_id="REV-004", decision=ReviewDecision.ACCEPTED_WITH_CONDITIONS,
            reviewer_ref="scc-user:123", reviewed_digest_sha256=bp.digest_sha256,
        )


def test_rejection_requires_reason():
    bp = build_product_blueprint(sample_input())
    with pytest.raises(BlueprintValidationError, match="requires a reason"):
        record_blueprint_review(
            bp, review_id="REV-005", decision=ReviewDecision.REJECTED,
            reviewer_ref="scc-user:123", reviewed_digest_sha256=bp.digest_sha256,
        )



def test_requirement_dependency_cycles_are_rejected():
    first = ProductRequirement(
        "REQ-F-001", "Create workspace", "MUST", "Core workflow",
        ("Workspace is created",), depends_on=("REQ-F-002",),
    )
    second = ProductRequirement(
        "REQ-F-002", "Assign workspace owner", "MUST", "Ownership",
        ("An owner is assigned",), depends_on=("REQ-F-001",),
    )
    with pytest.raises(BlueprintValidationError, match="requirement dependency cycle"):
        build_product_blueprint(sample_input(requirements=(first, second)))


def test_requirement_dependencies_must_resolve_to_existing_ids():
    req = ProductRequirement(
        "REQ-F-001", "Create workspace", "MUST", "Core workflow",
        ("Workspace is created",), depends_on=("REQ-F-999",),
    )
    with pytest.raises(BlueprintValidationError, match="depends on unknown requirements"):
        build_product_blueprint(sample_input(requirements=(req,)))


def test_serialized_blueprint_payload_readback_verifies_digest_and_traces():
    bp = build_product_blueprint(sample_input())
    payload = blueprint_to_dict(bp)
    assert verify_product_blueprint_payload(payload)
    assert payload["requirements"][0]["verification_method"] == ""
    assert payload["requirements"][0]["component_refs"] == []
    assert payload["requirements"][0]["depends_on"] == []

    for field, value in (
        ("verification_method", "Manual inspection"),
        ("component_refs", ["unknown-component"]),
        ("depends_on", ["REQ-F-999"]),
    ):
        changed = dict(payload)
        changed["requirements"] = [dict(item) for item in payload["requirements"]]
        changed["requirements"][0][field] = value
        assert not verify_product_blueprint_payload(changed)

    changed_digest = dict(payload)
    changed_digest["digest_sha256"] = "0" * 64
    assert not verify_product_blueprint_payload(changed_digest)
