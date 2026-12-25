# Identidad de perfil de ejecución del entorno local-dev

## 1. Objetivo

Corregir la inestabilidad de identidad del entorno `local-dev` durante la
reconstrucción de instancias de `CayuApp`, que provocaba un error de
incompatibilidad del perfil de ejecución en `execution_environment`.

## 2. Diagnóstico previo

La investigación identificó que:

- El entorno `local` ya declaraba una identidad de comportamiento versionada.
- El entorno `local-dev` se registraba sin `execution_profile_identity`.
- `local-dev` incorpora `LocalWorkspace` y `LocalRunner`.
- En el registro de la aplicación, `local-dev` se registra después de `local`
  y queda como entorno predeterminado.
- La identidad del entorno y la identidad del runner se calculan por separado
  en el mecanismo de admisión del perfil de ejecución.

La ausencia de identidad declarada en `local-dev` era la hipótesis concreta
que se debía validar mediante la prueba de reproducción.

## 3. Corrección aplicada

Archivo modificado: `app.py`.

Se incorporó el import:

```python
from cayu.runtime import (
    ExecutionProfileBehaviorIdentity as _ExecutionProfileBehaviorIdentity
)
```

El `EnvironmentSpec` de `local-dev` declara ahora:

```python
_EnvironmentSpec(
    name="local-dev",
    execution_profile_identity=_ExecutionProfileBehaviorIdentity(
        name="cayu-app.standard.local_dev_environment",
        behavior_version="1",
        implementation_version="1",
    ),
    metadata={"kind": "local"},
)
```

La identidad es distinta de la utilizada por el entorno `local`.

No se eliminó `local-dev`, ni se modificó la selección del entorno
predeterminado, el runner, el workspace o los almacenes.

## 4. Evidencia de validación

Fecha/hora registrada: 2026-12-24T14:26:37-05:00

### Validación sintáctica

Se ejecutó la compilación sintáctica de `app.py` mediante `compile()`.

Resultado: correcta.

### Prueba de reproducción

Comando:

```bash
.venv/bin/python -m pytest -q \
  tests/test_standard_capabilities.py::test_human_input_and_approval_pause_with_recoverable_durable_state
```

Resultado observado:

```text
1 passed in 9.91s
```

### Pruebas de aplicación y capacidades

Comando:

```bash
.venv/bin/python -m pytest -q \
  tests/test_application.py \
  tests/test_standard_capabilities.py
```

Resultado observado:

```text
5 passed in 9.92s
```

### Integridad del diff

Comando:

```bash
git diff --check
```

Resultado: código de salida 0.

## 5. Estado

- Corrección de identidad `local-dev`: aplicada.
- Prueba específica de reproducción: aprobada.
- Pruebas seleccionadas de aplicación y capacidades: aprobadas.
- Validación sintáctica: aprobada.
- Validación de whitespace del diff: aprobada.
- Commit o push: no realizados.

La evidencia confirma que la identidad versionada propuesta supera las pruebas
ejecutadas. No constituye una demostración de recuperación durable entre
procesos.

## 6. Estado de la recuperación

Se dispone de dos niveles de evidencia:

- La prueba original verifica reconstrucción de aplicaciones con almacenes
  compartidos en memoria.
- `tests/test_sqlite_recovery.py` verifica recuperación de una aprobación
  pendiente después de cerrar la aplicación y reabrir tres almacenes SQLite
  file-backed con nuevas instancias.

La segunda prueba confirma persistencia entre instancias de almacenes, pero
ambas aplicaciones se ejecutan dentro del mismo proceso Python.
Por tanto, todavía no demuestra recuperación después de terminar un proceso
y arrancar otro proceso independiente.

Tampoco demuestra por sí sola la correlación integral de recibos con
Snapshot, digest, autorización e identidad del ejecutor.

## 7. Reproducción futura

Desde la raíz del proyecto:

```bash
.venv/bin/python -m pytest -q \
  tests/test_standard_capabilities.py::test_human_input_and_approval_pause_with_recoverable_durable_state

.venv/bin/python -m pytest -q \
  tests/test_application.py \
  tests/test_standard_capabilities.py

git diff --check
```

## 8. Archivos y preservación

La ejecución original informó los siguientes cambios locales:

```text
 M app.py
 M tests/test_application.py
 M tests/test_ik_llama_provider.py
 ?? app.py.backup-20261224-142535
 ?? docs/
```

Estos cambios preexistentes se preservan. No se atribuye a esta corrección
la autoría de los cambios en los archivos de pruebas.

La copia de seguridad generada por la ejecución fue:

`app.py.backup-20261224-142535`

No se han eliminado archivos ni se ha realizado commit o push.

## 9. Siguiente comprobación técnica

Ejecutar una prueba de recuperación entre dos procesos Python
independientes:

1. El primer proceso crea la sesión y deja una aprobación pendiente.
2. El primer proceso cierra sus recursos y termina.
3. El segundo proceso abre las mismas bases SQLite.
4. El segundo proceso recupera la aprobación pendiente y la resuelve
   utilizando los identificadores persistidos.
5. Se comprueba la continuidad de los eventos y el resultado de la
   resolución.

La prueba debe utilizar los almacenes reales de CAYU 0.28.0 y directorios
temporales aislados. No debe modificar datos productivos ni relajar
las reglas de autorización.

## 10. Recuperación con almacenes SQLite reabiertos

Fecha de ejecución: 2026-12-24.

Se incorporó `tests/test_sqlite_recovery.py` para comprobar la persistencia
de una sesión detenida por una solicitud de aprobación.

### Aislamiento

La prueba utiliza tres bases SQLite independientes bajo `tmp_path`:

- `sessions.sqlite3`: sesiones y eventos.
- `tasks.sqlite3`: tareas.
- `knowledge.sqlite3`: conocimiento.

También utiliza directorios temporales para workspace y artifacts, y una
clave de evidencia exclusiva de la prueba mediante `monkeypatch`.
No utiliza `data/cayu.db` ni modifica la clave productiva.

### Secuencia verificada

1. Crear las tres instancias de almacenes SQLite.
2. Ejecutar una solicitud que genera `TOOL_CALL_APPROVAL_REQUESTED`.
3. Confirmar el estado `PENDING_APPROVAL`.
4. Recuperar los identificadores de aprobación persistidos.
5. Cerrar la aplicación y las tres conexiones SQLite.
6. Abrir nuevas instancias de los tres almacenes sobre los mismos archivos.
7. Construir una segunda instancia de aplicación.
8. Recuperar nuevamente la sesión y la aprobación pendiente.
9. Resolver la aprobación con los identificadores recuperados.
10. Verificar `TOOL_CALL_COMPLETED` y la persistencia del conocimiento
    en estado `PENDING`.

### Resultado observado

Comando:

    .venv/bin/python -m pytest -q tests/test_sqlite_recovery.py

Resultado:

    1 passed in 11.01s

### Regresiones

- Prueba focal de aprobación y recuperación: 1 passed in 9.88s.
- `tests/test_application.py`: 3 passed in 4.32s.
- `git diff --check`: sin errores.

### Cambio de aislamiento en app.py

`_register_local_workspace()` admite ahora `workspace_root`.
El parámetro se propaga desde `build_app()` y permite utilizar un workspace
temporal durante las pruebas, sin alterar la ruta productiva por defecto.

### Limitaciones

La recuperación está demostrada después de cerrar la aplicación y reabrir
los almacenes SQLite con nuevas instancias dentro del mismo proceso Python.

Todavía no está demostrada después de terminar un proceso Python y arrancar
otro proceso independiente.

Tampoco se verifica aquí la correlación integral de recibos con Snapshot,
digest, autorización e identidad del ejecutor.

No se ha realizado commit ni push.


## 11. Human Review: continuidad entre procesos independientes

### Implementación y evidencia

Prueba: `tests/test_human_review_process_recovery.py`.

Se verificó la continuidad de una aprobación Human Review entre dos procesos
Python independientes, utilizando los mismos almacenes SQLite.

El proceso A creó la aprobación, obtuvo la referencia real mediante
`inspect_human_review()` y serializó la referencia y los identificadores.
El proceso B reabrió los almacenes y resolvió la aprobación utilizando
la referencia original mediante `resolve_tool_approval()`.

Se verificaron seis rechazos:
1. `content_tag` alterado.
2. Destinatario incorrecto.
3. Tenant incorrecto.
4. Propósito incorrecto.
5. Versión de política diferente.
6. Binding key diferente.

Los seis casos fueron rechazados sin completar la herramienta. La referencia
original permitió posteriormente completar la aprobación.

### Resultados

- Prueba multiproceso: 1 passed in 19.11s.
- Regresión SQLite, aplicación y multiproceso: 5 passed in 26.89s.
- `git diff --check`: sin errores.
- No se requirieron modificaciones en código de producción.

### Alcance y siguiente verificación

La continuidad está verificada bajo una política y binding key de prueba
estables. Queda como siguiente verificación independiente comprobar la
vinculación de identidad y autorización del tenant con los metadatos
durables de sesión en un despliegue multiusuario real.

## 12. Verificación inicial de aislamiento por tenant

### Objetivo

Evaluar la autorización Human Review frente a principales de tenants diferentes y metadatos manipulados.

### Implementación de prueba

Se incorporó `tests/test_human_review_tenant_isolation.py`, con una política `ToolArgumentReview`, dos principales simulados (`reviewer-a` y `reviewer-b`), y un registro independiente de sesiones definido en memoria.

Se verifican las acciones `inspect` y `decide`, el rechazo de accesos cruzados entre tenants, los metadatos manipulados y la ausencia de metadatos de seguridad.

**Alcance:** `durable_sessions` es una estructura en memoria del test. No demuestra persistencia real en SQLite.

### Evidencia

Comando ejecutado:

`.venv/bin/python -m pytest -q tests/test_human_review_tenant_isolation.py tests/test_human_review_process_recovery.py`

Resultado comunicado: **2 passed en 18.81 s**.

### Limitaciones

La prueba acredita la lógica simulada de autorización y mantiene aprobada la continuidad multiproceso. No demuestra aislamiento multiusuario en producción.

No se ha conectado la identidad a la autenticación real del servidor ni se ha demostrado que la política recupere el tenant desde una sesión SQLite persistida. El campo `identity_source` es un dato, no una garantía de autenticidad. Los metadatos aportados por el cliente no deben constituir autoridad de identidad.

### Verificación técnica siguiente

Localizar la estructura real del paquete —la búsqueda anterior sobre `cayu/` no fue válida porque ese directorio no existe en la raíz— y comprobar:

1. Resolución del principal autenticado.
2. Asignación confiable del tenant al crear la sesión.
3. Persistencia y recuperación de `Session.metadata` desde SQLite.
4. Autorización real de `inspect_human_review` y `resolve_tool_approval`.
5. Rechazo de accesos cruzados con sesiones persistidas.

### Estado

- Pruebas de lógica simulada: **aprobadas**.
- Aislamiento multiusuario de producción: **no demostrado**.
- Cierre de la verificación de tenant: **no autorizado todavía**.
