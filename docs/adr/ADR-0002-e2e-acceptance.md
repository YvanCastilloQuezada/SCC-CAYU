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


## Vigencia y criterio E2E vigente — 2026-12-23

Este ADR conserva el criterio histórico mínimo para validar el scaffold CAYU y la persistencia. No constituye por sí solo el criterio de aceptación de la integración SCC–CAYU.

La aceptación actual de la frontera gobernada se rige por `../../00-RUTA-COMPLETA-E2E-SCC-CAYU.md`, subordinado a `../../00-SCC-CAYU-REFINAL.md`. La E2E integral requiere procesos SCC y CAYU independientes, autorización única para Snapshot/digest exactos, claim autenticado, fencing, envío a tarea nativa, worker real, recibo durable, readback, artefacto verificable y recuperación idempotente.

La lista original de Docker/runtime y smoke test de proveedor se interpreta como baseline del despliegue CAYU de 2026-12-17. No debe usarse para declarar aprobada la integración SCC–CAYU ni para sustituir el expediente E2E vigente. Ninguna fase se declara PASS sin evidencia reproducible asociada al commit probado.
