#!/usr/bin/env python3
"""Integrate native route validators (A/B/C) into specification coordinator.

Connects the common contract with route-specific validation before acceptance.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "SCC-CAYU"
BRANCH = "feat/integrate-route-validators"
BASE = "feature/opc-agent-catalog-v1"
COORDINATOR = ROOT / "cayu-app/operations/specification_coordinator.py"
TEST_PATH = ROOT / "cayu-app/tests/test_route_validation.py"


def run(cmd: list[str], check: bool = True, cwd: Path | None = None) -> int:
    print("$ " + " ".join(str(c) for c in cmd))
    result = subprocess.run([str(c) for c in cmd], cwd=str(cwd or ROOT))
    if check and result.returncode != 0:
        raise SystemExit("Fallo en: " + " ".join(str(c) for c in cmd))
    return result.returncode


def main() -> int:
    print("== 1/7 Creando rama ==")
    run(["git", "switch", "-C", BRANCH, BASE])

    print("\n== 2/7 Leyendo coordinator ==")
    src = COORDINATOR.read_text()

    if "_validate_bundle_for_route" in src:
        print("[!] Ya está integrado. No se duplica.")
    else:
        # 1. Añadir imports de adaptadores
        import_anchor = "from opc_agents.traceability import TraceabilityBuilder"
        if import_anchor in src and "RouteAAdapter" not in src:
            src = src.replace(
                import_anchor,
                import_anchor + "\nfrom opc_agents.route_a_adapter import RouteAAdapter\nfrom opc_agents.route_b_adapter import RouteBAdapter\nfrom opc_agents.route_c_adapter import RouteCAdapter",
                1,
            )
            print("[OK] Imports de adaptadores añadidos.")

        # 2. Añadir helper de validación después de los imports
        helper_code = """

def _validate_bundle_for_route(bundle: Any, route: str) -> None:
    \"\"\"Validate bundle against route-specific adapter.
    
    Raises SpecificationCoordinationError if validation fails.
    \"\"\"
    if route == "A":
        adapter = RouteAAdapter()
    elif route == "B":
        adapter = RouteBAdapter()
    elif route == "C":
        adapter = RouteCAdapter()
    else:
        raise SpecificationCoordinationError(f"Unknown route: {route}")
    
    result = adapter.validate(bundle)
    if not result.is_valid:
        errors = "; ".join(result.validation_errors)
        raise SpecificationCoordinationError(
            f"Route {route} validation failed: {errors}"
        )

"""
        # Insertar después del último import
        import_end = src.rfind("\nfrom ")
        src = src[:import_end + 1] + helper_code + src[import_end + 1:]
        print("[OK] Helper _validate_bundle_for_route añadido.")

        # 3. Invocar validación después de assemble_specification_bundle
        bundle_anchor = "        bundle = assemble_specification_bundle(contributions)"
        bundle_patch = """        bundle = assemble_specification_bundle(contributions)
        _validate_bundle_for_route(bundle, plan.route)"""
        
        if bundle_anchor not in src:
            raise SystemExit("[!] bundle_anchor no encontrado. Nada modificado.")
        src = src.replace(bundle_anchor, bundle_patch, 1)
        print("[OK] Validación de ruta integrada en execute_specification_plan.")

        COORDINATOR.write_text(src)

    print("\n== 3/7 Escribiendo tests de validación de ruta ==")
    TEST_PATH.write_text('''"""Test: Route-specific validation in execute_specification_plan."""
from __future__ import annotations

import pytest
from opc_agents.specification_bundle import SpecificationBundle
from opc_agents.specification_contribution import (
    SpecificationContribution,
    SpecificationRequirement,
)
from operations.specification_coordinator import _validate_bundle_for_route, SpecificationCoordinationError


def _make_valid_contribution(route: str = "A") -> SpecificationContribution:
    """Create a minimal valid contribution for testing."""
    return SpecificationContribution(
        contract="scc.specification.contribution.v1",
        project_id="proj-001",
        request_id="req-001",
        route=route,
        contributor_agent_id="sdlc.business_analyst",
        contribution_id="contrib-001",
        scope="FR",
        requirements=(
            SpecificationRequirement(
                requirement_id="FR-001",
                statement="Test requirement",
                requirement_type="functional",
                priority="high",
                source_refs=("evidence:001",),
                acceptance_criteria=("AC1",),
                verification_method="unit_test",
            ),
        ),
        evidence_refs=("evidence:001",),
    )


def _make_bundle(route: str = "A") -> SpecificationBundle:
    """Create a minimal bundle for testing."""
    contrib = _make_valid_contribution(route)
    return SpecificationBundle.assemble(
        contributions=[
            {
                "project_id": "proj-001",
                "request_id": "req-001",
                "route": route,
                "section": "FR",
                "requirements": [
                    {"id": "FR-001", "description": "Test", "acceptance_criteria": ["AC1"]},
                ],
            }
        ],
        plan_digest="a" * 64,
    )


def test_route_a_validation_passes():
    """Route A validation passes for a valid bundle."""
    bundle = _make_bundle("A")
    # Should not raise
    _validate_bundle_for_route(bundle, "A")


def test_route_b_validation_passes():
    """Route B validation passes for a valid bundle."""
    bundle = _make_bundle("B")
    # Should not raise
    _validate_bundle_for_route(bundle, "B")


def test_route_c_validation_passes():
    """Route C validation passes for a valid bundle."""
    bundle = _make_bundle("C")
    # Should not raise
    _validate_bundle_for_route(bundle, "C")


def test_unknown_route_raises_error():
    """Unknown route raises SpecificationCoordinationError."""
    bundle = _make_bundle("A")
    with pytest.raises(SpecificationCoordinationError, match="Unknown route"):
        _validate_bundle_for_route(bundle, "X")


def test_route_a_validation_fails_with_missing_sections():
    """Route A validation fails when required sections are missing."""
    # Create bundle with empty contributions (no sections)
    bundle = SpecificationBundle.assemble(
        contributions=[
            {
                "project_id": "proj-001",
                "request_id": "req-001",
                "route": "A",
                "section": "FR",
                "requirements": [],
            }
        ],
        plan_digest="a" * 64,
    )
    # RouteAAdapter expects at least one requirement
    with pytest.raises(SpecificationCoordinationError, match="Route A validation failed"):
        _validate_bundle_for_route(bundle, "A")
''')
    print(f"[OK] {TEST_PATH.relative_to(ROOT)}")

    print("\n== 4/7 Ejecutando tests nuevos ==")
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-xvs",
         "cayu-app/tests/test_route_validation.py"],
        cwd=ROOT,
    )

    print("\n== 5/7 Regresión: coordinator tests ==")
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-q",
         "cayu-app/tests/test_specification_coordinator.py"],
        cwd=ROOT,
    )

    print("\n== 6/7 Regresión: tests de trazabilidad ==")
    run(
        [ROOT / "cayu-app/.venv/bin/python", "-m", "pytest", "-q",
         "cayu-app/tests/test_traceability_in_receipt.py",
         "packages/opc_agents/tests/test_traceability_dataclass.py"],
        cwd=ROOT,
    )

    print("\n== 7/7 Commit y push ==")
    run(["git", "add",
         "cayu-app/operations/specification_coordinator.py",
         "cayu-app/tests/test_route_validation.py",
         "scripts/integrate_route_validators.py"])
    run(["git", "commit", "-m",
         "feat(cayu): integrate native route validators (A/B/C) into coordinator\n\n"
         "- Added _validate_bundle_for_route helper that instantiates the\n"
         "  correct adapter (RouteAAdapter, RouteBAdapter, RouteCAdapter)\n"
         "  based on plan.route and invokes adapter.validate(bundle).\n"
         "- Raises SpecificationCoordinationError with descriptive errors\n"
         "  if route-specific validation fails.\n"
         "- Integrated into execute_specification_plan after bundle assembly.\n"
         "- Added 5 tests covering: validation passes for A/B/C, unknown\n"
         "  route error, and validation failure with missing sections.\n"
         "- Connects common contract with route-specific preconditions\n"
         "  per expediente 70."])
    run(["git", "push", "-u", "origin", BRANCH])
    
    print("\n[LISTO] " + BRANCH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
