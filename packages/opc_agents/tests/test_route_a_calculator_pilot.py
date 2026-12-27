from __future__ import annotations

from opc_agents.project_intake import IntakeStatus, ProjectKind, build_project_intake
from scc_core.design_standard import CRITICAL_CONTROLS, DESIGN_ARTIFACTS, DesignStandardStore
from scc_core.store import SQLiteStore


PROJECT_DESCRIPTION = (
    "Crear una calculadora científica profesional para arquitectos e ingenieros, "
    "con unidades técnicas, cálculo algebraico y trigonométrico, gráficos 2D, "
    "visualización 3D de geometría y superficies, y exportación verificable."
)


def _route_a_evidence(phase: int, review_id: str = "not-used") -> dict:
    evidence = {
        0: {
            "mandate": "Evaluar y desarrollar una nueva herramienta de cálculo técnico.",
            "sponsor": "Product owner del piloto",
            "problem_statement": "Las herramientas generalistas no integran cálculo técnico, unidades, gráficos y geometría 3D en un flujo coherente para AEC.",
            "new_product_case": {
                "product": "Calculadora científica AEC",
                "users": ["arquitectos", "ingenieros civiles", "estructurales", "sanitarios", "eléctricos"],
                "owner": "product-owner",
            },
        },
        1: {
            "research_findings": "Hipótesis a validar: profesionales AEC necesitan cálculo reproducible con unidades y visualización vinculada al resultado.",
            "user_segments": ["arquitectura", "ingeniería civil", "estructuras", "instalaciones"],
            "alternatives": ["calculadora web 2D", "motor de cálculo con gráficos 2D", "motor AEC con gráficos 2D y visor 3D"],
            "research_sources": ["pilot:user-interviews-pending", "pilot:workflow-observation-pending"],
            "sample_size": 1,
            "confidence": 0.35,
            "limitations": "La evidencia de usuarios todavía es exploratoria; no se declara validación de mercado.",
        },
        2: {
            "options": ["MVP 2D", "MVP 2D+3D modular"],
            "constraints": ["navegador moderno", "sin backend obligatorio para cálculo local", "unidades explícitas"],
            "preliminary_cost": 1,
            "preliminary_risk": "medio: precisión numérica y alcance 3D",
            "cost_range": 2,
            "benefit_hypothesis": "Reducir cambios de contexto entre cálculo, conversión de unidades y visualización.",
            "option_comparison": {"criteria": ["precisión", "usabilidad", "rendimiento", "mantenibilidad"], "preferred": "MVP 2D+3D modular"},
        },
        3: {
            "technical_assessment": "Factible como aplicación web modular; motor numérico desacoplado del renderizador 2D/3D.",
            "economic_assessment": "Factibilidad económica pendiente de estimación real de esfuerzo y validación de demanda.",
            "schedule": "Discovery y prototipo; después MVP funcional por módulos.",
            "risk_assessment": "alto en exactitud de unidades y geometría; medio en rendimiento 3D",
            "total_cost_of_ownership": 1,
            "dependencies": ["motor de expresiones", "catálogo dimensional", "renderizador gráfico 2D", "motor WebGL 3D"],
            "sensitivity_analysis": {"3d_optional": "permite degradación a 2D en equipos sin WebGL"},
            "delivery_capacity": 1,
        },
        4: {
            "decision_ref": "PILOT-DECISION-REQUIRED",
            "decision": "CONDITIONAL_GO",
            "rationale": "Autorizar solo prototipo y validación técnica; no comprometer inversión completa sin discovery de usuarios, estimación y prueba de precisión.",
            "decision_criteria": ["precisión reproducible", "trazabilidad de unidades", "rendimiento", "usabilidad AEC"],
            "rejected_options": ["construir un clon monolítico de calculadora generalista"],
            "conditions": ["validar con usuarios AEC", "definir tolerancias numéricas", "demostrar geometría 3D y exportación"],
            "decision_owner": "SCC investment authority",
        },
        5: {
            "requirements": [
                "expresiones científicas con precedencia y funciones trigonométricas",
                "unidades SI y conversiones dimensionalmente válidas",
                "variables, constantes y memoria de cálculo",
                "gráficos 2D de funciones y series",
                "geometría 3D paramétrica básica y superficies",
                "historial reproducible y exportación de resultados",
            ],
            "scope": "Aplicación web local-first para cálculos científicos y visualización técnica AEC.",
            "success_metrics": ["100% de pruebas de unidades críticas", "cero discrepancias sobre casos de referencia aprobados", "interacción 3D fluida en hardware objetivo"],
            "out_of_scope": ["BIM authoring", "FEA estructural", "dimensionamiento normativo certificado", "sustitución de software profesional de ingeniería"],
            "acceptance_criteria": ["resultado y unidad visibles", "gráfico 2D ligado a la expresión", "escena 3D reproducible", "exportación con metadatos"],
            "prioritization": ["motor numérico", "unidades", "gráficos 2D", "geometría 3D", "exportación"],
            "traceability": ["REQ-CALC-001->TEST-CALC-001", "REQ-UNIT-001->TEST-UNIT-001", "REQ-2D-001->TEST-2D-001", "REQ-3D-001->TEST-3D-001"],
        },
        6: {
            "ux": "flujo de entrada, resultado, unidad, historial y panel de visualización",
            "ui": "interfaz adaptable con teclado científico, panel de fórmulas, gráficos y viewport 3D",
            "architecture": "núcleo TypeScript puro; parser/evaluador; motor dimensional; adaptadores 2D y 3D; persistencia local versionada",
            "adr_refs": ["ADR-001-core-numerico", "ADR-002-unidades", "ADR-003-render-2d-3d"],
            "accessibility": "navegación por teclado, contraste y etiquetas semánticas",
            "usability_validation": "validación con tareas AEC pendiente; no se presume completada",
            "architecture_quality_attributes": {"precision": "tolerancias explícitas por operación", "performance": "renderizado desacoplado", "portability": "navegador moderno"},
            "design_system_refs": ["AEC-CALC-DESIGN-SYSTEM-v1"],
        },
        7: {
            "threat_model": "riesgo de expresiones maliciosas, importación de archivos y contenido WebGL externo",
            "integration_contracts": ["calculation-result.v1", "quantity-unit.v1", "plot-series.v1", "scene-model.v1"],
            "test_strategy": "tests unitarios de parser/unidades, propiedades numéricas, pruebas de referencia, integración de gráficos y smoke WebGL",
            "data_classification": "datos locales de proyecto; no requiere datos personales",
            "security_controls": ["no eval dinámico", "validación de importaciones", "límites de complejidad", "CSP"],
            "privacy_assessment": "procesamiento local por defecto",
            "failure_modes": ["unidad incompatible", "overflow", "expresión inválida", "WebGL no disponible"],
            "observability": "errores de cálculo reproducibles, tiempos de render y diagnósticos de compatibilidad",
        },
        8: {"review_id": review_id},
        9: {
            "technical_specification": "MVP modular de calculadora AEC; interfaces versionadas entre cálculo, unidades, plot 2D y escena 3D.",
            "implementation_plan": "entregas verticales: motor y unidades; gráficos 2D; geometría 3D; exportación y endurecimiento.",
            "baseline_acceptance_criteria": ["casos de referencia aprobados", "pruebas dimensionales", "pruebas 2D", "pruebas 3D", "documentación reproducible"],
            "release_strategy": "prototipo interno y piloto controlado",
            "rollback_strategy": "versiones inmutables de artefactos y reversión de release",
            "resource_baseline": {"implementation_streams": 4, "runtime": "browser"},
            "change_control": "cambios de alcance requieren revisión SCC y nueva baseline",
        },
    }[phase]
    evidence["evidence_refs"] = [f"pilot:calculator:phase:{phase}"]
    return evidence


def test_route_a_real_project_pilot_architect_engineering_calculator(tmp_path):
    """Exercise actual Route A intake and SCC design-baseline stores with an AEC product case."""
    database = tmp_path / "scc-route-a-calculator.sqlite3"
    project = SQLiteStore(database).create_project(PROJECT_DESCRIPTION)
    intake = build_project_intake({
        "project_id": project.project_id,
        "request_id": "REQ-AEC-CALCULATOR-001",
        "project_kind": "NEW",
        "description": PROJECT_DESCRIPTION,
    })

    assert intake.status is IntakeStatus.ROUTE_SELECTED
    assert intake.project_kind is ProjectKind.NEW
    assert intake.lifecycle_route == "A"
    assert len(intake.lifecycle_phases) == 12
    assert intake.execution_preconditions == (
        "INVESTMENT_DECISION_RECORDED",
        "DESIGN_REVIEW_APPROVED_NO_BLOCKING_FINDINGS",
        "ELEVEN_ARTIFACT_DESIGN_PACKAGE_FROZEN",
        "IMPLEMENTATION_BASELINE_SNAPSHOT_DIGEST_VERIFIED",
        "EXACT_SCC_AUTHORIZATION_ACTIVE",
    )

    store = DesignStandardStore(database)
    for phase in range(8):
        store.record_phase(
            project_id=project.project_id, route="A", phase=phase, status="READY",
            evidence=_route_a_evidence(phase), recorded_by="route-a-pilot-owner",
        )

    for artifact_type in DESIGN_ARTIFACTS:
        artifact_id = store.record_artifact(
            project_id=project.project_id,
            artifact_type=artifact_type,
            content={
                "product": "Calculadora científica AEC",
                "artifact_type": artifact_type,
                "scope": ["scientific-calculation", "units", "2d-graphics", "3d-geometry"],
                "status": "pilot-design-evidence",
            },
            owner_id="route-a-pilot-owner",
            evidence_refs=[f"pilot:calculator:artifact:{artifact_type.lower()}"],
        )
        store.review_artifact(
            artifact_id=artifact_id, reviewer_id=f"reviewer:{artifact_type.lower()}",
            decision="REVIEWED", rationale="Revisión de integridad y cobertura del artefacto piloto.",
        )

    for control in CRITICAL_CONTROLS:
        store.record_control(
            project_id=project.project_id, control_key=control, status="PASS",
            rationale=f"Control de diseño registrado para el piloto: {control}.",
            evidence_refs=[f"pilot:calculator:control:{control.lower()}"],
            reviewer_id=f"control-reviewer:{control.lower()}",
        )

    review_id = store.record_formal_review(
        project_id=project.project_id, route="A", decision="APPROVED",
        reviewer_id="independent-formal-reviewer", findings=[], conditions=[],
    )
    store.record_phase(
        project_id=project.project_id, route="A", phase=8, status="READY",
        evidence=_route_a_evidence(8, review_id), recorded_by="route-a-pilot-owner",
    )
    store.record_phase(
        project_id=project.project_id, route="A", phase=9, status="READY",
        evidence=_route_a_evidence(9), recorded_by="route-a-pilot-owner",
    )

    snapshot = store.freeze_baseline(
        project_id=project.project_id, route="A", created_by="route-a-pilot-owner",
    )
    recovered = DesignStandardStore(database).get_snapshot(
        snapshot_id=snapshot.snapshot_id, project_id=project.project_id,
    )

    assert recovered == snapshot
    assert recovered.route == "A"
    assert recovered.status == "FROZEN"
    assert len(recovered.digest) == 64
