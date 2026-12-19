"""Bounded, evidence-oriented committee orchestration.

The module is runtime-neutral on purpose: CAYU must inject its native agent
invocation callable. This avoids importing private Cayu modules or guessing
an undocumented 0.28.0 API.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Protocol, Sequence
import hashlib
import json

from .cayu_bridge import BASE_REVIEW_AGENTS
from .selection import select_specialists


class AgentInvoker(Protocol):
    def __call__(self, *, agent_id: str, task: Mapping[str, Any]) -> Mapping[str, Any]: ...


@dataclass(frozen=True)
class AgentOpinion:
    agent_id: str
    position: str
    summary: str
    evidence: list[dict[str, Any]] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    confidence: float | None = None
    dissent_from: list[str] = field(default_factory=list)
    execution_status: str = "COMPLETED"


@dataclass(frozen=True)
class CommitteeResult:
    contract: str
    request_id: str
    project_id: str
    recommendation: str
    executive_summary: str
    opinions: list[dict[str, Any]]
    round_summaries: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    assumptions: list[str]
    risks: list[str]
    unresolved_questions: list[str]
    human_decision_required: bool
    created_at: str
    digest_sha256: str


class CommitteeExecutionError(RuntimeError):
    pass


def _canonical_digest(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _string_list(value: Any) -> list[str]:
    """Normalize an untrusted model field without iterating strings or mappings."""
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if isinstance(item, (str, int, float)) and str(item).strip()]


def _object_list(value: Any) -> list[dict[str, Any]]:
    """Keep only object-shaped evidence records from model output."""
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, Mapping)]


def _validate_opinion(agent_id: str, raw: Mapping[str, Any]) -> AgentOpinion:
    if not isinstance(raw, Mapping):
        raise CommitteeExecutionError(f"{agent_id} returned a non-object opinion")
    position = str(raw.get("position", "INSUFFICIENT_EVIDENCE")).upper()
    allowed = {"SUPPORT", "CONDITIONAL", "OPPOSE", "INSUFFICIENT_EVIDENCE"}
    if position not in allowed:
        position = "INSUFFICIENT_EVIDENCE"
    confidence = raw.get("confidence")
    if confidence is not None:
        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            confidence = None
        if confidence is not None and not 0.0 <= confidence <= 1.0:
            confidence = None
    return AgentOpinion(
        agent_id=agent_id,
        position=position,
        summary=str(raw.get("summary", "")).strip(),
        evidence=_object_list(raw.get("evidence")),
        assumptions=_string_list(raw.get("assumptions")),
        risks=_string_list(raw.get("risks")),
        questions=_string_list(raw.get("questions")),
        confidence=confidence,
        dissent_from=_string_list(raw.get("dissent_from")),
        execution_status="COMPLETED",
    )


class OpportunityCommittee:
    """Runs independent analysis, cross-examination and final synthesis."""

    def __init__(self, invoke_agent: AgentInvoker, max_rounds: int = 2, max_specialists: int = 6):
        if not callable(invoke_agent):
            raise TypeError("invoke_agent must be a callable supplied by CAYU")
        if not 1 <= max_rounds <= 2:
            raise ValueError("max_rounds must be between 1 and 2")
        if not 0 <= max_specialists <= 12:
            raise ValueError("max_specialists must be between 0 and 12")
        self.invoke_agent = invoke_agent
        self.max_rounds = max_rounds
        self.max_specialists = max_specialists

    def run(self, *, project_id: str, request_id: str, idea: str,
            context: Mapping[str, Any] | None = None) -> CommitteeResult:
        if not all(isinstance(v, str) and v.strip() for v in (project_id, request_id, idea)):
            raise ValueError("project_id, request_id and idea are required")
        context = dict(context or {})
        specialists = select_specialists(idea, max_specialists=self.max_specialists)
        # Red Team and moderator are control roles, not initial analysts.
        core_roles = BASE_REVIEW_AGENTS[:5]
        participants = list(dict.fromkeys(core_roles + specialists))
        task = {
            "contract": "scc.cayu.committee.agent_task.v1",
            "project_id": project_id,
            "request_id": request_id,
            "idea": idea,
            "context": context,
            "instructions": {
                "evidence_required": True,
                "separate_evidence_estimates_assumptions": True,
                "may_recommend_no_go": True,
                "do_not_invent_market_data": True,
                "return_json_object": True,
            },
        }

        opinions: list[AgentOpinion] = []
        for agent_id in participants:
            try:
                opinions.append(_validate_opinion(agent_id, self.invoke_agent(agent_id=agent_id, task=task)))
            except Exception as exc:
                opinions.append(AgentOpinion(
                    agent_id=agent_id,
                    position="INSUFFICIENT_EVIDENCE",
                    summary=f"Agent execution failed: {type(exc).__name__}",
                    risks=["No se obtuvo una evaluación verificable de este rol."],
                    execution_status="FAILED",
                ))

        round_summaries = []
        for round_number in range(1, self.max_rounds + 1):
            debate_input = {
                **task,
                "round": round_number,
                "phase": "red_team_challenge",
                "opinions": [asdict(x) for x in opinions],
                "instruction": (
                    "Actúa como Red Team independiente. Señala contradicciones, "
                    "supuestos sin evidencia, riesgos omitidos y pruebas necesarias. "
                    "No inventes datos. Devuelve JSON con summary, unresolved_questions, "
                    "new_risks y material_changes."
                ),
            }
            red_team_completed = False
            try:
                review = self.invoke_agent(agent_id="sdlc.red_team", task=debate_input)
                if not isinstance(review, Mapping):
                    raise TypeError("Red Team response must be an object")
                # A structurally valid but empty challenge is not a completed review.
                if not str(review.get("summary", "")).strip():
                    raise ValueError("Red Team summary is empty")
                red_team_completed = True
            except Exception as exc:
                review = {
                    "summary": f"Red Team no disponible: {type(exc).__name__}",
                    "unresolved_questions": ["Revisión adversarial no completada."],
                    "new_risks": ["La revisión independiente no pudo ejecutarse."],
                    "material_changes": [],
                }

            # Each specialist gets a right of reply. Their revised opinion is
            # retained in the dossier; no agent can silently overwrite another.
            revised = []
            replies_completed = 0
            for opinion in opinions:
                reply_task = {
                    **task,
                    "phase": "cross_examination_reply",
                    "round": round_number,
                    "own_previous_opinion": asdict(opinion),
                    "red_team_challenge": dict(review),
                    "other_opinions": [asdict(x) for x in opinions if x.agent_id != opinion.agent_id],
                    "instruction": (
                        "Responde a las objeciones del Red Team. Corrige tu postura si la evidencia "
                        "lo exige; conserva explícitamente los desacuerdos. No inventes fuentes. "
                        "Devuelve el mismo objeto JSON de opinión."
                    ),
                }
                try:
                    reply = self.invoke_agent(agent_id=opinion.agent_id, task=reply_task)
                    validated_reply = _validate_opinion(opinion.agent_id, reply)
                    if not validated_reply.summary:
                        raise ValueError("right-of-reply summary is empty")
                    revised.append(validated_reply)
                    replies_completed += 1
                except Exception:
                    revised.append(opinion)
            opinions = revised
            round_summaries.append({
                "round": round_number,
                "summary": str(review.get("summary", "")),
                "unresolved_questions": _string_list(review.get("unresolved_questions")),
                "new_risks": _string_list(review.get("new_risks")),
                "material_changes": _string_list(review.get("material_changes")),
                "red_team_completed": red_team_completed,
                "replies_completed": replies_completed,
                "replies_required": len(opinions),
            })

        synthesis_task = {
            **task,
            "phase": "synthesis",
            "opinions": [asdict(x) for x in opinions],
            "round_summaries": round_summaries,
            "instruction": (
                "Eres el moderador independiente. Sintetiza sin ocultar desacuerdos. "
                "Recomienda GO, NO_GO o PIVOT. Si faltan evidencias críticas, no recomiendes "
                "GO. No eres autoridad de inversión. Devuelve JSON con recommendation, "
                "executive_summary, evidence, assumptions, risks y unresolved_questions."
            ),
        }
        try:
            synthesis = self.invoke_agent(agent_id="sdlc.committee_moderator", task=synthesis_task)
        except Exception as exc:
            synthesis = {
                "recommendation": "PIVOT",
                "executive_summary": f"No se pudo completar la síntesis: {type(exc).__name__}. Requiere revisión humana.",
                "evidence": [],
                "assumptions": [],
                "risks": ["Síntesis del comité no completada."],
                "unresolved_questions": ["Repetir el comité después de corregir la ejecución."],
            }
        if not isinstance(synthesis, Mapping):
            synthesis = {
                "recommendation": "PIVOT",
                "executive_summary": "El moderador devolvió una respuesta no estructurada. Requiere revisión humana.",
                "evidence": [],
                "assumptions": [],
                "risks": ["Formato de síntesis inválido."],
                "unresolved_questions": ["Repetir el comité con salida JSON válida."],
            }
        recommendation = str(synthesis.get("recommendation", "PIVOT")).upper()
        if recommendation not in {"GO", "NO_GO", "PIVOT"}:
            recommendation = "PIVOT"

        # GO is funding-facing: require structured evidence and no unresolved questions.
        synthesis_evidence = _object_list(synthesis.get("evidence"))
        synthesis_questions = _string_list(synthesis.get("unresolved_questions"))
        # Red Team findings are independent control evidence. The moderator
        # cannot erase unresolved adversarial questions from the final gate.
        red_team_questions = [
            question
            for item in round_summaries
            for question in item["unresolved_questions"]
        ]
        red_team_risks = [
            risk
            for item in round_summaries
            for risk in item["new_risks"]
        ]
        synthesis_questions = list(dict.fromkeys(synthesis_questions + red_team_questions))
        synthesis_risks = list(dict.fromkeys(
            _string_list(synthesis.get("risks")) + red_team_risks
        ))
        # A GO requires the five core disciplines to have completed independent
        # analysis, every Red Team round to have completed, and a full right of reply.
        core_opinions = {op.agent_id: op for op in opinions if op.agent_id in core_roles}
        core_quorum = (
            len(core_opinions) == len(core_roles)
            and all(op.execution_status == "COMPLETED" for op in core_opinions.values())
        )
        adversarial_complete = all(
            item["red_team_completed"]
            and item["replies_completed"] == item["replies_required"]
            for item in round_summaries
        )
        if recommendation == "GO" and (
            not synthesis_evidence or synthesis_questions or not core_quorum or not adversarial_complete
        ):
            recommendation = "PIVOT"

        body = {
            "contract": "scc.cayu.committee_result.v1",
            "request_id": request_id,
            "project_id": project_id,
            "recommendation": recommendation,
            "executive_summary": str(synthesis.get("executive_summary", "")),
            "opinions": [asdict(x) for x in opinions],
            "round_summaries": round_summaries,
            "evidence": synthesis_evidence,
            "assumptions": _string_list(synthesis.get("assumptions")),
            "risks": synthesis_risks,
            "unresolved_questions": synthesis_questions,
            "human_decision_required": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        digest = _canonical_digest(body)
        return CommitteeResult(**body, digest_sha256=digest)
