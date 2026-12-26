"""Governed preparation seam joining Agent Selector and Prompt Director.

This prepares immutable, project-scoped prompt manifests for CAYU-native execution.
It never dispatches work or grants authority; SCC approval remains mandatory.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Iterable

from .agent_director import (
    AgentAssignment,
    AgentDirector,
    AgentDirectorError,
    ContextOverlay,
    DirectorDecision,
    ProjectContext,
    PromptManifest,
    PromptTestResult,
)
from .agent_lifecycle import AgentIntake
from .agent_need_assessment import AgentNeedAnalyzer, AgentNeedAssessment


@dataclass(frozen=True)
class PreparedAgentWork:
    need_assessment: AgentNeedAssessment
    director_decision: DirectorDecision
    manifests: tuple[PromptManifest, ...]
    assignments: tuple[AgentAssignment, ...]
    prompt_tests: tuple[PromptTestResult, ...]
    readiness: str
    requires_scc_approval: bool = True


class AgentPreparationError(ValueError):
    """Raised when agent selection and prompt preparation are inconsistent."""


class GovernedAgentPreparation:
    """Compose existing OPC selection and prompt compilation without a new runtime."""

    def __init__(
        self,
        *,
        need_analyzer: AgentNeedAnalyzer | None = None,
        director: AgentDirector | None = None,
    ) -> None:
        self.need_analyzer = need_analyzer or AgentNeedAnalyzer()
        self.director = director or AgentDirector()

    def prepare(
        self,
        *,
        intake: AgentIntake,
        context: ProjectContext,
        task_description: str,
        overlays: Mapping[str, ContextOverlay],
        model_profile_ref: str,
        policy_ref: str,
        tools_ref: str,
        requested_agents: Iterable[str] = (),
        project_definitions=(),
    ) -> PreparedAgentWork:
        if intake.project_id != context.project_id:
            raise AgentPreparationError("intake and project context must share project_id")
        if intake.intake_id != context.request_id:
            raise AgentPreparationError("intake_id must match context request_id")
        assessment = self.need_analyzer.assess(
            intake, project_definitions=project_definitions
        )
        decision = self.director.recommend_agents(
            context, task_description, requested_agents=requested_agents
        )

        if assessment.recommendation in {"REQUEST_CLARIFICATION", "CREATE_SPECIALIST"}:
            return PreparedAgentWork(
                assessment, decision, (), (), (), assessment.recommendation
            )

        selected = tuple(decision.selected_agents)
        if not selected:
            return PreparedAgentWork(
                assessment, decision, (), (), (), "NO_QUALIFIED_CANDIDATE"
            )
        if assessment.recommendation == "COMPOSE_TEAM" and len(selected) < 2:
            return PreparedAgentWork(
                assessment, decision, (), (), (), "TEAM_COVERAGE_INCOMPLETE"
            )
        missing = set(selected) - set(overlays)
        if missing:
            raise AgentPreparationError(
                "missing project-specific overlays for selected agents: "
                + ", ".join(sorted(missing))
            )

        manifests = []
        assignments = []
        tests = []
        for agent_id in selected:
            overlay = overlays[agent_id]
            try:
                manifest, assignment, result = self.director.compile_prompt(
                    context, agent_id, overlay, task_description,
                    model_profile_ref=model_profile_ref,
                    policy_ref=policy_ref,
                    tools_ref=tools_ref,
                )
            except AgentDirectorError as exc:
                raise AgentPreparationError(str(exc)) from exc
            if not result.passed or not self.director.verify_manifest(manifest):
                return PreparedAgentWork(
                    assessment, decision, tuple(manifests), tuple(assignments),
                    tuple(tests + [result]), "PROMPT_VALIDATION_FAILED"
                )
            manifests.append(manifest)
            assignments.append(assignment)
            tests.append(result)

        return PreparedAgentWork(
            assessment, decision, tuple(manifests), tuple(assignments),
            tuple(tests), "PREPARED_PENDING_SCC_APPROVAL"
        )
