#!/usr/bin/env python3
"""Adapt TraceabilityBuilder to accept both dicts and SpecificationContribution objects.

Modifies packages/opc_agents/src/opc_agents/traceability.py to:
1. Add _normalize_contribution helper that handles both types
2. Add _normalize_requirement helper that maps field names
3. Update from_bundle to use the helpers

Idempotent: skips if already adapted.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "SCC-CAYU"
BRANCH = "feat/traceability-dataclass-support"
BASE = "feature/opc-agent-catalog-v1"
TRACEABILITY = ROOT / "packages/opc_agents/src/opc_agents/traceability.py"
TEST_PATH = ROOT / "packages/opc_agents/tests/test_traceability_dataclass.py"


def run(cmd: list[str], check: bool = True, cwd: Path | None = None) -> int:
    print("$ " + " ".join(str(c) for c in cmd))
    result = subprocess.run([str(c) for c in cmd], cwd=str(cwd or ROOT))
    if check and result.returncode != 0:
        raise SystemExit("Fallo en: " + " ".join(str(c) for c in cmd))
    return result.returncode


def main() -> int:
    print("== 1/6 Creando rama ==")
    run(["git", "switch", "-C", BRANCH, BASE])

    print("\n== 2/6 Patching traceability.py ==")
    src = TRACEABILITY.read_text()

    if "_normalize_contribution" in src:
        print("[!] Ya está adaptado. No se duplica.")
    else:
        # Add helpers after the imports
        helpers = """

def _normalize_requirement(req) -> dict:
    \"\"\"Normalize a requirement dict or SpecificationRequirement to a common dict.\"\"\"
    if isinstance(req, dict):
        return {
            "id": req.get("id", ""),
            "description": req.get("description", ""),
            "acceptance_criteria": req.get("acceptance_criteria", []),
        }
    # SpecificationRequirement dataclass
    return {
        "id": getattr(req, "requirement_id", ""),
        "description": getattr(req, "statement", ""),
        "acceptance_criteria": list(getattr(req, "acceptance_criteria", ())),
    }


def _normalize_contribution(contribution) -> dict:
    \"\"\"Normalize a contribution dict or SpecificationContribution to a common dict.\"\"\"
    if isinstance(contribution, dict):
        return contribution
    # SpecificationContribution dataclass: map scope -> section
    return {
        "section": getattr(contribution, "scope", "unknown"),
        "requirements": [
            _normalize_requirement(req)
            for req in getattr(contribution, "requirements", ())
        ],
    }

"""
        # Insert after the last import line
        import_end = src.rfind("\nfrom ")
        if import_end == -1:
            import_end = src.find("\nclass ")
        src = src[:import_end + 1] + helpers + src[import_end + 1:]

        # Update from_bundle to use the helpers
        old_loop = """        for contribution in bundle.contributions:
            section = contribution.get("section", "unknown")
            for req in contribution.get("requirements", []):
                if isinstance(req, dict) and "id" in req:
                    traces.append(RequirementTrace(
                        requirement_id=req["id"],
                        section=section,
                        description=req.get("description", ""),
                        acceptance_criteria=req.get("acceptance_criteria", []),
                        status="PENDING",
                    ))"""

        new_loop = """        for contribution in bundle.contributions:
            normalized = _normalize_contribution(contribution)
            section = normalized.get("section", "unknown")
            for req in normalized.get("requirements", []):
                normalized_req = _normalize_requirement(req)
                if normalized_req.get("id"):
                    traces.append(RequirementTrace(
                        requirement_id=normalized_req["id"],
                        section=section,
                        description=normalized_req.get("description", ""),
                        acceptance_criteria=normalized_req.get("acceptance_criteria", []),
                        status="PENDING",
                    ))"""

        if old_loop not in src:
            raise SystemExit("[!] old_loop no encontrado. Nada modificado.")
        src = src.replace(old_loop, new_loop, 1)
        TRACEABILITY.write_text(src)
        print("[OK] traceability.py adaptado para aceptar dicts y dataclasses.")

    print("\n== 3/6 Escribiendo test para dataclass ==")
    TEST_PATH.write_text('''"""Test: TraceabilityBuilder acepta SpecificationContribution dataclass."""
from __future__ import annotations

from opc_agents.specification_contribution import (
    SpecificationContribution,
    SpecificationRequirement,
)
from opc_agents.traceability import TraceabilityBuilder, _normalize_contribution


def _make_dataclass_contribution():
    """Construye una SpecificationContribution válida."""
    return SpecificationContribution(
        contract="scc.specification.contribution.v1",
        project_id="proj-001",
        request_id="req-001",
        route="A",
        contributor_agent_id="sdlc.business_analyst",
        contribution_id="contrib-001",
        scope="FR",
        requirements=(
            SpecificationRequirement(
                requirement_id="FR-001",
                statement="First requirement",
                requirement_type="functional",
                priority="high",
                source_refs=("evidence:001",),
                acceptance_criteria=("AC1", "AC2"),
                verification_method="unit_test",
            ),
            SpecificationRequirement(
                requirement_id="FR-002",
                statement="Second requirement",
                requirement_type="functional",
                priority="medium",
                source_refs=("evidence:001",),
                acceptance_criteria=("AC3",),
                verification_method="integration_test",
            ),
        ),
        evidence_refs=("evidence:001",),
    )


def test_normalize_contribution_from_dataclass():
    """_normalize_contribution convierte dataclass a dict con campos normalizados."""
    contrib = _make_dataclass_contribution()
    normalized = _normalize_contribution(contrib)
    assert normalized["section"] == "FR"
    assert len(normalized["requirements"]) == 2
    assert normalized["requirements"][0]["id"] == "FR-001"
    assert normalized["requirements"][0]["description"] == "First requirement"
    assert normalized["requirements"][0]["acceptance_criteria"] == ["AC1", "AC2"]


def test_normalize_contribution_from_dict():
    """_normalize_contribution pasa dicts sin modificar."""
    contrib_dict = {
        "section": "FR",
        "requirements": [
            {"id": "FR-001", "description": "First", "acceptance_criteria": ["AC1"]},
        ],
    }
    normalized = _normalize_contribution(contrib_dict)
    assert normalized == contrib_dict


def test_traceability_builder_from_dataclass_bundle():
    """TraceabilityBuilder.from_bundle acepta SpecificationBundle con dataclass contributions."""
    from opc_agents.specification_bundle import SpecificationBundle

    contrib = _make_dataclass_contribution()
    # SpecificationBundle real (no assemble, que requiere dicts)
    bundle = SpecificationBundle(
        project_id="proj-001",
        request_id="req-001",
        route="A",
        contributions=(contrib,),
        requirement_ids=("FR-001", "FR-002"),
        digest_sha256="a" * 64,
    )
    traceability = TraceabilityBuilder.from_bundle(bundle)
    assert traceability.bundle_digest == "a" * 64
    assert len(traceability.traces) == 2
    assert traceability.traces[0].requirement_id == "FR-001"
    assert traceability.traces[0].section == "FR"
    assert traceability.traces[0].description == "First requirement"
    assert traceability.traces[0].acceptance_criteria == ["AC1", "AC2"]
''')
    print(f"[OK] {TEST_PATH.relative_to(ROOT)}")

    print("\n== 4/6 Ejecutando tests nuevos ==")
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-xvs",
         "packages/opc_agents/tests/test_traceability_dataclass.py"],
        cwd=ROOT,
    )

    print("\n== 5/6 Regresión: tests existentes de traceability ==")
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-q",
         "packages/opc_agents/tests/test_traceability.py"],
        cwd=ROOT,
    )

    print("\n== 6/6 Commit y push ==")
    run(["git", "add",
         "packages/opc_agents/src/opc_agents/traceability.py",
         "packages/opc_agents/tests/test_traceability_dataclass.py",
         "scripts/fix_traceability_dataclass.py"])
    run(["git", "commit", "-m",
         "feat(opc_agents): adapt TraceabilityBuilder to accept dataclass contributions\n\n"
         "- Added _normalize_contribution and _normalize_requirement helpers\n"
         "  that handle both dict and SpecificationContribution/SpecificationRequirement\n"
         "  objects, mapping scope->section and requirement_id->id.\n"
         "- from_bundle now works with SpecificationBundle containing real\n"
         "  SpecificationContribution dataclass objects (production flow).\n"
         "- Added test_traceability_dataclass.py with 3 tests covering:\n"
         "  dataclass normalization, dict passthrough, and end-to-end bundle.\n"
         "- Existing dict-based tests in test_traceability.py still pass.\n"
         "- Does NOT re-integrate into coordinator yet (separate increment)."])
    run(["git", "push", "-u", "origin", BRANCH])
    print("\n[LISTO] " + BRANCH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
