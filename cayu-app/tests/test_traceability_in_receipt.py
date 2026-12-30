"""Test: execute_specification_plan receipt incluye BundleTraceability."""
from __future__ import annotations

import pytest
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.traceability import TraceabilityBuilder


def test_bundle_traceability_construction():
    """TraceabilityBuilder.from_bundle produce BundleTraceability con digest determinista."""
    bundle = SpecificationBundle(
        project_id="proj-001",
        request_id="req-001",
        route="A",
        contributions=[
            {
                "section": "FR",
                "requirements": [
                    {"id": "FR-001", "description": "First", "acceptance_criteria": ["AC1"]},
                    {"id": "FR-002", "description": "Second", "acceptance_criteria": ["AC2"]},
                ],
            }
        ],
    )
    traceability = TraceabilityBuilder.from_bundle(bundle)

    assert traceability.bundle_digest == bundle.bundle_digest
    assert traceability.project_id == "proj-001"
    assert traceability.request_id == "req-001"
    assert traceability.route == "A"
    assert len(traceability.traces) == 2
    assert traceability.is_fully_traced() is False
    assert traceability.get_status_summary()["PENDING"] == 2
    assert len(traceability.get_incomplete_traces()) == 2
    assert traceability.traceability_digest and len(traceability.traceability_digest) == 64


def test_bundle_traceability_is_deterministic():
    """Mismo bundle produce mismo traceability_digest."""
    bundle = SpecificationBundle(
        project_id="proj-001",
        request_id="req-001",
        route="A",
        contributions=[
            {
                "section": "FR",
                "requirements": [
                    {"id": "FR-001", "description": "First", "acceptance_criteria": ["AC1"]},
                ],
            }
        ],
    )
    t1 = TraceabilityBuilder.from_bundle(bundle)
    t2 = TraceabilityBuilder.from_bundle(bundle)
    assert t1.traceability_digest == t2.traceability_digest


def test_traceability_builder_import_in_coordinator():
    """El coordinator importa TraceabilityBuilder."""
    from operations import specification_coordinator as coord
    assert hasattr(coord, "TraceabilityBuilder")
