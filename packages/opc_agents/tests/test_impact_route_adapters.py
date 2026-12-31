from dataclasses import replace

import pytest

from opc_agents.impact_analysis import (
    ImpactAsset, ImpactAssessmentError, build_impact_assessment,
)
from opc_agents.impact_route_adapters import (
    impact_input_from_route_b, impact_input_from_route_c,
)
from opc_agents.route_b import (
    STAGE_DEFINITIONS as B_STAGES, RouteBEvidence, RouteBChange, RouteBInput,
    RouteBDecision, InterventionStrategy, build_route_b_dossier, record_route_b_review,
)
from opc_agents.route_c import (
    STAGE_DEFINITIONS as C_STAGES, RouteCStageInput, RouteCWorkstream,
    build_route_c_dossier, record_route_c_review,
)


BASELINE = (
    ImpactAsset("asset-legacy-core", "service", "v2", "HIGH"),
    ImpactAsset("asset-shared-auth", "service", "v4", "MEDIUM", ("asset-legacy-core",)),
)
BASELINE_DIGEST = "b" * 64


def _b_input(stage, previous=None, review=None):
    deliverables = {
        key: f"Documented {key} with scope, owner and measurable outcome"
        for key in B_STAGES[stage]["deliverables"]
    }
    evidence = tuple(
        RouteBEvidence(f"E-{stage}-{i}", f"Evidence for {key}",
            f"artifact://{stage}/{key}", "2026-12-18T10:00:00+00:00",
            "repository inspection", "VERIFIED")
        for i, key in enumerate(B_STAGES[stage]["deliverables"], 1)
    )
    refs = {key: (f"artifact://{stage}/{key}",) for key in B_STAGES[stage]["deliverables"]}
    changes = ()
    if stage == 5:
        changes = (RouteBChange(
            "CHG-001", "Update legacy core", "component:core", "v2", "v3",
            "owner:core", ("asset-legacy-core",),
            ("artifact://test:core:001",), "rollback:core:v2", False,
        ),)
        evidence += (RouteBEvidence(
            "E-5-TEST", "Core regression", "artifact://test:core:001",
            "2026-12-18T10:05:00+00:00", "pytest execution record", "VERIFIED",
        ),)
    return RouteBInput(
        stage=stage, project_id="PRJ-X", request_id="REQ-X",
        product_id="PROD-X", product_version="v2", previous_dossier=previous,
        previous_review=review, deliverables=deliverables,
        deliverable_evidence_refs=refs, evidence=evidence, changes=changes,
        risks=("Risk assessed",), dependencies=("Dependency assessed",),
        acceptance_criteria=("Acceptance checked against evidence",),
        selected_strategy=InterventionStrategy.MODERNIZE.value if stage == 3 else "",
    )


def _accepted_b5():
    previous = review = None
    for stage in range(1, 6):
        dossier = build_route_b_dossier(_b_input(stage, previous, review))
        review = record_route_b_review(
            dossier, review_id=f"REV-B{stage}", decision=RouteBDecision.ACCEPTED,
            reviewer_ref="scc:reviewer", reviewed_digest_sha256=dossier.digest_sha256,
        )
        previous = dossier
    return previous, review


WORKSTREAMS = (
    RouteCWorkstream("new-api", "NEW", "owner:new", "Build new API"),
    RouteCWorkstream("legacy-core", "EXISTING", "owner:legacy", "Maintain core",
                     existing_asset_id="asset-legacy-core"),
    RouteCWorkstream("shared-auth", "SHARED", "owner:platform", "Shared auth",
                     ("new-api", "legacy-core"), "owner:provider", "owner:consumer",
                     "asset-shared-auth"),
)


def _accepted_c1():
    stage = 1
    data = RouteCStageInput(
        stage=stage, project_id="PRJ-X", request_id="REQ-X",
        workstreams=WORKSTREAMS,
        deliverables={key: f"Documented output for {key}, with owner and acceptance evidence."
                      for key in C_STAGES[stage]["deliverables"]},
        evidence_refs={key: (f"evidence://C1/{key}",)
                       for key in C_STAGES[stage]["deliverables"]},
    )
    dossier = build_route_c_dossier(data)
    review = record_route_c_review(
        dossier, review_id="REV-C1", decision="ACCEPTED", reviewer_ref="scc:reviewer",
        reviewed_digest_sha256=dossier.digest_sha256,
    )
    return dossier, review


def test_route_b_adapter_requires_exact_accepted_b5_and_maps_changes():
    dossier, review = _accepted_b5()
    data = impact_input_from_route_b(
        dossier, review, baseline_version="baseline-7",
        baseline_digest_sha256=BASELINE_DIGEST, baseline_assets=BASELINE,
    )
    result = build_impact_assessment(data)
    assert result.direct_asset_ids == ("asset-legacy-core",)
    assert result.impacted_asset_ids == ("asset-legacy-core", "asset-shared-auth")
    assert result.evidence_status == "REFERENCED_NOT_VERIFIED"


def test_route_b_adapter_rejects_asset_not_in_baseline():
    dossier, review = _accepted_b5()
    bad = replace(dossier, changes=[{
        **dossier.changes[0], "affected_assets": ["not-in-baseline"]
    }])
    # The modified dossier no longer has a valid digest and must fail before mapping.
    with pytest.raises(ImpactAssessmentError, match="valid Route B stage 5"):
        impact_input_from_route_b(
            bad, review, baseline_version="baseline-7",
            baseline_digest_sha256=BASELINE_DIGEST, baseline_assets=BASELINE,
        )


def test_route_c_adapter_maps_existing_assets_without_inventing_edges():
    dossier, review = _accepted_c1()
    data = impact_input_from_route_c(
        dossier, review, baseline_version="baseline-7",
        baseline_digest_sha256=BASELINE_DIGEST, baseline_assets=BASELINE,
    )
    assert {change.target_asset_ids[0] for change in data.changes} == {
        "asset-legacy-core", "asset-shared-auth",
    }
    assert all(change.external_effect is False for change in data.changes)
    assert build_impact_assessment(data).impacted_asset_ids == (
        "asset-legacy-core", "asset-shared-auth",
    )


def test_route_c_adapter_rejects_unmapped_existing_asset():
    dossier, review = _accepted_c1()
    bad_workstreams = [dict(item) for item in dossier.workstreams]
    bad_workstreams[1]["existing_asset_id"] = "unknown-asset"
    bad = replace(dossier, workstreams=bad_workstreams)
    # Tampering invalidates the dossier digest; the adapter must fail closed.
    with pytest.raises(ImpactAssessmentError, match="valid Route C dossier"):
        impact_input_from_route_c(
            bad, review, baseline_version="baseline-7",
            baseline_digest_sha256=BASELINE_DIGEST, baseline_assets=BASELINE,
        )


def test_route_b_adapter_rejects_non_accepted_review():
    dossier, review = _accepted_b5()
    conditional = record_route_b_review(
        dossier, review_id="REV-B5-COND",
        decision=RouteBDecision.ACCEPTED_WITH_CONDITIONS,
        reviewer_ref="scc:reviewer", reviewed_digest_sha256=dossier.digest_sha256,
        conditions=("Resolve residual risk",),
    )
    with pytest.raises(ImpactAssessmentError, match="exact SCC ACCEPTED"):
        impact_input_from_route_b(
            dossier, conditional, baseline_version="baseline-7",
            baseline_digest_sha256=BASELINE_DIGEST, baseline_assets=BASELINE,
        )


def test_route_b_adapter_rejects_valid_change_target_missing_from_baseline():
    dossier, review = _accepted_b5()
    with pytest.raises(ImpactAssessmentError, match="absent from the supplied baseline"):
        impact_input_from_route_b(
            dossier, review, baseline_version="baseline-7",
            baseline_digest_sha256=BASELINE_DIGEST,
            baseline_assets=(ImpactAsset("different-asset", "service", "v1", "LOW"),),
        )


def test_route_c_adapter_rejects_existing_asset_missing_from_baseline():
    dossier, review = _accepted_c1()
    with pytest.raises(ImpactAssessmentError, match="absent from the supplied baseline"):
        impact_input_from_route_c(
            dossier, review, baseline_version="baseline-7",
            baseline_digest_sha256=BASELINE_DIGEST,
            baseline_assets=(ImpactAsset("different-asset", "service", "v1", "LOW"),),
        )
