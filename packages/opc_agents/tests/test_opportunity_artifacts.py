import asyncio

import pytest

pytest.importorskip("cayu.artifacts")

from cayu.artifacts import LocalArtifactStore

from opc_agents.opportunity_contract import build_opportunity_dossier
from opc_agents.opportunity_artifacts import persist_opportunity_dossier


def _dossier(*, idea="Plataforma de gestión"):
    opinions = {
        role: {
            "position": "SUPPORT",
            "summary": f"Dictamen {role} respaldado.",
            "evidence": [{"claim": "Evidencia comprobable", "source_ref": f"evidence:{role}"}],
            "assumptions": [],
            "risks": [],
            "questions": [],
        }
        for role in ("strategic", "technical", "financial")
    }
    return build_opportunity_dossier(
        project_id="PROJECT-ARTIFACT-1",
        plan_id="PLAN-ARTIFACT-1",
        scc_task_id="SCC-TASK-ARTIFACT-1",
        request_id="REQUEST-ARTIFACT-1",
        authorization_ref="SCC-AUTH-ARTIFACT-1",
        snapshot_id="pcs-artifact-1", snapshot_digest="sha256:" + "d" * 64,
        idea=idea,
        opinions_raw=opinions,
        red_team_raw={
            "agent_id": "sdlc.red_team",
            "summary": "Contraste adversarial completado.",
            "objections": [],
            "unresolved_questions": [],
            "risks": [],
            "affected_opinions": [],
        },
        integrator_raw={
            "agent_id": "sdlc.committee_moderator",
            "recommendation": "GO",
            "executive_summary": "Dictámenes concordantes.",
            "evidence": [{"claim": "Expediente respaldado", "source_ref": "evidence:integrated"}],
            "assumptions": [],
            "risks": [],
            "unresolved_questions": [],
        },
        reviewer_raw={
            "agent_id": "scc.reviewer",
            "approved": True,
            "issues": [],
            "suggestions": [],
        },
        session_refs={key: f"session-{key}" for key in
                      ("strategic", "technical", "financial", "red_team", "integrator", "reviewer")},
    )


def test_publishes_verified_dossier_and_reads_back_exact_bytes(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        result = await persist_opportunity_dossier(
            store, _dossier(), environment_name="local"
        )
        assert result["readback_verified"] is True
        assert result["scope"] == "environment"
        assert result["storage_kind"] == "local_disk"
        page = await store.read_bytes(result["artifact_id"])
        assert page.metadata.metadata["verification_status"] == "VERIFIED"
        assert page.metadata.metadata["human_decision_required"] is True
        assert page.metadata.metadata["snapshot_id"] == "pcs-artifact-1"
        assert page.metadata.metadata["snapshot_digest"] == "sha256:" + "d" * 64

    asyncio.run(scenario())


def test_identical_retry_is_idempotent(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        dossier = _dossier()
        first = await persist_opportunity_dossier(
            store, dossier, environment_name="local"
        )
        second = await persist_opportunity_dossier(
            store, dossier, environment_name="local"
        )
        assert first["artifact_id"] == second["artifact_id"]
        assert first["content_digest_sha256"] == second["content_digest_sha256"]

    asyncio.run(scenario())


def test_changed_dossier_for_same_request_is_not_overwritten(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        await persist_opportunity_dossier(
            store, _dossier(), environment_name="local"
        )
        with pytest.raises(Exception):
            await persist_opportunity_dossier(
                store, _dossier(idea="Idea modificada"), environment_name="local"
            )

    asyncio.run(scenario())


def test_distinct_scc_task_identity_produces_distinct_artifact_id(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        first_dossier = _dossier()
        second_dossier = dict(first_dossier)
        second_dossier["scc_task_id"] = "SCC-TASK-ARTIFACT-2"
        from opc_agents.opportunity_contract import canonical_digest, verify_opportunity_dossier

        second_body = dict(second_dossier)
        second_body.pop("digest_sha256")
        second_dossier["digest_sha256"] = canonical_digest(second_body)
        verify_opportunity_dossier(second_dossier)
        first = await persist_opportunity_dossier(
            store, first_dossier, environment_name="local"
        )
        second = await persist_opportunity_dossier(
            store, second_dossier, environment_name="local"
        )
        assert first["artifact_id"] != second["artifact_id"]

    asyncio.run(scenario())
