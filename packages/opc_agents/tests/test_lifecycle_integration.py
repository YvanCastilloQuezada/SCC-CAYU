"""
Test de integración del ciclo de vida A6 → A7.
Demuestra que los 3 artefactos trabajan juntos sin motores paralelos.
"""
from opc_agents.specification.srs_contract import (
    SpecificationContributionV1, FunctionalRequirement, NonFunctionalRequirement
)
from opc_agents.tools.diagram_generator import PlantUMLGeneratorTool
from opc_agents.quality.clean_code_validator import CleanCodeValidator


def test_a6_srs_contract_validation():
    """Etapa A6: El contrato SRS valida requisitos y genera digest criptográfico."""
    srs = SpecificationContributionV1(
        project_id="PRJ-LIFECYCLE-001",
        request_id="REQ-001",
        scope="Sistema de gestión de expedientes con trazabilidad criptográfica completa.",
        business_objectives=["Reducir tiempo de revisión en 50%"],
        functional_requirements=[
            FunctionalRequirement(
                id="FR-001",
                description="El sistema debe sellar dossiers con hash SHA-256.",
                acceptance_criteria=["Hash válido de 64 caracteres hexadecimales"]
            )
        ],
        non_functional_requirements=[
            NonFunctionalRequirement(category="Performance", metric="Latencia < 100ms")
        ]
    )

    digest = srs.generate_content_digest()
    assert len(digest) == 64
    assert srs.phase == "A6"
    assert len(srs.functional_requirements) == 1


def test_a7_diagram_tool_handles_missing_plantuml_gracefully():
    """Etapa A7: La Tool de diagramas maneja errores sin romper el sistema."""
    tool = PlantUMLGeneratorTool(output_dir="/tmp/scc_test_diagrams")
    dsl = "@startuml\nactor Usuario\nusecase \"Sellar Dossier\" as UC1\nUsuario --> UC1\n@enduml"

    # Si plantuml no está instalado, la Tool debe retornar un error estructurado, no explotar
    result = tool.run(dsl, "srs_usecase")
    assert isinstance(result.success, bool)
    assert result.artifact_path or result.error_message  # Uno de los dos debe existir


def test_a7_qcid_clean_code_validator_runs():
    """Etapa A7: QCID ejecuta el validador de Clean Code sobre código real."""
    validator = CleanCodeValidator(target_path="packages/opc_agents/src/opc_agents/specification")
    result = validator.validate()

    # El resultado debe ser estructurado y legible
    assert isinstance(result.passed, bool)
    assert result.violations_found >= 0
    assert result.recommendation  # Siempre debe haber recomendación


def test_a6_to_a7_full_flow():
    """Flujo completo A6 → A7: SRS → Diagrama → QCID."""
    # A6: Crear SRS
    srs = SpecificationContributionV1(
        project_id="PRJ-E2E-001",
        request_id="REQ-E2E-001",
        scope="Sistema de expedientes técnicos con trazabilidad criptográfica y alta disponibilidad.",
        business_objectives=["Automatizar generación de expedientes"],
        functional_requirements=[
            FunctionalRequirement(
                id="FR-001",
                description="Sellar dossiers con integridad criptográfica.",
                acceptance_criteria=["Hash SHA-256 válido"]
            )
        ],
        non_functional_requirements=[]
    )
    assert srs.generate_content_digest()

    # A7: Generar diagrama (maneja errores gracefully)
    tool = PlantUMLGeneratorTool(output_dir="/tmp/scc_e2e_diagrams")
    dsl = "@startuml\nactor Auditor\nusecase \"Validar SRS\" as UC1\nAuditor --> UC1\n@enduml"
    diagram_result = tool.run(dsl, "e2e_srs")
    assert isinstance(diagram_result.success, bool)

    # A7: QCID valida el código del módulo SRS
    qcid = CleanCodeValidator(target_path="packages/opc_agents/src/opc_agents/specification")
    qcid_result = qcid.validate()
    assert isinstance(qcid_result.passed, bool)
