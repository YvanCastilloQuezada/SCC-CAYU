"""CAYU 0.28.0 public-workflow adapter for five-phase opportunity review.

The calling CAYU application supplies an SCC-authorized request and an existing
workflow session. This module never authenticates SCC users or performs side effects.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, AsyncIterator, Mapping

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


_USAGE_FIELDS = (
    "input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "cached_input_tokens",
    "total_tokens",
    "model_calls",
    "unmeasured_model_calls",
)


def _step_usage(result: Any) -> dict[str, Any]:
    raw = getattr(result, "usage", None)
    if raw is None:
        return {"usage_available": False, **{field: 0 for field in _USAGE_FIELDS}}
    values: dict[str, Any] = {"usage_available": True}
    for field in _USAGE_FIELDS:
        value = getattr(raw, field, None)
        if type(value) is not int or value < 0:
            raise RuntimeError(f"workflow usage field {field} must be a non-negative integer")
        values[field] = value
    return values


def _aggregate_usage(results: Mapping[str, Any]) -> dict[str, Any]:
    if set(results) != {"strategic", "technical", "financial", "red_team", "integrator"}:
        raise RuntimeError("usage aggregation requires all five opportunity steps")
    steps = {name: _step_usage(result) for name, result in results.items()}
    totals = {
        field: sum(step_usage[field] for step_usage in steps.values())
        for field in _USAGE_FIELDS
    }
    complete = all(
        step_usage["usage_available"]
        and step_usage["model_calls"] > 0
        and step_usage["unmeasured_model_calls"] == 0
        for step_usage in steps.values()
    )
    return {
        "contract": "cayu.model-usage.v1",
        "measurement_status": "MEASURED" if complete else "INCOMPLETE",
        **totals,
        "steps": steps,
    }


def _canonical_digest(value: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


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


class OpportunityEvaluationWorkflow(WorkflowBase):
    """Three parallel independent judges, Red Team, integrator and SCC handoff."""

    spec = WorkflowSpec(
        name="scc-opportunity-evaluation-five-phase",
        metadata={
            "contract": "scc.opportunity.evaluation.v1",
            "phase_count": 5,
            "agent_count": 5,
            "external_side_effects": False,
            "human_decision_required": True,
        },
    )

    def __init__(
        self, app, *, request: Mapping[str, Any], artifact_store: Any,
        environment_name: str = "local", spec=None, journal_factory=None,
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

    async def run(self, session_id: str) -> AsyncIterator[Any]:
        request = self.request
        required = ("project_id", "plan_id", "scc_task_id", "request_id", "authorization_ref", "idea")
        if any(not isinstance(request.get(key), str) or not request[key].strip() for key in required):
            raise ValueError("project_id, request_id, authorization_ref and idea are required")
        ctx = self.context(session_id)
        project_id, plan_id, scc_task_id, request_id, authorization_ref, idea = (
            request[key] for key in required
        )
        yield await ctx.start({
            "contract": "scc.opportunity.evaluation.v1",
            "project_id": project_id,
            "plan_id": plan_id,
            "scc_task_id": scc_task_id,
            "request_id": request_id,
            "phase": 1,
        })

        common = {
            "project_id": project_id,
            "plan_id": plan_id,
            "scc_task_id": scc_task_id,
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
            metadata={"contract": "scc.opportunity.evaluation.v1"},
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
            "scc.opportunity.phase.completed",
            payload={"phase": 1, "name": "independent_assessments", "roles": list(opinions)},
        )

        # Phase 2: Red Team challenges the original records; it cannot edit them.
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
            "scc.opportunity.phase.completed",
            payload={"phase": 2, "name": "adversarial_review"},
        )

        # Phase 3: Integrator receives originals plus challenge and produces a new record.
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
            "scc.opportunity.phase.completed",
            payload={"phase": 3, "name": "integrator_synthesis"},
        )

        # Phase 4: deterministic verification; model output is never its own verifier.
        dossier = build_opportunity_dossier(
            project_id=project_id, plan_id=plan_id, scc_task_id=scc_task_id,
            request_id=request_id, authorization_ref=authorization_ref, idea=idea,
            opinions_raw=opinions, red_team_raw=red_team,
            integrator_raw=integrator, session_refs=session_refs,
        )
        yield await ctx.emit_custom_event(
            "scc.opportunity.phase.completed",
            payload={
                "phase": 4, "name": "contract_verification",
                "verification_status": "VERIFIED",
                "dossier_digest": dossier["digest_sha256"],
            },
        )

        # Phase 5: publish the exact verified dossier before announcing readiness.
        artifact_ref = await persist_opportunity_dossier(
            self.artifact_store, dossier, environment_name=self.environment_name,
        )
        usage = _aggregate_usage({
            "strategic": parallel_result.results[0],
            "technical": parallel_result.results[1],
            "financial": parallel_result.results[2],
            "red_team": red_result,
            "integrator": integration_result,
        })
        usage_digest_sha256 = _canonical_digest(usage)
        # The event is a delivery receipt, not a second copy of the dossier.
        # SCC retrieves the immutable artifact and verifies its digest independently.
        receipt = {
            "receipt_contract": "scc.opportunity.dossier.receipt.v1",
            "project_id": project_id,
            "plan_id": plan_id,
            "scc_task_id": scc_task_id,
            "request_id": request_id,
            "authorization_ref": authorization_ref,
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
            "usage": usage,
            "usage_digest_sha256": usage_digest_sha256,
        }
        task_id = request.get("task_id")
        if isinstance(task_id, str) and task_id.strip():
            receipt["task_id"] = task_id

        yield await ctx.emit_custom_event(
            "scc.opportunity.dossier.ready_for_governance",
            payload={
                "phase": 5,
                "name": "scc_governance_handoff",
                "receipt": receipt,
            },
        )
        yield await ctx.completed({
            "status": "READY_FOR_SCC_REVIEW",
            "project_id": project_id,
            "plan_id": plan_id,
            "scc_task_id": scc_task_id,
            "request_id": request_id,
            "authorization_ref": authorization_ref,
            "workflow_session_id": session_id,
            "dossier_digest": dossier["digest_sha256"],
            "artifact_id": artifact_ref["artifact_id"],
            "content_digest": artifact_ref["content_digest_sha256"],
            "artifact_readback_verified": artifact_ref["readback_verified"],
            "receipt": receipt,
            "usage": usage,
            "usage_digest_sha256": usage_digest_sha256,
            "human_decision_required": True,
            "funding_authorized": False,
            "external_side_effects_allowed": False,
        })
