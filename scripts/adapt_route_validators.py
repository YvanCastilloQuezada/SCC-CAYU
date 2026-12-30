#!/usr/bin/env python3
"""
Adaptar los adaptadores de ruta (A, B, C) para aceptar SpecificationContribution objects.

Reutiliza las funciones de normalización de traceability.py.
"""
import re
from pathlib import Path

def adapt_adapter(adapter_file: Path, adapter_name: str):
    """Adaptar un archivo de adaptador para usar normalización."""
    content = adapter_file.read_text()
    
    # 1. Añadir import de las funciones de normalización
    if "from opc_agents.traceability import" not in content:
        # Buscar el último import y añadir después
        import_pattern = r'(from opc_agents\.specification_bundle import SpecificationBundle\n)'
        replacement = r'\1from opc_agents.traceability import _normalize_contribution, _normalize_requirement\n'
        content = re.sub(import_pattern, replacement, content)
    
    # 2. Reemplazar accesos a .get() en el método validate
    # Patrón: c.get("section") -> _normalize_contribution(c).get("section")
    content = re.sub(
        r'c\.get\("section"\)',
        r'_normalize_contribution(c).get("section")',
        content
    )
    
    # Patrón: contribution.get("section", "unknown") -> _normalize_contribution(contribution).get("section", "unknown")
    content = re.sub(
        r'contribution\.get\("section", "unknown"\)',
        r'_normalize_contribution(contribution).get("section", "unknown")',
        content
    )
    
    # Patrón: contribution.get("requirements", []) -> _normalize_contribution(contribution).get("requirements", [])
    content = re.sub(
        r'contribution\.get\("requirements", \[\]\)',
        r'_normalize_contribution(contribution).get("requirements", [])',
        content
    )
    
    # 3. Adaptar método _get_contribution para normalizar antes de buscar
    if 'def _get_contribution(self, bundle: SpecificationBundle, section: str)' in content:
        # Añadir normalización al inicio del método
        pattern = r'(def _get_contribution\(self, bundle: SpecificationBundle, section: str\) -> Optional\[Dict\]:\s*\n\s*"""[^"]*"""\s*\n\s*for c in bundle\.contributions:\s*\n\s*)if c\.get\("section"\) == section:'
        replacement = r'\1normalized = _normalize_contribution(c)\n            if normalized.get("section") == section:'
        content = re.sub(pattern, replacement, content)
        
        # Cambiar el return para devolver el normalized
        content = re.sub(
            r'return c\n\s*return None',
            r'return normalized\n        return None',
            content
        )
    
    # 4. Adaptar _extract_workstreams en RouteCAdapter
    if 'def _extract_workstreams(self, bundle: SpecificationBundle)' in content:
        # Añadir normalización
        pattern = r'(def _extract_workstreams\(self, bundle: SpecificationBundle\) -> Set\[str\]:\s*\n\s*"""[^"]*"""\s*\n\s*workstreams = set\(\)\s*\n\s*for c in bundle\.contributions:\s*\n\s*)ws = c\.get\("workstream"\)'
        replacement = r'\1normalized = _normalize_contribution(c)\n            ws = normalized.get("workstream")'
        content = re.sub(pattern, replacement, content)
    
    adapter_file.write_text(content)
    print(f"✓ {adapter_name} adaptado")

# Adaptar los tres adaptadores
base_path = Path("packages/opc_agents/src/opc_agents")
adapt_adapter(base_path / "route_a_adapter.py", "RouteAAdapter")
adapt_adapter(base_path / "route_b_adapter.py", "RouteBAdapter")
adapt_adapter(base_path / "route_c_adapter.py", "RouteCAdapter")

print("\n✓ Todos los adaptadores adaptados")
