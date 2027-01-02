"""Adaptador Ruta B — Intervención de producto existente.

Reutiliza:
- SQLiteRouteALedger (secuencia B1-B12)
- DesignStandardStore (evidencias y snapshot)
- baseline AS-IS y TO-BE

Reglas (expediente 70):
- No inventar datos del producto existente
- Reconstruir baseline real antes de proponer cambios
- Análisis de impacto obligatorio
- Plan de migración y rollback
"""

from dataclasses import dataclass
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.traceability import _normalize_contribution


# Secciones requeridas por Ruta B
ROUTE_B_REQUIRED_SECTIONS: set[str] = {
    "baseline_as_is",      # Estado actual del producto
    "impact_analysis",     # Análisis de impacto
    "dependencies",        # Mapa de dependencias
    "technical_debt",      # Deuda y riesgos
    "specification_to_be", # Especificación TO-BE
    "migration_plan",      # Plan de migración
    "rollback_plan",       # Plan de rollback
    "regression_tests",    # Pruebas de regresión
}


@dataclass(frozen=True)
class RouteBAdaptationResult:
    """Resultado de adaptar un bundle a Ruta B."""
    bundle_digest: str
    project_id: str
    request_id: str
    route: str
    required_sections: set[str]
    missing_sections: set[str]
    is_valid: bool
    validation_errors: list[str]
    baseline_modules_count: int
    impact_items_count: int
    migration_steps_count: int


class RouteBAdapter:
    """
    Adaptador Ruta B — Valida que un SpecificationBundle cumpla
    los requisitos para intervención de producto existente.
    
    No ejecuta fases. Solo valida precondiciones.
    """

    def __init__(self, required_sections: set[str] | None = None):
        self.required_sections = required_sections or ROUTE_B_REQUIRED_SECTIONS


    def _get_normalized_contributions(self, bundle: SpecificationBundle) -> list:
        """Devuelve una lista de contribuciones normalizadas como dicts."""
        return [_normalize_contribution(c) for c in bundle.contributions]

    def validate(self, bundle: SpecificationBundle) -> RouteBAdaptationResult:
        """Valida precondiciones de Ruta B."""
        errors: list[str] = []

        # Validación 1: ruta correcta
        if bundle.route != "B":
            errors.append(f"Ruta incorrecta: {bundle.route} (debe ser B)")

        # Validación 2: secciones requeridas
        covered_sections = {
            requirement.get("section_id") or normalized.get("section")
            for contribution in bundle.contributions
            for normalized in [_normalize_contribution(contribution)]
            for requirement in normalized.get("requirements", [])
            if requirement.get("section_id") or normalized.get("section")
        }
        missing = self.required_sections - covered_sections
        if missing:
            errors.append(f"Secciones faltantes: {missing}")

        # Validación 3: baseline AS-IS tiene módulos identificados
        baseline = self._get_contribution(bundle, "baseline_as_is")
        if baseline:
            modules = baseline.get("requirements", [])
            if not modules:
                errors.append("Baseline AS-IS no identifica módulos existentes")

        # Validación 4: análisis de impacto tiene items
        impact = self._get_contribution(bundle, "impact_analysis")
        if impact:
            items = impact.get("requirements", [])
            if not items:
                errors.append("Análisis de impacto está vacío")

        # Validación 5: plan de migración tiene pasos
        migration = self._get_contribution(bundle, "migration_plan")
        if migration:
            steps = migration.get("requirements", [])
            if not steps:
                errors.append("Plan de migración no tiene pasos")

        return RouteBAdaptationResult(
            bundle_digest=getattr(bundle, "bundle_digest", getattr(bundle, "digest_sha256", "")),
            project_id=bundle.project_id,
            request_id=bundle.request_id,
            route=bundle.route,
            required_sections=self.required_sections,
            missing_sections=missing,
            is_valid=len(errors) == 0,
            validation_errors=errors,
            baseline_modules_count=len(baseline.get("requirements", [])) if baseline else 0,
            impact_items_count=len(impact.get("requirements", [])) if impact else 0,
            migration_steps_count=len(migration.get("requirements", [])) if migration else 0,
        )

    def _get_contribution(
        self, bundle: SpecificationBundle, section: str
    ) -> dict | None:
        """Busca una contribución por sección."""
        for contribution in self._get_normalized_contributions(bundle):
            normalized = _normalize_contribution(contribution)
            requirements = [
                requirement for requirement in normalized.get("requirements", [])
                if (requirement.get("section_id") or normalized.get("section")) == section
            ]
            if requirements:
                return {**normalized, "section": section, "requirements": requirements}
        return None

    def extract_baseline_modules(
        self, bundle: SpecificationBundle
    ) -> list[dict]:
        """Extrae módulos del baseline AS-IS."""
        baseline = self._get_contribution(bundle, "baseline_as_is")
        if baseline:
            return baseline.get("requirements", [])
        return []

    def extract_impact_analysis(
        self, bundle: SpecificationBundle
    ) -> list[dict]:
        """Extrae items del análisis de impacto."""
        impact = self._get_contribution(bundle, "impact_analysis")
        if impact:
            return impact.get("requirements", [])
        return []

    def generate_b1_evidence(self, bundle: SpecificationBundle) -> dict:
        """Genera evidencia para fase B1 (Identificación e inventario)."""
        return {
            "phase": "B1",
            "phase_name": "Identificación e inventario",
            "project_id": bundle.project_id,
            "request_id": bundle.request_id,
            "route": bundle.route,
            "bundle_digest": getattr(bundle, "bundle_digest", getattr(bundle, "digest_sha256", "")),
            "sections_received": sorted(
                _normalize_contribution(c).get("section") for c in bundle.contributions
            ),
            "baseline_modules": self.extract_baseline_modules(bundle),
            "status": "READY",
        }
