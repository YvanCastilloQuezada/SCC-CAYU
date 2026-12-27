# Route A A12 — verificación y aceptación gobernada

**Estado:** implementación inicial en validación CI; no declarar cierre E2E hasta completar las pruebas de integración y recuperación.
**Fecha:** 2026-12-27

## Alcance

`accept_route_a_execution()` coordina exclusivamente el cierre A12 de una ejecución CAYU ya terminada. No crea autorizaciones, no genera Snapshots y no vuelve a despachar tareas.

## Secuencia ejecutada

1. `DesignStandardStore.verify_execution()` valida la autorización SCC activa, el Snapshot y digest exactos, el intent CAYU `SUCCEEDED`, la prueba durable de reconciliación y el QCID independiente `PASS`.
2. La verificación existente se reutiliza únicamente cuando Snapshot, digest, autorización, intent, evidencia y verificador coinciden exactamente. Un replay con datos distintos se rechaza.
3. `DesignStandardStore.accept()` registra la decisión SCC `ACCEPTED`, vinculada al identificador de verificación, autorización, intent y QCID. El aceptante debe ser distinto del verificador de ejecución.
4. `DesignStandardStore.record_phase(route='A', phase=11, status='READY')` registra la evidencia de A12 sobre el mismo Snapshot y `acceptance_id`.
5. `SQLiteRouteALedger.accept(... phase_id='A12')` registra el digest de la decisión A12 después de exigir A11 aceptada.

## Recuperación e invariantes

- Cada paso durable puede repetirse sin crear una autorización ni un dispatch nuevo.
- La verificación se reutiliza solo con identidad y evidencia idénticas.
- La aceptación conserva la semántica idempotente existente de `DesignStandardStore.accept()`.
- El ledger canónico Route A no permite reemplazar una fase aceptada con otro digest o decisor.
- La secuencia no transforma un resultado CAYU exitoso en aceptación automática: QCID y aceptación SCC siguen siendo controles separados.
- El orden de persistencia permite reanudar después de un fallo entre verificación, aceptación, registro DesignStandard y ledger canónico.

## Correspondencia de índices

`DesignStandardStore` usa índices base cero: `phase=10` corresponde a la fase canónica A11 (autorización) y `phase=11` corresponde a A12 (verificación/aceptación). `SQLiteRouteALedger` usa IDs explícitos `A1` a `A12`.

## Validación pendiente

- CI de la rama con pruebas de unidad y gobernanza (último commit aún en ejecución al momento de esta actualización).
- Prueba de integración contra registros reales de autorización, intent CAYU, reconciliación durable y QCID.
- Pruebas de reinicio en cada frontera durable de A12. Se añadieron pruebas de recuperación del coordinador después de los pasos de verificación, aceptación y registro de fase; además, `verify_execution()` se prueba reabriendo SQLite y comprobando que la verificación queda persistida y se reutiliza sin duplicarse.
- E2E completa de Ruta A y posterior validación de rutas B y C, conforme a la secuencia de trabajo vigente.

Una prueba con `FakeDesignStandardStore` cubre la coordinación y replay del ledger; no sustituye la prueba de integración con la evidencia real de ejecución.