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
        request_id="REQUEST-ARTIFACT-1",
        authorization_ref="SCC-AUTH-ARTIFACT-1",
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
        session_refs={key: f"session-{key}" for key in
                      ("strategic", "technical", "financial", "red_team", "integrator")},
    )


def test_publishes_verified_dossier_and_reads_back_exact_bytes(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        result = await persist_opportunity_dossier(
            store, _dossier(), environment_name="scc-governance"
        )
        assert result["readback_verified"] is True
        assert result["scope"] == "environment"
        assert result["storage_kind"] == "local_disk"
        page = await store.read_bytes(result["artifact_id"])
        assert page.metadata.metadata["verification_status"] == "VERIFIED"
        assert page.metadata.metadata["human_decision_required"] is True

    asyncio.run(scenario())


def test_identical_retry_is_idempotent(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        dossier = _dossier()
        first = await persist_opportunity_dossier(
            store, dossier, environment_name="scc-governance"
        )
        second = await persist_opportunity_dossier(
            store, dossier, environment_name="scc-governance"
        )
        assert first["artifact_id"] == second["artifact_id"]
        assert first["content_digest_sha256"] == second["content_digest_sha256"]

    asyncio.run(scenario())


def test_changed_dossier_for_same_request_is_not_overwritten(tmp_path):
    async def scenario():
        store = LocalArtifactStore(tmp_path / "artifacts")
        await persist_opportunity_dossier(
            store, _dossier(), environment_name="scc-governance"
        )
        with pytest.raises(Exception):
            await persist_opportunity_dossier(
                store, _dossier(idea="Idea modificada"), environment_name="scc-governance"
            )

    asyncio.run(scenario())
