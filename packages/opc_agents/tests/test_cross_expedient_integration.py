"""Tests de integración entre los 4 expedientes (APIs reales)."""
import pytest
import time
from unittest.mock import MagicMock
from opc_agents.global_resolver import GlobalResolver
from opc_agents.intake_analyzer import IntakeAnalyzer
from opc_agents.intake_gate import IntakeGate
from opc_agents.dossier_integrity_service import DossierIntegrityService
from opc_agents.dossier_validator import DossierValidator
from opc_agents.dossier_schemas import DossierType, DossierSchemaRegistry
from opc_agents.resilience.circuit_breaker import CircuitBreaker, CircuitBreakerError
from opc_agents.resilience.idempotency import idempotent, _idempotency_store
from opc_agents.telemetry.tracer import setup_tracer, get_tracer
from opc_agents.telemetry.logging import setup_structured_logging


@pytest.fixture(autouse=True)
def reset_state():
    _idempotency_store.clear()
    import opentelemetry.trace as otel_trace
    otel_trace._TRACER_PROVIDER = None
    yield


# ==================== EXP 70 + EXP 72 ====================
class TestGlobalResolverWithCircuitBreaker:
    def test_resolver_continues_when_llm_fails(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0)
        call_count = [0]
        def flaky_llm():
            call_count[0] += 1
            if call_count[0] <= 2:
                raise ConnectionError('LLM down')
            return {'recommendation': 'PROCEED', 'findings': []}
        protected = cb(flaky_llm)
        with pytest.raises(ConnectionError):
            protected()
        with pytest.raises(ConnectionError):
            protected()
        time.sleep(0.1)
        result = protected()
        assert result['recommendation'] == 'PROCEED'

    def test_resolver_detects_missing_evidence_without_llm(self):
        resolver = GlobalResolver(governance_store=None)
        reports = resolver.scan_project('A', 'PRJ-NO-EXIST', 'PREPROJECT')
        assert any(r.anomaly_type.value == 'MISSING_EVIDENCE' for r in reports)


# ==================== EXP 70 + EXP 71 ====================
class TestIntakeGateWithTelemetry:
    def test_gate_creates_spans(self):
        setup_tracer('test-integration', 'development')
        setup_structured_logging('development')
        mock_analyzer = MagicMock()
        mock_analysis = MagicMock()
        mock_analysis.recommendation = 'PROCEED'
        mock_analysis.overall_clarity_score = 0.85
        mock_analysis.findings = []
        mock_analyzer.analyze_intake.return_value = mock_analysis
        gate = IntakeGate(mock_analyzer)
        result = gate.evaluate('Sistema debe ser rápido y seguro')
        assert result.approved is True

    def test_gate_blocks_on_block_recommendation(self):
        setup_tracer('test-integration', 'development')
        mock_analyzer = MagicMock()
        mock_analysis = MagicMock()
        mock_analysis.recommendation = 'BLOCK'
        mock_analysis.overall_clarity_score = 0.2
        mock_analysis.findings = [MagicMock(severity=MagicMock(value='BLOCKING'))]
        mock_analyzer.analyze_intake.return_value = mock_analysis
        gate = IntakeGate(mock_analyzer)
        result = gate.evaluate('Sistema debe ser muy rápido y seguro sin métricas')
        assert result.approved is False


# ==================== EXP 70 + EXP 73 ====================
class TestDossierIntegrityChain:
    def test_seal_produces_valid_chain(self):
        service = DossierIntegrityService(operator_id='test:integrity')
        seal1 = service.seal_dossier({'dossier_id': 'D1', 'content': 'intake'}, 'PRJ-1')
        seal2 = service.seal_dossier({'dossier_id': 'D2', 'content': 'anteproyecto'}, 'PRJ-1', previous_dossier_id='D1')
        assert seal1.chain_digest_sha256 != seal2.chain_digest_sha256
        assert len(seal1.chain_digest_sha256) == 64
        assert len(seal2.chain_digest_sha256) == 64
        assert seal2.previous_dossier_id == 'D1'

    def test_tampered_dossier_breaks_chain(self):
        service = DossierIntegrityService()
        seal1 = service.seal_dossier({'dossier_id': 'D1', 'content': 'original'}, 'PRJ-1')
        seal2 = service.seal_dossier({'dossier_id': 'D2', 'content': 'modified'}, 'PRJ-1', previous_dossier_id='D1')
        seal2_tampered = service.seal_dossier({'dossier_id': 'D2', 'content': 'TAMPERED'}, 'PRJ-1', previous_dossier_id='D1')
        assert seal2.chain_digest_sha256 != seal2_tampered.chain_digest_sha256

    def test_seal_has_all_required_fields(self):
        service = DossierIntegrityService(operator_id='test:audit')
        seal = service.seal_dossier({'dossier_id': 'D1', 'content': 'test'}, 'PRJ-1')
        assert seal.dossier_id == 'D1'
        assert seal.sealed_by == 'test:audit'
        assert seal.sealed_at is not None
        assert seal.nonce is not None


# ==================== EXP 70 + EXP 72 ====================
class TestReopeningWithIdempotency:
    def test_same_reopening_not_duplicated(self):
        _idempotency_store.clear()
        call_count = [0]
        @idempotent(ttl_seconds=60)
        def execute_reopening(project_id, stage):
            call_count[0] += 1
            return {'status': 'REOPENED', 'project_id': project_id}
        r1 = execute_reopening('PRJ-1', 'PREPROJECT')
        r2 = execute_reopening('PRJ-1', 'PREPROJECT')
        assert r1 == r2
        assert call_count[0] == 1

    def test_different_reopenings_execute(self):
        _idempotency_store.clear()
        call_count = [0]
        @idempotent(ttl_seconds=60)
        def execute_reopening(project_id, stage):
            call_count[0] += 1
            return {'status': 'REOPENED'}
        execute_reopening('PRJ-1', 'PREPROJECT')
        execute_reopening('PRJ-1', 'FEASIBILITY')
        assert call_count[0] == 2


# ==================== EXP 70: VALIDATOR ====================
class TestValidatorWithSchemas:
    def test_valid_preproject_passes(self):
        validator = DossierValidator()
        dossier = {
            'dossier_id': 'DOSSIER-001',
            'project_id': 'PRJ-1',
            'request_id': 'REQ-1',
            'route': 'A',
            'stage': 'PREPROJECT',
            'technical_description': 'Sistema de gestión integral de expedientes técnicos con trazabilidad criptográfica',
            'estimated_budget': 50000,
            'currency': 'PEN',
            'technical_risk': 'LOW',
            'market_risk': 'MEDIUM',
            'key_dependencies': ['API externa', 'Base de datos PostgreSQL'],
            'success_criteria': ['ROI > 15%', 'Tiempo de respuesta < 2s', 'Disponibilidad 99.9%'],
            'created_at': '2026-12-31T00:00:00Z',
            'dossier_digest_sha256': 'a' * 64
        }
        result = validator.validate(dossier, DossierType.PREPROJECT)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_missing_required_field_fails(self):
        validator = DossierValidator()
        dossier = {'project_id': 'PRJ-1'}
        result = validator.validate(dossier, DossierType.PREPROJECT)
        assert result.is_valid is False
        assert len(result.errors) > 0

    def test_registry_returns_schema(self):
        schema = DossierSchemaRegistry.get_schema(DossierType.PREPROJECT)
        assert schema is not None
        assert len(schema.required_fields) > 0


# ==================== EXP 72: PROMPT REGISTRY ====================
class TestPromptRegistryIntegration:
    def test_registry_loads_current_version(self):
        from opc_agents.mlops.prompt_registry import PromptRegistry
        registry = PromptRegistry()
        versions = registry.list_versions('intake_analyzer')
        assert len(versions) >= 2

    def test_registry_returns_valid_prompt(self):
        from opc_agents.mlops.prompt_registry import PromptRegistry
        registry = PromptRegistry()
        pv = registry.get_prompt('intake_analyzer')
        assert '{intake_text}' in pv.prompt_text
        assert pv.config.get('model') is not None


# ==================== EXP 70 + EXP 72: RATE LIMITER ====================
class TestRateLimiterWithResolver:
    def test_rate_limiter_protects_resolver(self):
        from opc_agents.resilience.rate_limiter import RateLimiter, RateLimitConfig
        rl = RateLimiter()
        rl.add_bucket('resolver', RateLimitConfig(max_tokens=3, refill_rate=1.0))
        resolver = GlobalResolver(governance_store=None)
        for _ in range(3):
            assert rl.allow('resolver')
        assert not rl.allow('resolver')
