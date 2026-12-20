"""
Tests unitarios para SecurityGuard
"""
import pytest
from opc_agents.protection.security_guard import SecurityGuard

def test_security_guard_allows_valid_operation():
    """Prueba que SecurityGuard permite operaciones válidas."""
    guard = SecurityGuard()
    result = guard.validate_operation(
        "write_file",
        {"path": "/tmp/cayu-workspace/test.py"},
        agent_id="test_agent"
    )
    assert result["allowed"] is True
    assert result["risk_level"] == "low"

def test_security_guard_blocks_dangerous_pattern():
    """Prueba que SecurityGuard bloquea patrones peligrosos."""
    guard = SecurityGuard()
    result = guard.validate_operation(
        "rm -rf /",
        {},
        agent_id="test_agent"
    )
    assert result["allowed"] is False
    assert result["risk_level"] == "critical"

def test_security_guard_blocks_unauthorized_agent():
    """Prueba que SecurityGuard bloquea agentes no autorizados."""
    guard = SecurityGuard()
    # Simular múltiples violaciones
    for i in range(6):
        guard.validate_operation("invalid_op", {}, agent_id="bad_agent")
    
    # El agente debería estar bloqueado
    assert "bad_agent" in guard.blocked_agents

def test_security_guard_rate_limiting():
    """Prueba que SecurityGuard implementa rate limiting."""
    guard = SecurityGuard(max_operations_per_minute=5)
    
    # Ejecutar 5 operaciones (límite)
    for i in range(5):
        result = guard.validate_operation(
            "write_file",
            {"path": "/tmp/cayu-workspace/test.py"},
            agent_id="test_agent"
        )
        assert result["allowed"] is True
    
    # La sexta operación debería fallar
    result = guard.validate_operation(
        "write_file",
        {"path": "/tmp/cayu-workspace/test.py"},
        agent_id="test_agent"
    )
    assert result["allowed"] is False
    assert result["reason"] == "Rate limit exceeded"
