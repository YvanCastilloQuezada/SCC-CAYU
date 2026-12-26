# OpenCode en SCC-CAYU: arquitectura, operación y configuración

**Estado:** diseño documentado; integración autónoma CAYU pendiente de implementación y validación.  
**Alcance:** OpenCode como herramienta de ingeniería de software para uso humano y, posteriormente, como capacidad invocable y gobernada por SCC desde CAYU.

## 1. Decisión arquitectónica

OpenCode es un agente/cliente de coding que trabaja sobre un directorio de proyecto. No es un modelo de lenguaje, no es el servidor de inferencia y no es el orquestador principal del ecosistema.

La arquitectura mantiene responsabilidades separadas:

- **SCC (gobernanza):** autoriza operaciones, define alcance, presupuesto, permisos, límites, aprobación y aceptación; registra auditoría y evidencias.
- **CAYU (ejecución):** ejecuta workflows y tareas con su runtime, TaskStore, leases, workers y ArtifactStore nativos.
- **OpenCode (ingeniería de software):** herramienta especializada que puede inspeccionar y modificar un workspace, ejecutar comandos permitidos y producir cambios de código.
- **llama-server / ik_llama.cpp (inferencia):** expone los modelos locales mediante una API compatible con OpenAI.
- **Gemma 4 12B y Gemma 4 E2B:** modelos de inferencia; no son OpenCode ni sustituyen sus herramientas.

Regla: SCC gobierna; CAYU ejecuta; OpenCode realiza trabajo de coding dentro de un workspace autorizado. No crear un segundo motor de tareas ni trasladar a OpenCode la autoridad de SCC.

## 2. Dos modalidades de uso

### 2.1 Uso interactivo por el propietario

El usuario inicia OpenCode desde una terminal, situado en un checkout o workspace deliberadamente seleccionado. OpenCode recibe el contexto de ese directorio y puede, según configuración, leer archivos, proponer/aplicar cambios y ejecutar herramientas.

Uso previsto:
- explorar y comprender un repositorio;
- implementar cambios acotados;
- generar pruebas y documentación;
- refactorizar;
- ejecutar validaciones autorizadas;
- preparar cambios para revisión y commit.

El usuario conserva el control de la sesión y revisa los cambios. No se debe abrir OpenCode sobre checkouts originales que contengan trabajo local no preservado.

### 2.2 Uso autónomo solicitado por CAYU

Esta modalidad **no está implementada ni demostrada por la evidencia disponible**. No debe describirse como funcional todavía.

Diseño propuesto:
1. SCC recibe una solicitud de ingeniería y valida identidad, proyecto, política, alcance, presupuesto y autorización.
2. SCC emite un intent con identificador, límites y workspace permitido.
3. CAYU ejecuta una tarea usando su worker y lifecycle nativos.
4. Un adaptador de herramienta de CAYU invoca OpenCode en un proceso aislado y acotado, sólo si la política autoriza ese tipo de trabajo.
5. El adaptador captura código de salida, stdout/stderr, cambios del workspace, comandos ejecutados, pruebas y hashes.
6. CAYU persiste los artefactos y el resultado en sus almacenes nativos.
7. SCC verifica la evidencia, reconcilia el estado y solicita aprobación humana cuando la política lo requiera.

OpenCode no puede autorizar su propio trabajo, ampliar el alcance, seleccionar credenciales, acceder a otros proyectos ni aprobar el resultado. El proceso debe ejecutarse con permisos mínimos, timeout, límites de recursos, red restringida y workspace efímero o aislado.

## 3. Inferencia local conocida

Configuración comunicada y probada mediante consulta HTTP de modelos:

| Elemento | Valor observado |
|---|---|
| OpenCode instalado | `opencode v2.1.0` |
| Endpoint OpenAI-compatible | `http://127.0.0.1:11810/v1` |
| Modelo anunciado por /v1/models | `/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q6/GEMMA-12B-AGENTIC-V2-Q6/gemma4-v2-Q6_K.gguf` |
| GPU prevista | RTX 3060, servidor local del puerto 11810 |
| Archivo de configuración interactiva | `~/.config/opencode/opencode.json` |

Importante: el nombre exacto del modelo anunciado corresponde al archivo GGUF `gemma4-v2-Q6_K.gguf`, descrito en el entorno como Gemma 4 12B Agentic V2 Q6_K. No renombrarlo documentalmente como “Coder” sin verificar la identidad real del modelo.

La consulta `GET /v1/models` demuestra que el servidor responde y anuncia un modelo. **No demuestra** que OpenCode haya completado una inferencia, que el modelo sea compatible con todas las herramientas de coding ni que las llamadas de herramientas funcionen.

El endpoint RTX A400/11811 es un servicio de inferencia independiente. No debe asumirse que OpenCode lo usa, ni sumar VRAM entre GPUs. La selección de modelo por tarea debe permanecer explícita.

## 4. Configuración interactiva actual y compatibilidad

El archivo generado anteriormente contiene esta configuración legacy:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "local-coder": {
      "type": "openai",
      "name": "local-c",
      "baseURL": "http://127.0.0.1:11810/v1",
      "model": "/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q6/GEMMA-12B-AGENTIC-V2-Q6/gemma4-v2-Q6_K.gguf",
      "apiKey": "ollama"
    }
  },
  "model": "local-coder:/home/arki/ARE-AI-MODEL-LAB-C5.1-GIT/models/GEMMA-Q6/GEMMA-12B-AGENTIC-V2-Q6/gemma4-v2-Q6_K.gguf",
  "theme": "dark",
  "shortcut": {
    "submit": ["ctrl+enter", "meta+enter"]
  }
}
```

Esta es la configuración que el script escribió, no una certificación de que sea el formato recomendado por todas las versiones de OpenCode. La versión instalada reportada es v2.1.0. Antes de migrar el JSON al esquema moderno o actualizar OpenCode, verificar el esquema y la documentación correspondiente a esa versión. No sobrescribir el archivo actual sin copia de seguridad.

### Verificación por etapas

1. `opencode --version`: registrar versión efectiva.
2. `opencode models`: comprobar si el proveedor y el modelo aparecen.
3. `opencode run --help`: comprobar la sintaxis admitida por esa versión.
4. Ejecutar una solicitud de texto inocua y sin instrucciones de edición, usando el identificador exacto que anuncie el CLI.
5. Confirmar respuesta de OpenCode y actividad correspondiente en el log de llama-server.
6. Sólo después probar lectura de un workspace de prueba; luego, en otra fase, edición controlada y pruebas.

La prueba de inferencia debe ser explícita. No afirmar “OpenCode funciona” basándose sólo en `curl /v1/models`.

## 5. Uso seguro desde terminal

- Iniciar OpenCode sólo desde un workspace elegido conscientemente.
- Para SCC-CAYU, usar el checkout aislado de integración que se haya verificado en esa sesión; no asumir que una ruta histórica sigue siendo válida.
- No abrir los checkouts originales `~/SCC` o `~/SCC-CAYU` mientras tengan cambios locales no preservados.
- Empezar con análisis de sólo lectura.
- Para cambios, trabajar en una rama dedicada y revisar `git status`, diff y pruebas antes de commit.
- No conceder acceso general a `$HOME`, secretos, claves SSH, tokens, directorios de modelos o bases de datos.
- No autorizar comandos destructivos ni ejecución arbitraria por defecto.

Ejemplo de inicio, una vez verificada la ruta del workspace:

```bash
cd /RUTA/AL/WORKSPACE-AISLADO
opencode
```

No ejecutar literalmente el marcador `/RUTA/AL/WORKSPACE-AISLADO`; sustituirlo por un checkout que se haya inspeccionado y aprobado.

## 6. Integración futura CAYU: contrato del adaptador

La integración no debe consistir en lanzar `opencode` desde cualquier agente con acceso irrestricto al sistema. Debe existir una herramienta/adaptador explícito, registrado en CAYU, por ejemplo `opencode.workspace_task` (nombre provisional).

Entrada mínima:
- `operation_id` y referencia de autorización SCC;
- `workspace_id` resuelto por una lista permitida, nunca una ruta arbitraria del prompt;
- instrucción de trabajo y criterios de aceptación;
- modelo/proveedor permitido;
- timeout y límites de recursos;
- política de herramientas: lectura, edición y comandos permitidos;
- límites de archivos modificables y exclusiones;
- presupuesto y límites de salida.

Salida mínima:
- estado de ejecución y código de salida;
- resumen de trabajo;
- lista de archivos leídos/modificados;
- diff o patch producido;
- comandos ejecutados y resultado de pruebas;
- stdout/stderr truncados con límites;
- hashes SHA-256 de artefactos;
- métricas de inferencia sólo cuando el proveedor las reporte realmente;
- incidencias, errores y motivo de terminación.

Controles obligatorios:
- autorización SCC verificada antes de iniciar;
- workspace aislado y ruta canónica validada;
- allowlist de herramientas y comandos;
- secretos fuera del entorno del proceso;
- timeout, límites de CPU/RAM y tamaño de salida;
- cancelación y recuperación sin duplicar operaciones;
- captura de evidencia antes de declarar éxito;
- diff revisable y aceptación separada de la ejecución;
- ninguna capacidad de merge o despliegue sin autorización específica.

CAYU debe gestionar el lifecycle de la tarea. No crear workers, scheduler, TaskStore ni sistema de recuperación paralelos para OpenCode. El adaptador es una capacidad de ejecución dentro de CAYU, gobernada por SCC.

## 7. Diferencia entre inferencia directa y OpenCode

| Capacidad | ChatCompletionsProvider CAYU | OpenCode |
|---|---|---|
| Enviar prompts al modelo | Sí | Sí |
| Recibir texto/JSON | Sí | Sí, según provider y modelo |
| Contexto de repositorio | Lo construye el workflow/agente | Trabaja sobre workspace y archivos |
| Lectura/escritura de archivos | Depende de herramientas CAYU | Capacidad central del agente de coding |
| Ejecutar comandos de desarrollo | Depende de herramientas CAYU | Puede hacerlo según permisos |
| Gobernanza y presupuesto SCC | Integración SCC-CAYU | No; debe recibir autorización externa |
| Persistencia oficial de tareas | CAYU | No sustituye TaskStore/ArtifactStore |

No se debe usar OpenCode para tareas que sólo requieren inferencia estructurada. Para esas tareas, el proveedor nativo de CAYU es más directo y reduce complejidad.

## 8. Plan de implementación y aceptación

### Etapa 1 — Validar OpenCode interactivo
- Verificar CLI y configuración para v2.1.0.
- Completar una inferencia real contra 11810.
- Probar lectura de un workspace de prueba.
- Probar una edición pequeña, revisar diff y ejecutar una prueba.
- Registrar versión, configuración efectiva y logs sin secretos.

**Aceptación:** inferencia confirmada desde OpenCode; lectura y edición verificadas en workspace aislado; ningún cambio fuera de él.

### Etapa 2 — Documentar operación
- Mantener esta guía y añadir ejemplos reproducibles.
- Documentar cómo iniciar/detener el servidor de inferencia por separado.
- Documentar modelo, endpoint, versión OpenCode y limitaciones observadas.
- Añadir reglas de proyecto para proteger repositorios y exigir pruebas.

**Aceptación:** otro operador puede reproducir el uso interactivo sin adivinar configuración.

### Etapa 3 — Integrar como herramienta gobernada CAYU
- Inspeccionar APIs y modo no interactivo soportado por OpenCode v2.1.0.
- Implementar adaptador CAYU con workspace aislado y contrato de evidencia.
- Conectar autorización y límites SCC antes de invocar el proceso.
- Añadir pruebas unitarias, contractuales, timeout, cancelación, fallo y recuperación.
- Probar primero en repositorio de laboratorio, nunca en los checkouts originales.

**Aceptación:** SCC autoriza, CAYU ejecuta, OpenCode trabaja sólo en el workspace asignado, CAYU conserva artefactos y SCC verifica evidencia y aceptación.

### Etapa 4 — Operación
- Habilitar por política sólo los tipos de tareas aprobados.
- Mantener revisión humana para cambios de alto impacto, merge, despliegue y modificaciones de seguridad.
- Medir tasa de éxito, cambios rechazados, regresiones, latencia, tokens reportados y coste real cuando exista telemetría fiable.

## 9. Estado real al redactar

**Confirmado por la salida compartida:**
- OpenCode está instalado como v2.1.0.
- Se escribió `~/.config/opencode/opencode.json`.
- `http://127.0.0.1:11810/v1/models` respondió y anunció el GGUF indicado.

**No confirmado todavía:**
- inferencia real ejecutada desde OpenCode;
- lectura/escritura de archivos desde OpenCode;
- compatibilidad completa del formato legacy con v2.1.0;
- ejecución no interactiva estable para CAYU;
- adaptador CAYU, aislamiento, autorización SCC y persistencia de evidencia.

Por tanto, OpenCode está instalado y el endpoint local es visible, pero la integración completa no debe declararse terminada.

## 10. Relación con el cierre de gobernanza SCC

La validación de OpenCode es una línea de trabajo separada de la reconciliación de tareas CAYU y de `budget.settle`. No se debe usar una prueba de OpenCode para declarar cerrado el ciclo presupuestario de SCC, ni ejecutar nuevas inferencias E2E de SCC-CAYU antes de resolver los contratos y evidencias de reconciliación pendientes.

Orden de trabajo:
1. Validar OpenCode interactivo (Etapa 1).
2. Congelar y documentar su operación (Etapa 2).
3. Implementar la integración gobernada en CAYU (Etapa 3).
4. En paralelo, retomar el cierre de reconciliación SCC y liquidación presupuestaria con evidencia real; no simular usage ni cerrar reservas sin métricas verificadas.
