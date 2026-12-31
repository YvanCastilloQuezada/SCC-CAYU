"""Adaptador Ruta A — Conecta SpecificationBundle con validadores nativos.

No crea otro ledger ni otro store. Reutiliza:
- SQLiteRouteALedger (secuencia A1-A12)
- DesignStandardStore (evidencias y snapshot)
- route_a_a11.authorize_route_a_execution() (autorización)
- route_a_a12.RouteAAcceptanceCoordinator (verificación y aceptación)

Reglas (expediente 70):
- No inventar datos
- No saltar precondiciones
- No duplicar stores
- Respetar secuencia A1→A12
"""

from dataclasses import dataclass
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.traceability import _normalize_contribution


# Secciones requeridas por Ruta A (según plantilla ROUTE-A-TEMPLATE.md)
ROUTE_A_REQUIRED_SECTIONS: set[str] = {
    "functional",        # Requisitos funcionales
    "technical",         # Arquitectura técnica
    "data",              # Modelo de datos
    "security",          # Seguridad y privacidad
    "ux",                # UX/UI
    "operations",        # Operación y observabilidad
    "testing",           # Estrategia de pruebas
    "acceptance",        # Criterios de aceptación
}


@dataclass(frozen=True)
class RouteAAdaptationResult:
    """Resultado de adaptar un bundle a Ruta A."""
    bundle_digest: str
    project_id: str
    request_id: str
    route: str
    required_sections: set[str]
    missing_sections: set[str]
    is_valid: bool
    validation_errors: list[str]
    requirements_count: int
    acceptance_criteria_count: int


class RouteAAdapter:
    """
    Adaptador Ruta A — Valida que un SpecificationBundle cumpla
    los requisitos para convertirse en expediente Ruta A.
    
    No ejecuta fases. Solo valida precondiciones.
    La ejecución de A1-A12 sigue siendo responsabilidad de SCC.
    """

    def __init__(self, required_sections: set[str] | None = None):
        self.required_sections = required_sections or ROUTE_A_REQUIRED_SECTIONS


    def _get_normalized_contributions(self, bundle: SpecificationBundle) -> list:
        """Devuelve una lista de contribuciones normalizadas como dicts."""
        return [_normalize_contribution(c) for c in bundle.contributions]

    def validate(self, bundle: SpecificationBundle) -> RouteAAdaptationResult:
        """
        Valida que el bundle cumpla precondiciones de Ruta A.
        
        Validaciones:
        1. Ruta debe ser "A"
        2. Todas las secciones requeridas deben estar presentes
        3. Cada sección debe tener al menos un requisito
        4. Debe haber criterios de aceptación definidos
        5. No debe haber dependencias rotas
        """
        errors: list[str] = []

        # Validación 1: ruta correcta
        if bundle.route != "A":
            errors.append(f"Ruta incorrecta: {bundle.route} (debe ser A)")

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

        # Validación 3: cada sección tiene requisitos
        for contribution in self._get_normalized_contributions(bundle):
            section = _normalize_contribution(contribution).get("section", "unknown")
            requirements = _normalize_contribution(contribution).get("requirements", [])
            if not requirements:
                errors.append(f"Sección '{section}' no tiene requisitos")

        # Validación 4: criterios de aceptación
        acceptance_criteria = self._count_acceptance_criteria(bundle)
        if acceptance_criteria == 0:
            errors.append("No hay criterios de aceptación definidos")

        # Validación 5: dependencias resueltas (ya validadas en bundle)
        # El SpecificationBundle.assemble() ya rechaza dependencias rotas

        return RouteAAdaptationResult(
            bundle_digest=getattr(bundle, "bundle_digest", getattr(bundle, "digest_sha256", "")),
            project_id=bundle.project_id,
            request_id=bundle.request_id,
            route=bundle.route,
            required_sections=self.required_sections,
            missing_sections=missing,
            is_valid=len(errors) == 0,
            validation_errors=errors,
            requirements_count=self._count_requirements(bundle),
            acceptance_criteria_count=acceptance_criteria,
        )

    def _count_requirements(self, bundle: SpecificationBundle) -> int:
        """Cuenta total de requisitos en el bundle."""
        total = 0
        for c in self._get_normalized_contributions(bundle):
            total += len(c.get("requirements", []))
        return total

    def _count_acceptance_criteria(self, bundle: SpecificationBundle) -> int:
        """Cuenta criterios de aceptación en el bundle."""
        total = 0
        for c in self._get_normalized_contributions(bundle):
            for req in c.get("requirements", []):
                if isinstance(req, dict):
                    criteria = req.get("acceptance_criteria", [])
                    if isinstance(criteria, list):
                        total += len(criteria)
                    elif criteria:
                        total += 1
        return total

    def extract_requirements_by_section(
        self, bundle: SpecificationBundle
    ) -> dict[str, list[dict]]:
        """
        Extrae requisitos organizados por sección.
        Útil para generar el expediente A1-A12.
        """
        result: dict[str, list[dict]] = {}
        for contribution in self._get_normalized_contributions(bundle):
            legacy_section = contribution.get("section", "unknown")
            for requirement in contribution.get("requirements", []):
                section = requirement.get("section_id") or legacy_section
                if section and section != "unknown":
                    result.setdefault(section, []).append(requirement)
        return result

    def generate_a1_evidence(self, bundle: SpecificationBundle) -> dict:
        """
        Genera evidencia para fase A1 (Recepción).
        
        A1 exige: evidencia de recepción vinculada al proyecto.
        Esta evidencia se registra en DesignStandardStore.record_phase().
        """
        return {
            "phase": "A1",
            "phase_name": "Recepción",
            "project_id": bundle.project_id,
            "request_id": bundle.request_id,
            "route": bundle.route,
            "bundle_digest": getattr(bundle, "bundle_digest", getattr(bundle, "digest_sha256", "")),
            "sections_received": sorted(
                self.extract_requirements_by_section(bundle)
            ),
            "requirements_count": self._count_requirements(bundle),
            "status": "READY",
        }
