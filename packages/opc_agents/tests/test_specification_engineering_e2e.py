"""E2E completa de Specification Engineering.

Demuestra el ciclo completo según expediente 70:
1. Bundle ensamblado de múltiples especialistas
2. Validación con adaptador de ruta
3. Persistencia durable en SQLite
4. Readback verificado
5. Trazabilidad completa (requisito → aceptación)
6. Recuperación tras "reinicio" (reapertura de conexión)
7. Idempotencia: no duplica bundles
8. Rechazo de contenido conflictivo
"""

import sqlite3
import pytest
from pathlib import Path
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.specification_bundle_store import (
    SpecificationBundleStore,
    SpecificationBundleStoreError,
)
from opc_agents.route_a_adapter import RouteAAdapter, ROUTE_A_REQUIRED_SECTIONS
from opc_agents.route_b_adapter import RouteBAdapter, ROUTE_B_REQUIRED_SECTIONS
from opc_agents.route_c_adapter import RouteCAdapter, ROUTE_C_REQUIRED_SECTIONS
from opc_agents.traceability import TraceabilityBuilder


def _make_route_a_bundle(project_id="proj-e2e", request_id="req-e2e"):
    """Crea un bundle completo de Ruta A."""
    contributions = []
    for i, section in enumerate(sorted(ROUTE_A_REQUIRED_SECTIONS)):
        contributions.append({
            "project_id": project_id,
            "request_id": request_id,
            "route": "A",
            "section": section,
            "agent": f"specialist-{i}",
            "requirements": [
                {
                    "id": f"{section.upper()}-001",
                    "description": f"Requisito de {section}",
                    "acceptance_criteria": [f"AC-{section}-1"],
                }
            ],
        })
    return SpecificationBundle.assemble(
        contributions, plan_digest="plan-e2e-a-123"
    )


def _make_route_b_bundle(project_id="proj-e2e", request_id="req-e2e"):
    """Crea un bundle completo de Ruta B."""
    contributions = []
    for i, section in enumerate(sorted(ROUTE_B_REQUIRED_SECTIONS)):
        contributions.append({
            "project_id": project_id,
            "request_id": request_id,
            "route": "B",
            "section": section,
            "agent": f"specialist-{i}",
            "requirements": [
                {
                    "id": f"{section.upper()}-001",
                    "description": f"Req de {section}",
                }
            ],
        })
    return SpecificationBundle.assemble(
        contributions, plan_digest="plan-e2e-b-123"
    )


def _make_route_c_bundle(project_id="proj-e2e", request_id="req-e2e"):
    """Crea un bundle completo de Ruta C."""
    contributions = []
    for i, section in enumerate(sorted(ROUTE_C_REQUIRED_SECTIONS)):
        workstream = "NEW" if "new" in section else "EXISTING" if "existing" in section else "SHARED"
        contributions.append({
            "project_id": project_id,
            "request_id": request_id,
            "route": "C",
            "section": section,
            "agent": f"specialist-{i}",
            "workstream": workstream,
            "requirements": [
                {
                    "id": f"{section.upper()}-001",
                    "description": f"Req de {section}",
                }
            ],
        })
    return SpecificationBundle.assemble(
        contributions, plan_digest="plan-e2e-c-123"
    )


def test_e2e_route_a_full_cycle(tmp_path):
    """
    E2E Ruta A completa:
    Ensamblaje → Validación → Persistencia → Trazabilidad → Aceptación
    """
    db = tmp_path / "scc_route_a_e2e.sqlite3"

    # 1. Ensamblar bundle
    bundle = _make_route_a_bundle()
    assert bundle.is_complete()
    assert len(bundle.bundle_digest) == 64

    # 2. Validar con adaptador Ruta A
    adapter = RouteAAdapter()
    result = adapter.validate(bundle)
    assert result.is_valid
    assert result.route == "A"
    assert len(result.validation_errors) == 0
    assert result.requirements_count == len(ROUTE_A_REQUIRED_SECTIONS)

    # 3. Persistir en SQLite
    store = SpecificationBundleStore(str(db))
    digest = store.persist(bundle)
    assert digest == bundle.bundle_digest

    # 4. Readback verificado
    recovered = store.read(digest)
    assert recovered is not None
    assert recovered.bundle_digest == bundle.bundle_digest
    assert recovered.contributions == bundle.contributions

    # 5. Construir trazabilidad
    traceability = TraceabilityBuilder.from_bundle(bundle)
    assert len(traceability.traces) == len(ROUTE_A_REQUIRED_SECTIONS)
    assert all(t.status == "PENDING" for t in traceability.traces)
    assert not traceability.is_fully_traced()

    # 6. Simular ejecución de cada requisito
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

    # 7. Verificar trazabilidad completa
    assert traceability.is_fully_traced()
    assert len(traceability.get_incomplete_traces()) == 0

    # 8. Verificar resumen de estados
    summary = traceability.get_status_summary()
    assert summary["ACCEPTED"] == len(ROUTE_A_REQUIRED_SECTIONS)
    assert summary["PENDING"] == 0

    # 9. Verificar que SQLite tiene la fila
    with sqlite3.connect(str(db)) as conn:
        row = conn.execute(
            "SELECT project_id, route, schema_version "
            "FROM specification_bundles WHERE bundle_digest = ?",
            (digest,),
        ).fetchone()
    assert row is not None
    assert row[0] == "proj-e2e"
    assert row[1] == "A"
    assert row[2] == "1"


def test_e2e_route_b_full_cycle(tmp_path):
    """E2E Ruta B completa: Baseline → Impacto → Migración."""
    db = tmp_path / "scc_route_b_e2e.sqlite3"

    # 1. Ensamblar
    bundle = _make_route_b_bundle()
    assert bundle.is_complete()

    # 2. Validar
    adapter = RouteBAdapter()
    result = adapter.validate(bundle)
    assert result.is_valid
    assert result.route == "B"
    assert result.baseline_modules_count > 0
    assert result.impact_items_count > 0
    assert result.migration_steps_count > 0

    # 3. Persistir
    store = SpecificationBundleStore(str(db))
    store.persist(bundle)

    # 4. Readback
    recovered = store.read(bundle.bundle_digest)
    assert recovered is not None
    assert recovered.bundle_digest == bundle.bundle_digest

    # 5. Extraer baseline
    modules = adapter.extract_baseline_modules(bundle)
    assert len(modules) > 0
    assert modules[0]["id"] == "BASELINE_AS_IS-001"

    # 6. Generar evidencia B1
    evidence = adapter.generate_b1_evidence(bundle)
    assert evidence["phase"] == "B1"
    assert evidence["status"] == "READY"


def test_e2e_route_c_full_cycle(tmp_path):
    """E2E Ruta C completa: Workstreams NEW/EXISTING/SHARED."""
    db = tmp_path / "scc_route_c_e2e.sqlite3"

    # 1. Ensamblar
    bundle = _make_route_c_bundle()
    assert bundle.is_complete()

    # 2. Validar
    adapter = RouteCAdapter()
    result = adapter.validate(bundle)
    assert result.is_valid
    assert result.route == "C"
    assert len(result.workstreams_defined) > 0
    assert result.interfaces_count > 0

    # 3. Persistir
    store = SpecificationBundleStore(str(db))
    store.persist(bundle)

    # 4. Readback
    recovered = store.read(bundle.bundle_digest)
    assert recovered is not None

    # 5. Extraer por workstream
    new_items = adapter.extract_by_workstream(bundle, "NEW")
    existing_items = adapter.extract_by_workstream(bundle, "EXISTING")
    shared_items = adapter.extract_by_workstream(bundle, "SHARED")
    assert len(new_items) > 0
    assert len(existing_items) > 0
    assert len(shared_items) > 0

    # 6. Generar evidencia C1
    evidence = adapter.generate_c1_evidence(bundle)
    assert evidence["phase"] == "C1"
    assert evidence["status"] == "READY"
    assert len(evidence["workstreams"]) > 0


def test_e2e_survives_process_restart(tmp_path):
    """
    Simula reinicio: persiste en una conexión, lee en otra.
    Demuestra que el bundle sobrevive a la interrupción del proceso.
    """
    db = tmp_path / "scc_restart.sqlite3"

    # Proceso 1: ensambla y persiste
    bundle = _make_route_a_bundle()
    store1 = SpecificationBundleStore(str(db))
    store1.persist(bundle)

    # Simular reinicio: nueva instancia con nueva conexión
    store2 = SpecificationBundleStore(str(db))
    recovered = store2.read(bundle.bundle_digest)

    assert recovered is not None
    assert recovered.bundle_digest == bundle.bundle_digest
    assert recovered.project_id == bundle.project_id
    assert len(recovered.contributions) == len(bundle.contributions)


def test_e2e_idempotent_no_duplicate(tmp_path):
    """Persistir el mismo bundle dos veces no duplica."""
    db = tmp_path / "scc_idempotent.sqlite3"
    bundle = _make_route_a_bundle()
    store = SpecificationBundleStore(str(db))

    # Primera persistencia
    digest1 = store.persist(bundle)

    # Segunda persistencia (misma entrada)
    digest2 = store.persist(bundle)

    assert digest1 == digest2

    # Verificar que solo hay una fila
    with sqlite3.connect(str(db)) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM specification_bundles"
        ).fetchone()[0]
    assert count == 1


def test_e2e_reject_conflicting_content(tmp_path):
    """Rechaza si un bundle con mismo digest tiene contenido diferente."""
    db = tmp_path / "scc_conflict.sqlite3"
    store = SpecificationBundleStore(str(db))

    # Crear un bundle y persistirlo
    bundle = _make_route_a_bundle()
    store.persist(bundle)

    # Simular ataque: inyectar payload diferente con mismo digest
    with sqlite3.connect(str(db)) as conn:
        conn.execute(
            "UPDATE specification_bundles SET payload_json = ? "
            "WHERE bundle_digest = ?",
            ('{"tampered": true}', bundle.bundle_digest),
        )

    # Reintentar persistir el bundle original debe fallar
    with pytest.raises(SpecificationBundleStoreError, match="contenido diferente"):
        store.persist(bundle)


def test_e2e_multiple_bundles_same_project(tmp_path):
    """Múltiples bundles del mismo proyecto coexisten correctamente."""
    db = tmp_path / "scc_multi.sqlite3"
    store = SpecificationBundleStore(str(db))

    # Crear 3 bundles con diferentes plan_digests
    bundles = []
    for i in range(3):
        contributions = []
        for section in sorted(ROUTE_A_REQUIRED_SECTIONS):
            contributions.append({
                "project_id": "proj-multi",
                "request_id": f"req-{i}",
                "route": "A",
                "section": section,
                "agent": f"agent-{i}",
                "requirements": [
                    {
                        "id": f"{section.upper()}-{i:03d}",
                        "description": f"Req v{i}",
                        "acceptance_criteria": [f"AC-{i}"],
                    }
                ],
            })
        bundle = SpecificationBundle.assemble(
            contributions, plan_digest=f"plan-{i}"
        )
        store.persist(bundle)
        bundles.append(bundle)

    # Verificar que los 3 bundles están persistidos
    for bundle in bundles:
        recovered = store.read(bundle.bundle_digest)
        assert recovered is not None
        assert recovered.bundle_digest == bundle.bundle_digest

    # Verificar listado por proyecto
    all_bundles = store.list_for_request("proj-multi", "req-0")
    assert len(all_bundles) == 1

    all_bundles = store.list_for_request("proj-multi", "req-1")
    assert len(all_bundles) == 1


def test_e2e_traceability_with_persistence(tmp_path):
    """
    E2E completo: bundle → adaptador → trazabilidad → persistencia.
    Demuestra que la trazabilidad es consistente con el bundle persistido.
    """
    db = tmp_path / "scc_trace_e2e.sqlite3"
    bundle = _make_route_a_bundle()
    adapter = RouteAAdapter()

    # Validar
    result = adapter.validate(bundle)
    assert result.is_valid

    # Construir trazabilidad
    traceability = TraceabilityBuilder.from_bundle(bundle)
    assert len(traceability.traces) == len(ROUTE_A_REQUIRED_SECTIONS)

    # Persistir bundle
    store = SpecificationBundleStore(str(db))
    store.persist(bundle)

    # Verificar consistencia: el bundle recuperado produce la misma trazabilidad
    recovered = store.read(bundle.bundle_digest)
    traceability_recovered = TraceabilityBuilder.from_bundle(recovered)
    assert traceability_recovered.bundle_digest == traceability.bundle_digest
    assert len(traceability_recovered.traces) == len(traceability.traces)


def test_e2e_all_routes_coexist(tmp_path):
    """Bundles de las tres rutas coexisten en el mismo store."""
    db = tmp_path / "scc_all_routes.sqlite3"
    store = SpecificationBundleStore(str(db))

    # Crear bundles de las tres rutas
    bundle_a = _make_route_a_bundle(request_id="req-a")
    bundle_b = _make_route_b_bundle(request_id="req-b")
    bundle_c = _make_route_c_bundle(request_id="req-c")

    # Persistir los tres
    store.persist(bundle_a)
    store.persist(bundle_b)
    store.persist(bundle_c)

    # Verificar que los tres están persistidos
    assert store.read(bundle_a.bundle_digest) is not None
    assert store.read(bundle_b.bundle_digest) is not None
    assert store.read(bundle_c.bundle_digest) is not None

    # Verificar que tienen rutas diferentes
    assert store.read(bundle_a.bundle_digest).route == "A"
    assert store.read(bundle_b.bundle_digest).route == "B"
    assert store.read(bundle_c.bundle_digest).route == "C"
