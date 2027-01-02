"""Adaptador Ruta C — Encargo híbrido (nuevo + existente).

Reutiliza:
- SQLiteRouteALedger (secuencia C1-C12)
- DesignStandardStore (evidencias y snapshot)
- Workstreams: NEW, EXISTING, SHARED

Reglas (expediente 70):
- No mezclar workstreams
- Cada workstream tiene su propia secuencia
- Interfaces entre workstreams deben estar definidas
- Aceptación condicional no desbloquea siguiente fase
"""

from dataclasses import dataclass
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.traceability import _normalize_contribution


# Secciones requeridas por Ruta C
ROUTE_C_REQUIRED_SECTIONS: set[str] = {
    "new_capability",      # Capacidad nueva
    "existing_assets",     # Activos existentes
    "shared_interfaces",   # Interfaces compartidas
    "integration_plan",    # Plan de integración
    "workstream_new",      # Workstream nuevo
    "workstream_existing", # Workstream existente
    "workstream_shared",   # Workstream compartido
    "acceptance_global",   # Aceptación global
}


# Workstreams válidos
VALID_WORKSTREAMS: set[str] = {"NEW", "EXISTING", "SHARED"}


@dataclass(frozen=True)
class RouteCAdaptationResult:
    """Resultado de adaptar un bundle a Ruta C."""
    bundle_digest: str
    project_id: str
    request_id: str
    route: str
    required_sections: set[str]
    missing_sections: set[str]
    is_valid: bool
    validation_errors: list[str]
    workstreams_defined: set[str]
    interfaces_count: int


class RouteCAdapter:
    """
    Adaptador Ruta C — Valida que un SpecificationBundle cumpla
    los requisitos para encargo híbrido.
    
    No ejecuta fases. Solo valida precondiciones.
    """

    def __init__(self, required_sections: set[str] | None = None):
        self.required_sections = required_sections or ROUTE_C_REQUIRED_SECTIONS


    def _get_normalized_contributions(self, bundle: SpecificationBundle) -> list:
        """Devuelve una lista de contribuciones normalizadas como dicts."""
        return [_normalize_contribution(c) for c in bundle.contributions]

    def validate(self, bundle: SpecificationBundle) -> RouteCAdaptationResult:
        """Valida precondiciones de Ruta C."""
        errors: list[str] = []

        # Validación 1: ruta correcta
        if bundle.route != "C":
            errors.append(f"Ruta incorrecta: {bundle.route} (debe ser C)")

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

        # Validación 3: workstreams definidos
        workstreams = self._extract_workstreams(bundle)
        if not workstreams:
            errors.append("No hay workstreams definidos")

        # Validación 4: interfaces entre workstreams
        interfaces = self._get_contribution(bundle, "shared_interfaces")
        if interfaces:
            interface_reqs = interfaces.get("requirements", [])
            if not interface_reqs:
                errors.append("Interfaces compartidas no están definidas")

        # Validación 5: plan de integración tiene pasos
        integration = self._get_contribution(bundle, "integration_plan")
        if integration:
            steps = integration.get("requirements", [])
            if not steps:
                errors.append("Plan de integración está vacío")

        return RouteCAdaptationResult(
            bundle_digest=getattr(bundle, "bundle_digest", getattr(bundle, "digest_sha256", "")),
            project_id=bundle.project_id,
            request_id=bundle.request_id,
            route=bundle.route,
            required_sections=self.required_sections,
            missing_sections=missing,
            is_valid=len(errors) == 0,
            validation_errors=errors,
            workstreams_defined=workstreams,
            interfaces_count=len(interfaces.get("requirements", [])) if interfaces else 0,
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

    def _extract_workstreams(self, bundle: SpecificationBundle) -> set[str]:
        """Extrae workstreams definidos en el bundle."""
        workstreams = set()
        for c in self._get_normalized_contributions(bundle):
            normalized = _normalize_contribution(c)
            ws = normalized.get("workstream")
            if ws and ws in VALID_WORKSTREAMS:
                workstreams.add(ws)
        return workstreams

    def extract_by_workstream(
        self, bundle: SpecificationBundle, workstream: str
    ) -> list[dict]:
        """Extrae contribuciones de un workstream específico."""
        if workstream not in VALID_WORKSTREAMS:
            raise ValueError(f"Workstream inválido: {workstream}")

        result = []
        for c in self._get_normalized_contributions(bundle):
            if c.get("workstream") == workstream:
                result.append(c)
        return result

    def generate_c1_evidence(self, bundle: SpecificationBundle) -> dict:
        """Genera evidencia para fase C1 (Intake híbrido)."""
        return {
            "phase": "C1",
            "phase_name": "Intake híbrido",
            "project_id": bundle.project_id,
            "request_id": bundle.request_id,
            "route": bundle.route,
            "bundle_digest": getattr(bundle, "bundle_digest", getattr(bundle, "digest_sha256", "")),
            "sections_received": sorted(
                _normalize_contribution(c).get("section") for c in bundle.contributions
            ),
            "workstreams": sorted(self._extract_workstreams(bundle)),
            "status": "READY",
        }
