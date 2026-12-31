"""
Gate de Factibilidad - Clase Mundial

Valida y sella criptográficamente los dossiers de factibilidad.
Es el gate más estricto del sistema, ya que la factibilidad es la base
de la decisión final de inversión.
"""
from typing import Any, Dict, Optional
from dataclasses import dataclass

from opc_agents.dossier_schemas import DossierType, DossierSchemaRegistry
from opc_agents.dossier_validator import DossierValidator, ValidationResult
from opc_agents.dossier_integrity_service import DossierIntegrityService, IntegritySeal

@dataclass(frozen=True)
class FeasibilityGateResult:
    """Resultado del gate de factibilidad."""
    approved: bool
    validation_result: ValidationResult
    integrity_seal: Optional[IntegritySeal]
    reason: str

class FeasibilityGate:
    """Gate de clase mundial para dossiers de factibilidad."""
    
    def __init__(self, integrity_service: Optional[DossierIntegrityService] = None):
        self.validator = DossierValidator(DossierSchemaRegistry.get_feasibility_schema())
        self.integrity_service = integrity_service or DossierIntegrityService()
    
    def evaluate(self, dossier: Dict[str, Any], project_id: str,
                previous_dossier_id: Optional[str] = None) -> FeasibilityGateResult:
        """Evalúa un dossier de factibilidad con máxima rigurosidad."""
        # 1. Validación estricta
        validation = self.validator.validate(dossier, DossierType.FEASIBILITY)
        
        if not validation.is_valid:
            error_summary = f"{len(validation.errors)} errores de validación"
            return FeasibilityGateResult(
                approved=False,
                validation_result=validation,
                integrity_seal=None,
                reason=f"Dossier de factibilidad rechazado: {error_summary}. Primer error: {validation.errors[0].message if validation.errors else 'N/A'}"
            )
        
        # 2. Sellado criptográfico
        try:
            seal = self.integrity_service.seal_dossier(dossier, project_id, previous_dossier_id)
        except Exception as e:
            return FeasibilityGateResult(
                approved=False,
                validation_result=validation,
                integrity_seal=None,
                reason=f"Error al sellar criptográficamente: {str(e)}"
            )
        
        # 3. Aprobar
        warning_msg = f" ({len(validation.warnings)} advertencias)" if validation.warnings else ""
        return FeasibilityGateResult(
            approved=True,
            validation_result=validation,
            integrity_seal=seal,
            reason=f"Dossier de factibilidad aprobado{warning_msg}. Sello: {seal.dossier_id}"
        )
