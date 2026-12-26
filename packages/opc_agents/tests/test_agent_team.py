from dataclasses import replace

import pytest

from opc_agents.agent_team import AgentTeamDesignError, AgentTeamDesigner
from opc_agents.agent_specification import DataContract
from test_agent_specification import fixture_pair, specification


def team_specs():
    intake, _ = fixture_pair()
    first = replace(
        specification(),
        dependencies=(),
        responsibilities=("validate FHIR profiles",),
        outputs=(DataContract("Validation package", "Validated package", "schemas/package.json",
                              ("schema valid",), "INTERNAL"),),
    )
    second = replace(
        first,
        agent_id="opc.specialist.fhir-reporting",
        professional_identity="FHIR Reporting Specialist",
        discipline="Health Informatics",
        specialization="Conformance Reporting",
        purpose="Compile conformance findings",
        responsibilities=("compile conformance findings",),
        dependencies=(first.agent_id,),
        inputs=(DataContract("Validation package", "Validated package", "schemas/package.json",
                             ("schema valid",), "INTERNAL"),),
        outputs=(DataContract("Final report", "Final report", "schemas/final.json",
                              ("traceable",), "INTERNAL"),),
    )
    coverage = {
        first.agent_id: {
            "knowledge": ("FHIR",), "integrations": ("FHIR test server",),
            "data_domains": ("synthetic clinical data",),
        },
        second.agent_id: {
            "knowledge": (), "integrations": (), "data_domains": (),
        },
    }
    return intake, first, second, coverage


def test_team_design_binds_specs_and_explicitly_covers_intake():
    intake, first, second, coverage = team_specs()
    proposal = AgentTeamDesigner().design(
        intake, (first, second), coverage=coverage,
        decomposition_rationale="One role validates resources; the second independently compiles evidence.",
        acceptance_criteria=("Every required intake domain has an accountable specialist.",),
    )
    assert len(proposal.members) == 2
    assert proposal.digest
    assert len(proposal.interfaces) == 1
    assert proposal.interfaces[0].producer_agent_id == first.agent_id
    assert proposal.interfaces[0].consumer_agent_id == second.agent_id


def test_team_rejects_uncovered_intake_domain():
    intake, first, second, coverage = team_specs()
    coverage[first.agent_id]["knowledge"] = ()
    with pytest.raises(AgentTeamDesignError, match="uncovered intake"):
        AgentTeamDesigner().design(
            intake, (first, second), coverage=coverage,
            decomposition_rationale="Distinct responsibilities.",
            acceptance_criteria=("Coverage complete.",),
        )


def test_team_rejects_duplicate_responsibility_ownership():
    intake, first, second, coverage = team_specs()
    second = replace(second, responsibilities=first.responsibilities)
    with pytest.raises(AgentTeamDesignError, match="overlap"):
        AgentTeamDesigner().design(
            intake, (first, second), coverage=coverage,
            decomposition_rationale="Distinct roles.",
            acceptance_criteria=("No overlap.",),
        )


def test_team_rejects_dependency_cycle():
    intake, first, second, coverage = team_specs()
    first = replace(first, dependencies=(second.agent_id,))
    with pytest.raises(AgentTeamDesignError, match="cycle"):
        AgentTeamDesigner().design(
            intake, (first, second), coverage=coverage,
            decomposition_rationale="Cyclic dependencies are invalid.",
            acceptance_criteria=("Acyclic dependency graph.",),
        )


def test_team_rejects_cross_project_specification():
    intake, first, second, coverage = team_specs()
    second = replace(second, project_id="OTHER")
    with pytest.raises(AgentTeamDesignError, match="match the intake"):
        AgentTeamDesigner().design(
            intake, (first, second), coverage=coverage,
            decomposition_rationale="Project isolation.",
            acceptance_criteria=("Same project.",),
        )


def test_team_rejects_dependency_outside_team():
    intake, first, second, coverage = team_specs()
    second = replace(second, dependencies=("opc.specialist.external-role",))
    with pytest.raises(AgentTeamDesignError, match="not a team member"):
        AgentTeamDesigner().design(
            intake, (first, second), coverage=coverage,
            decomposition_rationale="Closed team boundary.",
            acceptance_criteria=("Dependencies are explicit.",),
        )
