"""Canonical six-handler composition for SCC's independent transversal worker.

All handlers delegate to the owning SCC/OPC services. The composition is
read-only/recommendation-only and never authorizes or dispatches CAYU work.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from scc_core.copilot import SCCCopilot
from scc_core.errors import RuntimeUnavailableError
from scc_core.model_gateway_config import ModelGatewayConfig
from scc_core.service import SCCService
from scc_core.store import SQLiteStore
from scc_core.transversal_agent_handlers import (
    build_opc_transversal_handlers,
    build_transversal_copilot_handler,
)
from scc_core.transversal_agents import (
    TransversalAgentCoordinator,
    build_transversal_coordinator as build_scc_transversal_coordinator,
)

from .agent_director import AgentDirector, ContextOverlay, ProjectContext


class _ReadOnlyRuntimeUnavailable:
    """Copilot's service dependency; this composition never dispatches runtime work."""

    runtime_name = "unconfigured"

    def submit(self, request):
        raise RuntimeUnavailableError("CAYU dispatch is not enabled in transversal handlers")

    def inspect(self, runtime_execution_id):
        raise RuntimeUnavailableError("CAYU inspection is not enabled in transversal handlers")


def build_transversal_coordinator_for_database(
    database: str | Path,
) -> TransversalAgentCoordinator:
    """Build exactly six real handlers over the canonical SCC database.

    SCC-owned stores are opened by the SCC coordinator builder. OPC selection
    and prompt compilation use the canonical AgentDirector implementation.
    Copilot uses the configured SCC model gateway and must pass provider
    identity verification before this worker can start.
    """
    database_path = Path(database).expanduser().resolve()
    if not database_path.is_absolute():
        raise ValueError("canonical SCC database path must be absolute")

    director = AgentDirector()

    def compile_prompt_plan(
        context: ProjectContext,
        route_id: str,
        overlays: tuple[ContextOverlay, ...],
        *,
        model_profile_ref: str,
        policy_ref: str,
        tools_ref: str,
        task_description: str,
        director: AgentDirector,
    ) -> dict:
        manifests = []
        assignments = []
        tests = []
        for overlay in overlays:
            manifest, assignment, test_result = director.compile_prompt(
                context,
                overlay.agent_id,
                overlay,
                task_description,
                model_profile_ref=model_profile_ref,
                policy_ref=policy_ref,
                tools_ref=tools_ref,
            )
            manifests.append(asdict(manifest))
            assignments.append(asdict(assignment))
            tests.append(asdict(test_result))
        return {
            "contract": "scc.opc.prompt_compilation.v1",
            "route_id": route_id,
            "manifests": manifests,
            "assignments": assignments,
            "prompt_tests": tests,
            "readiness": (
                "PREPARED_PENDING_SCC_APPROVAL"
                if manifests and all(item["passed"] for item in tests)
                else "PROMPT_VALIDATION_FAILED"
            ),
            "authority": "NO_DISPATCH_NO_AUTHORIZATION_SCC_RETAINS_CONTROL",
        }

    opc_handlers = build_opc_transversal_handlers(
        agent_director=director,
        project_context_factory=ProjectContext,
        section_request_factory=ContextOverlay,
        compile_prompt_plan=compile_prompt_plan,
    )

    config = ModelGatewayConfig.from_env()
    model = config.build_model()
    model.check_model_available()
    service = SCCService(SQLiteStore(database_path), _ReadOnlyRuntimeUnavailable())
    copilot = SCCCopilot(
        service=service,
        model=model,
    )
    copilot_handler = build_transversal_copilot_handler(copilot)

    coordinator = build_scc_transversal_coordinator(
        str(database_path),
        opc_handlers=opc_handlers,
        copilot_handler=copilot_handler,
    )
    expected = {
        "COPILOT", "PROJECT_DIRECTOR", "MEMORY_MANAGER",
        "AGENT_SELECTOR", "PROMPT_DIRECTOR", "QCID",
    }
    if set(coordinator.handlers) != expected:
        raise RuntimeError("canonical transversal composition did not produce exactly six handlers")
    return coordinator


# Stable import path consumed by the SCC server and worker process.
build_transversal_coordinator = build_transversal_coordinator_for_database
