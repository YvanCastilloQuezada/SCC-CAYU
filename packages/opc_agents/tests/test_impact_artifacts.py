import asyncio
import hashlib

import pytest

pytest.importorskip("cayu.artifacts")

from cayu.artifacts import LocalArtifactStore

from opc_agents.impact_analysis import (
    ImpactAsset, ImpactChange, ImpactAssessmentInput, build_impact_assessment,
)
from opc_agents.impact_artifacts import persist_impact_assessment


def _assessment(*, request_id="REQ-P3-ARTIFACT"):
    return build_impact_assessment(ImpactAssessmentInput(
        project_id="PROJECT-P3-ARTIFACT",
        request_id=request_id,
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
            ImpactChange("change-api", "Update API", ("service-api",),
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


def test_changed_p3_report_for_same_baseline_is_not_overwritten(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        await persist_impact_assessment(store, _assessment(), environment_name="local")
        with pytest.raises(Exception):
            await persist_impact_assessment(
                store, _assessment(request_id="REQ-P3-ARTIFACT-CHANGED"),
                environment_name="local",
            )
    asyncio.run(scenario())
