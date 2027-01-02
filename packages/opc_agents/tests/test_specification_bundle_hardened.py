"""Pruebas de endurecimiento del SpecificationBundle."""

import pytest
from opc_agents.specification_bundle import SpecificationBundle


def test_assemble_valid_contributions():
    """Ensamblaje exitoso con contribuciones válidas."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "functional-specialist",
            "requirements": [{"id": "FR-001", "description": "..."}],
        },
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "technical",
            "agent": "technical-specialist",
            "requirements": [{"id": "TR-001", "description": "..."}],
        },
    ]

    bundle = SpecificationBundle.assemble(contributions, plan_digest="abc123")

    assert bundle.project_id == "proj-1"
    assert bundle.route == "A"
    assert len(bundle.contributions) == 2
    assert len(bundle.bundle_digest) == 64
    assert bundle.is_complete()


def test_reject_duplicate_requirement_ids():
    """Rechaza contribuciones con IDs de requisitos duplicados."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [{"id": "FR-001", "description": "..."}],
        },
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "technical",
            "agent": "agent-2",
            "requirements": [{"id": "FR-001", "description": "..."}],
        },
    ]

    with pytest.raises(ValueError, match="IDs de requisitos duplicados"):
        SpecificationBundle.assemble(contributions, plan_digest="abc123")


def test_reject_inconsistent_identities():
    """Rechaza contribuciones de diferentes proyectos/rutas."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [],
        },
        {
            "project_id": "proj-2",
            "request_id": "req-1",
            "route": "A",
            "section": "technical",
            "agent": "agent-2",
            "requirements": [],
        },
    ]

    with pytest.raises(ValueError, match="identidades inconsistentes"):
        SpecificationBundle.assemble(contributions, plan_digest="abc123")


def test_reject_duplicate_sections():
    """Rechaza contribuciones con secciones duplicadas."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [{"id": "FR-001", "description": "..."}],
        },
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-2",
            "requirements": [{"id": "FR-002", "description": "..."}],
        },
    ]

    with pytest.raises(ValueError, match="Secciones duplicadas"):
        SpecificationBundle.assemble(contributions, plan_digest="abc123")


def test_reject_missing_required_sections():
    """Rechaza bundle si faltan secciones requeridas."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [],
        },
    ]

    required = {"functional", "technical", "security"}

    with pytest.raises(ValueError, match="Secciones faltantes"):
        SpecificationBundle.assemble(
            contributions, plan_digest="abc123", required_sections=required
        )


def test_reject_unresolved_dependencies():
    """Rechaza bundle si hay dependencias no resueltas."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [
                {"id": "FR-001", "description": "...", "depends_on": ["TR-001"]}
            ],
        },
    ]

    with pytest.raises(ValueError, match="depende de.*que no existe"):
        SpecificationBundle.assemble(contributions, plan_digest="abc123")


def test_deterministic_digest():
    """Mismo input produce mismo digest."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [{"id": "FR-001", "description": "..."}],
        },
    ]

    bundle1 = SpecificationBundle.assemble(contributions, plan_digest="abc123")
    bundle2 = SpecificationBundle.assemble(contributions, plan_digest="abc123")

    assert bundle1.bundle_digest == bundle2.bundle_digest


def test_serialization_roundtrip():
    """Serialización y deserialización preservan el bundle."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [{"id": "FR-001", "description": "..."}],
        },
    ]

    bundle = SpecificationBundle.assemble(contributions, plan_digest="abc123")
    data = bundle.to_dict()
    restored = SpecificationBundle.from_dict(data)

    assert restored.bundle_digest == bundle.bundle_digest
    assert restored.project_id == bundle.project_id
    assert restored.contributions == bundle.contributions


def test_reject_empty_contributions():
    """Rechaza lista vacía de contribuciones."""
    with pytest.raises(ValueError, match="Se requieren al menos una contribución"):
        SpecificationBundle.assemble([], plan_digest="abc123")


def test_reject_empty_plan_digest():
    """Rechaza plan_digest vacío."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [],
        },
    ]

    with pytest.raises(ValueError, match="plan_digest es obligatorio"):
        SpecificationBundle.assemble(contributions, plan_digest="")


def test_reject_empty_contributions():
    """Rechaza lista vacía de contribuciones."""
    with pytest.raises(ValueError, match="Se requieren al menos una contribución"):
        SpecificationBundle.assemble([], plan_digest="abc123")


def test_reject_empty_plan_digest():
    """Rechaza plan_digest vacío."""
    contributions = [
        {
            "project_id": "proj-1",
            "request_id": "req-1",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [],
        },
    ]

    with pytest.raises(ValueError, match="plan_digest es obligatorio"):
        SpecificationBundle.assemble(contributions, plan_digest="")


def _store_bundle():
    contributions = [
        {
            "project_id": "proj-store",
            "request_id": "req-store",
            "route": "A",
            "section": "functional",
            "agent": "agent-1",
            "requirements": [{"id": "FR-STORE-001", "description": "Persist safely"}],
        }
    ]
    return SpecificationBundle.assemble(contributions, plan_digest="store-plan-v1")


def test_bundle_store_idempotency_preserves_original_row(tmp_path):
    """La repetición semántica conserva una fila aunque assembled_at cambie."""
    import sqlite3

    from opc_agents.specification_bundle_store import SpecificationBundleStore

    database = tmp_path / "bundle-idempotency.sqlite3"
    store = SpecificationBundleStore(str(database))
    first = _store_bundle()
    repeated = _store_bundle()

    assert first.bundle_digest == repeated.bundle_digest
    assert first.assembled_at != repeated.assembled_at
    assert store.persist(first) == first.bundle_digest
    assert store.persist(repeated) == first.bundle_digest

    with sqlite3.connect(database) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM specification_bundles"
        ).fetchone()[0]
    assert count == 1


def test_bundle_store_rejects_tampered_payload_on_idempotent_retry(tmp_path):
    """El mismo digest no permite aceptar payload SQLite alterado."""
    import sqlite3

    from opc_agents.specification_bundle_store import (
        SpecificationBundleStore,
        SpecificationBundleStoreError,
    )

    database = tmp_path / "bundle-tamper.sqlite3"
    store = SpecificationBundleStore(str(database))
    bundle = _store_bundle()
    store.persist(bundle)

    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE specification_bundles SET payload_json = ? WHERE bundle_digest = ?",
            ('{"tampered": true}', bundle.bundle_digest),
        )

    with pytest.raises(SpecificationBundleStoreError, match="payload no contiene|contenido no corresponde"):
        store.persist(bundle)
