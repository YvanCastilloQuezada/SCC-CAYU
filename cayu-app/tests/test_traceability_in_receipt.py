"""Test: execute_specification_plan receipt incluye BundleTraceability."""
from __future__ import annotations

from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.traceability import TraceabilityBuilder


def _make_bundle(contributions=None):
    """Helper: construye un bundle válido vía classmethod assemble."""
    if contributions is None:
        contributions = [
            {
                "project_id": "proj-001",
                "request_id": "req-001",
                "route": "A",
                "section": "FR",
                "requirements": [
                    {"id": "FR-001", "description": "First", "acceptance_criteria": ["AC1"]},
                    {"id": "FR-002", "description": "Second", "acceptance_criteria": ["AC2"]},
                ],
            }
        ]
    return SpecificationBundle.assemble(
        contributions=contributions,
        plan_digest="a" * 64,
    )


def test_bundle_traceability_construction():
    """TraceabilityBuilder.from_bundle produce BundleTraceability con digest determinista."""
    bundle = _make_bundle()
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
    b1 = _make_bundle()
    b2 = _make_bundle()
    t1 = TraceabilityBuilder.from_bundle(b1)
    t2 = TraceabilityBuilder.from_bundle(b2)
    assert t1.traceability_digest == t2.traceability_digest
