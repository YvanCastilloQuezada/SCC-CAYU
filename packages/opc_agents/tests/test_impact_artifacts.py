import asyncio
import hashlib

import pytest

pytest.importorskip("cayu.artifacts")

from cayu.artifacts import LocalArtifactStore

from opc_agents.impact_analysis import (
    ImpactAsset, ImpactChange, ImpactAssessmentInput, build_impact_assessment,
)
from opc_agents.impact_artifacts import (
    persist_impact_assessment, record_impact_assessment_qcid,
    verify_impact_assessment_independently,
    require_impact_assessment_independent_pass,
)
from scc_core.errors import NotFoundError, ValidationError
from scc_core.quality_director import QualityDirectorStore
from scc_core.store import SQLiteStore


def _assessment(*, description="Update API"):
    return build_impact_assessment(ImpactAssessmentInput(
        project_id="PROJECT-P3-ARTIFACT",
        request_id="REQ-P3-ARTIFACT",
        baseline_version="baseline-p3:1",
        baseline_digest_sha256="a" * 64,
        snapshot_id="snapshot-p3",
        snapshot_digest_sha256="b" * 64,
        assets=(
            ImpactAsset("service-api", "service", "v1", "HIGH",
                        owner_ref="team:platform",
                        evidence_refs=("artifact://inventory/api",)),
            ImpactAsset("database-main", "database", "v1", "CRITICAL",
                        ("service-api",), "team:data",
                        ("artifact://inventory/database",)),
        ),
        changes=(
            ImpactChange("change-api", description, ("service-api",),
                         "ROUTE_B_CHANGE", ("artifact://tests/api",)),
        ),
    ))


def test_p3_report_is_published_and_read_back_with_exact_digest(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        result = await persist_impact_assessment(
            store, _assessment(), environment_name="local",
        )
        assert result["readback_verified"] is True
        assert result["evidence_status"] == "REFERENCED_NOT_VERIFIED"
        assert result["execution_authorized"] is False
        assert result["funding_authorized"] is False
        assert result["external_actions_authorized"] is False
        readback = await store.read_bytes(result["artifact_id"])
        assert hashlib.sha256(readback.content).hexdigest() == result["content_digest_sha256"]
        assert readback.metadata.metadata["impact_digest_sha256"] == result["impact_digest_sha256"]
        assert readback.metadata.metadata["baseline_digest_sha256"] == "a" * 64
    asyncio.run(scenario())


def test_identical_p3_report_retry_is_idempotent(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        assessment = _assessment()
        first = await persist_impact_assessment(store, assessment, environment_name="local")
        second = await persist_impact_assessment(store, assessment, environment_name="local")
        assert first["artifact_id"] == second["artifact_id"]
        assert first["content_digest_sha256"] == second["content_digest_sha256"]
    asyncio.run(scenario())


def test_changed_description_is_idempotent(tmp_path):
    """Cambiar solo la descripción no altera el digest, por lo que es idempotente."""
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        result1 = await persist_impact_assessment(store, _assessment(), environment_name="local")
        
        # Cambiar la descripción NO cambia el digest_sha256 del assessment
        result2 = await persist_impact_assessment(
            store, _assessment(description="Change API contract"),
            environment_name="local",
        )
        
        # Debe ser idempotente: mismo artifact_id y mismo content_digest
        assert result1["artifact_id"] == result2["artifact_id"]
        assert result1["content_digest_sha256"] == result2["content_digest_sha256"]
    asyncio.run(scenario())



def test_p3_publication_is_registered_in_existing_qcid_store(tmp_path):
    async def scenario():
        database = tmp_path / "scc.sqlite3"
        project = SQLiteStore(database).create_project("P3 QCID project")
        quality = QualityDirectorStore(database)
        assessment = build_impact_assessment(ImpactAssessmentInput(
            project_id=project.project_id,
            request_id="REQ-P3-QCID",
            baseline_version="baseline-p3:1",
            baseline_digest_sha256="c" * 64,
            assets=(ImpactAsset("service-api", "service", "v1", "HIGH"),),
            changes=(ImpactChange(
                "change-api", "Update API", ("service-api",), "ROUTE_B_CHANGE",
            ),),
        ))
        artifact_store = LocalArtifactStore(tmp_path / "artifacts")
        publication = await persist_impact_assessment(
            artifact_store, assessment, environment_name="local",
        )
        record = record_impact_assessment_qcid(
            quality, assessment, publication, assessor_id="p3-assessor",
        )
        assert record.project_id == project.project_id
        assert record.artifact_ref.endswith(publication["artifact_id"])
        assert record.artifact_digest
        assert record.lifecycle_stage == "P3_NATIVE_IMPACT_ASSESSMENT"
    asyncio.run(scenario())



def test_p3_requires_independent_qcid_pass_for_acceptance(tmp_path):
    async def scenario():
        database = tmp_path / "scc.sqlite3"
        project = SQLiteStore(database).create_project("P3 independent QCID project")
        quality = QualityDirectorStore(database)
        assessment = build_impact_assessment(ImpactAssessmentInput(
            project_id=project.project_id,
            request_id="REQ-P3-INDEPENDENT",
            baseline_version="baseline-p3:1",
            baseline_digest_sha256="d" * 64,
            assets=(ImpactAsset("service-api", "service", "v1", "HIGH"),),
            changes=(ImpactChange(
                "change-api", "Update API", ("service-api",), "ROUTE_B_CHANGE",
            ),),
        ))
        artifact_store = LocalArtifactStore(tmp_path / "artifacts")
        publication = await persist_impact_assessment(
            artifact_store, assessment, environment_name="local",
        )
        record = record_impact_assessment_qcid(
            quality, assessment, publication, assessor_id="p3-author",
        )
        with pytest.raises(NotFoundError, match="Exact independent QCID verification"):
            require_impact_assessment_independent_pass(
                quality, record, publication, verifier_id="p3-reviewer",
            )
        verification_id = verify_impact_assessment_independently(
            quality, record, publication,
            verifier_id="p3-reviewer", result="PASS",
            rationale="Exact published P3 report and digest independently reviewed.",
        )
        assert verification_id
        accepted = require_impact_assessment_independent_pass(
            quality, record, publication, verifier_id="p3-reviewer",
        )
        assert accepted["result"] == "PASS"
        assert accepted["artifact_digest"] == assessment.digest_sha256
        with pytest.raises(ValidationError, match="Independent verifier must differ"):
            verify_impact_assessment_independently(
                quality, record, publication,
                verifier_id="p3-author", result="PASS",
                rationale="Self-review must be rejected.",
            )
    asyncio.run(scenario())
