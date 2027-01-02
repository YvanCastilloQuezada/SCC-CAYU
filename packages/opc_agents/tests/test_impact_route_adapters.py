from dataclasses import replace

import pytest

from opc_agents.impact_analysis import (
    ImpactAsset, ImpactAssessmentError, build_impact_assessment,
)
from opc_agents.impact_route_adapters import (
    impact_input_from_route_b, impact_input_from_route_c,
    impact_input_from_approved_route_b,
)
from opc_agents.route_b import (
    STAGE_DEFINITIONS as B_STAGES, RouteBEvidence, RouteBChange, RouteBInput,
    RouteBDecision, InterventionStrategy, build_route_b_dossier, record_route_b_review,
)
from scc_core.project_director import ProjectDirectorStore
from scc_core.store import SQLiteStore

from opc_agents.route_c import (
    STAGE_DEFINITIONS as C_STAGES, RouteCStageInput, RouteCWorkstream,
    build_route_c_dossier, record_route_c_review,
)


BASELINE = (
    ImpactAsset("asset-legacy-core", "service", "v2", "HIGH"),
    ImpactAsset("asset-shared-auth", "service", "v4", "MEDIUM", ("asset-legacy-core",)),
)
BASELINE_DIGEST = "b" * 64


def _b_input(stage, previous=None, review=None, project_id="PRJ-X"):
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
        stage=stage, project_id=project_id, request_id="REQ-X",
        product_id="PROD-X", product_version="v2", previous_dossier=previous,
        previous_review=review, deliverables=deliverables,
        deliverable_evidence_refs=refs, evidence=evidence, changes=changes,
        risks=("Risk assessed",), dependencies=("Dependency assessed",),
        acceptance_criteria=("Acceptance checked against evidence",),
        selected_strategy=InterventionStrategy.MODERNIZE.value if stage == 3 else "",
    )


def _accepted_b5(project_id="PRJ-X"):
    previous = review = None
    for stage in range(1, 6):
        dossier = build_route_b_dossier(_b_input(stage, previous, review, project_id))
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



def test_approved_route_b_resolves_only_scc_approved_inventory(tmp_path):
    database = tmp_path / "scc.sqlite3"
    core = SQLiteStore(database)
    project = core.create_project("Governed P3 project")
    director = ProjectDirectorStore(database)
    content = {
        "impact_inventory": {
            "contract": "scc.project.impact_inventory",
            "version": 1,
            "assets": [
                {
                    "asset_id": "asset-legacy-core",
                    "asset_type": "service",
                    "version": "v2",
                    "criticality": "HIGH",
                    "dependency_asset_ids": [],
                    "owner_ref": "team:core",
                    "evidence_refs": ["artifact://core/inventory"],
                },
                {
                    "asset_id": "asset-shared-auth",
                    "asset_type": "service",
                    "version": "v4",
                    "criticality": "MEDIUM",
                    "dependency_asset_ids": ["asset-legacy-core"],
                    "owner_ref": "team:platform",
                    "evidence_refs": ["artifact://auth/inventory"],
                },
            ],
        }
    }
    baseline = director.create_baseline_revision(
        project_id=project.project_id, content=content, created_by="author",
    )
    dossier, review = _accepted_b5(project.project_id)
    with pytest.raises(ImpactAssessmentError, match="Approved project baseline"):
        impact_input_from_approved_route_b(
            dossier, review, director=director, baseline_id=baseline.baseline_id,
        )
    director.approve_baseline_revision(
        project_id=project.project_id, baseline_id=baseline.baseline_id, approved_by="owner",
    )
    data = impact_input_from_approved_route_b(
        dossier, review, director=director, baseline_id=baseline.baseline_id,
    )
    assert data.baseline_version.endswith(":1")
    assert data.baseline_digest_sha256 == director.get_approved_baseline(
        project_id=project.project_id, baseline_id=baseline.baseline_id,
    ).content_digest
    assert {asset.asset_id for asset in data.assets} == {
        "asset-legacy-core", "asset-shared-auth",
    }



def test_approved_route_c_resolves_only_scc_approved_inventory(tmp_path):
    from opc_agents.impact_route_adapters import impact_input_from_approved_route_c

    database = tmp_path / "scc-route-c.sqlite3"
    core = SQLiteStore(database)
    project = core.create_project("Governed P3 Route C project")
    director = ProjectDirectorStore(database)
    content = {
        "impact_inventory": {
            "contract": "scc.project.impact_inventory",
            "version": 1,
            "assets": [
                {
                    "asset_id": "asset-legacy-core",
                    "asset_type": "service",
                    "version": "v2",
                    "criticality": "HIGH",
                    "dependency_asset_ids": [],
                    "owner_ref": "team:core",
                    "evidence_refs": ["artifact://core/inventory"],
                },
                {
                    "asset_id": "asset-shared-auth",
                    "asset_type": "service",
                    "version": "v4",
                    "criticality": "MEDIUM",
                    "dependency_asset_ids": ["asset-legacy-core"],
                    "owner_ref": "team:platform",
                    "evidence_refs": ["artifact://auth/inventory"],
                },
            ],
        }
    }
    baseline = director.create_baseline_revision(
        project_id=project.project_id, content=content, created_by="author",
    )
    dossier, review = _accepted_c1()
    dossier = replace(dossier, project_id=project.project_id)
    # Rebuild the signed dossier/review under the actual SCC project scope.
    stage_data = RouteCStageInput(
        stage=1, project_id=project.project_id, request_id="REQ-X",
        workstreams=WORKSTREAMS,
        deliverables={
            key: f"Documented output for {key}, with owner and acceptance evidence."
            for key in C_STAGES[1]["deliverables"]
        },
        evidence_refs={
            key: (f"evidence://C1/{key}",) for key in C_STAGES[1]["deliverables"]
        },
    )
    dossier = build_route_c_dossier(stage_data)
    review = record_route_c_review(
        dossier, review_id="REV-C1-GOV", decision="ACCEPTED",
        reviewer_ref="scc:reviewer", reviewed_digest_sha256=dossier.digest_sha256,
    )
    with pytest.raises(ImpactAssessmentError, match="SCC approved impact baseline is invalid"):
        impact_input_from_approved_route_c(
            dossier, review, director=director, baseline_id=baseline.baseline_id,
        )
    director.approve_baseline_revision(
        project_id=project.project_id, baseline_id=baseline.baseline_id, approved_by="owner",
    )
    data = impact_input_from_approved_route_c(
        dossier, review, director=director, baseline_id=baseline.baseline_id,
    )
    assert data.baseline_version.endswith(":1")
    assert data.baseline_digest_sha256 == director.get_approved_baseline(
        project_id=project.project_id, baseline_id=baseline.baseline_id,
    ).content_digest
    assert {asset.asset_id for asset in data.assets} == {
        "asset-legacy-core", "asset-shared-auth",
    }
    assert {change.change_type for change in data.changes} == {
        "ROUTE_C_EXISTING", "ROUTE_C_SHARED",
    }
