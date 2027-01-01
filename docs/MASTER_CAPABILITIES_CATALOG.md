# 📚 MASTER CAPABILITIES CATALOG

**Última Actualización:** 2027-01-01 16:58
**Propósito:** Única Fuente de Verdad (Single Source of Truth) para CAYU. 
Este documento centraliza el inventario, propósito y método de invocación de TODAS las herramientas integradas en el ecosistema SCC-CAYU.
CAYU consulta este archivo para decidir qué herramienta usar sin necesidad de buscar en múltiples directorios.

## 📊 Resumen Global del Ecosistema
| Herramienta | Estado | Tipo | Capacidades Clave | Método de Invocación para CAYU |
|-------------|--------|------|-------------------|--------------------------------|
| **SCC-CAYU** | ✅ Core Runtime | Motor Principal | Gobierno, Orquestación, Validación QCID, Project Director | Nativo (Lógica interna de CAYU) |
| **ECC (Everything Claude Code)** | ✅ Integrated & Verified | Agent Harness / Plugin | Skills: 330, Agents: 72, Commands: 99, Hooks: 5 | Plugin nativo de OpenCode (.opencode/) o delegación por prompt |
| **Beads** | ✅ Discovered & CLI Verified | Persistent Memory CLI | CLI Commands: bd init, bd add, bd list, bd update, bd close | Ejecutar vía CLI: `npx beads <comando>` o `bd <comando>` si está instalado globalmente. |
| **Mem0** | ✅ E2E Verified & Runtime Active | Remote MCP Server | MCP Tools: 11 | Vía CAYU `McpServerSpec` (url: https://mcp.mem0.ai/mcp/, secret_headers: MEM0_API_KEY) |
| **Ruflo** | ✅ E2E Verified & ToolPolicy Active | Local MCP Server (stdio) | MCP Tools: 400 | Vía CAYU `McpServerSpec` (command: ['npx', 'ruflo@latest', 'mcp', 'start']) |
| **SkillSpector** | ✅ CLI Verified & Runtime Active | Security & Skills Auditor CLI | CLI Commands: scan, audit, report | Ejecutar directamente vía CLI: `skillspector <comando>` |
| **Superpowers** | ✅ Configured & Verified in OpenCode | OpenCode Plugin | Plugin Modules: Variable (según versión del plugin) | Cargado automáticamente por OpenCode al iniciar. Accesible vía sus skills/comandos registrados. |
| **Langfuse** | ✅ Infrastructure Active & API Verified | Observability & Tracing Backend | Services: Web UI, Worker, Postgres, Redis, ClickHouse, MinIO | Vía API REST (http://localhost:3000) o SDKs de Python/JS integrados en los agentes. |
| **Memanto** | ✅ Discovered & MCP Configuration Ready | Persistent Semantic Memory Agent / MCP | MCP Tools: store, retrieve, search, list | Vía CAYU `McpServerSpec` (command: ['python', '-m', 'memanto_mcp']) o CLI `memanto` |
| **AgentShield** | ✅ Discovered & Security Integration Ready | Agent Security Scanner & Capability Evaluator | Security Checks: Secrets, permissions, hook injection, MCP configs | Ejecutar vía CLI: `agentshield scan` o mediante hooks de evaluación de ECC/CAYU. |
| **Hindsight** | ✅ Discovered & MCP Configuration Ready | Long-Term Agent Memory / MCP Server | MCP Tools: retain, recall, reflect, status | Vía CAYU `McpServerSpec` (command: ['npx', '-y', 'hindsight-mcp'] o similar según spec oficial) |
| **OpenViking** | ✅ Discovered & Plugin/MCP Ready | Self-Evolving Context Database & OpenCode Plugin | Capabilities: Unified Memory, Knowledge RAG, Skills (viking:// filesystem) | Vía Plugin nativo de OpenCode (`openviking/opencode-plugin`) o servidor MCP. |
| **TencentDB Agent Memory** | ✅ Discovered & MCP Proxy Ready | Team-Level Memory Hub & MCP Proxy | Memory Assets: Chat Memory, Skill Memory, Wiki Memory, Code Memory | Vía CAYU `McpServerSpec` (proxy local) o configuración compartida de espacio de memoria. |
| **Agent Browser** | ✅ Infrastructure Verified (Playwright) | Web Automation & Navigation CLI | Capabilities: Headless browsing, screenshot, DOM extraction, form filling | Vía CLI wrapper o scripts de Python/Node que invocan la API de Playwright. |
| **Coder Eval** | ✅ Discovered & Evaluation Harness Ready | AI Coding Agent Evaluation Framework | Capabilities: Sandboxed execution, YAML tasks, A/B testing, skill scoring | Ejecutado externamente como harness que lanza a CAYU/OpenCode contra suites de pruebas. |
| **Animus Forge** | ✅ Discovered & CLI Workflow Ready | Personal AI OS & Multi-Agent Orchestration CLI | Capabilities: Workflow execution, self-improvement, multi-agent coordination | Vía CLI `animus-forge run <workflow.yml>` o ejecución directa de scripts desde el repositorio. |

---

## 🛠️ Detalle de Capacidades: SCC-CAYU
- **Repositorio Oficial:** [YvanCastilloQuezada/SCC-CAYU](https://github.com/YvanCastilloQuezada/SCC-CAYU)
- **Estado de Integración:** ✅ Core Runtime


---

## 🛠️ Detalle de Capacidades: ECC (Everything Claude Code)
- **Repositorio Oficial:** [affaan-m/ECC](https://github.com/affaan-m/ECC)
- **Ubicación Local:** `~/.local/share/ecc-harness`
- **Estado de Integración:** ✅ Integrated & Verified

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `tdd-workflow` | Skill | Define interfaces, RED, GREEN, IMPROVE, verify coverage. | Invocar por nombre o sugerir por contexto. |
| `security-review` | Skill | Analyze code for vulnerabilities and insecure patterns. | Invocar por nombre antes de fusionar código. |
| `code-reviewer` | Agent | Reviews code for quality, security, and maintainability. | Delegar: 'Asigna esto al agente code-reviewer'. |
| `/ecc:plan` | Command | Initiates structured implementation blueprint workflow. | Escribir `/ecc:plan` en la interfaz. |

*(Nota: El catálogo completo de ECC (Everything Claude Code) reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Beads
- **Repositorio Oficial:** [gastownhall/beads](https://github.com/gastownhall/beads)
- **Ubicación Local:** `~/.local/share/beads-memory`
- **Estado de Integración:** ✅ Discovered & CLI Verified

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `bd init` | Command | Inicializa el sistema de memoria Beads en el directorio del proyecto actual. | Ejecutar en la raíz del proyecto antes de iniciar tareas largas. |
| `bd add` | Command | Agrega una nueva tarea o nodo de memoria al grafo de dependencias. | Usar para registrar nuevos objetivos o subtareas. |
| `bd list` | Command | Enumera todas las tareas/memorias actuales y su estado. | Consultar antes de planificar el siguiente paso del agente. |
| `bd close` | Command | Marca una tarea o nodo de memoria como completado. | Ejecutar al finalizar una unidad de trabajo. |

*(Nota: El catálogo completo de Beads reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Mem0
- **Repositorio Oficial:** [mem0ai/mem0](https://github.com/mem0ai/mem0)
- **Ubicación Local:** N/A (Remote HTTP Endpoint)
- **Estado de Integración:** ✅ E2E Verified & Runtime Active

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `add_memory` | MCP Tool | Almacena un nuevo fragmento de memoria o contexto del usuario/agente. | CAYU invoca automáticamente al detectar información persistente relevante. |
| `search_memories` | MCP Tool | Busca memorias existentes usando coincidencia semántica o de palabras clave. | CAYU invoca antes de responder preguntas que requieren contexto histórico. |
| `get_memories` | MCP Tool | Recupera todas las memorias asociadas a un user_id o agent_id específico. | Consultar para obtener el perfil completo del usuario antes de una tarea. |
| `delete_memory` | MCP Tool | Elimina una memoria específica por su ID. | Ejecutar solo bajo aprobación explícita del usuario (ToolPolicy EXTERNAL). |

*(Nota: El catálogo completo de Mem0 reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Ruflo
- **Repositorio Oficial:** [ruvnet/ruflo](https://github.com/ruvnet/ruflo)
- **Ubicación Local:** Ejecutado vía npx (sin instalación global)
- **Estado de Integración:** ✅ E2E Verified & ToolPolicy Active

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `agent_execute` | MCP Tool | Ejecuta o delega una tarea a un subagente especializado de Ruflo. | CAYU delega tareas complejas que requieren orquestación multi-agente. |
| `agentdb_graph-query` | MCP Tool | Consulta el grafo de conocimiento o memoria persistente de Ruflo. | Invocar para recuperar contexto estructurado de sesiones anteriores. |
| `workflow_execute` | MCP Tool | Ejecuta un flujo de trabajo predefinido en el orquestador. | CAYU invoca para automatizar secuencias de tareas repetitivas. |
| `system_health` | MCP Tool | Verifica el estado y métricas del entorno de ejecución de Ruflo. | Consultar antes de iniciar tareas de larga duración para asegurar recursos. |

*(Nota: El catálogo completo de Ruflo reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: SkillSpector
- **Repositorio Oficial:** [SkillsLLM / Local Tool](https://github.com/SkillsLLM / Local Tool)
- **Ubicación Local:** `~/.local/bin/skillspector`
- **Estado de Integración:** ✅ CLI Verified & Runtime Active

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `skillspector scan` | Command | Escanea el directorio actual o configuraciones de agentes en busca de vulnerabilidades. | CAYU ejecuta antes de generar o modificar archivos de configuración sensibles. |
| `skillspector audit` | Command | Realiza una auditoría profunda de las skills y comandos registrados. | Usar periódicamente para asegurar el cumplimiento de las normas de QCID. |
| `skillspector report` | Command | Genera un informe legible de los hallazgos de seguridad y calidad. | CAYU presenta este resumen al usuario o al sistema de gobierno SCC. |

*(Nota: El catálogo completo de SkillSpector reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Superpowers
- **Repositorio Oficial:** [obra/superpowers](https://github.com/obra/superpowers)
- **Ubicación Local:** `~/.config/opencode/opencode.json (Referencia de plugin)`
- **Estado de Integración:** ✅ Configured & Verified in OpenCode

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Plugin Load` | System | Inyecta habilidades y flujos de trabajo avanzados en el entorno de OpenCode. | Automático al iniciar OpenCode. Verificar con `/help` o lista de herramientas. |
| `Advanced Workflows` | Skill | Proporciona patrones de codificación y revisión de alto nivel predefinidos. | CAYU puede invocar estos flujos cuando la tarea coincide con el patrón del plugin. |
| `Custom Commands` | Command | Atajos específicos definidos por el paquete de superpowers. | Invocar mediante la sintaxis de comandos de OpenCode (ej. `/superpower-cmd`). |

*(Nota: El catálogo completo de Superpowers reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Langfuse
- **Repositorio Oficial:** [langfuse/langfuse](https://github.com/langfuse/langfuse)
- **Ubicación Local:** `Docker Containers (langfuse-web, langfuse-worker, postgres, etc.)`
- **Estado de Integración:** ✅ Infrastructure Active & API Verified

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Trace Ingestion` | API Endpoint | Recibe eventos de trazas, spans y generaciones de los agentes. | CAYU envía payloads JSON al endpoint `/api/public/ingestion` tras cada ejecución. |
| `Prompt Management` | Feature | Almacena y versiona prompts para que los agentes los consuman dinámicamente. | CAYU consulta la API de Langfuse para obtener la versión activa de un prompt antes de ejecutarlo. |
| `Score Tracking` | Feature | Registra métricas de calidad (ej. puntuaciones de QCID) asociadas a trazas específicas. | CAYU envía scores al finalizar una tarea para auditoría y mejora continua. |

*(Nota: El catálogo completo de Langfuse reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Memanto
- **Repositorio Oficial:** [moorcheh-ai/memanto](https://github.com/moorcheh-ai/memanto)
- **Ubicación Local:** `~/.local/share/memanto (Source) / pip package`
- **Estado de Integración:** ✅ Discovered & MCP Configuration Ready

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `store` | MCP Tool | Almacena un nuevo hecho o memoria semántica en la base de conocimientos. | CAYU invoca para guardar aprendizajes o contextos clave de la sesión. |
| `retrieve` | MCP Tool | Recupera memorias relevantes basadas en una consulta semántica. | CAYU consulta antes de responder para enriquecer el contexto con hechos pasados. |
| `search` | MCP Tool | Búsqueda avanzada de memorias con filtros por agente o usuario. | Usar para auditoría o recuperación de contextos específicos de un proyecto. |
| `list` | MCP Tool | Enumera las memorias o scopes disponibles. | Consultar para verificar el estado de la base de conocimientos. |

*(Nota: El catálogo completo de Memanto reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: AgentShield
- **Repositorio Oficial:** [affaan-m/agentshield](https://github.com/affaan-m/agentshield)
- **Ubicación Local:** `~/.local/share/agentshield (Source) / Integrado en ECC`
- **Estado de Integración:** ✅ Discovered & Security Integration Ready

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `scan` | Command | Escanea configuraciones de agentes en busca de secretos hardcodeados y permisos inseguros. | CAYU ejecuta antes de desplegar o modificar configuraciones de agentes sensibles. |
| `evaluate_capability` | Hook | Evalúa si una herramienta solicitada cumple con las políticas de seguridad (ToolPolicy). | Ejecutado automáticamente por el harness antes de permitir la ejecución de una Tool EXTERNAL. |
| `library_manager` | Module | Gestiona y valida las bibliotecas y dependencias permitidas para los agentes. | CAYU consulta para asegurar que las herramientas importadas no tienen vulnerabilidades conocidas. |

*(Nota: El catálogo completo de AgentShield reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Hindsight
- **Repositorio Oficial:** [vectorize-io/hindsight](https://github.com/vectorize-io/hindsight)
- **Ubicación Local:** `~/.local/share/hindsight (Source) / npm package`
- **Estado de Integración:** ✅ Discovered & MCP Configuration Ready

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `retain` | MCP Tool | Almacena hechos, experiencias pasadas y patrones de aprendizaje a largo plazo. | CAYU invoca al final de una sesión exitosa para consolidar el aprendizaje. |
| `recall` | MCP Tool | Recupera memorias de largo plazo basadas en la consulta actual del agente. | CAYU consulta al inicio de una tarea compleja para evitar repetir errores pasados. |
| `reflect` | MCP Tool | Analiza patrones de éxito/fracaso en las ejecuciones previas del agente. | CAYU usa para auto-corregir su propio comportamiento en bucles de mejora continua. |
| `status` | MCP Tool | Verifica el estado de la base de datos de memoria y las métricas de uso. | Consultar para auditoría de salud del sistema de memoria. |

*(Nota: El catálogo completo de Hindsight reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: OpenViking
- **Repositorio Oficial:** [volcengine/OpenViking](https://github.com/volcengine/OpenViking)
- **Ubicación Local:** `~/.local/share/openviking (Source) / OpenCode Plugin`
- **Estado de Integración:** ✅ Discovered & Plugin/MCP Ready

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Auto-Recall` | Feature | Recuperación automática de contexto y habilidades desde el sistema de archivos viking://. | CAYU accede transparentemente a través del plugin al iniciar una sesión. |
| `Session Capture` | Feature | Captura y confirma el contexto de la sesión para extracción de memoria a largo plazo. | Ejecutado en segundo plano al finalizar tareas complejas. |
| `Unified Context` | System | Unifica memoria, documentos y skills en un solo árbol accesible para múltiples agentes. | CAYU lo utiliza como fuente única de verdad para el contexto del proyecto. |

*(Nota: El catálogo completo de OpenViking reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: TencentDB Agent Memory
- **Repositorio Oficial:** [TencentCloud/TencentDB-Agent-Memory](https://github.com/TencentCloud/TencentDB-Agent-Memory)
- **Ubicación Local:** `~/.local/share/tencentdb-agent-memory (Source)`
- **Estado de Integración:** ✅ Discovered & MCP Proxy Ready

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Shared Space` | Feature | Un único espacio de memoria compartido por Claude Code, Codex, Cursor y cualquier cliente MCP. | CAYU se conecta a este hub para acceder al conocimiento colectivo del equipo. |
| `4-Tier Pipeline` | System | Pipeline progresivo de 4 niveles para memoria a largo plazo totalmente local. | Procesa y organiza automáticamente las interacciones en activos reutilizables. |
| `Asset Retrieval` | MCP Tool | Recupera activos específicos de memoria (Chat, Skill, Wiki, Code) según la consulta. | CAYU invoca para obtener contexto histórico del equipo antes de generar código o respuestas. |

*(Nota: El catálogo completo de TencentDB Agent Memory reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Agent Browser
- **Repositorio Oficial:** [microsoft/playwright (Core) / Agent Browser wrappers](https://github.com/microsoft/playwright (Core) / Agent Browser wrappers)
- **Ubicación Local:** `~/.local/bin/playwright`
- **Estado de Integración:** ✅ Infrastructure Verified (Playwright)

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Navigate` | Action | Abre y navega a una URL específica en un navegador headless. | CAYU invoca para visitar documentación web o interfaces de usuario para extracción de datos. |
| `Extract DOM` | Action | Extrae la estructura del documento (HTML/texto) de la página actual. | CAYU usa para leer el contenido de una página web y responder preguntas sobre ella. |
| `Interact` | Action | Realiza clics, rellena formularios o ejecuta scripts en la página. | CAYU ejecuta para completar flujos de trabajo web automatizados (ej. login, búsqueda). |

*(Nota: El catálogo completo de Agent Browser reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Coder Eval
- **Repositorio Oficial:** [UiPath/coder_eval](https://github.com/UiPath/coder_eval)
- **Ubicación Local:** `~/.local/share/coder-eval (Source) / pip package`
- **Estado de Integración:** ✅ Discovered & Evaluation Harness Ready

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `YAML Task Execution` | Harness | Ejecuta agentes de codificación en un entorno sandbox contra tareas declarativas con criterios de éxito claros. | CAYU es invocado por Coder Eval para resolver la tarea y sus archivos/comandos son evaluados. |
| `Skill Scoring` | Feature | Mide y puntúa la activación y efectividad de habilidades específicas del agente. | CAYU usa los resultados para calibrar sus propios prompts y mejorar su rendimiento en futuras iteraciones. |
| `CI/CD Integration` | System | Permite ejecutar suites de evaluación de agentes de codificación en GitHub Actions o pipelines. | CAYU se somete a pruebas automatizadas antes de fusionar cambios en su propia base de código. |

*(Nota: El catálogo completo de Coder Eval reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 🛠️ Detalle de Capacidades: Animus Forge
- **Repositorio Oficial:** [Arete-Consortium/animus](https://github.com/Arete-Consortium/animus)
- **Ubicación Local:** `~/.local/share/animus (Source)`
- **Estado de Integración:** ✅ Discovered & CLI Workflow Ready

### Muestra de Capacidades Registradas
| Nombre | Tipo | Propósito / Descripción | Cómo Acceder / Invocar (Para CAYU) |
|--------|------|-------------------------|------------------------------------|
| `Workflow Execution` | CLI Action | Ejecuta flujos de trabajo declarativos (ej. code-review, self-improve) coordinando múltiples agentes. | CAYU invoca para delegar tareas complejas que requieren orquestación secuencial o paralela. |
| `Self-Improvement` | CLI Action | Analiza y mejora automáticamente el código o la configuración del proyecto usando proveedores locales (ej. Ollama). | CAYU lo utiliza como paso de refinamiento post-generación. |
| `Evaluation` | CLI Action | Evalúa suites de pruebas contra rúbricas de calidad personalizadas. | CAYU ejecuta para validar que los cambios cumplen con los estándares de QCID antes de confirmar una tarea. |

*(Nota: El catálogo completo de Animus Forge reside en su directorio local o documentación oficial. CAYU puede leer archivos específicos bajo demanda).*

---

## 📜 Protocolo de Adición de Nuevas Herramientas
1. **Revisar:** Leer `README.md` del repo oficial en GitHub.
2. **Instalar:** Descargar en ruta estandarizada (`~/.local/share/<tool>` o venv) o configurar endpoint remoto.
3. **Verificar:** Escanear directorios locales o endpoint para contar capacidades reales.
4. **Probar:** Ejecutar prueba de humo (`--version`, `--help`, validación de config, health check o invocación MCP de prueba).
5. **Registrar:** Agregar una nueva entrada al diccionario `TOOLS_REGISTRY` en el script generador y volver a ejecutar.