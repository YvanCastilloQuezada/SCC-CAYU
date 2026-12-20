"""
SecurityGuard v2: Guardian de seguridad robusto
Valida operaciones con patrones avanzados, rate limiting y logging.
"""
from __future__ import annotations
import hashlib
import hmac
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Set
from datetime import datetime, timedelta

class SecurityGuard:
    """Guardián de seguridad avanzado con múltiples capas de protección."""
    
    def __init__(self, 
                 policy_version: str = "v2",
                 allowed_base_paths: List[str] = None,
                 max_operations_per_minute: int = 60):
        self.policy_version = policy_version
        self.max_operations_per_minute = max_operations_per_minute
        
        # Rutas base permitidas (todo fuera de estas rutas es sospechoso)
        self.allowed_base_paths = allowed_base_paths or [
            "/home/arki/",
            "/tmp/cayu-workspace/",
            "/tmp/repo/",
        ]
        
        # Patrones bloqueados (regex para mayor precisión)
        self.blocked_patterns = [
            r'rm\s+-rf\s+/',           # rm -rf /
            r'sudo\s+rm',              # sudo rm
            r'mkfs\.',                 # mkfs.*
            r'dd\s+if=/dev/zero',      # dd if=/dev/zero
            r':\(\)\s*\{.*\|.*&.*\}',  # fork bomb
            r'chmod\s+-R\s+777\s+/',   # chmod -R 777 /
            r'chown\s+-R\s+.*\s+/',    # chown -R ... /
            r'>\s*/dev/sda',           # > /dev/sda
            r'wget\s+.*\|\s*sh',       # wget | sh
            r'curl\s+.*\|\s*bash',     # curl | bash
        ]
        
        # Operaciones permitidas
        self.allowed_operations: Set[str] = {
            "read_file",
            "write_file",
            "run_tests",
            "git_commit",
            "git_push",
            "git_clone",
            "git_pull",
            "install_dependency",
            "run_linter",
            "run_formatter",
        }
        
        # Rate limiting
        self.operation_timestamps: List[float] = []
        
        # Log de violaciones
        self.violation_log: List[Dict[str, Any]] = []
    
    def validate_operation(self, operation: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Valida si una operación es segura de ejecutar."""
        result = {
            "allowed": False,
            "reason": "",
            "risk_level": "unknown",
            "timestamp": datetime.now().isoformat()
        }
        
        # 1. Rate limiting
        if not self._check_rate_limit():
            result["reason"] = "Rate limit exceeded"
            result["risk_level"] = "high"
            self._log_violation(operation, parameters, result["reason"])
            return result
        
        # 2. Verificar operación bloqueada (con regex)
        for pattern in self.blocked_patterns:
            if re.search(pattern, operation, re.IGNORECASE):
                result["reason"] = f"Operation matches blocked pattern: {pattern}"
                result["risk_level"] = "critical"
                self._log_violation(operation, parameters, result["reason"])
                return result
        
        # 3. Verificar operación permitida
        if operation not in self.allowed_operations:
            result["reason"] = f"Operation '{operation}' not in allowed list"
            result["risk_level"] = "medium"
            return result
        
        # 4. Validación de rutas
        if operation in ("write_file", "read_file"):
            file_path = parameters.get("path", "")
            if not self._is_allowed_path(file_path):
                result["reason"] = f"Path '{file_path}' not in allowed base paths"
                result["risk_level"] = "high"
                self._log_violation(operation, parameters, result["reason"])
                return result
        
        # 5. Validación de permisos (si aplica)
        if operation == "write_file":
            file_path = parameters.get("path", "")
            if self._is_sensitive_file(file_path):
                result["reason"] = "Cannot write to sensitive system files"
                result["risk_level"] = "critical"
                self._log_violation(operation, parameters, result["reason"])
                return result
        
        # Operación válida
        self.operation_timestamps.append(time.time())
        result["allowed"] = True
        result["reason"] = "Operation validated"
        result["risk_level"] = "low"
        return result
    
    def _check_rate_limit(self) -> bool:
        """Verifica que no se exceda el límite de operaciones por minuto."""
        now = time.time()
        one_minute_ago = now - 60
        
        # Limpiar timestamps antiguos
        self.operation_timestamps = [
            t for t in self.operation_timestamps 
            if t > one_minute_ago
        ]
        
        return len(self.operation_timestamps) < self.max_operations_per_minute
    
    def _is_allowed_path(self, path: str) -> bool:
        """Verifica si la ruta está dentro de las rutas permitidas."""
        path_obj = Path(path).resolve()
        return any(
            path_obj.is_relative_to(Path(base).resolve())
            for base in self.allowed_base_paths
        )
    
    def _is_sensitive_file(self, path: str) -> bool:
        """Verifica si el archivo es sensible del sistema."""
        sensitive_patterns = [
            "/etc/passwd",
            "/etc/shadow",
            "/etc/sudoers",
            "/boot/",
            "/sys/",
            "/proc/",
        ]
        return any(path.startswith(p) for p in sensitive_patterns)
    
    def _log_violation(self, operation: str, parameters: Dict[str, Any], reason: str):
        """Registra una violación de seguridad."""
        violation = {
            "timestamp": datetime.now().isoformat(),
            "operation": operation,
            "parameters": parameters,
            "reason": reason,
        }
        self.violation_log.append(violation)
        
        # Log a archivo
        log_file = Path("/tmp/cayu-security-violations.json")
        logs = []
        if log_file.exists():
            logs = json.loads(log_file.read_text())
        logs.append(violation)
        log_file.write_text(json.dumps(logs, indent=2))
    
    def generate_security_hash(self, content: str) -> str:
        """Genera hash de seguridad para trazabilidad."""
        return hashlib.sha256(content.encode()).hexdigest()
    
    def get_violation_summary(self) -> Dict[str, Any]:
        """Obtiene resumen de violaciones."""
        return {
            "total_violations": len(self.violation_log),
            "violations": self.violation_log[-10:]  # Últimas 10
        }
