# Plantilla de especificación — Ruta B: intervención de producto existente

**Estado:** DRAFT  
**Project ID:** [ID]  
**Request ID:** [ID]  
**Route:** B  
**Existing asset/product ID:** [ID]  
**Specification ID / Version:** [ID / semver]

## 1. Identidad y mandato de intervención
- Producto/activo, propietario, versión y estado:
- Problema u oportunidad:
- Usuarios y criticidad:
- Resultado buscado:
- Restricciones y exclusiones:

## 2. Baseline AS-IS (descubrimiento de solo lectura)
| Elemento | Estado observado | Fuente/método | Fecha | Confianza | Evidencia |
|---|---|---|---|---|---|
| Código/repositorios | | | | | |
| Arquitectura/dependencias | | | | | |
| Datos | | | | | |
| Interfaces | | | | | |
| Seguridad | | | | | |
| Pruebas | | | | | |
| Operación/infraestructura | | | | | |

Distinguir siempre OBSERVED, INFERRED, ASSUMED y UNKNOWN. No convertir ausencia de evidencia en prueba de ausencia. No realizar cambios durante baseline salvo autorización separada.

## 3. Evaluación de estado y viabilidad
- Salud técnica y mantenibilidad:
- Deuda y obsolescencia:
- Seguridad/privacidad:
- Integridad y calidad de datos:
- Cobertura/reproducibilidad de pruebas:
- Operación/continuidad:
- Coste y dependencias:
- Riesgos críticos y desconocidos:

## 4. Alternativas de intervención
Comparar cuando sean pertinentes: CONTINUE, RECOVER, MODERNIZE, IMPROVE, TRANSFORM, REPLACE, CLOSE.
| Alternativa | Beneficio | Coste/TCO | Riesgo | Reversibilidad | Impacto usuario | Evidencia |
|---|---|---|---|---|---|---|

## 5. Especificación TO-BE
- Capacidades a mantener:
- Capacidades a modificar:
- Capacidades nuevas:
- Capacidades a retirar:
- Comportamientos que deben permanecer invariantes:
- Requisitos funcionales:
- Requisitos no funcionales:

| ID | Cambio/requisito | AS-IS | TO-BE | Componente | Origen | Aceptación |
|---|---|---|---|---|---|---|

## 6. Análisis de impacto y compatibilidad
- Módulos/archivos/servicios afectados:
- Consumidores y dependencias:
- APIs/eventos/esquemas afectados:
- Compatibilidad hacia atrás:
- Cambios breaking:
- Migraciones y versiones:
- Riesgo de regresión:
- Estrategia de coexistencia:

## 7. Arquitectura objetivo y transición
- Arquitectura AS-IS referenciada:
- Arquitectura TO-BE:
- Brechas:
- Secuencia de transición:
- Datos/migración/reconciliación:
- Despliegue progresivo:
- Rollback y recuperación:
- Observabilidad:

## 8. Pruebas y aceptación
- Pruebas de caracterización del comportamiento actual:
- Regresión:
- Contratos de interfaz:
- Migración/reconciliación:
- Seguridad:
- Rendimiento:
- Recuperación:
- UAT:
- Evidencia y umbrales de salida:

## 9. Unidades de cambio
| Change ID | Requisito/hallazgo | Componente | Cambio esperado | Pruebas | Riesgo | Reversión |
|---|---|---|---|---|---|---|

## 10. Operación y evolución
- Versión aceptada y baseline:
- Runbooks/SLO/SLA:
- Soporte:
- Riesgos residuales:
- Backlog y disparadores de nuevo ciclo:

## 11. Revisión y trazabilidad
- Evidencia baseline → hallazgo:
- Hallazgo → decisión de intervención:
- Requisito → cambio:
- Cambio → prueba:
- Prueba → evidencia:
- Revisor independiente:
- Decisión SCC y digest (cuando exista):
- Snapshot/autorización (cuando corresponda):

**Advertencia:** la plantilla sigue el contrato especializado de Ruta B y su correspondencia con fases canónicas documentada en `ROUTE_B_EXISTING_PRODUCT.md`. No convierte B en Ruta A ni sustituye los gates de SCC.
