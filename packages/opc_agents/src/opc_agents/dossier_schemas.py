"""Esquemas JSON estrictos para Dossiers."""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

class DossierType(Enum):
    INTAKE = "A1"
    ANTEPROYECTO = "A2"
    PREFACTIBILIDAD = "A3"
    FACTIBILIDAD = "A4"

@dataclass(frozen=True)
class DossierSchema:
    dossier_type: DossierType
    required_fields: List[str]
    optional_fields: List[str] = field(default_factory=list)

SCHEMAS = {
    DossierType.INTAKE: DossierSchema(
        dossier_type=DossierType.INTAKE,
        required_fields=["project_id", "intake_text", "request_id"]
    ),
    DossierType.ANTEPROYECTO: DossierSchema(
        dossier_type=DossierType.ANTEPROYECTO,
        required_fields=["project_id", "request_id", "route", "stage", "content", "dossier_digest_sha256"]
    ),
    DossierType.PREFACTIBILIDAD: DossierSchema(
        dossier_type=DossierType.PREFACTIBILIDAD,
        required_fields=["project_id", "request_id", "route", "stage", "content", "dossier_digest_sha256"]
    ),
    DossierType.FACTIBILIDAD: DossierSchema(
        dossier_type=DossierType.FACTIBILIDAD,
        required_fields=["project_id", "request_id", "route", "stage", "content", "dossier_digest_sha256"]
    )
}
