"""Gate de validación + sellado para Factibilidad."""
from typing import Dict, Any
from opc_agents.dossier_validator import DossierValidator
from opc_agents.dossier_integrity_service import DossierIntegrityService
from opc_agents.dossier_schemas import DossierType

class FeasibilityGate:
    def __init__(self, validator: DossierValidator, integrity_service: DossierIntegrityService):
        self.validator = validator
        self.integrity_service = integrity_service

    def evaluate(self, dossier: Dict[str, Any], previous_dossier_id: str = None) -> Dict[str, Any]:
        valid, errors = self.validator.validate(dossier, DossierType.FACTIBILIDAD)
        if not valid:
            return {"status": "REJECTED", "errors": errors}
        seal = self.integrity_service.seal_dossier(
            dossier_id=dossier.get("dossier_id", "unknown"),
            content=dossier,
            project_id=dossier.get("project_id", "unknown"),
            previous_dossier_id=previous_dossier_id
        )
        return {"status": "APPROVED", "seal": seal}
