# Etapa 1 — Estudios preliminares

## Propósito

Convertir la idea de la etapa 0 en un expediente inicial de descubrimiento. La etapa investiga el problema, el contexto, los usuarios, las alternativas existentes, las hipótesis, las restricciones, los riesgos y las incógnitas que deben resolverse antes de la preinversión.

No equivale a una validación de mercado representativa, una factibilidad, una certificación legal, una decisión de inversión ni una autorización de gasto.

## Entradas

- Identificadores de proyecto y solicitud.
- Idea de origen y definición preliminar del problema.
- Contexto del sector, territorio o entorno de uso.
- Usuarios objetivo y alternativas actuales.
- Hipótesis explícitas que se puedan contrastar.
- Hallazgos con método, análisis y referencias de evidencia.
- Restricciones, riesgos, incógnitas críticas y siguientes pasos.

## Evidencia y trazabilidad

Cada evidencia registra identificador, afirmación respaldada, referencia de fuente, fecha ISO, tipo, estado de verificación y limitaciones.

Tipos: PRIMARY, SECONDARY, ESTIMATE, ASSUMPTION.
Estados: VERIFIED, DECLARED_UNVERIFIED, NOT_VERIFIABLE.

El contrato no abre ni verifica las fuentes. El estado VERIFIED solo debe ser emitido por un proceso autorizado de SCC que conserve la prueba de verificación. Una suposición no puede marcarse VERIFIED. Las referencias son localizadores, no pruebas criptográficas de autenticidad.

Los hallazgos SUPPORTED deben enlazar evidencia existente. Los hallazgos UNKNOWN o PARTIALLY_SUPPORTED mantienen el expediente en CONDITIONAL. Un hallazgo UNSUPPORTED bloquea la etapa.

## Gate de salida

- READY_FOR_SCC_REVIEW: hallazgos soportados, evidencia verificada y sin incógnitas críticas. Se puede recomendar pasar a etapa 2, sujeto a decisión SCC.
- CONDITIONAL: evidencia no verificada, hallazgos parciales/desconocidos o incógnitas críticas.
- BLOCKED: al menos un hallazgo clave declarado UNSUPPORTED.

La revisión SCC se registra separadamente y queda vinculada al digest exacto del expediente. La aprobación no autoriza inversión, desembolsos, compras, contratos ni efectos externos. El propietario humano conserva las decisiones críticas.

## Contratos

- `build_preliminary_study()`
- `verify_preliminary_study()`
- `record_preliminary_study_review()`
- `verify_preliminary_study_review()`

Código: `packages/opc_agents/src/opc_agents/preliminary_study.py`
Pruebas: `packages/opc_agents/tests/test_preliminary_study.py`

La identidad/autorización de `reviewer_ref` debe ser resuelta por SCC. Este paquete no autentica usuarios. SHA-256 detecta cambios solo si el digest esperado se conserva independientemente; no es firma digital ni almacenamiento inmutable.
