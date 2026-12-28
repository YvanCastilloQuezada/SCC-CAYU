"""Specification bundle assembler for multi-agent contributions."""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set
import hashlib
import json
from datetime import datetime, timezone


@dataclass(frozen=True)
class SpecificationBundle:
    """Expediente de especificación ensamblado de múltiples contribuciones."""

    project_id: str
    request_id: str
    route: str
    plan_digest: str
    contributions: List[Dict]
    assembled_at: str
    bundle_digest: str
    required_sections: Set[str] = field(default_factory=set)
    missing_sections: Set[str] = field(default_factory=set)

    @classmethod
    def assemble(
        cls,
        contributions: List[Dict],
        plan_digest: str,
        required_sections: Optional[Set[str]] = None,
    ) -> "SpecificationBundle":
        """
        Ensambla contribuciones de múltiples especialistas en un bundle verificable.
        
        Validaciones:
        - Contribuciones no vacías
        - plan_digest obligatorio
        - Identidad común (project_id, request_id, route)
        - Secciones únicas (no duplicadas)
        - IDs de requisitos únicos globalmente
        - Todas las secciones requeridas están presentes (si se especifican)
        - Dependencias entre requisitos resueltas
        """
        # Validación 1: contribuciones no vacías
        if not contributions:
            raise ValueError("Se requieren al menos una contribución")

        # Validación 2: plan_digest obligatorio
        if not plan_digest or not isinstance(plan_digest, str):
            raise ValueError("plan_digest es obligatorio")

        # Validación 3: identidad común
        identities = set(
            (c["project_id"], c["request_id"], c["route"])
            for c in contributions
        )
        if len(identities) != 1:
            raise ValueError("Contribuciones tienen identidades inconsistentes")

        project_id, request_id, route = identities.pop()

        # Validación 4: secciones únicas
        sections = [c.get("section") for c in contributions]
        if len(sections) != len(set(sections)):
            duplicates = [s for s in sections if sections.count(s) > 1]
            raise ValueError(f"Secciones duplicadas: {set(duplicates)}")

        # Validación 5: IDs de requisitos únicos globalmente
        all_requirement_ids = []
        for c in contributions:
            for req in c.get("requirements", []):
                if isinstance(req, dict) and "id" in req:
                    all_requirement_ids.append(req["id"])

        if len(all_requirement_ids) != len(set(all_requirement_ids)):
            duplicates = [rid for rid in all_requirement_ids if all_requirement_ids.count(rid) > 1]
            raise ValueError(f"IDs de requisitos duplicados: {set(duplicates)}")

        # Validación 6: secciones requeridas presentes
        missing_sections = set()
        if required_sections:
            present_sections = set(sections)
            missing_sections = required_sections - present_sections
            if missing_sections:
                raise ValueError(f"Secciones faltantes: {missing_sections}")

        # Validación 7: dependencias entre requisitos resueltas
        all_requirement_ids_set = set(all_requirement_ids)
        for c in contributions:
            for req in c.get("requirements", []):
                if isinstance(req, dict):
                    for dep in req.get("depends_on", []):
                        if dep not in all_requirement_ids_set:
                            raise ValueError(
                                f"Requisito {req['id']} depende de {dep} que no existe"
                            )

        # Calcular digest determinista
        canonical = json.dumps(
            {
                "plan_digest": plan_digest,
                "contributions": sorted(contributions, key=lambda c: c.get("section", "")),
            },
            sort_keys=True,
        )
        bundle_digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

        return cls(
            project_id=project_id,
            request_id=request_id,
            route=route,
            plan_digest=plan_digest,
            contributions=contributions,
            assembled_at=datetime.now(timezone.utc).isoformat(),
            bundle_digest=bundle_digest,
            required_sections=required_sections or set(),
            missing_sections=missing_sections,
        )

    def is_complete(self) -> bool:
        """Verifica si el bundle tiene todas las secciones requeridas."""
        return len(self.missing_sections) == 0

    def to_dict(self) -> Dict:
        """Serializa el bundle para persistencia."""
        return {
            "project_id": self.project_id,
            "request_id": self.request_id,
            "route": self.route,
            "plan_digest": self.plan_digest,
            "contributions": self.contributions,
            "assembled_at": self.assembled_at,
            "bundle_digest": self.bundle_digest,
            "required_sections": sorted(self.required_sections),
            "missing_sections": sorted(self.missing_sections),
            "is_complete": self.is_complete(),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "SpecificationBundle":
        """Deserializa el bundle desde persistencia."""
        return cls(
            project_id=data["project_id"],
            request_id=data["request_id"],
            route=data["route"],
            plan_digest=data["plan_digest"],
            contributions=data["contributions"],
            assembled_at=data["assembled_at"],
            bundle_digest=data["bundle_digest"],
            required_sections=set(data.get("required_sections", [])),
            missing_sections=set(data.get("missing_sections", [])),
        )
