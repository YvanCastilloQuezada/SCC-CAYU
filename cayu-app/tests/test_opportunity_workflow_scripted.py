from __future__ import annotations

import asyncio

from cayu import AgentSpec
from cayu.evals import ScriptedModelProvider, model_facing_text, scripted_structured_output
from cayu.providers import ModelStreamEvent
from cayu.artifacts import LocalArtifactStore

from app import build_app
from opc_agents.cayu_opportunity_workflow import OpportunityEvaluationWorkflow
from opc_agents.scc_authorization import VerifiedSCCAuthorization
from opc_agents.opportunity_digest import opportunity_request_digest


PROJECT_ID = "PROJECT-SCRIPTED-E2E"
PLAN_ID = "PLAN-SCRIPTED-E2E"
SCC_TASK_ID = "SCC-TASK-SCRIPTED-E2E"
REQUEST_ID = "REQUEST-SCRIPTED-E2E"
AUTHORIZATION_ID = "SCC-AUTH-SCRIPTED-E2E"
SNAPSHOT_ID = "pcs-scripted-e2e"
SNAPSHOT_DIGEST = "sha256:" + "d" * 64


class _AuthorizedTestAdapter:
    """Test-only authorization seam; this does not exercise SCC HTTP/auth."""

    def verify(self, request):
        assert request["project_id"] == PROJECT_ID
        assert request["authorization_ref"] == AUTHORIZATION_ID
        return VerifiedSCCAuthorization(
            authorization_id=AUTHORIZATION_ID,
            dispatch_intent_id="intent-scripted-e2e",
            workload_identity_ref="workload:test-worker",
            runtime_execution_id="scc-opportunity-intent-scripted-e2e",
            project_id=PROJECT_ID,
            plan_id=PLAN_ID,
            task_id=SCC_TASK_ID,
            request_digest=request["request_digest"],
            snapshot_id=SNAPSHOT_ID,
            snapshot_digest_sha256=SNAPSHOT_DIGEST,
            authorized_workstream_ids=("workstream:opportunity",),
            decision="ALLOW",
            policy_version="scripted-e2e-v1",
            expires_at="2099-01-01T00:00:00+00:00",
            limits={"max_tokens": 60000, "max_concurrency": 1},
        )


def _structured_reply(output):
    events = scripted_structured_output(output)
    return (
        events[0],
        ModelStreamEvent.completed({
            "finish_reason": "tool_calls",
            "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        }),
    )


def _scripted_response(request):
    prompt = model_facing_text(request)
    if "estrategia, alineación, oportunidad y valor" in prompt:
        output = {
            "position": "SUPPORT",
            "summary": "La oportunidad presenta alineación estratégica.",
            "evidence": [{"claim": "Objetivo declarado", "source_ref": "snapshot:objective"}],
            "assumptions": [],
            "risks": [],
            "questions": [],
        }
    elif "viabilidad técnica, arquitectura, tecnología y ejecución" in prompt:
        output = {
            "position": "SUPPORT",
            "summary": "La solución es técnicamente viable bajo el alcance declarado.",
            "evidence": [{"claim": "Alcance técnico", "source_ref": "snapshot:scope"}],
            "assumptions": [],
            "risks": [],
            "questions": [],
        }
    elif "inversión, CAPEX/OPEX" in prompt:
        output = {
            "position": "CONDITIONAL",
            "summary": "La viabilidad financiera requiere validar costos.",
            "evidence": [{"claim": "Base financiera", "source_ref": "snapshot:finance"}],
            "assumptions": ["Los costos deberán confirmarse."],
            "risks": ["Variación de costos."],
            "questions": ["¿Cuál es el costo total validado?"],
        }
    elif "Refuta independientemente los tres dictámenes" in prompt:
        output = {
            "summary": "Se identifican riesgos de costo que requieren seguimiento.",
            "objections": ["Los costos requieren validación."],
            "unresolved_questions": ["¿Cuál es el costo total validado?"],
            "risks": ["Variación de costos."],
            "affected_opinions": ["financial"],
        }
    elif "Consolida sin alterar los dictámenes" in prompt:
        output = {
            "recommendation": "PIVOT",
            "executive_summary": "Continuar solo tras validar costos.",
            "evidence": [{"claim": "Riesgo financiero identificado", "source_ref": "snapshot:finance"}],
            "assumptions": ["Los costos deberán confirmarse."],
            "risks": ["Variación de costos."],
            "unresolved_questions": ["¿Cuál es el costo total validado?"],
        }
    elif "Audita de forma independiente la coherencia" in prompt:
        output = {"approved": True, "issues": [], "suggestions": []}
    else:
        raise AssertionError("Unrecognized opportunity workflow model request")
    return _structured_reply(output)


def test_real_opportunity_workflow_with_scripted_provider_and_artifact_readback(
    tmp_path, monkeypatch
):
    """Exercise all six CAYU model steps and real ArtifactStore persistence.

    SCC authorization is intentionally a test seam here. The cross-process SCC
    authorization and dispatch protocol is covered separately; this test isolates
    the CAYU workflow/provider/artifact circuit without requiring GPU inference.
    """
    database = tmp_path / "cayu-workflow.sqlite3"
    monkeypatch.setenv("CAYU_DATABASE_URL", f"sqlite:///{database}")
    monkeypatch.setenv(
        "CAYU_MEMORY_EVIDENCE_KEY",
        "scripted-workflow-test-memory-evidence-key-32-bytes",
    )
    provider = ScriptedModelProvider(response_factory=_scripted_response)
    artifact_store = LocalArtifactStore(tmp_path / "artifacts")

    request = {
        "project_id": PROJECT_ID,
        "plan_id": PLAN_ID,
        "scc_task_id": SCC_TASK_ID,
        "request_id": REQUEST_ID,
        "authorization_ref": AUTHORIZATION_ID,
        "task_id": "cayu-task-scripted-e2e",
        "idea": "Evaluar una oportunidad de inversión con evidencia trazable.",
        "context": {
            "snapshot_id": SNAPSHOT_ID,
            "snapshot_digest": SNAPSHOT_DIGEST,
            "source": "scripted-cayu-workflow-test",
        },
    }
    request["request_digest"] = opportunity_request_digest(request)

    async def scenario():
        async with build_app(
            provider=provider,
            artifact_store=artifact_store,
        ) as app:
            # Register the exact six production workflow identities against the
            # deterministic provider; production GPU registration is intentionally
            # bypassed only in this isolated inference test.
            for agent_name in (
                "opc.strategy",
                "sdlc.technical_feasibility",
                "sdlc.financial_feasibility",
                "sdlc.red_team",
                "sdlc.committee_moderator",
                "scc.reviewer",
            ):
                app.register_agent(AgentSpec(
                    name=agent_name,
                    model="scripted-opportunity-model",
                    provider_name=provider.name,
                ))
            workflow = OpportunityEvaluationWorkflow(
                app,
                request=request,
                artifact_store=artifact_store,
                environment_name="local",
                authorization_adapter=_AuthorizedTestAdapter(),
            )
            events = []
            async for event in workflow.execute("session-scripted-e2e"):
                events.append(event)
            assert len(provider.requests) == 6
            completed = [event for event in events if getattr(event, "type", None) == "workflow.completed"]
            assert len(completed) == 1
            payload = completed[0].payload
            assert payload["status"] == "READY_FOR_SCC_REVIEW"
            assert payload["artifact_readback_verified"] is True
            assert payload["receipt"]["readback_verified"] is True
            assert payload["receipt"]["human_decision_required"] is True
            assert payload["receipt"]["funding_authorized"] is False
            return events

    events = asyncio.run(scenario())
    assert events
