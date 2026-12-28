"""Specification bundle assembler for multi-agent contributions."""

from dataclasses import dataclass
from typing import List, Dict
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

    @classmethod
    def assemble(cls, contributions: List[Dict], plan_digest: str) -> "SpecificationBundle":
        """Ensambla contribuciones de múltiples especialistas en un bundle verificable."""
        if not contributions:
            raise ValueError("Se requieren al menos una contribución")

        if not plan_digest or not isinstance(plan_digest, str):
            raise ValueError("plan_digest es obligatorio")

        # Validar identidad común
        identities = set(
            (c["project_id"], c["request_id"], c["route"])
            for c in contributions
        )
        if len(identities) != 1:
            raise ValueError("Contribuciones tienen identidades inconsistentes")

        project_id, request_id, route = identities.pop()

        # Validar secciones únicas
        sections = [c.get("section") for c in contributions]
        if len(sections) != len(set(sections)):
            raise ValueError("Hay secciones duplicadas")

        # Validar unicidad de IDs de requisitos
        all_requirement_ids = []
        for c in contributions:
            for req in c.get("requirements", []):
                if isinstance(req, dict) and "id" in req:
                    all_requirement_ids.append(req["id"])

        if len(all_requirement_ids) != len(set(all_requirement_ids)):
            raise ValueError("Hay IDs de requisitos duplicados")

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
        )
