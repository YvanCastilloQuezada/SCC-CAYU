# Etapa 2 — Preinversión

## Propósito

Decidir si una oportunidad merece pasar a la definición formal del producto y a la inversión posterior. La etapa reúne la evaluación del comité, cuatro dictámenes de viabilidad y un expediente de evidencia trazable. El comité recomienda; SCC decide; el propietario humano conserva la decisión de inversión.

## Entradas obligatorias

- Proyecto y solicitud identificados.
- Idea, problema, cliente objetivo y propuesta de valor preliminar.
- Resultado íntegro del comité de oportunidad, con contrato conocido y digest SHA-256 válido.
- Dictámenes comercial, técnico, legal y financiero.
- Evidencias referenciadas por identificador y fuente.
- Alternativas y preguntas críticas pendientes.

El resultado del comité debe coincidir en project_id y request_id. Un resultado manipulado, incompleto o de otro proyecto se rechaza.

## Clasificación de evidencia

Cada registro contiene claim, tipo, fuente, fecha, estado de verificación y limitaciones.

Tipos: PRIMARY, SECONDARY, ESTIMATE, ASSUMPTION.

Estados: VERIFIED, DECLARED_UNVERIFIED, NOT_VERIFIABLE.

Una suposición no puede marcarse VERIFIED. Los dictámenes VALIDATED requieren referencias de evidencia existentes. Las referencias son localizadores; el contrato no abre ni verifica automáticamente las fuentes. La verificación externa debe ser realizada por un proceso autorizado y conservar sus pruebas.

## Cuatro dimensiones obligatorias

- Comercial
- Técnica
- Legal
- Financiera

Cada dictamen registra método, hallazgos, riesgos, supuestos y evidencias vinculadas. No se permite omitir dimensiones ni apuntar a evidencia inexistente.

## Regla de gate

- NO_GO del comité o una dimensión FAILED: NOT_VIABLE / NO_GO.
- PIVOT, estados CONDITIONAL o NOT_ASSESSED, evidencia no verificada, preguntas pendientes o incógnitas críticas: CONDITIONAL / PIVOT.
- Solo GO del comité, cuatro dimensiones VALIDATED, evidencia declarada como verificada y ausencia de condiciones: READY_FOR_SCC_DECISION / GO.

El contrato no convierte la recomendación en autorización. El expediente requiere revisión separada de SCC. La aprobación se liga al digest exacto; el revisor debe ser autenticado y autorizado por el límite de confianza de SCC. Este paquete no autentica identidades.

La aprobación de etapa 2 no autoriza desembolsos, contratos, compras ni efectos externos. `funding_authorized` siempre es false.

## Contratos

- `build_preinvestment_dossier()`
- `verify_preinvestment_dossier()`
- `record_preinvestment_review()`
- `verify_preinvestment_review()`
- `committee_digest_is_valid()`

Código: `packages/opc_agents/src/opc_agents/preinvestment.py`

Pruebas: `packages/opc_agents/tests/test_preinvestment.py`

Ejecutar desde `packages/opc_agents`:

    PYTHONPATH=src python -m pytest -q

Las pruebas están escritas, pero no se han ejecutado en el entorno Python 3.14.4. La etapa todavía debe conectarse como gate obligatorio de entrada a etapa 3 y al flujo de aprobación de SCC.


## Mandatory entry gate from Stage 1

Stage 2 cannot be constructed from a committee result alone. It requires:
- the valid Stage 1 preliminary-study dossier;
- the valid SCC review bound to that exact dossier digest;
- matching project and request identifiers;
- Stage 1 status `READY_FOR_SCC_REVIEW` and gate `RECOMMEND_STAGE_2`;
- the exact review decision `APPROVED` (conditional approval does not advance the lifecycle).

The Stage 2 dossier retains both Stage 1 dossier and review digests for traceability. This package validates contract integrity; SCC must still authenticate the reviewer and persist the authoritative review record.
