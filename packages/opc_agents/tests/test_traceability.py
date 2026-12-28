"""Pruebas de trazabilidad automática."""

import pytest
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.route_a_adapter import ROUTE_A_REQUIRED_SECTIONS
from opc_agents.traceability import (
    TraceabilityBuilder,
    BundleTraceability,
    RequirementTrace,
)


def _make_bundle_with_requirements():
    """Crea un bundle con requisitos específicos para trazabilidad."""
    contributions = []
    for i, section in enumerate(sorted(ROUTE_A_REQUIRED_SECTIONS)):
        contributions.append({
            "project_id": "proj-trace",
            "request_id": "req-trace",
            "route": "A",
            "section": section,
            "agent": f"agent-{i}",
            "requirements": [
                {
                    "id": f"{section.upper()}-001",
                    "description": f"Requisito de {section}",
                    "acceptance_criteria": [f"AC-{section}-1"],
                }
            ],
        })
    return SpecificationBundle.assemble(contributions, plan_digest="trace-plan-123")


def test_build_traceability_from_bundle():
    """Construye trazabilidad inicial desde un bundle."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    assert traceability.bundle_digest == bundle.bundle_digest
    assert traceability.project_id == "proj-trace"
    assert len(traceability.traces) == len(ROUTE_A_REQUIRED_SECTIONS)
    assert all(t.status == "PENDING" for t in traceability.traces)
    assert not traceability.is_fully_traced()


def test_get_trace_by_requirement_id():
    """Busca trazabilidad de un requisito específico."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    trace = traceability.get_trace("FUNCTIONAL-001")
    assert trace is not None
    assert trace.requirement_id == "FUNCTIONAL-001"
    assert trace.section == "functional"


def test_get_incomplete_traces():
    """Lista requisitos sin trazabilidad completa."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    incomplete = traceability.get_incomplete_traces()
    assert len(incomplete) == len(ROUTE_A_REQUIRED_SECTIONS)


def test_update_trace_with_execution():
    """Actualiza trazabilidad con datos de ejecución."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    # Simular ejecución de un requisito
    updated = TraceabilityBuilder.update_trace(
        traceability,
        "FUNCTIONAL-001",
        task_id="task-123",
        receipt_id="receipt-456",
        status="COMPLETED",
    )
    
    trace = updated.get_trace("FUNCTIONAL-001")
    assert trace.task_id == "task-123"
    assert trace.receipt_id == "receipt-456"
    assert trace.status == "COMPLETED"


def test_update_trace_with_verification():
    """Actualiza trazabilidad con verificación QCID."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    # Ejecución
    updated = TraceabilityBuilder.update_trace(
        traceability,
        "FUNCTIONAL-001",
        task_id="task-123",
        receipt_id="receipt-456",
        status="COMPLETED",
    )
    
    # Verificación
    updated = TraceabilityBuilder.update_trace(
        updated,
        "FUNCTIONAL-001",
        verification_id="verify-789",
        qcid_result="PASS",
        status="VERIFIED",
    )
    
    trace = updated.get_trace("FUNCTIONAL-001")
    assert trace.verification_id == "verify-789"
    assert trace.qcid_result == "PASS"
    assert trace.status == "VERIFIED"


def test_update_trace_with_acceptance():
    """Actualiza trazabilidad con aceptación SCC."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    # Ejecución → Verificación → Aceptación
    updated = TraceabilityBuilder.update_trace(
        traceability,
        "FUNCTIONAL-001",
        task_id="task-123",
        receipt_id="receipt-456",
        verification_id="verify-789",
        qcid_result="PASS",
        acceptance_id="accept-000",
        accepted_at="2026-12-28T12:00:00Z",
        accepted_by="scc-acceptor",
        status="ACCEPTED",
    )
    
    trace = updated.get_trace("FUNCTIONAL-001")
    assert trace.acceptance_id == "accept-000"
    assert trace.accepted_by == "scc-acceptor"
    assert trace.status == "ACCEPTED"
    assert trace.is_complete()


def test_fully_traced_bundle():
    """Verifica cuando todos los requisitos tienen trazabilidad completa."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    # Actualizar todos los requisitos
    for trace in traceability.traces:
        traceability = TraceabilityBuilder.update_trace(
            traceability,
            trace.requirement_id,
            task_id=f"task-{trace.requirement_id}",
            receipt_id=f"receipt-{trace.requirement_id}",
            verification_id=f"verify-{trace.requirement_id}",
            qcid_result="PASS",
            acceptance_id=f"accept-{trace.requirement_id}",
            accepted_at="2026-12-28T12:00:00Z",
            accepted_by="scc-acceptor",
            status="ACCEPTED",
        )
    
    assert traceability.is_fully_traced()
    assert len(traceability.get_incomplete_traces()) == 0


def test_status_summary():
    """Resume el estado de todos los requisitos."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    summary = traceability.get_status_summary()
    assert summary["PENDING"] == len(ROUTE_A_REQUIRED_SECTIONS)
    assert summary["EXECUTING"] == 0
    assert summary["COMPLETED"] == 0
    assert summary["VERIFIED"] == 0
    assert summary["ACCEPTED"] == 0


def test_traceability_digest_changes_on_update():
    """El digest de trazabilidad cambia al actualizar."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    original_digest = traceability.traceability_digest
    
    updated = TraceabilityBuilder.update_trace(
        traceability,
        "FUNCTIONAL-001",
        task_id="task-123",
        status="COMPLETED",
    )
    
    assert updated.traceability_digest != original_digest


def test_traceability_immutability():
    """La trazabilidad es inmutable: update retorna nueva instancia."""
    bundle = _make_bundle_with_requirements()
    traceability = TraceabilityBuilder.from_bundle(bundle)
    
    updated = TraceabilityBuilder.update_trace(
        traceability,
        "FUNCTIONAL-001",
        task_id="task-123",
    )
    
    # La original no cambia
    original_trace = traceability.get_trace("FUNCTIONAL-001")
    assert original_trace.task_id is None
    
    # La nueva sí tiene el cambio
    updated_trace = updated.get_trace("FUNCTIONAL-001")
    assert updated_trace.task_id == "task-123"
