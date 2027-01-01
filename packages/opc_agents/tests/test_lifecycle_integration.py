from opc_agents.specification.srs_contract import SpecificationContributionV1, FunctionalRequirement, NonFunctionalRequirement
from opc_agents.tools.architecture_diagram_tool import StructurizrDSLTool

def test_a6_srs_contract_validation():
    srs = SpecificationContributionV1(
        project_id="PRJ-001", request_id="REQ-001",
        scope="Sistema de gestión de expedientes con trazabilidad criptográfica completa.",
        business_objectives=["Reducir tiempo de revisión en 50%"],
        functional_requirements=[FunctionalRequirement(id="FR-001", description="El sistema debe sellar dossiers con hash SHA-256.", acceptance_criteria=["Hash válido"])],
        non_functional_requirements=[]
    )
    assert len(srs.generate_content_digest()) == 64

def test_a7_diagram_tool_sanitization():
    tool = StructurizrDSLTool(output_dir="/tmp/scc_test_diagrams")
    result = tool.generate_c4_context("dummy", "../../../etc")
    assert not result.success
    assert "inválido" in result.error_message
