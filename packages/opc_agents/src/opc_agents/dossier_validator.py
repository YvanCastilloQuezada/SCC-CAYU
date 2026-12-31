"""
Validador de Esquemas de Dossiers (Clase Mundial)

Valida dossiers contra sus esquemas estrictos, incluyendo:
- Validación de tipos
- Validación de rangos y longitudes
- Validación de campos obligatorios
- Validación de reglas de negocio
- Reportes de error detallados y accionables
"""
import re
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime

from opc_agents.dossier_schemas import (
    DossierSchema, DossierType, FieldSchema, DossierSchemaRegistry
)

@dataclass(frozen=True)
class ValidationError:
    """Error de validación detallado."""
    field_name: str
    error_type: str  # "MISSING", "TYPE", "RANGE", "LENGTH", "ENUM", "PATTERN", "BUSINESS_RULE"
    message: str
    severity: str  # "ERROR", "WARNING"

@dataclass
class ValidationResult:
    """Resultado completo de la validación."""
    is_valid: bool
    errors: List[ValidationError] = field(default_factory=list)
    warnings: List[ValidationError] = field(default_factory=list)
    validated_fields: int = 0
    total_fields: int = 0
    
    def add_error(self, error: ValidationError):
        self.errors.append(error)
        self.is_valid = False
    
    def add_warning(self, warning: ValidationError):
        self.warnings.append(warning)

class DossierValidator:
    """Validador de clase mundial para dossiers."""
    
    def __init__(self, schema: Optional[DossierSchema] = None):
        self.schema = schema
    
    def validate(self, dossier: Dict[str, Any], dossier_type: Optional[DossierType] = None) -> ValidationResult:
        """
        Valida un dossier contra su esquema.
        
        Args:
            dossier: Diccionario con los datos del dossier
            dossier_type: Tipo de dossier (si no se proporcionó schema en __init__)
            
        Returns:
            ValidationResult con todos los errores y advertencias
        """
        schema = self.schema or (DossierSchemaRegistry.get_schema(dossier_type) if dossier_type else None)
        if not schema:
            raise ValueError("Se requiere un esquema o un tipo de dossier")
        
        result = ValidationResult(is_valid=True, total_fields=len(schema.required_fields) + len(schema.optional_fields))
        
        # 1. Validar campos obligatorios
        for field_schema in schema.required_fields:
            if field_schema.name not in dossier:
                result.add_error(ValidationError(
                    field_name=field_schema.name,
                    error_type="MISSING",
                    message=f"Campo obligatorio '{field_schema.name}' no encontrado",
                    severity="ERROR"
                ))
            else:
                result.validated_fields += 1
                self._validate_field(dossier[field_schema.name], field_schema, result)
        
        # 2. Validar campos opcionales (si están presentes)
        for field_schema in schema.optional_fields:
            if field_schema.name in dossier:
                result.validated_fields += 1
                self._validate_field(dossier[field_schema.name], field_schema, result)
        
        # 3. Validar reglas de negocio específicas del tipo
        self._validate_business_rules(dossier, schema, result)
        
        return result
    
    def _validate_field(self, value: Any, schema: FieldSchema, result: ValidationResult):
        """Valida un campo individual contra su esquema."""
        # Validación de tipo
        if not self._validate_type(value, schema.field_type):
            result.add_error(ValidationError(
                field_name=schema.name,
                error_type="TYPE",
                message=f"Tipo inválido para '{schema.name}': esperado {schema.field_type}, obtenido {type(value).__name__}",
                severity="ERROR"
            ))
            return  # No continuar con otras validaciones si el tipo es incorrecto
        
        # Validación de rango (para números)
        if schema.field_type in ("number", "integer"):
            if schema.min_value is not None and value < schema.min_value:
                result.add_error(ValidationError(
                    field_name=schema.name,
                    error_type="RANGE",
                    message=f"Valor {value} fuera de rango: mínimo {schema.min_value}",
                    severity="ERROR"
                ))
            if schema.max_value is not None and value > schema.max_value:
                result.add_error(ValidationError(
                    field_name=schema.name,
                    error_type="RANGE",
                    message=f"Valor {value} fuera de rango: máximo {schema.max_value}",
                    severity="ERROR"
                ))
        
        # Validación de longitud (para strings)
        if schema.field_type == "string" and isinstance(value, str):
            if schema.min_length is not None and len(value) < schema.min_length:
                result.add_error(ValidationError(
                    field_name=schema.name,
                    error_type="LENGTH",
                    message=f"Longitud {len(value)} menor al mínimo {schema.min_length}",
                    severity="ERROR"
                ))
            if schema.max_length is not None and len(value) > schema.max_length:
                result.add_warning(ValidationError(
                    field_name=schema.name,
                    error_type="LENGTH",
                    message=f"Longitud {len(value)} excede el máximo recomendado {schema.max_length}",
                    severity="WARNING"
                ))
        
        # Validación de enum
        if schema.field_type == "enum" and schema.enum_values:
            if value not in schema.enum_values:
                result.add_error(ValidationError(
                    field_name=schema.name,
                    error_type="ENUM",
                    message=f"Valor '{value}' no está en los valores permitidos: {schema.enum_values}",
                    severity="ERROR"
                ))
        
        # Validación de patrón regex
        if schema.pattern and isinstance(value, str):
            if not re.match(schema.pattern, value):
                result.add_error(ValidationError(
                    field_name=schema.name,
                    error_type="PATTERN",
                    message=f"Valor no cumple el patrón esperado: {schema.pattern}",
                    severity="ERROR"
                ))
    
    def _validate_type(self, value: Any, expected_type: str) -> bool:
        """Valida que el valor sea del tipo esperado."""
        type_map = {
            "string": str,
            "number": (int, float),
            "integer": int,
            "boolean": bool,
            "array": list,
            "object": dict,
            "date": str,  # Las fechas se validan como strings ISO
        }
        expected = type_map.get(expected_type)
        if expected is None:
            return True  # Tipo desconocido, no validar
        return isinstance(value, expected)
    
    def _validate_business_rules(self, dossier: Dict[str, Any], schema: DossierSchema, result: ValidationResult):
        """Valida reglas de negocio específicas del tipo de dossier."""
        if schema.dossier_type == DossierType.PREPROJECT:
            self._validate_preproject_rules(dossier, result)
        elif schema.dossier_type == DossierType.PRE_FEASIBILITY:
            self._validate_pre_feasibility_rules(dossier, result)
        elif schema.dossier_type == DossierType.FEASIBILITY:
            self._validate_feasibility_rules(dossier, result)
    
    def _validate_preproject_rules(self, dossier: Dict[str, Any], result: ValidationResult):
        """Reglas de negocio específicas del Anteproyecto."""
        # BR-PP03: Al menos 3 criterios de éxito
        success_criteria = dossier.get("success_criteria", [])
        if isinstance(success_criteria, list) and len(success_criteria) < 3:
            result.add_error(ValidationError(
                field_name="success_criteria",
                error_type="BUSINESS_RULE",
                message="BR-PP03: Debe haber al menos 3 criterios de éxito medibles",
                severity="ERROR"
            ))
    
    def _validate_pre_feasibility_rules(self, dossier: Dict[str, Any], result: ValidationResult):
        """Reglas de negocio específicas de Pre-factibilidad."""
        # BR-PF03: Análisis de sensibilidad con al menos 3 variables
        sensitivity = dossier.get("sensitivity_analysis", {})
        if isinstance(sensitivity, dict):
            variables = sensitivity.get("variables", [])
            if isinstance(variables, list) and len(variables) < 3:
                result.add_warning(ValidationError(
                    field_name="sensitivity_analysis",
                    error_type="BUSINESS_RULE",
                    message="BR-PF03: Se recomienda analizar al menos 3 variables críticas",
                    severity="WARNING"
                ))
    
    def _validate_feasibility_rules(self, dossier: Dict[str, Any], result: ValidationResult):
        """Reglas de negocio específicas de Factibilidad."""
        # BR-F01: Las 4 dimensiones deben estar evaluadas
        dimensions = ["legal_feasibility", "technical_feasibility", 
                     "operational_feasibility", "environmental_feasibility"]
        for dim in dimensions:
            if dim not in dossier or not isinstance(dossier[dim], dict):
                result.add_error(ValidationError(
                    field_name=dim,
                    error_type="BUSINESS_RULE",
                    message=f"BR-F01: La dimensión '{dim}' debe evaluarse explícitamente",
                    severity="ERROR"
                ))
        
        # BR-F02: Coherencia entre ROI, NPV e IRR
        npv = dossier.get("npv")
        irr = dossier.get("irr")
        roi = dossier.get("roi_percentage")
        if all(isinstance(v, (int, float)) for v in [npv, irr, roi]):
            # Regla heurística: si NPV es positivo, IRR y ROI deberían ser positivos también
            if npv > 0 and (irr < 0 or roi < 0):
                result.add_warning(ValidationError(
                    field_name="financial_metrics",
                    error_type="BUSINESS_RULE",
                    message="BR-F02: Incoherencia entre NPV positivo y IRR/ROI negativos",
                    severity="WARNING"
                ))
