"""Project-scoped design of complementary multi-agent teams.

This module proposes team composition from technically specified agents. It does not
create definitions, approve agents, assign workers, grant permissions or execute tasks.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from collections.abc import Iterable

from .agent_lifecycle import AgentIntake
from .agent_specification import AgentTechnicalSpecification


class AgentTeamDesignError(ValueError):
    pass


def _text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AgentTeamDesignError(f"{field} must be non-empty")
    return value.strip()


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


@dataclass(frozen=True)
class AgentTeamInterface:
    producer_agent_id: str
    consumer_agent_id: str
    output_name: str
    input_name: str
    schema_ref: str


@dataclass(frozen=True)
class AgentTeamMember:
    agent_id: str
    agent_version: str
    specification_version: str
    specification_digest: str
    responsibilities: tuple[str, ...]
    depends_on: tuple[str, ...]


@dataclass(frozen=True)
class AgentTeamProposal:
    team_id: str
    project_id: str
    intake_id: str
    objective: str
    decomposition_rationale: str
    members: tuple[AgentTeamMember, ...]
    coverage: tuple[tuple[str, str, str], ...]
    interfaces: tuple[AgentTeamInterface, ...]
    acceptance_criteria: tuple[str, ...]
    risks: tuple[str, ...]
    digest: str

    def canonical_payload(self) -> dict:
        payload = asdict(self)
        payload.pop("digest", None)
        return payload


class AgentTeamDesigner:
    """Validates explicit coverage, responsibility boundaries and dependency DAG."""

    def design(
        self,
        intake: AgentIntake,
        specifications: Iterable[AgentTechnicalSpecification],
        *,
        coverage: dict[str, dict[str, tuple[str, ...]]],
        decomposition_rationale: str,
        acceptance_criteria: Iterable[str],
        risks: Iterable[str] = (),
    ) -> AgentTeamProposal:
        specs = tuple(specifications)
        if len(specs) < 2:
            raise AgentTeamDesignError("a team proposal requires at least two specialists")
        ids = [spec.agent_id for spec in specs]
        if len(ids) != len(set(ids)):
            raise AgentTeamDesignError("team contains duplicate agent IDs")
        by_id = {spec.agent_id: spec for spec in specs}
        for spec in specs:
            if spec.project_id != intake.project_id or spec.intake_id != intake.intake_id:
                raise AgentTeamDesignError("all specifications must match the intake project and ID")
        if set(coverage) != set(by_id):
            raise AgentTeamDesignError("coverage must define exactly the proposed team members")

        required = {
            "knowledge": set(intake.required_knowledge),
            "integrations": set(intake.required_integrations),
            "data_domains": set(intake.data_domains),
        }
        coverage_rows: list[tuple[str, str, str]] = []
        for agent_id, domains in coverage.items():
            if set(domains) != set(required):
                raise AgentTeamDesignError("each member must declare knowledge, integrations and data_domains coverage")
            for kind, required_items in required.items():
                declared = tuple(_text(item, f"coverage.{kind}") for item in domains[kind])
                if len(declared) != len(set(declared)):
                    raise AgentTeamDesignError(f"duplicate {kind} coverage for {agent_id}")
                for item in declared:
                    if item not in required_items:
                        raise AgentTeamDesignError(f"coverage item is outside intake {kind}: {item}")
                    coverage_rows.append((kind, item, agent_id))
        for kind, items in required.items():
            missing = items - {item for row_kind, item, _ in coverage_rows if row_kind == kind}
            if missing:
                raise AgentTeamDesignError(f"uncovered intake {kind}: {', '.join(sorted(missing))}")

        responsibility_owner: dict[str, str] = {}
        members = []
        for spec in specs:
            local = tuple(_key(item) for item in spec.responsibilities)
            if len(local) != len(set(local)):
                raise AgentTeamDesignError(f"duplicate responsibilities inside {spec.agent_id}")
            for responsibility in local:
                if responsibility in responsibility_owner:
                    raise AgentTeamDesignError(
                        f"responsibility overlap between {responsibility_owner[responsibility]} and {spec.agent_id}"
                    )
                responsibility_owner[responsibility] = spec.agent_id
            dependencies = tuple(spec.dependencies)
            if len(dependencies) != len(set(dependencies)):
                raise AgentTeamDesignError(f"duplicate dependencies for {spec.agent_id}")
            unknown = set(dependencies) - set(by_id)
            if unknown:
                raise AgentTeamDesignError(
                    f"team dependency for {spec.agent_id} is not a team member: {', '.join(sorted(unknown))}"
                )
            if spec.agent_id in dependencies:
                raise AgentTeamDesignError("agent cannot depend on itself")
            members.append(AgentTeamMember(
                spec.agent_id, spec.agent_version, spec.version,
                _digest(spec.canonical_payload()), spec.responsibilities, dependencies,
            ))

        # Reject dependency cycles using a deterministic depth-first traversal.
        visiting: set[str] = set()
        visited: set[str] = set()
        def visit(agent_id: str):
            if agent_id in visiting:
                raise AgentTeamDesignError("team dependency graph contains a cycle")
            if agent_id in visited:
                return
            visiting.add(agent_id)
            for dependency in by_id[agent_id].dependencies:
                visit(dependency)
            visiting.remove(agent_id)
            visited.add(agent_id)
        for agent_id in sorted(by_id):
            visit(agent_id)

        interfaces = []
        for producer in specs:
            for consumer in specs:
                if producer.agent_id == consumer.agent_id:
                    continue
                for output in producer.outputs:
                    for input_contract in consumer.inputs:
                        if output.name == input_contract.name and output.schema_ref == input_contract.schema_ref:
                            interfaces.append(AgentTeamInterface(
                                producer.agent_id, consumer.agent_id, output.name,
                                input_contract.name, output.schema_ref,
                            ))

        criteria = tuple(_text(item, "acceptance_criteria") for item in acceptance_criteria)
        risk_items = tuple(_text(item, "risks") for item in risks)
        if len(criteria) != len(set(criteria)) or not criteria:
            raise AgentTeamDesignError("team acceptance criteria must be non-empty and unique")
        if len(risk_items) != len(set(risk_items)):
            raise AgentTeamDesignError("team risks must be unique")
        rationale = _text(decomposition_rationale, "decomposition_rationale")
        team_id = "opc.team." + intake.project_id.lower().replace("_", "-") + "." + intake.intake_id.lower().replace("_", "-")
        payload = {
            "team_id": team_id, "project_id": intake.project_id, "intake_id": intake.intake_id,
            "objective": intake.expected_outcome, "decomposition_rationale": rationale,
            "members": [asdict(member) for member in members],
            "coverage": sorted(coverage_rows),
            "interfaces": [asdict(item) for item in interfaces],
            "acceptance_criteria": criteria, "risks": risk_items,
        }
        return AgentTeamProposal(
            team_id, intake.project_id, intake.intake_id, intake.expected_outcome,
            rationale, tuple(members), tuple(sorted(coverage_rows)), tuple(interfaces),
            criteria, risk_items, _digest(payload),
        )
