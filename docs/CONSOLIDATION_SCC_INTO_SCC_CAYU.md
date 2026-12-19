# Consolidación de SCC dentro de SCC-CAYU

## Decisión

Este repositorio es el único repositorio canónico del sistema. CAYU 0.28.0 conserva la ejecución operativa; el dominio SCC se incorpora aquí como núcleo de gobernanza interno, sin mantener SCC como servicio o repositorio requerido en producción.

La consolidación no elimina las responsabilidades de SCC. Elimina la separación artificial de repositorios y despliegues.

## Arquitectura objetivo

- `cayu-app/`: aplicación y runtime operativo CAYU 0.28.0.
- `packages/opc_agents/`: agentes y workflows operativos gobernados.
- `packages/scc_governance/`: núcleo SCC: autoridad, identidad, políticas, autorizaciones, presupuestos, dispatch intents, auditoría, reconciliación, memoria de proyectos y registro de modelos.
- Una configuración de despliegue y un repositorio Git.
- CAYU no puede otorgarse autorización a sí mismo. Las decisiones de autoridad pertenecen a `scc_governance`.
- Los workers CAYU consumen decisiones y contratos de SCC; no duplican reglas de gobernanza.
- Los componentes SCC que son control-plane (por ejemplo, reconciliación) pueden ejecutarse como procesos supervisados del mismo producto, pero no crean un segundo motor de tareas.

## Estado de partida verificado

- El PR SCC-CAYU #5 aporta el worker CAYU nativo gobernado y el paquete `opc_agents`.
- El PR SCC #13 contiene la implementación de autorización, dispatch, verificación de evidencia, liquidación presupuestaria y reconciliación.
- El checkout local `~/SCC-CAYU` está en `main` y diverge de la rama de integración; tiene modificaciones locales y archivos no rastreados. No se debe actualizar ni sobrescribir durante esta migración.
- El checkout local `~/SCC` tiene su propia configuración y datos. No se debe borrar ni alterar hasta completar la migración y la validación de datos.
- CAYU usa actualmente `cayu-app/data/cayu.db` en la configuración observada. La ruta real de la base SCC debe configurarse explícitamente y no se debe crear una base de gobernanza vacía por defecto.
- Los modelos locales permanecen como servicios externos de inferencia; no forman parte de esta migración de repositorios.

## Plan de migración por fases

### Fase 0 — Congelar y preservar
1. Mantener los PR de origen abiertos y sin fusionar mientras se extrae su contenido.
2. Preservar bases SQLite, registro de modelos, evidencias, archivos locales y cambios no confirmados.
3. Registrar inventario, tamaños, hashes, esquemas SQLite, dependencias y pruebas de cada base.
4. No ejecutar migraciones destructivas ni eliminar el repositorio SCC.

### Fase 1 — Incorporar el núcleo de gobernanza
1. Extraer el conjunto completo de módulos SCC requeridos, manteniendo primero los nombres de módulos para minimizar cambios de importación.
2. Incorporar configuración, dependencias, scripts, documentación y pruebas.
3. Evitar copiar dos veces capacidades que ya resuelve CAYU 0.28.0.
4. Integrar API de gobernanza y reconciliador como componentes de SCC-CAYU; mantener la autoridad en el núcleo SCC.
5. Hacer explícita la ruta de base de datos SCC y fallar de forma segura si no existe.

### Fase 2 — Unificar persistencia sin pérdida
1. Mantener inicialmente bases separadas: CAYU TaskStore/ArtifactStore y SCC GovernanceStore/ModelRegistry.
2. Documentar propietario, ruta, esquema, backup y política de retención de cada almacén.
3. Migrar datos sólo mediante scripts idempotentes, con backup, validación de conteos y hashes.
4. No fusionar SQLite de CAYU y SCC en una sola base: son dominios transaccionales distintos.

### Fase 3 — Integración interna y validación
1. Sustituir llamadas entre repositorios/servicios por interfaces internas cuando sea seguro.
2. Ejecutar pruebas unitarias, contractuales y de integración en el repositorio único.
3. Validar dispatch autorizado, workflow CAYU, ArtifactStore, evidencia, reconciliación y liquidación presupuestaria.
4. Validar recuperación tras reinicio y fallos de proceso.
5. Cualificar en el host real con los dos endpoints GPU independientes, sin sumar VRAM ni asumir inferencia por disponibilidad HTTP.

### Fase 4 — Retiro de SCC independiente
Sólo después de completar las fases anteriores:
1. Confirmar que ningún servicio, script, tarea programada, importación, CI o despliegue depende del checkout o repositorio SCC.
2. Confirmar backups recuperables de `~/SCC/var`, incluyendo `scc.sqlite3`, el registro de modelos y evidencias.
3. Archivar el repositorio SCC en GitHub (no borrarlo inicialmente) y marcarlo como legado/migrado.
4. Retirar el checkout local sólo después de verificar backups y dependencias.

## Criterios de aceptación

- Un único repositorio Git operativo: SCC-CAYU.
- Ningún servicio de producción requiere clonar o importar el repositorio SCC separado.
- CAYU conserva sus TaskStore, leases, workers, workflows y ArtifactStore nativos.
- SCC conserva autoridad, políticas, presupuesto, auditoría, evidencia y aceptación.
- Una sola identidad de proyecto y una sola cadena de autorización.
- No se pierde ningún dato de las bases SCC ni CAYU.
- CI completo verde y pruebas de integración/recuperación en el host satisfactorias.
- La retirada de SCC no precede a la aceptación operacional.

## Regla de seguridad de migración

No ejecutar `git reset`, `git clean`, `stash`, cambios de rama, `pull` ni sobrescrituras sobre los checkouts locales existentes. No borrar `~/SCC`, `~/SCC-CAYU` ni sus datos durante la consolidación. Toda extracción se hace en ramas y checkouts aislados.
