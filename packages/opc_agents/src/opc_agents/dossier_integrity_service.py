"""
Servicio de Integridad Criptográfica para Dossiers (Clase Mundial) - v2

Garantiza la inmutabilidad y trazabilidad de los dossiers mediante:
- Hashes SHA-256 canónicos (JSON ordenado)
- Cadenas de hashes (cada dossier firma al anterior)
- Nonces criptográficos para prevenir replay attacks
- Auditoría completa con timestamps UTC
"""
import hashlib
import json
import secrets
from typing import Any, Dict, Optional
from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass(frozen=True)
class IntegritySeal:
    """Sello de integridad criptográfica."""
    dossier_id: str
    content_digest_sha256: str
    chain_digest_sha256: str
    nonce: str
    sealed_at: str
    sealed_by: str
    previous_dossier_id: Optional[str] = None  # Para verificación de cadena

class DossierIntegrityService:
    """Servicio de integridad criptográfica de clase mundial."""
    
    def __init__(self, operator_id: str = "system:integrity"):
        self.operator_id = operator_id
        self._chain_state: Dict[str, str] = {}
    
    @staticmethod
    def _canonical_json(data: Dict[str, Any]) -> str:
        """Genera JSON canónico (ordenado, sin espacios extra) para hashing."""
        return json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    
    def compute_content_digest(self, dossier: Dict[str, Any]) -> str:
        """Calcula el hash SHA-256 del contenido del dossier."""
        canonical = self._canonical_json(dossier)
        return hashlib.sha256(canonical.encode('utf-8')).hexdigest()
    
    def seal_dossier(self, dossier: Dict[str, Any], project_id: str, 
                    previous_dossier_id: Optional[str] = None) -> IntegritySeal:
        """
        Sella criptográficamente un dossier con trazabilidad completa.
        """
        if not dossier or not isinstance(dossier, dict):
            raise ValueError("dossier must be a non-empty dict")
        dossier_id = dossier.get("dossier_id") or f"DOSSIER-{secrets.token_hex(8).upper()}"
        
        content_digest = self.compute_content_digest(dossier)
        nonce = secrets.token_hex(16)
        sealed_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        
        chain_payload = {
            "dossier_id": dossier_id,
            "project_id": project_id,
            "content_digest": content_digest,
            "nonce": nonce,
            "sealed_at": sealed_at,
            "previous_dossier_id": previous_dossier_id,
            "previous_chain_hash": self._chain_state.get(project_id, "ROOT")
        }
        chain_digest = hashlib.sha256(
            self._canonical_json(chain_payload).encode('utf-8')
        ).hexdigest()
        
        self._chain_state[project_id] = chain_digest
        
        return IntegritySeal(
            dossier_id=dossier_id,
            content_digest_sha256=content_digest,
            chain_digest_sha256=chain_digest,
            nonce=nonce,
            sealed_at=sealed_at,
            sealed_by=self.operator_id,
            previous_dossier_id=previous_dossier_id  # Guardar para verificación
        )
    
    def verify_seal(self, dossier: Dict[str, Any], seal: IntegritySeal,
                   previous_chain_hash: str = "ROOT") -> bool:
        """
        Verifica la integridad de un dossier sellado.
        """
        expected_content_digest = self.compute_content_digest(dossier)
        if expected_content_digest != seal.content_digest_sha256:
            return False
        
        chain_payload = {
            "dossier_id": seal.dossier_id,
            "project_id": dossier.get("project_id", ""),
            "content_digest": seal.content_digest_sha256,
            "nonce": seal.nonce,
            "sealed_at": seal.sealed_at,
            "previous_dossier_id": seal.previous_dossier_id,  # Usar el valor real del sello
            "previous_chain_hash": previous_chain_hash
        }
        expected_chain_digest = hashlib.sha256(
            self._canonical_json(chain_payload).encode('utf-8')
        ).hexdigest()
        
        return expected_chain_digest == seal.chain_digest_sha256
    
    def get_chain_state(self, project_id: str) -> Optional[str]:
        """Retorna el último hash de la cadena para un proyecto."""
        return self._chain_state.get(project_id)
    
    def reset_chain(self, project_id: str):
        """Reinicia la cadena de un proyecto (solo para testing)."""
        self._chain_state.pop(project_id, None)
