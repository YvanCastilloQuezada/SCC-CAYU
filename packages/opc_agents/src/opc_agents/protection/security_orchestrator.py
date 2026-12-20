"""
SecurityOrchestrator: Orquestador central de seguridad
Coordina todos los componentes de protección.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict, List
from datetime import datetime

from .security_guard import SecurityGuard
from .code_quarantine import CodeQuarantine
from .change_auditor import ChangeAuditor
from .vulnerability_scanner import VulnerabilityScanner

class SecurityOrchestrator:
    """Orquestador central que coordina todos los componentes de seguridad."""
    
    def __init__(self, 
                 workspace_dir: str = "/tmp/cayu-workspace",
                 allowed_agents: List[str] = None,
                 secret_key: str = None):
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        
        # Lista blanca de agentes autorizados
        self.allowed_agents = allowed_agents or [
            "repo_scanner",
            "dependency_healer",
            "test_generator",
            "security_auditor",
            "code_reviewer",
        ]
        
        # Generar clave secreta si no se proporciona
        if secret_key is None:
            secret_key = self._generate_secret_key()
        
        # Inicializar componentes
        self.guard = SecurityGuard(
            allowed_base_paths=[str(self.workspace_dir)]
        )
        self.quarantine = CodeQuarantine()
        self.auditor = ChangeAuditor(secret_key=secret_key)
        self.scanner = VulnerabilityScanner()
        
        # Log de decisiones de seguridad
        self.decision_log: List[Dict[str, Any]] = []
    
    def authorize_operation(self, 
                           agent_id: str,
                           operation: str, 
                           parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Autoriza una operación después de validación completa."""
        result = {
            "authorized": False,
            "timestamp": datetime.now().isoformat(),
            "agent_id": agent_id,
            "operation": operation,
            "reason": ""
        }
        
        # 1. Verificar que el agente está autorizado
        if agent_id not in self.allowed_agents:
            result["reason"] = f"Agent '{agent_id}' not in allowed list"
            self._log_decision(result)
            return result
        
        # 2. Validar operación con SecurityGuard
        guard_result = self.guard.validate_operation(operation, parameters)
        if not guard_result["allowed"]:
            result["reason"] = f"SecurityGuard rejected: {guard_result['reason']}"
            self._log_decision(result)
            return result
        
        # 3. Escanear si es operación de escritura
        if operation == "write_file":
            file_path = parameters.get("path", "")
            scan_result = self.scanner.scan_file(file_path)
            if scan_result["total_findings"] > 0:
                # Cuarentenar archivo sospechoso
                quarantine_result = self.quarantine.quarantine_file(
                    file_path,
                    f"Vulnerabilities found: {scan_result['total_findings']}",
                    scan_result["max_severity"]
                )
                result["reason"] = f"File quarantined: {quarantine_result.get('quarantine_path')}"
                self._log_decision(result)
                return result
        
        # 4. Registrar en auditoría
        self.auditor.record_change(
            "operation_authorization",
            parameters.get("path", "unknown"),
            "N/A",
            "N/A",
            agent_id,
            operation
        )
        
        # Operación autorizada
        result["authorized"] = True
        result["reason"] = "Operation authorized"
        self._log_decision(result)
        return result
    
    def execute_protected_operation(self,
                                    agent_id: str,
                                    operation: str,
                                    parameters: Dict[str, Any],
                                    execution_func: callable) -> Dict[str, Any]:
        """Ejecuta una operación con protección completa."""
        # Autorizar
        auth_result = self.authorize_operation(agent_id, operation, parameters)
        if not auth_result["authorized"]:
            return {
                "success": False,
                "error": auth_result["reason"],
                "decision": auth_result
            }
        
        # Ejecutar con try/except
        try:
            result = execution_func(**parameters)
            
            # Verificar resultado
            if isinstance(result, dict) and result.get("error"):
                return {
                    "success": False,
                    "error": result["error"],
                    "decision": auth_result
                }
            
            return {
                "success": True,
                "result": result,
                "decision": auth_result
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "decision": auth_result
            }
    
    def get_security_report(self) -> Dict[str, Any]:
        """Genera reporte completo de seguridad."""
        return {
            "timestamp": datetime.now().isoformat(),
            "workspace": str(self.workspace_dir),
            "allowed_agents": self.allowed_agents,
            "guard_violations": self.guard.get_violation_summary(),
            "quarantine_stats": self.quarantine.get_stats(),
            "audit_integrity": self.auditor.verify_log_integrity(),
            "recent_decisions": self.decision_log[-20:]
        }
    
    def _log_decision(self, decision: Dict[str, Any]):
        """Registra una decisión de seguridad."""
        self.decision_log.append(decision)
        
        # Persistir en archivo
        log_file = self.workspace_dir / "security_decisions.json"
        decisions = []
        if log_file.exists():
            decisions = json.loads(log_file.read_text())
        decisions.append(decision)
        log_file.write_text(json.dumps(decisions, indent=2))
    
    def _generate_secret_key(self) -> str:
        """Genera clave secreta aleatoria."""
        import secrets
        return secrets.token_hex(32)
