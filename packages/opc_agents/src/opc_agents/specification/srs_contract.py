"""
Contrato de Especificación de Requerimientos de Software (SRS).
Etapa A6: Definición y Requisitos.
Integración: scc.specification.contribution.v1
"""
from pydantic import BaseModel, Field, field_validator
from typing import List
import hashlib


class FunctionalRequirement(BaseModel):
    id: str = Field(..., description="Identificador único, ej: FR-001")
    description: str = Field(..., min_length=10, description="Descripción clara y sin ambigüedades")
    acceptance_criteria: List[str] = Field(..., min_length=1, description="Criterios medibles")


class NonFunctionalRequirement(BaseModel):
    category: str = Field(..., description="Categoría: Performance, Security, Availability")
    metric: str = Field(..., description="Métrica objetiva, ej: 'Latencia < 100ms en p95'")


class SpecificationContributionV1(BaseModel):
    """Contrato canónico para la contribución de especificaciones en SCC-CAYU."""
    project_id: str = Field(..., description="ID del proyecto en SCC")
    request_id: str = Field(..., description="ID de la solicitud de cambio")
    phase: str = Field(default="A6", description="Etapa del ciclo de vida")

    scope: str = Field(..., min_length=20, description="Alcance del proyecto")
    business_objectives: List[str] = Field(..., min_length=1)

    functional_requirements: List[FunctionalRequirement]
    non_functional_requirements: List[NonFunctionalRequirement]

    dossier_digest_sha256: str = Field(default="", pattern=r"^[a-f0-9]{64}$")

    @field_validator('functional_requirements')
    @classmethod
    def must_have_requirements(cls, v: List[FunctionalRequirement]) -> List[FunctionalRequirement]:
        if not v:
            raise ValueError("Una SRS válida debe contener al menos 1 requisito funcional")
        return v

    def generate_content_digest(self) -> str:
        """Genera el hash SHA-256 del contenido para trazabilidad."""
        content = self.model_dump_json(exclude={'dossier_digest_sha256'})
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
