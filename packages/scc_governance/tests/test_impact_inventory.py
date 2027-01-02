from __future__ import annotations

import pytest

from scc_core.errors import NotFoundError, ValidationError
from scc_core.impact_inventory import (
    IMPACT_INVENTORY_CONTRACT,
    get_approved_impact_inventory,
    validate_impact_inventory,
)
from scc_core.project_director import ProjectDirectorStore
from scc_core.store import SQLiteStore


def inventory():
    return {
        "contract": IMPACT_INVENTORY_CONTRACT,
        "version": 1,
        "assets": [
            {
                "asset_id": "service-api",
                "asset_type": "service",
                "version": "3.2.1",
                "criticality": "HIGH",
                "dependency_asset_ids": ["database-main"],
                "owner_ref": "team:platform",
                "evidence_refs": ["artifact://api/manifest"],
            },
            {
                "asset_id": "database-main",
                "asset_type": "database",
                "version": "15",
                "criticality": "CRITICAL",
                "dependency_asset_ids": [],
                "owner_ref": "team:data",
                "evidence_refs": ["artifact://data/schema"],
            },
        ],
    }


def setup(tmp_path, content=None):
    database = tmp_path / "scc.sqlite3"
    core = SQLiteStore(database)
    project = core.create_project("P3 inventory project")
    director = ProjectDirectorStore(database)
    baseline = director.create_baseline_revision(
        project_id=project.project_id,
        content={"goal": "Assess impact", "impact_inventory": inventory() if content is None else content},
        created_by="author",
    )
    return project, director, baseline


def test_resolves_inventory_only_from_exact_approved_baseline(tmp_path):
    project, director, baseline = setup(tmp_path)
    with pytest.raises(NotFoundError):
        get_approved_impact_inventory(
            director, project_id=project.project_id, baseline_id=baseline.baseline_id,
        )
    approved = director.approve_baseline_revision(
        project_id=project.project_id, baseline_id=baseline.baseline_id, approved_by="owner",
    )
    result = get_approved_impact_inventory(
        director, project_id=project.project_id, baseline_id=baseline.baseline_id,
    )
    assert result.project_id == project.project_id
    assert result.baseline_id == approved.baseline_id
    assert result.baseline_revision == approved.revision
    assert result.baseline_digest_sha256 == approved.content_digest
    assert result.approval_ref == approved.approval_ref
    assert [asset["asset_id"] for asset in result.assets] == ["service-api", "database-main"]


def test_rejects_baseline_from_another_project(tmp_path):
    project, director, baseline = setup(tmp_path)
    director.approve_baseline_revision(
        project_id=project.project_id, baseline_id=baseline.baseline_id, approved_by="owner",
    )
    other = SQLiteStore(tmp_path / "scc.sqlite3").create_project("Other project")
    with pytest.raises(NotFoundError):
        get_approved_impact_inventory(
            director, project_id=other.project_id, baseline_id=baseline.baseline_id,
        )


@pytest.mark.parametrize("mutation", [
    lambda value: value.update(version=2),
    lambda value: value["assets"][0].update(criticality="UNKNOWN"),
    lambda value: value["assets"][0].update(dependency_asset_ids=["missing"]),
    lambda value: value["assets"][0].update(owner_ref=""),
    lambda value: value["assets"].append(dict(value["assets"][0])),
])
def test_rejects_invalid_inventory_contract(mutation):
    value = inventory()
    mutation(value)
    with pytest.raises(ValidationError):
        validate_impact_inventory(value)


def test_rejects_missing_inventory():
    with pytest.raises(ValidationError):
        validate_impact_inventory(None)
