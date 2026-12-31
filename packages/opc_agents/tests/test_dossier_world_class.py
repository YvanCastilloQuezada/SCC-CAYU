"""
Tests Exhaustivos de Clase Mundial para Dossiers A3-A4

Prueba:
- Validación de esquemas estrictos
- Reglas de negocio específicas
- Integridad criptográfica
- Gates de pre-inversión y factibilidad
- Escenarios del mundo real
"""
import pytest
from opc_agents.dossier_schemas import DossierType, DossierSchemaRegistry
from opc_agents.dossier_validator import DossierValidator, ValidationError
from opc_agents.dossier_integrity_service import DossierIntegrityService
from opc_agents.preinvestment_gate import PreinvestmentGate
from opc_agents.feasibility_gate import FeasibilityGate


# ============================================================================
# TESTS: Esquemas y Validación
# ============================================================================

class TestDossierSchemas:
    """Tests de los esquemas de dossiers."""
    
    def test_profile_schema_has_required_fields(self):
        """El esquema de perfil debe tener todos los campos obligatorios."""
        schema = DossierSchemaRegistry.get_profile_schema()
        required_names = {f.name for f in schema.required_fields}
        assert "project_id" in required_names
        assert "project_name" in required_names
        assert "objective" in required_names
    
    def test_preproject_schema_has_business_rules(self):
        """El esquema de anteproyecto debe tener reglas de negocio documentadas."""
        schema = DossierSchemaRegistry.get_preproject_schema()
        assert len(schema.business_rules) >= 4
        assert any("BR-PP" in rule for rule in schema.business_rules)
    
    def test_feasibility_schema_is_strictest(self):
        """El esquema de factibilidad debe ser el más estricto (más campos requeridos)."""
        profile = DossierSchemaRegistry.get_profile_schema()
        feasibility = DossierSchemaRegistry.get_feasibility_schema()
        assert len(feasibility.required_fields) > len(profile.required_fields)


class TestDossierValidator:
    """Tests del validador de dossiers."""
    
    def test_valid_preproject_dossier_passes(self):
        """Un dossier de anteproyecto válido debe pasar la validación."""
        validator = DossierValidator(DossierSchemaRegistry.get_preproject_schema())
        dossier = {
            "dossier_id": "PP-2026-001",
            "project_id": "PRJ-001",
            "request_id": "REQ-001",
            "technical_description": "Sistema de gestión integral para empresa agrícola con módulos de inventario, ventas y contabilidad integrados mediante API REST.",
            "estimated_budget": 150000.00,
            "currency": "PEN",
            "technical_risk": "MEDIUM",
            "market_risk": "LOW",
            "key_dependencies": ["Equipo de desarrollo", "Servidor cloud"],
            "success_criteria": ["ROI positivo en 2 años", "95% uptime", "Satisfacción > 80%"],
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = validator.validate(dossier, DossierType.PREPROJECT)
        assert result.is_valid is True
        assert len(result.errors) == 0
    
    def test_missing_required_field_fails(self):
        """Debe fallar si falta un campo obligatorio."""
        validator = DossierValidator(DossierSchemaRegistry.get_preproject_schema())
        dossier = {
            "dossier_id": "PP-2026-001",
            # Falta project_id
            "technical_description": "Descripción válida",
            "estimated_budget": 100000.00,
            "currency": "PEN",
            "technical_risk": "LOW",
            "market_risk": "LOW",
            "key_dependencies": [],
            "success_criteria": ["C1", "C2", "C3"],
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = validator.validate(dossier, DossierType.PREPROJECT)
        assert result.is_valid is False
        assert any(e.field_name == "project_id" and e.error_type == "MISSING" for e in result.errors)
    
    def test_invalid_enum_value_fails(self):
        """Debe fallar si un enum tiene valor inválido."""
        validator = DossierValidator(DossierSchemaRegistry.get_preproject_schema())
        dossier = {
            "dossier_id": "PP-2026-001",
            "project_id": "PRJ-001",
            "request_id": "REQ-001",
            "technical_description": "Descripción válida del proyecto",
            "estimated_budget": 100000.00,
            "currency": "INVALID_CURRENCY",  # Inválido
            "technical_risk": "LOW",
            "market_risk": "LOW",
            "key_dependencies": [],
            "success_criteria": ["C1", "C2", "C3"],
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = validator.validate(dossier, DossierType.PREPROJECT)
        assert result.is_valid is False
        assert any(e.field_name == "currency" and e.error_type == "ENUM" for e in result.errors)
    
    def test_negative_budget_fails(self):
        """Debe fallar si el presupuesto es negativo."""
        validator = DossierValidator(DossierSchemaRegistry.get_preproject_schema())
        dossier = {
            "dossier_id": "PP-2026-001",
            "project_id": "PRJ-001",
            "request_id": "REQ-001",
            "technical_description": "Descripción válida del proyecto",
            "estimated_budget": -1000.00,  # Negativo
            "currency": "PEN",
            "technical_risk": "LOW",
            "market_risk": "LOW",
            "key_dependencies": [],
            "success_criteria": ["C1", "C2", "C3"],
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = validator.validate(dossier, DossierType.PREPROJECT)
        assert result.is_valid is False
        assert any(e.field_name == "estimated_budget" and e.error_type == "RANGE" for e in result.errors)
    
    def test_business_rule_pp03_success_criteria(self):
        """BR-PP03: Debe haber al menos 3 criterios de éxito."""
        validator = DossierValidator(DossierSchemaRegistry.get_preproject_schema())
        dossier = {
            "dossier_id": "PP-2026-001",
            "project_id": "PRJ-001",
            "request_id": "REQ-001",
            "technical_description": "Descripción válida del proyecto",
            "estimated_budget": 100000.00,
            "currency": "PEN",
            "technical_risk": "LOW",
            "market_risk": "LOW",
            "key_dependencies": [],
            "success_criteria": ["C1", "C2"],  # Solo 2, debería haber 3+
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = validator.validate(dossier, DossierType.PREPROJECT)
        assert result.is_valid is False
        assert any(e.error_type == "BUSINESS_RULE" and "BR-PP03" in e.message for e in result.errors)
    
    def test_feasibility_requires_all_dimensions(self):
        """BR-F01: Factibilidad debe evaluar las 4 dimensiones."""
        validator = DossierValidator(DossierSchemaRegistry.get_feasibility_schema())
        dossier = {
            "dossier_id": "F-2026-001",
            "project_id": "PRJ-001",
            "pre_feasibility_dossier_id": "PF-2026-001",
            "detailed_financial_model": {"npv": 100000},
            "npv": 100000.00,
            "irr": 15.5,
            "payback_period_years": 3.5,
            "roi_percentage": 25.0,
            "legal_feasibility": {"status": "OK"},
            "technical_feasibility": {"status": "OK"},
            # Faltan operational_feasibility y environmental_feasibility
            "final_recommendation": "APPROVED",
            "executive_summary": "Resumen ejecutivo completo del proyecto que cumple con los mínimos requeridos para ser aceptado por el validador de clase mundial.",
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = validator.validate(dossier, DossierType.FEASIBILITY)
        assert result.is_valid is False
        business_rule_errors = [e for e in result.errors if e.error_type == "BUSINESS_RULE" and "BR-F01" in e.message]
        assert len(business_rule_errors) >= 2  # Al menos 2 dimensiones faltantes


# ============================================================================
# TESTS: Integridad Criptográfica
# ============================================================================

class TestDossierIntegrityService:
    """Tests del servicio de integridad criptográfica."""
    
    def test_seal_produces_valid_sha256(self):
        """El sello debe producir hashes SHA-256 válidos."""
        service = DossierIntegrityService()
        dossier = {"dossier_id": "TEST-001", "project_id": "PRJ-001", "content": "test"}
        
        seal = service.seal_dossier(dossier, "PRJ-001")
        
        assert len(seal.content_digest_sha256) == 64
        assert len(seal.chain_digest_sha256) == 64
        assert len(seal.nonce) == 32  # 16 bytes hex
    
    def test_same_content_produces_same_hash(self):
        """El mismo contenido debe producir el mismo hash (determinismo)."""
        service = DossierIntegrityService()
        dossier = {"dossier_id": "TEST-001", "project_id": "PRJ-001", "content": "test"}
        
        hash1 = service.compute_content_digest(dossier)
        hash2 = service.compute_content_digest(dossier)
        
        assert hash1 == hash2
    
    def test_different_content_produces_different_hash(self):
        """Contenido diferente debe producir hash diferente."""
        service = DossierIntegrityService()
        dossier1 = {"dossier_id": "TEST-001", "content": "test1"}
        dossier2 = {"dossier_id": "TEST-001", "content": "test2"}
        
        hash1 = service.compute_content_digest(dossier1)
        hash2 = service.compute_content_digest(dossier2)
        
        assert hash1 != hash2
    
    def test_chain_advances_with_each_seal(self):
        """La cadena debe avanzar con cada sello."""
        service = DossierIntegrityService()
        
        dossier1 = {"dossier_id": "D1", "project_id": "PRJ-001", "content": "first"}
        seal1 = service.seal_dossier(dossier1, "PRJ-001")
        
        dossier2 = {"dossier_id": "D2", "project_id": "PRJ-001", "content": "second"}
        seal2 = service.seal_dossier(dossier2, "PRJ-001", previous_dossier_id="D1")
        
        assert seal1.chain_digest_sha256 != seal2.chain_digest_sha256
    
    def test_projects_have_independent_chains(self):
        """Proyectos diferentes deben tener cadenas independientes."""
        service = DossierIntegrityService()
        
        dossier1 = {"dossier_id": "D1", "project_id": "PRJ-A", "content": "a"}
        seal1 = service.seal_dossier(dossier1, "PRJ-A")
        
        dossier2 = {"dossier_id": "D2", "project_id": "PRJ-B", "content": "b"}
        seal2 = service.seal_dossier(dossier2, "PRJ-B")
        
        # Los hashes de contenido son diferentes, pero las cadenas son independientes
        chain_a = service.get_chain_state("PRJ-A")
        chain_b = service.get_chain_state("PRJ-B")
        assert chain_a != chain_b


# ============================================================================
# TESTS: Gates de Pre-inversión y Factibilidad
# ============================================================================

class TestPreinvestmentGate:
    """Tests del gate de pre-inversión."""
    
    def test_valid_dossier_approved_with_seal(self):
        """Un dossier válido debe ser aprobado con sello criptográfico."""
        gate = PreinvestmentGate()
        dossier = {
            "dossier_id": "PP-2026-001",
            "project_id": "PRJ-001",
            "request_id": "REQ-001",
            "technical_description": "Sistema de gestión integral con módulos integrados mediante API REST moderna.",
            "estimated_budget": 150000.00,
            "currency": "PEN",
            "technical_risk": "MEDIUM",
            "market_risk": "LOW",
            "key_dependencies": ["Equipo de desarrollo"],
            "success_criteria": ["ROI positivo", "95% uptime", "Satisfacción > 80%"],
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = gate.evaluate(dossier, "PRJ-001")
        
        assert result.approved is True
        assert result.integrity_seal is not None
        assert result.integrity_seal.dossier_id == "PP-2026-001"
        assert "aprobado" in result.reason.lower()
    
    def test_invalid_dossier_rejected_without_seal(self):
        """Un dossier inválido debe ser rechazado sin sello."""
        gate = PreinvestmentGate()
        dossier = {
            "dossier_id": "PP-2026-001",
            # Falta project_id y otros campos obligatorios
        }
        
        result = gate.evaluate(dossier, "PRJ-001")
        
        assert result.approved is False
        assert result.integrity_seal is None
        assert "rechazado" in result.reason.lower()


class TestFeasibilityGate:
    """Tests del gate de factibilidad."""
    
    def test_valid_feasibility_dossier_approved(self):
        """Un dossier de factibilidad válido debe ser aprobado."""
        gate = FeasibilityGate()
        dossier = {
            "dossier_id": "F-2026-001",
            "project_id": "PRJ-001",
            "pre_feasibility_dossier_id": "PF-2026-001",
            "detailed_financial_model": {"npv": 100000, "irr": 15},
            "npv": 100000.00,
            "irr": 15.5,
            "payback_period_years": 3.5,
            "roi_percentage": 25.0,
            "legal_feasibility": {"status": "OK", "notes": "Cumple normativas"},
            "technical_feasibility": {"status": "OK", "notes": "Tecnología probada"},
            "operational_feasibility": {"status": "OK", "notes": "Equipo capacitado"},
            "environmental_feasibility": {"status": "OK", "notes": "Sin impacto significativo"},
            "final_recommendation": "APPROVED",
            "executive_summary": "Resumen ejecutivo completo del proyecto que demuestra la viabilidad técnica, económica, legal y ambiental del mismo. Se recomienda su aprobación para proceder con la inversión según el plan establecido.",
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = gate.evaluate(dossier, "PRJ-001")
        
        assert result.approved is True
        assert result.integrity_seal is not None
        assert "factibilidad aprobado" in result.reason.lower()
    
    def test_feasibility_missing_dimension_rejected(self):
        """Debe rechazar factibilidad si falta alguna dimensión."""
        gate = FeasibilityGate()
        dossier = {
            "dossier_id": "F-2026-001",
            "project_id": "PRJ-001",
            "pre_feasibility_dossier_id": "PF-2026-001",
            "detailed_financial_model": {},
            "npv": 100000.00,
            "irr": 15.5,
            "payback_period_years": 3.5,
            "roi_percentage": 25.0,
            "legal_feasibility": {"status": "OK"},
            "technical_feasibility": {"status": "OK"},
            # Faltan operational y environmental
            "final_recommendation": "APPROVED",
            "executive_summary": "Resumen ejecutivo completo del proyecto que demuestra la viabilidad técnica, económica, legal y ambiental del mismo. Se recomienda su aprobación para proceder con la inversión según el plan establecido.",
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result = gate.evaluate(dossier, "PRJ-001")
        
        assert result.approved is False
        assert "BR-F01" in str([e.message for e in result.validation_result.errors])


# ============================================================================
# TESTS: Escenarios del Mundo Real
# ============================================================================

class TestRealWorldDossierScenarios:
    """Tests con escenarios complejos del mundo real."""
    
    def test_full_preinvestment_chain_with_integrity(self):
        """Cadena completa de pre-inversión con integridad criptográfica."""
        service = DossierIntegrityService()
        gate = PreinvestmentGate(integrity_service=service)
        
        # Primer dossier
        dossier1 = {
            "dossier_id": "PP-2026-001",
            "project_id": "PRJ-CHAIN",
            "request_id": "REQ-001",
            "technical_description": "Primer anteproyecto de la cadena con descripción técnica válida y completa.",
            "estimated_budget": 100000.00,
            "currency": "PEN",
            "technical_risk": "LOW",
            "market_risk": "LOW",
            "key_dependencies": ["Dependencia 1"],
            "success_criteria": ["Criterio 1", "Criterio 2", "Criterio 3"],
            "created_at": "2026-12-31T10:00:00Z"
        }
        
        result1 = gate.evaluate(dossier1, "PRJ-CHAIN")
        assert result1.approved is True
        seal1 = result1.integrity_seal
        
        # Segundo dossier (encadenado)
        dossier2 = {
            "dossier_id": "PP-2026-002",
            "project_id": "PRJ-CHAIN",
            "request_id": "REQ-002",
            "technical_description": "Segundo anteproyecto encadenado al primero con descripción técnica válida y completa.",
            "estimated_budget": 150000.00,
            "currency": "PEN",
            "technical_risk": "MEDIUM",
            "market_risk": "LOW",
            "key_dependencies": ["Dependencia 1", "Dependencia 2"],
            "success_criteria": ["Criterio 1", "Criterio 2", "Criterio 3"],
            "created_at": "2026-12-31T11:00:00Z"
        }
        
        result2 = gate.evaluate(dossier2, "PRJ-CHAIN", previous_dossier_id="PP-2026-001")
        assert result2.approved is True
        seal2 = result2.integrity_seal
        
        # Verificar que la cadena avanzó
        assert seal1.chain_digest_sha256 != seal2.chain_digest_sha256
    
    def test_tampered_dossier_detected(self):
        """Debe detectar un dossier alterado después del sellado."""
        service = DossierIntegrityService()
        
        dossier = {
            "dossier_id": "TAMPER-001",
            "project_id": "PRJ-001",
            "content": "original"
        }
        
        seal = service.seal_dossier(dossier, "PRJ-001")
        
        # Alterar el dossier
        tampered_dossier = dossier.copy()
        tampered_dossier["content"] = "alterado"
        
        # Verificar que el sello ya no es válido
        is_valid = service.verify_seal(tampered_dossier, seal)
        assert is_valid is False
