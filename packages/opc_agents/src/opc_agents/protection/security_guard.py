"""
SecurityGuard v3: Con validación de agentes y bloqueo automático
"""
from __future__ import annotations
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Set
from datetime import datetime

class SecurityGuard:
    """Guardián de seguridad con bloqueo automático tras violaciones."""
    
    def __init__(self, 
                 policy_version: str = "v3",
                 allowed_base_paths: List[str] = None,
                 max_operations_per_minute: int = 60,
                 max_violations_before_block: int = 5,
                 violation_log_path: str = "/tmp/cayu-security-violations.json"):
        self.policy_version = policy_version
        self.max_operations_per_minute = max_operations_per_minute
        self.max_violations_before_block = max_violations_before_block
        self.violation_log_path = Path(violation_log_path)
        
        self.allowed_base_paths = allowed_base_paths or [
            "/home/arki/",
            "/tmp/cayu-workspace/",
            "/tmp/repo/",
        ]
        
        self.blocked_patterns = [
            r'rm\s+-rf\s+/',
            r'sudo\s+rm',
            r'mkfs\.',
            r'dd\s+if=/dev/zero',
            r':\(\)\s*\{.*\|.*&.*\}',
            r'chmod\s+-R\s+777\s+/',
            r'chown\s+-R\s+.*\s+/',
            r'>\s*/dev/sda',
            r'wget\s+.*\|\s*sh',
            r'curl\s+.*\|\s*bash',
        ]
        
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
        
        self.operation_timestamps: List[float] = []
        self.violation_log: List[Dict[str, Any]] = []
        self.blocked_agents: Set[str] = set()
        self.agent_violations: Dict[str, int] = {}
    
    def validate_operation(self, operation: str, parameters: Dict[str, Any],
                          agent_id: str = None) -> Dict[str, Any]:
        """Valida operación con bloqueo automático de agentes."""
        result = {
            "allowed": False,
            "reason": "",
            "risk_level": "unknown",
            "timestamp": datetime.now().isoformat()
        }
        
        # Verificar si el agente está bloqueado
        if agent_id and agent_id in self.blocked_agents:
            result["reason"] = f"Agent '{agent_id}' is blocked due to repeated violations"
            result["risk_level"] = "critical"
            return result
        
        # Rate limiting
        if not self._check_rate_limit():
            result["reason"] = "Rate limit exceeded"
            result["risk_level"] = "high"
            self._log_violation(operation, parameters, result["reason"], agent_id)
            return result
        
        # Patrones bloqueados
        for pattern in self.blocked_patterns:
            if re.search(pattern, operation, re.IGNORECASE):
                result["reason"] = f"Operation matches blocked pattern: {pattern}"
                result["risk_level"] = "critical"
                self._log_violation(operation, parameters, result["reason"], agent_id)
                return result
        
        # Operación permitida
        if operation not in self.allowed_operations:
            result["reason"] = f"Operation '{operation}' not in allowed list"
            result["risk_level"] = "medium"
            return result
        
        # Validación de rutas
        if operation in ("write_file", "read_file"):
            file_path = parameters.get("path", "")
            if not self._is_allowed_path(file_path):
                result["reason"] = f"Path '{file_path}' not in allowed base paths"
                result["risk_level"] = "high"
                self._log_violation(operation, parameters, result["reason"], agent_id)
                return result
        
        # Archivos sensibles
        if operation == "write_file":
            file_path = parameters.get("path", "")
            if self._is_sensitive_file(file_path):
                result["reason"] = "Cannot write to sensitive system files"
                result["risk_level"] = "critical"
                self._log_violation(operation, parameters, result["reason"], agent_id)
                return result
        
        self.operation_timestamps.append(time.time())
        result["allowed"] = True
        result["reason"] = "Operation validated"
        result["risk_level"] = "low"
        return result
    
    def _log_violation(self, operation: str, parameters: Dict[str, Any], 
                      reason: str, agent_id: str = None):
        """Registra violación y bloquea agente si excede límite."""
        violation = {
            "timestamp": datetime.now().isoformat(),
            "operation": operation,
            "parameters": parameters,
            "reason": reason,
            "agent_id": agent_id
        }
        self.violation_log.append(violation)
        
        # Contar violaciones por agente
        if agent_id:
            self.agent_violations[agent_id] = self.agent_violations.get(agent_id, 0) + 1
            
            # Bloquear agente si excede límite
            if self.agent_violations[agent_id] >= self.max_violations_before_block:
                self.blocked_agents.add(agent_id)
        
        # Log a archivo
        log_file = self.violation_log_path
        log_file.parent.mkdir(parents=True, exist_ok=True)
        logs = []
        if log_file.exists():
            logs = json.loads(log_file.read_text())
        logs.append(violation)
        log_file.write_text(json.dumps(logs, indent=2))
    
    def _check_rate_limit(self) -> bool:
        now = time.time()
        one_minute_ago = now - 60
        self.operation_timestamps = [t for t in self.operation_timestamps if t > one_minute_ago]
        return len(self.operation_timestamps) < self.max_operations_per_minute
    
    def _is_allowed_path(self, path: str) -> bool:
        path_obj = Path(path).resolve()
        return any(path_obj.is_relative_to(Path(base).resolve()) for base in self.allowed_base_paths)
    
    def _is_sensitive_file(self, path: str) -> bool:
        sensitive_patterns = ["/etc/passwd", "/etc/shadow", "/etc/sudoers", "/boot/", "/sys/", "/proc/"]
        return any(path.startswith(p) for p in sensitive_patterns)
    
    def generate_security_hash(self, content: str) -> str:
        return hashlib.sha256(content.encode()).hexdigest()
    
    def get_violation_summary(self) -> Dict[str, Any]:
        return {
            "total_violations": len(self.violation_log),
            "blocked_agents": list(self.blocked_agents),
            "agent_violations": self.agent_violations,
            "recent_violations": self.violation_log[-10:]
        }
