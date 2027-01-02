"""Deterministic CAYU process factory used only by cross-process E2E tests.

The production factory and production GPU preflight are untouched. Both the
HTTP process and the native worker process can import build_app from this module
when a test project points its CAYU factory at this module.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from cayu import AgentSpec
from cayu.artifacts import LocalArtifactStore
from cayu.context.structured_output import STRUCTURED_OUTPUT_TOOL_NAME
from cayu.evals import ScriptedModelProvider
from cayu.providers import ModelRequest, ModelStreamEvent
from cayu.runtime import ExecutionProfileBehaviorIdentity

from app import build_app as build_production_app
from operations.opportunity_worker import run_opportunity_worker


_A7_AGENT_BY_TYPE = {
    "PRODUCT_BRIEF": "sdlc.product_manager",
    "UX_UI_DESIGN": "sdlc.ux_ui",
    "ARCHITECTURE_DESIGN": "sdlc.solution_architect",
    "ADR_REGISTER": "sdlc.solution_architect",
    "THREAT_MODEL": "sdlc.security",
    "INTEGRATION_CONTRACTS": "sdlc.solution_architect",
    "TEST_STRATEGY": "sdlc.qa",
    "OPERATIONAL_DESIGN": "sdlc.reliability",
    "IMPLEMENTATION_BASELINE": "sdlc.devops",
}


def _render_messages(messages: Any) -> str:
    rendered = []
    for message in messages or ():
        content = getattr(message, "content", "")
        if isinstance(content, str):
            rendered.append(content)
        elif isinstance(content, (list, tuple)):
            rendered.extend(
                part.text for part in content
                if isinstance(getattr(part, "text", None), str)
            )
    return "\n".join(rendered)


def _a7_artifact_type(request: ModelRequest) -> str | None:
    markers = set(re.findall(
        r"\bartifact_type=([A-Z][A-Z0-9_]*)\b",
        _render_messages(getattr(request, "messages", ())),
    ))
    if not markers:
        return None
    if len(markers) != 1:
        raise ValueError("E2E A7 request must contain exactly one artifact_type")
    artifact_type = next(iter(markers))
    if artifact_type not in _A7_AGENT_BY_TYPE:
        raise ValueError(f"unsupported E2E A7 artifact type: {artifact_type}")
    return artifact_type


def _structured_result(request: ModelRequest) -> dict[str, Any]:
    """Return deterministic, explicitly synthetic output for isolated E2E tests."""
    request_options = getattr(request, "options", {})
    options = request_options if isinstance(request_options, dict) else {}
    output_spec = options.get("structured_output")
    agent_metadata = options.get("agent_metadata")
    if not isinstance(output_spec, dict):
        raise ValueError("E2E provider requires CAYU structured_output request metadata")
    if not isinstance(agent_metadata, dict):
        raise ValueError("E2E provider requires CAYU agent_metadata request metadata")

    schema = output_spec.get("schema")
    if not isinstance(schema, dict):
        raise ValueError("E2E provider requires the effective JSON output schema")
    contract_schema = schema.get("properties", {}).get("contract", {})
    is_specification_request = (
        isinstance(contract_schema, dict)
        and contract_schema.get("const") == "scc.specification.contribution.v1"
    )
    agent_id = agent_metadata.get("scc_agent_id")
    if not is_specification_request:
        rendered = _render_messages(getattr(request, "messages", ())).lower()
        if any(marker in rendered for marker in (
            "independent quality review",
            "audita de forma independiente la coherencia del expediente",
            "reviewer-verification",
        )):
            return {"approved": True, "issues": [], "suggestions": []}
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

    artifact_type = _a7_artifact_type(request)
    if artifact_type is not None:
        expected_agent = _A7_AGENT_BY_TYPE[artifact_type]
        if agent_id != expected_agent:
            raise ValueError(
                f"E2E A7 identity mismatch for {artifact_type}: expected {expected_agent}, got {agent_id!r}"
            )
    elif agent_id not in {"sdlc.business_analyst", "sdlc.solution_architect"}:
        raise ValueError(f"unsupported E2E specialist identity: {agent_id!r}")

    is_architecture = agent_id == "sdlc.solution_architect"
    requirement_id = (
        "E2E" + re.sub(r"[^A-Z0-9]", "", artifact_type)[:18] + "-001"
        if artifact_type else ("E2ESA-001" if is_architecture else "E2EBA-001")
    )
    contribution_id = (
        "contribution:e2e-a7-" + artifact_type.lower()
        if artifact_type else (
            "contribution:e2e-solution-architecture"
            if is_architecture else "contribution:e2e-business-analysis"
        )
    )
    fixture_note = "SYNTHETIC E2E FIXTURE ONLY — production evidence was not supplied."
    output = {
        "contract": "scc.specification.contribution.v1",
        "project_id": "PROJECT-SPEC-E2E",
        "request_id": "REQUEST-SPEC-E2E",
        "route": "A",
        "contributor_agent_id": agent_id,
        "contribution_id": contribution_id,
        "scope": (
            f"Synthetic fixture for {artifact_type}."
            if artifact_type else (
                "Technical architecture boundaries and component interfaces."
                if is_architecture
                else "Functional requirements for the governed service request flow."
            )
        ),
        "requirements": [{
            "requirement_id": requirement_id,
            "statement": fixture_note,
            "requirement_type": "TECHNICAL" if is_architecture else "FUNCTIONAL",
            "priority": "MUST",
            "source_refs": ["e2e:synthetic-fixture"],
            "acceptance_criteria": [fixture_note],
            "verification_method": "Synthetic fixture validation only; not a production verification.",
            "component_refs": ["component:e2e-fixture"],
            "depends_on": [],
        }],
        "evidence_refs": ["e2e:synthetic-fixture"],
        "dependencies": [],
        "workstream_id": "",
        "workstream_kind": "",
        "existing_asset_id": "",
        "assumptions": ["Synthetic deterministic test fixture; not authoritative project evidence."],
        "unknowns": ["All production facts, design decisions and evidence remain unknown."],
        "version": "1.0.0",
    }
    if artifact_type is not None:
        required_fields = {
            "PRODUCT_BRIEF": ("mandate", "sponsor", "problem_statement"),
            "UX_UI_DESIGN": ("ux", "ui", "accessibility", "usability_validation", "design_system_refs"),
            "ARCHITECTURE_DESIGN": ("architecture", "architecture_quality_attributes"),
            "ADR_REGISTER": ("adr_refs",),
            "THREAT_MODEL": ("threat_model", "data_classification", "security_controls", "privacy_assessment", "failure_modes", "observability"),
            "INTEGRATION_CONTRACTS": ("integration_contracts",),
            "TEST_STRATEGY": ("test_strategy",),
            "OPERATIONAL_DESIGN": ("operational_model", "observability", "backup_restore", "continuity_recovery", "support_runbooks"),
            "IMPLEMENTATION_BASELINE": ("technical_specification", "implementation_plan", "baseline_acceptance_criteria", "release_strategy", "rollback_strategy", "resource_baseline", "change_control"),
        }[artifact_type]
        output["artifact_type"] = artifact_type
        output["artifact_payload"] = {field: fixture_note for field in required_fields}
        output["artifact_payload"]["fixture_only"] = True

    errors = sorted(
        Draft202012Validator(schema).iter_errors(output),
        key=lambda error: tuple(str(part) for part in error.absolute_path),
    )
    if errors:
        details = "; ".join(
            f"{'/'.join(str(part) for part in error.absolute_path) or '$'}: {error.message}"
            for error in errors[:5]
        )
        raise ValueError(f"E2E scripted contribution violates CAYU output schema: {details}")
    return output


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
        "sdlc.product_manager",
        "sdlc.ux_ui",
        "sdlc.security",
        "sdlc.qa",
        "sdlc.reliability",
        "sdlc.devops",
    ):
        app.register_agent(
            AgentSpec(
                name=name,
                model="scc-e2e-deterministic",
                provider_name=provider.name,
                metadata={"scc_agent_id": name},
            )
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
