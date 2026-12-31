"""
Gate de Pre-inversión (Anteproyecto) - Clase Mundial

Valida y sella criptográficamente los dossiers de anteproyecto antes de
permitir su registro en el store. Combina:
- Validación de esquema estricto
- Validación de reglas de negocio
- Sellado criptográfico con trazabilidad
"""
from typing import Any, Dict, Optional
from dataclasses import dataclass

from opc_agents.dossier_schemas import DossierType, DossierSchemaRegistry
from opc_agents.dossier_validator import DossierValidator, ValidationResult
from opc_agents.dossier_integrity_service import DossierIntegrityService, IntegritySeal

@dataclass(frozen=True)
class PreinvestmentGateResult:
    """Resultado del gate de pre-inversión."""
    approved: bool
    validation_result: ValidationResult
    integrity_seal: Optional[IntegritySeal]
    reason: str

class PreinvestmentGate:
    """Gate de clase mundial para dossiers de anteproyecto."""
    
    def __init__(self, integrity_service: Optional[DossierIntegrityService] = None):
        self.validator = DossierValidator(DossierSchemaRegistry.get_preproject_schema())
        self.integrity_service = integrity_service or DossierIntegrityService()
    
    def evaluate(self, dossier: Dict[str, Any], project_id: str,
                previous_dossier_id: Optional[str] = None) -> PreinvestmentGateResult:
        """
        Evalúa un dossier de anteproyecto.
        
        Args:
            dossier: Contenido del dossier
            project_id: ID del proyecto
            previous_dossier_id: ID del dossier anterior (para encadenamiento)
            
        Returns:
            PreinvestmentGateResult con el resultado completo
        """
        # 1. Validar esquema y reglas de negocio
        validation = self.validator.validate(dossier, DossierType.PREPROJECT)
        
        if not validation.is_valid:
            error_summary = f"{len(validation.errors)} errores de validación"
            return PreinvestmentGateResult(
                approved=False,
                validation_result=validation,
                integrity_seal=None,
                reason=f"Dossier rechazado: {error_summary}. Primer error: {validation.errors[0].message if validation.errors else 'N/A'}"
            )
        
        # 2. Sellar criptográficamente
        try:
            seal = self.integrity_service.seal_dossier(dossier, project_id, previous_dossier_id)
        except Exception as e:
            return PreinvestmentGateResult(
                approved=False,
                validation_result=validation,
                integrity_seal=None,
                reason=f"Error al sellar criptográficamente: {str(e)}"
            )
        
        # 3. Aprobar con sello
        warning_msg = f" ({len(validation.warnings)} advertencias)" if validation.warnings else ""
        return PreinvestmentGateResult(
            approved=True,
            validation_result=validation,
            integrity_seal=seal,
            reason=f"Dossier de anteproyecto aprobado{warning_msg}. Sello: {seal.dossier_id}"
        )
