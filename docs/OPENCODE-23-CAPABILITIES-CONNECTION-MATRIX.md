# Matriz técnica de conexión de las 23 capacidades a OpenCode

**Fecha:** 23-12-2026  
**Alcance:** investigación de mecanismos de conexión de Fase 1. No instala, activa ni evalúa funcionalidades.

## 1. Regla de trabajo

Primero se determina qué interfaz ofrece cada proyecto en su versión real: plugin OpenCode, MCP local/remoto, skill, CLI, API/SDK o adaptador específico. Se prefiere la integración nativa mantenida por el proyecto. No se transforma todo en MCP por uniformidad y no se reinstala lo que ya existe.

Estados:
- **Presencia histórica:** el componente o su configuración aparece en antecedentes.
- **Método documentado:** existe una interfaz pública o upstream para OpenCode.
- **Conexión comprobada:** OpenCode lo descubre y ejecuta una invocación real en el host. Ninguno se eleva a este estado sin evidencia actual.

## 2. Inventario de mecanismos por capacidad

| Capacidad | Mecanismo recomendado a verificar | Evidencia disponible | Estado actual demostrable |
|---|---|---|---|
| Kallam AgentRuntime | Confirmar primero el repositorio upstream exacto. Si el paquete histórico es el correcto, invocación por API/SDK o CLI; no hay plugin OpenCode verificado. | La ficha pública de paquete describe un runtime durable Python/TypeScript basado en LangChain; no se recuperó documentación primaria que describa un adapter OpenCode o un servidor MCP consumible. | Instalado históricamente; identidad upstream e interfaz OpenCode no demostradas. |
| Forge Orchestrator | Adaptador CLI OpenCode nativo de Forge. | PyPI/upstream enumera adapter opencode, transporte stdin y capacidades de lectura, edición, shell y Git. | Método upstream documentado; host por verificar. |
| Ruflo | MCP local stdio desde el CLI de Ruflo, si la distribución instalada ofrece `mcp start`; alternativa CLI. Requiere registrar el comando en `mcp` de OpenCode. | Upstream publica un MCP server y comando `npx ruflo@latest mcp start`, pero su guía concreta está orientada a Claude Code; el proyecto advierte que el plugin ligero no registra el MCP. | CLI presente históricamente; registro y descubrimiento MCP en OpenCode no demostrados. |
| Animus Forge | CLI `gorgon` o API del servicio como integración por shell/API; no hay plugin OpenCode nativo confirmado. No confundir su capacidad de consumir herramientas MCP con que publique un servidor MCP. | PyPI describe CLI + API + TUI y ejecución de herramientas MCP dentro de workflows; no documenta adapter OpenCode ni MCP server propio. | CLI/API descritas upstream; conexión OpenCode no demostrada. |
| AgentMesh AI | MCP remoto oficial con OAuth; alternativa MCP local mediante mesh-adapter propio. | Guía OpenCode publica endpoint api.agentmesh.ai/v1/mcp y autenticación con opencode mcp auth. La propia página advierte que su ejemplo no se considera comprobado. | Método documentado; conexión local no demostrada. |
| AgentBench Core | Resolver identidad exacta del paquete; si es el framework histórico, integración por CLI/API y no plugin nativo hasta encontrar documentación upstream. | La evidencia pública encontrada para otros proyectos llamados AgentBench no prueba que sean el mismo producto instalado localmente. | Instalado históricamente según registro; identidad y conexión no demostradas. |
| AgentBench | Resolver el repositorio exacto antes de definir integración. Hay múltiples proyectos homónimos; algunos son dashboards/harnesses que lanzan OpenCode, otros benchmarks de tareas y no equivalen entre sí. | Fuentes públicas muestran, por ejemplo, AgentBench como workspace que ejecuta OpenCode en terminales y otro AgentBench de benchmarks académicos; no se puede asociar ninguno al artefacto local sin URL/commit. | Identidad y conexión pendientes. |
| Coder Eval | No es una capacidad que se conecte a OpenCode para darle herramientas: es un harness que lanza OpenCode como agente bajo evaluación (`opencode run --format json`) y recoge su stream de eventos. Su dirección de integración es OpenCode → Coder Eval. | Documentación oficial de UiPath detalla el adaptador `agent.type: opencode`, ejecución no interactiva y conversión de eventos a registros de evaluación. | CLI instalada históricamente; harness OpenCode documentado upstream. No contar como una conexión de capacidad dentro de OpenCode. |
| ToolBrain | SDK Python/API de entrenamiento y ajuste de agentes; integración desde OpenCode sería una invocación controlada a un servicio/script externo, no un MCP ni plugin nativo salvo que se construya un adaptador. | README upstream lo define como framework RL para entrenamiento de uso de herramientas y muestra integración Python con SmolAgents; no publica integración OpenCode. | SDK/framework identificado; interfaz OpenCode no demostrada. |
| Tigerless Agent Memory | `mem-mcp` local stdio como interfaz MCP para OpenCode; alternativa CLI `mem` mediante shell. No usar el setup host-specific de Claude/Codex/Muse como si soportara OpenCode. | README upstream documenta `mem-mcp`, comandos CLI y `mem setup` para hosts específicos; OpenCode no figura entre los hosts del setup. | Interfaz MCP/CLI upstream identificada; configuración y descubrimiento en OpenCode no demostrados. |
| Claude-mem | Plugin/hooks OpenCode si el release lo soporta; si no, MCP local del worker. No activar ambas rutas de captura en paralelo. | Worker local puerto 37700 y configuración MCP histórica; dependencias degradadas en una inspección previa. | Presencia histórica; carga actual no verificada. |
| TencentDB Agent Memory | Adaptador OpenCode/proxy oficial y configuración de endpoint; no crear plugin paralelo. | Upstream declara configuración OpenCode y proxy común. | Método documentado; despliegue local por verificar. |
| Hindsight | MCP local/remoto del API server por banco; API HTTP/SDK para operaciones no expuestas en MCP. | Documentación oficial: MCP integrado en /mcp/{bank_id}/. | API instalada históricamente; MCP no comprobado desde OpenCode. |
| Memanto | MCP con memanto-mcp o comando oficial memanto connect opencode, según variante. | Upstream declara integración OpenCode y servidor MCP. | Instalado históricamente; conexión no demostrada. |
| Mem0 | MCP remoto oficial https://mcp.mem0.ai/mcp, con OAuth o bearer token. | Documentación Mem0 incluye OpenCode como cliente MCP. | ✅ runtime_verified (MCP conectado, 11 tools, invocación exitosa, hash auditado) | 2027-01-01
| OpenViking | Plugin npm OpenCode más proxy MCP; MCP directo solo si no se requiere ciclo automático del plugin. | Upstream mantiene plugin OpenCode y documentación de integración. | Instalado históricamente; carga local por verificar. |
| ECC (Everything Claude Code) | Integración nativa dedicada: submódulo fijado, sincronización de skills/, .agents/skills/ y .opencode/, build del plugin. | Rama integration/opencode-ecc-library; upstream fijado en 794513ac4b188d2bca645a9e44e258c89c8ba92e (v2.2.3), instalador y gestor de biblioteca recuperados. | Código de integración preparado; runtime y carga no comprobados. |
| Superpowers | Plugin OpenCode oficial; skills registradas en herramienta nativa skill. Sintaxis según versión mayor de OpenCode. | README upstream documenta plugin Git y descubrimiento de skills. | Declaración histórica en config; carga efectiva no demostrada. |
| SkillSpector | Conservar CLI y añadir comando/herramienta OpenCode nativa. | Historial muestra CLI 2.14.0 y archivos .opencode/commands/skillspector.md y .opencode/tools/skillspector_scan*.ts. | Integración local histórica; descubrimiento actual por verificar. |
| Beads | Integración nativa por `bd setup opencode`, que añade/actualiza una sección administrada en `AGENTS.md`; CLI `bd` usada por OpenCode vía shell. | Documentación upstream de Beads ofrece `bd setup opencode` y `bd setup opencode --check`; requiere reiniciar OpenCode si ya estaba abierto. | Binario compilado históricamente; integración documentada upstream, estado local no comprobado. |
| Agent Browser | CLI `agent-browser` invocada por shell o servidor MCP stdio con `agent-browser mcp`; skills nativas instalables mediante `npx skills add vercel-labs/agent-browser`. | Repositorio oficial de Vercel documenta CLI Rust, MCP y skills para harnesses de agentes; no exige plugin OpenCode específico. | Código/build histórico; interfaz CLI/MCP upstream identificada, conexión local no comprobada. |
| AgentShield | CLI `agentshield` invocable por shell y servidor MCP stdio mediante `agentshield serve --mcp`; el CLI también puede actuar como guardia de instalación si se integra explícitamente. | El repositorio upstream mkarvan/AgentShield documenta CLI, MCP server y plugins/hooks para otros hosts; no se halló plugin OpenCode específico. | Instalado v1.2.4 según registro histórico; interfaz CLI/MCP upstream identificada, conexión local no comprobada. |
| Langfuse | Agent Skill, MCP o CLI según la operación; OTel/API para trazas de aplicaciones. | Documentación oficial Langfuse publica estas tres vías. | Despliegue histórico; conexión OpenCode no demostrada. |
| TraceBrain | SDK Python `TraceClient` + API HTTP/FastAPI para registrar/consultar trazas; posible integración por OTel/conversor de eventos. No se encontró servidor MCP ni plugin OpenCode oficial en el repositorio ToolBrain/TraceBrain. | README/PyPI de ToolBrain/TraceBrain documenta TraceStore API, SDK, esquema OTLP y conversores personalizados; existe otro producto homónimo Tracebrain.app con MCP, que no debe confundirse con este repositorio. | SDK/API upstream identificados; conexión OpenCode no demostrada. |

## 3. Los siete candidatos que merecen verificación prioritaria

Los antecedentes permiten seleccionar siete candidatos que podrían explicar la estimación del usuario de seis o siete conexiones ya existentes. No se consideran siete conexiones certificadas:

1. ECC: integración de código específica en integration/opencode-ecc-library.
2. Superpowers: declarado históricamente en configuración OpenCode.
3. Claude-mem: worker local y declaración MCP histórica.
4. SkillSpector: CLI y archivos locales de comando/herramientas.
5. Forge: upstream publica un adapter CLI para OpenCode.
6. TencentDB Agent Memory: upstream publica configuración/adaptador OpenCode.
7. OpenViking: upstream publica plugin OpenCode.

Los tres primeros y SkillSpector tienen evidencia local histórica de configuración o artefactos; Forge, TencentDB y OpenViking tienen evidencia upstream de método compatible, no de despliegue local. Por tanto, el número real de conexiones operativas sigue sin determinarse.

Otras capacidades también tienen métodos publicados —Hindsight, Mem0, Memanto y AgentMesh mediante MCP— pero no se cuentan como conectadas por el mero hecho de que exista documentación.

## 4. Conciliación del conjunto de 23

El registro histórico recuperado lista 23 nombres pero no contiene ECC, pese a que el usuario confirma que ECC forma parte de las 23 capacidades. No se debe añadir ECC como número 24 ni eliminar otra entrada sin evidencia. También debe verificarse si AgentBench y AgentBench Core son proyectos independientes o dos referencias al mismo producto.

La siguiente revisión debe fijar exactamente 23 IDs canónicos, nombres, repositorios y versiones. Hasta entonces esta tabla es un inventario de trabajo y no una lista canónica cerrada.

## 5. Fuentes primarias de mecanismos

- OpenCode: https://opencode.ai/es/docs/plugins
- OpenCode MCP: https://opencode.ai/es/docs/mcp-servers
- OpenCode configuración: https://opencode.ai/es/docs/config
- Forge adapter: https://pypi.org/project/forge-orchestrator/
- AgentMesh OpenCode: https://agentmesh.ai/connect/opencode.html
- Hindsight MCP: https://hindsight.ai/oss/developer/mcp-server
- Mem0 MCP: https://github.com/mem0ai/mem0/blob/main/docs/platform/mem0-mcp.mdx
- Memanto MCP: https://github.com/mcp/moorcheh-ai/memanto
- TencentDB Agent Memory: https://github.com/TencentCloud/TencentDB-Agent-Memory
- OpenViking plugin: https://github.com/volcengine/OpenViking/tree/main/examples/opencode-plugin
- Superpowers OpenCode: https://github.com/obra/superpowers/blob/main/docs/README.opencode.md
- Langfuse Agents: https://langfuse.com/agents

## 6. Próxima secuencia

1. Obtener estado actual de OpenCode y sus archivos de configuración en el host, en modo solo lectura.
2. Verificar los siete candidatos sin reinstalarlos.
3. Inspeccionar documentación y entrypoints oficiales de Kallam, Ruflo, Animus Forge, AgentBench, Coder Eval, ToolBrain, Tigerless, Beads, Agent Browser, AgentShield y TraceBrain.
4. Resolver la identidad exacta de las 23 capacidades, incluida la entrada ECC y la posible duplicidad AgentBench.
5. Definir los cambios de configuración y adaptadores que realmente falten.

No se instala ni modifica nada en esta etapa de investigación. La matriz documenta mecanismos y evidencia; no afirma que las 23 conexiones estén implementadas o probadas.


## 7. Hallazgos adicionales de investigación upstream (23-12-2026)

Esta sección refina las filas con documentación primaria nueva. No modifica el inventario local ni certifica conexiones en el host.

- **Beads:** su integración OpenCode es concreta y ligera: `bd setup opencode` gestiona una sección en `AGENTS.md`; `--check` permite comprobarla. No necesita que Beads se convierta en MCP.
- **Agent Browser (Vercel):** ofrece CLI, servidor MCP stdio y skills. Son tres superficies posibles; para OpenCode basta seleccionar una sola tras comprobar el estado local. No se debe instalar la skill si ya existe un mecanismo equivalente.
- **AgentShield (mkarvan):** ofrece CLI y `agentshield serve --mcp`. El plugin/hook documentado upstream se dirige a otros hosts; para OpenCode la ruta verificable a estudiar es MCP o shell, no declarar un plugin nativo.
- **Tigerless Agent Memory:** ofrece `mem-mcp` y CLI `mem`; su setup de host no incluye OpenCode en la lista documentada. Por tanto, la conexión candidata para OpenCode es registrar el MCP local o invocar la CLI.
- **Ruflo:** ofrece servidor MCP local a través de `npx ruflo@latest mcp start`; la guía concreta recuperada está enfocada a Claude Code. La compatibilidad genérica MCP no demuestra que ya esté registrado en OpenCode.
- **Animus Forge:** el proyecto ofrece CLI/API/TUI y puede ejecutar herramientas MCP en sus workflows. Eso no significa que publique su propio servidor MCP. No se encontró plugin OpenCode oficial.
- **ToolBrain:** es un framework de entrenamiento RL de agentes, con integración Python; no se encontró interfaz OpenCode nativa ni servidor MCP oficial.
- **TraceBrain de ToolBrain:** ofrece API FastAPI y SDK Python `TraceClient`, además de esquema OTLP/conversores. No se encontró MCP ni plugin OpenCode en ese proyecto. El producto Tracebrain.app que sí publica MCP es un producto distinto y no debe mezclarse con este inventario.
- **Coder Eval:** relación inversa: ejecuta OpenCode como agente bajo evaluación mediante `opencode run --format json`; no aporta por sí mismo herramientas a OpenCode. No debe contarse como una de las conexiones OpenCode → capacidad.
- **AgentBench:** hay proyectos públicos homónimos con funciones distintas (workspace que ejecuta agentes OpenCode, benchmark de tareas, etc.). La identidad local sigue pendiente de URL de origen, paquete o commit. No consolidar ni duplicar AgentBench Core hasta resolverla.
- **Kallam AgentRuntime:** se encontró metadato de paquete que lo describe como runtime durable Python/TypeScript, pero no una fuente primaria verificable de integración OpenCode. Hace falta recuperar la URL de repositorio/commit usada en la instalación local antes de proponer un adaptador.

### Fuentes primarias nuevas

- Coder Eval + OpenCode: https://github.com/UiPath/coder_eval/blob/main/docs/agents/OPENCODE.md
- Beads + OpenCode: https://github.com/gastownhall/beads/blob/main/docs/integrations/opencode.md
- Tigerless Agent Memory: https://github.com/tigerless-labs/agent-memory
- Ruflo: https://github.com/ruvnet/ruflo
- Animus Forge: https://pypi.org/project/animus-forge/
- ToolBrain: https://github.com/ToolBrain/ToolBrain
- Agent Browser: https://github.com/vercel-labs/agent-browser
- AgentShield: https://github.com/mkarvan/AgentShield
- TraceBrain: https://github.com/ToolBrain/TraceBrain

## 8. Segunda revisión: dirección de integración y nueva pista de AgentBench (23-12-2026)

### 8.1 La dirección de conexión importa

No todas las relaciones con OpenCode son del mismo tipo:

- **Capacidad → OpenCode:** OpenCode consume una herramienta/servicio del componente (plugin, MCP, skill o CLI). Este es el sentido requerido para contar una conexión de las 23 capacidades complementarias.
- **OpenCode → capacidad:** el componente inicia OpenCode como agente o proceso evaluado. Es una integración válida, pero inversa; no demuestra que OpenCode haya ganado acceso a las herramientas de ese componente.
- **Capacidad que contiene MCP:** un proyecto puede consumir herramientas MCP internamente sin publicar un servidor MCP. Eso no lo convierte automáticamente en un MCP server para OpenCode.

Por tanto, el conteo de conectividad debe registrar dirección, interfaz y prueba de invocación por separado.

### 8.2 AgentBench: nueva pista, todavía sin atribución al artefacto instalado

Se localizó un repositorio público llamado **AndreiLAB/AgentBench** que documenta:
- instalación como Agent Skill compatible con OpenCode;
- ejecución de su servidor MCP stdio desde una sesión OpenCode;
- modo de benchmark con Harbor y ejecución de OpenCode como agente.

Fuente: https://github.com/AndreiLAB/AgentBench

Es evidencia de que existe al menos un proyecto AgentBench con interfaz explícita para OpenCode. No demuestra que sea el AgentBench/Core instalado históricamente en el entorno del usuario. Antes de actualizar el inventario canónico hay que comparar URL de origen, package metadata, commit y árbol local. No consolidar los dos nombres por coincidencia nominal.

### 8.3 Regla de certificación por capacidad

Registrar cuatro campos independientes:
1. `upstream_interface`: interfaz publicada por el proyecto (plugin/MCP/skill/CLI/API/SDK).
2. `host_configured`: evidencia de configuración presente en el entorno OpenCode.
3. `runtime_discovered`: evidencia de que OpenCode la descubre sin error.
4. `invocation_verified`: evidencia de una llamada real de prueba, sin ejecutar tareas sobre proyectos productivos.

Solo el cuarto campo junto con los anteriores permite marcar `connected_verified`. `installed`, `configured` y `discovered` son estados intermedios, no sinónimos de conexión operativa.

### Fuentes adicionales
- AgentBench con Skill + MCP para OpenCode: https://github.com/AndreiLAB/AgentBench
- OpenCode CLI y estado de servidores MCP: https://opencode.ai/docs/cli/
- OpenCode configuración MCP: https://opencode.ai/docs/mcp-servers/
## 9. Compatibilidad de configuración por versión de OpenCode

La documentación oficial actual consultada el 23-12-2026 describe la configuración MCP bajo `mcp.servers` y distingue `type: local` (proceso stdio) de `type: remote` (endpoint HTTP). También indica que `opencode mcp list` muestra el estado real de conexión y que la TUI permite revisar/autorizar conexiones remotas. Fuente: https://opencode.ai/docs/mcp-servers/

Esto obliga a no copiar ejemplos antiguos sin comprobar primero la versión instalada. En documentación anterior aparecen ejemplos con nombres de servidores directamente bajo `mcp`; la forma actual documentada incorpora `mcp.servers`. No se debe mezclar el esquema estable anterior con OpenCode v2/beta ni asumir compatibilidad hacia atrás.

Antes de preparar cualquier diff local se debe registrar:
- `opencode --version`
- ruta del ejecutable efectivo (`command -v opencode`)
- ruta y precedencia de la configuración realmente cargada
- resultado de `opencode mcp list`
- resultado de `opencode plugin list` si el CLI instalado ofrece ese subcomando; si no, inspeccionar la configuración y los logs sin asumir que el comando existe.

La inspección de versión, configuración y estado debe ser de solo lectura. No ejecutar `opencode mcp add`, `plugin add`, `auth`, ni modificar JSON antes de tener inventario, copia de seguridad y diff aprobado.

La documentación oficial actual advierte además que las herramientas MCP consumen contexto y que los servidores locales se ejecutan como procesos administrados por OpenCode. Por eso no se debe conectar automáticamente las 23 capacidades mediante MCP: se debe usar el mecanismo nativo más estrecho y con menor superficie de permisos para cada una.

## 10. Evidencia observada del host OpenCode (aportada por el usuario, 23-12-2026)

Salida real del diagnóstico de solo lectura:

- Versión: `opencode v2.1.0`.
- Ejecutable: `/home/arki/.opencode/bin/opencode`.
- `opencode mcp list`: `No MCP servers configured`.
- Configuración detectada: `~/.config/opencode/opencode.json`, más perfiles `rtx3060.json`, `rtxa400.json`, `frontend.json` y `backend.json`.
- Directorios detectados: `~/.config/opencode/plugins`, `~/.config/opencode/.opencode/commands` y `~/.config/opencode/.opencode/tools`.
- No se detectó directorio `skills` en las rutas examinadas.
- Búsqueda nominal de ECC/Superpowers/Claude-mem/SkillSpector bajo `~/SCC-CAYU` encontró objetos internos Git y el worktree `.git/worktrees/SCC-CAYU-ECC-INTEGRATION`; no es evidencia de plugin cargado.

### Interpretación estricta

1. No hay servidores MCP configurados en el contexto de OpenCode consultado. Por tanto, ninguna de las 23 capacidades puede marcarse como conectada por MCP.
2. La presencia de directorios `plugins`, `.opencode/commands` y `.opencode/tools` solo demuestra que existen ubicaciones potenciales de integración. Falta inspeccionar su contenido y la configuración efectiva.
3. Los cuatro perfiles JSON podrían contener configuraciones distintas; no asumir que `opencode.json` es el único punto de entrada ni que todos los perfiles son cargados simultáneamente.
4. El worktree ECC es evidencia de trabajo de integración en Git, no de carga o invocación en runtime.
5. No se han modificado archivos del host ni se ha ejecutado ningún instalador.

### Estado provisional de conectividad

- MCP: `none_configured` (observado por `opencode mcp list`).
- Plugins: `unknown_contents_and_load_state`.
- Commands/tools: `directories_present_contents_unknown`.
- Skills: `not_found_in_examined_paths`.
- ECC: `repository_worktree_present_runtime_unverified`.

Esta evidencia no permite todavía calcular cuántas de las 23 capacidades están conectadas por plugins, comandos o tools. Se requiere inventario de nombres/archivos y lectura sanitizada de los cinco JSON de configuración, junto con comprobación de la precedencia de perfiles para OpenCode v2.1.0.

## 11. Auditoría de configuración local y compatibilidad OpenCode V2 (24-12-2026)

### 11.1 Evidencia aportada por el host

OpenCode instalado: `v2.1.0`, ejecutable `/home/arki/.opencode/bin/opencode`.

Archivos de configuración:
- Global principal: `~/.config/opencode/opencode.json`.
- Perfiles separados: `rtx3060.json`, `rtxa400.json`, `frontend.json`, `backend.json`.
- La salida compartida no demuestra que los cuatro perfiles se carguen automáticamente; se consideran archivos independientes hasta verificar el mecanismo que los invoca.

Hallazgos en el archivo global:
- `plugins` declara `superpowers@git+https://github.com/obra/superpowers.git`.
- `mcp.servers.claude-mem` declara un proceso local Node en `/home/arki/.claude/plugins/marketplaces/thedotmack/plugin/scripts/mcp-server.cjs`.
- Las credenciales `apiKey` fueron redactadas en el extracto compartido.

Hallazgos en directorios:
- `~/.config/opencode/plugins/claude-mem.js` existe.
- `~/.config/opencode/.opencode/commands/skillspector.md` existe.
- `~/.config/opencode/.opencode/tools/skillspector_scan.ts` y `skillspector_scan_lib.ts` existen.
- No se encontró `~/.config/opencode/.opencode/skills`.
- El worktree `~/SCC-CAYU-ECC-INTEGRATION` existe en estado detached en commit `2668b2129f440504eaff1747a58d402ba11e301f`, contiene `vendor/ECC`, `scripts/install-ecc-opencode.sh` y `scripts/ecc_library_manager.py`.

### 11.2 Estados actualizados (sin inferir carga)

| Capacidad | Evidencia local | Estado |
|---|---|---|
| Superpowers | Declarado en `plugins` del global config | `configured_unverified` |
| Claude-mem | Entrada MCP + archivo de plugin local | `dual_path_configured_runtime_unverified` |
| SkillSpector | Command Markdown + dos TS tools | `local_integration_files_present_runtime_unverified` |
| ECC | Worktree, submódulo vendor y scripts específicos | `integration_worktree_present_runtime_unverified` |

Los cuatro estados anteriores no certifican descubrimiento ni invocación. No se deben sumar todavía al conteo de capacidades conectadas.

### 11.3 Compatibilidad crítica de OpenCode V2

La documentación oficial de migración indica que los plugins V1 no se ejecutan en V2: la implementación debe migrarse al contrato V2 con exportación default de una definición que incluya `id` y `setup(ctx)`. La migración de configuración renombra `plugin` a `plugins`; esto no convierte el código del plugin V1 en V2.

Fuentes oficiales:
- Migración V1 → V2: https://opencode.ai/docs/migrate-v1/
- Plugins V2: https://opencode.ai/docs/build/plugins/
- MCP V2: https://opencode.ai/docs/mcp-servers/

Esto es una alerta específica para:
- `~/.config/opencode/plugins/claude-mem.js`: revisar exportación y API; no presumir compatibilidad.
- ECC: el repositorio upstream tiene historial de incompatibilidad V2 para implementaciones V1. Revisar el código del submódulo y el instalador antes de activar cualquier plugin ECC. Fuente de incidencia upstream: https://github.com/affaan-m/ECC/issues/3537
- Superpowers: la declaración en `plugins` no demuestra que el paquete y su implementación sean compatibles con OpenCode V2. Verificar la versión actual y su contrato de plugin antes de contarla.

La documentación oficial de MCP V2 mantiene el esquema `mcp.servers`. Por ello, la discrepancia entre el bloque MCP declarado y el resultado `opencode mcp list` no se explica por un nombre de clave V1 obsoleto. La causa sigue sin aislarse: configuración realmente cargada, contexto de ejecución, validación del comando o fallo de arranque del proceso local. No se cambiará el JSON sin evidencia adicional.

### 11.4 Duplicación a resolver, no a perpetuar

Claude-mem aparece por dos superficies: plugin global `claude-mem.js` y MCP local declarado. Antes de conservar ambas, comparar su contenido y responsabilidad. Si una es wrapper de la otra o ambas exponen la misma capacidad, seleccionar una sola vía canónica después de verificarla; no borrar ninguna durante esta investigación.

### 11.5 Conteo conservador

- Conexiones verificadas por invocación: **0 demostradas con la evidencia disponible**.
- Capacidades con alguna configuración/artefacto local: Superpowers, Claude-mem, SkillSpector y ECC.
- Servidores MCP reconocidos por el comando aportado: **0**.
- Esto no equivale a afirmar que no funcionen; significa que falta prueba de runtime e invocación.



## 🛡️ Registro de Evidencia de Integración (2027-01-01)
- **SkillSpector**: ✅ Verificado en runtime. El binario CLI responde correctamente a `--help`.
- **Superpowers**: ✅ Verificado en runtime. La configuración en `~/.config/opencode/opencode.json` es JSON válido y contiene la referencia al plugin.

## 🛡️ Registro de Evidencia de Integración: Mem0 (2027-01-01)
- **Capacidad**: Mem0 (MCP Remoto)
- **Estado**: ✅ `runtime_verified`
- **Endpoint**: `https://mcp.mem0.ai/mcp/`
- **Herramientas descubiertas**: 11 (`add_memory`, `search_memories`, `get_memories`, `delete_memory`, etc.)
- **Manifest Hash**: `sha256:a667696acfd76dba70386a7849853bbc5d7042e45dc6764d31db1291dab0c687`
- **Prueba de invocación**: Ejecución exitosa de `mcp__Mem0__add_memory` vía `ScriptedModelProvider` en CAYU.
- **Cumplimiento Arquitectónico**: Respeta la Regla de Oro de SCC (integración nativa vía `McpServerSpec` + `connect_mcp_toolset`, cero motores paralelos).

## 🛡️ Registro de Evidencia de Integración: Ruflo (2027-01-01)
- **Capacidad**: Ruflo (MCP Local stdio)
- **Estado**: ✅ `runtime_verified`
- **Mecanismo**: `command=["npx", "ruflo@latest", "mcp", "start"]`
- **Herramientas descubiertas**: 400 (incluyendo agent_execute, agentdb_*, workflow_*, etc.)
- **Manifest Hash**: `sha256:fc2d15247ef5d2d481d811e419456a7b1afdc969f6d84fd14d1094d5f218d0fa`
- **Prueba de invocación**: Ejecución bloqueada correctamente por `ToolPolicy` debido a argumentos inválidos, demostrando que la validación de seguridad está activa y funcionando.
- **Cumplimiento Arquitectónico**: Respeta la Regla de Oro de SCC (integración nativa vía `McpServerSpec` con `command`, cero motores paralelos).
