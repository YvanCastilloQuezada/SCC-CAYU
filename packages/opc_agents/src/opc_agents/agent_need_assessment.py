"""Explainable first-pass assessment of whether an OPC agent role is needed.

This is a screening aid, not semantic proof. It reports lexical evidence and unknowns;
it never creates agents, grants permissions, or selects runtime tools.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
import unicodedata

from .agent_lifecycle import AgentIntake
from .dynamic_agents import AgentDefinitionRecord
from .registry import AgentRegistry


class AgentNeedAssessmentError(ValueError):
    pass


def _tokens(value: str) -> set[str]:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    normalized = "".join(c for c in normalized if not unicodedata.combining(c))
    return {token for token in re.findall(r"[a-z0-9+#.-]+", normalized) if len(token) > 2}


@dataclass(frozen=True)
class AgentCandidate:
    agent_id: str
    name: str
    evidence_terms: tuple[str, ...]
    matched_terms: tuple[str, ...]
    coverage_ratio: float


@dataclass(frozen=True)
class AgentNeedAssessment:
    intake_id: str
    project_id: str
    recommendation: str
    rationale: tuple[str, ...]
    candidates: tuple[AgentCandidate, ...]
    uncovered_terms: tuple[str, ...]
    overlap_warnings: tuple[str, ...]
    missing_information: tuple[str, ...]
    assessment_digest: str


class AgentNeedAnalyzer:
    """Compare one intake with base roles and same-project proposed/approved roles."""

    RECOMMENDATIONS = {
        "REUSE_EXISTING", "COMPOSE_TEAM", "CREATE_SPECIALIST", "REQUEST_CLARIFICATION"
    }

    def __init__(self, registry: AgentRegistry | None = None):
        self.registry = registry or AgentRegistry()

    def assess(self, intake: AgentIntake, *, project_definitions=()) -> AgentNeedAssessment:
        if isinstance(project_definitions, (str, bytes)):
            raise AgentNeedAssessmentError("project_definitions must be a collection")
        records = tuple(project_definitions)
        for record in records:
            if not isinstance(record, AgentDefinitionRecord):
                raise AgentNeedAssessmentError("project_definitions must contain AgentDefinitionRecord")
            if record.definition.project_id != intake.project_id:
                raise AgentNeedAssessmentError("cross-project definitions must not enter an assessment")
            canonical = json.dumps(record.definition.canonical_payload(), ensure_ascii=False,
                                   sort_keys=True, separators=(",", ":"))
            expected_digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if expected_digest != record.definition_digest:
                raise AgentNeedAssessmentError("dynamic definition digest mismatch")

        required = set()
        for group in (intake.required_knowledge, intake.required_integrations,
                      intake.data_domains, intake.problem_statement.split(),
                      intake.expected_outcome.split()):
            for item in group:
                required.update(_tokens(item))
        if not required:
            raise AgentNeedAssessmentError("intake has no analyzable requirement terms")

        rows = []
        for group_name in ("organizational_agents", "software_lifecycle_agents", "dynamic_specialists"):
            for row in self.registry.group(group_name):
                agent_id = row[0]
                if group_name == "dynamic_specialists":
                    name, terms, description = row[1], tuple(row[2]), row[3]
                else:
                    name, terms, description = row[2], (row[1], row[2], row[3]), row[3]
                evidence = set()
                for item in (*terms, description):
                    evidence.update(_tokens(str(item)))
                matched = tuple(sorted(required & evidence))
                if matched:
                    rows.append(AgentCandidate(agent_id, name, tuple(sorted(evidence)),
                                               matched, round(len(matched) / len(required), 4)))

        for record in records:
            if record.status not in {"PROPOSED", "APPROVED"}:
                continue
            definition = record.definition
            evidence = set()
            for item in (definition.name, definition.discipline, definition.specialization,
                         definition.purpose, *definition.competencies, *definition.responsibilities):
                evidence.update(_tokens(item))
            matched = tuple(sorted(required & evidence))
            if matched:
                rows.append(AgentCandidate(
                    definition.agent_id + "@" + definition.version, definition.name,
                    tuple(sorted(evidence)), matched, round(len(matched) / len(required), 4)
                ))

        rows.sort(key=lambda item: (-len(item.matched_terms), item.agent_id))
        covered = set().union(*(set(row.matched_terms) for row in rows)) if rows else set()
        uncovered = tuple(sorted(required - covered))
        top = [row for row in rows if row.matched_terms]
        missing = []
        if not intake.constraints:
            missing.append("constraints")
        if not intake.out_of_scope:
            missing.append("out_of_scope")
        if not intake.required_knowledge:
            missing.append("required_knowledge")
        if not intake.required_integrations:
            missing.append("required_integrations")

        # A team is justified only when at least two candidates contribute distinct terms.
        unique_contributors = []
        for candidate in top:
            other_terms = set().union(*(set(other.matched_terms) for other in top if other != candidate)) if len(top) > 1 else set()
            if set(candidate.matched_terms) - other_terms:
                unique_contributors.append(candidate)
        combined_coverage = len(covered) / len(required)

        # Avoid overclaiming: lexical overlap can identify candidates, not prove competence.
        if missing:
            recommendation = "REQUEST_CLARIFICATION"
            rationale = ("La ficha de necesidad carece de campos relevantes para delimitar el rol.",
                         "La coincidencia léxica no demuestra capacidad técnica.")
        elif not top:
            recommendation = "CREATE_SPECIALIST"
            rationale = ("No se encontraron coincidencias léxicas en el catálogo ni en los agentes del proyecto.",
                         "La creación sigue siendo una propuesta que requiere diseño y revisión.")
        elif len(unique_contributors) >= 2 and combined_coverage >= 0.75 and len(uncovered) <= max(1, int(len(required) * 0.25)):
            recommendation = "COMPOSE_TEAM"
            rationale = ("Varios roles presentan cobertura léxica complementaria.",
                         "La composición debe validarse por responsabilidades y entregables no solapados.")
        elif top[0].coverage_ratio >= 0.5 and len(uncovered) <= max(1, int(len(required) * 0.25)):
            recommendation = "REUSE_EXISTING"
            rationale = ("Un rol existente concentra la mayor coincidencia léxica.",
                         "Usar overlay de tarea antes de crear un nuevo agente.")
        else:
            recommendation = "CREATE_SPECIALIST"
            rationale = ("El catálogo presenta cobertura parcial o fragmentada.",
                         "Definir un especialista sólo para la brecha estable y recurrente; no para una tarea puntual.")

        overlaps = []
        for left_index, left in enumerate(top):
            for right in top[left_index + 1:]:
                common = sorted(set(left.matched_terms) & set(right.matched_terms))
                if common:
                    overlaps.append(f"{left.agent_id} / {right.agent_id}: {', '.join(common)}")
        payload = {
            "intake_id": intake.intake_id, "project_id": intake.project_id,
            "recommendation": recommendation, "rationale": rationale,
            "candidates": [asdict(row) for row in rows], "uncovered_terms": uncovered,
            "overlap_warnings": tuple(overlaps), "missing_information": tuple(missing),
        }
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                           separators=(",", ":")).encode()).hexdigest()
        return AgentNeedAssessment(
            intake.intake_id, intake.project_id, recommendation, rationale, tuple(rows),
            uncovered, tuple(overlaps), tuple(missing), digest,
        )
