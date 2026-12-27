"""Deterministic CAYU process factory used only by cross-process E2E tests.

The production factory and production GPU preflight are untouched. Both the
HTTP process and the native worker process can import build_app from this module
when a test project points its CAYU factory at this module.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from cayu import AgentSpec
from cayu.artifacts import LocalArtifactStore
from cayu.context.structured_output import STRUCTURED_OUTPUT_TOOL_NAME
from cayu.evals import ScriptedModelProvider
from cayu.providers import ModelRequest, ModelStreamEvent
from cayu.runtime import ExecutionProfileBehaviorIdentity

from app import build_app as build_production_app
from operations.opportunity_worker import run_opportunity_worker


def _structured_result(request: ModelRequest) -> dict[str, Any]:
    """Return schema-valid deterministic output selected by request content."""
    rendered = json.dumps(
        [
            {
                "role": message.role.value,
                "content": [
                    getattr(part, "text", "")
                    for part in message.content
                    if isinstance(getattr(part, "text", None), str)
                ],
            }
            for message in request.messages
        ],
        ensure_ascii=False,
    ).lower()

    if "scc.specification.contribution.v1" in rendered or "structured specialist contribution" in rendered:
        # The requested specialist identity is embedded in the immutable Director
        # prompt. Return distinct, deterministic contributions for each role.
        agent_id = (
            "sdlc.solution_architect"
            if (
                "sdlc.solution_architect" in rendered
                or "solution architecture" in rendered
                or "component boundaries" in rendered
            )
            else "sdlc.business_analyst"
        )
        is_architecture = agent_id == "sdlc.solution_architect"
        requirement_id = "E2E-SA-001" if is_architecture else "E2E-BA-001"
        contribution_id = (
            "contribution:e2e-solution-architecture"
            if is_architecture else "contribution:e2e-business-analysis"
        )
        return {
            "contract": "scc.specification.contribution.v1",
            "project_id": "PROJECT-SPEC-E2E",
            "request_id": "REQUEST-SPEC-E2E",
            "route": "A",
            "contributor_agent_id": agent_id,
            "contribution_id": contribution_id,
            "scope": (
                "Technical architecture boundaries and component interfaces."
                if is_architecture
                else "Functional requirements for the governed service request flow."
            ),
            "requirements": [{
                "requirement_id": requirement_id,
                "statement": (
                    "The service shall expose a versioned interface between the request API and durable storage."
                    if is_architecture
                    else "The system shall persist each accepted request with a stable unique identifier."
                ),
                "requirement_type": "TECHNICAL" if is_architecture else "FUNCTIONAL",
                "priority": "MUST",
                "source_refs": ["evidence:intake-001"],
                "acceptance_criteria": [
                    "An integration test verifies the interface contract and durable request identity."
                    if is_architecture
                    else "An integration test creates a request and reads the same stable identifier."
                ],
                "verification_method": "Automated integration test against the durable CAYU TaskStore.",
                "component_refs": ["component:request-api", "component:task-store"],
                "depends_on": [],
            }],
            "evidence_refs": ["evidence:intake-001"],
            "dependencies": [],
            "workstream_id": "",
            "workstream_kind": "",
            "existing_asset_id": "",
            "assumptions": ["The test intake evidence is authoritative within this isolated E2E fixture."],
            "unknowns": ["Production deployment topology is outside this test."],
            "version": "1.0.0",
        }

    if any(marker in rendered for marker in (
        "independent quality review",
        "audita de forma independiente la coherencia del expediente",
        "reviewer-verification",
    )):
        return {"approved": True, "issues": [], "suggestions": []}
    # Integrator must be evaluated before Red Team: the integrator prompt
    # mentions "Red Team" in its instruction, which would otherwise match
    # the red-team marker and return the wrong schema.
    if "consolida sin alterar" in rendered or "immutable_opinions" in rendered:
        return {
            "recommendation": "PIVOT",
            "executive_summary": "Resultado sintético de integración; no autoriza inversión.",
            "evidence": [{"claim": "La solicitud fue procesada en entorno E2E.", "source_ref": "e2e:request"}],
            "assumptions": ["Proveedor determinista de pruebas."],
            "risks": ["No se ha ejecutado inferencia de modelos reales."],
            "unresolved_questions": ["Validar evidencia primaria antes de decisión humana."],
        }
    if "red team" in rendered or "refuta independientemente" in rendered:
        return {
            "summary": "Revisión adversarial determinista; requiere validación humana.",
            "objections": [],
            "unresolved_questions": [],
            "risks": ["La evidencia de prueba no sustituye investigación de campo."],
            "affected_opinions": ["strategic", "technical", "financial"],
        }
    return {
        "position": "CONDITIONAL",
        "summary": "Dictamen sintético de prueba, sujeto a evidencia primaria.",
        "evidence": [{"claim": "Existe una solicitud gobernada.", "source_ref": "e2e:request"}],
        "assumptions": ["Salida determinista exclusiva para pruebas."],
        "risks": ["No representa evaluación profesional ni inferencia real."],
        "questions": ["¿Se verificó la evidencia primaria?"],
        "confidence": 0.5,
    }


class _CrossProcessScriptedProvider(ScriptedModelProvider):
    """Stable test provider identity shared by independently built processes."""

    def __init__(self) -> None:
        super().__init__(response_factory=self._respond, name="scc_e2e_scripted")

    @property
    def execution_profile_identity(self) -> ExecutionProfileBehaviorIdentity:
        return ExecutionProfileBehaviorIdentity(
            name="scc_cayu.e2e.scripted_provider",
            behavior_version="1",
            implementation_version="1",
        )

    @staticmethod
    def _respond(request: ModelRequest):
        output = _structured_result(request)
        return (
            ModelStreamEvent.tool_call(
                name=STRUCTURED_OUTPUT_TOOL_NAME,
                arguments={"output": output},
            ),
            ModelStreamEvent.completed(
                {
                    "finish_reason": "tool_calls",
                    "usage": {
                        "input_tokens": 32,
                        "output_tokens": 16,
                        "total_tokens": 48,
                    },
                }
            ),
        )


def build_app():
    """Build the real CAYU composition root with test-only provider and stores."""
    data_root = Path(
        os.environ.get("SCC_CAYU_E2E_DATA_DIR", Path(__file__).resolve().parents[1] / "data" / "e2e")
    ).expanduser().resolve()
    data_root.mkdir(parents=True, exist_ok=True)
    artifact_store = LocalArtifactStore(
        data_root / "artifacts",
        store_id="scc-cayu-e2e-artifacts",
    )
    provider = _CrossProcessScriptedProvider()
    app = build_production_app(provider=provider, artifact_store=artifact_store)
    # The production GPU registration is intentionally left unconfigured. These
    # test agents all use the deterministic provider and do not contact GPUs.
    for name in (
        "opc.strategy",
        "sdlc.technical_feasibility",
        "sdlc.financial_feasibility",
        "sdlc.red_team",
        "sdlc.committee_moderator",
        "scc.reviewer",
        "sdlc.business_analyst",
        "sdlc.solution_architect",
    ):
        app.register_agent(
            AgentSpec(name=name, model="scc-e2e-deterministic", provider_name=provider.name)
        )
    return app


async def run_worker(app, stop):
    """Native worker; publish readiness only after its real preflight succeeds."""
    def preflight(current_app) -> None:
        _require_test_agents(current_app)
        marker = os.environ.get("SCC_CAYU_E2E_WORKER_READY_FILE", "").strip()
        if not marker:
            raise RuntimeError("SCC_CAYU_E2E_WORKER_READY_FILE is required for the E2E worker")
        marker_path = Path(marker).expanduser().resolve()
        marker_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = marker_path.with_name(marker_path.name + f".{os.getpid()}.tmp")
        temporary.write_text("ready\n", encoding="utf-8")
        os.replace(temporary, marker_path)

    return await run_opportunity_worker(
        app,
        stop,
        runtime_preflight=preflight,
    )


def _require_test_agents(app) -> None:
    required = {
        "opc.strategy",
        "sdlc.technical_feasibility",
        "sdlc.financial_feasibility",
        "sdlc.red_team",
        "sdlc.committee_moderator",
        "scc.reviewer",
        "sdlc.business_analyst",
        "sdlc.solution_architect",
    }
    missing = required - set(app.list_agents())
    if missing:
        raise RuntimeError("E2E factory missing agents: " + ", ".join(sorted(missing)))
