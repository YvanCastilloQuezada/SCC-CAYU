"""Initial shared contracts for the SCC-CAYU P1-P10 excellence programme.

This module is deliberately a thin planning/evidence foundation. It does not
implement request persistence, route execution, recovery, authorization,
telemetry exporters, CI orchestration, or cockpit APIs. Those belong to the
existing canonical owners and are introduced incrementally behind their
established interfaces.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final


class CapabilityStatus(StrEnum):
    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    BLOCKED = "BLOCKED"
    IMPLEMENTED = "IMPLEMENTED"
    VERIFIED = "VERIFIED"
    ACCEPTED = "ACCEPTED"


@dataclass(frozen=True, slots=True)
class EvidenceReference:
    evidence_id: str
    sha256: str
    source: str
    description: str

    def __post_init__(self) -> None:
        for field_name in ("evidence_id", "source", "description"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        digest = self.sha256
        if (
            not isinstance(digest, str)
            or len(digest) != 64
            or any(char not in "0123456789abcdef" for char in digest)
        ):
            raise ValueError("sha256 must be a lowercase 64-character SHA-256 digest")


@dataclass(frozen=True, slots=True)
class ExcellenceCapability:
    capability_id: str
    title: str
    canonical_owner: str
    status: CapabilityStatus
    acceptance_summary: str
    evidence: tuple[EvidenceReference, ...] = ()

    def __post_init__(self) -> None:
        for field_name in (
            "capability_id",
            "title",
            "canonical_owner",
            "acceptance_summary",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not self.capability_id.startswith("P") or not self.capability_id[1:].isdigit():
            raise ValueError("capability_id must use P1..P10 notation")
        if not 1 <= int(self.capability_id[1:]) <= 10:
            raise ValueError("capability_id must be between P1 and P10")
        if not isinstance(self.status, CapabilityStatus):
            raise ValueError("status must be CapabilityStatus")
        if len({item.evidence_id for item in self.evidence}) != len(self.evidence):
            raise ValueError("evidence_id values must be unique per capability")
        if self.status in {CapabilityStatus.VERIFIED, CapabilityStatus.ACCEPTED} and not self.evidence:
            raise ValueError("verified or accepted capability requires evidence")


CAPABILITY_CATALOG: Final[tuple[ExcellenceCapability, ...]] = (
    ExcellenceCapability("P1", "Registro de solicitudes", "SCC intake / canonical request store", CapabilityStatus.PLANNED, "Solicitud durable, idempotente, recuperable y sin autorización implícita."),
    ExcellenceCapability("P2", "Contratos reales de rutas A/B/C", "Existing route contracts and SCC lifecycle", CapabilityStatus.PLANNED, "Transiciones y entregables válidos en las tres rutas."),
    ExcellenceCapability("P3", "Análisis de impacto nativo", "Existing baseline, route B/C and design contracts", CapabilityStatus.PLANNED, "Impacto reproducible ligado a baseline, cambio y regresión."),
    ExcellenceCapability("P4", "Recuperación durante ejecución activa", "CAYU 0.28.0 native task and worker lifecycle", CapabilityStatus.PLANNED, "Recuperación sin duplicar efectos ni ampliar autorización."),
    ExcellenceCapability("P5", "Seguridad Zero Trust", "SCC identity, policy and authorization boundaries", CapabilityStatus.PLANNED, "Cada operación sensible verifica identidad y alcance."),
    ExcellenceCapability("P6", "Cinco capacidades de repositorios GitHub", "Existing SCC/CAYU capability interfaces", CapabilityStatus.PLANNED, "Capacidades metodológicas integradas sin runtimes paralelos."),
    ExcellenceCapability("P7", "Observabilidad integral", "Existing SCC/CAYU telemetry and audit facilities", CapabilityStatus.PLANNED, "Correlación solicitud→ejecución→evidencia→aceptación."),
    ExcellenceCapability("P8", "Ingeniería de calidad continua", "Existing repository CI and test suites", CapabilityStatus.PLANNED, "Gates del mismo SHA proporcionales al riesgo."),
    ExcellenceCapability("P9", "Experiencia de operación profesional", "Existing SCC-CAYU Cockpit and canonical APIs", CapabilityStatus.PLANNED, "Interfaz operativa conectada a estados canónicos y autorizados."),
    ExcellenceCapability("P10", "Evaluación independiente de madurez", "Independent quality and security assessment", CapabilityStatus.PLANNED, "Evaluación sustentada en evidencias y brechas explícitas."),
)


def get_capability(capability_id: str) -> ExcellenceCapability:
    """Return a catalog entry; unknown identifiers fail closed."""
    for capability in CAPABILITY_CATALOG:
        if capability.capability_id == capability_id:
            return capability
    raise KeyError(f"unknown excellence capability: {capability_id}")


def validate_catalog() -> None:
    """Validate catalog completeness and uniqueness at startup/test time."""
    identifiers = tuple(item.capability_id for item in CAPABILITY_CATALOG)
    expected = tuple(f"P{index}" for index in range(1, 11))
    if identifiers != expected:
        raise ValueError(f"capability catalog must contain exactly {expected!r}")
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("capability identifiers must be unique")
