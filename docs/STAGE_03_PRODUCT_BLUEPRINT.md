# Etapa 3 — Anteproyecto de producto

## Propósito y límites

La etapa transforma una oportunidad que superó la preinversión en una definición de producto delimitada y revisable. No sustituye la factibilidad (etapa 4), el plan de negocio (etapa 5), ni autoriza desarrollo, compras, contratos, publicación o gasto.

El expediente define problema, propuesta de valor, segmentos de usuarios, alcance y exclusiones, requisitos verificables, arquitectura conceptual, recorridos principales, restricciones, supuestos, riesgos, preguntas pendientes y referencias de evidencia.

## Puertas de entrada

Se requiere:
- Identificadores de proyecto y solicitud.
- Expediente íntegro de etapa 2 con digest válido.
- Revisión SCC de etapa 2 verificable y decisión APPROVED.
- Recomendación GO y cuatro dictámenes de viabilidad que coincidan exactamente con el expediente aprobado.

El constructor rechaza estados de viabilidad o recomendaciones que contradigan la etapa 2, referencias a otro digest, revisiones obsoletas o aprobaciones condicionadas. No es posible saltarse el gate suministrando valores manuales.

GO y las cuatro viabilidades VALIDATED permiten READY_FOR_SCC_REVIEW. PIVOT produce REVISION_REQUIRED; NO_GO produce BLOCKED. Cualquier viabilidad CONDITIONAL, FAILED o NOT_ASSESSED impide READY_FOR_SCC_REVIEW.

El código valida estructura y estados declarados; no demuestra autenticidad, independencia ni suficiencia de dictámenes o evidencias externas.

## Controles de integridad y trazabilidad

El contrato valida tipos de colecciones y registros anidados; identificadores únicos; requisitos con prioridad, tipo, justificación y criterios de aceptación; relaciones opcionales requisito → segmento de usuario y requisito → referencia de evidencia; relaciones componente → requisitos; dependencias existentes y ausencia de ciclos; ausencia de elementos simultáneamente dentro y fuera del alcance; referencias cruzadas válidas; y digest SHA-256 sobre serialización JSON canónica.

Las referencias de evidencia son localizadores declarados, no verificación de contenido. El digest detecta cambios solo si el valor esperado se conserva externamente; no equivale a firma digital ni almacenamiento inmutable.

## Aprobación SCC separada

La construcción nunca autoaprueba el anteproyecto. El contrato `scc.product_blueprint.review.v1` registra una decisión SCC independiente: ACCEPTED, ACCEPTED_WITH_CONDITIONS, CHANGES_REQUESTED o REJECTED.

La revisión queda ligada al digest exacto del anteproyecto, proyecto y solicitud. La aceptación requiere READY_FOR_SCC_REVIEW. La aceptación condicionada exige condiciones explícitas y el rechazo exige motivo.

`reviewer_ref` debe ser suministrado por el límite de autorización confiable de SCC. Este paquete no autentica usuarios ni concede permisos. La revisión tampoco autoriza fondos: `funding_authorized` permanece false.

## Contratos y código

- `build_product_blueprint()`: construye el anteproyecto.
- `verify_product_blueprint()`: verifica su digest.
- `record_blueprint_review()`: registra la decisión SCC.
- `verify_blueprint_review()`: verifica integridad y vínculo al digest.
- `blueprint_to_dict()` y `blueprint_review_to_dict()`: serialización.

Implementación: `packages/opc_agents/src/opc_agents/product_blueprint.py`

Pruebas: `packages/opc_agents/tests/test_product_blueprint.py`

Desde `packages/opc_agents`:

    PYTHONPATH=src python -m pytest -q

Las pruebas están escritas, pero deben ejecutarse en el entorno objetivo Python 3.14.4 antes de integrar con CAYU.
