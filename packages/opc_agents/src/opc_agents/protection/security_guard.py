"""
SecurityGuard: Guardian de seguridad principal
Valida todas las operaciones antes de ejecutarse.
"""
from __future__ import annotations
import hashlib
import json
from typing import Any, Dict, List
from pathlib import Path

class SecurityGuard:
    """Guardián de seguridad que valida operaciones autónomas."""
    
    def __init__(self, policy_version: str = "v1"):
        self.policy_version = policy_version
        self.blocked_patterns = [
            "rm -rf /",
            "sudo rm",
            "mkfs",
            "dd if=/dev/zero",
            ":(){ :|:& };:",  # fork bomb
        ]
        self.allowed_operations = {
            "read_file",
            "write_file", 
            "run_tests",
            "git_commit",
            "git_push",
        }
    
    def validate_operation(self, operation: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Valida si una operación es segura de ejecutar."""
        result = {
            "allowed": False,
            "reason": "",
            "risk_level": "unknown"
        }
        
        # Verificar operación bloqueada
        if any(pattern in operation for pattern in self.blocked_patterns):
            result["reason"] = "Operation contains blocked pattern"
            result["risk_level"] = "critical"
            return result
        
        # Verificar operación permitida
        if operation not in self.allowed_operations:
            result["reason"] = f"Operation '{operation}' not in allowed list"
            result["risk_level"] = "medium"
            return result
        
        # Validación adicional según parámetros
        if operation == "write_file":
            file_path = parameters.get("path", "")
            if self._is_sensitive_path(file_path):
                result["reason"] = "Cannot write to sensitive system paths"
                result["risk_level"] = "high"
                return result
        
        result["allowed"] = True
        result["reason"] = "Operation validated"
        result["risk_level"] = "low"
        return result
    
    def _is_sensitive_path(self, path: str) -> bool:
        """Verifica si la ruta es sensible del sistema."""
        sensitive_paths = ["/etc/", "/usr/", "/var/", "/boot/", "/sys/"]
        return any(path.startswith(p) for p in sensitive_paths)
    
    def generate_security_hash(self, content: str) -> str:
        """Genera hash de seguridad para trazabilidad."""
        return hashlib.sha256(content.encode()).hexdigest()
