from __future__ import annotations

import pytest

from scc_core.excellence_foundation import (
    CAPABILITY_CATALOG,
    CapabilityStatus,
    EvidenceReference,
    ExcellenceCapability,
    get_capability,
    validate_catalog,
)


def test_catalog_contains_exactly_p1_to_p10() -> None:
    validate_catalog()
    assert [item.capability_id for item in CAPABILITY_CATALOG] == [
        f"P{index}" for index in range(1, 11)
    ]
    assert all(item.status is CapabilityStatus.PLANNED for item in CAPABILITY_CATALOG)


def test_get_capability_returns_canonical_entry() -> None:
    assert get_capability("P4").canonical_owner == "CAYU 0.28.0 native task and worker lifecycle"


def test_unknown_capability_fails_closed() -> None:
    with pytest.raises(KeyError, match="unknown excellence capability"):
        get_capability("P11")


def test_evidence_reference_requires_sha256() -> None:
    with pytest.raises(ValueError, match="SHA-256"):
        EvidenceReference("EV-1", "not-a-digest", "ci://run/1", "test result")


def test_verified_capability_requires_evidence() -> None:
    with pytest.raises(ValueError, match="requires evidence"):
        ExcellenceCapability(
            "P1", "Request intake", "SCC", CapabilityStatus.VERIFIED,
            "Durable and idempotent request record",
        )
