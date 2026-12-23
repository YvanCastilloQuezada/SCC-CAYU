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
| Kallam AgentRuntime | API/SDK o CLI del runtime; adaptador delgado solo si no hay integración nativa. | Instalación histórica 0.21.0; no se ha confirmado plugin OpenCode upstream. | Instalado históricamente; conexión no demostrada. |
| Forge Orchestrator | Adaptador CLI OpenCode nativo de Forge. | PyPI/upstream enumera adapter opencode, transporte stdin y capacidades de lectura, edición, shell y Git. | Método upstream documentado; host por verificar. |
| Ruflo | MCP local si la versión instalada publica servidor MCP; en caso contrario CLI/API. | CLI probada en antecedentes; entrypoint concreto por verificar. | CLI presente; conexión no demostrada. |
| Animus Forge | CLI/API/SDK o plugin upstream si existe. No importar su runtime a OpenCode. | No se encontró evidencia primaria suficiente de plugin OpenCode oficial. | Interfaz pendiente. |
| AgentMesh AI | MCP remoto oficial con OAuth; alternativa MCP local mediante mesh-adapter propio. | Guía OpenCode publica endpoint api.agentmesh.ai/v1/mcp y autenticación con opencode mcp auth. La propia página advierte que su ejemplo no se considera comprobado. | Método documentado; conexión local no demostrada. |
| AgentBench Core | CLI Python o API local de evaluación; comando OpenCode restringido. | Paquete documenta configuración de proveedores, base de datos y sandbox. No se verificó plugin OpenCode. | Instalado históricamente; conexión no demostrada. |
| AgentBench | Resolver primero si es distinto de AgentBench Core. Si es el mismo proyecto, no crear una segunda conexión. | Registro histórico ambiguo. | Identidad y conexión pendientes. |
| Coder Eval | CLI existente invocada desde OpenCode; corregir solo el bloqueo de CLI si impide la llamada. | CLI 0.12.20 e incidencia click_type registradas. | CLI instalada; conexión no demostrada. |
| ToolBrain | Inspeccionar MCP, API o CLI upstream; preferir MCP si está soportado oficialmente. | Sin evidencia primaria suficiente recuperada. | Interfaz pendiente. |
| Tigerless Agent Memory | MCP local/remoto o API/SDK; limitar permisos de escritura. | Instalación histórica, sin plugin OpenCode propio verificado. | Interfaz pendiente. |
| Claude-mem | Plugin/hooks OpenCode si el release lo soporta; si no, MCP local del worker. No activar ambas rutas de captura en paralelo. | Worker local puerto 37700 y configuración MCP histórica; dependencias degradadas en una inspección previa. | Presencia histórica; carga actual no verificada. |
| TencentDB Agent Memory | Adaptador OpenCode/proxy oficial y configuración de endpoint; no crear plugin paralelo. | Upstream declara configuración OpenCode y proxy común. | Método documentado; despliegue local por verificar. |
| Hindsight | MCP local/remoto del API server por banco; API HTTP/SDK para operaciones no expuestas en MCP. | Documentación oficial: MCP integrado en /mcp/{bank_id}/. | API instalada históricamente; MCP no comprobado desde OpenCode. |
| Memanto | MCP con memanto-mcp o comando oficial memanto connect opencode, según variante. | Upstream declara integración OpenCode y servidor MCP. | Instalado históricamente; conexión no demostrada. |
| Mem0 | MCP remoto oficial https://mcp.mem0.ai/mcp, con OAuth o bearer token. | Documentación Mem0 incluye OpenCode como cliente MCP. | Instalado históricamente; conexión no demostrada. |
| OpenViking | Plugin npm OpenCode más proxy MCP; MCP directo solo si no se requiere ciclo automático del plugin. | Upstream mantiene plugin OpenCode y documentación de integración. | Instalado históricamente; carga local por verificar. |
| ECC (Everything Claude Code) | Integración nativa dedicada: submódulo fijado, sincronización de skills/, .agents/skills/ y .opencode/, build del plugin. | Rama integration/opencode-ecc-library; upstream fijado en 794513ac4b188d2bca645a9e44e258c89c8ba92e (v2.2.3), instalador y gestor de biblioteca recuperados. | Código de integración preparado; runtime y carga no comprobados. |
| Superpowers | Plugin OpenCode oficial; skills registradas en herramienta nativa skill. Sintaxis según versión mayor de OpenCode. | README upstream documenta plugin Git y descubrimiento de skills. | Declaración histórica en config; carga efectiva no demostrada. |
| SkillSpector | Conservar CLI y añadir comando/herramienta OpenCode nativa. | Historial muestra CLI 2.14.0 y archivos .opencode/commands/skillspector.md y .opencode/tools/skillspector_scan*.ts. | Integración local histórica; descubrimiento actual por verificar. |
| Beads | CLI bd invocada por shell restringido; MCP solo si el release lo incluye oficialmente. | Binario compilado históricamente. | CLI presente; conexión no demostrada. |
| Agent Browser | CLI/SDK/API existente; adaptador OpenCode mínimo o MCP si upstream lo soporta. | Código, dependencias y build Rust históricos; dashboard pendiente. | Interfaz OpenCode no demostrada. |
| AgentShield | CLI o skill/plugin de análisis con permisos de solo lectura. | Instalado v1.2.4; ECC lo referencia como superficie de seguridad/evidencia, no necesariamente ejecutable independiente. | Instalación histórica; interfaz OpenCode pendiente. |
| Langfuse | Agent Skill, MCP o CLI según la operación; OTel/API para trazas de aplicaciones. | Documentación oficial Langfuse publica estas tres vías. | Despliegue histórico; conexión OpenCode no demostrada. |
| TraceBrain | Inspeccionar API/SDK, MCP o CLI upstream antes de crear adaptador. | Sin evidencia primaria suficiente recuperada. | Interfaz pendiente. |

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
