"""E2E completa: ensamblaje → persistencia → readback → recuperación.

Demuestra el ciclo completo según expediente 70:
1. Bundle ensamblado de múltiples especialistas
2. Validación con adaptador de ruta
3. Persistencia durable en SQLite
4. Readback verificado
5. Digest estable
6. Recuperación tras "reinicio" (reapertura de conexión)
7. Idempotencia: no duplica bundles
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


def _make_full_bundle(project_id="proj-e2e", request_id="req-e2e"):
    """Crea un bundle completo de Ruta A con todas las secciones."""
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
        contributions, plan_digest="plan-e2e-123"
    )


def test_e2e_full_cycle(tmp_path):
    """Ciclo completo: ensamblaje → validación → persistencia → readback."""
    db = tmp_path / "scc_e2e.sqlite3"

    # 1. Ensamblar
    bundle = _make_full_bundle()
    assert bundle.is_complete()
    assert len(bundle.bundle_digest) == 64

    # 2. Validar con adaptador
    adapter = RouteAAdapter()
    result = adapter.validate(bundle)
    assert result.is_valid
    assert result.route == "A"

    # 3. Persistir
    store = SpecificationBundleStore(str(db))
    digest = store.persist(bundle)
    assert digest == bundle.bundle_digest

    # 4. Readback
    recovered = store.read(digest)
    assert recovered is not None
    assert recovered.bundle_digest == bundle.bundle_digest
    assert recovered.project_id == bundle.project_id
    assert recovered.contributions == bundle.contributions

    # 5. Verificar que SQLite tiene la fila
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


def test_e2e_survives_process_restart(tmp_path):
    """
    Simula reinicio: persiste en una conexión, lee en otra.
    Demuestra que el bundle sobrevive a la interrupción del proceso.
    """
    db = tmp_path / "scc_restart.sqlite3"

    # Proceso 1: ensambla y persiste
    bundle = _make_full_bundle()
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
    bundle = _make_full_bundle()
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
    bundle = _make_full_bundle()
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


def test_e2e_list_for_request(tmp_path):
    """Lista todos los bundles de un proyecto/solicitud."""
    db = tmp_path / "scc_list.sqlite3"
    store = SpecificationBundleStore(str(db))

    # Crear 3 bundles con diferentes plan_digests
    for i in range(3):
        contributions = []
        for section in sorted(ROUTE_A_REQUIRED_SECTIONS):
            contributions.append({
                "project_id": "proj-list",
                "request_id": "req-list",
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

    bundles = store.list_for_request("proj-list", "req-list")
    assert len(bundles) == 3
    assert all(b.project_id == "proj-list" for b in bundles)


def test_e2e_bundle_with_adapter_persistence(tmp_path):
    """
    E2E completo: bundle → adaptador → evidencia A1 → persistencia.
    Demuestra que la evidencia generada por el adaptador es
    consistente con el bundle persistido.
    """
    db = tmp_path / "scc_full_e2e.sqlite3"
    bundle = _make_full_bundle()
    adapter = RouteAAdapter()

    # Validar
    result = adapter.validate(bundle)
    assert result.is_valid

    # Generar evidencia A1
    evidence = adapter.generate_a1_evidence(bundle)
    assert evidence["bundle_digest"] == bundle.bundle_digest
    assert evidence["phase"] == "A1"
    assert evidence["status"] == "READY"

    # Persistir bundle
    store = SpecificationBundleStore(str(db))
    store.persist(bundle)

    # Verificar consistencia: el bundle recuperado produce la misma evidencia
    recovered = store.read(bundle.bundle_digest)
    evidence_recovered = adapter.generate_a1_evidence(recovered)
    assert evidence_recovered == evidence
