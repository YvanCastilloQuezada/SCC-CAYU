# OpenCode: integración de las 23 capacidades y plan de fases 1–5

**Estado:** documento de diseño e investigación; no autoriza despliegue productivo.  
**Fecha:** 23-12-2026  
**Repositorio:** SCC-CAYU  
**Base arquitectónica:** `00-SCC-CAYU-REFINAL.md`  
**Laboratorio de componentes:** `/home/arki/AGENT-COMPONENTS-LAB/`

## 1. Propósito y alcance

El objetivo es conectar 23 capacidades complementarias a OpenCode. OpenCode es el punto técnico de acceso e invocación. La primera fase se limita a investigar, implementar y comprobar la conexión de cada capacidad con OpenCode.

**La fase 1 no evalúa en profundidad qué hace cada capacidad, no compara su utilidad, no decide cuándo debe seleccionarse ni rediseña la arquitectura funcional de los componentes.** Ese trabajo pertenece a las fases posteriores.

Arquitectura de referencia:

```text
SCC (gobierno, autoridad, políticas y auditoría)
  |
  v
CAYU 0.28.0 (motor operativo y coordinación)
  |
  v
OpenCode (entorno de agente y punto de integración técnica)
  |
  +--> Capacidad 01
  +--> Capacidad 02
  +--> ...
  +--> Capacidad 23
```

SCC conserva la autoridad de gobierno. CAYU conserva la coordinación y ejecución operativa. OpenCode proporciona el entorno técnico y los mecanismos nativos de conexión. Las capacidades no reciben autoridad de SCC ni acceso irrestricto por el mero hecho de estar conectadas.

## 2. Regla fundamental: no existe un único adaptador universal

La documentación oficial de OpenCode describe varios mecanismos de integración. Cada capacidad debe utilizar el mecanismo compatible que ya ofrece; no se debe forzar que todas se conviertan en servidores MCP.

Mecanismos a investigar por componente:

1. **Plugin nativo de OpenCode:** paquete npm/Git o plugin local bajo `.opencode/plugins/` o el directorio global de plugins. Puede añadir herramientas, hooks, comandos, agentes e integraciones.
2. **MCP local (stdio):** OpenCode inicia un proceso mediante un comando y expone sus herramientas, prompts, recursos e instrucciones.
3. **MCP remoto (Streamable HTTP):** OpenCode se conecta a un endpoint HTTP; autenticación OAuth o credenciales por cabeceras según el servidor.
4. **Skill:** contenido/instrucciones reutilizables descubiertos por OpenCode; no equivale a un proceso ejecutable ni a un plugin.
5. **CLI:** OpenCode puede invocar un ejecutable mediante una herramienta/comando permitido, con argumentos, directorio de trabajo, límites y formato de salida definidos.
6. **API/SDK/servicio HTTP:** integración mediante un plugin/adaptador delgado o herramienta que invoque la API existente.
7. **Agente o workflow externo:** conectar la interfaz ya publicada por el framework (MCP, API, CLI o plugin). No duplicar su runtime dentro de OpenCode.
8. **Adaptador específico:** solo cuando no exista una interfaz directa. Debe ser mínimo, explícito, versionado y sin duplicar la lógica de negocio del componente.

La selección de mecanismo es una decisión de conectividad, no una evaluación de la capacidad funcional.

### 2.1 Documentación oficial consultada

- Plugins: https://opencode.ai/es/docs/plugins
- Crear plugins: https://opencode.ai/es/docs/build/plugins
- Servidores MCP: https://opencode.ai/es/docs/mcp-servers
- Configuración: https://opencode.ai/es/docs/config

Puntos técnicos extraídos de la documentación:

- Los plugins se configuran en `opencode.json(c)` mediante `plugins`; se admiten paquetes publicados, paquetes versionados y directorios locales.
- OpenCode descubre archivos `.ts` y `.js` y directorios de paquetes dentro de `.opencode/plugins/`. El directorio global equivalente está bajo la configuración de OpenCode.
- Los plugins pueden tener parte de servidor, TUI, GUI y RPC. La parte de servidor puede añadir herramientas, hooks, integraciones, comandos y agentes.
- MCP se configura bajo `mcp.servers`. Un servidor local declara `type: "local"` y `command`; un servidor remoto declara `type: "remote"` y `url`.
- Los secretos deben permanecer fuera de los archivos versionados y suministrarse mediante variables de entorno/gestión de credenciales.
- La CLI permite gestionar plugins y MCP; la conexión debe verificarse mediante los comandos de listado/estado y una invocación de prueba.
- OpenCode advierte que las herramientas MCP consumen contexto del modelo. No conectar indiscriminadamente herramientas que no se necesiten.

La versión exacta instalada de OpenCode y la compatibilidad de cada plugin deben verificarse en el entorno del usuario antes de aplicar ejemplos de la documentación vigente.

## 3. Inventario y conciliación de las 23 capacidades

El documento `docs/INSTALLATION-REGISTER-24-PRODUCTS.md`, con corte histórico al 21-12-2026, identifica 23 productos distintos y deja una fila 24 sin identificar. También indica que Forge Orchestrator y Forge son un solo producto. Ese registro es una fotografía de centralización/instalación, no una prueba de conexión con OpenCode.

La lista documentada de 23 productos es:

| N.º | Producto del registro | Evidencia de estado en el corte | Trabajo de conectividad |
|---:|---|---|---|
| 1 | Kallam AgentRuntime | Instalado, 0.21.0 | Identificar API/CLI/MCP y conectar interfaz existente |
| 2 | Forge Orchestrator / Forge | Instalado, 0.1.0b16 | Identificar interfaz de invocación |
| 3 | Ruflo | Instalado, 3.88.0; CLI probada | Determinar interfaz expuesta y conexión |
| 4 | Animus Forge | Instalado, 1.8.0 | Identificar interfaz de invocación |
| 5 | AgentMesh AI | Instalado, 0.5.0 | Identificar interfaz de invocación |
| 6 | AgentBench Core | Instalado, 1.0.0 | Identificar interfaz de invocación |
| 7 | AgentBench | Repositorio centralizado; dependencias frontend | Confirmar si es producto distinto del anterior y su interfaz |
| 8 | Coder Eval | Instalado, 0.11.7; incidencia CLI click_type | Determinar interfaz sin ampliar su evaluación funcional |
| 9 | ToolBrain | Instalado, 0.1.4 | Identificar interfaz de invocación |
| 10 | Tigerless Agent Memory | Instalado, 0.1.0 | Identificar interfaz y conectar sin conceder autoridad canónica |
| 11 | Claude-mem | Código y dependencias; carga efectiva pendiente en el corte | Verificar integración OpenCode/MCP existente antes de tocarla |
| 12 | TencentDB Agent Memory | Repositorio centralizado; instalación de subcomponentes en curso | Identificar interfaz publicada |
| 13 | Hindsight | Repositorio centralizado; API instalada | Verificar endpoint/SDK y conexión |
| 14 | Memanto | Instalado, 0.3.5.dev4+g6e4e657 | Identificar interfaz de invocación |
| 15 | Mem0 | Instalado, 2.2.1 | Identificar interfaz de invocación |
| 16 | OpenViking | Instalado, 0.5.11.dev19 | Identificar interfaz de invocación |
| 17 | Superpowers | Registrado en OpenCode; carga efectiva pendiente en el corte | Verificar carga efectiva del plugin, no duplicarlo |
| 18 | SkillSpector | Instalado, 2.14.0 | Verificar extensión/comando/herramienta para OpenCode |
| 19 | Beads | Código centralizado y compilación completada | Identificar CLI/API y conectar |
| 20 | Agent Browser | Código y dependencias; compilación Rust completada | Identificar CLI/API y conectar |
| 21 | AgentShield | Instalado, 1.2.4 | Identificar CLI/API y conectar |
| 22 | Langfuse | Desplegado; siete contenedores y cinco volúmenes | Identificar API/SDK/OTel; conexión sin rediseñar observabilidad |
| 23 | TraceBrain | Instalado, 0.2.3 | Identificar interfaz de invocación |

### 3.1 UEE y cierre de identidad del inventario

El usuario ha especificado que UEE es una de las 23 capacidades. UEE no aparece con ese nombre en el registro histórico anterior. Por tanto:

- UEE se incluye como requisito explícito del inventario de conectividad.
- No se inventa su nombre expandido, repositorio, versión ni mecanismo de conexión.
- Se debe resolver si UEE es el nombre/alias de uno de los 23 registros anteriores o si el registro histórico contiene una sustitución/omisión.
- No se añade UEE como capacidad 24 ni se elimina otro componente por conjetura.
- El manifiesto definitivo de conectividad debe tener exactamente 23 IDs canónicos, nombres confirmados y una correspondencia inequívoca entre alias y repositorios.

También debe confirmarse si AgentBench Core y AgentBench son dos componentes realmente distintos o dos distribuciones del mismo proyecto. La deduplicación se basa en evidencia de repositorio, paquete y runtime, no solo en nombres similares.

## 4. Fases 1–5

Las fases son secuenciales. Cada una tiene objetivo, actividades, entregables y criterio de salida. No se deben adelantar actividades de una fase posterior para declarar terminada la anterior.

### Fase 1 — Conectar las 23 capacidades a OpenCode

**Objetivo:** lograr que OpenCode descubra y pueda invocar la interfaz de cada una de las 23 capacidades, usando su mecanismo nativo o el adaptador mínimo necesario.

**Incluye:**
1. Confirmar identidad canónica, repositorio y versión de cada capacidad.
2. Inspeccionar README, documentación oficial, manifiestos, entrypoints, CLI, SDK, API, servidor MCP y plugins existentes.
3. Clasificar únicamente el mecanismo de conexión: plugin, MCP local, MCP remoto, skill, CLI, API/SDK, agente/workflow externo o adaptador.
4. Comprobar si la conexión ya está declarada o instalada en OpenCode.
5. Implementar solo las conexiones ausentes, sin reinstalar componentes ya presentes.
6. Registrar dependencias, comando/endpoint, configuración, autenticación y forma de desconexión.
7. Ejecutar una prueba mínima de descubrimiento e invocación por cada capacidad, sin evaluar todavía su calidad o utilidad funcional.
8. Mantener una configuración reversible y versionada; no exponer secretos.
9. Registrar errores y bloqueos sin ocultarlos mediante mocks de la conexión real.

**No incluye:** análisis profundo de capacidades, selección inteligente por tarea, benchmarking, combinación de agentes, evaluación de memorias, fine-tuning ni optimización de workflows.

**Entregables:**
- Inventario canónico de exactamente 23 capacidades.
- Matriz de conectividad 23/23.
- Configuración de OpenCode documentada.
- Adaptadores mínimos, solo donde sean necesarios.
- Evidencia de descubrimiento e invocación.
- Registro de dependencias, credenciales requeridas y limitaciones.

**Criterio de salida:** 23/23 capacidades identificadas y con conexión funcional verificable desde OpenCode, o bloqueo individual explícito con causa, evidencia y requisito pendiente. No se declara 23/23 si una capacidad solo está instalada o listada.

### Fase 2 — Descubrir y documentar las capacidades reales

**Objetivo:** entender qué ofrece realmente cada componente una vez que su conexión está disponible.

**Incluye:**
1. Enumerar herramientas, comandos, agentes, skills, workflows, recursos, prompts, APIs y eventos expuestos.
2. Documentar entradas, salidas, formatos, límites y dependencias.
3. Identificar operaciones de lectura, escritura, ejecución y efectos externos.
4. Registrar persistencia, memoria, estado y mecanismos de recuperación.
5. Separar funciones nativas de funciones que dependen de servicios externos.
6. Contrastar documentación con comportamiento observado.

**Entregables:** ficha técnica por capacidad, catálogo de funciones y matriz de evidencia/documentación.

**Criterio de salida:** funciones y límites descritos con evidencia de interfaz y pruebas; sin atribuir funciones que no se hayan comprobado.

### Fase 3 — Clasificación, solapamientos y contratos de uso

**Objetivo:** determinar qué aporta cada capacidad, dónde se solapa con otras y bajo qué contrato puede ser utilizada.

**Incluye:**
1. Clasificar por dominio funcional (memoria, agentes, orquestación, ingeniería, seguridad, evaluación, observabilidad, navegación, etc.).
2. Identificar duplicidades, dependencias y complementariedades.
3. Definir contratos de entrada/salida, identidad, permisos, errores, timeouts e idempotencia cuando apliquen.
4. Definir qué datos puede leer o modificar cada capacidad.
5. Establecer procedencia, retención y límites de confianza de los resultados.
6. Proponer capacidades canónicas y alternativas sin instalar runtimes paralelos.

**Entregables:** mapa funcional, matriz de solapamientos, contratos y propuestas de consolidación.

**Criterio de salida:** cada capacidad tiene función, límites, dependencias y contrato de uso definidos; las duplicidades quedan resueltas mediante decisión explícita.

### Fase 4 — Orquestación de capacidades desde CAYU mediante OpenCode

**Objetivo:** permitir que CAYU delegue trabajo técnico a OpenCode y que OpenCode utilice las capacidades conectadas conforme a contratos aprobados.

**Incluye:**
1. Definir el contrato CAYU → OpenCode y su ciclo de solicitud/resultado.
2. Propagar identidad de workload, proyecto, tarea, alcance, permisos y límites.
3. Seleccionar capacidades solo según las políticas y contratos que se aprueben después de las fases 2 y 3.
4. Restringir herramientas, rutas, red, credenciales y efectos externos por tarea.
5. Correlacionar solicitud, ejecución, artefactos, logs y resultado.
6. Gestionar timeout, cancelación, reintento y recuperación sin duplicar operaciones.
7. Mantener la autorización SCC y el despacho gobernado existentes; OpenCode no crea una segunda autoridad ni una autorización independiente.

**Entregables:** contrato de integración, adaptador de ejecución, matriz de permisos y trazabilidad.

**Criterio de salida:** CAYU puede delegar una tarea real a OpenCode, el conjunto permitido de capacidades se invoca bajo límites y la evidencia retorna correlacionada con la operación original.

### Fase 5 — Validación integral, endurecimiento y aceptación

**Objetivo:** demostrar que la integración completa es reproducible, segura, observable y recuperable antes de habilitarla para producción.

**Incluye:**
1. Pruebas unitarias de adaptadores y contratos.
2. Pruebas de integración de OpenCode con las capacidades reales.
3. Pruebas de flujo CAYU → OpenCode → capacidad → resultado.
4. Pruebas negativas de permisos, credenciales, rutas y capacidades no autorizadas.
5. Pruebas de fallos, timeouts, cancelación, reintentos y recuperación.
6. Verificación de no duplicación, correlación de artefactos y hashes.
7. Medición de consumo de contexto, latencia y recursos solo cuando se haya definido el escenario.
8. Documentación de operación, actualización, rollback y respuesta a incidentes.
9. Revisión de aceptación y autorización separada para cualquier activación productiva.

**Entregables:** suite de pruebas, reporte de interoperabilidad, evidencia de seguridad, runbook, rollback y acta de aceptación.

**Criterio de salida:** pruebas reproducibles aprobadas, riesgos documentados, trazabilidad completa y aprobación explícita antes de producción.

## 5. Procedimiento técnico de conexión

Para cada capacidad se seguirá el mismo procedimiento de conectividad:

1. **Inspección sin cambios:** revisar repositorio, versión, manifiestos, README, configuración y procesos ya existentes.
2. **Detectar interfaz oficial:** buscar plugin OpenCode, MCP, skill, CLI, API/SDK o protocolo.
3. **Preferir conexión nativa:** no envolver en MCP una interfaz que OpenCode ya pueda consumir directamente.
4. **Diseñar configuración mínima:** nombre estable, comando o endpoint, cwd, entorno, timeout y autenticación.
5. **Aislar secretos:** usar variables de entorno o el almacén de credenciales; no guardar tokens en Git.
6. **Registrar permisos:** acceso mínimo y explícito a filesystem, red, procesos y datos.
7. **Conectar en entorno de prueba:** no modificar globalmente la configuración de trabajo sin copia y revisión.
8. **Verificar descubrimiento:** confirmar que OpenCode reconoce el plugin/servidor/skill/herramienta.
9. **Verificar invocación:** realizar una llamada mínima y comprobar respuesta, código de salida y logs.
10. **Documentar rollback:** retirar únicamente la entrada de conexión o adaptador incorporado, preservando el producto original.

### 5.1 Ejemplos de configuración de referencia

**Plugin publicado o local** (la sintaxis concreta debe ajustarse al paquete real):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "plugins": [
    "nombre-paquete@version",
    "./.opencode/plugins/plugin-local"
  ]
}
```

**MCP local**:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "capacidad-local": {
        "type": "local",
        "command": ["ruta-al-ejecutable", "argumento"],
        "cwd": "/ruta/al/componente",
        "environment": {
          "API_TOKEN": "{env:CAPACIDAD_API_TOKEN}"
        },
        "timeout": 10000
      }
    }
  }
}
```

**MCP remoto**:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "capacidad-remota": {
        "type": "remote",
        "url": "https://host.example/mcp",
        "headers": {
          "Authorization": "Bearer {env:CAPACIDAD_API_TOKEN}"
        }
      }
    }
  }
}
```

Estos son patrones de referencia, no configuraciones listas para aplicar. No se deben copiar endpoints, nombres de paquetes, rutas o credenciales ficticias al entorno real.

## 6. Matriz de conectividad obligatoria

La matriz definitiva debe mantener 23 registros y, por cada uno, incluir:

| Campo | Descripción |
|---|---|
| capability_id | ID estable 01–23 |
| canonical_name | Nombre confirmado |
| aliases | Nombres alternativos demostrados |
| repository | URL/repositorio y commit o versión |
| current_state | Centralizado, instalado, operativo, integrado o validado |
| interface_type | Plugin, MCP local/remoto, skill, CLI, API/SDK u otro |
| entrypoint | Comando, paquete, endpoint o ruta real |
| dependencies | Runtime, servicios y paquetes requeridos |
| auth | Método de autenticación; nunca el secreto |
| permissions | Accesos mínimos necesarios |
| opencode_config | Archivo/fragmento que habilita la conexión |
| discovery_test | Evidencia de descubrimiento en OpenCode |
| invocation_test | Evidencia de invocación real |
| status | Connected, partial, blocked o not_started |
| evidence | Log, prueba, commit y fecha |
| rollback | Procedimiento para desconectar sin desinstalar |

No se usarán estados ambiguos como “integrado” cuando solo exista una entrada de configuración.

## 7. Reglas de seguridad y no duplicación

- No elevar ninguna capacidad a autoridad de gobierno.
- No dar a herramientas de memoria autoridad sobre la memoria canónica de SCC.
- No permitir que una capacidad cambie políticas, permisos o autorizaciones de SCC.
- No exponer secretos en configuración versionada, logs o prompts.
- No conceder acceso general al filesystem o shell por comodidad.
- No conectar simultáneamente varias implementaciones de la misma función sin una justificación documentada.
- No convertir todos los componentes a MCP por uniformidad estética.
- No reconstruir dentro de CAYU lo que un componente ya ofrece mediante una interfaz mantenida.
- No modificar la configuración global de OpenCode sin backup, diff y validación.
- No habilitar ejecución productiva en esta fase documental.
- Preservar el repositorio y los entornos existentes; la conexión no equivale a reinstalación.

## 8. Evidencia histórica y límites

El registro `docs/INSTALLATION-REGISTER-24-PRODUCTS.md` es la fuente local del inventario de productos y sus estados al corte indicado. Ese registro declara 23 productos distintos y una fila 24 sin identificar. No demuestra que los 23 estén conectados a OpenCode.

Un archivo de configuración histórico recuperado en el laboratorio muestra:
- Superpowers declarado bajo `plugins`.
- Claude-mem declarado como servidor MCP local.
- ECC presente en la estructura de integración de OpenCode.

Esto es evidencia de configuración/estructura histórica, no prueba del estado actual de carga ni de invocación. Debe comprobarse en el host antes de cambiar la configuración.

La identificación exacta de UEE sigue siendo una conciliación necesaria: el usuario confirma que pertenece al conjunto de 23, pero el registro de productos recuperado no contiene el literal UEE. No inferir su nombre completo ni su repositorio.

## 9. Decisiones pendientes de evidencia

1. Confirmar identidad canónica de UEE y mapearla a uno de los 23 registros.
2. Confirmar si AgentBench Core y AgentBench son proyectos separados o una sola capacidad distribuida.
3. Verificar la versión exacta activa de OpenCode en el host y las diferencias entre configuración V1/V2.
4. Verificar la carga efectiva de Superpowers, Claude-mem y ECC antes de tocar sus declaraciones.
5. Inspeccionar la interfaz oficial de cada componente y completar la matriz de conectividad.
6. Confirmar qué componentes ya exponen MCP, plugins o skills propios.
7. Identificar adaptadores imprescindibles y evitar crear adaptadores cuando OpenCode ya tenga soporte nativo.

## 10. Definición de terminado

La fase 1 se cierra cuando:
- Hay exactamente 23 capacidades canónicas, sin duplicados ni nombres inventados.
- Cada capacidad tiene interfaz y método de conexión documentados.
- Las conexiones existentes han sido verificadas, no reinstaladas.
- Las conexiones ausentes se implementaron mediante mecanismos compatibles.
- OpenCode descubre e invoca cada conexión, o existe un bloqueo individual con evidencia.
- La configuración es reversible y no contiene secretos.
- No se ha adelantado la evaluación funcional de la fase 2.

Las fases 2–5 se ejecutan después, de forma secuencial, y no cambian retroactivamente el alcance de la fase 1.

---

**Nota de control:** este documento define el plan y los contratos de trabajo. No declara que las 23 conexiones ya estén implementadas ni que las fases 1–5 estén ejecutadas.
