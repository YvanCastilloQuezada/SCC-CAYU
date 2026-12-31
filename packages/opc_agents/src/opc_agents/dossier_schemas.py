"""
Esquemas JSON Estrictos para Dossiers (Clase Mundial)

Define contratos inmutables para cada tipo de dossier del ciclo de vida:
- Perfil (Stage 1)
- Anteproyecto (Stage 2 - Preinvestment)
- Pre-factibilidad (Stage 3)
- Factibilidad (Stage 4)

Cada esquema tiene validación de tipos, rangos, campos obligatorios y
restricciones de negocio.
"""
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

class DossierType(Enum):
    PROFILE = "PROFILE"              # Stage 1
    PREPROJECT = "PREPROJECT"        # Stage 2 (Anteproyecto)
    PRE_FEASIBILITY = "PRE_FEASIBILITY"  # Stage 3
    FEASIBILITY = "FEASIBILITY"      # Stage 4

class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class Currency(Enum):
    PEN = "PEN"  # Sol Peruano
    USD = "USD"
    EUR = "EUR"

@dataclass(frozen=True)
class FieldSchema:
    """Esquema de un campo individual."""
    name: str
    field_type: str  # "string", "number", "integer", "boolean", "array", "object", "date", "enum"
    required: bool
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    enum_values: Optional[List[str]] = None
    pattern: Optional[str] = None  # Regex pattern

@dataclass(frozen=True)
class DossierSchema:
    """Esquema completo de un tipo de dossier."""
    dossier_type: DossierType
    required_fields: List[FieldSchema]
    optional_fields: List[FieldSchema]
    business_rules: List[str]  # Reglas de negocio documentadas

class DossierSchemaRegistry:
    """Registro de esquemas para cada tipo de dossier."""
    
    @staticmethod
    def get_profile_schema() -> DossierSchema:
        """Esquema del Perfil (Stage 1)."""
        return DossierSchema(
            dossier_type=DossierType.PROFILE,
            required_fields=[
                FieldSchema("project_id", "string", True, min_length=3, max_length=100),
                FieldSchema("project_name", "string", True, min_length=5, max_length=300),
                FieldSchema("objective", "string", True, min_length=20, max_length=2000),
                FieldSchema("beneficiaries", "string", True, min_length=10, max_length=1000),
                FieldSchema("location", "string", True, min_length=5, max_length=200),
                FieldSchema("estimated_duration_months", "integer", True, min_value=1, max_value=600),
                FieldSchema("responsible_entity", "string", True, min_length=3, max_length=200),
                FieldSchema("created_at", "date", True),
            ],
            optional_fields=[
                FieldSchema("tags", "array", False),
                FieldSchema("priority", "enum", False, enum_values=["LOW", "MEDIUM", "HIGH", "CRITICAL"]),
            ],
            business_rules=[
                "BR-P01: El nombre del proyecto debe ser único dentro del sistema",
                "BR-P02: La duración estimada debe ser coherente con el alcance",
                "BR-P03: El responsable debe ser una entidad válida registrada",
            ]
        )
    
    @staticmethod
    def get_preproject_schema() -> DossierSchema:
        """Esquema del Anteproyecto (Stage 2 - Preinvestment)."""
        return DossierSchema(
            dossier_type=DossierType.PREPROJECT,
            required_fields=[
                FieldSchema("dossier_id", "string", True, min_length=10, max_length=100),
                FieldSchema("project_id", "string", True, min_length=3, max_length=100),
                FieldSchema("request_id", "string", True, min_length=3, max_length=100),
                FieldSchema("technical_description", "string", True, min_length=50, max_length=10000),
                FieldSchema("estimated_budget", "number", True, min_value=0.01),
                FieldSchema("currency", "enum", True, enum_values=["PEN", "USD", "EUR"]),
                FieldSchema("technical_risk", "enum", True, enum_values=["LOW", "MEDIUM", "HIGH", "CRITICAL"]),
                FieldSchema("market_risk", "enum", True, enum_values=["LOW", "MEDIUM", "HIGH", "CRITICAL"]),
                FieldSchema("key_dependencies", "array", True),
                FieldSchema("success_criteria", "array", True),
                FieldSchema("created_at", "date", True),
            ],
            optional_fields=[
                FieldSchema("alternative_scenarios", "array", False),
                FieldSchema("stakeholders", "array", False),
                FieldSchema("regulatory_requirements", "array", False),
            ],
            business_rules=[
                "BR-PP01: El presupuesto debe estar en la moneda declarada",
                "BR-PP02: Los riesgos técnico y de mercado deben evaluarse independientemente",
                "BR-PP03: Debe haber al menos 3 criterios de éxito medibles",
                "BR-PP04: Las dependencias críticas deben tener plan de mitigación",
            ]
        )
    
    @staticmethod
    def get_pre_feasibility_schema() -> DossierSchema:
        """Esquema de Pre-factibilidad (Stage 3)."""
        return DossierSchema(
            dossier_type=DossierType.PRE_FEASIBILITY,
            required_fields=[
                FieldSchema("dossier_id", "string", True, min_length=10, max_length=100),
                FieldSchema("project_id", "string", True, min_length=3, max_length=100),
                FieldSchema("preproject_dossier_id", "string", True, min_length=10, max_length=100),
                FieldSchema("financial_model", "object", True),
                FieldSchema("npv", "number", False),  # Net Present Value
                FieldSchema("irr", "number", False, min_value=-100, max_value=1000),  # Internal Rate of Return
                FieldSchema("payback_period_years", "number", False, min_value=0, max_value=100),
                FieldSchema("break_even_analysis", "object", True),
                FieldSchema("sensitivity_analysis", "object", True),
                FieldSchema("preliminary_recommendation", "enum", True, 
                          enum_values=["PROCEED_TO_FEASIBILITY", "REVISE", "REJECT"]),
                FieldSchema("created_at", "date", True),
            ],
            optional_fields=[
                FieldSchema("scenario_analysis", "array", False),
                FieldSchema("risk_mitigation_strategies", "array", False),
            ],
            business_rules=[
                "BR-PF01: El NPV debe calcularse con tasa de descuento válida (>0)",
                "BR-PF02: El IRR debe ser coherente con el perfil de riesgo del proyecto",
                "BR-PF03: El análisis de sensibilidad debe cubrir al menos 3 variables críticas",
                "BR-PF04: La recomendación debe estar soportada por el modelo financiero",
            ]
        )
    
    @staticmethod
    def get_feasibility_schema() -> DossierSchema:
        """Esquema de Factibilidad (Stage 4) - El más estricto."""
        return DossierSchema(
            dossier_type=DossierType.FEASIBILITY,
            required_fields=[
                FieldSchema("dossier_id", "string", True, min_length=10, max_length=100),
                FieldSchema("project_id", "string", True, min_length=3, max_length=100),
                FieldSchema("pre_feasibility_dossier_id", "string", True, min_length=10, max_length=100),
                FieldSchema("detailed_financial_model", "object", True),
                FieldSchema("npv", "number", True),
                FieldSchema("irr", "number", True, min_value=-100, max_value=1000),
                FieldSchema("payback_period_years", "number", True, min_value=0, max_value=100),
                FieldSchema("roi_percentage", "number", True, min_value=-100, max_value=10000),
                FieldSchema("legal_feasibility", "object", True),
                FieldSchema("technical_feasibility", "object", True),
                FieldSchema("operational_feasibility", "object", True),
                FieldSchema("environmental_feasibility", "object", True),
                FieldSchema("final_recommendation", "enum", True,
                          enum_values=["APPROVED", "APPROVED_WITH_CONDITIONS", "REJECTED", "NEEDS_REVISION"]),
                FieldSchema("executive_summary", "string", True, min_length=100, max_length=5000),
                FieldSchema("created_at", "date", True),
            ],
            optional_fields=[
                FieldSchema("detailed_risk_matrix", "object", False),
                FieldSchema("implementation_roadmap", "object", False),
                FieldSchema("contingency_plans", "array", False),
            ],
            business_rules=[
                "BR-F01: Las 4 dimensiones de factibilidad deben evaluarse explícitamente",
                "BR-F02: El ROI debe ser coherente con NPV e IRR",
                "BR-F03: La recomendación final debe estar soportada por evidencia cuantitativa",
                "BR-F04: El resumen ejecutivo debe ser auto-contenido y comprensible",
                "BR-F05: Los planes de contingencia son obligatorios si hay riesgos HIGH o CRITICAL",
            ]
        )
    
    @classmethod
    def get_schema(cls, dossier_type: DossierType) -> DossierSchema:
        """Retorna el esquema correspondiente al tipo de dossier."""
        schemas = {
            DossierType.PROFILE: cls.get_profile_schema,
            DossierType.PREPROJECT: cls.get_preproject_schema,
            DossierType.PRE_FEASIBILITY: cls.get_pre_feasibility_schema,
            DossierType.FEASIBILITY: cls.get_feasibility_schema,
        }
        return schemas[dossier_type]()
