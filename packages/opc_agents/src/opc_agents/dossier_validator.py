"""Validador de tipos, rangos y reglas de negocio."""
from typing import Dict, Any, List, Tuple
from opc_agents.dossier_schemas import SCHEMAS, DossierType

class DossierValidator:
    def validate(self, dossier: Dict[str, Any], dossier_type: DossierType) -> Tuple[bool, List[str]]:
        schema = SCHEMAS.get(dossier_type)
        if not schema:
            return False, [f"Unknown dossier type: {dossier_type}"]
        errors = []
        for field in schema.required_fields:
            if field not in dossier:
                errors.append(f"Missing required field: {field}")
        return len(errors) == 0, errors
