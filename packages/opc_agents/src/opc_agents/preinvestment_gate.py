"""Gate de validación + sellado para Anteproyectos."""
from typing import Dict, Any
from opc_agents.dossier_validator import DossierValidator
from opc_agents.dossier_integrity_service import DossierIntegrityService
from opc_agents.dossier_schemas import DossierType

class PreinvestmentGate:
    def __init__(self, validator: DossierValidator, integrity_service: DossierIntegrityService):
        self.validator = validator
        self.integrity_service = integrity_service

    def evaluate(self, dossier: Dict[str, Any]) -> Dict[str, Any]:
        valid, errors = self.validator.validate(dossier, DossierType.ANTEPROYECTO)
        if not valid:
            return {"status": "REJECTED", "errors": errors}
        seal = self.integrity_service.seal_dossier(
            dossier_id=dossier.get("dossier_id", "unknown"),
            content=dossier,
            project_id=dossier.get("project_id", "unknown")
        )
        return {"status": "APPROVED", "seal": seal}
