# Arquitectura SCC-CAYU

**Autoridad normativa:** [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md), edición 1.3.0. Este archivo resume la arquitectura; no la redefine.

## 1. Responsabilidades

| Componente | Propiedad canónica | Exclusiones |
|---|---|---|
| SCC | Gobierno, identidad, políticas, autorización, decisiones, límites, aceptación y auditoría | No es task engine, worker pool, runtime ni motor de agentes |
| CAYU 0.28.0 | Único motor operativo: tareas, sesiones, workflows, workers, herramientas, ejecución, recuperación y estado runtime | No amplía autoridad de negocio ni aprueba alcance |
| OpenCode | Entorno técnico de ingeniería y ejecución delimitada | No autoriza, gobierna ni acepta su propio trabajo |
| SCC-CAYU Cockpit | Interfaz unificada | No fusiona autoridades ni duplica stores |
| Capacidades externas | Funciones especializadas mediante contratos/adaptadores aprobados | No introducen autoridad ni estado canónico paralelo |

## 2. Flujo gobernado

1. Copilot y Memory Manager recuperan contexto y estructuran la solicitud.
2. SCC establece proyecto, objetivo, alcance, restricciones y autoridad.
3. La clasificación selecciona Ruta A o Ruta B dentro del ciclo general de nueve etapas.
4. Project Director organiza plan y dependencias; Agent Selector compone el equipo; Prompt Director prepara encargos versionados.
5. QCID y verificadores independientes supervisan calidad.
6. SCC aprueba el Snapshot exacto y emite una autorización única.
7. El despacho consume esa autorización; no crea una segunda.
8. CAYU 0.28.0 ejecuta mediante sus tareas/workers nativos.
9. Los recibos y artefactos correlacionan Snapshot, digest, autorización, intent, tarea, ejecución y ejecutor.
10. SCC evalúa evidencia y registra aceptación o rechazo.

## 3. Ciclos y rutas

El ciclo general tiene nueve etapas. Ruta A (producto nuevo) tiene diez etapas y comienza con estudios preliminares. Ruta B (activo existente) tiene siete etapas; B1 es solo lectura y B6 valida todos los cambios de B5. AI Software Factory define 14 etapas y 12 gates que se mapean sobre esos marcos. No se crean workflows paralelos.

## 4. Integridad y seguridad

- Una autoridad SCC y un motor operativo CAYU.
- Una autorización por operación/Snapshot.
- Identidad del ejecutor autenticada y permisos mínimos.
- Idempotencia y recuperación sin duplicar operaciones.
- CAYU conserva su estado operativo; SCC conserva decisiones de gobierno.
- Fallo cerrado para acciones gobernadas cuando no pueda probarse la autorización.
- No acceso directo de SCC a módulos privados o bases internas de CAYU.
- CAYU 0.27.0 en cuarentena; no reintroducir dependencias ni entrypoints.
- IA-LAB es independiente; no se presume dependencia.

## 5. Estado de validación

El código, los contratos, las pruebas unitarias, la integración cross-process, la E2E completa y la preparación productiva son niveles distintos. PR #32 es el expediente de integración E2E. No declarar la cadena productiva hasta probar worker nativo, persistencia, recibo durable, correlación, readback y recuperación en procesos separados. El servicio SCC con `_UnavailableRuntime` no representa ejecución productiva.

## 6. Despliegue

Usar los entrypoints y configuración existentes de CAYU 0.28.0 y SCC. No introducir un segundo supervisor, dispatcher o worker. Cualquier capa de arranque debe componer los servicios canónicos y supervisar su estado, sin duplicar sus responsabilidades.
