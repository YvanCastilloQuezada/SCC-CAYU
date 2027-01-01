"""Contrato Inmutable de Especificación de Requerimientos (SRS) - Hardened"""
from pydantic import BaseModel, Field, field_validator
from typing import List
import hashlib

class FunctionalRequirement(BaseModel):
    id: str = Field(..., pattern=r"^FR-\d{3}$", description="Ej: FR-001")
    description: str = Field(..., min_length=10)
    acceptance_criteria: List[str] = Field(..., min_length=1)

class SpecificationContributionV1(BaseModel):
    project_id: str = Field(..., pattern=r"^[A-Z0-9_-]+$")
    request_id: str = Field(..., pattern=r"^[A-Z0-9_-]+$")
    phase: str = Field(default="A6")
    
    # Endurecimiento: Control de versiones y estado
    revision: str = Field(default="1.0.0", description="SemVer de la SRS")
    is_sealed: bool = Field(default=False, description="Si es True, el contrato es inmutable")
    
    scope: str = Field(..., min_length=20)
    business_objectives: List[str] = Field(..., min_length=1)
    functional_requirements: List[FunctionalRequirement]
    
    template_version: str = Field(default="IEEE-2024-v1", description="Versión de la plantilla usada")
    dossier_digest_sha256: str = Field(default="", pattern=r"^[a-f0-9]{64}$")

    @field_validator('functional_requirements')
    @classmethod
    def must_have_requirements(cls, v):
        if not v: raise ValueError("Mínimo 1 requisito funcional")
        return v

    def generate_content_digest(self) -> str:
        content = self.model_dump_json(exclude={'dossier_digest_sha256'})
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
