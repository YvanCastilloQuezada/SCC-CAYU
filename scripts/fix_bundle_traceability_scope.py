#!/usr/bin/env python3
"""
Corregir el NameError: bundle_traceability_dict no estaba definido en _bundle_payload.
Construirlo dentro de _bundle_payload usando TraceabilityBuilder.from_bundle(bundle).
"""
from pathlib import Path

coordinator = Path("cayu-app/operations/specification_coordinator.py")
src = coordinator.read_text()

# 1. Asegurar que TraceabilityBuilder esté importado
if "from opc_agents.traceability import TraceabilityBuilder" not in src:
    # Añadir después del último import
    src = src.replace(
        "from opc_agents.traceability import _normalize_contribution",
        "from opc_agents.traceability import _normalize_contribution, TraceabilityBuilder"
    )

# 2. Insertar la construcción de bundle_traceability_dict dentro de _bundle_payload
# Justo antes del return del dict
anchor = '''    design_artifact = build_requirements_artifact_payload(
        bundle, analysis, tuple(typed_verification_cases)
    )
    design_artifact_request = design_artifact.api_body(bundle.project_id)
    return {'''

patch = '''    design_artifact = build_requirements_artifact_payload(
        bundle, analysis, tuple(typed_verification_cases)
    )
    design_artifact_request = design_artifact.api_body(bundle.project_id)

    # Construir bundle_traceability_dict en este scope (era NameError)
    bundle_traceability = TraceabilityBuilder.from_bundle(bundle)
    bundle_traceability_dict = {
        "contract": "scc.specification.bundle-traceability.v1",
        "bundle_digest": bundle_traceability.bundle_digest,
        "project_id": bundle_traceability.project_id,
        "request_id": bundle_traceability.request_id,
        "route": bundle_traceability.route,
        "trace_count": len(bundle_traceability.traces),
        "fully_traced": bundle_traceability.is_fully_traced(),
        "status_summary": bundle_traceability.get_status_summary(),
        "traceability_digest": bundle_traceability.traceability_digest,
        "incomplete_requirement_ids": [
            t.requirement_id for t in bundle_traceability.get_incomplete_traces()
        ],
    }

    return {'''

if anchor in src:
    src = src.replace(anchor, patch, 1)
    coordinator.write_text(src)
    print("✓ _bundle_payload corregido: bundle_traceability_dict ahora se construye en su scope")
else:
    print("⚠ Ancla no encontrada. Verificar manualmente.")
