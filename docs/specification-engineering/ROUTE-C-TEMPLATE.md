# Plantilla de especificación — Ruta C: encargo híbrido

**Estado:** DRAFT  
**Project ID:** [ID]  
**Request ID:** [ID]  
**Route:** C  
**Specification ID / Version:** [ID / semver]

## 1. Mandato y resultado integrado
- Necesidad y resultado esperado:
- Capacidades nuevas:
- Activos existentes involucrados:
- Usuarios/beneficiarios:
- Restricciones, exclusiones y supuestos:
- Evidencias de origen:

## 2. Partición de workstreams
Debe incluir al menos un workstream NEW y uno EXISTING. SHARED se usa cuando una capacidad/interfaz/dato es compartido y tiene responsables proveedor/consumidor.

| Workstream ID | Kind (NEW/EXISTING/SHARED) | Owner | Provider | Consumer | Scope | Dependencies | Evidence |
|---|---|---|---|---|---|---|---|

La partición y sus IDs deben conservarse a través de la cadena de fases y no pueden cambiar silenciosamente entre versiones.

## 3. Baseline de activos existentes
Por cada workstream EXISTING o SHARED:
- Identidad/versión/propietario:
- Arquitectura y dependencias:
- Datos e interfaces:
- Comportamiento observado:
- Operación, pruebas y seguridad:
- Evidencias y desconocidos:

## 4. Especificación de capacidad nueva
Por cada workstream NEW:
- Problema y usuarios:
- Capacidades/funciones:
- Requisitos funcionales y no funcionales:
- Datos y dominio:
- Arquitectura:
- Pruebas y aceptación:

## 5. Contratos de interacción entre workstreams
| Interface ID | Producer workstream | Consumer workstream | Contract/version | Schema/data | Failure behavior | Compatibility | Test/evidence |
|---|---|---|---|---|---|---|---|

## 6. Requisitos integrados y trazabilidad
| Requirement ID | Workstream ID(s) | Requirement | Origin/evidence | Dependencies | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|

Los requisitos compartidos deben identificar explícitamente a todos los workstreams implicados. No duplicar IDs ni ocultar dependencias cruzadas.

## 7. Factibilidad integrada y decisiones SCC
- Factibilidad técnica/operativa/económica/legal:
- Riesgos de integración:
- Recursos y calendario:
- Coste/TCO y escenarios:
- Decisiones SCC requeridas por workstream:
- Condiciones, exclusiones y límites autorizados:

Una recomendación de agente no es una decisión SCC. Cada decisión debe apuntar al workstream y al expediente/digest exactos.

## 8. Arquitectura integrada y diseño
- Contexto y límites:
- Arquitectura AS-IS:
- Arquitectura TO-BE:
- Componentes nuevos/existentes/compartidos:
- Propiedad de datos:
- Límites de confianza:
- Interfaces y secuencia:
- Observabilidad y operación:

## 9. Seguridad, migración e integración
- Threat model:
- Controles:
- Compatibilidad:
- Migración/reconciliación:
- Rollback:
- Pruebas de contrato, integración, sistema y regresión:
- Riesgos residuales:

## 10. Plan por workstream y dependencias
| Workstream | Deliverable | Tasks/change IDs | Predecessors | Owner/agent | Acceptance | Evidence |
|---|---|---|---|---|---|---|

## 11. Aceptación integrada
- Criterios por workstream:
- Criterios de interfaces compartidas:
- Criterios del producto/resultado integrado:
- Verificación independiente:
- Evidencias y digest:
- Dependencias no resueltas:
- Condiciones de operación:

## 12. Revisión, baseline y autorización
- Revisión multidisciplinaria:
- Hallazgos y resolución:
- SCC decision bindings:
- Design Package / Snapshot ID y digest:
- Autorización por workstream y scope:
- Dispatch intent refs:
- QCID/aceptación posterior:

**Advertencia:** esta plantilla conserva la partición NEW/EXISTING/SHARED y la cadena C1–C12. No permite sustituir decisiones SCC por aprobaciones de workstream emitidas por agentes ni fusionar C con A o B.
