# Etapa 4 — Factibilidad

## Propósito

La etapa 4 evalúa si el anteproyecto de producto (etapa 3) puede ejecutarse bajo condiciones comerciales, técnicas, legales, financieras y operativas demostrables. No repite el anteproyecto ni sustituye el plan de negocio de la etapa 5.

## Entrada y trazabilidad

El expediente requiere el objeto íntegro del anteproyecto de etapa 3 y su revisión SCC verificable. La revisión de etapa 3 debe ser ACCEPTED (no basta ACCEPTED_WITH_CONDITIONS). El constructor comprueba ambos digests, la decisión y la coincidencia de proyecto/solicitud; así se impide evaluar factibilidad contra una versión modificada o aún no aceptada del producto. El digest vincula la factibilidad con esa versión, pero no demuestra autenticidad de las fuentes.

Se comparan una o más alternativas. Cada alternativa registra descripción, costo estimado, moneda, duración, ventajas y desventajas. Una alternativa debe identificarse expresamente como seleccionada.

## Cinco dimensiones obligatorias

El contrato exige exactamente cinco dictámenes independientes:
- Comercial
- Técnica
- Legal
- Financiera
- Operativa

Cada dimensión contiene estado, método de evaluación, hallazgos, supuestos, riesgos, mitigaciones y referencias de evidencia. Los hallazgos tienen identificador y severidad. Un hallazgo CRITICAL bloquea la factibilidad aunque el estado de la dimensión se haya declarado VALIDATED.

## Escenarios y sensibilidad

El expediente admite indicadores financieros con valor, unidad e interpretación, y análisis de sensibilidad con variable, escenario downside, baseline y upside. El contrato comprueba consistencia numérica y orden de los escenarios; no calcula VAN, TIR, payback ni valida modelos financieros. Esos valores deben proceder de un análisis financiero reproducible y quedar sustentados por sus fuentes.

## Regla de salida

- FAILED en cualquier dimensión o un hallazgo CRITICAL: NOT_FEASIBLE.
- CONDITIONAL, NOT_ASSESSED o cualquier otra condición pendiente: CONDITIONAL.
- Las cinco dimensiones VALIDATED y sin hallazgos CRITICAL: FEASIBLE_FOR_SCC_REVIEW.

FEASIBLE_FOR_SCC_REVIEW no equivale a aprobación de inversión. SCC debe evaluar el expediente y decidir el siguiente gate. El contrato `scc.feasibility.review.v1` registra ACCEPTED, ACCEPTED_WITH_CONDITIONS, CHANGES_REQUESTED o REJECTED, vinculado al digest exacto. La aceptación exige FEASIBLE_FOR_SCC_REVIEW; la aceptación condicionada exige condiciones y el rechazo exige motivo. El contrato mantiene `human_decision_required=true` y `funding_authorized=false`.

## Límites

El código valida estructura, consistencia interna, referencias declaradas y digest. No verifica evidencia externa, no certifica cumplimiento legal, no garantiza demanda, no audita proveedores y no sustituye evaluación profesional. Las referencias son localizadores, no pruebas verificadas.

## Implementación

- Módulo: `packages/opc_agents/src/opc_agents/feasibility.py`
- Pruebas: `packages/opc_agents/tests/test_feasibility.py`
- Constructor: `build_feasibility_dossier()`
- Verificación: `verify_feasibility_dossier()`
- Revisión SCC: `record_feasibility_review()` y `verify_feasibility_review()`

Desde `packages/opc_agents`:

    PYTHONPATH=src python -m pytest -q

Las pruebas están escritas; no se han ejecutado en el entorno objetivo. La etapa aún no está integrada con el runtime CAYU.
