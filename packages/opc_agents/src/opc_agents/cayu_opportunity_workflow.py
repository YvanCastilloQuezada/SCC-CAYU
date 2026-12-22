"""CAYU 0.28.0 public-workflow adapter for five-phase, six-agent opportunity review.

The calling CAYU application supplies an SCC-authorized request and an existing
workflow session. This module never authenticates SCC users or performs side effects.
"""
from __future__ import annotations

import json
from typing import Any, AsyncIterator, Mapping

from cayu.budgets import RunLimits
from cayu.workflows import WorkflowBase, WorkflowSpec, StepRunOptions, step, parallel

from .opportunity_contract import build_opportunity_dossier
from .opportunity_artifacts import persist_opportunity_dossier

OPINION_AGENTS = {
    "strategic": "opc.strategy",
    "technical": "sdlc.technical_feasibility",
    "financial": "sdlc.financial_feasibility",
}

OPINION_SCHEMA = {
    "type": "object",
    "required": ["position", "summary", "evidence", "assumptions", "risks", "questions"],
    "properties": {
        "position": {"type": "string", "enum": ["SUPPORT", "CONDITIONAL", "OPPOSE", "INSUFFICIENT_EVIDENCE"]},
        "summary": {"type": "string"},
        "evidence": {"type": "array", "items": {"type": "object", "required": ["claim", "source_ref"]}},
        "assumptions": {"type": "array", "items": {"type": "string"}},
        "risks": {"type": "array", "items": {"type": "string"}},
        "questions": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": ["number", "null"]},
    },
}
RED_TEAM_SCHEMA = {
    "type": "object",
    "required": ["summary", "objections", "unresolved_questions", "risks", "affected_opinions"],
    "properties": {
        "summary": {"type": "string"},
        "objections": {"type": "array", "items": {"type": "string"}},
        "unresolved_questions": {"type": "array", "items": {"type": "string"}},
        "risks": {"type": "array", "items": {"type": "string"}},
        "affected_opinions": {"type": "array", "items": {"type": "string", "enum": ["strategic", "technical", "financial"]}},
    },
}
INTEGRATOR_SCHEMA = {
    "type": "object",
    "required": ["recommendation", "executive_summary", "evidence", "assumptions", "risks", "unresolved_questions"],
    "properties": {
        "recommendation": {"type": "string", "enum": ["GO", "NO_GO", "PIVOT"]},
        "executive_summary": {"type": "string"},
        "evidence": {"type": "array", "items": {"type": "object", "required": ["claim", "source_ref"]}},
        "assumptions": {"type": "array", "items": {"type": "string"}},
        "risks": {"type": "array", "items": {"type": "string"}},
        "unresolved_questions": {"type": "array", "items": {"type": "string"}},
    },
}


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _output(result: Any, step_id: str) -> Mapping[str, Any]:
    value = getattr(result, "output", None)
    if isinstance(value, Mapping):
        return dict(value)
    text = getattr(result, "text", "")
    if isinstance(text, str) and text.strip():
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"{step_id}: invalid JSON output") from exc
        if isinstance(parsed, Mapping):
            return dict(parsed)
    raise RuntimeError(f"{step_id}: missing structured output")


REVIEWER_SCHEMA = {
    "type": "object",
    "required": ["approved", "issues", "suggestions"],
    "properties": {
        "approved": {"type": "boolean"},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["severity", "description"],
                "properties": {
                    "severity": {"type": "string", "enum": ["critical", "important", "minor"]},
                    "description": {"type": "string"},
                },
                "additionalProperties": False,
            },
        },
        "suggestions": {"type": "array", "items": {"type": "string"}},
    },
    "additionalProperties": False,
}


class OpportunityEvaluationWorkflow(WorkflowBase):
    """Three parallel independent judges, Red Team, integrator and SCC handoff."""

    spec = WorkflowSpec(
        name="scc-opportunity-evaluation-five-phase",
        metadata={
            "contract": "scc.opportunity.evaluation.v1",
            "phase_count": 5,
            "agent_count": 6,
            "external_side_effects": False,
            "human_decision_required": True,
        },
    )

    def __init__(
        self, app, *, request: Mapping[str, Any], artifact_store: Any,
        environment_name: str = "local", spec=None, journal_factory=None,
        authorization_adapter: Any | None = None,
    ):
        super().__init__(app, spec=spec or self.spec, journal_factory=journal_factory)
        if artifact_store is None:
            raise ValueError("artifact_store is required for durable SCC handoff")
        self.artifact_store = artifact_store
        self.environment_name = environment_name
        if not isinstance(request, Mapping):
            raise TypeError("request must be an SCC-authorized mapping")
        self.request = dict(request)
        self.task_id = self.request.get("task_id")
        if self.task_id is not None and (
            not isinstance(self.task_id, str) or not self.task_id.strip()
        ):
            raise ValueError("task_id must be a nonblank string when supplied")
        self.authorization_adapter = authorization_adapter

    def _verify_scc_authorization(self, request: Mapping[str, Any]):
        if self.authorization_adapter is None:
            raise RuntimeError(
                "SCC authorization adapter is required; opportunity execution is blocked"
            )
        return self.authorization_adapter.verify(request)

    async def run(self, session_id: str) -> AsyncIterator[Any]:
        request = self.request
        required = (
            "operation_id", "project_id", "request_id", "authorization_ref", "authorization_id",
            "approved_by", "execution_principal", "dispatch_intent_ref",
            "request_digest", "idea",
        )
        if any(not isinstance(request.get(key), str) or not request[key].strip() for key in required):
            raise ValueError("SCC request is missing authorization, execution or Snapshot correlation fields")
        # SCC remains the sole authority. Verify before opening any model step.
        verified_authorization = self._verify_scc_authorization(request)
        # Six model-backed steps share the SCC task token ceiling: three
        # independent opinions, Red Team, integrator and reviewer. Each child
        # session receives one sixth of the authorized total, with session scope
        # so recovery cannot reset that child's accumulated usage.
        per_step_token_limit = verified_authorization.limits["max_tokens"] // 6
        if per_step_token_limit < 1:
            raise RuntimeError("SCC max_tokens is too small for the five-phase workflow")
        ctx = self.context(session_id)
        project_id, request_id, authorization_ref, idea = (request[key] for key in required)
        yield await ctx.start({
            "contract": "scc.opportunity.evaluation.v1",
            "project_id": project_id,
            "request_id": request_id,
            "phase": 1,
        })

        common = {
            "project_id": project_id,
            "request_id": request_id,
            "idea": idea,
            "context": dict(request.get("context") or {}),
            "discipline_instruction": "Separa hechos, estimaciones y supuestos. No inventes fuentes.",
        }
        # The worker owns the task lease. Do not attach that same task to each
        # child session: CAYU binds a task to one session, while every workflow
        # step has its own durable child session. WorkflowJournal owns replay.
        options = StepRunOptions(
            labels={"workflow": "opportunity-evaluation", "phase": "1-independent"},
            metadata={
                "contract": "scc.opportunity.evaluation.v1",
                "scc_policy_version": verified_authorization.policy_version,
                "scc_authorization_id": verified_authorization.authorization_id,
            },
            limits=RunLimits(
                max_total_tokens=per_step_token_limit,
                scope="session",
            ),
        )

        # Phase 1: three independent agents, three distinct CAYU step sessions.
        parallel_result = await parallel([
            step(ctx, agent=OPINION_AGENTS["strategic"], step_id="opinion-strategic",
                 prompt=_json({**common, "discipline": "estrategia, alineación, oportunidad y valor"}),
                 schema=OPINION_SCHEMA, run_options=options),
            step(ctx, agent=OPINION_AGENTS["technical"], step_id="opinion-technical",
                 prompt=_json({**common, "discipline": "viabilidad técnica, arquitectura, tecnología y ejecución"}),
                 schema=OPINION_SCHEMA, run_options=options),
            step(ctx, agent=OPINION_AGENTS["financial"], step_id="opinion-financial",
                 prompt=_json({**common, "discipline": "inversión, CAPEX/OPEX, ingresos, caja, rentabilidad y sensibilidad"}),
                 schema=OPINION_SCHEMA, run_options=options),
        ])
        if len(parallel_result.results) != 3:
            raise RuntimeError("phase 1 must return three independent results")
        opinions: dict[str, Mapping[str, Any]] = {}
        session_refs: dict[str, str] = {}
        for role, result in zip(("strategic", "technical", "financial"), parallel_result.results):
            opinions[role] = _output(result, f"opinion-{role}")
            session_ref = getattr(result, "session_id", None)
            if not isinstance(session_ref, str) or not session_ref:
                raise RuntimeError(f"opinion-{role}: missing source session reference")
            session_refs[role] = session_ref
        yield await ctx.emit_custom_event(
            "custom.scc.opportunity.phase.completed",
            payload={"phase": 1, "name": "independent_assessments", "roles": list(opinions)},
        )

        # Phase 2: Red Team challenges the original records; it cannot edit them.
        self._verify_scc_authorization(request)
        red_result = await step(
            ctx, agent="sdlc.red_team", step_id="red-team-challenge",
            prompt=_json({
                **common, "phase": 2, "opinions": opinions,
                "instruction": (
                    "Refuta independientemente los tres dictámenes. Identifica contradicciones, "
                    "supuestos sin respaldo, riesgos omitidos y preguntas críticas. No edites "
                    "ni reemplaces los dictámenes originales."
                ),
            }),
            schema=RED_TEAM_SCHEMA,
            run_options=options,
        )
        red_team = {"agent_id": "sdlc.red_team", **_output(red_result, "red-team-challenge")}
        session_refs["red_team"] = getattr(red_result, "session_id", "")
        if not session_refs["red_team"]:
            raise RuntimeError("Red Team session reference missing")
        yield await ctx.emit_custom_event(
            "custom.scc.opportunity.phase.completed",
            payload={"phase": 2, "name": "adversarial_review"},
        )

        # Phase 3: Integrator receives originals plus challenge and produces a new record.
        self._verify_scc_authorization(request)
        integration_result = await step(
            ctx, agent="sdlc.committee_moderator", step_id="opportunity-integrator",
            prompt=_json({
                **common, "phase": 3, "immutable_opinions": opinions, "red_team": red_team,
                "instruction": (
                    "Consolida sin alterar los dictámenes ni ocultar desacuerdos. Integra "
                    "objeciones, riesgos y preguntas del Red Team. Recomienda GO, NO_GO o PIVOT. "
                    "No apruebes inversión ni autorices gastos."
                ),
            }),
            schema=INTEGRATOR_SCHEMA,
            run_options=options,
        )
        integrator = {
            "agent_id": "sdlc.committee_moderator",
            **_output(integration_result, "opportunity-integrator"),
        }
        session_refs["integrator"] = getattr(integration_result, "session_id", "")
        if not session_refs["integrator"]:
            raise RuntimeError("integrator session reference missing")
        yield await ctx.emit_custom_event(
            "custom.scc.opportunity.phase.completed",
            payload={"phase": 3, "name": "integrator_synthesis"},
        )

        # Phase 3.5: independent quality review; it cannot replace deterministic phase 4.
        self._verify_scc_authorization(request)
        reviewer_result = await step(
            ctx, agent="scc.reviewer", step_id="reviewer-verification",
            prompt=_json({
                **common,
                "phase": "3.5-reviewer",
                "integrator_output": integrator,
                "red_team_output": red_team,
                "opinions": opinions,
                "instruction": (
                    "Revisa el resultado integrado contra el design/requisitos y las evidencias. "
                    "Comprueba cobertura de pruebas y coherencia. No inventes defectos. "
                    "Devuelve approved=false si existe cualquier issue critical o important. "
                    "Usa el esquema JSON estricto."
                ),
            }),
            schema=REVIEWER_SCHEMA,
            run_options=options,
        )
        reviewer_payload = _output(reviewer_result, "reviewer-verification")
        reviewer_issues = reviewer_payload.get("issues", [])
        blocking_reviewer_issues = [
            issue for issue in reviewer_issues
            if isinstance(issue, Mapping)
            and issue.get("severity") in {"critical", "important"}
        ]
        if not reviewer_payload.get("approved", False) or blocking_reviewer_issues:
            raise RuntimeError(
                "SCC reviewer rejected the integrated result: "
                f"issues={reviewer_issues}"
            )

        reviewer_session_ref = getattr(reviewer_result, "session_id", None)
        if not isinstance(reviewer_session_ref, str) or not reviewer_session_ref:
            raise RuntimeError("reviewer session reference missing")
        reviewer = {"agent_id": "scc.reviewer", **reviewer_payload}
        session_refs["reviewer"] = reviewer_session_ref

        # Phase 4: deterministic verification; model output is never its own verifier.
        self._verify_scc_authorization(request)
        dossier = build_opportunity_dossier(
            project_id=project_id,
            plan_id=request.get("plan_id", ""),
            scc_task_id=request.get("scc_task_id", ""),
            request_id=request_id,
            authorization_ref=authorization_ref,
            idea=idea,
            opinions_raw=opinions,
            red_team_raw=red_team,
            integrator_raw=integrator,
            reviewer_raw=reviewer,
            session_refs=session_refs,
        )
        yield await ctx.emit_custom_event(
            "custom.scc.opportunity.phase.completed",
            payload={
                "phase": 4, "name": "contract_verification",
                "verification_status": "VERIFIED",
                "dossier_digest": dossier["digest_sha256"],
            },
        )

        # Phase 5: publish the exact verified dossier before announcing readiness.
        self._verify_scc_authorization(request)
        artifact_ref = await persist_opportunity_dossier(
            self.artifact_store, dossier, environment_name=self.environment_name,
        )
        # The event is a delivery receipt, not a second copy of the dossier.
        # SCC retrieves the immutable artifact and verifies its digest independently.
        request_context = request.get("context")
        if not isinstance(request_context, Mapping):
            raise RuntimeError("SCC Snapshot context is missing")
        snapshot_id = request_context.get("snapshot_id")
        snapshot_digest = request_context.get("snapshot_digest")
        snapshot_contract_version = request_context.get("contract_version")
        if not isinstance(snapshot_contract_version, str) or not snapshot_contract_version.strip():
            raise RuntimeError("SCC Snapshot contract version is missing")
        if not isinstance(snapshot_id, str) or not snapshot_id.strip():
            raise RuntimeError("SCC Snapshot id is missing")
        if not isinstance(snapshot_digest, str) or not snapshot_digest.strip():
            raise RuntimeError("SCC Snapshot digest is missing")
        receipt = {
            "receipt_contract": "scc.opportunity.dossier.receipt.v1",
            "project_id": project_id,
            "plan_id": request["plan_id"],
            "scc_task_id": request["scc_task_id"],
            "task_id": request["scc_task_id"],
            "runtime_execution_id": request["task_id"],
            "request_id": request_id,
            "authorization_ref": authorization_ref,
            "authorization_id": request["authorization_id"],
            "approved_by": request["approved_by"],
            "execution_principal": request["execution_principal"],
            "actor_id": request["execution_principal"],
            "dispatch_intent_ref": request["dispatch_intent_ref"],
            "request_digest": request["request_digest"],
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "contract_version": snapshot_contract_version,
            "workflow_session_id": session_id,
            "artifact_store_id": artifact_ref["store_id"],
            "artifact_id": artifact_ref["artifact_id"],
            "dossier_digest_sha256": artifact_ref["dossier_digest_sha256"],
            "content_digest_sha256": artifact_ref["content_digest_sha256"],
            "readback_verified": artifact_ref["readback_verified"],
            "verification_status": "VERIFIED",
            "delivery_status": "PUBLISHED",
            "human_decision_required": True,
            "funding_authorized": False,
            "external_side_effects_allowed": False,
        }
        task_id = request.get("task_id")
        if isinstance(task_id, str) and task_id.strip():
            receipt["task_id"] = task_id

        yield await ctx.emit_custom_event(
            "custom.scc.opportunity.dossier.ready_for_governance",
            payload={
                "phase": 5,
                "name": "scc_governance_handoff",
                "receipt": receipt,
            },
        )
        yield await ctx.completed({
            "status": "READY_FOR_SCC_REVIEW",
            "operation_id": request["operation_id"],
            "project_id": project_id,
            "plan_id": request["plan_id"],
            "scc_task_id": request["scc_task_id"],
            "task_id": request["scc_task_id"],
            "runtime_execution_id": request["task_id"],
            "request_id": request_id,
            "authorization_ref": authorization_ref,
            "authorization_id": request["authorization_id"],
            "approved_by": request["approved_by"],
            "execution_principal": request["execution_principal"],
            "dispatch_intent_ref": request["dispatch_intent_ref"],
            "request_digest": request["request_digest"],
            "snapshot_id": snapshot_id,
            "snapshot_digest": snapshot_digest,
            "contract_version": snapshot_contract_version,
            "dossier_digest": dossier["digest_sha256"],
            "artifact_id": artifact_ref["artifact_id"],
            "artifact_readback_verified": artifact_ref["readback_verified"],
            "human_decision_required": True,
        })
