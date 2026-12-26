# ADR-0002 - Aceptacion E2E minima

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Contexto:** el bootstrap verde no prueba una inferencia real

## Criterio de aceptacion

Una ejecucion E2E se considera valida solo si existen evidencias de:

1. Estructura de la app generada y consistencia de dependencias.
2. cayu inspect / cayu check / pytest / cayu eval run en verde.
3. Proveedor configurado y **smoke test de inferencia real**.
4. Reinicio / persistencia (data/cayu.db sobrevive).
5. Aislamiento de red y runtime Docker (pospuesto hasta conocer requisitos).

Nunca se reporta una etapa como pasada si su evidencia no existe.
